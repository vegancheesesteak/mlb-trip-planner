"""Draws the base map and highway lines (site/data/map.js, routes.js, data/map_points.json).

Only needed when a ballpark is added or moved: schedule updates do not touch it.
Downloads about 90 MB of public-domain Natural Earth data into build/geo. Needs shapely, pyshp and scipy.
"""
import math, urllib.request
import numpy as np, shapefile
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import LineString, box, shape
from tripdata import *

GEO = BUILD/'geo'; GEO.mkdir(exist_ok=True)
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/'
for f in [f'10m_cultural/ne_10m_roads_north_america.{e}' for e in ('shp', 'shx', 'dbf', 'prj')]+['geojson/ne_50m_admin_1_states_provinces_lakes.geojson', 'geojson/ne_50m_admin_0_countries_lakes.geojson']:
    p = GEO/f.split('/')[-1]
    if not p.exists(): print('Downloading', f); urllib.request.urlretrieve(NE+f, p)

# ---- 1. shortest path by driving time over the highway network, for every pair of ballparks
def hv(a,b):
    p1,p2=math.radians(a[1]),math.radians(b[1]);d=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(b[0]-a[0])/2)**2
    return 7917.5*math.asin(math.sqrt(d))
r=shapefile.Reader(str(GEO/'ne_10m_roads_north_america'))
SP={'Freeway':67,'Tollway':67,'Primary':52,'Secondary':42,'Other Paved':33,'Paved':33,'Unpaved':18}
nid={};P=[];ed={}
def N(p):
    k=(round(p[0],4),round(p[1],4))
    if k not in nid: nid[k]=len(P); P.append(k)
    return nid[k]
keep=[]
for s in r.iterShapeRecords():
    t=s.record['type']
    if t not in SP: continue
    b=s.shape.bbox
    if b[3]<24 or b[1]>50 or b[2]<-126 or b[0]>-66: continue
    pts=s.shape.points; parts=list(s.shape.parts)+[len(pts)]
    for a,c in zip(parts,parts[1:]):
        q=[N(p) for p in pts[a:c]]
        for i,j in zip(q,q[1:]):
            if i==j: continue
            d=hv(P[i],P[j]); w=d/SP[t]
            for e in((i,j),(j,i)):
                if w<ed.get(e,1e9): ed[e]=w
        keep+= [q[0],q[-1]]
A=np.array(P); print(len(P),len(ed))
C=np.c_[A[:,0]*np.cos(np.radians(A[:,1])),A[:,1]]
# snap gaps: join line ends to near nodes
tr=cKDTree(C)
for i in set(keep):
    for j in tr.query_ball_point(C[i],0.012):
        if j!=i:
            w=hv(P[i],P[j])/25+0.001
            for e in((i,j),(j,i)):
                if w<ed.get(e,1e9): ed[e]=w
base=len(P)
for v in V:
    lat,lon=LATLON[v]; P.append((lon,lat)); k=len(P)-1
    d,ii=tr.query((lon*math.cos(math.radians(lat)),lat),12)
    for j in ii:
        w=hv((lon,lat),P[j])/25+.001
        ed[(k,j)]=ed[(j,k)]=w
n=len(P); I=np.array(list(ed)); W=np.fromiter(ed.values(),float)
G=csr_matrix((W,(I[:,0],I[:,1])),shape=(n,n))
D,pr=dijkstra(G,indices=range(base,n),return_predecessors=True)
out={};rat=[]
for a in range(len(V)):
    for b in range(a+1,len(V)):
        if not np.isfinite(D[a][base+b]): print('no path',V[a],V[b]); continue
        q=[base+b]
        while q[-1]!=base+a: q.append(pr[a][q[-1]])
        q=[P[i] for i in q[::-1]]; mi=sum(hv(x,y) for x,y in zip(q,q[1:]))
        o=(LEGM[V[a],V[b]]+LEGM[V[b],V[a]])/2; rat.append((mi/o,V[a],V[b],round(mi),o))
        out[(V[a],V[b])]=q
rat.sort(); print(rat[:6]); print(rat[-12:]); print(np.percentile([x[0] for x in rat],[1,10,50,90,99]),len(out))
PT=out

# ---- 2. project everything to one flat map (Albers equal-area) and simplify
rad=math.radians; p1,p2,f0,l0=rad(29.5),rad(45.5),rad(37.5),rad(-96); n=(math.sin(p1)+math.sin(p2))/2; C=math.cos(p1)**2+2*n*math.sin(p1); R0=math.sqrt(C-2*n*math.sin(f0))/n
def pj(lon,lat):
    t=n*(rad(lon)-l0); q=math.sqrt(C-2*n*math.sin(rad(lat)))/n; return (q*math.sin(t),R0-q*math.cos(t))
SC=1000/0.80
def xy(lon,lat): a,b=pj(lon,lat); return (round(a*SC+500,2),round(-b*SC+310,2))
W=box(-140,15,-50,60)
def geo(g,tol):
    g=shape(g).buffer(0).intersection(W) if not hasattr(g,'geom_type') else g.intersection(W)
    if g.is_empty: return ''
    g=g.simplify(tol); o=''
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon' or q.area<.02: continue
        for ring in [q.exterior]+[i for i in q.interiors if box(*i.bounds).area>.1]:
            c=[xy(*z[:2]) for z in ring.coords]; o+='M'+'L'.join(f'{a:.1f},{b:.1f}' for a,b in c)+'Z'
    return o
S1=json.load(open(GEO/'ne_50m_admin_1_states_provinces_lakes.geojson'))['features']; CO=json.load(open(GEO/'ne_50m_admin_0_countries_lakes.geojson'))['features']
st=[f for f in S1 if f['properties']['admin']=='United States of America' and f['properties']['name'] not in('Alaska','Hawaii')]
usa=''.join(geo(f['geometry'],.03) for f in st)
oth=''.join(geo(f['geometry'],.04) for f in CO if f['properties']['ADMIN'] in('Canada','Mexico','Cuba','The Bahamas'))
names=[[f['properties']['postal'],*xy(f['properties']['longitude'],f['properties']['latitude'])] for f in st if f['properties']['postal'] not in('DC','RI','DE')]

idx = {v: i for i, v in enumerate(V)}
routes={}
for (a,b),q in PT.items():
    pts=[xy(*p) for p in q]; L=LineString(pts); tol=min(.7,max(.05,L.length*.0025)); c=list(L.simplify(tol).coords)
    k=[round(z*10) for z in c[0]]; o=k[:]; 
    for z in c[1:]:
        m=[round(w*10) for w in z]; d=[m[0]-k[0],m[1]-k[1]]
        if d!=[0,0]: o+=d; k=m
    routes[f'{idx[a]}-{idx[b]}']=o

def write(name, rows):
    s = '[\n'+',\n'.join(json.dumps(z, ensure_ascii=False, separators=(',', ':')) for z in rows)+'\n]'
    (SITE/'data'/f'{name}.js').write_text(f'(window.TRIP=window.TRIP||{{}}).{name}={s};\n')
write('routes', [[k, v] for k, v in routes.items()]); write('map', [{'us': usa, 'other': oth, 'names': names}])
(DATA/'map_points.json').write_text(json.dumps({str(v): xy(LATLON[v][1], LATLON[v][0]) for v in V}))

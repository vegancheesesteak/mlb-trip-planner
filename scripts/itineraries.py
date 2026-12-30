"""Finds the best dates for every three-ballpark combination in each month. Rules: docs/METHODS.md."""
from tripdata import *
def eff(g,prev): return g.local if not g.tbd else g.local.replace(hour=19 if prev else 13,minute=10)
G=list(S.itertuples()); PV={g.Index:eff(g,True).timestamp()/3600 for g in G}; NX={g.Index:eff(g,False).timestamp()/3600 for g in G}
BY=collections.defaultdict(list); BM=collections.defaultdict(list)
for g in G: BY[(g.vid,g.ld)].append(g)
for m,(a,b) in MONTHS.items():
    for g in G:
        if a<=g.ld.month<=b: BM[(g.vid,m)].append(g)
def best(perms,m,gaps):
    hi=MONTHS[m][1]; b=None
    for p in perms:
        h1,h2=LEGH[p[0],p[1]],LEGH[p[1],p[2]]; H=round(h1+h2,1)
        if b and H>b[0][0]: break
        for ga in BM[p[0],m]:
            for d in gaps:
                for gb in BY.get((p[1],ga.ld+d),()):
                    if NX[gb.Index]-PV[ga.Index]-3-h1<0: continue
                    for d2 in gaps:
                        dd=gb.ld+d2
                        if dd.month>hi: continue
                        for gc in BY.get((p[2],dd),()):
                            if NX[gc.Index]-PV[gb.Index]-3-h2<0: continue
                            k=(H,(gc.ld-ga.ld).days,ga.ld)
                            if b is None or k<b[0]: b=(k,p,(ga.Index,gb.Index,gc.Index))
    return b
D={'Back-to-back OK':[dt.timedelta(days=i) for i in (1,2,3)],'Rest day required':[dt.timedelta(days=i) for i in (2,3,4)]}
rows=[]
for t in itertools.combinations(V,3):
    perms=sorted(itertools.permutations(t),key=lambda p:LEGH[p[0],p[1]]+LEGH[p[1],p[2]])
    for m in MONTHS:
        for s,g in D.items():
            b=best(perms,m,g)
            if b:
                p=b[1]; rows.append((m,s,p,b[2],LEGM[p[0],p[1]],LEGH[p[0],p[1]],LEGM[p[1],p[2]],LEGH[p[1],p[2]]))
IT=pd.DataFrame(rows,columns=['month','spacing','vids','gi','m1','h1','m2','h2'])
IT['H']=(IT.h1+IT.h2).round(1); IT['M']=IT.m1+IT.m2; IT['maxleg']=IT[['h1','h2']].max(axis=1)
IT['ntbd']=IT.gi.apply(lambda x:int(sum(S.tbd[i] for i in x)))
IT.to_pickle(BUILD/'itineraries.pkl')
print(IT.groupby('spacing').size())

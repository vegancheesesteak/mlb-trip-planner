"""Writes the data files the web page reads (site/data/*.js). Map and route lines come from map_routes.py."""
from tripdata import *

def off(v):  # hours from UTC in summer; the whole season falls in daylight time
    return int(pd.Timestamp(f'{SEASON}-07-01', tz=VTZ[v]).utcoffset().total_seconds()/3600)
G0 = json.loads((DATA/'map_points.json').read_text())
idx = {v: i for i, v in enumerate(V)}; base = dt.date(META['season'], 1, 1)
parks = [dict(a=CODE[v], t=LABEL[v].split(' (')[0], c=CITY[v], v=VENUE[v], z=off(v), x=G0[str(v)][0], y=G0[str(v)][1], ll=list(LATLON[v]),
              legs=[[LEGM[v, b], LEGH[v, b]] if v != b else 0 for b in V]) for v in V]
games = [[idx[g.vid], (g.ld-base).days, -1 if g.tbd else g.local.hour*60+g.local.minute, ABBR[g.away], g.gn] for g in S.itertuples()]
L2V = {v: k for k, v in LABEL.items()}; K = dict(museum='h', unconfirmed='u', appointment='a', outdoors='o', ask='q'); museums = []
for r in MU.itertuples():
    m = dict(p=idx[L2V[r.ballpark]], n=r.museum, o=r.whats_odd, w=r.where, i=r.before_you_go, e=r.proof, l=r.proof_url, s=r.website, h=r.hours, k=K[r.hours_kind])
    if r.season: m['sn'] = season_dates(r.season)
    if r.seasonal_hours: m['alt'] = dict(x.split(' = ') for x in r.seasonal_hours.split(' | '))
    museums.append(m)
def write(name, rows):
    s = '[\n'+',\n'.join(json.dumps(z, ensure_ascii=False, separators=(',', ':')) for z in rows)+'\n]'
    (SITE/'data'/f'{name}.js').write_text(f'(window.TRIP=window.TRIP||{{}}).{name}={s};\n')
write('parks', parks); write('games', games); write('museums', museums)
(SITE/'data'/'meta.js').write_text('(window.TRIP=window.TRIP||{}).meta='+json.dumps(dict(season=META['season'], pulled=str(PULLED), museums=str(MUSEUMS_CHECKED), first=(S.ld.min()-base).days, last=(S.ld.max()-base).days))+';\n')
print('site/data written:', len(games), 'games,', len(museums), 'museums')

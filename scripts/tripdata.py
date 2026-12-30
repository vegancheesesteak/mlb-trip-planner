"""Loads the editable data in data/ for every other script. Run it directly to validate that data."""
import collections, datetime as dt, itertools, json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, BUILD, SITE, DIST = ROOT/'data', ROOT/'build', ROOT/'site', ROOT/'dist'
BUILD.mkdir(exist_ok=True); DIST.mkdir(exist_ok=True)

# ---- ballparks: keyed by MLB venue id
PK = pd.read_csv(DATA/'parks.csv')
V = sorted(PK.venue_id)
_p = PK.set_index('venue_id')
VENUE, LABEL, VTZ, CITY, CODE = (_p[c].to_dict() for c in ('venue', 'label', 'timezone', 'city', 'park_code'))
LATLON = {v: (_p.lat[v], _p.lon[v]) for v in V}
ID = dict(zip(PK.team_id, PK.team))                      # MLB team id -> team name
ABBR = dict(zip(PK.team, PK.team_code))
HOMEV = {r.team_id: r.venue_id for r in PK.itertuples() if r.home_default}

# ---- schedule: one row per game
META = json.loads((DATA/'schedule_meta.json').read_text())
PULLED = dt.date.fromisoformat(META['pulled'])
S = pd.read_csv(DATA/'schedule.csv').rename(columns={'home_id': 'hid', 'away_id': 'aid', 'venue_id': 'vid'})
S['utc'] = pd.to_datetime(S.utc, utc=True)
S['home'], S['away'], S['venue'], S['label'] = S.hid.map(ID), S.aid.map(ID), S.vid.map(VENUE), S.vid.map(LABEL)
S['ld'] = pd.to_datetime(S.official_date).dt.date         # the local calendar date MLB assigns to the game
S['local'] = pd.Series([u.tz_convert(VTZ[v]) for u, v in zip(S.utc, S.vid)], dtype=object)
S['tbd'] = S.tbd == 'yes'
S = S.sort_values('local', kind='stable').reset_index(drop=True)
S['gn'] = S.groupby(['hid', 'ld']).cumcount()+1
MONTHS = {'March-April': (3, 4), 'May': (5, 5), 'June': (6, 6), 'July': (7, 7), 'August': (8, 8), 'September': (9, 9)}
if S.ld.max().month > 9: MONTHS['September'] = (9, 10)

# ---- road legs, both directions
LEGM, LEGH, KNOWN = {}, {}, {}
for r in pd.read_csv(DATA/'road_legs.csv').itertuples():
    LEGM[r.from_venue_id, r.to_venue_id], LEGH[r.from_venue_id, r.to_venue_id] = r.miles, r.hours
    if r.old_miles == r.old_miles: KNOWN[frozenset((r.from_venue_id, r.to_venue_id))] = (int(r.old_miles), r.old_hours)

# ---- museums
MU = pd.read_csv(DATA/'museums.csv', keep_default_na=False)
LEFT = pd.read_csv(DATA/'museums_left_out.csv').values.tolist()
MUSEUMS_CHECKED = dt.date(2026, 12, 29)                   # change this when you re-check the museums
KINDS = ('museum', 'unconfirmed', 'appointment', 'outdoors', 'ask')

def day(d): return f'{d.day} {d:%b %Y}'

def validate():
    """Returns (problems, notes). Problems should stop a build; notes are things a person should look at."""
    bad, note = [], []
    if S[['home', 'away', 'venue']].isna().any().any(): bad.append('A game has a team or venue that is not in parks.csv.')
    dup = S.duplicated(['hid', 'utc']).sum()
    if dup: bad.append(f'{dup} duplicate games.')
    n = S.groupby('home').size()
    if len(S) != 2430: note.append(f'{len(S)} games, not 2,430.')
    for t, k in n[n != 81].items(): note.append(f'{t}: {k} home games, not 81.')
    two = pd.concat([S[['home', 'ld', 'venue']].set_axis(['t', 'ld', 'v'], axis=1), S[['away', 'ld', 'venue']].set_axis(['t', 'ld', 'v'], axis=1)])
    for (t, d), k in two.groupby(['t', 'ld']).v.nunique().items():
        if k > 1: bad.append(f'{t} is at two ballparks on {d}.')
    miss = [(a, b) for a in V for b in V if a != b and (a, b) not in LEGM]
    if miss: bad.append(f'{len(miss)} ballpark pairs have no road leg.')
    for r in MU.itertuples():
        if r.ballpark not in LABEL.values(): bad.append(f'{r.museum}: unknown ballpark "{r.ballpark}".')
        if r.hours_kind not in KINDS: bad.append(f'{r.museum}: hours_kind must be one of {KINDS}.')
        for h in [r.hours]+[x.split(' = ')[1] for x in r.seasonal_hours.split(' | ') if x]:
            if h and not re.fullmatch(r'[0-6]+:(\?|[\d.]+-[\d.]+)(;[0-6]+:(\?|[\d.]+-[\d.]+))*', h): bad.append(f'{r.museum}: cannot read hours "{h}".')
        if r.proof.split(':')[0] not in ('Own site', 'Article', 'Listing'): bad.append(f'{r.museum}: proof must start with Own site, Article or Listing.')
        if not r.proof_url.startswith('http'): bad.append(f'{r.museum}: proof_url is missing.')
    for m in MU.museum[MU.museum.duplicated()]: bad.append(f'{m} is listed twice.')
    for l in set(LABEL.values())-set(MU.ballpark): bad.append(f'{l} has no museums.')
    return bad, note

if __name__ == '__main__':
    bad, note = validate()
    print(f'{len(S):,} games, {int(S.tbd.sum())} TBD, {S.ld.min()} to {S.ld.max()}, pulled {PULLED}; {len(V)} ballparks; {len(LEGM)} road legs; {len(MU)} museums')
    for x in note: print('NOTE   ', x)
    for x in bad: print('PROBLEM', x)
    sys.exit(bool(bad))

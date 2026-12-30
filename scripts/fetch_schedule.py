"""Pulls the season schedule from the MLB Stats API and reports what changed.

  python scripts/fetch_schedule.py             show the changes, write nothing
  python scripts/fetch_schedule.py --write     also update data/schedule.csv and save a change report
  python scripts/fetch_schedule.py --season 2028 --write    start a new season
  python scripts/fetch_schedule.py --file X    read a saved API response instead of the network
"""
import argparse, collections, datetime as dt, json, sys, urllib.request
import pandas as pd
from tripdata import ABBR, DATA, ID, META, PK, VENUE, VTZ

URL = 'https://statsapi.mlb.com/api/v1/schedule'
KNOWN = set(PK.venue_id)

def get(season):
    u = f'{URL}?sportId=1&season={season}&gameType=R&startDate={season}-03-01&endDate={season}-11-15'
    print('Fetching', u)
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'ballpark-trip-planner'}), timeout=120) as r:
        return json.load(r)

def parse(raw):
    """One row per game. A postponed game is listed under both dates; only the new date is kept."""
    rows, skipped, seen = [], [], {}
    for day in raw['dates']:
        for g in day['games']:
            st = g['status']['detailedState']
            if g.get('gameType', 'R') != 'R': continue
            who = f"{g['officialDate']} {g['teams']['away']['team']['name']} at {g['teams']['home']['team']['name']}"
            if st.startswith(('Postponed', 'Cancel')): skipped.append(f'{who}: {st}'); continue
            v = g['venue']['id']
            if v not in KNOWN: skipped.append(f"{who}: played at {g['venue']['name']} (venue id {v}), which is not in data/parks.csv"); continue
            t = g['gameDate']; mm = t[14:16]
            r = dict(game_pk=g['gamePk'], official_date=g['officialDate'], utc=t, tbd='yes' if g['status'].get('startTimeTBD') or mm == '33' else 'no',
                     home_id=g['teams']['home']['team']['id'], away_id=g['teams']['away']['team']['id'], venue_id=v, game_number=g.get('gameNumber', 1))
            seen[g['gamePk']] = r
    d = pd.DataFrame(seen.values())
    d['home'], d['away'], d['venue'] = d.home_id.map(ID), d.away_id.map(ID), d.venue_id.map(VENUE)
    return d.sort_values(['official_date', 'utc', 'home_id']).reset_index(drop=True), skipped

def when(r):
    if r.tbd == 'yes': return 'TBD'
    return pd.Timestamp(r.utc).tz_convert(VTZ[r.venue_id]).strftime('%I:%M %p').lstrip('0')

def compare(old, new):
    """Matches games on date, teams and game number, then reports adds, drops, new times and moved venues."""
    key = lambda d: {(r.official_date, r.away_id, r.home_id, r.n): r for r in d.assign(n=d.sort_values('utc').groupby(['official_date', 'away_id', 'home_id']).cumcount()+1).itertuples()}
    a, b = key(old), key(new); out = collections.defaultdict(list)
    nm = lambda r: f'{r.official_date} {ABBR[r.away]} at {ABBR[r.home]}'
    for k in sorted(set(a)-set(b)): out['Removed or moved off this date'].append(nm(a[k]))
    for k in sorted(set(b)-set(a)): out['Added or moved to this date'].append(f'{nm(b[k])}, {when(b[k])}')
    for k in sorted(set(a) & set(b)):
        x, y = a[k], b[k]
        if x.venue_id != y.venue_id: out['Different ballpark'].append(f'{nm(y)}: {x.venue} to {y.venue}')
        if when(x) != when(y): out['Start time set' if x.tbd == 'yes' else 'Start time changed'].append(f'{nm(y)}: {when(x)} to {when(y)}')
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); ap.add_argument('--file'); ap.add_argument('--season', type=int, default=META['season'])
    o = ap.parse_args(); raw = json.load(open(o.file)) if o.file else get(o.season)
    new, skipped = parse(raw); old = pd.read_csv(DATA/'schedule.csv'); fresh = o.season != META['season']; ch = {} if fresh else compare(old, new)
    if set(new.official_date.str[:4]) != {str(o.season)}: sys.exit(f'The response is not for the {o.season} season.')
    today = dt.date.today().isoformat(); n = new.groupby('home').size()
    L = [f'# New season: {o.season}', '', f'{len(new):,} games, {(new.tbd == "yes").sum()} start times TBD. This replaces the {META["season"]} schedule. Follow "New season" in docs/UPDATING.md.', ''] if fresh else [f'# Schedule changes, {META["pulled"]} to {today}', '', f'{len(old):,} games before, {len(new):,} now. {(old.tbd == "yes").sum()} start times were TBD, {(new.tbd == "yes").sum()} are now.', '']
    if len(new) != 2430 or (n != 81).any(): L += ['**Check this:** a full season is 2,430 games with 81 per home team. Not 81: ' + (', '.join(f'{t} {k}' for t, k in n[n != 81].items()) or 'none') + '.', '']
    if skipped: L += ['## Left out', ''] + [f'- {x}' for x in skipped] + ['']
    for k, v in ch.items(): L += [f'## {k} ({len(v)})', ''] + [f'- {x}' for x in v] + ['']
    if not ch and not fresh: L += ['No changes.', '']
    print('\n'.join(L if len(L) < 80 else L[:80]+[f'... {len(L)-80} more lines (all are in the saved report)']))
    if o.write:
        if len(new) < 2000: sys.exit('Refusing to write: fewer than 2,000 games came back.')
        raw_dir = DATA/'raw'/f'schedule_{today}'; raw_dir.mkdir(parents=True, exist_ok=True); json.dump(raw, open(raw_dir/'mlb_schedule.json', 'w'), separators=(',', ':'))
        new.to_csv(DATA/'schedule.csv', index=False); (DATA/'changes').mkdir(exist_ok=True); (DATA/'changes'/f'{today}.md').write_text('\n'.join(L))
        json.dump({'season': o.season, 'pulled': today, 'source': 'MLB Stats API', 'url': URL, 'games': len(new), 'tbd': int((new.tbd == 'yes').sum())}, open(DATA/'schedule_meta.json', 'w'), indent=2)
        print(f'Wrote data/schedule.csv, data/changes/{today}.md and the raw response. Next: python scripts/build_all.py')

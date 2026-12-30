# Sources

## Schedule
- **Source:** MLB Stats API, `https://statsapi.mlb.com/api/v1/schedule?sportId=1&season=2027&gameType=R`
- **Pulled:** Nov 21, 2026. The current pull date is always in `data/schedule_meta.json`.
- **Raw copy:** `data/raw/schedule_2026-11-21/`. These are headerless CSV extracts of the API response, pulled in pieces that overlap. Columns: home team id, official date, start time (UTC), away team id. In the `full_*` files the fifth column is the venue id. In `augsep1`, `may1` and `may2` the later columns are MLB's TBD flag, doubleheader code and game number. `augsep2` and `augsep3` have four columns.
- **Spot check:** on Dec 30, 2026 the live API was read for Jun 10, 2027. Its first game matched this data (Houston at Pittsburgh, 12:35 PM).
- **Not final:** 595 start times were TBD, and MLB can move games.
- **Known gap:** MLB sometimes shows a provisional time while still flagging the game as TBD. The first pull kept that flag in only 3 of its 13 files, and the build used only the :33 placeholder. So at least 23 times shown as firm are provisional: Detroit's home games from Aug 4 to Sep 19 (22 games) and the Yankees at Boston on Aug 7. There may be more. `fetch_schedule.py` reads the flag for every game, so the next update fixes this, and those games will be reported as changing to TBD.
- The first workbook used a user-supplied `mlb-2027-UTC.csv` (May, August and September; 21 clubs). It has been replaced by the API data, and the file itself isn't in this repo.

## Miles and drive times
- **Source:** OSRM table responses on OpenStreetMap roads, queried Nov 21, 2026. Map data © OpenStreetMap contributors, ODbL.
- **Raw copy:** `data/raw/osrm_2026-11-21/`. `idx` lists positions in the sorted list of venue ids. `D` rows are meters and `T` rows are seconds. The exact server address wasn't logged.
- `old_miles` and `old_hours` in `road_legs.csv` are the estimates from the original workbook (no longer in the repo), kept for comparison only.

## Map
- **Source:** Natural Earth (public domain), from `github.com/nvkelso/natural-earth-vector`: 10m North America roads, 50m states and provinces, 50m countries. Downloaded Dec 29, 2026.
- Ballpark coordinates were entered by hand from general knowledge, to about a city block. They only place dots and route lines; miles don't depend on them.

## Museums
- Found by web search on Dec 29, 2026. Every row in `data/museums.csv` has `proof`, `proof_url` and usually `website`.
- **Rule for inclusion:** a live website of its own, or a source dated 2026 that shows it open. Nothing was phoned or visited.
- **Religious museums are left out:** any whose subject is a religion, or that a religious group runs. The Buckland Museum of Witchcraft (Cleveland) is a deliberate exception.
- `proof` starts with one of three words, strongest first: **Own site**, **Article**, **Listing** (Yelp, Tripadvisor, directories).
- Listings can be wrong. San Francisco's Misalignment Museum was listed as open while its own site said it was closed to the public.
- Museums that failed the rule are in `data/museums_left_out.csv`, with the reason.
- Many hours were read in winter. Expect some to differ in baseball season.

# Updating

You need Python 3.10 or later. Run `pip install -r requirements.txt` once. LibreOffice is optional and only used to check the workbook's formulas.

## Online page (GitHub Pages)
**Address:** https://vegancheesesteak.github.io/mlb-trip-planner/

This uses Settings > Pages > Source: **GitHub Actions**. To publish by hand, open the Actions tab, choose **Publish web page** and select **Run workflow**.

- The page is public, even if the repo is private. A private repo also needs a paid GitHub plan.
- After that, each push to `main` that touches `site/`, `data/` or `scripts/` checks the data, rebuilds the page and publishes it. If the data has a problem, the last good page stays up.
- You can edit `data/museums.csv` on github.com and the online page follows. The workbook and zip in `dist/` don't: run `build_all.py` for those.

## New MLB schedule
1. `python scripts/fetch_schedule.py` lists what changed. Nothing is saved.
2. Read **Check this** and **Left out** in the output, if they appear:
   - *Postponed* games drop off their old date and appear on the new one.
   - *Times changing to TBD* are expected on the first update; see the known gap in [SOURCES.md](SOURCES.md).
   - *A venue not in parks.csv* is usually a special game at a neutral site. It's fine to leave out.
3. `python scripts/fetch_schedule.py --write` saves `data/schedule.csv`, the raw response and `data/changes/<date>.md`.
4. `python scripts/build_all.py` rebuilds and checks everything. It takes about a minute.
5. Open `site/index.html` and `dist/*.xlsx`, then commit.

If the script can't connect, save the API address in `docs/SOURCES.md` from a browser, adding `&startDate=2027-03-01&endDate=2027-11-15` (change the years to match the season). Then add `--file saved.json` to both commands.

Trips saved in a browser reload if all three games are still on the same dates. Otherwise the page picks a new trip.

## New season
1. `python scripts/fetch_schedule.py --season 2028` checks that MLB has the schedule. Add `--write` to save it. It replaces the old season in `data/schedule.csv`; the old one stays in git history.
2. Read the notes. A new or renamed ballpark needs the steps under "A ballpark moves or is added". Special games at other venues can be left out.
3. Recheck the museums. This is the slow part, because small museums close and change hours. Until you update `MUSEUMS_CHECKED`, the build prints a note, and the page shows a warning when the check is from two or more calendar years before the season.
4. `python scripts/build_all.py`, then commit. Files in `dist/` are named by season, so last year's stay until you delete them.

These follow the season by themselves: the page header, calendar limits, opening dates (the second Thursday of June, for 11 days), US holidays, and the workbook's titles and date limits. Dates, trips and picks saved in someone's browser are dropped when the season changes; their other settings stay.

## Museums
Edit `data/museums.csv`; the format is in [METHODS.md](METHODS.md). Order matters: the first three for each ballpark show in the Excel planner. Update `MUSEUMS_CHECKED` in `scripts/tripdata.py`, then build. Recheck hours close to the trip.

## A ballpark moves or is added
1. Edit `data/parks.csv`, with MLB's venue id.
2. Add its rows to `data/road_legs.csv`, in both directions. OSRM's table service gives meters and seconds.
3. `python scripts/map_routes.py` (downloads about 90 MB)
4. `python scripts/build_all.py`

## Good to know
- The workbook opens with blank formula results in viewers that can't calculate. Excel fills them in. The copy committed on Dec 30, 2026 already has them.
- The online copy on claude.ai is separate. Changes here don't reach it until its files are replaced with the ones in `site/`.
- The five sample trips at the top of the page are the `PRE` list in `site/index.html`.

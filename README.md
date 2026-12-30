# MLB Road Trip Planner

Plans a driving trip to three MLB ballparks (currently the 2027 season), with odd museums along the way. It produces:

- **Web page:** https://vegancheesesteak.github.io/mlb-trip-planner/ (source in `site/`; you can also double-click `site/index.html`)
- **Excel planner:** `dist/2027_MLB_all_ballparks_with_quirky_museums.xlsx`
- **Zip of the web page:** `dist/2027-ballpark-road-trip.zip`

Current data: schedule pulled Nov 21, 2026 (2,430 games, 595 start times still TBD) and 167 museums checked Dec 29, 2026.

## Update the schedule

```
pip install -r requirements.txt
python scripts/fetch_schedule.py            # shows what changed, writes nothing
python scripts/fetch_schedule.py --write    # saves the new schedule and a change report
python scripts/build_all.py                 # rebuilds the page, workbook and zip, then checks them
git add -A && git commit -m "Update schedule"
```

Pushing to `main` also republishes the online page.

Details and other kinds of update: [docs/UPDATING.md](docs/UPDATING.md).

## What's where

| Path | What it is |
|---|---|
| `data/schedule.csv` | One row per game. Written by `fetch_schedule.py` |
| `data/museums.csv` | Museums, hours, links and proof. Edit by hand |
| `data/museums_left_out.csv` | Museums that were closed or couldn't be verified |
| `data/parks.csv` | Ballparks, time zones and coordinates |
| `data/road_legs.csv` | Miles and hours between every pair of ballparks |
| `data/changes/` | A change report for each schedule update |
| `data/raw/` | Original responses, untouched |
| `scripts/` | Everything that builds or checks the outputs |
| `site/` | The web page. `site/data/` is generated, so don't edit it |
| `.github/workflows/` | Publishes the web page on each push |
| `archive/` | Earlier workbooks, in order. `1-` is the original starting file |
| `docs/` | [Sources](docs/SOURCES.md), [methods](docs/METHODS.md), [updating](docs/UPDATING.md) |

Edit files in `data/`, never the outputs. The next build overwrites the outputs.

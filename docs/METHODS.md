# Methods

## Dates and times
- Every date and time is local to the ballpark. The date is MLB's `officialDate`.
- A start time is **TBD** if MLB flags it, or if its placeholder minute is :33 (for example 07:33 UTC). The Nov 21, 2026 data used only the :33 test; see the known gap in [SOURCES.md](SOURCES.md).
- The A's have two stops: Sacramento, and Las Vegas for the games MLB lists there.

## Workbook itineraries (`scripts/itineraries.py`)
For every set of three ballparks, in every month (late March joins April), it keeps one set of dates.
1. **Spacing:** games 1 to 3 days apart ("Back-to-back OK"), and separately 2 to 4 days apart ("Rest day required").
2. **Feasible:** game start + 3 hours + drive time is no later than the next game start. A TBD game counts as 7:10 PM when leaving it and 1:10 PM when arriving at it.
3. **Choice:** lowest total drive time, then shortest trip, then earliest date.

There is no limit on driving. Filters in the planner apply one.

## Web page (`site/index.html`)
The page searches live, so it finds more trips than the workbook.
- It tries all orders of each three ballparks and takes the shortest drive that has workable dates. Games are as far apart as you ask, or up to 2 days more.
- **Drive day:** the day before the next game, or earlier when the drive is over 10 hours. With games on consecutive days, it's the morning of the second game.
- **Daytime drives only:** leaving at the chosen hour must get you there 30 minutes before first pitch. A TBD game counts as 1:10 PM. Turned off, the workbook's feasibility rule also counts.
- **Three different cities** leaves out trips with two ballparks under 35 miles apart.
- **Museum fits:** at least one open hour outside the time from 1 hour before first pitch to 3 hours 15 minutes after, and after you arrive in town. TBD games block no time.
- US holidays are worked out from the year. They're flagged but don't change the hours shown.

## Miles, hours and the map line
- Miles are OSRM meters ÷ 1,609.344, rounded to a whole mile. Hours are rounded to 0.1. Each direction is separate. They assume no traffic, stops or border waits.
- The red line is computed separately: the fastest path over Natural Earth highways, at assumed speeds of 67 mph for freeways, 52 primary, 42 secondary, 33 other paved and 18 unpaved. It's for looking at, not navigating. Half of the lines are within about 1% of the OSRM miles. The worst is 14% longer.

## Museum hours format (`data/museums.csv`)
- `hours`: days, a colon, then open and close on a 24-hour clock. Separate groups with semicolons. 0 is Sunday and 6 is Saturday. `2345:10-16;0:12-17.5` means Tuesday to Friday 10 to 4, Sunday 12 to 5:30. Use `?` when it opens that day but the times are unknown.
- `hours_kind`: `museum` (from the museum, or matching it), `unconfirmed` (a guide, a listing or an off-season page; the page says "Call first"), `appointment`, `outdoors` or `ask` (no reliable hours found).
- `season`: `05-01/09-30` means closed outside those dates. `memorial/labor` means Memorial Day to Labor Day, worked out for each season.
- `seasonal_hours`: `06-01/08-31 = 0123456:20-24`. Separate entries with ` | `.

## Checks (`scripts/verify.py`)
- The schedule has known teams and venues, no duplicates, and no team in two ballparks on one day. It notes any count other than 2,430 games and 81 per home team.
- Every itinerary is retested against the rules above by separate code.
- The web page's data matches `data/`.
- If LibreOffice is installed, the workbook is recalculated, has no formula errors, and its match count agrees with a separate count.

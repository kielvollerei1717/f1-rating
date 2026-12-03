# F1 Driver Ratings — Project Log

Data-driven driver & constructor ratings for F1 **1950–2026**. Built from race results only, no expert votes.

**Live:** https://kielvollerei1717.github.io/f1-rating/
**Repo:** https://github.com/kielvollerei1717/f1-rating

## Status

| Component | State |
|---|---|
| Model (Bradley–Terry fit) | ✅ done |
| 695 drivers + 947 car-seasons (1950–2026) | ✅ done |
| Static site | ✅ done |
| GitHub Pages + auto-update | ✅ live |
| Weekly auto re-fit (f1db release) | ✅ scheduled |
| Telemetry integration | ❌ not available for this span (no structured public data before 2018) |
| Driver bio (karting / WEC / GT / MotoGP / Dakar) | ✅ done (Wikipedia cache; rest via CI) |
| Auto-update ~2 days after race day | ✅ scheduled (Mon 09:00 UTC) |
| Per-race log (grid, gap, pits, FL, DNF cause) | ✅ done — driver card + Races tab |
| Sprint-race results & per-driver sprint record | ✅ done |
| Full F1 history 1950+ (all-time ratings) | ✅ done |
| Fastest-lap leaderboard | ⏳ not yet |
| Public JSON API endpoint | ⏳ not yet |

## Data

- **Source:** [f1db](https://github.com/f1db/f1db) SQLite, latest release `v2026.22.0`. 1,160 races, 695 drivers, 947 car-seasons.
- **Window:** every classified race start **1950–2026** (the whole F1 World Championship).
- **What a "start" is:** a row with a grid or laps. DNQ / DNPQ / DNS rows (~1,600) are entries, not starts — counting them inflated careers (Tarquini 78 "starts" → 38 real).
- **Shared drives** (driver took over a teammate's car, 89 cases almost all pre-1960): kept as one row per driver, the position they are credited with.
- **Indianapolis 500 (1950–60) excluded** from the model and the log: it counted for the championship but was run to USAC rules with roadsters, and 103 of its entrants never drove an F1 car.
- **No telemetry** in this span. Fastest-lap time is the finest public granularity; treated as a race outcome, not a performance input.

## Model

Pairwise Bradley–Terry (Elo family). Every race finish is a duel against every other classified finisher in the same race:

```
logit P(i beats j) = (driver_i − driver_j) + (car_i − car_j)
```

Car effect cancels inside a team, so teammate duels isolate driver skill; cross-team results isolate car strength. Joint fit over **115,746 duels**; calibrated priors `N(0, 0.65²)` skill, `N(0, 0.50²)` car; converged logloss **0.415** (written to `ratings.json`, printed on the Method tab).

Era-fairness: every driver's skill is also measured as a **z-score against the field of their own seasons**, so a 1955 Maserati driver and a 2026 Red Bull driver are judged against their own peers, not against each other.

### OVR formula (0–100)

| Component | Weight |
|---|---|
| Career Elo (percentile) | 23% |
| Peak Elo (best rolling 3-season) | 16% |
| Consistency (finish-rate + top-10 rate) | 13% |
| Era-relative z | 13% |
| Excess over average car, era-normalized | 11% |
| Teammate H2H (quali + race) | 9% |
| Era-normalized points (per season, divided by champion's haul) | 9% |
| Raw points per start | 3% |
| Podium rate | 3% |

Deliberately absent: career length, start count, season count. Volume is not a rating input.

### Provisional flag

`PROV` badge when `<10 starts` (small sample) or debut in the last two seasons (early career). It is a caution, not a penalty. 354 of 695 flagged.

## What's on the page

- **Drivers** tab — 695 cards, sortable (career/peak/Elo/wins/titles/starts/points), filter by decade (1950s–2020s), nation, search. Each row shows career points and the era-fair yearly share. Click a card: season trajectory, rating & machinery, consistency, **honours & rates**, a **per-season points table**, **sprint record** (2021+), style tags, full H2H vs every teammate, full career record, a **race log** (every grand prix, newest first: grid, places gained, gap, pit stops, fastest lap, retirement cause — click a row to open that race) and a **season form** table aggregated from the same log. **VS button** on each card.
- **Races** tab — all 1,160 grands prix 1950–2026, newest first, searchable and filterable by season. Each row shows the podium; open for the full classification and, on sprint weekends, the sprint result. Clicking a driver name opens their card.
- **Cars** tab — all 947 constructor-seasons, searchable/filterable, unclassified ones (Simtek 1994, Forti 1995–96, Minardi 1996–98, …) marked **NC**.
- **VS** tab — pick any two drivers (or use a card's VS button). Side-by-side rating, peak, car, excess, consistency, points, confidence, full record, style tags, and head-to-head if they were teammates.
- **Seasons** tab — one year's field, ranked by championship position, car-adjusted skill or points, plus that season's machinery.
- **Method** tab — what each column means, what does *not* decide the ranking, who is rated, limits, source.

## Navigation

Keyboard: `1`–`6` switch tabs, `/` focus search, `Esc` close detail. Theme button cycles system → light → dark (persisted in `localStorage`). Share button copies a deep link carrying the current tab, `?v=<driver>` and/or `?y=<season>`.

**Fully static.** No backend, no build step, no runtime dependency beyond `data.js`, `races.js` and the Google Fonts stylesheet — everything runs in the browser, so GitHub Pages hosting works unchanged.

## Key results (as of last run)

Top career OVR (all-time, 1950–2026):

1. Fangio 98.0
2. Verstappen 97.7
3. Clark 97.5
4. Stewart 97.0
5. Ascari 96.9
6. Alonso 96.6
7. Prost 96.4
8. Schumacher 96.4
9. Farina 96.4
10. Perin 95.9

Top car: 2011 Red Bull (Elo 2049).
Bottom: pay-driver era backmarkers (Charlton, Seidel, De Villota, Niemann) — expected, sanity check passes.

## Run locally

```
pip install -r requirements.txt
python update.py       # downloads latest f1db, re-fits, regenerates data.js + races.js
start index.html       # or python -m http.server
```

## Auto-update

`.github/workflows/update.yml`:

- **Schedule:** Mondays 09:00 UTC — ~2 days after the Sunday race weekend, giving FIA time to post penalties and the official classification to f1db.
- **Manual:** GitHub → *Actions* → *Run workflow*.
- **What it does:** `update.py` (f1db → ratings.json, with GITHUB_TOKEN auth) → `bio.py` (Wikipedia → bios.json, 695 drivers) → `prep.py` (ratings + bios → data.js) → `racelog.py` (per-race log → races.js) → commit diff → Pages auto-deploy.
- **Note:** bio.py runs in CI because the local IP gets Wikipedia-throttled. The Actions runner has a separate IP.

## Known issues / next steps

- **No telemetry** for 1990–2018 (data does not exist publicly in structured form). FastF1 / OpenF1 can add 2018+ lap telemetry as a separate layer.
- **Bio coverage** is partial on the live site; CI tops up ~40 drivers per weekly run.
- **JSON API** could be exposed via GitHub Pages + a static JSON endpoint (already there as `ratings.json`) or a serverless function.
- **f1db release lag** — ratings track f1db, not live F1. Between releases the site is static.
- **Pre-1994 race log** — gaps and pit-stop counts are sparse; cells stay blank rather than being guessed.

## Files

| File | Role |
|---|---|
| `index.html` | static site (all UI, incl. Races tab + race log) |
| `data.js` | trimmed driver + car data (1.6 MB) |
| `races.js` | per-race result log, 1,160 GP + 30 sprints (~115 KB gzip) |
| `ratings.json` | full model output (~1.3 MB) |
| `model.py` | fit pipeline (1950–2026) |
| `prep.py` | trim model output → `data.js` |
| `racelog.py` | export per-race log → `races.js` (from the same f1db release) |
| `update.py` | f1db fetch + rebuild (model + race log) |
| `bio.py` | Wikipedia bio scraper (karting, WEC, GT, MotoGP, Dakar) |
| `check.py` | self-check: page/payload contract + run invariants (CI gate) |
| `bios.json` | cached driver bios (committed, regenerated weekly) |
| `.github/workflows/update.yml` | weekly auto-update |

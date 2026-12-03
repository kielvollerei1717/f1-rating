# F1 Driver Ratings (1950–2026)

Data-driven driver and constructor ratings built from every classified race finish in **f1db** (`v2026.22.0`). No expert votes, no reputation.

**[Live site](https://kielvollerei1717.github.io/f1-rating/)**

## Model

Every race finish is turned into pairwise duels against all other classified finishers of the same race. A joint Bradley–Terry (Elo-family) model fits a skill parameter per driver and a car strength per `(constructor, year)`:

```
logit P(i beats j) = (driver_i - driver_j) + (car_i - car_j)
```

Teammates drive the same car, so `car_i - car_j = 0` inside a team — teammate duels isolate driver skill; cross-team results isolate car strength.

- **695 drivers** — every driver who took a race start 1950–2026 (`<10` starts or debuted in the last 2 seasons flagged `PROV`)
- **947 car-seasons** (including unclassified/zero-point teams marked `NC`)
- **115,746 race duels** across 1,160 races
- Career length / race count is deliberately excluded from the rating formula

Two rules keep the record honest, both applied in `model.py` and `racelog.py` alike:

- **A start is a start.** Rows with no grid and no laps are DNQ / DNPQ / DNS — 1,600 of them — and are not counted.
  (Counting them inflated careers; Tarquini showed 78 "starts" for 38.)
- **Shared drives count once.** When a driver took over a teammate's car (89 cases, almost all pre-1960) they hold
  two rows for the same race; the one they are credited with is kept.
- **The Indianapolis 500 is excluded** for 1950–60. It counted for the World Championship but was run to USAC rules
  with roadsters; 103 of its entrants never drove an F1 car.

## Pages

- **Drivers** — sortable leaderboard; open a card for the season trajectory, rating & machinery, honours,
  a per-race log (grid, places gained, gap, pit stops, fastest lap, retirement cause) and the teammate head-to-head.
- **Races** — every grand prix 1950–2026, newest first; open one for the full classification and, on sprint weekends, the sprint result.
- **Cars** — all 947 constructor-seasons, searchable.
- **VS** — any two drivers side by side (metric winners highlighted, teammate H2H where they shared a car).
- **Seasons** — the field for any one year, car-adjusted skill.
- **Method** — what each column means, and what deliberately does not decide the ranking.

## Auto-update

GitHub Actions (`.github/workflows/update.yml`) runs every Monday at 09:00 UTC (or manually via **Actions → Run workflow**): fetches the latest [f1db](https://github.com/f1db/f1db) SQLite release, re-fits `model.py`, regenerates `data.js` + `races.js`, commits any diff, and deploys to GitHub Pages.

## Run locally

```bash
pip install -r requirements.txt
python update.py   # downloads latest f1db release and rebuilds data.js + races.js
```

Then open `index.html` (or serve the folder with `python -m http.server`). To rebuild only the race log
against an existing database: `python racelog.py path/to/f1db.db races.js`.
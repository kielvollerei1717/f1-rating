"""Emit races.js — the per-race result log the page reads for driver history.

Nothing here feeds the rating model: model.py reads only finishing order, grid and
retirement. This file exists so a driver's card can show *which* races made up the
record, in order, with the detail the DB already holds but the rating ignores
(grid, gap to the winner, pit stops, fastest lap, retirement cause).

Compact on purpose: driver and constructor names live once in data.js; here every
entry is an index into those lists.
"""
import json, os, re, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\kielz\f1db-data\x\f1db.db'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'races.js')
Y0, Y1 = 1950, 2026
# see model.py: the 1950-60 Indianapolis 500 was a USAC roadster race, not an F1 one,
# and a row with no grid and no laps is a DNQ/DNPQ/DNS - an entry, never a start.
INDY = "and r.grand_prix_id <> 'indianapolis'"
START = "and (d.race_grid_position_number is not null or d.race_laps is not null)"

con = sqlite3.connect(DB)
cur = con.cursor()

drivers = sorted({r[0] for r in cur.execute(
    f"""select d.driver_id from race_data d join race r on r.id=d.race_id
       where d.type='RACE_RESULT' and r.year between ? and ? {INDY} {START}""", (Y0, Y1))})
cons = sorted({r[0] for r in cur.execute(
    f"""select d.constructor_id from race_data d join race r on r.id=d.race_id
       where d.type='RACE_RESULT' and r.year between ? and ? {INDY} {START}""", (Y0, Y1))})
DI = {k: i for i, k in enumerate(drivers)}
CI = {k: i for i, k in enumerate(cons)}

CLEAN = re.compile(r'[^A-Za-z0-9 ,./()\-+]')


def gap(v, laps):
    """gap to the winner as one int: 0 = winner, +ms behind, -n = n laps down."""
    if laps:
        return -int(laps)
    if not v:
        return 0
    v = str(v).strip()
    if v.startswith('+'):
        v = v[1:]
    p = v.split(':')
    try:
        if len(p) == 3:
            return int((int(p[0]) * 60 + int(p[1])) * 1000 + float(p[2]) * 1000)
        if len(p) == 2:
            return int(int(p[0]) * 60000 + float(p[1]) * 1000)
        return int(float(v) * 1000)
    except ValueError:
        return 0


def reason(s):
    if not s:
        return None
    s = CLEAN.sub('', s).strip()
    return (s[:24] or None)


races = {}
best = {}
seen = set()
for r in cur.execute(
        f"""select d.race_id, r.year, r.round, r.date, r.grand_prix_id,
                  d.driver_id, d.constructor_id, d.position_number, d.position_text,
                  d.race_grid_position_number, d.race_positions_gained, d.race_gap,
                  d.race_gap_laps, d.race_points, d.race_fastest_lap, d.race_pit_stops,
                  d.race_reason_retired
           from race_data d join race r on r.id=d.race_id
           where d.type='RACE_RESULT' and r.year between ? and ? {INDY} {START}
           order by r.year, r.round, d.position_display_order""", (Y0, Y1)):
    # shared drive: keep the row the driver is credited with (see model.py)
    k = (r[0], r[5])
    rank = (r[7] is None, r[9] is None)
    if k in best and best[k] <= rank:
        continue
    best[k] = rank
    if k in seen:
        races[r[0]]['o'] = [e for e in races[r[0]]['o'] if e[0] != DI[r[5]]]
    seen.add(k)
    e = races.setdefault(r[0], {'id': r[0], 'y': r[1], 'rd': r[2], 'd': r[3], 'gp': r[4], 'o': []})
    # position_number is the classified finish; null => retired or unclassified.
    # position_text then carries DNF / DSQ / a number (ran, not classified) / 'NC'.
    pos, txt = r[7], (r[8] or '').strip()
    e['o'].append([
        DI[r[5]], CI[r[6]],
        pos if pos is not None else '',         # classified finish position
        r[9],                                   # grid
        r[10],                                  # places gained (grid -> flag)
        gap(r[11], r[12]),                      # 0 = winner, +ms behind, -n laps down
        None if r[13] in (None, 0, 0.0) else r[13],   # points
        1 if r[14] else 0,                      # fastest lap
        r[15],                                  # pit stops
        None if pos is not None else
        (txt if txt and not txt.isdigit() else 'NC'),  # status
        reason(r[16]),                          # retirement cause, when recorded
    ])

# sprints: same shape, its own list so the main log stays a single format
sprints = {}
for r in cur.execute(
        f"""select d.race_id, d.driver_id, d.constructor_id, d.position_number,
                  d.position_text, d.race_grid_position_number, d.race_points,
                  d.race_reason_retired
           from race_data d join race r on r.id=d.race_id
           where d.type='SPRINT_RACE_RESULT' and r.year between ? and ? {INDY} {START}
           order by r.year, r.round, d.position_display_order""", (Y0, Y1)):
    e = sprints.setdefault(r[0], [])
    pos, txt = r[3], (r[4] or '').strip()
    e.append([DI[r[1]], CI[r[2]],
              pos if pos is not None else '',
              r[5],
              r[6],
              None if pos is not None else (txt if txt and not txt.isdigit() else 'NC'),
              None if r[6] in (None, 0, 0.0) else 1])   # last = scored

out = {'drivers': drivers, 'cons': cons,
       'races': [[v['id'], v['rd'], v['y'], v['gp'], v['d'], v['o']] for v in
                 sorted(races.values(), key=lambda v: (v['y'], v['rd']))],
       'sprints': sprints}
txt = json.dumps(out, separators=(',', ':'), ensure_ascii=False)
open(OUT, 'w', encoding='utf-8').write('window.F1RACES=' + txt + ';')
print(f'{OUT}: {len(txt)//1024} KB, {len(out["races"])} races, '
      f'{sum(len(v["o"]) for v in races.values())} entries, {len(sprints)} sprint races')
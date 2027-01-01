# Progress

## Status
Merged into `main`: M1-M6, S1 (clash check), S4-S6 (change and delete),
multi-day fixed events, alternative timetables (M4) and one-off events (M6,
saved for the current week only, overnight allowed). 220 tests pass
(29 Dec 2026). I'm on `main`, clean, nothing uncommitted.

Menu: 1 fixed, 2 flexible, 3 one-off, 4 generate, 5 change/delete,
6 delete all, 7 quit. Run with `python -m auto_schedule`.

## In progress
S3 (set your own day start/end) is planned but no code written yet. Waiting for
the OK and two answers (below), then branch `feature/day-settings`.

Proposed plan: new menu option for day start and end (Enter keeps the current
value; defaults 07:00 and 22:00), saved in `data/settings.json`; the scheduler
only places flexible events inside that range (45-minute gaps still apply).
Fixed and one-off events outside the day still show and still block time.
Touches events.py (check), storage.py (load/save settings), scheduler.py
(`DAY_START`/`DAY_END` become passed-in values with those defaults), cli.py,
and tests. Suggested menu: add it as 7 and make quit 8, so the numbers of the
options already in use don't change (or a tidier order with a bigger renumber).

Questions to answer:
1. Should "delete all events" also reset day start/end? (I suggested no: it is
   a setting, not an event.)
2. Is a minimum day length of one hour fine?

## Remaining for v1 (suggested order, one branch each)
1. S3: set your own day start/end (see above).
2. S2: say by how much time the week is over when events don't fit.
3. S7: more than one preferred time window per flexible event.
4. C5: export the timetable as a .ics file (for Google Calendar / phone).
Then: polish and a real-week trial.

## To do later
- Saving an accepted timetable and a "view accepted timetable" menu option were
  deferred in M4 (accepting currently just returns to the menu).
- Could items not chosen yet: colours (C2), live timetable (C1), hopefuls (C3),
  meal slots (C4), preferred days (C6).
- Grid: label each box edge line with its own time (e.g. 13:00 on the bottom
  of a lecture); right now the labels are on the rows, not the edges.
- A one-off ending exactly at 00:00 is drawn as ending at 23:59.
- Add what I found hard to the clash-check, multi-day, delete-all,
  change/delete, M4 and M6 entries in LEARNING.md.
- Mention that I used AI (README and/or the Week 1 pull request description).

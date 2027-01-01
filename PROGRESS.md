# Progress

## Status
Merged into `main`: M1-M6, S1, S4-S6, multi-day fixed events, alternative
timetables and one-off events (saved for the current week only).
S3 (your day start/end) is built on `feature/day-settings`; 256 tests pass
(1 Jan 2027). Not yet committed or pushed (PROGRESS.md was committed alone).

Menu: 1 fixed, 2 flexible, 3 one-off, 4 generate, 5 change/delete,
6 delete all, 7 set day start/end, 8 quit. Run with `python -m auto_schedule`.

## In progress
S3: try it (option 7, set 20:00-23:00, generate), then commit, push, merge.
Then S2, then S7 (plans were given; ask for a fresh OK before each).

## Remaining for v1 (suggested order, one branch each)
1. S2: say by how much time the week is over when events don't fit.
2. S7: more than one preferred time window per flexible event.
3. C5: export the timetable as a .ics file (for Google Calendar / phone).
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

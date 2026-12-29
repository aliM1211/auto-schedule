# Progress

## Status
Merged into `main`: M1, M2, M3, M5, S1 (clash check), S4-S6 (change and delete),
multi-day fixed events, M4 (alternative timetables). M6 (one-off events, saved
for the current week only, overnight allowed) is built on
`feature/one-off-events`; 220 tests pass (29 Dec 2026). Menu is now 1 fixed, 2 flexible, 3 one-off, 4 generate,
5 change/delete, 6 delete all, 7 quit.

## In progress
M6: try it (add an overnight shift, generate, delete it), then commit, push, merge.

## Remaining for v1 (suggested order, one branch each)
1. S3: set your own day start/end (the scheduler uses 07:00-22:00 for now).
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
- Add what I found hard to the clash-check, multi-day, delete-all and
  change/delete entries in LEARNING.md.
- Mention that I used AI (README and/or the Week 1 pull request description).

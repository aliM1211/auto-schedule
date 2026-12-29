# Progress

## Status
Merged into `main`: M1, M2, M3, M5, S1 (clash check), S4-S6 (change and delete),
multi-day fixed events. M4 (alternative timetables) is built on
`feature/alternatives`; 173 tests pass (29 Dec 2026).

## In progress
M4: try it, then commit, push and merge.

## Remaining for v1 (suggested order, one branch each)
1. M6: one-off events for this week, including overnight ones (not saved).
   Next planning question: should one-offs also be changeable/deletable one by
   one, and should they warn when they clash with a fixed event?
2. S3: set your own day start/end (the scheduler uses 07:00-22:00 for now).
3. S2: say by how much time the week is over when events don't fit.
4. S7: more than one preferred time window per flexible event.
5. C5: export the timetable as a .ics file (for Google Calendar / phone).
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

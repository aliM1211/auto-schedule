# Progress

## Status
M1, M2 and M5 are merged into `main`. M3 (timetable) is built on
`feature/timetable`: the grid is committed, the scheduler is written but not
yet committed; 121 tests pass (27 Dec 2026). Overlapping fixed events are still
accepted (S1, not built yet).

## In progress
M3: try "Generate timetable" with real events, then commit stage 2, push and
merge the branch.

## Next step
Agreed order, one branch each:
1. Clash check for fixed events (S1): show both events, user changes the times
   or discards; touching events are not a clash. Also warn, with a Y/N to add
   anyway, when a flexible event's name already exists.
2. One fixed event on several days (e.g. "Monday and Thursday"), same time,
   saved as one event per day.
3. Edit and delete events (S4-S6), each occurrence on its own.
4. M4 (alternative timetable), then `.ics` export (C5), one-off events (M6),
   multiple windows (S7), day start/end setting (S3; the scheduler uses
   07:00-22:00 for now).

## To do later
- Grid: label each box edge line with its own time (e.g. 13:00 on the bottom
  of a lecture); right now the labels are on the rows, not the edges.
- Scheduler: "by how much time the week is over" (S2) is not reported yet; it
  only says how many times each event was placed.
- Mention that I used AI (README and/or the Week 1 pull request description).

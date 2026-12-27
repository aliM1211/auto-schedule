# Progress

## Status
M1, M2 and M5 are merged into `main`. M3 stage 1 (the week grid with fixed
events) is built on `feature/timetable`; 107 tests pass (27 Dec 2026).
Overlapping fixed events are still accepted (S1, not built yet).

## In progress
M3 stage 1: commit, push and merge the grid.

## Next step
M3 stage 2: the scheduler (`scheduler.py`) places flexible events around fixed
ones and the grid shows them with a `*`. Rules: your day is 07:00-22:00 for now,
45 minutes between a flexible event and any other event, spread across days by
picking the day with the most free time left, respect the preferred window,
report events that don't fit.
After that: M4 (alternatives), then `.ics` export (C5), one-off events (M6),
multiple windows (S7), edit and delete (S4-S6).

## To do later
- Grid: label each box edge line with its own time (e.g. 13:00 on the bottom
  of a lecture); right now the labels are on the rows, not the edges.
- Mention that I used AI (README and/or the Week 1 pull request description).

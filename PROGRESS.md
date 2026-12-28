# Progress

## Status
M1, M2, M3, M5 and S1 (clash check) are merged into `main`. One fixed event on
several days is built on `feature/multi-day-events`; 150 tests pass (28 Dec 2026).

## In progress
Multi-day fixed events are pushed on `feature/multi-day-events`. Still to do:
open the pull request, merge it, then `git switch main` and `git pull`.

## Next step
Agreed order, one branch each:
1. ~~One fixed event on several days~~ built (one saved event per day, the
   clash check runs for each day).
2. Delete all events (S5): menu option with a Y/N question that shows the
   counts; quit moves to 5. Branch `feature/delete-all`.
3. Edit and delete single events (S4-S6), each occurrence on its own.
3. M4 (alternative timetable), then `.ics` export (C5), one-off events (M6),
   multiple windows (S7), day start/end setting (S3; the scheduler uses
   07:00-22:00 for now).

## To do later
- Grid: label each box edge line with its own time (e.g. 13:00 on the bottom
  of a lecture); right now the labels are on the rows, not the edges.
- Scheduler: "by how much time the week is over" (S2) is not reported yet; it
  only says how many times each event was placed.
- Add what I found hard to the 27 Dec clash-check entry in LEARNING.md.
- Mention that I used AI (README and/or the Week 1 pull request description).

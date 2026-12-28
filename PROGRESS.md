# Progress

## Status
M1, M2, M3, M5, S1 (clash check), multi-day fixed events and S5 (delete all)
are merged into `main`. Changing and deleting single events (S4, S6) is built on
`feature/change-delete`; 166 tests pass (28 Dec 2026).

## In progress
Change/delete one event is pushed on `feature/change-delete`. Still to do: open
the pull request, merge it, then `git switch main` and `git pull`.

## Next step
Agreed order, one branch each:
1. M4 (alternative timetable), then `.ics` export (C5), one-off events (M6),
   multiple windows (S7), day start/end setting (S3; the scheduler uses
   07:00-22:00 for now).

## To do later
- Grid: label each box edge line with its own time (e.g. 13:00 on the bottom
  of a lecture); right now the labels are on the rows, not the edges.
- Scheduler: "by how much time the week is over" (S2) is not reported yet; it
  only says how many times each event was placed.
- Add what I found hard to the clash-check, multi-day and delete-all entries in
  LEARNING.md.
- Mention that I used AI (README and/or the Week 1 pull request description).

# Progress

## Status
M1, M2, M3, M5, S1 (clash check) and multi-day fixed events are merged into
`main`. Delete all events (S5) is built on `feature/delete-all`; 153 tests pass
(28 Dec 2026).

## In progress
Delete all is pushed on `feature/delete-all`. Still to do: open the pull
request, merge it, then `git switch main` and `git pull`.

## Next step
Agreed order, one branch each:
1. Edit and delete single events (S4, S6), each occurrence on its own.
2. M4 (alternative timetable), then `.ics` export (C5), one-off events (M6),
   multiple windows (S7), day start/end setting (S3; the scheduler uses
   07:00-22:00 for now).

## To do later
- Grid: label each box edge line with its own time (e.g. 13:00 on the bottom
  of a lecture); right now the labels are on the rows, not the edges.
- Scheduler: "by how much time the week is over" (S2) is not reported yet; it
  only says how many times each event was placed.
- Add what I found hard to the clash-check and multi-day entries in LEARNING.md.
- Mention that I used AI (README and/or the Week 1 pull request description).

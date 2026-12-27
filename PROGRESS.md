# Progress

## Status
M1, M2, M3 and M5 are merged into `main` (the timetable works). The clash check
(S1) is built on `feature/clash-check`; 134 tests pass (27 Dec 2026).

## In progress
Clash check is tested and pushed on `feature/clash-check`. Still to do: open
the pull request on GitHub and merge it, then `git switch main` and `git pull`.

## Next step
Agreed order, one branch each:
1. ~~Clash check for fixed events (S1)~~ built; flexible names already in use
   ask "Add anyway?".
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

# Progress

## Status
Merged into `main`: M1-M6, S1-S6 and multi-day fixed events, alternative
timetables, one-off events, day start/end, "how much the week is over" with
reasons. S7 (several preferred times per flexible event, up to 2) is built on
`feature/multiple-windows`; 315 tests pass (1 Jan 2027), not yet committed.
That completes every Should item.

Menu: 1 fixed, 2 flexible, 3 one-off, 4 generate, 5 change/delete,
6 delete all, 7 set day start/end, 8 quit. Run with `python -m auto_schedule`.

## In progress
S7: try it (add an event with two preferred times, change it, generate), then
commit, push, merge. Saved flexible events with one preferred time still load
and are rewritten in the new form the next time they are saved.

## Remaining for v1 (suggested order, one branch each)
1. C5: export the timetable as a .ics file (for Google Calendar / phone).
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

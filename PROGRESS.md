# Progress

## Status
Every Must and Should item is built and merged into `main` (M1-M6, S1-S7), plus
multi-day fixed events. 315 tests pass (2 Jan 2027). Local branch
`feature/ics-export` holds a notes-only commit and is for C5.

What it does now: fixed events, flexible events (up to 2 preferred times each),
one-off events (saved for the current week only, overnight allowed), your day
start/end, a weekly grid, alternative timetables, and a "didn't fit" report that
says how much time is over and the specific reason for each event.

Menu: 1 fixed, 2 flexible, 3 one-off, 4 generate, 5 change/delete,
6 delete all, 7 set day start/end, 8 quit. Run with `python -m auto_schedule`.

## In progress
Nothing. The grid keeps its original look (exact times inside each box). I tried
two other designs (times written on the box edges, and every line a moment in
time) and chose to keep the original; the phone view will come from the .ics
export (C5), which shows everything to scale.

## Next step
C5: export the timetable as a .ics file (for Google Calendar / phone). Give a
short plan first and wait for the OK. Questions to settle then: which timetable
to export (the one on screen, when you answer N to "Another timetable?"), what
to include (placed flexible events only, or fixed and one-off events too), where
the file goes (a new `exports` folder, git-ignored since it is personal data),
and how to name it.
After that: polish and a real-week trial with my real events.

## To do later
- Saving an accepted timetable and a "view accepted timetable" menu option were
  deferred in M4 (accepting currently just returns to the menu).
- Could items not chosen yet: colours (C2), live timetable (C1), hopefuls (C3),
  meal slots (C4), preferred days (C6).
- Grid: rows are 30 minutes tall, so an event starting at 13:15 is drawn from the
  13:00 row (the exact times are inside the box). Fine for now.
- A one-off ending exactly at 00:00 is drawn as ending at 23:59.
- Add what I found hard to the LEARNING.md entries (the "(add yours)" lines):
  clash-check, multi-day, delete-all, change/delete, M4, M6, S3, S2 and S7.
- Mention that I used AI (README and/or the Week 1 pull request description).

## Loose ends in the folder (not part of the project's commits)
- `PLAN.md` has an uncommitted change that only re-wraps two paragraphs into long
  lines (no wording changed). Commit it or discard it, my suggestion is to
  discard it with `git restore PLAN.md`.
- The empty `C++ revision` folder that was in the project folder was deleted
  (2 Jan 2027).

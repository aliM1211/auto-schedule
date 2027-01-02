# Learning log

## 2 Jan 2027: grid experiments (nothing kept)
**What happened:** I wanted each box's start and end to line up with the time
axis. I tried two designs: (1) write the start time in the box's top line and the
end time in its bottom line, and (2) make every line a moment in time (15 or 5
minutes apart) so boxes are exactly proportional. Both worked and were tested,
but (1) didn't look good and (2) made the grid tall. I went back to the original
(exact times inside the box). The phone view will come from the .ics export (C5).

**Concepts:**
- Trying a design on screen is the quickest way to decide about it; a mock-up
  in words is not the same as seeing it
- Not committing until you are happy meant undoing was one command
  (`git checkout -- file`), and nothing needed reverting in history
- Trade-offs between accuracy (exact alignment) and readability (height, looks)

**Found hard / asked about:** (add yours)

## 1 Jan 2027: several preferred times per flexible event (S7)
**Built:** a flexible event can have up to 2 preferred times (e.g. 06:00-08:00
or 19:00-21:00) and the scheduler may use any of them. After the first one the
program asks "Another preferred time?". Overlapping times are refused. When
changing an event, Enter keeps each existing time and N drops the rest. The
"didn't fit" reasons handle one or several times. Files saved with a single
preferred time still load.

**Concepts:**
- Replacing two fields (`window_start`, `window_end`) with one tuple of pairs
  (`windows`), and keeping the old way of calling the function working so the
  old saved files and most tests didn't need rewriting
- Two input shapes for one function (`windows=` or the old `window_start=`)
- Checking a list: each pair on its own, then the pairs against each other
  (overlap), then putting them in time order
- A tuple of tuples survives saving to JSON (as lists) and is turned back into
  tuples by the check on loading
- A bug the tests caught: `join_days` crashes on an empty list, which is what an
  event with no preferred time gives it
- A test that passed for the wrong reason: the answers ran out early, so the
  program just exited and the file was unchanged. Counting the prompts matters

**Found hard / asked about:** (add yours)

## 1 Jan 2027: how much the week is over (S2)
**Built:** when events don't all fit, the report says how much time couldn't be
placed for each event and in total, e.g. "Gym: placed 2 of 3 times (1 h couldn't
be placed)" and "The week is over by 1 h in total." Each event also gets the
specific reason and a fix that matches it: its preferred time is outside your
day, it is longer than your day (or the part of its preferred time inside your
day), or the days it may use are full. Nothing is saved and there is no new menu
option.

**Concepts:**
- `divmod(minutes, 60)` to split minutes into hours and minutes
- Adding up a total while looping (`over += ...`)
- A function that returns a reason code plus data (`shortfall_reason`), with the
  wording kept in `cli.py`, so the logic and the text stay separate
- Dead code: a reason that validation already prevents (a preferred time shorter
  than the event) can never happen, so I removed it and its tests
- Wording honestly: "couldn't be placed" rather than "free time missing", since
  gaps and preferred windows can stop events fitting even with spare minutes

**Found hard / asked about:** (add yours)

## 1 Jan 2027: your day start and end (S3)
**Built:** menu option 7 sets when your day starts and ends (default 07:00 to
22:00, at least one hour long). It is saved in `data/settings.json`. The
scheduler only places flexible events inside that range. Fixed and one-off
events outside it still show in the grid and still block time. "Delete all
events" leaves the setting alone because it is a setting, not an event.

**Concepts:**
- A constant that used to be global (`DAY_START`, `DAY_END`) becomes a value
  passed down through the functions, with the old numbers as the default, so
  existing tests and code kept working
- A small frozen dataclass (`DaySettings`) with defaults, plus a `make_` function
  that re-checks values read from a file
- Reusing the atomic save (`_write_json`) for a third kind of file
- Shadowing: a name like `day` meaning two things in one function (a day's
  name and the day's start/end) is confusing, so one was renamed

**Found hard / asked about:** (add yours)

## 29 Dec 2026: one-off events (M6)
**Built:** menu option 3 adds an event for this week only (e.g. a work shift).
If the end time is earlier than the start, it runs past midnight into the next
day. One-offs are saved with the week they belong to (that week's Monday), so
they are still there when you reopen the program later that week, and are
ignored once a new week starts. They block time for the scheduler, show in the
grid, can be changed or deleted from the "change or delete" list, and warn (with
"Add anyway?") when they clash.

**Concepts:**
- Modulo (`% 1440`) to measure a length across midnight (22:00 to 06:00 is 8 h)
- Splitting one event into per-day pieces that are ordinary fixed events, so the
  scheduler and grid needed no changes
- Dates: `date.today()`, `weekday()` and `timedelta` to find this week's Monday
- Passing a function as an argument (`save_week`, the saver in `save_changed`),
  so the same delete/change code works for lists saved in different files
- Passing `today` into `run` so tests can pretend it is another week
- Grouping the lists as tuples in `change_or_delete_one`, so a fourth kind of
  event is one more line, not another `if`

**Found hard / asked about:** (add yours)

## 29 Dec 2026: alternative timetables (M4)
**Built:** after a timetable is shown you can ask for another. The first one is
the same every time; alternatives are random (but follow every rule) and use the
whole day instead of the earliest slot. Each one differs from those already seen.

**Concepts:**
- Randomness with `random.Random`: `choices` with weights (emptier days are
  likelier) and `choice` (any valid start)
- A seed makes randomness repeatable, which is what makes it testable
- `None` as a default meaning "behave the old way" (`rng=None`)
- A set of what has been seen, so nothing repeats; tuples work in sets, lists
  don't

**Found hard / asked about:** (add yours)

## 28 Dec 2026: change and delete one event (S4, S6)
**Built:** a numbered list of all events, then change or delete the one chosen.
When changing, each question shows the current value in `[brackets]` and Enter
keeps it. Fixed events don't clash with themselves, and a flexible event can
keep its own name.

**Concepts:**
- A default value for a function parameter (`default=None`), and reusing one
  `ask` for both adding and changing
- Defaults still go through the checks, so a kept value that no longer fits is
  refused
- `is` compares whether two names are the very same object; `==` compares values
- `saved[:] = new_list` replaces the contents of a list in place, so every part
  of the program sees the change

**Found hard / asked about:** (add yours)

## 28 Dec 2026: delete all events (S5)
**Built:** a menu option that deletes every saved event after showing how many
there are and asking Y/N. The next run starts as a first run.

**Concepts:**
- A named constant (`QUIT`) used by both the program and the tests, so a menu
  change is made in one place
- Confirming before something that can't be undone
- Saving an empty list as "deleting", and clearing the in-memory lists too
- Trying a destructive feature safely: back up `data/` first

**Found hard / asked about:** (add yours)

## 28 Dec 2026: fixed events on several days
**Built:** one fixed event can be added on several days ("Monday and Thursday")
with the same times. It is saved as one event per day, and the clash check runs
for each day.

**Concepts:**
- `re.split` to cut text on several separators at once (a comma or "and")
- Building a list from a list (one event per day) in a single line
- Avoiding repeats while keeping the order you typed
- Why saving one event per day kept the grid and scheduler unchanged

**Found hard / asked about:** (add yours)

## 27 Dec 2026: clash check (S1)
**Built:** adding a fixed event that overlaps an existing one now shows both and
asks to change the times or discard. A flexible event whose name is already
taken asks "Add anyway?".

**Concepts:**
- Two time ranges overlap when each starts before the other ends; ranges that
  only touch don't overlap
- A `while` loop that repeats until the problem is gone
- Returning `None` to mean "nothing found" / "gave up"
- Found by using the program: it let me add the same event twice

**Found hard / asked about:** (add yours)

## 27 Dec 2026: timetable grid and scheduler (M3)
**Built:** a weekly grid drawn in the terminal (boxes, widths that follow the
terminal), and a scheduler that places flexible events around fixed ones: most
free time first, a 45-minute gap, preferred windows, one per day unless allowed.

**Concepts:**
- `display.py` only turns data into text; `scheduler.py` only decides times
- Tuples and sorting with a `key` (most free time first, then earliest day)
- Greedy placing: do the pickiest events first, then the easier ones
- Why a shared helper (`to_time`) beats a copy in two files

**Found hard / asked about:** why the grid can't show exact edges on 30-minute
rows, and whether to use Google Calendar instead (decided on a `.ics` export
later).

## 13 Dec 2026: flexible events (M2)
**Built:** adding flexible events (duration, times per week, optional time
window, repeats in a day), saved and reloaded. I described the logic for the
checks and the confirmation, and Claude wrote the Python.

**Concepts:**
- `try` / `except` to turn a failed `int()` into a clear message
- Times as minutes since midnight, so they can be subtracted
- A check function rejects values; `cli.py` asks questions such as "are you sure?"
- `None` for "no preferred time"

**Found hard / asked about:** `to_minutes`, what the time window means, and
what the commands I approve actually do. Still unsure why several time windows
go in a list: go through it again next session.

**Git:** did the whole cycle again for M2 (`status`, `add`, `commit`, `push`,
pull request, merge, `pull`).

## 4 Dec 2026: Week 1, fixed events (M1, M5)
**Built:** adding fixed events from the terminal, input checking, saving to
JSON and reloading. Added a clearer error for times typed with am/pm.

**Concepts:**
- Splitting code by job: `cli.py` (conversation), `events.py` (rules),
  `storage.py` (file)
- Virtual environment (`.venv`): this project's own installed packages
- pytest: code that checks the app's code, run with one command
- Raising `ValueError` for bad input, so the prompt can ask again
- Regular expressions to check the `HH:MM` format
- Saving to a temporary file first, so a crash can't half-write the data

**Found hard / asked about:** why there are several files, what `cli.py` does,
what `.venv` and `tests/` are for. Also what "parse" means (renamed to
`check_`), how `ask(prompt, check)` works, and what `__init__.py` does.

**Git:** `status` (report), `add` (stage), `commit` (save on my computer),
`push` (send to GitHub), pull request and merge, then `git pull` on `main`.

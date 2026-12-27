# Learning log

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

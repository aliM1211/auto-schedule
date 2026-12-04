# Learning log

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
what `.venv` and `tests/` are for.

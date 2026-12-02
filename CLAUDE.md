# Project
auto-schedule: a Python command-line app that plans your week for you.
Users add fixed commitments (lectures, work shifts), which form the
backbone of the week, then list flexible things they want to make time
for; the app proposes schedules that fit them around the fixed
commitments. Built for university students juggling uni, work and
everything else.

The full plan (requirements, rules, flows) is in PLAN.md. Read it before
any task. Work in the weekly phases I give you and only build what the
current task covers.

# Coding rules
- Python 3, no external dependencies unless needed (pytest for tests)
- Every feature gets pytest tests in tests/
- Work on a new branch per feature, never commit to main
- Keep changes small and focused on one capability
- Run the tests before saying a task is done
- Never commit personal schedule data; keep data files in .gitignore

# Before coding
Before writing code for a task, give me a short plan (a few lines: what
you'll build, which files you'll touch) and wait for my OK. For routine
technical choices (naming, file formats, structure), use your best
judgement and tell me what you chose and why in one line.

# After each task
- Briefly explain what you did, why, and how it changes the project
- Where useful, compare with Java or C++ (e.g. "a Python dict is like a
  HashMap in Java")
- Point out anything I should look at in the code myself
- Add a short entry to LEARNING.md: date, what was built, concepts that
  came up, anything I found hard

# Session progress (PROGRESS.md)
- At the start of every session, read PROGRESS.md before anything else
- After each task, and whenever I say "wrap up", update PROGRESS.md
- Keep it short: replace old "In progress" and "Next step" entries
  rather than piling up history (LEARNING.md is the long-term record)

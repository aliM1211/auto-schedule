# auto-schedule

A command-line app that plans your week around your fixed commitments.
So far it can add fixed and flexible events and save them. It doesn't build a
timetable yet. See PLAN.md for what's planned.

## Run

    python -m auto_schedule

Run this from the project folder. Your events are saved to
`data/fixed_events.json` and `data/flexible_events.json`, which git ignores.

## Test

First time only:

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements-dev.txt

Then:

    .venv\Scripts\python -m pytest

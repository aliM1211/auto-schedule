"""Load and save events as JSON files."""

import json
import os
import tempfile
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

from auto_schedule.events import (
    DaySettings,
    make_day_settings,
    make_event,
    make_one_off,
)

# Inside the project folder, wherever the program is run from.
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "fixed_events.json"


class StorageError(Exception):
    """The data file exists but can't be read or understood."""


def load_events(path=DEFAULT_PATH, make=make_event):
    """Return the saved events, or an empty list if nothing has been saved.

    make builds one event from a saved record, checking its values.
    """
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
        records = json.loads(text)
        if not isinstance(records, list):
            raise ValueError("expected a list of events")
        # Values are re-checked, in case the file was edited by hand.
        return [make(**record) for record in records]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise StorageError(f"Couldn't read {path}: {error}") from error


def current_week(today=None):
    """The Monday of this week as text, e.g. "2026-12-28". Weeks run Monday to Sunday."""
    today = today or date.today()
    return (today - timedelta(days=today.weekday())).isoformat()


def load_one_offs(path, week):
    """The one-off events saved for this week; none if they are from another week."""
    path = Path(path)
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise ValueError("expected a week and a list of events")
        if record["week"] != week:
            return []  # an old week: those events are over
        return [make_one_off(**item) for item in record["events"]]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as error:
        raise StorageError(f"Couldn't read {path}: {error}") from error


def save_one_offs(events, path, week):
    """Replace the file with these one-off events, marked as belonging to week."""
    _write_json({"week": week, "events": [asdict(event) for event in events]}, path)


def load_settings(path):
    """The saved day start and end, or the defaults if nothing has been saved."""
    path = Path(path)
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise ValueError("expected a day start and a day end")
        return make_day_settings(**record)
    except FileNotFoundError:
        return DaySettings()
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise StorageError(f"Couldn't read {path}: {error}") from error


def save_settings(settings, path):
    """Replace the settings file with these settings."""
    _write_json(asdict(settings), path)


def save_events(events, path=DEFAULT_PATH):
    """Replace the data file with these events."""
    _write_json([asdict(event) for event in events], path)


def _write_json(data, path):
    """Write data to the file as JSON.

    The data is written to a temporary file first and then swapped in, so a
    crash part-way through leaves the old file untouched.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
    )
    try:
        with temp:
            json.dump(data, temp, indent=2)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        # Only still there if something went wrong.
        Path(temp.name).unlink(missing_ok=True)

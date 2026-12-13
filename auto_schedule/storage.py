"""Load and save events as JSON files."""

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from auto_schedule.events import make_event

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


def save_events(events, path=DEFAULT_PATH):
    """Replace the data file with these events.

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
            json.dump([asdict(event) for event in events], temp, indent=2)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        # Only still there if something went wrong.
        Path(temp.name).unlink(missing_ok=True)

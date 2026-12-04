import pytest

from auto_schedule import storage
from auto_schedule.events import make_event
from auto_schedule.storage import StorageError, load_events, save_events

# tmp_path is a pytest feature: a fresh empty folder for each test.

EVENT = make_event("Maths", "Monday", "09:00", "11:00")


def test_missing_file_gives_empty_list(tmp_path):
    assert load_events(tmp_path / "none.json") == []


def test_save_then_load(tmp_path):
    path = tmp_path / "data" / "events.json"
    events = [EVENT, make_event("Café shift", "Friday", "17:00", "21:00")]
    save_events(events, path)
    assert load_events(path) == events


@pytest.mark.parametrize(
    "content",
    [
        "",
        "not json",
        '{"name": "x"}',
        '["x"]',
        '[{"name": "x"}]',
        '[{"name": 1, "day": "Monday", "start": "09:00", "end": "10:00"}]',
        '[{"name": "x", "day": "Monday", "start": "25:00", "end": "26:00"}]',
    ],
)
def test_damaged_file_raises(tmp_path, content):
    path = tmp_path / "events.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(StorageError):
        load_events(path)


def test_failed_save_keeps_old_file(tmp_path, monkeypatch):
    path = tmp_path / "events.json"
    save_events([EVENT], path)

    def crash(*args):
        raise OSError("disk problem")

    monkeypatch.setattr(storage.os, "replace", crash)
    with pytest.raises(OSError):
        save_events([], path)

    assert load_events(path) == [EVENT]
    assert list(tmp_path.iterdir()) == [path]  # no temporary file left behind

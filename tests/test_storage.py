from datetime import date

import pytest

from auto_schedule import storage
from auto_schedule.events import (
    DaySettings,
    make_event,
    make_flexible_event,
    make_one_off,
)
from auto_schedule.storage import (
    StorageError,
    current_week,
    load_events,
    load_one_offs,
    load_settings,
    save_events,
    save_one_offs,
    save_settings,
)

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


# One-off events are saved together with the week they belong to

NIGHT = make_one_off("Night shift", "Monday", "22:00", "06:00")


@pytest.mark.parametrize(
    "today, monday",
    [
        (date(2026, 12, 28), "2026-12-28"),  # a Monday
        (date(2026, 12, 29), "2026-12-28"),
        (date(2027, 1, 3), "2026-12-28"),  # the Sunday of that week
        (date(2027, 1, 4), "2027-01-04"),  # next Monday starts a new week
    ],
)
def test_current_week_is_that_weeks_monday(today, monday):
    assert current_week(today) == monday


def test_one_offs_load_in_the_same_week(tmp_path):
    path = tmp_path / "one_off.json"
    save_one_offs([NIGHT], path, "2026-12-28")
    assert load_one_offs(path, "2026-12-28") == [NIGHT]


def test_one_offs_from_another_week_are_ignored(tmp_path):
    path = tmp_path / "one_off.json"
    save_one_offs([NIGHT], path, "2026-12-28")
    assert load_one_offs(path, "2027-01-04") == []


def test_missing_one_off_file_gives_empty_list(tmp_path):
    assert load_one_offs(tmp_path / "none.json", "2026-12-28") == []


@pytest.mark.parametrize(
    "content",
    [
        "",
        "[]",
        '{"week": "2026-12-28"}',
        '{"week": "2026-12-28", "events": ["x"]}',
        '{"week": "2026-12-28", "events": [{"name": "x"}]}',
        '{"week": "2026-12-28", "events": 5}',
    ],
)
def test_damaged_one_off_file_raises(tmp_path, content):
    path = tmp_path / "one_off.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(StorageError):
        load_one_offs(path, "2026-12-28")


# The day start and end


def test_no_settings_file_gives_the_default_day(tmp_path):
    assert load_settings(tmp_path / "none.json") == DaySettings("07:00", "22:00")


def test_save_then_load_settings(tmp_path):
    path = tmp_path / "settings.json"
    save_settings(DaySettings("08:30", "23:30"), path)
    assert load_settings(path) == DaySettings("08:30", "23:30")


@pytest.mark.parametrize(
    "content",
    [
        "",
        "[]",
        '{"day_start": "08:00"}',
        '{"day_start": "08:00", "day_end": "08:10"}',
        '{"day_start": 8, "day_end": 22}',
        '{"day_start": "08:00", "day_end": "22:00", "extra": 1}',
    ],
)
def test_damaged_settings_file_raises(tmp_path, content):
    path = tmp_path / "settings.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(StorageError):
        load_settings(path)


# Saved flexible events with one or several preferred times


def test_flexible_event_with_several_windows_round_trips(tmp_path):
    path = tmp_path / "flexible.json"
    run = make_flexible_event("Run", 60, 3, windows=[("06:00", "08:00"), ("19:00", "21:00")])
    save_events([run], path)
    assert load_events(path, make_flexible_event) == [run]


def test_old_single_window_file_still_loads(tmp_path):
    # Files saved before several windows were allowed used these two keys.
    path = tmp_path / "flexible.json"
    path.write_text(
        '[{"name": "Gym", "duration": 60, "times": 2, '
        '"window_start": "07:00", "window_end": "09:00", "repeats": false},'
        ' {"name": "Walk", "duration": 30, "times": 3, '
        '"window_start": null, "window_end": null, "repeats": false}]',
        encoding="utf-8",
    )
    gym, walk = load_events(path, make_flexible_event)
    assert gym.windows == (("07:00", "09:00"),)
    assert walk.windows == ()


@pytest.mark.parametrize(
    "windows",
    [
        '[["06:00", "08:00"], ["07:00", "09:00"]]',  # overlap
        '[["06:00"]]',
        '["06:00"]',
        '"06:00"',
        '[[6, 8]]',
    ],
)
def test_damaged_windows_in_a_file_raise(tmp_path, windows):
    path = tmp_path / "flexible.json"
    path.write_text(
        '[{"name": "Run", "duration": 60, "times": 2, "windows": '
        + windows
        + ', "repeats": false}]',
        encoding="utf-8",
    )
    with pytest.raises(StorageError):
        load_events(path, make_flexible_event)

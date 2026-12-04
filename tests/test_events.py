import pytest

from auto_schedule.events import (
    FixedEvent,
    make_event,
    check_day,
    check_name,
    check_start,
    check_time,
    sort_events,
)


def test_make_event_cleans_values():
    event = make_event("  Maths  ", "mONDAY", "09:00", "11:00")
    assert event == FixedEvent("Maths", "Monday", "09:00", "11:00")


@pytest.mark.parametrize("text", ["", "   "])
def test_blank_name_rejected(text):
    with pytest.raises(ValueError):
        check_name(text)


@pytest.mark.parametrize("text", ["monday", "MONDAY", " Monday "])
def test_day_accepts_any_capitalisation(text):
    assert check_day(text) == "Monday"


@pytest.mark.parametrize("text", ["Mon", "Munday", "Mondays", ""])
def test_misspelt_day_rejected(text):
    with pytest.raises(ValueError):
        check_day(text)


@pytest.mark.parametrize("text", ["00:00", "09:05", "19:59", "23:59"])
def test_valid_times(text):
    assert check_time(text) == text


@pytest.mark.parametrize(
    "text", ["24:00", "25:00", "12:60", "9:00", "9am", "0900", "-1:00", "", "12:00pm"]
)
def test_invalid_times(text):
    with pytest.raises(ValueError):
        check_time(text)


@pytest.mark.parametrize("text", ["15:00pm", "3pm", "9AM", "3:00 pm"])
def test_am_pm_gets_its_own_message(text):
    with pytest.raises(ValueError, match="Leave off am/pm"):
        check_time(text)


def test_latest_start():
    assert check_start("23:54") == "23:54"
    with pytest.raises(ValueError):
        check_start("23:55")


def test_five_minutes_is_long_enough():
    assert make_event("a", "Monday", "10:00", "10:05").end == "10:05"


@pytest.mark.parametrize("end", ["10:04", "10:00", "09:00"])
def test_end_too_early(end):
    with pytest.raises(ValueError):
        make_event("a", "Monday", "10:00", end)


def test_sort_by_day_then_start():
    tuesday = make_event("t", "Tuesday", "08:00", "09:00")
    monday_late = make_event("late", "Monday", "14:00", "15:00")
    monday_early = make_event("early", "Monday", "09:00", "10:00")
    assert sort_events([tuesday, monday_late, monday_early]) == [
        monday_early,
        monday_late,
        tuesday,
    ]

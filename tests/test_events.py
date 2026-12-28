import pytest

from auto_schedule.events import (
    FixedEvent,
    make_event,
    make_flexible_event,
    check_day,
    check_days,
    check_duration,
    check_name,
    check_start,
    check_time,
    check_times,
    check_window_end,
    check_window_start,
    find_clash,
    sort_events,
    to_minutes,
    to_time,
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


@pytest.mark.parametrize("text, minutes", [("90", 90), (" 45 ", 45), ("5", 5)])
def test_valid_durations(text, minutes):
    assert check_duration(text) == minutes


@pytest.mark.parametrize("text", ["4", "0", "-30", "1.5", "abc", "", "1440"])
def test_invalid_durations(text):
    with pytest.raises(ValueError):
        check_duration(text)


@pytest.mark.parametrize("text, times", [("1", 1), (" 3 ", 3), ("10", 10)])
def test_valid_times_per_week(text, times):
    assert check_times(text) == times


@pytest.mark.parametrize("text", ["0", "-1", "2.5", "abc", ""])
def test_invalid_times_per_week(text):
    with pytest.raises(ValueError):
        check_times(text)


@pytest.mark.parametrize("end", ["08:30", "12:00"])
def test_window_long_enough(end):
    assert check_window_end(end, "07:00", 90) == end


@pytest.mark.parametrize("end", ["08:29", "08:00", "07:00", "06:00"])
def test_window_too_short(end):
    with pytest.raises(ValueError):
        check_window_end(end, "07:00", 90)


def test_window_start_leaves_room_to_finish():
    assert check_window_start("22:29", 90) == "22:29"
    with pytest.raises(ValueError):
        check_window_start("22:30", 90)


@pytest.mark.parametrize(
    "changes",
    [
        {"duration": 1.5},
        {"times": 0},
        {"window_start": "07:00"},  # half a window
        {"window_start": "07:00", "window_end": "07:30"},
        {"times": 8, "repeats": False},
        {"repeats": "no"},
    ],
)
def test_bad_flexible_event_rejected(changes):
    values = {"name": "Gym", "duration": 60, "times": 3, **changes}
    with pytest.raises(ValueError):
        make_flexible_event(**values)


MATHS = make_event("Maths", "Monday", "09:00", "11:00")


@pytest.mark.parametrize(
    "start, end",
    [
        ("10:00", "12:00"),  # overlaps the end
        ("08:00", "09:30"),  # overlaps the start
        ("09:30", "10:00"),  # inside it
        ("08:00", "12:00"),  # around it
        ("09:00", "11:00"),  # exactly the same
    ],
)
def test_overlapping_events_clash(start, end):
    assert find_clash(make_event("Lab", "Monday", start, end), [MATHS]) == MATHS


@pytest.mark.parametrize("start, end", [("11:00", "12:00"), ("08:00", "09:00")])
def test_events_that_only_touch_do_not_clash(start, end):
    assert find_clash(make_event("Lab", "Monday", start, end), [MATHS]) is None


def test_the_same_time_on_another_day_does_not_clash():
    assert find_clash(make_event("Maths", "Tuesday", "09:00", "11:00"), [MATHS]) is None


@pytest.mark.parametrize(
    "text, days",
    [
        ("Monday", ["Monday"]),
        (" friday ", ["Friday"]),
        ("monday and thursday", ["Monday", "Thursday"]),
        ("Monday, Thursday", ["Monday", "Thursday"]),
        ("Monday,Thursday", ["Monday", "Thursday"]),
        ("Monday, Tuesday and Thursday", ["Monday", "Tuesday", "Thursday"]),
        ("Thursday and Monday", ["Thursday", "Monday"]),  # the order typed
        ("Monday and monday", ["Monday"]),  # a repeat is ignored
    ],
)
def test_several_days(text, days):
    assert check_days(text) == days


@pytest.mark.parametrize("text", ["", "   ", "and", ","])
def test_no_days_rejected(text):
    with pytest.raises(ValueError, match="at least one day"):
        check_days(text)


def test_a_misspelt_day_in_a_list_is_named():
    with pytest.raises(ValueError, match="Funday"):
        check_days("Monday and Funday")


def test_to_time_is_the_reverse_of_to_minutes():
    assert to_time(0) == "00:00"
    assert to_time(90) == "01:30"
    assert to_time(23 * 60 + 59) == "23:59"
    assert to_minutes(to_time(615)) == 615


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

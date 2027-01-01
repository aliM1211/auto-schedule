import random
from datetime import date

import pytest

from auto_schedule import cli
from auto_schedule.events import (
    DAYS,
    DaySettings,
    all_pieces,
    make_event,
    make_flexible_event,
    make_one_off,
)
from auto_schedule.scheduler import schedule
from auto_schedule.storage import load_events, load_settings, save_events


@pytest.fixture
def type_in(monkeypatch):
    """Pretend the user types these answers, one per prompt."""

    def setup(*answers):
        remaining = iter(answers)

        def fake_input(prompt):
            try:
                return next(remaining)
            except StopIteration:
                raise EOFError

        monkeypatch.setattr("builtins.input", fake_input)

    return setup


@pytest.mark.parametrize(
    "answers, times",
    [
        (["3"], 3),  # no confirmation needed
        (["7"], 7),
        (["10", "y"], 10),  # confirmed
        (["10", "n", "4"], 4),  # not sure, so asked again
    ],
)
def test_ask_times(type_in, answers, times):
    type_in(*answers)
    assert cli.ask_times() == times


def test_declining_first_time_exits(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    type_in("n")
    assert cli.run(path) == 0
    assert not path.exists()
    assert "1. Add a fixed event" not in capsys.readouterr().out


def test_add_event_with_mistakes_then_reload(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    type_in(
        "y",
        "1",
        "",  # blank name
        "Databases",
        "Munday",  # misspelt day
        "monday",
        "25:00",  # impossible time
        "09:00",
        "08:00",  # ends before it starts
        "11:00",
        "a",
        cli.QUIT,
    )
    assert cli.run(path) == 0
    assert load_events(path) == [make_event("Databases", "Monday", "09:00", "11:00")]
    out = capsys.readouterr().out
    assert "isn't a day" in out
    assert "isn't a valid time" in out
    assert "at least 5 minutes" in out

    type_in(cli.QUIT)
    cli.run(path)
    assert "Monday     09:00-11:00  Databases" in capsys.readouterr().out


def test_discard_saves_nothing(tmp_path, type_in):
    path = tmp_path / "events.json"
    type_in("y", "1", "Gym", "Monday", "09:00", "10:00", "d", cli.QUIT)
    cli.run(path)
    assert not path.exists()


def test_adding_keeps_earlier_events(tmp_path, type_in):
    path = tmp_path / "events.json"
    first = make_event("Maths", "Monday", "09:00", "10:00")
    save_events([first], path)
    type_in("1", "Work", "Friday", "17:00", "21:00", "a", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [first, make_event("Work", "Friday", "17:00", "21:00")]


def test_damaged_file_is_not_overwritten(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    path.write_text("oops", encoding="utf-8")
    type_in()
    assert cli.run(path) == 1
    assert path.read_text(encoding="utf-8") == "oops"
    assert "Couldn't read" in capsys.readouterr().out


def test_add_flexible_event_then_reload(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    # 08:00 is too short a window for 90 minutes, so 08:30 is asked for.
    type_in(
        "y", "2", "Gym", "90", "3", "y", "07:00", "08:00", "08:30",  # 08:00 is too early
        "n",  # no other preferred time
        "n",  # can't repeat in a day
        "a", cli.QUIT,
    )  # fmt: skip
    assert cli.run(path) == 0
    assert load_events(flexible, make_flexible_event) == [
        make_flexible_event("Gym", 90, 3, "07:00", "08:30")
    ]
    assert not path.exists()  # the fixed events file is left alone

    capsys.readouterr()
    type_in(cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Gym: 90 min, 3x a week, between 07:00 and 08:30" in out


def test_more_than_seven_times_skips_repeat_question(tmp_path, type_in):
    type_in("y", "2", "Walk", "30", "10", "y", "n", "a", cli.QUIT)
    cli.run(tmp_path / "events.json")
    flexible = tmp_path / "flexible_events.json"
    assert load_events(flexible, make_flexible_event) == [
        make_flexible_event("Walk", 30, 10, repeats=True)
    ]


def test_show_my_week(tmp_path, type_in, capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "120")  # the terminal width the grid is sized for
    path = tmp_path / "events.json"
    save_events([make_event("Databases", "Monday", "09:00", "11:00")], path)
    type_in("4", cli.QUIT)
    assert cli.run(path) == 0
    out = capsys.readouterr().out
    assert any(
        line.startswith("09:30 |") and "Databases" in line for line in out.splitlines()
    )
    assert "Sunday" in out


def test_generate_timetable_places_flexible_events(tmp_path, type_in, capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "120")
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    save_events([make_flexible_event("Gym", 60, 1)], flexible)
    type_in("4", "n", cli.QUIT)  # n: no other timetable wanted
    assert cli.run(path) == 0
    out = capsys.readouterr().out
    assert "*Gym" in out
    assert "* marks events the program placed" in out
    assert "didn't fit" not in out


def test_generate_timetable_reports_what_did_not_fit(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    # A window before your day starts can't be used.
    early = make_flexible_event("Early run", 60, 2, "05:00", "06:30")
    save_events([early], flexible)
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Early run: placed 0 of 2 times" in out


def test_clash_then_change_the_times(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    maths = make_event("Maths", "Monday", "09:00", "11:00")
    save_events([maths], path)
    type_in("1", "Lab", "Monday", "10:00", "12:00", "c", "11:00", "12:00", "a", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [maths, make_event("Lab", "Monday", "11:00", "12:00")]
    out = capsys.readouterr().out
    assert "That clashes" in out and "Maths" in out


def test_clash_then_discard(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    maths = make_event("Maths", "Monday", "09:00", "11:00")
    save_events([maths], path)
    type_in("1", "Maths", "Monday", "09:00", "11:00", "d", cli.QUIT)  # the very same event
    cli.run(path)
    assert load_events(path) == [maths]
    assert "Discarded." in capsys.readouterr().out


def test_events_that_only_touch_are_accepted(tmp_path, type_in):
    path = tmp_path / "events.json"
    maths = make_event("Maths", "Monday", "09:00", "11:00")
    save_events([maths], path)
    type_in("1", "Lab", "Monday", "11:00", "12:00", "a", cli.QUIT)
    cli.run(path)
    assert len(load_events(path)) == 2


def test_flexible_name_already_taken_add_anyway(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    save_events([make_flexible_event("Gym", 60, 2)], flexible)
    type_in("2", "gym", "y", "45", "3", "n", "n", "a", cli.QUIT)
    cli.run(path)
    assert [e.name for e in load_events(flexible, make_flexible_event)] == ["Gym", "gym"]
    assert "already have a flexible event" in capsys.readouterr().out


def test_flexible_name_already_taken_choose_another(tmp_path, type_in):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    save_events([make_flexible_event("Gym", 60, 2)], flexible)
    type_in("2", "Gym", "n", "Yoga", "45", "3", "n", "n", "a", cli.QUIT)
    cli.run(path)
    assert [e.name for e in load_events(flexible, make_flexible_event)] == ["Gym", "Yoga"]


def test_one_event_on_two_days(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    type_in("y", "1", "Muay Thai", "Monday and Thursday", "18:00", "19:30", "a", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [
        make_event("Muay Thai", "Monday", "18:00", "19:30"),
        make_event("Muay Thai", "Thursday", "18:00", "19:30"),
    ]
    assert "Muay Thai: Monday and Thursday, 18:00-19:30" in capsys.readouterr().out


def test_discarding_a_multi_day_event_saves_nothing(tmp_path, type_in):
    path = tmp_path / "events.json"
    type_in("y", "1", "Muay Thai", "Monday, Thursday", "18:00", "19:30", "d", cli.QUIT)
    cli.run(path)
    assert not path.exists()


def test_clash_on_one_of_several_days(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    maths = make_event("Maths", "Thursday", "18:00", "19:00")
    save_events([maths], path)
    type_in(
        "1", "Muay Thai", "Monday and Thursday", "18:00", "19:30",
        "c", "19:00", "20:30",  # change the times for both days
        "a", cli.QUIT,
    )  # fmt: skip
    cli.run(path)
    assert load_events(path) == [
        maths,
        make_event("Muay Thai", "Monday", "19:00", "20:30"),
        make_event("Muay Thai", "Thursday", "19:00", "20:30"),
    ]
    out = capsys.readouterr().out
    assert "That clashes" in out and "Thursday" in out


def test_delete_all_empties_both_files(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    save_events(
        [
            make_event("Maths", "Monday", "09:00", "11:00"),
            make_event("Work", "Friday", "17:00", "21:00"),
        ],
        path,
    )
    save_events([make_flexible_event("Gym", 60, 2)], flexible)
    type_in("6", "y", cli.QUIT)
    assert cli.run(path) == 0
    assert load_events(path) == []
    assert load_events(flexible, make_flexible_event) == []
    out = capsys.readouterr().out
    assert "2 fixed and 1 flexible" in out
    assert "All events deleted." in out

    # The next run starts from scratch.
    type_in("n")
    cli.run(path)
    assert "No saved events." in capsys.readouterr().out


def test_delete_all_can_be_cancelled(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    maths = make_event("Maths", "Monday", "09:00", "11:00")
    gym = make_flexible_event("Gym", 60, 2)
    save_events([maths], path)
    save_events([gym], flexible)
    type_in("6", "n", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [maths]
    assert load_events(flexible, make_flexible_event) == [gym]
    assert "Cancelled." in capsys.readouterr().out


def test_delete_all_with_nothing_saved(tmp_path, type_in, capsys):
    type_in("y", "6", cli.QUIT)
    cli.run(tmp_path / "events.json")
    assert "Nothing to delete." in capsys.readouterr().out


MATHS = make_event("Maths", "Monday", "09:00", "11:00")
WORK = make_event("Work", "Friday", "17:00", "21:00")
GYM = make_flexible_event("Gym", 60, 2)
# The numbered list shows fixed events by day, then flexible events:
# 1 is Maths, 2 is Work, 3 is Gym.


def saved_files(tmp_path, fixed=(), flexible=()):
    """Save these events in the temporary folder; return the two file paths."""
    path = tmp_path / "events.json"
    flexible_path = tmp_path / "flexible_events.json"
    save_events(list(fixed), path)
    save_events(list(flexible), flexible_path)
    return path, flexible_path


def test_another_timetable(tmp_path, type_in, capsys, monkeypatch):
    real_random = random.Random
    monkeypatch.setattr(cli.random, "Random", lambda: real_random(5))  # repeatable
    monkeypatch.setenv("COLUMNS", "120")
    path, _ = saved_files(tmp_path, flexible=[make_flexible_event("Gym", 60, 1)])
    type_in("4", "y", "n", cli.QUIT)  # see one more, then accept
    assert cli.run(path) == 0
    out = capsys.readouterr().out
    assert out.count("* marks events the program placed.") == 2  # two timetables


def test_no_other_timetable_to_show(tmp_path, type_in, capsys):
    busy = [make_event("Busy", day, "07:00", "22:00") for day in DAYS[1:]]
    run = make_flexible_event("Run", 60, 1, "07:00", "08:00")  # only one possible spot
    path, _ = saved_files(tmp_path, fixed=busy, flexible=[run])
    type_in("4", "y", cli.QUIT)
    cli.run(path)
    assert "I couldn't find another different timetable." in capsys.readouterr().out


def test_delete_one_fixed_event(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS, WORK])
    type_in("5", "1", "d", "y", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [WORK]
    assert "Deleted." in capsys.readouterr().out


def test_delete_one_can_be_cancelled(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS, WORK])
    type_in("5", "2", "d", "n", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [MATHS, WORK]
    assert "Cancelled." in capsys.readouterr().out


def test_delete_one_flexible_event(tmp_path, type_in):
    path, flexible = saved_files(tmp_path, fixed=[MATHS, WORK], flexible=[GYM])
    type_in("5", "3", "d", "y", cli.QUIT)
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == []
    assert load_events(path) == [MATHS, WORK]


def test_going_back_changes_nothing(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS, WORK])
    type_in("5", "b", "5", "1", "b", "5", "9", "1", "b", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [MATHS, WORK]
    assert "Type a number from 1 to 2" in capsys.readouterr().out  # 9 isn't on the list


def test_nothing_to_change_yet(tmp_path, type_in, capsys):
    type_in("y", "5", cli.QUIT)
    cli.run(tmp_path / "events.json")
    assert "You don't have any events yet." in capsys.readouterr().out


def test_change_a_fixed_event_pressing_enter_keeps_the_rest(tmp_path, type_in):
    path, _ = saved_files(tmp_path, fixed=[MATHS, WORK])
    # name, day, start, end, then save
    type_in("5", "1", "c", "", "", "10:00", "", "s", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [make_event("Maths", "Monday", "10:00", "11:00"), WORK]


def test_a_kept_end_time_that_no_longer_fits_is_refused(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    # start moves to 11:30 but Enter would keep the old 11:00 end
    type_in("5", "1", "c", "", "", "11:30", "", "12:00", "s", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [make_event("Maths", "Monday", "11:30", "12:00")]
    assert "at least 5 minutes" in capsys.readouterr().out


def test_changing_an_event_does_not_clash_with_itself(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("5", "1", "c", "", "", "", "10:00", "s", cli.QUIT)  # shorten it
    cli.run(path)
    assert load_events(path) == [make_event("Maths", "Monday", "09:00", "10:00")]
    assert "That clashes" not in capsys.readouterr().out


def test_changing_an_event_can_clash_with_another(tmp_path, type_in, capsys):
    lab = make_event("Lab", "Monday", "12:00", "13:00")
    path, _ = saved_files(tmp_path, fixed=[MATHS, lab])
    type_in(
        "5", "2", "c", "", "", "10:00", "13:00",  # now overlaps Maths
        "c", "11:00", "",  # change the times; Enter keeps the 13:00 end
        "s", cli.QUIT,
    )  # fmt: skip
    cli.run(path)
    assert load_events(path) == [MATHS, make_event("Lab", "Monday", "11:00", "13:00")]
    assert "That clashes" in capsys.readouterr().out


def test_discarding_a_change_keeps_the_event(tmp_path, type_in):
    path, _ = saved_files(tmp_path, fixed=[MATHS, WORK])
    type_in("5", "1", "c", "", "", "10:00", "", "d", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [MATHS, WORK]


def test_change_a_flexible_event(tmp_path, type_in, capsys):
    path, flexible = saved_files(tmp_path, flexible=[GYM])
    # name, duration, times, preferred time? y, from, to, another? n, repeats, save
    type_in("5", "1", "c", "", "90", "3", "y", "07:00", "09:00", "n", "", "s", cli.QUIT)
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [
        make_flexible_event("Gym", 90, 3, "07:00", "09:00")
    ]
    assert "already have" not in capsys.readouterr().out  # its own name is fine


def test_enter_keeps_every_flexible_value(tmp_path, type_in):
    gym = make_flexible_event("Gym", 60, 2, "07:00", "09:00", True)
    path, flexible = saved_files(tmp_path, flexible=[gym])
    # name, duration, times, preferred time?, from, to, another?, repeats
    type_in("5", "1", "c", *[""] * 8, "s", cli.QUIT)
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [gym]


def test_remove_a_preferred_time(tmp_path, type_in):
    gym = make_flexible_event("Gym", 60, 2, "07:00", "09:00")
    path, flexible = saved_files(tmp_path, flexible=[gym])
    type_in("5", "1", "c", "", "", "", "n", "", "s", cli.QUIT)
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [make_flexible_event("Gym", 60, 2)]


def test_input_closing_exits_cleanly(tmp_path, type_in):
    type_in("y", "1", "Half-entered")
    assert cli.run(tmp_path / "events.json") == 0


# One-off events: saved for the current week only

NIGHT = ["3", "Night shift", "monday", "22:00", "06:00"]  # menu 3 and its answers
TUESDAY = date(2026, 12, 29)  # a Tuesday; its week starts Monday 28 Dec
NEXT_MONDAY = date(2027, 1, 4)
SHIFT_LINE = "Monday     22:00-06:00  Night shift (ends the next day)"


def test_one_off_event_is_listed_and_saved_for_the_week(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in(*NIGHT, "a", cli.QUIT)
    cli.run(path, today=TUESDAY)
    out = capsys.readouterr().out
    assert "Your one-off events (this week only):" in out
    assert SHIFT_LINE in out
    assert load_events(path) == [MATHS]  # fixed events untouched

    # Still there when the program is opened again later the same week.
    type_in(cli.QUIT)
    cli.run(path, today=date(2026, 12, 31))
    assert SHIFT_LINE in capsys.readouterr().out.split("Goodbye.")[-2]


def test_one_off_is_gone_in_a_new_week(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in(*NIGHT, "a", cli.QUIT)
    cli.run(path, today=TUESDAY)
    capsys.readouterr()

    type_in(cli.QUIT)
    cli.run(path, today=NEXT_MONDAY)
    assert "Night shift" not in capsys.readouterr().out


def test_only_one_off_saved_still_shows_at_start(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path)  # no fixed or flexible events
    type_in("y", *NIGHT, "a", cli.QUIT)
    cli.run(path, today=TUESDAY)
    capsys.readouterr()

    type_in(cli.QUIT)  # no "create a schedule?" question this time
    cli.run(path, today=TUESDAY)
    out = capsys.readouterr().out
    assert "No saved events." not in out
    assert SHIFT_LINE in out


def test_failed_save_does_not_add_one_off(tmp_path, type_in, capsys, monkeypatch):
    path, _ = saved_files(tmp_path, fixed=[MATHS])

    def crash(*args):
        raise OSError("disk problem")

    monkeypatch.setattr(cli, "save_one_offs", crash)
    type_in(*NIGHT, "a", "5", cli.QUIT)
    cli.run(path, today=TUESDAY)
    out = capsys.readouterr().out
    assert "wasn't added" in out
    assert "Your one-off events" not in out


def test_one_off_can_be_discarded(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in(*NIGHT, "d", "4", cli.QUIT)  # then generate: nothing to show
    cli.run(path)
    out = capsys.readouterr().out
    assert "Discarded." in out
    assert "Night shift" not in out.split("Discarded.")[1]


def test_sunday_night_shift_says_part_is_next_week(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("3", "Night shift", "sunday", "22:00", "06:00", "a", cli.QUIT)
    cli.run(path)
    assert "next week" in capsys.readouterr().out


def test_one_off_appears_in_the_timetable(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("3", "Cover shift", "friday", "13:00", "15:00", "a", "4", cli.QUIT)
    cli.run(path)
    grid = capsys.readouterr().out.split("8. Quit")[-2]  # between the last two menus
    assert "Cover" in grid


def test_flexible_events_work_around_a_one_off():
    cover = make_one_off("Cover shift", "Monday", "07:00", "21:00")
    # Monday has no room left for gym (45 minutes' gap needed), so it goes elsewhere.
    placed, _ = schedule(all_pieces([cover]), [make_flexible_event("Gym", 60, 1)])
    assert placed[0].day != "Monday"


def test_overnight_clash_with_next_day_can_be_added_anyway(tmp_path, type_in, capsys):
    early = make_event("Early lab", "Tuesday", "05:00", "07:00")
    path, _ = saved_files(tmp_path, fixed=[early])
    type_in(*NIGHT, "y", "a", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "That clashes" in out
    assert "Early lab" in out
    assert "Saved for this week." in out


def test_overnight_clash_can_be_changed(tmp_path, type_in, capsys):
    early = make_event("Early lab", "Tuesday", "05:00", "07:00")
    path, _ = saved_files(tmp_path, fixed=[early])
    type_in(*NIGHT, "n", "c", "20:00", "04:00", "a", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Monday     20:00-04:00  Night shift (ends the next day)" in out


def test_overnight_clash_can_be_discarded(tmp_path, type_in, capsys):
    early = make_event("Early lab", "Tuesday", "05:00", "07:00")
    path, _ = saved_files(tmp_path, fixed=[early])
    type_in(*NIGHT, "n", "d", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Discarded." in out
    assert "Your one-off events" not in out


def test_one_off_can_be_deleted_from_the_list(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in(*NIGHT, "a", "5", "2", "d", "y", cli.QUIT)  # it is number 2, after Maths
    cli.run(path)
    out = capsys.readouterr().out
    assert "Deleted." in out
    assert "Night shift" not in out.split("Deleted.")[1]
    assert load_events(path) == [MATHS]

    type_in(cli.QUIT)  # and it stays deleted
    cli.run(path)
    assert "Night shift" not in capsys.readouterr().out


def test_one_off_can_be_changed_from_the_list(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in(*NIGHT, "a", "5", "2", "c", "", "", "23:00", "", "s", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Monday     23:00-06:00  Night shift (ends the next day)" in out.split("Saved.")[-1]


def test_delete_all_also_clears_one_offs(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in(*NIGHT, "a", "6", "y", "5", cli.QUIT)  # then try the change list
    cli.run(path)
    out = capsys.readouterr().out
    assert "1 fixed, 1 one-off and 0 flexible" in out
    assert "You don't have any events yet." in out

    type_in("n")  # nothing left in the file either
    cli.run(path)
    assert "No saved events." in capsys.readouterr().out


# Setting the start and end of your day (menu 7)


def test_day_can_be_set_and_is_saved(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("7", "08:30", "23:30", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Your day is now 08:30-23:30." in out
    assert load_settings(tmp_path / "settings.json") == DaySettings("08:30", "23:30")

    type_in(cli.QUIT)  # the next run offers the saved day
    cli.run(path)
    assert "(now 08:30-23:30)" in capsys.readouterr().out


def test_enter_keeps_the_current_day(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("7", "", "", cli.QUIT)
    cli.run(path)
    assert "Your day is now 07:00-22:00." in capsys.readouterr().out


def test_bad_day_times_are_asked_again(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("7", "8am", "08:00", "08:30", "10:00", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Leave off am/pm" in out
    assert "at least 1 hour long" in out
    assert "Your day is now 08:00-10:00." in out


def test_timetable_stays_inside_the_day(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, flexible=[make_flexible_event("Gym", 60, 7)])
    type_in("7", "20:00", "23:00", "4", "n", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    grid = out.split("8. Quit")[-2]
    assert "19:00" not in grid  # nothing before the day starts
    assert "20:00" in grid


def test_failed_save_keeps_the_old_day(tmp_path, type_in, capsys, monkeypatch):
    path, _ = saved_files(tmp_path, fixed=[MATHS])

    def crash(*args):
        raise OSError("disk problem")

    monkeypatch.setattr(cli, "save_settings", crash)
    type_in("7", "08:00", "20:00", "7", "", "", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "your day wasn't changed" in out
    assert "(now 07:00-22:00)" in out


def test_delete_all_leaves_the_day_alone(tmp_path, type_in, capsys):
    path, _ = saved_files(tmp_path, fixed=[MATHS])
    type_in("7", "08:00", "20:00", "6", "y", cli.QUIT)
    cli.run(path)
    assert load_settings(tmp_path / "settings.json") == DaySettings("08:00", "20:00")


# How much of the week is over (S2)


@pytest.mark.parametrize(
    "minutes, text",
    [(0, "0 min"), (5, "5 min"), (45, "45 min"), (60, "1 h"), (90, "1 h 30 min"),
     (120, "2 h"), (1500, "25 h")],
)  # fmt: skip
def test_format_minutes(minutes, text):
    assert cli.format_minutes(minutes) == text


def test_report_says_how_much_time_is_over(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    early = make_flexible_event("Early run", 60, 2, "05:00", "06:30")  # can't fit
    study = make_flexible_event("Study", 90, 1, "05:00", "06:30")  # can't fit
    save_events([early, study], flexible)
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Early run: placed 0 of 2 times (2 h couldn't be placed)" in out
    assert "Study: placed 0 of 1 times (1 h 30 min couldn't be placed)" in out
    assert "The week is over by 3 h 30 min in total." in out


def test_no_over_by_line_when_everything_fits(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    save_events([make_flexible_event("Gym", 60, 1)], tmp_path / "flexible_events.json")
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    assert "over by" not in capsys.readouterr().out


def test_partly_placed_event_counts_only_what_is_missing(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    # Seven days all blocked except Sunday, so only one of three Walks fits.
    blocked = [make_event("Busy", day, "07:00", "22:00") for day in DAYS[:6]]
    save_events(blocked, path)
    save_events([make_flexible_event("Walk", 30, 3)], tmp_path / "flexible_events.json")
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "Walk: placed 1 of 3 times (1 h couldn't be placed)" in out
    assert "The week is over by 1 h in total." in out


# The report gives the real reason for each event that didn't fit


def generate_report(tmp_path, type_in, capsys, *, fixed=(), flexible=(), day=None):
    """Run the program, optionally set the day, generate, and return the output."""
    path = tmp_path / "events.json"
    save_events(list(fixed), path)
    save_events(list(flexible), tmp_path / "flexible_events.json")
    answers = ["7", *day] if day else []
    type_in(*answers, "4", "n", cli.QUIT)
    cli.run(path)
    return capsys.readouterr().out


def test_reason_outside_your_day(tmp_path, type_in, capsys):
    early = make_flexible_event("Early run", 60, 2, "05:00", "06:30")
    out = generate_report(tmp_path, type_in, capsys, flexible=[early])
    assert "Why: its preferred time (05:00-06:30) is outside your day (07:00-22:00)." in out
    assert "Fix: Change your day (menu option 7) or its preferred time." in out
    assert "Try fewer times" not in out


def test_reason_follows_the_day_you_set(tmp_path, type_in, capsys):
    read = make_flexible_event("Read", 30, 1, "20:00", "22:00")
    out = generate_report(
        tmp_path, type_in, capsys, flexible=[read], day=["08:00", "18:00"]
    )
    assert "is outside your day (08:00-18:00)." in out


def test_reason_event_longer_than_your_day(tmp_path, type_in, capsys):
    study = make_flexible_event("Study", 90, 1)
    out = generate_report(
        tmp_path, type_in, capsys, flexible=[study], day=["10:00", "11:00"]
    )
    assert "Why: it takes 1 h 30 min, but your day (10:00-11:00) is only 1 h long." in out
    assert "lengthen your day" in out


def test_reason_only_part_of_the_preferred_time_is_in_your_day(tmp_path, type_in, capsys):
    run = make_flexible_event("Run", 60, 1, "06:30", "07:30")
    out = generate_report(tmp_path, type_in, capsys, flexible=[run])
    assert "only 30 min of its preferred time (06:30-07:30) is inside your day" in out


def test_reason_no_days_have_room(tmp_path, type_in, capsys):
    blocked = [make_event("Busy", day, "07:00", "22:00") for day in DAYS[:6]]
    walk = make_flexible_event("Walk", 30, 3)
    out = generate_report(tmp_path, type_in, capsys, fixed=blocked, flexible=[walk])
    assert "no more days have a free 30 min slot" in out
    assert "once a day" in out
    assert "let it happen more than once a day" in out


def test_reason_no_room_for_an_event_that_may_repeat(tmp_path, type_in, capsys):
    blocked = [make_event("Busy", day, "07:00", "22:00") for day in DAYS]
    walk = make_flexible_event("Walk", 30, 3, repeats=True)
    out = generate_report(tmp_path, type_in, capsys, fixed=blocked, flexible=[walk])
    assert "there isn't enough free time left" in out
    assert "more than once a day" not in out


# Several preferred times (S7)

RUN = make_flexible_event("Run", 60, 3, windows=[("06:00", "08:00"), ("19:00", "21:00")])


def test_add_a_flexible_event_with_two_preferred_times(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    type_in(
        "y", "2", "Run", "60", "3",
        "y", "06:00", "08:00",  # first preferred time
        "y", "19:00", "21:00",  # another one (two is the most, so no more questions)
        "n",  # can't repeat in a day
        "a", cli.QUIT,
    )  # fmt: skip
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [RUN]
    assert "Run: 60 min, 3x a week, between 06:00 and 08:00 or 19:00 and 21:00" in (
        capsys.readouterr().out
    )


def test_overlapping_preferred_time_is_asked_again(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    type_in(
        "y", "2", "Run", "60", "3",
        "y", "06:00", "08:00", "y",
        "07:00", "09:00",  # overlaps the first, so refused
        "19:00", "21:00",
        "n", "a", cli.QUIT,
    )  # fmt: skip
    cli.run(path)
    assert "That overlaps your other preferred time (06:00-08:00)." in capsys.readouterr().out
    assert load_events(flexible, make_flexible_event) == [RUN]


def test_two_preferred_times_is_the_limit(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    flexible = tmp_path / "flexible_events.json"
    type_in(
        "y", "2", "Run", "60", "3", "y",
        "06:00", "08:00", "y",
        "19:00", "21:00",  # the second: no "another?" question follows
        "n", "a", cli.QUIT,
    )  # fmt: skip
    cli.run(path)
    assert "the most preferred times an event can have (2)" in capsys.readouterr().out
    assert len(load_events(flexible, make_flexible_event)[0].windows) == 2


def test_enter_keeps_both_preferred_times(tmp_path, type_in):
    path, flexible = saved_files(tmp_path, flexible=[RUN])
    # name, duration, times, preferred time?, from, to, another? (Y), from, to, repeats
    type_in("5", "1", "c", *[""] * 10, "s", cli.QUIT)
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [RUN]


def test_answering_n_drops_the_later_preferred_times(tmp_path, type_in):
    path, flexible = saved_files(tmp_path, flexible=[RUN])
    type_in("5", "1", "c", "", "", "", "", "", "", "n", "", "s", cli.QUIT)
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [
        make_flexible_event("Run", 60, 3, "06:00", "08:00")
    ]


def test_a_preferred_time_can_be_added_when_changing(tmp_path, type_in):
    one = make_flexible_event("Run", 60, 3, "06:00", "08:00")
    path, flexible = saved_files(tmp_path, flexible=[one])
    type_in(
        "5", "1", "c", "", "", "", "", "", "",
        "y",  # another one, though it only had one
        "19:00", "21:00", "", "s", cli.QUIT,
    )  # fmt: skip
    cli.run(path)
    assert load_events(flexible, make_flexible_event) == [RUN]


def test_report_when_every_preferred_time_is_outside_your_day(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    night = make_flexible_event(
        "Night run", 60, 2, windows=[("03:00", "05:00"), ("22:30", "23:59")]
    )
    save_events([night], tmp_path / "flexible_events.json")
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert "all its preferred times (03:00-05:00 and 22:30-23:59) are outside your day" in out


def test_report_when_the_day_cuts_the_preferred_times_short(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    run = make_flexible_event("Run", 60, 1, windows=[("06:30", "07:30"), ("21:30", "22:30")])
    save_events([run], tmp_path / "flexible_events.json")
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    out = capsys.readouterr().out
    assert (
        "the most of any preferred time (06:30-07:30 and 21:30-22:30) "
        "inside your day (07:00-22:00) is only 30 min"
    ) in out

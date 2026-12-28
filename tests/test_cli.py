import pytest

from auto_schedule import cli
from auto_schedule.events import make_event, make_flexible_event
from auto_schedule.storage import load_events, save_events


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
    type_in("y", "2", "Gym", "90", "3", "y", "07:00", "08:00", "08:30", "n", "a", cli.QUIT)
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
    type_in("3", cli.QUIT)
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
    type_in("3", cli.QUIT)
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
    type_in("3", cli.QUIT)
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
    type_in("4", "y", cli.QUIT)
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
    type_in("4", "n", cli.QUIT)
    cli.run(path)
    assert load_events(path) == [maths]
    assert load_events(flexible, make_flexible_event) == [gym]
    assert "Cancelled." in capsys.readouterr().out


def test_delete_all_with_nothing_saved(tmp_path, type_in, capsys):
    type_in("y", "4", cli.QUIT)
    cli.run(tmp_path / "events.json")
    assert "Nothing to delete." in capsys.readouterr().out


def test_input_closing_exits_cleanly(tmp_path, type_in):
    type_in("y", "1", "Half-entered")
    assert cli.run(tmp_path / "events.json") == 0

import pytest

from auto_schedule import cli
from auto_schedule.events import make_event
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
        "2",
    )
    assert cli.run(path) == 0
    assert load_events(path) == [make_event("Databases", "Monday", "09:00", "11:00")]
    out = capsys.readouterr().out
    assert "isn't a day" in out
    assert "isn't a valid time" in out
    assert "at least 5 minutes" in out

    type_in("2")
    cli.run(path)
    assert "Monday     09:00-11:00  Databases" in capsys.readouterr().out


def test_discard_saves_nothing(tmp_path, type_in):
    path = tmp_path / "events.json"
    type_in("y", "1", "Gym", "Monday", "09:00", "10:00", "d", "2")
    cli.run(path)
    assert not path.exists()


def test_adding_keeps_earlier_events(tmp_path, type_in):
    path = tmp_path / "events.json"
    first = make_event("Maths", "Monday", "09:00", "10:00")
    save_events([first], path)
    type_in("1", "Work", "Friday", "17:00", "21:00", "a", "2")
    cli.run(path)
    assert load_events(path) == [first, make_event("Work", "Friday", "17:00", "21:00")]


def test_damaged_file_is_not_overwritten(tmp_path, type_in, capsys):
    path = tmp_path / "events.json"
    path.write_text("oops", encoding="utf-8")
    type_in()
    assert cli.run(path) == 1
    assert path.read_text(encoding="utf-8") == "oops"
    assert "Couldn't read" in capsys.readouterr().out


def test_input_closing_exits_cleanly(tmp_path, type_in):
    type_in("y", "1", "Half-entered")
    assert cli.run(tmp_path / "events.json") == 0

from auto_schedule.events import DAYS, make_event, make_flexible_event
from auto_schedule.scheduler import schedule


def flex(name, duration, times, **kwargs):
    return make_flexible_event(name, duration, times, **kwargs)


def block_days(*days):
    """Fixed events that fill your whole day on these days."""
    return [make_event("Busy", day, "07:00", "22:00") for day in days]


def test_goes_to_the_days_with_most_free_time():
    lectures = [
        make_event("Lecture", day, "09:00", "17:00")
        for day in ("Monday", "Tuesday", "Wednesday")
    ]
    placed, shortfalls = schedule(lectures, [flex("Gym", 90, 3)])
    assert [p.day for p in placed] == ["Thursday", "Friday", "Saturday"]
    assert all((p.start, p.end) == ("07:00", "08:30") for p in placed)
    assert shortfalls == []


def test_once_a_day_unless_repeats_are_allowed():
    placed, shortfalls = schedule([], [flex("Walk", 30, 7)])
    assert sorted(p.day for p in placed) == sorted(DAYS)
    assert shortfalls == []


def test_too_few_days_for_a_once_a_day_event():
    walk = flex("Walk", 30, 3)
    placed, shortfalls = schedule(block_days(*DAYS[:6]), [walk])
    assert [p.day for p in placed] == ["Sunday"]
    assert shortfalls == [(walk, 2)]


def test_repeats_fit_several_in_one_day_with_gaps():
    walk = flex("Walk", 30, 3, repeats=True)
    placed, shortfalls = schedule(block_days(*DAYS[:6]), [walk])
    assert {p.day for p in placed} == {"Sunday"}
    # 45 minutes between each one
    assert [(p.start, p.end) for p in placed] == [
        ("07:00", "07:30"),
        ("08:15", "08:45"),
        ("09:30", "10:00"),
    ]
    assert shortfalls == []


def test_keeps_45_minutes_from_fixed_events():
    fixed = [make_event("Class", "Monday", "08:00", "09:00")] + block_days(*DAYS[1:])
    study = flex("Study", 60, 1, window_start="07:00", window_end="12:00")
    placed, _ = schedule(fixed, [study])
    assert (placed[0].day, placed[0].start) == ("Monday", "09:45")


def test_stays_inside_the_preferred_window():
    placed, _ = schedule([], [flex("Run", 60, 3, window_start="18:00", window_end="20:00")])
    assert len(placed) == 3
    assert all("18:00" <= p.start and p.end <= "20:00" for p in placed)


def test_window_exactly_as_long_as_the_event():
    placed, shortfalls = schedule(
        [], [flex("Run", 60, 1, window_start="18:00", window_end="19:00")]
    )
    assert (placed[0].start, placed[0].end) == ("18:00", "19:00")
    assert shortfalls == []


def test_a_window_outside_your_day_cannot_be_used():
    early = flex("Early run", 60, 1, window_start="05:00", window_end="06:30")
    placed, shortfalls = schedule([], [early])
    assert placed == []
    assert shortfalls == [(early, 1)]


def test_events_with_a_narrow_window_are_placed_first():
    # Only Monday is free. If the anytime event went first it would take
    # 07:00 and leave no room for the one that must be 07:00-08:00.
    anytime = flex("Reading", 60, 1)
    early = flex("Early run", 60, 1, window_start="07:00", window_end="08:00")
    placed, shortfalls = schedule(block_days(*DAYS[1:]), [anytime, early])
    assert len(placed) == 2
    assert shortfalls == []


def test_same_result_every_time():
    events = [flex("Gym", 60, 3), flex("Reading", 45, 4)]
    fixed = [make_event("Lecture", "Monday", "09:00", "11:00")]
    assert schedule(fixed, events) == schedule(fixed, events)


def test_results_are_in_week_order():
    placed, _ = schedule([], [flex("Gym", 60, 3), flex("Reading", 30, 3)])
    keys = [(DAYS.index(p.day), p.start) for p in placed]
    assert keys == sorted(keys)

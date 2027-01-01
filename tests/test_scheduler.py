import random

from auto_schedule.events import DAYS, make_event, make_flexible_event, to_minutes
from auto_schedule.scheduler import next_timetable, schedule, shortfall_reason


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


LECTURES = [
    make_event("Lecture", day, "09:00", "17:00")
    for day in ("Monday", "Tuesday", "Wednesday")
]
EVENTS = [
    flex("Gym", 90, 3),
    flex("Reading", 60, 4),
    flex("Run", 45, 2, window_start="18:00", window_end="20:00"),
]


def assert_valid(fixed, flexibles, placed):
    """Every rule: your day, preferred windows, 45-minute gaps, once a day."""
    per_day = {
        day: [(to_minutes(e.start), to_minutes(e.end), None) for e in fixed if e.day == day]
        for day in DAYS
    }
    for item in placed:
        event = next(e for e in flexibles if e.name == item.name)
        start, end = to_minutes(item.start), to_minutes(item.end)
        assert to_minutes("07:00") <= start and end <= to_minutes("22:00")
        assert end - start == event.duration
        if event.windows:  # inside at least one of its preferred times
            assert any(
                to_minutes(window_start) <= start and end <= to_minutes(window_end)
                for window_start, window_end in event.windows
            )
        per_day[item.day].append((start, end, item.name))
    for items in per_day.values():
        items.sort()
        for (_, end, name), (start, _, next_name) in zip(items, items[1:]):
            if name is None and next_name is None:
                continue  # fixed events may touch each other
            assert start - end >= 45
        names = [name for _, _, name in items if name is not None]
        for event in flexibles:
            if not event.repeats:
                assert names.count(event.name) <= 1


def test_alternatives_follow_every_rule():
    for seed in range(30):
        placed, shortfalls = schedule(LECTURES, EVENTS, random.Random(seed))
        assert shortfalls == []
        assert len(placed) == 3 + 4 + 2
        assert_valid(LECTURES, EVENTS, placed)


def test_alternatives_use_the_whole_day():
    gym = flex("Gym", 60, 1)
    starts = [
        schedule([], [gym], random.Random(seed))[0][0].start for seed in range(60)
    ]
    assert min(starts) < "09:00"
    assert max(starts) > "17:00"


def test_the_same_seed_gives_the_same_timetable():
    first = schedule(LECTURES, EVENTS, random.Random(3))
    assert first == schedule(LECTURES, EVENTS, random.Random(3))


def test_next_timetable_is_new_and_valid():
    rng = random.Random(1)
    baseline, _ = schedule(LECTURES, EVENTS)
    seen = {tuple(baseline)}
    for _ in range(5):
        placed, shortfalls = next_timetable(LECTURES, EVENTS, seen, rng)
        assert tuple(placed) not in seen
        assert len(placed) >= len(baseline)  # different, not worse
        assert_valid(LECTURES, EVENTS, placed)
        seen.add(tuple(placed))


def test_no_next_timetable_when_there_is_only_one():
    run = flex("Run", 60, 1, window_start="07:00", window_end="08:00")
    fixed = block_days(*DAYS[1:])  # only Monday is free
    baseline, _ = schedule(fixed, [run])
    assert next_timetable(fixed, [run], {tuple(baseline)}, random.Random(0)) is None


def test_results_are_in_week_order():
    placed, _ = schedule([], [flex("Gym", 60, 3), flex("Reading", 30, 3)])
    keys = [(DAYS.index(p.day), p.start) for p in placed]
    assert keys == sorted(keys)


# Your day can be set: nothing is placed outside it


def test_events_stay_inside_a_shorter_day():
    day = (to_minutes("10:00"), to_minutes("12:00"))
    placed, shortfalls = schedule([], [make_flexible_event("Gym", 60, 7)], day=day)
    assert len(placed) == 7
    assert not shortfalls
    for event in placed:
        assert "10:00" <= event.start and event.end <= "12:00"


def test_a_later_day_moves_events_later():
    day = (to_minutes("20:00"), to_minutes("23:30"))
    placed, _ = schedule([], [make_flexible_event("Gym", 60, 1)], day=day)
    assert placed[0].start == "20:00"
    assert placed[0].end <= "23:30"


def test_event_longer_than_the_day_is_not_placed():
    day = (to_minutes("10:00"), to_minutes("11:00"))
    placed, shortfalls = schedule([], [make_flexible_event("Study", 90, 2)], day=day)
    assert placed == []
    assert shortfalls[0][1] == 2


def test_fixed_events_outside_the_day_still_block_time():
    # Work runs 06:00-09:00 on Monday, so with a 07:00 day start and 45 minutes'
    # gap, Monday's earliest start is 09:45.
    work = make_event("Work", "Monday", "06:00", "09:00")
    day = (to_minutes("07:00"), to_minutes("12:00"))
    placed, _ = schedule([work], [make_flexible_event("Gym", 60, 7)], day=day)
    monday = [event for event in placed if event.day == "Monday"]
    assert monday and monday[0].start == "09:45"


def test_alternatives_also_stay_inside_the_day():
    day = (to_minutes("09:00"), to_minutes("13:00"))
    flexible = [make_flexible_event("Gym", 60, 3)]
    rng = random.Random(1)
    placed, shortfalls = schedule([], flexible, day=day)
    seen = {tuple(placed)}
    for _ in range(5):
        result = next_timetable([], flexible, seen, rng, day=day)
        assert result is not None
        for event in result[0]:
            assert "09:00" <= event.start and event.end <= "13:00"
        seen.add(tuple(result[0]))


# Why an event couldn't be placed


def test_reason_preferred_time_outside_the_day():
    early = flex("Early run", 60, 1, window_start="05:00", window_end="06:30")
    assert shortfall_reason(early) == ("outside_day", None)


def test_reason_preferred_time_outside_a_shorter_day():
    evening = flex("Read", 30, 1, window_start="20:00", window_end="22:00")
    day = (to_minutes("08:00"), to_minutes("18:00"))
    assert shortfall_reason(evening, day) == ("outside_day", None)


def test_reason_event_longer_than_your_day():
    day = (to_minutes("10:00"), to_minutes("11:00"))
    assert shortfall_reason(flex("Study", 90, 1), day) == (
        "too_long",
        (to_minutes("10:00"), to_minutes("11:00")),
    )


def test_reason_only_part_of_the_preferred_time_is_in_the_day():
    run = flex("Run", 60, 1, window_start="06:30", window_end="07:30")
    assert shortfall_reason(run) == (
        "too_long",
        (to_minutes("07:00"), to_minutes("07:30")),
    )


def test_reason_days_are_taken():
    assert shortfall_reason(flex("Gym", 60, 7)) == (
        "full",
        (to_minutes("07:00"), to_minutes("22:00")),
    )


# Several preferred times: the event may use any of them


def test_event_is_placed_in_one_of_its_preferred_times():
    run = flex("Run", 60, 7, windows=[("06:00", "08:00"), ("19:00", "21:00")])
    placed, shortfalls = schedule([], [run])
    assert shortfalls == []
    for item in placed:
        assert item.start in ("07:00", "07:15", "19:00", "19:15", "19:30", "19:45", "20:00")


def test_second_window_is_used_when_the_first_is_taken():
    run = flex("Run", 60, 1, windows=[("07:00", "08:00"), ("19:00", "20:00")])
    morning_busy = [make_event("Class", day, "07:00", "09:00") for day in DAYS]
    placed, shortfalls = schedule(morning_busy, [run])
    assert shortfalls == []
    assert placed[0].start == "19:00"


def test_only_the_part_of_each_window_inside_your_day_is_used():
    run = flex("Run", 30, 1, windows=[("06:00", "08:00"), ("21:00", "23:00")])
    day = (to_minutes("07:30"), to_minutes("21:30"))
    placed, _ = schedule([], [run], day=day)
    assert placed[0].start in ("07:30", "21:00")


def test_alternatives_use_every_window():
    run = flex("Run", 60, 1, windows=[("07:00", "08:00"), ("19:00", "20:00")])
    rng = random.Random(3)
    seen = set()
    starts = set()
    placed, _ = schedule([], [run])
    seen.add(tuple(placed))
    starts.add(placed[0].start)
    for _ in range(12):
        result = next_timetable([], [run], seen, rng)
        if result is None:
            break
        seen.add(tuple(result[0]))
        starts.add(result[0][0].start)
    assert {"07:00", "19:00"} <= starts


def test_reason_all_windows_outside_the_day():
    run = flex("Run", 60, 1, windows=[("04:00", "05:30"), ("22:30", "23:59")])
    assert shortfall_reason(run) == ("outside_day", None)


def test_reason_uses_the_longest_usable_window():
    run = flex("Run", 60, 1, windows=[("06:30", "07:30"), ("20:00", "21:30")])
    day = (to_minutes("07:00"), to_minutes("22:00"))
    assert shortfall_reason(run, day) == (
        "full",
        (to_minutes("20:00"), to_minutes("21:30")),
    )

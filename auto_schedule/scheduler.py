"""Decides when flexible events happen, around the fixed events.

For each time an event has to happen, the program picks a day and a start time.
Without a random generator it always takes the day with the most free time and
the earliest slot, so the first timetable is always the same. With one, it picks
at random (still obeying every rule), which is how alternatives are made.
"""

from dataclasses import dataclass

from auto_schedule.events import DAYS, to_minutes, to_time

# Your day, until the user can set it themselves.
DAY_START = to_minutes("07:00")
DAY_END = to_minutes("22:00")
BUFFER_MINUTES = 45  # gap between a flexible event and any other event
ROUND_TO = 15  # start times are on the quarter hour


@dataclass(frozen=True)
class PlacedEvent:
    """A flexible event with the day and time the program chose."""

    name: str
    day: str
    start: str
    end: str


def _windows(event):
    """The (start, end) minutes the event may happen in, within your day."""
    if event.window_start is None:
        return [(DAY_START, DAY_END)]
    start = max(DAY_START, to_minutes(event.window_start))
    end = min(DAY_END, to_minutes(event.window_end))
    return [(start, end)] if start < end else []


def _round_up(minutes):
    return -(-minutes // ROUND_TO) * ROUND_TO


def _valid_starts(busy, window, duration):
    """Every start in window that keeps BUFFER_MINUTES from everything busy.

    busy is a list of (start, end) minutes. Starts are on the quarter hour, in
    order, so the first one is the earliest.
    """
    window_start, window_end = window
    starts = []
    start = _round_up(window_start)
    while start + duration <= window_end:
        finish = start + duration
        if all(
            finish + BUFFER_MINUTES <= busy_start or start >= busy_end + BUFFER_MINUTES
            for busy_start, busy_end in busy
        ):
            starts.append(start)
        start += ROUND_TO
    return starts


def _free_minutes(busy):
    """How much of your day is not taken, counting overlaps once."""
    taken = 0
    last_end = DAY_START
    for start, end in sorted(busy):
        start, end = max(start, last_end), min(end, DAY_END)
        if end > start:
            taken += end - start
            last_end = end
    return (DAY_END - DAY_START) - taken


def _place(event, busy, days_used, rng=None):
    """The (day, start) for one occurrence of the event, or None.

    Without rng: the day with the most free time, at its earliest slot. With
    rng: a random day (more free time makes a day likelier) and a random start
    anywhere in the event's span.
    """
    options = []  # (day, every valid start that day)
    for day in DAYS:
        if day in days_used and not event.repeats:
            continue
        starts = [
            start
            for window in _windows(event)
            for start in _valid_starts(busy[day], window, event.duration)
        ]
        if starts:
            options.append((day, starts))
    if not options:
        return None

    if rng is None:
        day, starts = min(
            options, key=lambda o: (-_free_minutes(busy[o[0]]), DAYS.index(o[0]))
        )
        return day, min(starts)
    weights = [max(_free_minutes(busy[day]), 1) for day, _ in options]
    day, starts = rng.choices(options, weights=weights)[0]
    return day, rng.choice(starts)


def _difficulty(event):
    """Pickiest first: narrowest window, then longest, then most often."""
    window_minutes = sum(end - start for start, end in _windows(event))
    return (window_minutes, -event.duration, -event.times)


def schedule(fixed_events, flexible_events, rng=None):
    """Place every flexible event around the fixed ones.

    Returns (placed, shortfalls). placed is a list of PlacedEvent. shortfalls
    lists (event, missing) for events that couldn't all be placed. Pass a
    random.Random as rng for a random (but still valid) timetable.
    """
    busy = {day: [] for day in DAYS}
    for event in fixed_events:
        busy[event.day].append((to_minutes(event.start), to_minutes(event.end)))

    placed = []
    shortfalls = []
    for event in sorted(flexible_events, key=_difficulty):
        days_used = set()
        missing = 0
        for _ in range(event.times):
            spot = _place(event, busy, days_used, rng)
            if spot is None:
                missing += 1
                continue
            day, start = spot
            end = start + event.duration
            busy[day].append((start, end))
            days_used.add(day)
            placed.append(PlacedEvent(event.name, day, to_time(start), to_time(end)))
        if missing:
            shortfalls.append((event, missing))

    placed.sort(key=lambda p: (DAYS.index(p.day), p.start))
    return placed, shortfalls


def next_timetable(fixed_events, flexible_events, seen, rng, tries=50):
    """A random valid timetable that isn't in seen, or None if none turns up.

    seen holds tuple(placed) for each timetable already shown. A new timetable
    must place at least as many events as the standard one, so "different"
    never means "worse".
    """
    _, baseline = schedule(fixed_events, flexible_events)
    allowed_missing = sum(missing for _, missing in baseline)
    for _ in range(tries):
        placed, shortfalls = schedule(fixed_events, flexible_events, rng)
        if sum(missing for _, missing in shortfalls) > allowed_missing:
            continue
        if tuple(placed) in seen:
            continue
        return placed, shortfalls
    return None

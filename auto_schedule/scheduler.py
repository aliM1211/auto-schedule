"""Decides when flexible events happen, around the fixed events.

For each time an event has to happen, the program picks a day and a start time.
Without a random generator it always takes the day with the most free time and
the earliest slot, so the first timetable is always the same. With one, it picks
at random (still obeying every rule), which is how alternatives are made.
"""

from dataclasses import dataclass

from auto_schedule.events import DAYS, to_minutes, to_time

# The default day. The user can set their own; it is passed around as a
# (start, end) pair of minutes called `day`.
DAY_START = to_minutes("07:00")
DAY_END = to_minutes("22:00")
DEFAULT_DAY = (DAY_START, DAY_END)
BUFFER_MINUTES = 45  # gap between a flexible event and any other event
ROUND_TO = 15  # start times are on the quarter hour


@dataclass(frozen=True)
class PlacedEvent:
    """A flexible event with the day and time the program chose."""

    name: str
    day: str
    start: str
    end: str


def _windows(event, day):
    """The (start, end) minutes the event may happen in, within your day."""
    day_start, day_end = day
    if not event.windows:
        return [day]
    windows = []
    for window_start, window_end in event.windows:
        start = max(day_start, to_minutes(window_start))
        end = min(day_end, to_minutes(window_end))
        if start < end:  # the part of this preferred time inside your day
            windows.append((start, end))
    return windows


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


def _free_minutes(busy, day):
    """How much of your day is not taken, counting overlaps once."""
    day_start, day_end = day
    taken = 0
    last_end = day_start
    for start, end in sorted(busy):
        start, end = max(start, last_end), min(end, day_end)
        if end > start:
            taken += end - start
            last_end = end
    return (day_end - day_start) - taken


def _place(event, busy, days_used, day, rng=None):
    """The (day, start) for one occurrence of the event, or None.

    Without rng: the day with the most free time, at its earliest slot. With
    rng: a random day (more free time makes a day likelier) and a random start
    anywhere in the event's span.
    """
    options = []  # (day name, every valid start that day)
    for name in DAYS:
        if name in days_used and not event.repeats:
            continue
        starts = [
            start
            for window in _windows(event, day)
            for start in _valid_starts(busy[name], window, event.duration)
        ]
        if starts:
            options.append((name, starts))
    if not options:
        return None

    if rng is None:
        name, starts = min(
            options, key=lambda o: (-_free_minutes(busy[o[0]], day), DAYS.index(o[0]))
        )
        return name, min(starts)
    weights = [max(_free_minutes(busy[name], day), 1) for name, _ in options]
    name, starts = rng.choices(options, weights=weights)[0]
    return name, rng.choice(starts)


def _difficulty(event, day):
    """Pickiest first: narrowest window, then longest, then most often."""
    window_minutes = sum(end - start for start, end in _windows(event, day))
    return (window_minutes, -event.duration, -event.times)


def schedule(fixed_events, flexible_events, rng=None, day=DEFAULT_DAY):
    """Place every flexible event around the fixed ones.

    Returns (placed, shortfalls). placed is a list of PlacedEvent. shortfalls
    lists (event, missing) for events that couldn't all be placed. Pass a
    random.Random as rng for a random (but still valid) timetable. Events are
    only placed inside day, a (start, end) pair of minutes.
    """
    busy = {day: [] for day in DAYS}
    for event in fixed_events:
        busy[event.day].append((to_minutes(event.start), to_minutes(event.end)))

    placed = []
    shortfalls = []
    for event in sorted(flexible_events, key=lambda e: _difficulty(e, day)):
        days_used = set()
        missing = 0
        for _ in range(event.times):
            spot = _place(event, busy, days_used, day, rng)
            if spot is None:
                missing += 1
                continue
            name, start = spot
            end = start + event.duration
            busy[name].append((start, end))
            days_used.add(name)
            placed.append(PlacedEvent(event.name, name, to_time(start), to_time(end)))
        if missing:
            shortfalls.append((event, missing))

    placed.sort(key=lambda p: (DAYS.index(p.day), p.start))
    return placed, shortfalls


def shortfall_reason(event, day=DEFAULT_DAY):
    """Why an event couldn't be placed, as (reason, usable).

    reason is "outside_day" (its preferred time is outside your day),
    "too_long" (it is longer than any time it may use) or "full" (the time it
    may use is long enough, but the days are taken). usable is the longest
    (start, end) in minutes it may use, or None for "outside_day".
    """
    windows = _windows(event, day)
    if not windows:
        return "outside_day", None
    usable = max(windows, key=lambda window: window[1] - window[0])
    if event.duration > usable[1] - usable[0]:
        return "too_long", usable
    return "full", usable


def next_timetable(fixed_events, flexible_events, seen, rng, tries=50, day=DEFAULT_DAY):
    """A random valid timetable that isn't in seen, or None if none turns up.

    seen holds tuple(placed) for each timetable already shown. A new timetable
    must place at least as many events as the standard one, so "different"
    never means "worse".
    """
    _, baseline = schedule(fixed_events, flexible_events, day=day)
    allowed_missing = sum(missing for _, missing in baseline)
    for _ in range(tries):
        placed, shortfalls = schedule(fixed_events, flexible_events, rng, day)
        if sum(missing for _, missing in shortfalls) > allowed_missing:
            continue
        if tuple(placed) in seen:
            continue
        return placed, shortfalls
    return None

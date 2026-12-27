"""Decides when flexible events happen, around the fixed events.

For each time an event has to happen, the program picks the day with the most
free time left, so events spread across the week and land on your emptiest days.
"""

from dataclasses import dataclass

from auto_schedule.events import DAYS, to_minutes, to_time

# Your day, until the user can set it themselves.
DAY_START = to_minutes("07:00")
DAY_END = to_minutes("22:00")
BUFFER_MINUTES = 45  # gap between a flexible event and any other event
ROUND_TO = 15  # start times are rounded up to a quarter hour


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


def _find_start(busy, window, duration):
    """Earliest start in window that keeps BUFFER_MINUTES from everything busy.

    busy is a list of (start, end) minutes. Returns None if nothing fits.
    """
    window_start, window_end = window
    # The earliest fit starts at the window's start or just after a busy period.
    candidates = [window_start] + [end + BUFFER_MINUTES for _, end in busy]
    for candidate in sorted(candidates):
        start = _round_up(max(candidate, window_start))
        finish = start + duration
        if finish > window_end:
            continue
        if all(
            finish + BUFFER_MINUTES <= busy_start or start >= busy_end + BUFFER_MINUTES
            for busy_start, busy_end in busy
        ):
            return start
    return None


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


def _place(event, busy, days_used):
    """The (day, start) for one occurrence of the event, or None."""
    days = sorted(DAYS, key=lambda day: (-_free_minutes(busy[day]), DAYS.index(day)))
    for day in days:
        if day in days_used and not event.repeats:
            continue
        for window in _windows(event):
            start = _find_start(busy[day], window, event.duration)
            if start is not None:
                return day, start
    return None


def _difficulty(event):
    """Pickiest first: narrowest window, then longest, then most often."""
    window_minutes = sum(end - start for start, end in _windows(event))
    return (window_minutes, -event.duration, -event.times)


def schedule(fixed_events, flexible_events):
    """Place every flexible event around the fixed ones.

    Returns (placed, shortfalls). placed is a list of PlacedEvent. shortfalls
    lists (event, missing) for events that couldn't all be placed.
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
            spot = _place(event, busy, days_used)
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

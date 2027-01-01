"""What fixed and flexible events are, and which values are acceptable.

Each check_* function takes the text the user typed, and either returns the
cleaned value or raises ValueError with a message that can be shown to them.
"""

import re
from dataclasses import dataclass

DAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
MIN_DURATION_MINUTES = 5
MIN_DAY_MINUTES = 60  # the shortest day you can set
MAX_WINDOWS = 2  # preferred times for one flexible event
LAST_MINUTE = 23 * 60 + 59

# Exactly HH:MM, from 00:00 to 23:59.
TIME_PATTERN = re.compile(r"([01][0-9]|2[0-3]):[0-5][0-9]")
# A number followed by am or pm, e.g. 3pm or 15:00 PM.
AM_PM_PATTERN = re.compile(r"[0-9]\s*[ap]m$", re.IGNORECASE)


@dataclass(frozen=True)
class FixedEvent:
    """An event at the same day and time every week.

    Times are "HH:MM" strings. Create these with make_event so they are checked.
    """

    name: str
    day: str
    start: str
    end: str


@dataclass(frozen=True)
class FlexibleEvent:
    """An activity whose day and time the program chooses.

    Create these with make_flexible_event so they are checked.
    """

    name: str
    duration: int  # minutes
    times: int  # per week
    # Preferred times as (start, end) pairs, in time order and never overlapping.
    # Empty means any time in your day.
    windows: tuple = ()
    repeats: bool = False  # may happen more than once a day


@dataclass(frozen=True)
class OneOffEvent:
    """An event for this week only, which may run past midnight.

    If end is not later than start, the event ends the next day (a night shift
    from 22:00 to 06:00). Create these with make_one_off so they are checked.
    """

    name: str
    day: str
    start: str
    end: str


@dataclass(frozen=True)
class DaySettings:
    """The part of each day the program may place flexible events in."""

    day_start: str = "07:00"
    day_end: str = "22:00"


def check_name(text):
    name = text.strip()
    if not name:
        raise ValueError("The name can't be blank, e.g. Maths lecture.")
    return name


def check_day(text):
    day = text.strip().capitalize()
    if day not in DAYS:
        raise ValueError(
            f'"{text.strip()}" isn\'t a day. Type the full name, e.g. Monday.'
        )
    return day


def check_days(text):
    """One or more days, e.g. "Monday and Thursday", as a list without repeats."""
    words = re.split(r",|\band\b", text, flags=re.IGNORECASE)
    names = [word.strip() for word in words if word.strip()]
    if not names:
        raise ValueError("Type at least one day, e.g. Monday.")
    days = []
    for name in names:
        day = check_day(name)
        if day not in days:
            days.append(day)
    return days


def check_time(text):
    time = text.strip()
    if AM_PM_PATTERN.search(time):
        raise ValueError("Leave off am/pm and use 24-hour time, e.g. 15:00.")
    if not TIME_PATTERN.fullmatch(time):
        raise ValueError(
            f'"{time}" isn\'t a valid time. Use 24-hour HH:MM from 00:00 '
            "to 23:59, e.g. 09:00."
        )
    return time


def to_minutes(time):
    """Minutes since midnight, so "01:30" is 90."""
    hours, minutes = time.split(":")
    return int(hours) * 60 + int(minutes)


def to_time(minutes):
    """The reverse of to_minutes: 90 is "01:30"."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def check_start(text):
    start = check_time(text)
    # A later start would leave no valid end time on the same day.
    if to_minutes(start) > LAST_MINUTE - MIN_DURATION_MINUTES:
        raise ValueError(
            "The latest start time is 23:54, because an event lasts at least "
            f"{MIN_DURATION_MINUTES} minutes and ends by 23:59."
        )
    return start


def check_end(text, start):
    end = check_time(text)
    if to_minutes(end) - to_minutes(start) < MIN_DURATION_MINUTES:
        raise ValueError(
            f"The end time must be at least {MIN_DURATION_MINUTES} minutes "
            f"after the start time ({start})."
        )
    return end


def check_duration(text):
    """A length in whole minutes, returned as a number."""
    try:
        minutes = int(text)
    except ValueError:
        raise ValueError(
            f'"{text.strip()}" isn\'t a whole number of minutes, e.g. 90.'
        ) from None
    if minutes < MIN_DURATION_MINUTES:
        raise ValueError(
            f"An event must be at least {MIN_DURATION_MINUTES} minutes long."
        )
    if minutes > LAST_MINUTE:
        raise ValueError(f"An event can't be longer than {LAST_MINUTE} minutes.")
    return minutes


def check_times(text):
    """How many times a week, returned as a number."""
    try:
        times = int(text)
    except ValueError:
        raise ValueError(f'"{text.strip()}" isn\'t a whole number, e.g. 3.') from None
    if times < 1:
        raise ValueError("It has to be at least once a week.")
    return times


def check_window_start(text, duration):
    """Start of a preferred time window for something lasting duration minutes."""
    start = check_time(text)
    if to_minutes(start) + duration > LAST_MINUTE:
        raise ValueError(
            f"Starting at {start}, {duration} minutes wouldn't finish by 23:59. "
            "Choose an earlier time."
        )
    return start


def check_window_end(text, start, duration):
    """End of a preferred time window. The activity has to fit inside it."""
    end = check_time(text)
    if to_minutes(end) - to_minutes(start) < duration:
        raise ValueError(
            f"The window has to be at least {duration} minutes long, "
            f"starting from {start}."
        )
    return end


def make_event(name, day, start, end):
    """Check all four values and build a FixedEvent."""
    name = check_name(name)
    day = check_day(day)
    start = check_start(start)
    end = check_end(end, start)
    return FixedEvent(name, day, start, end)


def check_day_start(text):
    start = check_time(text)
    # A later start would leave less than MIN_DAY_MINUTES before 23:59.
    if to_minutes(start) > LAST_MINUTE - MIN_DAY_MINUTES:
        raise ValueError(
            f"Your day must be at least {MIN_DAY_MINUTES // 60} hour long, "
            f"so the latest start is {to_time(LAST_MINUTE - MIN_DAY_MINUTES)}."
        )
    return start


def check_day_end(text, start):
    end = check_time(text)
    if to_minutes(end) - to_minutes(start) < MIN_DAY_MINUTES:
        raise ValueError(
            f"Your day must be at least {MIN_DAY_MINUTES // 60} hour long, so the "
            f"end time must be {to_time(to_minutes(start) + MIN_DAY_MINUTES)} or later."
        )
    return end


def make_day_settings(day_start, day_end):
    """Check both times and build DaySettings."""
    day_start = check_day_start(day_start)
    day_end = check_day_end(day_end, day_start)
    return DaySettings(day_start, day_end)


def is_overnight(event):
    """True if a one-off event ends the day after it starts."""
    return to_minutes(event.end) <= to_minutes(event.start)


def check_one_off_end(text, start):
    """An end time at least 5 minutes after start, counting past midnight."""
    end = check_time(text)
    length = (to_minutes(end) - to_minutes(start)) % (24 * 60)
    if length < MIN_DURATION_MINUTES:
        raise ValueError(
            f"The event must last at least {MIN_DURATION_MINUTES} minutes. "
            f"An end time earlier than {start} means the next day."
        )
    return end


def make_one_off(name, day, start, end):
    """Check all four values and build a OneOffEvent."""
    name = check_name(name)
    day = check_day(day)
    start = check_start(start)
    end = check_one_off_end(end, start)
    return OneOffEvent(name, day, start, end)


def one_off_pieces(event):
    """The one-off event as ordinary fixed events, one for each day it touches.

    An overnight event is cut at midnight. Its part after midnight on a Sunday
    belongs to next week, so it is left out.
    """
    if not is_overnight(event):
        return [FixedEvent(event.name, event.day, event.start, event.end)]
    pieces = [FixedEvent(event.name, event.day, event.start, to_time(LAST_MINUTE))]
    next_day = DAYS.index(event.day) + 1
    if next_day < len(DAYS) and to_minutes(event.end) > 0:
        pieces.append(FixedEvent(event.name, DAYS[next_day], "00:00", event.end))
    return pieces


def all_pieces(one_offs):
    """The pieces of every one-off event in the list."""
    return [piece for event in one_offs for piece in one_off_pieces(event)]


def one_off_clashes(event, fixed_events, other_one_offs):
    """Everything the one-off event overlaps, as fixed events (no repeats)."""
    existing = list(fixed_events) + all_pieces(other_one_offs)
    clashes = []
    for piece in one_off_pieces(event):
        for other in existing:
            if find_clash(piece, [other]) and other not in clashes:
                clashes.append(other)
    return clashes


def find_window_overlap(window, others):
    """The first window in others that overlaps window, or None.

    Windows that only touch (one ends as the other starts) don't overlap.
    """
    start, end = window
    for other_start, other_end in others:
        if to_minutes(start) < to_minutes(other_end) and to_minutes(other_start) < to_minutes(end):
            return (other_start, other_end)
    return None


def check_windows(windows, duration):
    """Check every preferred time and return them as a tuple, in time order."""
    if not isinstance(windows, (list, tuple)):
        raise ValueError("windows must be a list of start and end times.")
    if len(windows) > MAX_WINDOWS:
        raise ValueError(f"An event can have at most {MAX_WINDOWS} preferred times.")
    checked = []
    for window in windows:
        if not isinstance(window, (list, tuple)) or len(window) != 2:
            raise ValueError("Each preferred time needs a start and an end.")
        start = check_window_start(window[0], duration)
        end = check_window_end(window[1], start, duration)
        overlap = find_window_overlap((start, end), checked)
        if overlap:
            raise ValueError(
                f"The preferred time {start}-{end} overlaps {overlap[0]}-{overlap[1]}."
            )
        checked.append((start, end))
    return tuple(sorted(checked, key=lambda window: to_minutes(window[0])))


def make_flexible_event(
    name, duration, times, window_start=None, window_end=None, repeats=False, windows=None
):
    """Check all the values and build a FlexibleEvent.

    Give the preferred times as windows, a list of (start, end) pairs. For an
    event with one, window_start and window_end also work.
    """
    name = check_name(name)
    # str() so that a number like 1.5 in the file is rejected, not rounded.
    duration = check_duration(str(duration))
    times = check_times(str(times))
    if windows is not None and (window_start is not None or window_end is not None):
        raise ValueError("Give the preferred times as windows, or as a start and an end.")
    if windows is None:
        if (window_start is None) != (window_end is None):
            raise ValueError("A time window needs both a start and an end.")
        windows = [] if window_start is None else [(window_start, window_end)]
    windows = check_windows(windows, duration)
    if not isinstance(repeats, bool):
        raise ValueError("repeats must be true or false.")
    if times > len(DAYS) and not repeats:
        raise ValueError(f"{times} times a week has to repeat within a day.")
    return FlexibleEvent(name, duration, times, windows, repeats)


def find_clash(new, existing):
    """The first existing fixed event that overlaps new, or None.

    Events that only touch (one ends as the other starts) don't overlap.
    """
    for event in existing:
        if (
            event.day == new.day
            and to_minutes(new.start) < to_minutes(event.end)
            and to_minutes(event.start) < to_minutes(new.end)
        ):
            return event
    return None


def sort_events(events):
    """Monday to Sunday, then by start time."""
    return sorted(events, key=lambda e: (DAYS.index(e.day), e.start, e.end))

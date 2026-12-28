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
    window_start: str | None = None  # None means no preferred time
    window_end: str | None = None
    repeats: bool = False  # may happen more than once a day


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


def make_flexible_event(
    name, duration, times, window_start=None, window_end=None, repeats=False
):
    """Check all the values and build a FlexibleEvent."""
    name = check_name(name)
    # str() so that a number like 1.5 in the file is rejected, not rounded.
    duration = check_duration(str(duration))
    times = check_times(str(times))
    if (window_start is None) != (window_end is None):
        raise ValueError("A time window needs both a start and an end.")
    if window_start is not None:
        window_start = check_window_start(window_start, duration)
        window_end = check_window_end(window_end, window_start, duration)
    if not isinstance(repeats, bool):
        raise ValueError("repeats must be true or false.")
    if times > len(DAYS) and not repeats:
        raise ValueError(f"{times} times a week has to repeat within a day.")
    return FlexibleEvent(name, duration, times, window_start, window_end, repeats)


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

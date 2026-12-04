"""What a fixed event is, and which values are acceptable.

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


def make_event(name, day, start, end):
    """Check all four values and build a FixedEvent."""
    name = check_name(name)
    day = check_day(day)
    start = check_start(start)
    end = check_end(end, start)
    return FixedEvent(name, day, start, end)


def sort_events(events):
    """Monday to Sunday, then by start time."""
    return sorted(events, key=lambda e: (DAYS.index(e.day), e.start, e.end))

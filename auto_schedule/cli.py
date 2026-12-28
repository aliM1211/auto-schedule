"""The terminal conversation: prompts, messages and the event lists."""

import shutil
from pathlib import Path

from auto_schedule.display import render_week
from auto_schedule.events import (
    DAYS,
    check_days,
    check_duration,
    check_end,
    check_name,
    check_start,
    check_times,
    check_window_end,
    check_window_start,
    find_clash,
    make_event,
    make_flexible_event,
    sort_events,
)
from auto_schedule.scheduler import schedule
from auto_schedule.storage import (
    DEFAULT_PATH,
    StorageError,
    load_events,
    save_events,
)


QUIT = "5"  # the menu key for quitting; the tests use this too


def ask(prompt, check):
    """Keep asking until check accepts the answer."""
    while True:
        try:
            return check(input(prompt))
        except ValueError as error:
            print(f"  {error}")


def ask_choice(prompt, choices):
    """Keep asking until the answer is one of choices (any capitalisation)."""

    def check(text):
        answer = text.strip().upper()
        if answer not in choices:
            raise ValueError(f"Please type {' or '.join(choices)}.")
        return answer

    return ask(prompt, check)


def ask_yes_no(prompt):
    """True for Y, False for N."""
    return ask_choice(f"{prompt} (Y/N): ", ("Y", "N")) == "Y"


def ask_times():
    """Times per week. More than once a day on average needs a confirmation."""
    while True:
        times = ask("Times per week (e.g. 3): ", check_times)
        if times <= len(DAYS):
            return times
        print(f"  {times} times a week means more than once on some days.")
        if ask_yes_no("Are you sure?"):
            return times


def format_event(event):
    return f"{event.day:<9}  {event.start}-{event.end}  {event.name}"


def format_flexible_event(event):
    if event.window_start is None:
        when = "any time"
    else:
        when = f"between {event.window_start} and {event.window_end}"
    text = f"{event.name}: {event.duration} min, {event.times}x a week, {when}"
    if event.repeats:
        text += ", can repeat in a day"
    return text


def show_events(events, flexible_events):
    if events:
        print("\nYour fixed events:")
        for event in sort_events(events):
            print(f"  {format_event(event)}")
    if flexible_events:
        print("\nYour flexible events:")
        for event in flexible_events:
            print(f"  {format_flexible_event(event)}")


def ask_times_of_day():
    """A start and an end time."""
    start = ask("Start time (HH:MM, e.g. 09:00): ", check_start)
    end = ask("End time (HH:MM, e.g. 11:00): ", lambda text: check_end(text, start))
    return start, end


def join_days(days):
    """["Monday", "Tuesday", "Thursday"] becomes "Monday, Tuesday and Thursday"."""
    if len(days) == 1:
        return days[0]
    return f"{', '.join(days[:-1])} and {days[-1]}"


def format_new_events(new_events):
    """One line for what's about to be added: one event per day, same time."""
    if len(new_events) == 1:
        return format_event(new_events[0])
    first = new_events[0]
    days = join_days([event.day for event in new_events])
    return f"{first.name}: {days}, {first.start}-{first.end}"


def ask_event(events):
    """Ask for a fixed event on one or more days, one event per day.

    Returns the new events, or None if the user gives up on a clash.
    """
    name = ask("Name (e.g. Maths lecture): ", check_name)
    days = ask("Day(s) (e.g. Monday, or Monday and Thursday): ", check_days)
    start, end = ask_times_of_day()
    while True:
        new_events = [make_event(name, day, start, end) for day in days]
        clashes = [clash for event in new_events if (clash := find_clash(event, events))]
        if not clashes:
            return new_events
        print("\n  That clashes with what you already have:")
        for clash in clashes:
            print(f"    {format_event(clash)}")
        if ask_choice("Change the times or discard? (C/D): ", ("C", "D")) == "D":
            return None
        start, end = ask_times_of_day()


def ask_flexible_name(flexible_events):
    """A name for a flexible event; asks first if the name is already taken."""
    taken = {event.name.casefold() for event in flexible_events}
    while True:
        name = ask("Name (e.g. Gym): ", check_name)
        if name.casefold() not in taken:
            return name
        print(f"  You already have a flexible event called {name}.")
        if ask_yes_no("Add anyway?"):
            return name


def ask_flexible_event(flexible_events):
    name = ask_flexible_name(flexible_events)
    duration = ask("Duration in minutes (e.g. 90): ", check_duration)
    times = ask_times()

    window_start = window_end = None
    if ask_yes_no("Any preferred time?"):
        window_start = ask(
            "Earliest start (HH:MM, e.g. 07:00): ",
            lambda text: check_window_start(text, duration),
        )
        window_end = ask(
            "Latest finish (HH:MM, e.g. 12:00): ",
            lambda text: check_window_end(text, window_start, duration),
        )

    if times > len(DAYS):
        repeats = True
        print("This will be allowed more than once a day.")
    else:
        repeats = ask_yes_no("Can this happen more than once in a day?")

    return make_flexible_event(
        name, duration, times, window_start, window_end, repeats
    )


def show_timetable(events, flexible_events):
    """Place the flexible events, draw the week, and report what didn't fit."""
    placed, shortfalls = schedule(events, flexible_events)
    width = shutil.get_terminal_size(fallback=(100, 24)).columns
    print()
    print(render_week(events, placed, width=width))
    if placed:
        print("\n* marks events the program placed.")
    if shortfalls:
        print("\nSome events didn't fit:")
        for event, missing in shortfalls:
            print(f"  {event.name}: placed {event.times - missing} of {event.times} times")
        print("Try fewer times, shorter events or a wider preferred time.")


def add_or_discard(new_events, events, path):
    """Save the new events and add them to events, or throw them away."""
    if ask_choice("Add or discard? (A/D): ", ("A", "D")) == "D":
        print("Discarded.")
        return
    try:
        save_events(events + new_events, path)
    except OSError as error:
        print(f"Couldn't save, so the event wasn't added: {error}")
        return
    events.extend(new_events)
    print("Saved.")


def delete_everything(events, flexible_events, path, flexible_path):
    """After asking, empty both saved lists (and the lists in memory)."""
    if not events and not flexible_events:
        print("Nothing to delete.")
        return
    print(
        f"This deletes your {len(events)} fixed and {len(flexible_events)} "
        "flexible events and can't be undone."
    )
    if not ask_yes_no("Are you sure?"):
        print("Cancelled.")
        return
    try:
        save_events([], path)
        events.clear()
        save_events([], flexible_path)
        flexible_events.clear()
    except OSError as error:
        print(f"Couldn't delete everything: {error}")
        return
    print("All events deleted.")


def main_loop(path, flexible_path):
    events = load_events(path)
    flexible_events = load_events(flexible_path, make_flexible_event)
    if events or flexible_events:
        show_events(events, flexible_events)
    else:
        print("No saved events.")
        if not ask_yes_no("Would you like to create a schedule?"):
            return
        print("Tip: add your fixed events first.")

    while True:
        print("\n1. Add a fixed event (set time, e.g. a lecture Monday 09:00-11:00)")
        print("2. Add a flexible event (the program picks the time, e.g. gym)")
        print("3. Generate timetable (fits your flexible events around your fixed ones)")
        print("4. Delete all events")
        print("5. Quit")
        choice = ask_choice("Choose (1/2/3/4/5): ", ("1", "2", "3", "4", "5"))
        if choice == QUIT:
            return
        if choice == "3":
            show_timetable(events, flexible_events)
            continue
        if choice == "4":
            delete_everything(events, flexible_events, path, flexible_path)
            continue
        if choice == "1":
            new_events = ask_event(events)
            if new_events is None:
                print("Discarded.")
                continue
            print(f"\n  {format_new_events(new_events)}")
            add_or_discard(new_events, events, path)
        else:
            event = ask_flexible_event(flexible_events)
            print(f"\n  {format_flexible_event(event)}")
            add_or_discard([event], flexible_events, flexible_path)
        show_events(events, flexible_events)


def run(path=DEFAULT_PATH, flexible_path=None):
    """Run the program and return its exit code (0 means success)."""
    if flexible_path is None:
        # Next to the fixed events file.
        flexible_path = Path(path).with_name("flexible_events.json")
    try:
        main_loop(path, flexible_path)
    except StorageError as error:
        print(error)
        print("Fix or move that file, then run the program again. It was not changed.")
        return 1
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C, or the input stream closing.
        print()
    print("Goodbye.")
    return 0

"""The terminal conversation: prompts, messages and the event lists."""

import random
import shutil
from pathlib import Path

from auto_schedule.display import render_week
from auto_schedule.events import (
    DAYS,
    check_day,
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
from auto_schedule.scheduler import next_timetable, schedule
from auto_schedule.storage import (
    DEFAULT_PATH,
    StorageError,
    load_events,
    save_events,
)


QUIT = "6"  # the menu key for quitting; the tests use this too


def ask(prompt, check, default=None):
    """Keep asking until check accepts the answer.

    If there is a default, pressing Enter on its own uses it. It still goes
    through check, so a default that no longer fits is refused like any answer.
    """
    while True:
        answer = input(prompt)
        if default is not None and not answer.strip():
            answer = str(default)
        try:
            return check(answer)
        except ValueError as error:
            print(f"  {error}")


def ask_field(label, hint, check, current=None):
    """Ask for one value. With a current value, show it and let Enter keep it."""
    if current is None:
        return ask(f"{label} ({hint}): ", check)
    return ask(f"{label} [{current}]: ", check, default=current)


def ask_choice(prompt, choices, default=None):
    """Keep asking until the answer is one of choices (any capitalisation)."""

    def check(text):
        answer = text.strip().upper()
        if answer not in choices:
            raise ValueError(f"Please type {' or '.join(choices)}.")
        return answer

    return ask(prompt, check, default)


def ask_yes_no(prompt, current=None):
    """True for Y, False for N. With a current answer (True/False), Enter keeps it."""
    if current is None:
        return ask_choice(f"{prompt} (Y/N): ", ("Y", "N")) == "Y"
    shown = "Y" if current else "N"
    return ask_choice(f"{prompt} (Y/N) [{shown}]: ", ("Y", "N"), default=shown) == "Y"


def ask_times(current=None):
    """Times per week. More than once a day on average needs a confirmation."""
    while True:
        times = ask_field("Times per week", "e.g. 3", check_times, current)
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


def ask_times_of_day(current=None):
    """A start and an end time. current is an event whose times are the defaults."""
    start = ask_field(
        "Start time", "HH:MM, e.g. 09:00", check_start, getattr(current, "start", None)
    )
    end = ask_field(
        "End time",
        "HH:MM, e.g. 11:00",
        lambda text: check_end(text, start),
        getattr(current, "end", None),
    )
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


def change_fixed_event(old, events):
    """New values for one fixed event, with Enter keeping each current value.

    Returns the changed event, or None if the user gives up on a clash.
    """
    others = [event for event in events if event is not old]  # not itself
    name = ask_field("Name", "e.g. Maths lecture", check_name, old.name)
    day = ask_field("Day", "e.g. Monday", check_day, old.day)
    start, end = ask_times_of_day(old)
    while True:
        event = make_event(name, day, start, end)
        clash = find_clash(event, others)
        if clash is None:
            return event
        print("\n  That clashes with what you already have:")
        print(f"    {format_event(clash)}")
        if ask_choice("Change the times or discard? (C/D): ", ("C", "D")) == "D":
            return None
        start, end = ask_times_of_day(event)


def ask_flexible_name(flexible_events, current_name=None):
    """A name for a flexible event; asks first if the name is already taken."""
    taken = {event.name.casefold() for event in flexible_events}
    while True:
        name = ask_field("Name", "e.g. Gym", check_name, current_name)
        if name.casefold() not in taken:
            return name
        print(f"  You already have a flexible event called {name}.")
        if ask_yes_no("Add anyway?"):
            return name


def ask_flexible_event(flexible_events, current=None):
    """Ask for a flexible event. With current, Enter keeps its current values."""
    others = [event for event in flexible_events if event is not current]
    name = ask_flexible_name(others, getattr(current, "name", None))
    duration = ask_field(
        "Duration in minutes", "e.g. 90", check_duration, getattr(current, "duration", None)
    )
    times = ask_times(getattr(current, "times", None))

    window_start = window_end = None
    had_window = None if current is None else current.window_start is not None
    if ask_yes_no("Any preferred time?", had_window):
        window_start = ask_field(
            "Earliest start",
            "HH:MM, e.g. 07:00",
            lambda text: check_window_start(text, duration),
            getattr(current, "window_start", None),
        )
        window_end = ask_field(
            "Latest finish",
            "HH:MM, e.g. 12:00",
            lambda text: check_window_end(text, window_start, duration),
            getattr(current, "window_end", None),
        )

    if times > len(DAYS):
        repeats = True
        print("This will be allowed more than once a day.")
    else:
        repeats = ask_yes_no(
            "Can this happen more than once in a day?", getattr(current, "repeats", None)
        )

    return make_flexible_event(
        name, duration, times, window_start, window_end, repeats
    )


def print_timetable(events, placed, shortfalls):
    """Draw the week, and report what didn't fit."""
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


def show_timetable(events, flexible_events, rng=None):
    """Show the timetable, then keep showing different ones while asked.

    Answering N is accepting the timetable on screen.
    """
    if rng is None:
        rng = random.Random()
    placed, shortfalls = schedule(events, flexible_events)
    print_timetable(events, placed, shortfalls)
    if not flexible_events:
        return
    seen = {tuple(placed)}
    while ask_yes_no("Another timetable?"):
        result = next_timetable(events, flexible_events, seen, rng)
        if result is None:
            print("I couldn't find another different timetable.")
            return
        placed, shortfalls = result
        seen.add(tuple(placed))
        print_timetable(events, placed, shortfalls)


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


def save_changed(saved, new_list, path, done_message):
    """Save new_list to path and, if that worked, make saved match it."""
    try:
        save_events(new_list, path)
    except OSError as error:
        print(f"Couldn't save, so nothing was changed: {error}")
        return
    saved[:] = new_list
    print(done_message)


def change_or_delete_one(events, flexible_events, path, flexible_path):
    """Pick one event from a numbered list, then change or delete it."""
    fixed = sort_events(events)
    total = len(fixed) + len(flexible_events)
    if total == 0:
        print("You don't have any events yet.")
        return

    print("\nWhich event?")
    for number, event in enumerate(fixed, start=1):
        print(f"  {number}. {format_event(event)}")
    for number, event in enumerate(flexible_events, start=len(fixed) + 1):
        print(f"  {number}. {format_flexible_event(event)}")

    def check_number(text):
        answer = text.strip()
        if answer.upper() == "B":
            return None
        if answer.isdigit() and 1 <= int(answer) <= total:
            return int(answer)
        raise ValueError(f"Type a number from 1 to {total}, or B to go back.")

    number = ask("Number (or B to go back): ", check_number)
    if number is None:
        return
    is_fixed = number <= len(fixed)
    event = fixed[number - 1] if is_fixed else flexible_events[number - len(fixed) - 1]
    saved, file = (events, path) if is_fixed else (flexible_events, flexible_path)
    describe = format_event if is_fixed else format_flexible_event

    action = ask_choice("Change, delete or go back? (C/D/B): ", ("C", "D", "B"))
    if action == "B":
        return
    if action == "D":
        if ask_yes_no(f"Delete {describe(event)}?"):
            save_changed(saved, [e for e in saved if e is not event], file, "Deleted.")
        else:
            print("Cancelled.")
        return

    if is_fixed:
        new = change_fixed_event(event, events)
    else:
        new = ask_flexible_event(flexible_events, current=event)
    if new is None:
        print("Discarded.")
        return
    print(f"\n  {describe(new)}")
    if ask_choice("Save or discard? (S/D): ", ("S", "D")) == "D":
        print("Discarded.")
        return
    save_changed(saved, [new if e is event else e for e in saved], file, "Saved.")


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
        print("4. Change or delete one event")
        print("5. Delete all events")
        print("6. Quit")
        choice = ask_choice("Choose (1/2/3/4/5/6): ", ("1", "2", "3", "4", "5", "6"))
        if choice == QUIT:
            return
        if choice == "1":
            new_events = ask_event(events)
            if new_events is None:
                print("Discarded.")
                continue
            print(f"\n  {format_new_events(new_events)}")
            add_or_discard(new_events, events, path)
        elif choice == "2":
            event = ask_flexible_event(flexible_events)
            print(f"\n  {format_flexible_event(event)}")
            add_or_discard([event], flexible_events, flexible_path)
        elif choice == "3":
            show_timetable(events, flexible_events)
            continue
        elif choice == "4":
            change_or_delete_one(events, flexible_events, path, flexible_path)
        else:
            delete_everything(events, flexible_events, path, flexible_path)
            continue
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

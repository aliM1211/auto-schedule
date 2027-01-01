"""The terminal conversation: prompts, messages and the event lists."""

import random
import shutil
from pathlib import Path

from auto_schedule.display import render_week
from auto_schedule.events import (
    DAYS,
    MAX_WINDOWS,
    DaySettings,
    all_pieces,
    check_day,
    check_day_end,
    check_day_start,
    check_days,
    check_duration,
    check_end,
    check_name,
    check_one_off_end,
    check_start,
    check_times,
    check_window_end,
    check_window_start,
    find_clash,
    find_window_overlap,
    is_overnight,
    make_day_settings,
    make_event,
    make_flexible_event,
    make_one_off,
    one_off_clashes,
    sort_events,
    to_minutes,
)
from auto_schedule.scheduler import (
    BUFFER_MINUTES,
    next_timetable,
    schedule,
    shortfall_reason,
)
from auto_schedule.storage import (
    DEFAULT_PATH,
    StorageError,
    current_week,
    load_events,
    load_one_offs,
    load_settings,
    save_events,
    save_one_offs,
    save_settings,
)


QUIT = "8"  # the menu key for quitting; the tests use this too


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
    if not event.windows:
        when = "any time"
    else:
        when = "between " + " or ".join(f"{start} and {end}" for start, end in event.windows)
    text = f"{event.name}: {event.duration} min, {event.times}x a week, {when}"
    if event.repeats:
        text += ", can repeat in a day"
    return text


def format_one_off(event):
    text = format_event(event)
    if is_overnight(event):
        text += " (ends the next day)"
    return text


def show_events(events, flexible_events, one_offs=()):
    if events:
        print("\nYour fixed events:")
        for event in sort_events(events):
            print(f"  {format_event(event)}")
    if flexible_events:
        print("\nYour flexible events:")
        for event in flexible_events:
            print(f"  {format_flexible_event(event)}")
    if one_offs:
        print("\nYour one-off events (this week only):")
        for event in sort_events(one_offs):
            print(f"  {format_one_off(event)}")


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


def ask_one_off(events, one_offs, current=None):
    """Ask for a one-off event; with current, Enter keeps its values.

    Returns the event, or None if the user gives up on a clash.
    """
    others = [event for event in one_offs if event is not current]
    name = ask_field("Name", "e.g. Night shift", check_name, getattr(current, "name", None))
    day = ask_field("Day", "e.g. Monday", check_day, getattr(current, "day", None))
    event = current
    while True:
        start = ask_field(
            "Start time", "HH:MM, e.g. 22:00", check_start, getattr(event, "start", None)
        )
        end = ask_field(
            "End time (earlier than the start means the next day)",
            "HH:MM, e.g. 06:00",
            lambda text: check_one_off_end(text, start),
            getattr(event, "end", None),
        )
        event = make_one_off(name, day, start, end)
        clashes = one_off_clashes(event, events, others)
        if not clashes:
            return event
        print("\n  That clashes with what you already have:")
        for clash in clashes:
            print(f"    {format_event(clash)}")
        if ask_choice("Add anyway? (Y/N): ", ("Y", "N")) == "Y":
            return event
        if ask_choice("Change the times or discard? (C/D): ", ("C", "D")) == "D":
            return None


def add_one_off(event, one_offs, save_week):
    """Save the one-off event for this week and add it to the list, or drop it."""
    print(f"\n  {format_one_off(event)}")
    if event.day == DAYS[-1] and is_overnight(event):
        print("  The part after midnight is next week, so it isn't shown.")
    if ask_choice("Add or discard? (A/D): ", ("A", "D")) == "D":
        print("Discarded.")
        return
    try:
        save_week(one_offs + [event])
    except OSError as error:
        print(f"Couldn't save, so the event wasn't added: {error}")
        return
    one_offs.append(event)
    print("Saved for this week.")


def format_day(settings):
    return f"{settings.day_start}-{settings.day_end}"


def ask_day_settings(current):
    """Ask for the start and end of your day; Enter keeps the current values."""
    print(f"\nYour day is {format_day(current)}. Flexible events only go inside it.")
    start = ask_field("Day start", "HH:MM, e.g. 07:00", check_day_start, current.day_start)
    end = ask_field(
        "Day end",
        "HH:MM, e.g. 22:00",
        lambda text: check_day_end(text, start),
        current.day_end,
    )
    return make_day_settings(start, end)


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


def ask_windows(duration, old_windows=()):
    """Ask for one or more preferred times, as a list of (start, end).

    old_windows are the defaults when changing an event: Enter keeps each one in
    turn, and answering N to "Another preferred time?" drops the rest.
    """
    windows = []
    while True:
        number = len(windows)
        old_start, old_end = old_windows[number] if number < len(old_windows) else (None, None)
        if number:
            print(f"Preferred time {number + 1}:")
        start = ask_field(
            "Earliest start",
            "HH:MM, e.g. 07:00",
            lambda text: check_window_start(text, duration),
            old_start,
        )
        end = ask_field(
            "Latest finish",
            "HH:MM, e.g. 12:00",
            lambda text: check_window_end(text, start, duration),
            old_end,
        )
        overlap = find_window_overlap((start, end), windows)
        if overlap:
            print(f"  That overlaps your other preferred time ({overlap[0]}-{overlap[1]}).")
            continue  # ask for this one again
        windows.append((start, end))
        if len(windows) == MAX_WINDOWS:
            print(f"That's the most preferred times an event can have ({MAX_WINDOWS}).")
            return windows
        # When changing an event, offer "Y" for as long as it had more.
        more = number + 1 < len(old_windows) if old_windows else None
        if not ask_yes_no("Another preferred time?", more):
            return windows


def ask_flexible_event(flexible_events, current=None):
    """Ask for a flexible event. With current, Enter keeps its current values."""
    others = [event for event in flexible_events if event is not current]
    name = ask_flexible_name(others, getattr(current, "name", None))
    duration = ask_field(
        "Duration in minutes", "e.g. 90", check_duration, getattr(current, "duration", None)
    )
    times = ask_times(getattr(current, "times", None))

    windows = []
    old_windows = getattr(current, "windows", ())
    had_window = None if current is None else bool(old_windows)
    if ask_yes_no("Any preferred time?", had_window):
        windows = ask_windows(duration, old_windows)

    if times > len(DAYS):
        repeats = True
        print("This will be allowed more than once a day.")
    else:
        repeats = ask_yes_no(
            "Can this happen more than once in a day?", getattr(current, "repeats", None)
        )

    return make_flexible_event(name, duration, times, repeats=repeats, windows=windows)


def format_minutes(minutes):
    """90 becomes "1 h 30 min", 120 "2 h" and 45 "45 min"."""
    hours, rest = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(f"{hours} h")
    if rest or not hours:
        parts.append(f"{rest} min")
    return " ".join(parts)


def explain_shortfall(event, settings):
    """Two sentences for an event that couldn't be fully placed: why, and a fix."""
    day = (to_minutes(settings.day_start), to_minutes(settings.day_end))
    reason, usable = shortfall_reason(event, day)
    your_day = f"your day ({format_day(settings)})"
    takes = format_minutes(event.duration)
    many = len(event.windows) > 1
    times_text = ""
    if event.windows:  # e.g. "06:00-08:00 and 19:00-21:00"
        times_text = join_days([f"{start}-{end}" for start, end in event.windows])

    if reason == "outside_day":
        if many:
            why = f"all its preferred times ({times_text}) are outside {your_day}."
            fix = "Change your day (menu option 7) or its preferred times."
        else:
            why = f"its preferred time ({times_text}) is outside {your_day}."
            fix = "Change your day (menu option 7) or its preferred time."
    elif reason == "too_long":
        room = format_minutes(usable[1] - usable[0])
        if not event.windows:
            why = f"it takes {takes}, but {your_day} is only {room} long."
            fix = "Make the event shorter, or lengthen your day (menu option 7)."
        else:
            # Saved events always have preferred times at least as long as the
            # event, so the day must be cutting them short.
            if many:
                inside = f"the most of any preferred time ({times_text}) inside {your_day} is only {room}"
            else:
                inside = f"only {room} of its preferred time ({times_text}) is inside {your_day}"
            why = f"it takes {takes}, but {inside}."
            fix = "Make it shorter, or change its preferred times or your day (menu option 7)."
    elif event.repeats:
        why = (
            "there isn't enough free time left: it is kept "
            f"{BUFFER_MINUTES} minutes clear of other events."
        )
        fix = "Make it happen fewer times or make it shorter."
    else:
        why = (
            f"no more days have a free {takes} slot. It can only happen once a "
            f"day, and it is kept {BUFFER_MINUTES} minutes clear of other events."
        )
        fix = (
            "Make it happen fewer times, make it shorter, widen its preferred "
            "time, or let it happen more than once a day."
        )
    return why, fix


def print_timetable(events, placed, shortfalls, settings=DaySettings()):
    """Draw the week, and report what didn't fit, why, and how much time that is."""
    width = shutil.get_terminal_size(fallback=(100, 24)).columns
    print()
    print(render_week(events, placed, width=width))
    if placed:
        print("\n* marks events the program placed.")
    if shortfalls:
        print("\nSome events didn't fit:")
        over = 0  # minutes that couldn't be placed, added up
        for event, missing in shortfalls:
            left_out = missing * event.duration
            over += left_out
            print(
                f"  {event.name}: placed {event.times - missing} of {event.times} "
                f"times ({format_minutes(left_out)} couldn't be placed)"
            )
            why, fix = explain_shortfall(event, settings)
            print(f"    Why: {why}")
            print(f"    Fix: {fix}")
        print(f"\nThe week is over by {format_minutes(over)} in total.")


def show_timetable(events, flexible_events, rng=None, settings=DaySettings()):
    """Show the timetable, then keep showing different ones while asked.

    Answering N is accepting the timetable on screen. Events are only placed
    inside the day set in settings.
    """
    if rng is None:
        rng = random.Random()
    day = (to_minutes(settings.day_start), to_minutes(settings.day_end))
    placed, shortfalls = schedule(events, flexible_events, day=day)
    print_timetable(events, placed, shortfalls, settings)
    if not flexible_events:
        return
    seen = {tuple(placed)}
    while ask_yes_no("Another timetable?"):
        result = next_timetable(events, flexible_events, seen, rng, day=day)
        if result is None:
            print("I couldn't find another different timetable.")
            return
        placed, shortfalls = result
        seen.add(tuple(placed))
        print_timetable(events, placed, shortfalls, settings)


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


def save_changed(saved, new_list, save, done_message):
    """Save new_list with the save function and, if that worked, make saved match it."""
    try:
        save(new_list)
    except OSError as error:
        print(f"Couldn't save, so nothing was changed: {error}")
        return
    saved[:] = new_list
    print(done_message)


def change_or_delete_one(
    events, flexible_events, one_offs, path, flexible_path, save_week
):
    """Pick one event from a numbered list, then change or delete it."""
    # Each group: the events as listed, the saved list they live in, the
    # function that saves that list and how to show one event.
    groups = [
        (sort_events(events), events, lambda items: save_events(items, path), format_event),
        (
            flexible_events,
            flexible_events,
            lambda items: save_events(items, flexible_path),
            format_flexible_event,
        ),
        (sort_events(one_offs), one_offs, save_week, format_one_off),
    ]
    total = sum(len(listed) for listed, *_ in groups)
    if total == 0:
        print("You don't have any events yet.")
        return

    print("\nWhich event?")
    number = 0
    for listed, _, _, describe in groups:
        for event in listed:
            number += 1
            print(f"  {number}. {describe(event)}")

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
    index = number - 1  # position across all the groups
    for kind, (listed, saved, save, describe) in enumerate(groups):
        if index < len(listed):
            event = listed[index]
            break
        index -= len(listed)

    action = ask_choice("Change, delete or go back? (C/D/B): ", ("C", "D", "B"))
    if action == "B":
        return
    if action == "D":
        if ask_yes_no(f"Delete {describe(event)}?"):
            save_changed(saved, [e for e in saved if e is not event], save, "Deleted.")
        else:
            print("Cancelled.")
        return

    if kind == 0:
        new = change_fixed_event(event, events)
    elif kind == 1:
        new = ask_flexible_event(flexible_events, current=event)
    else:
        new = ask_one_off(events, one_offs, current=event)
    if new is None:
        print("Discarded.")
        return
    print(f"\n  {describe(new)}")
    if ask_choice("Save or discard? (S/D): ", ("S", "D")) == "D":
        print("Discarded.")
        return
    save_changed(saved, [new if e is event else e for e in saved], save, "Saved.")


def delete_everything(
    events, flexible_events, one_offs, path, flexible_path, save_week
):
    """After asking, empty the saved lists (and all the lists in memory)."""
    if not events and not flexible_events and not one_offs:
        print("Nothing to delete.")
        return
    if one_offs:
        joiner = f", {len(one_offs)} one-off and"
    else:
        joiner = " and"
    print(
        f"This deletes your {len(events)} fixed{joiner} {len(flexible_events)} "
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
        save_week([])
        one_offs.clear()
    except OSError as error:
        print(f"Couldn't delete everything: {error}")
        return
    print("All events deleted.")


def main_loop(path, flexible_path, one_off_path, settings_path, today=None):
    settings = load_settings(settings_path)
    events = load_events(path)
    flexible_events = load_events(flexible_path, make_flexible_event)
    week = current_week(today)
    one_offs = load_one_offs(one_off_path, week)  # only this week's are loaded

    def save_week(items):
        save_one_offs(items, one_off_path, week)

    if events or flexible_events or one_offs:
        show_events(events, flexible_events, one_offs)
    else:
        print("No saved events.")
        if not ask_yes_no("Would you like to create a schedule?"):
            return
        print("Tip: add your fixed events first.")

    while True:
        print("\n1. Add a fixed event (set time, e.g. a lecture Monday 09:00-11:00)")
        print("2. Add a flexible event (the program picks the time, e.g. gym)")
        print("3. Add a one-off event (this week only, e.g. a changing work shift)")
        print("4. Generate timetable (fits your flexible events around your fixed ones)")
        print("5. Change or delete one event")
        print("6. Delete all events")
        print(f"7. Set your day start and end (now {format_day(settings)})")
        print("8. Quit")
        choice = ask_choice(
            "Choose (1/2/3/4/5/6/7/8): ", ("1", "2", "3", "4", "5", "6", "7", "8")
        )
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
            event = ask_one_off(events, one_offs)
            if event is None:
                print("Discarded.")
                continue
            add_one_off(event, one_offs, save_week)
        elif choice == "4":
            show_timetable(events + all_pieces(one_offs), flexible_events, settings=settings)
            continue
        elif choice == "5":
            change_or_delete_one(
                events, flexible_events, one_offs, path, flexible_path, save_week
            )
        elif choice == "6":
            delete_everything(
                events, flexible_events, one_offs, path, flexible_path, save_week
            )
            continue
        else:
            new_settings = ask_day_settings(settings)
            try:
                save_settings(new_settings, settings_path)
            except OSError as error:
                print(f"Couldn't save, so your day wasn't changed: {error}")
                continue
            settings = new_settings
            print(f"Your day is now {format_day(settings)}.")
            continue
        show_events(events, flexible_events, one_offs)


def run(
    path=DEFAULT_PATH,
    flexible_path=None,
    one_off_path=None,
    settings_path=None,
    today=None,
):
    """Run the program and return its exit code (0 means success).

    today is only for tests, to pretend it is a different date.
    """
    if flexible_path is None:
        # Next to the fixed events file.
        flexible_path = Path(path).with_name("flexible_events.json")
    if one_off_path is None:
        one_off_path = Path(path).with_name("one_off_events.json")
    if settings_path is None:
        settings_path = Path(path).with_name("settings.json")
    try:
        main_loop(path, flexible_path, one_off_path, settings_path, today)
    except StorageError as error:
        print(error)
        print("Fix or move that file, then run the program again. It was not changed.")
        return 1
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C, or the input stream closing.
        print()
    print("Goodbye.")
    return 0

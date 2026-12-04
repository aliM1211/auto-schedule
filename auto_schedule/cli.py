"""The terminal conversation: prompts, messages and the event list."""

from auto_schedule.events import (
    make_event,
    check_day,
    check_end,
    check_name,
    check_start,
    sort_events,
)
from auto_schedule.storage import (
    DEFAULT_PATH,
    StorageError,
    load_events,
    save_events,
)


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


def format_event(event):
    return f"{event.day:<9}  {event.start}-{event.end}  {event.name}"


def show_events(events):
    print("\nYour fixed events:")
    for event in sort_events(events):
        print(f"  {format_event(event)}")


def ask_event():
    name = ask("Name (e.g. Maths lecture): ", check_name)
    day = ask("Day (e.g. Monday): ", check_day)
    start = ask("Start time (HH:MM, e.g. 09:00): ", check_start)
    end = ask("End time (HH:MM, e.g. 11:00): ", lambda text: check_end(text, start))
    return make_event(name, day, start, end)


def add_event(events, path):
    """Ask for one event, then save it or throw it away."""
    event = ask_event()
    print(f"\n  {format_event(event)}")
    if ask_choice("Add or discard? (A/D): ", ("A", "D")) == "D":
        print("Discarded.")
        return
    try:
        save_events(events + [event], path)
    except OSError as error:
        print(f"Couldn't save, so the event wasn't added: {error}")
        return
    events.append(event)
    print("Saved.")


def main_loop(path):
    events = load_events(path)
    if events:
        show_events(events)
    else:
        print("No saved events.")
        if ask_choice("Would you like to create a schedule? (Y/N): ", ("Y", "N")) == "N":
            return
        print("Fixed events happen on the same day and time every week.")

    while True:
        print("\n1. Add a fixed event (e.g. a lecture every Monday 09:00-11:00)")
        print("2. Quit")
        if ask_choice("Choose (1/2): ", ("1", "2")) == "2":
            return
        add_event(events, path)
        if events:
            show_events(events)


def run(path=DEFAULT_PATH):
    """Run the program and return its exit code (0 means success)."""
    try:
        main_loop(path)
    except StorageError as error:
        print(error)
        print("Fix or move that file, then run the program again. It was not changed.")
        return 1
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C, or the input stream closing.
        print()
    print("Goodbye.")
    return 0

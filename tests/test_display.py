from types import SimpleNamespace

from auto_schedule.display import render_week
from auto_schedule.events import make_event

# What an edge line looks like at the default width (boxes 10 wide).
EDGE = "+" + "-" * 8 + "+"


def week(*events, width=82):
    """Build the grid from (name, day, start, end) tuples; return its lines."""
    fixed = [make_event(*event) for event in events]
    return render_week(fixed, width=width).splitlines()


def edge_lines(lines):
    return [line for line in lines if EDGE in line]


def test_nothing_to_show():
    assert "Nothing to show" in render_week([])


def test_header_has_every_day():
    header = week(("Maths", "Monday", "09:00", "10:00"))[0]
    for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
        assert day in header


def test_all_lines_are_the_same_width():
    lines = week(("Maths", "Monday", "09:00", "10:30"), ("Work", "Friday", "17:00", "21:00"))
    assert len({len(line) for line in lines}) == 1


def test_event_is_a_box_with_the_name_in_the_middle():
    lines = week(("Maths", "Monday", "09:00", "10:30"))
    # header, top edge, rows 09:00, 09:30 and 10:00, bottom edge
    assert len(lines) == 6
    assert EDGE in lines[1]
    assert lines[2].startswith("09:00 |") and "Maths" not in lines[2]
    assert lines[3].startswith("09:30 |") and "Maths" in lines[3]
    assert lines[4].startswith("10:00 |") and "Maths" not in lines[4]
    assert EDGE in lines[5]


def test_name_in_a_two_row_box_is_on_the_first_row():
    lines = week(("Maths", "Monday", "09:00", "10:00"))
    assert "Maths" in lines[2]
    assert "Maths" not in lines[3]


def test_event_is_in_its_own_day_column():
    lines = week(("Maths", "Tuesday", "09:00", "10:30"))
    cell = lines[3][17:27]  # the Tuesday column
    assert "Maths" in cell
    assert "Maths" not in lines[3][:17]


def test_only_hours_with_events_are_shown():
    lines = week(("Work", "Friday", "17:00", "21:00"))
    assert lines[2].startswith("17:00")
    assert lines[-2].startswith("20:30")


def test_times_off_the_half_hour_still_fit():
    lines = week(("Maths", "Monday", "09:15", "10:15"))
    assert lines[2].startswith("09:00 |")
    assert lines[-2].startswith("10:00 |")


def test_long_names_wrap_across_the_box():
    lines = week(("Databases lecture", "Monday", "09:00", "11:00"), width=120)
    (first,) = [line for line in lines if "Databases" in line]
    (second,) = [line for line in lines if "lecture" in line]
    assert first != second  # on separate rows, both inside the box
    assert first.index("|") == second.index("|")


def test_a_name_that_cannot_fit_ends_in_dots():
    lines = week(("OOAD lecture about design patterns", "Monday", "09:00", "09:30"))
    assert "..." in "\n".join(lines)


def test_wider_terminals_get_wider_boxes():
    event = ("Maths", "Monday", "09:00", "10:00")
    narrow, wide = week(event, width=82)[0], week(event, width=120)[0]
    assert len(wide) > len(narrow)
    assert len(wide) <= 120


def test_boxes_never_get_narrower_than_the_minimum():
    event = ("Maths", "Monday", "09:00", "10:00")
    assert week(event, width=40) == week(event, width=82)


def test_boxes_have_a_maximum_width():
    event = ("Maths", "Monday", "09:00", "10:00")
    assert len(week(event, width=400)[0]) == 6 + 7 * 24 + 6


def test_box_shows_the_exact_times():
    text = "\n".join(week(("Volunteering", "Monday", "15:00", "16:00"), width=120))
    assert "15:00-16:00" in text
    text = "\n".join(week(("Maths", "Monday", "09:15", "10:15"), width=120))
    assert "09:15-10:15" in text


def test_no_times_in_a_one_row_box():
    text = "\n".join(week(("Gym", "Monday", "09:00", "09:30"), width=120))
    assert "09:00-09:30" not in text


def test_no_times_when_the_box_is_too_narrow():
    text = "\n".join(week(("Maths", "Monday", "09:00", "10:00"), width=82))
    assert "09:00-10:00" not in text


def test_overlapping_events_are_marked():
    text = "\n".join(
        week(("A", "Monday", "09:00", "10:00"), ("B", "Monday", "09:30", "10:30"))
    )
    assert "!! clash" in text


def test_events_that_just_touch_share_an_edge():
    lines = week(("A", "Monday", "09:00", "10:00"), ("B", "Monday", "10:00", "11:00"))
    assert "!!" not in "\n".join(lines)
    assert len(edge_lines(lines)) == 3  # top, shared, bottom


def test_events_touching_inside_a_row_are_not_a_clash():
    text = "\n".join(
        week(("A", "Monday", "09:45", "10:15"), ("B", "Monday", "10:15", "11:00"))
    )
    assert "!!" not in text
    assert "A" in text and "B" in text


def test_placed_events_are_marked_with_a_star():
    gym = SimpleNamespace(name="Gym", day="Monday", start="07:00", end="08:00")
    text = render_week([], [gym])
    assert "*Gym" in text

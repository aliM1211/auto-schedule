"""Draws the week as a text grid: days across the top, time down the side.

Each event is drawn as a box, with its name in the middle of the box. The boxes
get wider when the terminal is wider.
"""

import math
import textwrap
from dataclasses import dataclass

from auto_schedule.events import DAYS, to_minutes

ROW_MINUTES = 30
MIN_BOX_WIDTH = 10  # characters per day, including the two sides of the box
MAX_BOX_WIDTH = 24
DEFAULT_WIDTH = 82  # terminal width to draw for when none is given
MARGIN = " " * 6  # where the time labels go
GAP = 1  # space between days


@dataclass(frozen=True)
class _Block:
    """One event to draw. Times are minutes since midnight."""

    day: str
    start: int
    end: int
    label: str
    show_time: bool = True  # print the exact times inside the box, if there's room


# Stands for "two events overlap here".
_CLASH = _Block("", 0, 0, "!! clash", show_time=False)


def _blocks(fixed_events, placed_events):
    blocks = [
        _Block(e.day, to_minutes(e.start), to_minutes(e.end), e.name)
        for e in fixed_events
    ]
    # A * marks events the program placed, as opposed to your fixed ones.
    blocks += [
        _Block(e.day, to_minutes(e.start), to_minutes(e.end), "*" + e.name)
        for e in placed_events
    ]
    return blocks


def _overlap(a, b):
    return a.start < b.end and b.start < a.end


def _owner(day_blocks, row_start):
    """Which event (if any) fills the row starting at row_start."""
    row_end = row_start + ROW_MINUTES
    here = [b for b in day_blocks if b.start < row_end and b.end > row_start]
    if not here:
        return None
    if any(_overlap(a, b) for i, a in enumerate(here) for b in here[i + 1 :]):
        return _CLASH
    # Events that only touch inside this row: the one starting in it wins.
    return max(here, key=lambda b: b.start)


def _box_width(total_width):
    """How wide each day's box can be, given the terminal width."""
    room = total_width - len(MARGIN) - GAP * (len(DAYS) - 1)
    return max(MIN_BOX_WIDTH, min(MAX_BOX_WIDTH, room // len(DAYS)))


def _day_column(owners, box_width):
    """Box rows and edge lines for one day.

    owners has one entry per row. Returns (rows, edges): rows[i] is the text
    for row i, and edges[i] is the line above row i (the last is below the
    final row), which is an edge where one event ends or another begins.
    """
    inner = box_width - 2
    edge = "+" + "-" * inner + "+"
    blank = " " * box_width

    rows = []
    start = 0
    while start < len(owners):
        owner = owners[start]
        end = start
        while end < len(owners) and owners[end] == owner:
            end += 1
        height = end - start
        if owner is None:
            rows += [blank] * height
        else:
            # The exact times, if the box is tall and wide enough for them.
            times = f"{_clock(owner.start)}-{_clock(owner.end)}"
            details = [times] if owner.show_time and height >= 2 and inner >= len(times) else []
            # Wrap the name across the box; "..." if it still doesn't fit.
            lines = textwrap.wrap(
                owner.label, inner, max_lines=height - len(details), placeholder="..."
            )
            lines += details
            first = (height - len(lines)) // 2  # centre the name in the box
            for i in range(height):
                n = i - first
                text = lines[n].center(inner) if 0 <= n < len(lines) else ""
                rows.append("|" + text.ljust(inner) + "|")
        start = end

    edges = []
    for i in range(len(owners) + 1):
        above = owners[i - 1] if i > 0 else None
        below = owners[i] if i < len(owners) else None
        edges.append(edge if above != below else blank)
    return rows, edges


def _clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def render_week(fixed_events, placed_events=(), width=DEFAULT_WIDTH):
    """The week as text, for a terminal width characters wide.

    Only the hours that have events are shown.
    """
    blocks = _blocks(fixed_events, placed_events)
    if not blocks:
        return "Nothing to show yet. Add some events first."

    box_width = _box_width(width)
    blank = " " * box_width
    top = min(b.start for b in blocks) // ROW_MINUTES * ROW_MINUTES
    bottom = math.ceil(max(b.end for b in blocks) / ROW_MINUTES) * ROW_MINUTES
    row_starts = range(top, bottom, ROW_MINUTES)
    gap = " " * GAP

    columns = []
    for day in DAYS:
        day_blocks = [b for b in blocks if b.day == day]
        owners = [_owner(day_blocks, row) for row in row_starts]
        columns.append(_day_column(owners, box_width))

    def edge_line(i):
        pieces = [day_edges[i] for _, day_edges in columns]
        # Only print the line if some day has an edge here.
        if all(piece == blank for piece in pieces):
            return None
        return MARGIN + gap.join(pieces)

    lines = [MARGIN + gap.join(day.center(box_width) for day in DAYS)]
    for i, row in enumerate(row_starts):
        edges = edge_line(i)
        if edges:
            lines.append(edges)
        cells = gap.join(rows[i] for rows, _ in columns)
        lines.append(f"{_clock(row):<5} {cells}")
    last = edge_line(len(row_starts))
    if last:
        lines.append(last)
    return "\n".join(lines)

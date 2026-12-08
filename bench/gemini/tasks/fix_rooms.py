"""Code fix: a meeting-room booking package with three interacting bugs.

Bugs: spans are compared as closed instead of half-open intervals and the slot
scan stops one step early (one boundary, two modules), the room ranking puts
the name before the booking count (wrong tie-breaking), and the planner caches
free slots without regard to the calendar or later bookings (state leaks).
"""
from pathlib import Path

from tasks._common import NO_RUN, apply_bugs, code_fix_check, write

NAME = "fix_rooms"
KIND = "code-fix"
TIMEOUT = 300

README = """# rooms

Meeting-room booking for a single day. Times are `"HH:MM"` strings on a
24-hour clock; internally they are minutes since midnight.

## times.py

- `to_minutes(text)`: `"09:30"` -> 570. Hours and minutes have exactly two
  digits, minutes are 00-59, and the result is at most 1440 (`"24:00"` is
  allowed). Anything else raises ValueError.
- `to_text(minutes)`: 570 -> `"09:30"`.
- `Span(start, end)`: minutes, half-open `[start, end)`; `start < end` or
  ValueError.
- `overlaps(a, b)`: True when the two spans share at least one minute. Spans
  that only touch (one ends exactly when the other starts) do not overlap.

## calendar.py

- `Calendar()`: bookings per room name. Two calendars never share bookings.
- `book(room, start, end, who)`: adds a booking; raises `Conflict` if it overlaps
  a booking of the same room. Back-to-back bookings are fine.
- `count(room)`: the number of bookings of that room.
- `free_slots(room, day_start, day_end, length, step=15)`: every start time
  `t = day_start + k * step` (k = 0, 1, 2, ...) such that `[t, t + length)` lies
  inside `[day_start, day_end)` and overlaps no booking of the room, as `"HH:MM"`
  strings in ascending order. A slot may end exactly at day_end.

## planner.py

- `Room(name, capacity)`.
- `suggest(calendar, rooms, people, length, day_start="09:00", day_end="17:00")`:
  candidate rooms have capacity >= people and at least one free slot of the
  given length (step 15). Among them pick the smallest capacity; ties go to the
  room with fewer bookings in this calendar; remaining ties go to the
  alphabetically first name. Returns `(room name, first free slot)` or None.
  The answer always reflects the calendar passed in, as it is right now.
- `book_best(calendar, rooms, people, length, who, day_start="09:00",
  day_end="17:00")`: books the suggested room at the suggested slot and returns
  the same pair, or None when nothing fits.
"""

FILES = {
    "rooms/__init__.py": '''"""Meeting-room booking; see README.md."""
from .times import to_minutes, to_text, Span, overlaps
from .calendar import Calendar, Conflict
from .planner import Room, suggest, book_best
''',
    "rooms/times.py": '''"""Clock times and spans."""
import re

_TIME = re.compile(r"^(\\d\\d):(\\d\\d)$")


def to_minutes(text):
    match = _TIME.match(text)
    if not match:
        raise ValueError("bad time: %r" % (text,))
    hours, minutes = int(match.group(1)), int(match.group(2))
    total = hours * 60 + minutes
    if minutes > 59 or total > 1440:
        raise ValueError("bad time: %r" % (text,))
    return total


def to_text(minutes):
    return "%02d:%02d" % divmod(minutes, 60)


class Span:
    def __init__(self, start, end):
        if not start < end:
            raise ValueError("empty span %d-%d" % (start, end))
        self.start = start
        self.end = end

    def __repr__(self):
        return "Span(%s-%s)" % (to_text(self.start), to_text(self.end))


def overlaps(a, b):
    return a.start < b.end and b.start < a.end
''',
    "rooms/calendar.py": '''"""Bookings per room."""
from .times import Span, overlaps, to_minutes, to_text


class Conflict(Exception):
    pass


class Calendar:
    def __init__(self):
        self.bookings = {}

    def book(self, room, start, end, who):
        span = Span(to_minutes(start), to_minutes(end))
        for other, owner in self.bookings.get(room, []):
            if overlaps(span, other):
                raise Conflict("%s %r clashes with %s %r" % (room, span, owner, other))
        self.bookings.setdefault(room, []).append((span, who))
        self.bookings[room].sort(key=lambda item: item[0].start)

    def count(self, room):
        return len(self.bookings.get(room, []))

    def free_slots(self, room, day_start, day_end, length, step=15):
        first, last = to_minutes(day_start), to_minutes(day_end)
        taken = [span for span, _ in self.bookings.get(room, [])]
        slots = []
        for t in range(first, last - length + 1, step):
            span = Span(t, t + length)
            if not any(overlaps(span, other) for other in taken):
                slots.append(to_text(t))
        return slots
''',
    "rooms/planner.py": '''"""Choosing a room."""
from .times import to_minutes, to_text


class Room:
    def __init__(self, name, capacity):
        self.name = name
        self.capacity = capacity


def first_slot(calendar, room, day_start, day_end, length):
    slots = calendar.free_slots(room.name, day_start, day_end, length)
    return slots[0] if slots else None


def suggest(calendar, rooms, people, length, day_start="09:00", day_end="17:00"):
    candidates = []
    for room in rooms:
        if room.capacity < people:
            continue
        slot = first_slot(calendar, room, day_start, day_end, length)
        if slot is None:
            continue
        candidates.append((room.capacity, calendar.count(room.name), room.name, slot))
    if not candidates:
        return None
    candidates.sort()
    best = candidates[0]
    return best[2], best[3]


def book_best(calendar, rooms, people, length, who, day_start="09:00", day_end="17:00"):
    choice = suggest(calendar, rooms, people, length, day_start, day_end)
    if choice is None:
        return None
    name, start = choice
    calendar.book(name, start, to_text(to_minutes(start) + length), who)
    return choice
''',
}

BUGS = [
    ("rooms/times.py",
     "    return a.start < b.end and b.start < a.end\n",
     "    return a.start <= b.end and b.start <= a.end\n"),
    ("rooms/calendar.py",
     "        for t in range(first, last - length + 1, step):\n",
     "        for t in range(first, last - length, step):\n"),
    ("rooms/planner.py",
     '''def first_slot(calendar, room, day_start, day_end, length):
    slots = calendar.free_slots(room.name, day_start, day_end, length)
''',
     '''_slot_cache = {}


def first_slot(calendar, room, day_start, day_end, length):
    key = (room.name, day_start, day_end, length)
    if key not in _slot_cache:
        _slot_cache[key] = calendar.free_slots(room.name, day_start, day_end, length)
    slots = _slot_cache[key]
'''),
    ("rooms/planner.py",
     "        candidates.append((room.capacity, calendar.count(room.name), room.name, slot))\n",
     "        candidates.append((room.capacity, room.name, calendar.count(room.name), slot))\n"),
    ("rooms/planner.py", "    return best[2], best[3]\n", "    return best[1], best[3]\n"),
]

TESTS = '''
from rooms import *


def raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return True
    return False


def test_times():
    assert to_minutes("09:30") == 570
    assert to_text(570) == "09:30"
    assert to_minutes("24:00") == 1440
    assert raises(ValueError, to_minutes, "25:00")
    assert raises(ValueError, to_minutes, "9:30")
    assert raises(ValueError, Span, 600, 600)


def test_overlap_conflict():
    cal = Calendar()
    cal.book("A", "10:00", "11:00", "x")
    assert raises(Conflict, cal.book, "A", "10:30", "11:30", "y")
    assert raises(Conflict, cal.book, "A", "09:00", "12:00", "z")
    cal.book("B", "10:30", "11:30", "y")
    assert cal.count("A") == 1 and cal.count("B") == 1


def test_back_to_back():
    cal = Calendar()
    cal.book("A", "10:00", "11:00", "x")
    cal.book("A", "11:00", "12:00", "y")
    cal.book("A", "09:00", "10:00", "z")
    assert cal.count("A") == 3


def test_free_slots_short_window():
    cal = Calendar()
    assert cal.free_slots("A", "09:00", "10:10", 30) == ["09:00", "09:15", "09:30"]


def test_free_slots_around_booking():
    cal = Calendar()
    cal.book("A", "09:45", "10:30", "x")
    assert cal.free_slots("A", "09:00", "11:30", 30) == ["09:00", "09:15", "10:30", "10:45", "11:00"]


def test_suggest_capacity():
    rooms = [Room("Big", 12), Room("Mid", 6), Room("Small", 4)]
    assert suggest(Calendar(), rooms, 5, 60) == ("Mid", "09:00")


def test_suggest_fewest_bookings():
    rooms = [Room("Alder", 6), Room("Birch", 6), Room("Cedar", 8)]
    cal = Calendar()
    cal.book("Alder", "09:00", "09:30", "x")
    cal.book("Alder", "15:00", "16:00", "y")
    cal.book("Birch", "09:00", "10:00", "z")
    assert suggest(cal, rooms, 4, 30) == ("Birch", "10:00")


def test_suggest_name_tie():
    rooms = [Room("Pine", 4), Room("Oak", 4)]
    assert suggest(Calendar(), rooms, 2, 45) == ("Oak", "09:00")


def test_suggest_skips_full_room():
    rooms = [Room("A", 4), Room("B", 6)]
    cal = Calendar()
    cal.book("A", "09:00", "17:00", "all day")
    assert suggest(cal, rooms, 3, 60) == ("B", "09:00")


def test_suggest_last_slot_of_day():
    cal = Calendar()
    cal.book("A", "09:00", "16:00", "x")
    assert suggest(cal, [Room("A", 4)], 2, 60) == ("A", "16:00")


def test_book_best_twice():
    cal = Calendar()
    rooms = [Room("A", 4)]
    assert book_best(cal, rooms, 2, 60, "x") == ("A", "09:00")
    assert book_best(cal, rooms, 2, 60, "y") == ("A", "10:00")
    assert cal.count("A") == 2


def test_two_calendars():
    rooms = [Room("A", 4)]
    busy, empty = Calendar(), Calendar()
    busy.book("A", "09:00", "12:00", "x")
    assert suggest(empty, rooms, 2, 60) == ("A", "09:00")
    assert suggest(busy, rooms, 2, 60) == ("A", "12:00")
'''


def _write_files(folder, files):
    for path, text in files.items():
        write(folder, path, text)


def setup(folder: Path, seed: int) -> str:
    _write_files(folder, apply_bugs(FILES, BUGS))
    write(folder, "README.md", README)
    return (
        "This folder holds a small Python package `rooms/` and a README.md that states its "
        "intended behaviour precisely. The package has a few subtle bugs. Edit the files in "
        "`rooms/` so that every function behaves exactly as README.md says. Keep all public "
        "names and signatures. Hidden tests will import the package and check the README "
        "behaviour, including edge cases.\n"
        + NO_RUN + "\n"
        "When you are done, reply with a short list of the bugs you fixed."
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    return code_fix_check(folder, TESTS)


def reference(folder: Path, seed: int) -> str:
    _write_files(folder, FILES)
    return "Fixed half-open overlap, the last slot of the window, the tie-break order and the stale slot cache."

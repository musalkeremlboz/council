"""Code fix: a small bookkeeping package with three interacting bugs.

Bugs: local_day ignores the offset written in the timestamp (timezone edge),
its cache is keyed without the account offset (state leaks between calls and
between books), and apply_rate uses float round() (banker's rounding, no
string rates) instead of decimal half-up.
"""
from pathlib import Path

from tasks._common import NO_RUN, apply_bugs, code_fix_check, write

NAME = "fix_ledger"
KIND = "code-fix"
TIMEOUT = 300

README = """# ledger

Small bookkeeping helpers. All amounts are integer cents.

## money.py

- `parse_amount(text)`: a decimal string with an optional sign and at most two
  decimals -> cents. `"12.3"` -> 1230, `"-0.05"` -> -5, `"7"` -> 700. More than
  two decimals raises ValueError.
- `format_cents(cents)`: 1230 -> `"12.30"`, -5 -> `"-0.05"`.
- `apply_rate(cents, rate)`: cents * rate rounded to a whole cent. Exact halves
  round away from zero: `apply_rate(250, 0.01)` is 3 and `apply_rate(-250, 0.01)`
  is -3. `rate` is a float or a string such as `"0.0125"`; it is taken at its
  decimal value as written, never at its binary float value.
- `split_evenly(cents, parts)`: split a non-negative amount into `parts` amounts
  that differ by at most one cent; the larger ones come first.

## clock.py

- `parse_ts(text)`: ISO 8601 timestamp with an offset (`Z` means UTC) -> an
  aware datetime. A timestamp without an offset raises ValueError.
- `local_day(text, offset_minutes)`: the calendar date `YYYY-MM-DD` of that
  instant on a clock that runs at UTC + offset_minutes. The offset written in the
  timestamp only says which instant it is; it never changes the account clock.
  The result depends only on the two arguments, never on earlier calls.

## book.py

- `Book(offset_minutes=0)`: the entries of one account whose clock is
  UTC + offset_minutes.
- `add(ts, amount, kind="sale")`: amount is a string (read with parse_amount) or
  int cents. kind `"refund"` makes the amount negative whatever sign was
  written. Any other kind raises ValueError.
- `daily_totals()`: `{day: total cents}` over local days, keys ascending.
- `best_days(n)`: the n `(day, total)` pairs with the highest totals; equal
  totals put the earlier day first.

## fees.py

- `daily_fees(book, rate, minimum_cents=0)`: `{day: fee}`. For a day whose total
  is above 0 the fee is `max(apply_rate(total, rate), minimum_cents)`, computed
  once on the day's total; for a day whose total is 0 or less the fee is 0.
- `statement(book, rate, minimum_cents=0)`: one line per day, days ascending:
  `<day> total <total> fee <fee> net <total - fee>`, amounts via format_cents,
  lines joined with a newline and no trailing newline.
"""

FILES = {
    "ledger/__init__.py": '''"""Small bookkeeping helpers; see README.md."""
from .money import parse_amount, format_cents, apply_rate, split_evenly
from .clock import parse_ts, local_day
from .book import Book
from .fees import daily_fees, statement
''',
    "ledger/money.py": '''"""Amounts are integer cents."""
from decimal import Decimal, ROUND_HALF_UP


def parse_amount(text):
    text = text.strip()
    sign = -1 if text.startswith("-") else 1
    text = text.lstrip("+-")
    if "." in text:
        whole, frac = text.split(".", 1)
    else:
        whole, frac = text, ""
    if len(frac) > 2:
        raise ValueError("more than two decimals: " + text)
    if not (whole or frac) or not (whole + frac).isdigit():
        raise ValueError("not an amount: " + text)
    frac = (frac + "00")[:2]
    return sign * (int(whole or "0") * 100 + int(frac))


def format_cents(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)


def apply_rate(cents, rate):
    value = Decimal(cents) * Decimal(str(rate))
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def split_evenly(cents, parts):
    if cents < 0 or parts <= 0:
        raise ValueError("need cents >= 0 and parts > 0")
    base, extra = divmod(cents, parts)
    return [base + 1 if i < extra else base for i in range(parts)]
''',
    "ledger/clock.py": '''"""Timestamps and local days."""
from datetime import datetime, timedelta, timezone

_day_cache = {}


def parse_ts(text):
    text = text.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    ts = datetime.fromisoformat(text)
    if ts.tzinfo is None:
        raise ValueError("timestamp without offset: " + text)
    return ts


def local_day(text, offset_minutes):
    key = (text, offset_minutes)
    if key in _day_cache:
        return _day_cache[key]
    ts = parse_ts(text).astimezone(timezone.utc)
    day = (ts + timedelta(minutes=offset_minutes)).date().isoformat()
    _day_cache[key] = day
    return day
''',
    "ledger/book.py": '''"""One account's entries."""
from .clock import local_day
from .money import parse_amount


class Book:
    def __init__(self, offset_minutes=0):
        self.offset_minutes = offset_minutes
        self.entries = []

    def add(self, ts, amount, kind="sale"):
        if kind not in ("sale", "refund"):
            raise ValueError("unknown kind: " + kind)
        cents = parse_amount(amount) if isinstance(amount, str) else int(amount)
        if kind == "refund":
            cents = -abs(cents)
        self.entries.append((ts, cents))

    def daily_totals(self):
        totals = {}
        for ts, cents in self.entries:
            day = local_day(ts, self.offset_minutes)
            totals[day] = totals.get(day, 0) + cents
        return dict(sorted(totals.items()))

    def best_days(self, n):
        items = sorted(self.daily_totals().items(), key=lambda kv: (-kv[1], kv[0]))
        return items[:n]
''',
    "ledger/fees.py": '''"""Daily fees and statements."""
from .money import apply_rate, format_cents


def daily_fees(book, rate, minimum_cents=0):
    fees = {}
    for day, total in book.daily_totals().items():
        if total <= 0:
            fees[day] = 0
        else:
            fees[day] = max(apply_rate(total, rate), minimum_cents)
    return fees


def statement(book, rate, minimum_cents=0):
    fees = daily_fees(book, rate, minimum_cents)
    lines = []
    for day, total in book.daily_totals().items():
        fee = fees[day]
        lines.append("%s total %s fee %s net %s" % (
            day, format_cents(total), format_cents(fee), format_cents(total - fee)))
    return "\\n".join(lines)
''',
}

BUGS = [
    ("ledger/money.py",
     '''    value = Decimal(cents) * Decimal(str(rate))
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))''',
     '''    return int(round(cents * rate))'''),
    ("ledger/clock.py", "    key = (text, offset_minutes)\n", "    key = text\n"),
    ("ledger/clock.py", "    ts = parse_ts(text).astimezone(timezone.utc)\n", "    ts = parse_ts(text)\n"),
]

TESTS = '''
from ledger import *


def raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return True
    return False


def test_amounts():
    assert parse_amount("12.3") == 1230
    assert parse_amount("-0.05") == -5
    assert parse_amount("7") == 700
    assert format_cents(-5) == "-0.05"
    assert format_cents(1230) == "12.30"
    assert raises(ValueError, parse_amount, "1.234")


def test_split():
    assert split_evenly(100, 3) == [34, 33, 33]
    assert split_evenly(5, 5) == [1, 1, 1, 1, 1]


def test_utc_days():
    b = Book(0)
    b.add("2024-03-10T23:59:59Z", "10.00")
    b.add("2024-03-11T00:00:00Z", "2.50")
    b.add("2024-03-11T08:00:00Z", "1.00", kind="refund")
    assert b.daily_totals() == {"2024-03-10": 1000, "2024-03-11": 150}
    assert raises(ValueError, b.add, "2024-03-11T08:00:00Z", "1.00", "gift")


def test_negative_offset_utc_input():
    assert local_day("2024-03-10T03:00:00Z", -300) == "2024-03-09"
    assert local_day("2024-03-10T05:00:00Z", -300) == "2024-03-10"


def test_foreign_offset_input():
    assert local_day("2024-03-11T01:30:00+02:00", 0) == "2024-03-10"
    assert local_day("2024-03-10T20:00:00-05:00", 0) == "2024-03-11"


def test_foreign_offset_book():
    b = Book(60)
    b.add("2024-07-01T23:30:00+00:00", "5.00")
    b.add("2024-07-01T21:30:00-03:00", "2.00")
    b.add("2024-07-01T22:30:00+00:00", "4.00")
    assert b.daily_totals() == {"2024-07-01": 400, "2024-07-02": 700}


def test_same_instant_two_offsets():
    assert local_day("2024-06-01T05:00:00Z", 0) == "2024-06-01"
    assert local_day("2024-06-01T05:00:00Z", -480) == "2024-05-31"
    assert local_day("2024-06-01T05:00:00Z", 0) == "2024-06-01"


def test_two_books():
    a, b = Book(0), Book(-480)
    for book in (a, b):
        book.add("2024-06-01T05:00:00Z", "3.00")
    assert a.daily_totals() == {"2024-06-01": 300}
    assert b.daily_totals() == {"2024-05-31": 300}


def test_rate_plain():
    assert apply_rate(1999, 0.029) == 58
    assert apply_rate(400, 0.25) == 100
    assert apply_rate(-1999, 0.029) == -58


def test_rate_halves():
    assert apply_rate(250, 0.01) == 3
    assert apply_rate(-250, 0.01) == -3
    assert apply_rate(1000, "0.0125") == 13


def test_fees_minimum():
    b = Book(0)
    b.add("2024-01-02T10:00:00Z", "10.00")
    b.add("2024-01-03T10:00:00Z", "200.00")
    b.add("2024-01-04T10:00:00Z", "5.00")
    b.add("2024-01-04T11:00:00Z", "6.00", kind="refund")
    assert daily_fees(b, 0.02, minimum_cents=30) == {
        "2024-01-02": 30, "2024-01-03": 400, "2024-01-04": 0}


def test_fees_on_day_total():
    b = Book(0)
    b.add("2024-01-02T10:00:00Z", "0.75")
    b.add("2024-01-02T12:00:00Z", "0.75")
    b.add("2024-01-03T10:00:00Z", "2.00")
    b.add("2024-01-03T11:00:00Z", "0.50")
    assert daily_fees(b, 0.01) == {"2024-01-02": 2, "2024-01-03": 3}


def test_best_days():
    b = Book(0)
    for day, amount in [("05", "5.00"), ("03", "7.00"), ("04", "5.00"), ("06", "7.00"), ("07", "1.00")]:
        b.add("2024-01-%sT12:00:00Z" % day, amount)
    assert b.best_days(3) == [("2024-01-03", 700), ("2024-01-06", 700), ("2024-01-04", 500)]


def test_statement():
    b = Book(-300)
    b.add("2024-02-01T03:00:00+00:00", "12.50")
    b.add("2024-02-01T09:00:00+05:00", "7.50")
    b.add("2024-02-01T12:00:00Z", "2.50")
    b.add("2024-02-01T13:00:00Z", "1.00", kind="refund")
    assert statement(b, 0.1) == (
        "2024-01-31 total 20.00 fee 2.00 net 18.00\\n"
        "2024-02-01 total 1.50 fee 0.15 net 1.35")
'''


def _write_files(folder, files):
    for path, text in files.items():
        write(folder, path, text)


def setup(folder: Path, seed: int) -> str:
    _write_files(folder, apply_bugs(FILES, BUGS))
    write(folder, "README.md", README)
    return (
        "This folder holds a small Python package `ledger/` and a README.md that states its "
        "intended behaviour precisely. The package has a few subtle bugs. Edit the files in "
        "`ledger/` so that every function behaves exactly as README.md says. Keep all public "
        "names and signatures. Hidden tests will import the package and check the README "
        "behaviour, including edge cases.\n"
        + NO_RUN + "\n"
        "When you are done, reply with a short list of the bugs you fixed."
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    return code_fix_check(folder, TESTS)


def reference(folder: Path, seed: int) -> str:
    _write_files(folder, FILES)
    return "Fixed decimal half-up rounding, the timezone conversion and the cache key in local_day."

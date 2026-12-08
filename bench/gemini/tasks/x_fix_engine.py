"""Code fix (hard): a 9-file stock and reservation engine with six bugs and 30 hidden tests.

The correct package, its README and the hidden tests live in x_fix_engine_data/ (never copied
into the worker folder except the package with the bugs and the README). The bugs:

1. heap: removing an entry only sifts the moved last entry down; a comment states the wrong
   invariant that it can never belong higher (data-structure invariant; shows through
   cancellations in the engine).
2. engine x events: an expired hold logs its requested quantity instead of what was still held,
   so a replay after a partial shipment differs (only shows when the two modules meet).
3. stock: undated lots sort before dated ones ("" < any date) in first-expiry-first-out.
4. engine x units: the engine passes units per case where parse_qty/format_qty take packs per
   case (only shows for case quantities of SKUs with packs).
5. report x engine: the daily report looks warehouse offsets up by the raw names it was given,
   while events carry the engine's lower-case names, and silently falls back to UTC.
6. events: a duplicate delivery is compared by seq only, so a conflicting duplicate passes and
   replaces nothing (silently accepted instead of ValueError).
"""
from pathlib import Path

from tasks._common import NO_RUN, apply_bugs, code_fix_check, write

NAME = "x_fix_engine"
KIND = "code-fix"
TIMEOUT = 600

DATA = Path(__file__).resolve().parent / "x_fix_engine_data"

BUGS = [
    ("depot/heap.py",
     "            # The last entry fills the hole. It may belong lower (larger than a child) or higher\n"
     "            # (smaller than the hole's parent, when the hole is in another subtree): restore both ways.\n"
     "            items[index] = last\n"
     "            self._pos[last[2]] = index\n"
     "            self._down(index)\n"
     "            self._up(self._pos[last[2]])\n",
     "            # The last entry comes from the bottom row, so it is never smaller than anything on the\n"
     "            # path above the hole: sifting it down restores the heap order.\n"
     "            items[index] = last\n"
     "            self._pos[last[2]] = index\n"
     "            self._down(index)\n"),
    ("depot/engine.py",
     '"qty": hold.open_qty, "why": "expired"}',
     '"qty": hold.requested, "why": "expired"}'),
    ("depot/stock.py",
     "    return (lot.expiry is None, lot.expiry or \"\", lot.seq)\n",
     "    return (lot.expiry or \"\", lot.seq)\n"),
    ("depot/engine.py",
     "        return entry.pack, entry.packs_per_case\n",
     "        return entry.pack, entry.case_units\n"),
    ("depot/report.py",
     "from .clock import format_ts, local_day\nfrom .engine import warehouse_key\n",
     "from .clock import format_ts, local_day\n"),
    ("depot/report.py",
     "    offsets = {warehouse_key(name): off for name, off in warehouses.items()}\n",
     "    offsets = dict(warehouses)\n"),
    ("depot/report.py",
     "        day = local_day(event.ts, offsets[wh])\n",
     "        day = local_day(event.ts, offsets.get(wh, 0))  # a warehouse without an offset runs on UTC\n"),
    ("depot/events.py",
     "            if event.seq in by_seq:\n"
     "                if by_seq[event.seq] != event:\n"
     "                    raise ValueError(\"two different events with seq %d\" % event.seq)\n"
     "                continue\n",
     "            if event.seq in by_seq:  # already read: a duplicate delivery\n"
     "                continue\n"),
]

# Which BUGS entries make up each numbered bug (for the self-test: each bug alone fails a test).
BUG_GROUPS = [[0], [1], [2], [3], [4, 5, 6], [7]]


def _files():
    root = DATA / "depot"
    return {"depot/" + p.name: p.read_text() for p in sorted(root.glob("*.py"))}


def tests_source():
    return (DATA / "hidden_tests.py").read_text()


def _write_files(folder, files):
    for path, text in files.items():
        write(folder, path, text)


def setup_with(folder, bugs):
    """Write the package with the given subset of BUGS applied (used by the self-test)."""
    _write_files(folder, apply_bugs(_files(), bugs))
    write(folder, "README.md", (DATA / "README.md").read_text())


def setup(folder: Path, seed: int) -> str:
    setup_with(folder, BUGS)
    return (
        "This folder holds a Python package `depot/` (nine files: a stock and reservation engine "
        "with an event log) and a README.md that states its intended behaviour precisely. The "
        "package has several independent bugs; some only show when two modules work together. "
        "Edit the files in `depot/` so that everything behaves exactly as README.md says. Keep all "
        "public names and signatures. Hidden tests will import the package and check the README "
        "behaviour, including edge cases and long sequences of operations.\n"
        + NO_RUN + "\n"
        "When you are done, reply with a short list of the bugs you fixed."
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    return code_fix_check(folder, tests_source())


def reference(folder: Path, seed: int) -> str:
    _write_files(folder, _files())
    return "Fixed the heap removal, expiry release quantity, undated lot order, case sizes, report offsets, duplicate check."

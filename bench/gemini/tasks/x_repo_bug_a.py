"""Real bug (hard): the delegation report counted a whole session when only its file was recent.

Fix commit 6ac5f4a (fix(rapor): the window is counted by the time of each message, not of the
file). The fix touches four functions of council/delegation.py: reading a record with a window,
counting decision-log rows with a window, the per-session / per-sub-agent bookkeeping in the
summary, and the first lines of the text report. Selected: the four tests the fix added.
"""
from pathlib import Path

from tasks import _repo
from tasks._common import NO_RUN

NAME = "x_repo_bug_a"
KIND = "repo-fix"
TIMEOUT = 600

FIX = "6ac5f4ae74475b702205a8139eb323d8c45d831d"
PARENT = FIX + "^"
SELECTED = [
    "tests/test_delegation_report.py::test_what_was_spent_before_the_window_is_left_out",
    "tests/test_delegation_report.py::test_a_session_whose_file_changed_but_did_no_work_in_the_window_is_not_counted",
    "tests/test_delegation_report.py::test_hook_decisions_before_the_window_are_left_out",
    "tests/test_delegation_report.py::test_the_report_says_where_its_window_starts_and_when_the_hook_came_on_inside_it",
]
EXPECTED = 4

REPORT = """\
Bug report: `council delegation report --days N` does not respect its window.

What I see: I ran the report for the last 14 days. A session I have kept open for weeks shows up
with its whole history: the tokens, costs and tool calls of messages written 20 days ago are
counted, and sub-agents that were started 20 days ago are counted as sub-agent calls of these 14
days (also as small runs and as ceiling violations). Rows of the hook's decision log from weeks
ago are added to the hook's reasons as well. And a session whose record file was merely touched
recently, while every message in it is older than the window, is still listed as a session.

What I expect: the window is about when things happened, not about when a file last changed.
- Tokens, costs and tool calls count only the assistant messages whose own timestamp is inside
  the window (at or after its start); a message without a usable timestamp still counts. The
  history of which model the session was on at which moment stays complete (it decides the
  ceiling a sub-agent is compared with).
- A sub-agent is a call of the window (sub-agent count, small runs, forks, violations) only if it
  started inside the window (its earliest timestamp; one with no timestamps counts as inside).
  One that started earlier but kept working inside the window adds only what it spent inside the
  window (tokens, cost, the estimated saving) and is not counted as a call.
- Decision-log rows count towards the hook's reasons only if their `ts` is inside the window
  (rows without a `ts` count). The time of the hook's first decision is still taken over the
  whole log.
- A session that did no work inside the window (neither it nor any of its sub-agents has a
  counted message there) is not listed at all.
- The text report should say where the window starts. Its first line becomes
  `Delegation report, last 14 days (since YYYY-MM-DD HH:MM)` (local time). When the hook's first
  decision falls inside the window, the next line is
  `Note: the hook's first decision is inside this window (YYYY-MM-DD HH:MM); what ran before it had no ceiling. A shorter window leaves that out.`
  Everything else in the report and in its JSON keeps its current shape.
"""


def preflight():
    """Raise RuntimeError when the git history or a Python with pytest is missing."""
    _repo.require_commit(FIX)
    _repo.find_python()


def setup(folder: Path, seed: int) -> str:
    _repo.setup_snapshot(folder, PARENT)
    return (
        "This folder holds a snapshot of a Python project: the package `council/`, its tests in "
        "`tests/` and pyproject.toml. A user filed the bug report below. Find the cause in "
        "`council/` and fix it so that the expected behaviour holds, without breaking what already "
        "works. Hidden tests (not in this folder) will check the expected behaviour; only the "
        "files under `council/` are taken from your work.\n"
        + NO_RUN + "\n\n" + REPORT + "\n"
        "When you are done, reply with a short summary of what you changed."
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    return _repo.run_selected(folder, PARENT, FIX, SELECTED, EXPECTED)


def reference(folder: Path, seed: int) -> str:
    _repo.apply_fix(folder, PARENT, FIX)
    return "Applied the real fix."

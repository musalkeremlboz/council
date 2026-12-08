"""Real bug (hard): one skill note that cannot be settled broke the skills for everyone.

Fix commit 72d6f25 (One note that cannot be settled no longer kills the skills block). The fix
spans council/learn.py (the Status line is changed by position in the note's header only; a
verdict that cannot be carried out leaves the note alone) and council/context.py (what the skills
block swallows is logged). Selected: the two tests the fix added and the parametrised test it
changed (two items).
"""
from pathlib import Path

from tasks import _repo
from tasks._common import NO_RUN

NAME = "x_repo_bug_b"
KIND = "repo-fix"
TIMEOUT = 600

FIX = "72d6f25c79421154458ae09a678d7c9ef151bc0c"
PARENT = FIX + "^"
SELECTED = [
    "tests/test_learn.py::test_a_status_looking_line_in_the_steps_does_not_stop_promotion_or_retirement",
    "tests/test_learn.py::test_a_damaged_skill_beside_a_good_one_does_not_stop_the_good_one",
    "tests/test_learn_api.py::test_nothing_in_the_skills_path_stops_the_notes",
]
EXPECTED = 4  # the last one is parametrised twice

REPORT = """\
Bug report: skills (the learned procedures in `skills/`) misbehave around their Status line.

1. A skill whose steps quote a header-style line, for example a skill that teaches how to write a
   note header and so contains the line `- **Status:** candidate` in its steps, is not settled
   correctly. When three different sessions report that it helped, its status should become
   `established`; when two sessions report it as wrong, it should be retired and moved under
   `skills/retired/`. Instead its steps get changed, or the change fails. Expected: only the
   Status line of the note's header (the lines before the first `## ` heading) changes; the steps
   stay exactly as written, also after the move to `skills/retired/`.

2. One damaged skill note breaks the skills for everyone. Example: a skill note whose header has
   two Status lines. After it has been shown in a handful of sessions, the "skills that may
   apply" block disappears from the context of every message, also hiding good skills that match
   the message; and giving the damaged skill feedback raises an error. Expected: a note on which
   a verdict cannot be carried out (it cannot be read, its header does not have exactly one
   Status line, a retired twin is in the way, ...) is simply left as it is. Feedback on it returns
   its path and its unchanged current status, e.g. `{"path": "skills/bozuk.md", "status":
   "candidate"}`, and the other skills keep being offered.

3. When the skills block is left out because something failed inside it, nothing is logged, so
   such failures go unnoticed. Expected: the exception is logged with its traceback on the
   `council` logger; the notes themselves are still served as before.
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

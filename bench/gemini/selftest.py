"""Check every task without any LLM: reference solutions score 1.0, empty answers do not.

    python3 bench/gemini/selftest.py [--set base|hard|all]   (default: all)

For the hard set it also checks: the code-fix engine's unmodified package scores between 30%
and 60% and each of its bugs alone fails a hidden test; the repository bugs fail at the parent
commit and pass with the real fix; the grid puzzle has exactly one solution; every rule of the
ledger trace changes the answer. Exits non-zero on any failure.
"""
import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tasks import SETS, load_all  # noqa: E402
from tasks._common import NO_RUN, run_hidden_tests  # noqa: E402

SEEDS = (1, 2, 3)
BAD_RESPONSES = ("", "ANSWER: 0", "**ANSWER:** 0")


def _fresh():
    return Path(tempfile.mkdtemp(prefix="bench-selftest-"))


class Checker:
    def __init__(self):
        self.failures, self.checks = [], 0

    def expect(self, ok, what):
        self.checks += 1
        if not ok:
            self.failures.append(what)
            print("FAIL " + what, flush=True)


def check_answer_task(c, task, seeds):
    """Seeded tasks answered in the reply or in one output file."""
    for seed in seeds:
        label = "%s seed %d" % (task.NAME, seed)
        folder = _fresh()
        try:
            prompt = task.setup(folder, seed)
            c.expect(NO_RUN in prompt, label + ": prompt says code cannot run")
            response = task.reference(folder, seed)
            score, detail = task.check(folder, response, seed)
            c.expect(score == 1.0, "%s: reference scores 1.0 (got %s, %s)" % (label, score, detail))
            if "ANSWER: " in response:
                decorated = response.replace("ANSWER: ", "  **ANSWER:** ") + "\n\n"
                score, _ = task.check(folder, decorated, seed)
                c.expect(score == 1.0, label + ": markdown around the ANSWER line is tolerated")
                score, _ = task.check(folder, response + "\nThanks.", seed)
                c.expect(score < 1.0, label + ": text after the ANSWER line is rejected")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        for bad in BAD_RESPONSES:
            folder = _fresh()
            try:
                task.setup(folder, seed)
                score, detail = task.check(folder, bad, seed)
                c.expect(score < 1.0, "%s: response %r scores < 1.0 (got %s)" % (label, bad, score))
                if task.KIND == "code-fix":
                    c.expect(0.0 < score, "%s: unmodified package passes some hidden tests (got %s)" % (label, score))
            finally:
                shutil.rmtree(folder, ignore_errors=True)
        if hasattr(task, "verify_unique"):
            c.expect(task.verify_unique(seed), label + ": puzzle has exactly one solution")


def check_fix_engine(c, task):
    check_answer_task(c, task, SEEDS[:1])
    folder = _fresh()
    try:
        task.setup(folder, 1)
        score, detail = task.check(folder, "", 1)
        c.expect(0.3 <= score <= 0.6, "%s: unmodified package scores 30-60%% (got %s, %s)" % (task.NAME, score, detail))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    source = task.tests_source()
    for k, group in enumerate(task.BUG_GROUPS):
        folder = _fresh()
        try:
            task.setup_with(folder, [task.BUGS[i] for i in group])
            passed, total, failed = run_hidden_tests(folder, source)
            c.expect(passed < total, "%s: bug %d alone fails at least one hidden test" % (task.NAME, k + 1))
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    c.expect(25 <= len(source.split("\ndef test_")) - 1 <= 35, task.NAME + ": 25-35 hidden tests")


def check_repo_bug(c, task):
    folder = _fresh()
    try:
        prompt = task.setup(folder, 1)
        c.expect(NO_RUN in prompt, task.NAME + ": prompt says code cannot run")
        c.expect((folder / "council").is_dir(), task.NAME + ": the snapshot holds the package")
        score, detail = task.check(folder, "", 1)
        c.expect(score < 1.0, "%s: the parent commit fails the selected tests (got %s, %s)" % (task.NAME, score, detail))
        task.reference(folder, 1)
        score, detail = task.check(folder, "", 1)
        c.expect(score == 1.0, "%s: the real fix passes the selected tests (got %s, %s)" % (task.NAME, score, detail))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_ledger(c, task):
    check_answer_task(c, task, SEEDS)
    for seed in SEEDS:
        files, targets, want = task._build(seed)
        for variant in task.VARIANTS:
            c.expect(task.process(files, targets, variant) != want,
                     "%s seed %d: the %s rule changes the answer" % (task.NAME, seed, variant))
        lines = sum(text.count("\n") for text in files.values())
        c.expect(2500 <= lines <= 4000, "%s seed %d: 2500-4000 lines (got %d)" % (task.NAME, seed, lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", dest="task_set", choices=["base", "hard", "all"], default="all")
    args = ap.parse_args(argv)
    started = time.monotonic()
    c = Checker()
    hard_names = set(SETS["hard"])
    tasks = load_all(args.task_set)
    if args.task_set in ("base", "all"):
        c.expect(sum(1 for t in tasks if t.NAME not in hard_names) == 8, "there are 8 base tasks")
    if args.task_set in ("hard", "all"):
        c.expect(sum(1 for t in tasks if t.NAME in hard_names) == 6, "there are 6 hard tasks")
    for task in tasks:
        t0 = time.monotonic()
        if task.NAME in hard_names:
            c.expect(task.TIMEOUT == 600, "%s timeout is 600" % task.NAME)
            c.expect(task.NAME.startswith("x_"), "%s name starts with x_" % task.NAME)
            if task.KIND == "repo-fix":
                check_repo_bug(c, task)
            elif task.NAME == "x_fix_engine":
                check_fix_engine(c, task)
            elif task.NAME == "x_ledger_trace":
                check_ledger(c, task)
            else:
                check_answer_task(c, task, SEEDS)
        else:
            c.expect(240 <= task.TIMEOUT <= 360, "%s timeout in 240..360" % task.NAME)
            check_answer_task(c, task, SEEDS)
        print("ok   %-15s %5.1fs" % (task.NAME, time.monotonic() - t0), flush=True)

    print("selftest: %d checks, %d failures, %.0fs" % (c.checks, len(c.failures), time.monotonic() - started))
    if c.failures:
        print("FAILED")
        sys.exit(1)
    print("PASSED")


if __name__ == "__main__":
    main()

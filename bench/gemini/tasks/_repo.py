"""Helpers for the tasks built from real past bugs of this repository (not a task itself).

A task names a fix commit. The worker gets the repository's library code and tests as of the
fix's parent commit; the check copies the worker's library code into a fresh tree whose tests are
those of the fix commit and runs only the tests the fix added or changed, by name.
"""
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

# What the worker gets from the parent commit. The rest of the repository (web panel, site,
# brand, docs) is left out: it is large and unrelated to the library bugs.
SNAPSHOT_PATHS = ("council", "tests", "pyproject.toml", "README.en.md")
PACKAGE = "council"


class RepoUnavailable(RuntimeError):
    pass


def repo_root():
    """The git work tree that contains this file."""
    here = Path(__file__).resolve().parent
    try:
        out = subprocess.run(["git", "-C", str(here), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RepoUnavailable("git is not available: %s" % exc.__class__.__name__) from None
    if out.returncode != 0:
        raise RepoUnavailable("this task needs the git history of the repository it lives in; "
                              "%s is not inside a git work tree" % here.name)
    return Path(out.stdout.strip())


def _git(*args, binary=False):
    root = repo_root()
    proc = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, timeout=120)
    if proc.returncode != 0:
        raise RepoUnavailable("git %s failed: %s" % (args[0], proc.stderr.decode("utf-8", "replace").strip()))
    return proc.stdout if binary else proc.stdout.decode("utf-8")


def require_commit(commit):
    try:
        _git("cat-file", "-e", commit + "^{commit}")
    except RepoUnavailable:
        raise RepoUnavailable("commit %s is not in the git history (a shallow clone?); "
                              "fetch the full history to run this task" % commit) from None


def extract(commit, folder, paths):
    """Write the given paths as of commit into folder (git archive)."""
    require_commit(commit)
    present = set(_git("ls-tree", "--name-only", commit).split())
    paths = [p for p in paths if p.split("/")[0] in present]
    if not paths:
        return
    data = _git("archive", "--format=tar", commit, *paths, binary=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        try:
            tar.extractall(str(folder), filter="data")
        except TypeError:  # Python without extraction filters
            tar.extractall(str(folder))


def changed_sources(parent, fix):
    """Library files (under PACKAGE/) that the fix commit changed."""
    names = _git("diff", "--name-only", parent, fix, "--", PACKAGE).split()
    return [n for n in names if n.endswith(".py")]


def find_python():
    """A Python that has pytest and the repository's dependencies.

    BENCH_REPO_PYTHON wins; then the repository's own .venv; then the running interpreter.
    """
    candidates = []
    if os.environ.get("BENCH_REPO_PYTHON"):
        candidates.append(os.environ["BENCH_REPO_PYTHON"])
    try:
        root = repo_root()
        for rel in (".venv/bin/python", ".venv/Scripts/python.exe", "venv/bin/python"):
            if (root / rel).exists():
                candidates.append(str(root / rel))
    except RepoUnavailable:
        pass
    candidates.append(sys.executable)
    for exe in candidates:
        try:
            ok = subprocess.run([exe, "-c", "import pytest, mcp"], capture_output=True, timeout=60).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        if ok:
            return exe
    raise RepoUnavailable("no Python with pytest and the repository's dependencies; create the "
                          "repository's .venv (pip install -e '.[dev]') or set BENCH_REPO_PYTHON")


def _copy_package(src_root, dst_root):
    src = Path(src_root) / PACKAGE
    dst = Path(dst_root) / PACKAGE
    if dst.exists():
        shutil.rmtree(dst)
    if src.is_dir():
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def run_selected(worker_folder, parent, fix, selected, expected, timeout=120):
    """Score the worker's PACKAGE against the fix commit's tests, running only `selected`.

    The tree is built fresh: the parent commit's snapshot, the worker's PACKAGE folder in place of
    the parent's, and the tests/ folder of the fix commit. Returns (score, detail); score is
    passed / expected, where expected is the number of test items the selection yields.
    """
    python = find_python()
    with tempfile.TemporaryDirectory(prefix="bench-repo-") as tmp:
        tree = Path(tmp) / "tree"
        tree.mkdir()
        extract(parent, tree, [p for p in SNAPSHOT_PATHS if p != "tests"])
        _copy_package(worker_folder, tree)
        extract(fix, tree, ["tests"])
        probe = subprocess.run([python, "-c", "import %s, sys; sys.stdout.write(%s.__file__)" % (PACKAGE, PACKAGE)],
                               cwd=str(tree), capture_output=True, text=True, timeout=60)
        imported = Path(probe.stdout.strip()).resolve() if probe.returncode == 0 else None
        if imported is None or tree.resolve() not in imported.parents:
            return 0.0, "the package under test does not import from the worker's copy"
        report = Path(tmp) / "report.xml"
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", COUNCIL_CONFIG="/nonexistent/worker.json")
        cmd = [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml", str(report),
               "-o", "junit_family=xunit2"] + list(selected)
        try:
            subprocess.run(cmd, cwd=str(tree), capture_output=True, text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return 0.0, "tests timed out after %ds" % timeout
        if not report.exists():
            return 0.0, "tests did not run"
        passed, failed = 0, []
        for case in ET.parse(str(report)).getroot().iter("testcase"):
            bad = [c for c in case if c.tag in ("failure", "error", "skipped")]
            if bad:
                failed.append(case.get("name"))
            else:
                passed += 1
    passed = min(passed, expected)
    detail = "%d/%d selected tests" % (passed, expected)
    if failed:
        detail += "; failed: " + ",".join(sorted(failed))
    return passed / expected, detail


def setup_snapshot(folder, parent):
    extract(parent, folder, list(SNAPSHOT_PATHS))


def apply_fix(folder, parent, fix):
    extract(fix, folder, changed_sources(parent, fix))

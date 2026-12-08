"""Helpers shared by the task modules (not a task itself)."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

NO_RUN = "You cannot run code or shell commands; read and edit files only, and reason it out."

_FENCE = re.compile(r"^`{3,}[A-Za-z]*$")
_ANSWER = re.compile(r"^answer\s*:\s*(.*)$", re.IGNORECASE)
_DECOR = "*_`> \t"


def last_answer(response):
    """Value of the ANSWER: line, or None.

    The ANSWER: line must be the last non-empty line (a closing code fence after
    it is ignored). Markdown emphasis and whitespace around it are tolerated.
    """
    lines = [line.strip() for line in (response or "").splitlines()]
    lines = [line for line in lines if line and not _FENCE.match(line)]
    if not lines:
        return None
    match = _ANSWER.match(lines[-1].strip(_DECOR))
    if not match:
        return None
    return match.group(1).strip(_DECOR).strip()


def write(folder, relpath, text):
    path = Path(folder) / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def apply_bugs(files, bugs):
    """Return a copy of files with each (path, good, bad) replacement applied once."""
    out = dict(files)
    for path, good, bad in bugs:
        if out[path].count(good) != 1:
            raise RuntimeError("bug anchor not unique in %s: %r" % (path, good))
        out[path] = out[path].replace(good, bad)
    return out


_RUNNER = '''
import sys, traceback
sys.path.insert(0, sys.argv[1])
exec(compile(open(sys.argv[2]).read(), "hidden_tests", "exec"))
try:
    globals()[sys.argv[3]]()
except BaseException:
    traceback.print_exc()
    sys.exit(1)
print("PASS")
'''


def run_hidden_tests(folder, source, per_test_timeout=20):
    """Run every test_* function of source in its own process against folder.

    Returns (passed, total, failed names). The tests live in a temporary folder
    outside the worker folder.
    """
    names = re.findall(r"^def (test_\w+)\(", source, re.MULTILINE)
    passed, failed = 0, []
    with tempfile.TemporaryDirectory(prefix="bench-tests-") as tmp:
        tests = Path(tmp) / "hidden_tests.py"
        runner = Path(tmp) / "runner.py"
        tests.write_text(source)
        runner.write_text(_RUNNER)
        for name in names:
            cmd = [sys.executable, "-I", "-B", str(runner), str(Path(folder).resolve()), str(tests), name]
            try:
                proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=per_test_timeout)
                ok = proc.returncode == 0 and proc.stdout.strip().endswith("PASS")
            except subprocess.TimeoutExpired:
                ok = False
            if ok:
                passed += 1
            else:
                failed.append(name)
    return passed, len(names), failed


def code_fix_check(folder, source):
    passed, total, failed = run_hidden_tests(folder, source)
    detail = "%d/%d hidden tests" % (passed, total)
    if failed:
        detail += "; failed: " + ",".join(failed)
    return passed / total, detail


def load_json(path):
    return json.loads(Path(path).read_text())

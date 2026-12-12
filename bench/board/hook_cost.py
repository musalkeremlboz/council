"""Measure what one run of the memory hook costs, the floor a per-tool board hook would add.

    python3 bench/board/hook_cost.py [--python PATH] [--hook PATH] [--runs 50]

Runs the hook ``--runs`` times with a PreToolUse event for a tool it ignores (Read), and a bare
``python -c pass`` the same number of times with the same interpreter, so the hook's own cost can be
told from the interpreter's start. ``COUNCIL_WORKER=1`` is set so nothing is ever sent to the memory.
Prints median and 95th percentile wall time in milliseconds for both.
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

EVENT = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read", "session_id": "probe"}).encode("utf-8")


class RunFailed(Exception):
    """A run exited non-zero: its time is not the cost of a working hook."""


def timed(cmd: list[str], stdin: bytes, runs: int) -> list[float]:
    """Wall time of each run in ms, start to exit. Raises RunFailed on the first run that exits non-zero."""
    env = {**os.environ, "COUNCIL_WORKER": "1"}
    times = []
    for n in range(1, runs + 1):
        start = time.perf_counter()
        done = subprocess.run(cmd, input=stdin, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
        times.append((time.perf_counter() - start) * 1000)
        if done.returncode != 0:
            err = done.stderr.decode("utf-8", "replace").strip()
            raise RunFailed(f"run {n} of {' '.join(cmd)} exited {done.returncode}: {err}")
    return times


def p95(values: list[float]) -> float:
    return statistics.quantiles(values, n=20, method="inclusive")[-1]


def report(label: str, values: list[float]) -> str:
    return f"{label}: median {statistics.median(values):.1f} ms, p95 {p95(values):.1f} ms (n={len(values)})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--python", default=sys.executable, help="interpreter the hook runs with")
    parser.add_argument("--hook", default=str(Path.home() / ".council" / "hook.py"))
    parser.add_argument("--runs", type=int, default=50)
    args = parser.parse_args()
    # the first start warms the disk cache; it is not what a running agent pays
    try:
        timed([args.python, "-c", "pass"], b"", 1)
        hook = timed([args.python, args.hook], EVENT, args.runs)
        bare = timed([args.python, "-c", "pass"], b"", args.runs)
    except RunFailed as e:
        print(f"failed: {e}", file=sys.stderr)
        return 1
    print(f"python: {args.python}")
    print(report("hook", hook))
    print(report("bare python", bare))
    print(f"hook minus bare (medians): {statistics.median(hook) - statistics.median(bare):.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

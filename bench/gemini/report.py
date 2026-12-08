"""Summarise a results file written by run.py.

    python3 bench/gemini/report.py results.jsonl
"""
import json
import sys
from collections import defaultdict


def _tokens(usage):
    if not isinstance(usage, dict):
        return 0
    return sum(int(usage.get(k) or 0) for k in ("input_tokens", "output_tokens", "thinking_tokens"))


def _mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def _fmt(value, pattern="%.2f"):
    return "-" if value is None else pattern % value


def main(path):
    rows = [json.loads(line) for line in open(path) if line.strip()]
    if not rows:
        print("no rows in " + path)
        return
    models = sorted({r["model"] for r in rows})
    tasks = sorted({r["task"] for r in rows})
    by = defaultdict(list)
    for r in rows:
        by[(r["task"], r["model"])].append(r)

    print("Per model")
    print("%-28s %8s %6s %9s %10s %6s %8s %7s" % (
        "model", "passed", "score", "mean s", "tokens", "errors", "timeouts", "denials"))
    for m in models:
        mine = [r for r in rows if r["model"] == m]
        errors = sum(1 for r in mine if r.get("status") != "SUCCESS")
        timeouts = sum(1 for r in mine if r.get("error") == "timeout")
        denials = sum(1 for r in mine if r.get("denied_actions"))
        print("%-28s %8s %6s %9s %10d %6d %8d %7d" % (
            m, "%d/%d" % (sum(1 for r in mine if r["passed"]), len(mine)),
            _fmt(_mean([r["score"] for r in mine])),
            _fmt(_mean([r.get("duration_seconds") for r in mine]), "%.1f"),
            sum(_tokens(r.get("usage")) for r in mine), errors, timeouts, denials))

    print("\nScore per task (mean over repeats; passes/runs in brackets)")
    width = max(14, max(len(m) for m in models) + 1)
    print("%-15s" % "task" + "".join("%*s" % (width, m) for m in models) + "  note")
    for t in tasks:
        cells, means, rates = [], [], []
        for m in models:
            runs = by.get((t, m), [])
            if not runs:
                cells.append("%*s" % (width, "-"))
                continue
            mean = _mean([r["score"] for r in runs])
            passes = sum(1 for r in runs if r["passed"])
            means.append(round(mean, 4))
            rates.append(passes / len(runs))
            cells.append("%*s" % (width, "%.2f (%d/%d)" % (mean, passes, len(runs))))
        if rates and all(x == 1 for x in rates):
            note = "all pass"
        elif rates and all(x == 0 for x in rates) and all(x == 0 for x in means):
            note = "all fail"
        elif len(set(means)) > 1 or len(set(rates)) > 1:
            note = "discriminates"
        else:
            note = "same for all"
        print("%-15s" % t + "".join(cells) + "  " + note)

    repeats = {r["repeat"] for r in rows}
    if len(repeats) > 1:
        print("\nSpread between repeats of the same model (mean over tasks of max - min score)")
        for m in models:
            spreads = []
            for t in tasks:
                scores = [r["score"] for r in by.get((t, m), [])]
                if len(scores) > 1:
                    spreads.append(max(scores) - min(scores))
            print("%-28s %s" % (m, _fmt(_mean(spreads))))
        print("A difference between models counts only if it is larger than this spread.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 bench/gemini/report.py results.jsonl")
    main(sys.argv[1])

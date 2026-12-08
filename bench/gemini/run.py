"""Run the benchmark tasks against headless workers and append one JSON line per run.

    python3 bench/gemini/run.py --models m1,m2,m3 [--set base|hard|all] [--tasks a,b] [--seed N]
        [--repeats 1] [--concurrency 6] [--out results.jsonl] [--keep] [--dry-run]

--dry-run applies each task's reference solution instead of calling a worker
(no LLM, no quota). Prompts and responses are never written to the results.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tasks import load_all  # noqa: E402


def run_worker(model, prompt, folder, timeout):
    """Start one headless worker in folder and return its parsed JSON reply.

    This is the only place that knows about the agy command line.
    """
    cmd = ["agy", "--model", model, "--output-format", "json",
           "--print-timeout", "%ds" % timeout, "-p", prompt]
    env = dict(os.environ, COUNCIL_CONFIG="/nonexistent/worker.json")
    try:
        proc = subprocess.run(cmd, cwd=str(folder), env=env, capture_output=True,
                              text=True, timeout=timeout + 30)
    except subprocess.TimeoutExpired:
        return {"status": "ERROR", "error": "timeout"}
    except OSError as exc:
        return {"status": "ERROR", "error": "cannot start agy: %s" % exc.__class__.__name__}
    data = _parse_json(proc.stdout)
    if data is None:
        return {"status": "ERROR", "error": "bad output (exit %d)" % proc.returncode}
    return data


def _parse_json(text):
    text = (text or "").strip()
    try:
        data = json.loads(text)
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            data = json.loads(text[start:end + 1])
        except ValueError:
            return None
    return data if isinstance(data, dict) else None


def run_one(task, model, seed, repeat, dry_run, keep):
    folder = Path(tempfile.mkdtemp(prefix="bench-%s-" % task.NAME))
    try:
        prompt = task.setup(folder, seed)
        started = time.monotonic()
        if dry_run:
            reply = {"status": "SUCCESS", "response": task.reference(folder, seed), "usage": {}}
            reply["duration_seconds"] = round(time.monotonic() - started, 2)
        else:
            reply = run_worker(model, prompt, folder, task.TIMEOUT)
        response = reply.get("response") or ""
        if not isinstance(response, str):
            response = json.dumps(response)
        try:
            score, detail = task.check(folder, response, seed)
        except Exception as exc:
            score, detail = 0.0, "check failed: %s" % exc.__class__.__name__
        row = {
            "task": task.NAME, "kind": task.KIND, "model": model, "seed": seed, "repeat": repeat,
            "score": round(float(score), 4), "passed": score >= 1.0, "detail": detail,
            "status": reply.get("status", "UNKNOWN"), "error": reply.get("error"),
            "duration_seconds": reply.get("duration_seconds"),
            "usage": reply.get("usage") or {}, "denied_actions": reply.get("denied_actions") or [],
            "response_chars": len(response),
        }
        if keep:
            row["folder"] = folder.name
            print("kept %s" % folder, flush=True)
        return row
    finally:
        if not keep:
            shutil.rmtree(folder, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--models", required=True, help="comma-separated model ids")
    ap.add_argument("--set", dest="task_set", choices=["base", "hard", "all"], default="base",
                    help="task set (default base: the original eight); --tasks may name tasks of any set")
    ap.add_argument("--tasks", help="comma-separated task names (default: every task of --set)")
    ap.add_argument("--seed", type=int, help="base seed (default: from the clock; printed)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--out", default="results.jsonl")
    ap.add_argument("--keep", action="store_true", help="keep the worker folders")
    ap.add_argument("--dry-run", action="store_true", help="use reference solutions, call no worker")
    args = ap.parse_args(argv)

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    tasks = load_all(args.task_set)
    if args.tasks:
        wanted = [t.strip() for t in args.tasks.split(",") if t.strip()]
        everything = load_all("all")
        unknown = set(wanted) - {t.NAME for t in everything}
        if unknown:
            ap.error("unknown task(s): " + ", ".join(sorted(unknown)))
        tasks = [t for t in everything if t.NAME in wanted]
    for task in tasks:  # fail before any worker starts, not halfway through the run
        if hasattr(task, "preflight"):
            try:
                task.preflight()
            except RuntimeError as exc:
                ap.error("%s cannot run: %s" % (task.NAME, exc))
    seed = args.seed if args.seed is not None else int(time.time()) % 100000

    jobs = [(task, model, seed + r, r) for r in range(args.repeats) for task in tasks for model in models]
    kind = "reference runs (dry run, no worker)" if args.dry_run else "worker calls"
    print("%d %s: %d task(s) x %d model(s) x %d repeat(s), base seed %d"
          % (len(jobs), kind, len(tasks), len(models), args.repeats, seed), flush=True)

    lock = threading.Lock()
    out = open(args.out, "a")

    def work(job):
        task, model, s, r = job
        row = run_one(task, model, s, r, args.dry_run, args.keep)
        with lock:
            out.write(json.dumps(row) + "\n")
            out.flush()
            print("%-15s %-24s r%d score %.2f %s %s" % (
                row["task"], model, r, row["score"], row["status"], row["detail"]), flush=True)
        return row

    try:
        with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
            rows = list(pool.map(work, jobs))
    finally:
        out.close()
    passed = sum(1 for row in rows if row["passed"])
    print("done: %d/%d passed, results appended to %s" % (passed, len(rows), args.out))


if __name__ == "__main__":
    main()

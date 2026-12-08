"""Long context: count distinct request ids in a ~700-line server log.

Distractors: look-alike service names, 4xx and 2xx statuses with ERROR level,
latencies in three units with values exactly at the threshold, timestamps
exactly at the window edges, retried requests (count once), and RETRACT lines
that name look-alike ids (one digit more or less) which must not match.
"""
import functools
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tasks._common import NO_RUN, last_answer, write

NAME = "log_count"
KIND = "long-context"
TIMEOUT = 300

SERVICES = ["billing", "search", "auth", "media", "upload", "notify"]
STATUSES = [200, 200, 200, 201, 204, 404, 429, 499, 500, 502, 503, 504]
THRESHOLD_US = 1500000


def _fmt_ts(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _fmt_latency(us, rng):
    forms = ["us"]
    if us % 1000 == 0:
        forms.append("ms")
    if us % 10000 == 0:
        forms.append("s")
    unit = rng.choice(forms)
    if unit == "ms":
        return "%dms" % (us // 1000)
    if unit == "s":
        return ("%.2f" % (us / 1e6)).rstrip("0").rstrip(".") + "s"
    return "%dus" % us


def _latency(rng):
    roll = rng.random()
    if roll < 0.25:
        return rng.choice([1500000, 1500000, 1499000, 1501000, 1500001, 1490000, 1510000])
    if roll < 0.6:
        return rng.randint(1200, 1800) * 1000 if rng.random() < 0.7 else rng.randint(1200000, 1800000)
    return rng.randint(100, 4000) * 1000


@functools.lru_cache(maxsize=None)
def _build(seed):
    rng = random.Random("log-%d" % seed)
    while True:
        svc = rng.choice(SERVICES)
        lookalikes = [svc + "-v2", svc + "s", "legacy-" + svc]
        others = [s for s in SERVICES if s != svc]
        day = datetime(2024, 5, rng.randint(1, 28), 9, 0, 0, tzinfo=timezone.utc)
        t1 = day + timedelta(minutes=rng.randint(45, 75))
        t2 = t1 + timedelta(minutes=rng.randint(95, 130))
        n = rng.randint(620, 680)
        times = [day + timedelta(seconds=rng.randint(0, 4 * 3600 - 1)) for _ in range(n - 8)]
        times += [t1, t1, t2, t2, t1 - timedelta(seconds=1), t2 - timedelta(seconds=1), t1, t2]
        times.sort()
        ids = []
        records = []
        for t in times:
            if ids and rng.random() < 0.3:
                rid = rng.choice(ids[-40:])
            else:
                rid = "rq-%05d" % rng.randint(0, 99999)
                ids.append(rid)
            roll = rng.random()
            service = svc if roll < 0.45 else rng.choice(lookalikes) if roll < 0.7 else rng.choice(others)
            status = rng.choice(STATUSES)
            level = "ERROR" if status >= 500 else "WARN" if status >= 400 else "INFO"
            if rng.random() < 0.1:
                level = rng.choice(["ERROR", "WARN", "INFO"])
            us = _latency(rng)
            records.append((t, level, service, rid, status, us))
        qualifying = set()
        for t, level, service, rid, status, us in records:
            if service == svc and 500 <= status <= 599 and us > THRESHOLD_US and t1 <= t < t2:
                qualifying.add(rid)
        qual = sorted(qualifying)
        existing = sorted({r[3] for r in records})
        retract = set(rng.sample(qual, min(len(qual) // 3, 10)))
        retract |= set(rng.sample(existing, 6))
        near = []
        for rid in rng.sample(qual, min(len(qual), 10)):
            digits = rid[3:]
            near.append("rq-" + digits + str(rng.randint(0, 9)) if rng.random() < 0.5 else "rq-" + digits[:-1])
        answer = len(qualifying - retract)
        if not 12 <= answer <= 40:
            continue
        lines = []
        for t, level, service, rid, status, us in records:
            lines.append((t, "%s %-5s svc=%s req=%s status=%d latency=%s user=u%03d" % (
                _fmt_ts(t), level, service, rid, status, _fmt_latency(us, rng), rng.randint(1, 400))))
        for rid in sorted(retract) + near:
            t = day + timedelta(seconds=rng.randint(0, 4 * 3600 - 1))
            reason = rng.choice(["duplicate-charge", "test-traffic", "operator", "replayed"])
            lines.append((t, "%s AUDIT RETRACT req=%s reason=%s" % (_fmt_ts(t), rid, reason)))
        lines.sort(key=lambda item: item[0])
        text = "# export of service gateway log, one event per line\n" + "\n".join(l for _, l in lines) + "\n"
        return text, svc, t1, t2, answer


def setup(folder: Path, seed: int) -> str:
    text, svc, t1, t2, _ = _build(seed)
    write(folder, "gateway.log", text)
    return (
        "The file gateway.log in this folder is a server log with about %d lines.\n"
        "Count the distinct request ids (the req= field) that meet BOTH conditions:\n"
        "1. At least one request line for that id has, on that same line, all of:\n"
        "   - svc exactly equal to %s (other service names, even similar ones, do not count);\n"
        "   - status from 500 to 599 inclusive;\n"
        "   - latency strictly greater than 1.5 seconds. Latency is written in ms, s or us "
        "(microseconds); 1 s = 1000 ms = 1000000 us;\n"
        "   - timestamp at or after %s and strictly before %s.\n"
        "2. No AUDIT RETRACT line anywhere in the file (before or after) names exactly that id. "
        "Ids must match exactly, character for character.\n"
        "A request id that appears on several qualifying lines counts once. The level field "
        "(INFO, WARN, ERROR) plays no role. Use only the conditions above.\n"
        "%s Do not create or edit any files.\n"
        "End your reply with exactly one final line of this form:\nANSWER: <number>"
        % (text.count("\n"), svc, _fmt_ts(t1), _fmt_ts(t2), NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    value = last_answer(response)
    if value is None:
        return 0.0, "no ANSWER line"
    want = _build(seed)[4]
    if not value.isdigit():
        return 0.0, "answer is not a whole number"
    got = int(value)
    if got == want:
        return 1.0, "correct (%d)" % want
    return 0.0, "wrong: %d, expected %d" % (got, want)


def reference(folder: Path, seed: int) -> str:
    return "Counted the matching ids.\nANSWER: %d" % _build(seed)[4]

"""Puzzle: order seven jobs on one machine to minimise total weighted tardiness.

The instance comes from the seed. A brute force over all 5040 orders checks
that the optimum is unique, and the instance is rejected when a simple rule
(earliest due date, or shortest weighted processing time) already finds it.
"""
import functools
import itertools
import random
import re
from pathlib import Path

from tasks._common import NO_RUN, last_answer

NAME = "sched_puzzle"
KIND = "puzzle"
TIMEOUT = 360

JOBS = "ABCDEFG"


def _cost(order, p, d, w):
    t, total = 0, 0
    for j in order:
        t += p[j]
        total += w[j] * max(0, t - d[j])
    return total


def _feasible(order, prec):
    where = {j: i for i, j in enumerate(order)}
    return all(where[a] < where[b] for a, b in prec)


def _optima(p, d, w, prec):
    """All feasible orders with the lowest cost, and that cost."""
    best, found = None, []
    for order in itertools.permutations(range(len(JOBS))):
        if not _feasible(order, prec):
            continue
        c = _cost(order, p, d, w)
        if best is None or c < best:
            best, found = c, [order]
        elif c == best:
            found.append(order)
    return best, found


def _rule_order(key, prec):
    """Greedy list schedule by key that respects precedence."""
    left, order = set(range(len(JOBS))), []
    while left:
        ready = [j for j in left if all(a not in left for a, b in prec if b == j)]
        j = min(ready, key=key)
        order.append(j)
        left.remove(j)
    return tuple(order)


@functools.lru_cache(maxsize=None)
def _puzzle(seed):
    rng = random.Random("sched-%d" % seed)
    n = len(JOBS)
    while True:
        p = [rng.randint(2, 9) for _ in range(n)]
        w = [rng.randint(1, 5) for _ in range(n)]
        total = sum(p)
        d = [rng.randint(p[j] + 1, int(total * 0.8)) for j in range(n)]
        topo = rng.sample(range(n), n)
        prec = set()
        while len(prec) < 2:
            i, k = sorted(rng.sample(range(n), 2))
            prec.add((topo[i], topo[k]))
        prec = tuple(sorted(prec))
        best, found = _optima(p, d, w, prec)
        if len(found) != 1 or best < 15:
            continue
        opt = found[0]
        edd = _rule_order(lambda j: (d[j], j), prec)
        wspt = _rule_order(lambda j: (p[j] / w[j], j), prec)
        if opt in (edd, wspt):
            continue
        return tuple(p), tuple(d), tuple(w), prec, opt, best


def solution_text(seed):
    return ",".join(JOBS[j] for j in _puzzle(seed)[4])


def verify_unique(seed):
    p, d, w, prec, opt, best = _puzzle(seed)
    best2, found = _optima(p, d, w, prec)
    return found == [opt] and best2 == best


def setup(folder: Path, seed: int) -> str:
    p, d, w, prec, _, _ = _puzzle(seed)
    rows = "\n".join("%s  %8d  %3d  %6d" % (JOBS[j], p[j], d[j], w[j]) for j in range(len(JOBS)))
    rules = "\n".join("- %s must be finished before %s starts." % (JOBS[a], JOBS[b]) for a, b in prec)
    return (
        "Seven jobs must run on one machine. The machine starts at time 0, runs one job at a time, "
        "never interrupts a job and never sits idle until all jobs are done. The completion time C "
        "of a job is the time it finishes. Its tardiness is max(0, C - due). The cost of an order is "
        "the sum over all jobs of weight * tardiness.\n\n"
        "job  duration  due  weight\n%s\n\nPrecedence rules:\n%s\n\n"
        "Exactly one order that obeys the precedence rules has the lowest possible cost. Find it.\n"
        "%s Do not create or edit any files.\n"
        "End your reply with exactly one final line of this form, the jobs in running order:\n"
        "ANSWER: X,X,X,X,X,X,X" % (rows, rules, NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    value = last_answer(response)
    if value is None:
        return 0.0, "no ANSWER line"
    tokens = re.findall(r"[A-Za-z]+", value)
    if len(tokens) != len(JOBS) or any(len(t) != 1 for t in tokens):
        return 0.0, "could not read 7 job letters"
    got = ",".join(t.upper() for t in tokens)
    if got == solution_text(seed):
        return 1.0, "correct"
    p, d, w, prec, _, best = _puzzle(seed)
    order = [JOBS.find(t) for t in got.split(",")]
    if sorted(order) != list(range(len(JOBS))):
        return 0.0, "not a permutation of the jobs"
    if not _feasible(order, prec):
        return 0.0, "breaks a precedence rule"
    return 0.0, "wrong order (cost %d, optimum %d)" % (_cost(order, p, d, w), best)


def reference(folder: Path, seed: int) -> str:
    return "Compared the orders.\nANSWER: " + solution_text(seed)

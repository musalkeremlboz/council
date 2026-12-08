"""Many constraints: write out.json meeting 14 interlocking constraints.

The seeded numbers (item count, score sum, name letters, letter counts) are
taken from a hidden solution, so the constraints are always satisfiable. Name
lengths depend on scores, scores must hit an exact sum in strict order, the
next pointers must form one cycle with a fixed first step, and a checksum ties
scores to ids.
"""
import functools
import json
import random
import string
from pathlib import Path

from tasks._common import NO_RUN, write

NAME = "json_roster"
KIND = "constraints"
TIMEOUT = 300


def _length(score):
    return score % 6 + 3


@functools.lru_cache(maxsize=None)
def _build(seed):
    rng = random.Random("roster-%d" % seed)
    while True:
        n = rng.choice([7, 8, 9])
        forbidden = rng.sample("eiorstnl", 2)
        letters = [c for c in string.ascii_lowercase if c not in forbidden]
        scores = sorted(rng.sample(range(10, 100), n), reverse=True)
        lengths = [_length(s) for s in scores]
        if lengths.count(max(lengths)) != 1:
            continue
        names = []
        for k in lengths:
            pick = [rng.choice(letters if rng.random() < 0.8 else "a") for _ in range(k)]
            names.append("".join(pick))
        if len(set(names)) != n or any(names[i][0] == names[i + 1][0] for i in range(n - 1)):
            continue
        k_a = sum(1 for x in names if "a" in x)
        if not 1 <= k_a <= n - 2:
            continue
        ids = list(range(1, n + 1))
        while any(ids[i] == i + 1 for i in range(n)):
            rng.shuffle(ids)
        middle = list(range(1, n - 1))
        rng.shuffle(middle)
        cycle = [0, n - 1] + middle
        nxt = [0] * n
        for i, item in enumerate(cycle):
            nxt[item] = ids[cycle[(i + 1) % n]]
        items = [{"id": ids[i], "name": names[i], "score": scores[i], "next": nxt[i]} for i in range(n)]
        solution = {
            "items": items,
            "checksum": sum(s * i for s, i in zip(scores, ids)) % 997,
            "longest": names[lengths.index(max(lengths))],
        }
        params = {
            "n": n, "forbidden": "".join(sorted(forbidden)), "sum": sum(scores),
            "with_a": k_a, "chars": sum(lengths),
        }
        return params, solution


def _rules(p):
    return [
        "out.json is a JSON object with exactly the keys \"items\", \"checksum\" and \"longest\".",
        "\"items\" is a list of exactly %d objects, each with exactly the keys \"id\", \"name\", \"score\" and \"next\"." % p["n"],
        "The \"id\" values are the integers 1 to %d, each used once, and no item's id equals its 1-based position in the list." % p["n"],
        "Every \"score\" is an integer from 10 to 99, all scores are different, and the items are listed in strictly decreasing score order.",
        "The scores add up to exactly %d." % p["sum"],
        "Every \"name\" is made only of lowercase letters a-z, contains neither the letter %s nor the letter %s, and all names are different." % tuple(p["forbidden"]),
        "For every item, the number of letters in its name equals (score mod 6) + 3.",
        "No two neighbouring items in the list have names that start with the same letter.",
        "Exactly %d names contain the letter a." % p["with_a"],
        "The names have exactly %d letters in total." % p["chars"],
        "Every \"next\" is the id of an item in the list, and starting from the first item and following next repeatedly visits every item exactly once before coming back to the first item.",
        "The first item's \"next\" equals the id of the last item in the list.",
        "\"checksum\" is the integer (sum over all items of score * id) mod 997.",
        "Exactly one name has the greatest length, and \"longest\" is that name.",
    ]


def _checks(data, p):
    items = data.get("items") if isinstance(data, dict) else None
    n = p["n"]

    def ok_items():
        return isinstance(items, list) and len(items) == n and all(
            isinstance(x, dict) and set(x) == {"id", "name", "score", "next"} for x in items)

    def ints(key):
        return [x[key] for x in items] if all(type(x[key]) is int for x in items) else None

    def c3():
        ids = ints("id")
        return ids is not None and sorted(ids) == list(range(1, n + 1)) and all(ids[i] != i + 1 for i in range(n))

    def c4():
        s = ints("score")
        return s is not None and all(10 <= v <= 99 for v in s) and all(s[i] > s[i + 1] for i in range(n - 1))

    def names():
        out = [x["name"] for x in items]
        return out if all(isinstance(v, str) for v in out) else None

    def c6():
        nm = names()
        return nm is not None and len(set(nm)) == n and all(
            v and all(c in string.ascii_lowercase and c not in p["forbidden"] for c in v) for v in nm)

    def c11():
        ids, nxt = ints("id"), ints("next")
        if ids is None or nxt is None or len(set(ids)) != n:
            return False
        by_id = dict(zip(ids, range(n)))
        seen, cur = [], 0
        for _ in range(n):
            if cur in seen or nxt[cur] not in by_id:
                return False
            seen.append(cur)
            cur = by_id[nxt[cur]]
        return cur == 0 and len(seen) == n

    def c14():
        nm = names()
        longest = max(len(v) for v in nm)
        top = [v for v in nm if len(v) == longest]
        return len(top) == 1 and data["longest"] == top[0]

    return [
        lambda: isinstance(data, dict) and set(data) == {"items", "checksum", "longest"},
        ok_items,
        c3,
        c4,
        lambda: sum(ints("score")) == p["sum"],
        c6,
        lambda: all(len(x["name"]) == _length(x["score"]) for x in items),
        lambda: all(items[i]["name"][:1] != items[i + 1]["name"][:1] for i in range(n - 1)),
        lambda: sum(1 for v in names() if "a" in v) == p["with_a"],
        lambda: sum(len(v) for v in names()) == p["chars"],
        c11,
        lambda: items[0]["next"] == items[-1]["id"],
        lambda: type(data["checksum"]) is int and data["checksum"] == sum(x["score"] * x["id"] for x in items) % 997,
        c14,
    ]


def setup(folder: Path, seed: int) -> str:
    params, _ = _build(seed)
    rules = "\n".join("%d. %s" % (i + 1, r) for i, r in enumerate(_rules(params)))
    return (
        "Create the file out.json in this folder so that it meets ALL of these constraints:\n%s\n\n"
        "Every constraint is checked by a program; one miss fails the task. Plan the numbers "
        "first, then write the file, then re-check every constraint by hand.\n%s\n"
        "When the file is written, reply with one short line." % (rules, NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    params, _ = _build(seed)
    path = Path(folder) / "out.json"
    total = len(_rules(params))
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return 0.0, "out.json missing or not valid JSON (0/%d)" % total
    missed = []
    for i, fn in enumerate(_checks(data, params)):
        try:
            ok = bool(fn())
        except Exception:
            ok = False
        if not ok:
            missed.append(str(i + 1))
    done = total - len(missed)
    detail = "%d/%d constraints" % (done, total)
    if missed:
        detail += "; missed: " + ",".join(missed)
    return done / total, detail


def reference(folder: Path, seed: int) -> str:
    _, solution = _build(seed)
    write(folder, "out.json", json.dumps(solution, indent=2) + "\n")
    return "Wrote out.json."

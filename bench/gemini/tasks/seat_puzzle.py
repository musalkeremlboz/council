"""Puzzle: six people in a row, six drinks, ~10 interlocking relative clues.

The instance comes from the seed. Clues are added greedily until the brute-force
solver (720 x 720 arrangements) finds exactly one solution, then redundant clues
are dropped. No clue names a seat number directly.
"""
import functools
import itertools
import random
import re
from pathlib import Path

from tasks._common import NO_RUN, last_answer

NAME = "seat_puzzle"
KIND = "puzzle"
TIMEOUT = 300

N = 6
PEOPLE = ["Ash", "Birch", "Cedar", "Elm", "Fir", "Hazel", "Larch", "Maple", "Oak", "Pine", "Rowan", "Yew"]
DRINKS = ["tea", "coffee", "cocoa", "juice", "milk", "water", "cider", "soda", "lemonade"]
PERMS = list(itertools.permutations(range(N)))

# A reference is ("p", i) for person i or ("d", j) for the drinker of drink j.
# A solution is (P, D): P[i] = seat of person i, D[j] = seat of the drinker of j
# (seats 0..5 here, 1..6 in the text).


def _seat(ref, P, D):
    return P[ref[1]] if ref[0] == "p" else D[ref[1]]


def _name(ref, people, drinks):
    return people[ref[1]] if ref[0] == "p" else "the %s drinker" % drinks[ref[1]]


def _cap(text):
    return text[0].upper() + text[1:]


def _clue(kind_set, text, test, refs):
    def fn(P, D):
        return test(*[_seat(r, P, D) for r in refs])
    # Direct clues (fixed neighbours, ends) are tried later so the puzzle leans on
    # weaker, interlocking ones.
    strong = "immediately" in text or "next to each other" in text and "not" not in text or "one end" in text
    return {"uses": kind_set, "text": text, "fn": fn, "strong": strong}


def _pool(people, drinks):
    refs = [("p", i) for i in range(N)] + [("d", j) for j in range(N)]
    pool = []
    for a in refs:
        name = _name(a, people, drinks)
        uses = {a[0]}
        pool.append(_clue(uses, _cap(name) + " sits at one end of the row.", lambda x: x in (0, N - 1), [a]))
        pool.append(_clue(uses, _cap(name) + " does not sit at either end of the row.", lambda x: x not in (0, N - 1), [a]))
        pool.append(_clue(uses, _cap(name) + " sits in an even-numbered seat.", lambda x: x % 2 == 1, [a]))
        pool.append(_clue(uses, _cap(name) + " sits in an odd-numbered seat.", lambda x: x % 2 == 0, [a]))
    for a, b in itertools.permutations(refs, 2):
        na, nb = _name(a, people, drinks), _name(b, people, drinks)
        uses = {a[0], b[0]}
        pool.append(_clue(uses, "%s sits somewhere to the left of %s." % (_cap(na), nb), lambda x, y: x < y, [a, b]))
        pool.append(_clue(uses, "%s sits immediately to the left of %s." % (_cap(na), nb), lambda x, y: x + 1 == y, [a, b]))
        if a < b:
            pool.append(_clue(uses, "Exactly one person sits between %s and %s." % (na, nb), lambda x, y: abs(x - y) == 2, [a, b]))
            pool.append(_clue(uses, "Exactly two people sit between %s and %s." % (na, nb), lambda x, y: abs(x - y) == 3, [a, b]))
            pool.append(_clue(uses, "%s and %s sit next to each other." % (_cap(na), nb), lambda x, y: abs(x - y) == 1, [a, b]))
            if a[0] == b[0]:
                pool.append(_clue(uses, "%s and %s do not sit next to each other." % (_cap(na), nb), lambda x, y: abs(x - y) != 1, [a, b]))
            elif a[0] == "p":
                pool.append(_clue(uses, "%s does not drink %s." % (na, drinks[b[1]]), lambda x, y: x != y, [a, b]))
    return pool


def _count(clues, limit=2):
    p_only = [c["fn"] for c in clues if c["uses"] == {"p"}]
    d_only = [c["fn"] for c in clues if c["uses"] == {"d"}]
    mixed = [c["fn"] for c in clues if len(c["uses"]) == 2]
    ident = PERMS[0]
    ps = [P for P in PERMS if all(f(P, ident) for f in p_only)]
    ds = [D for D in PERMS if all(f(ident, D) for f in d_only)]
    found = []
    for P in ps:
        for D in ds:
            if all(f(P, D) for f in mixed):
                found.append((P, D))
                if len(found) >= limit:
                    return found
    return found


@functools.lru_cache(maxsize=None)
def _puzzle(seed):
    rng = random.Random("seat-%d" % seed)
    while True:
        people = rng.sample(PEOPLE, N)
        drinks = rng.sample(DRINKS, N)
        P = tuple(rng.sample(range(N), N))
        D = tuple(rng.sample(range(N), N))
        pool = [c for c in _pool(people, drinks) if c["fn"](P, D)]
        pool.sort(key=lambda c: rng.random() + (0.6 if c["strong"] else 0.0))
        cands = [(p, d) for p in PERMS for d in PERMS]
        chosen = []
        for clue in pool:
            kept = [c for c in cands if clue["fn"](*c)]
            if len(kept) < len(cands):
                chosen.append(clue)
                cands = kept
            if len(cands) == 1:
                break
        if len(cands) != 1:
            continue
        for clue in list(chosen):
            rest = [c for c in chosen if c is not clue]
            if len(_count(rest)) == 1:
                chosen = rest
        if 9 <= len(chosen) <= 13:
            return people, drinks, P, D, tuple(c["text"] for c in chosen), chosen


def solution_text(seed):
    people, drinks, P, D, _, _ = _puzzle(seed)
    by_seat = []
    for s in range(N):
        person = people[P.index(s)]
        drink = drinks[D.index(s)]
        by_seat.append("%s:%s" % (person, drink))
    return ",".join(by_seat)


def verify_unique(seed):
    """Re-check with a fresh brute force that the clues allow exactly one solution."""
    people, drinks, P, D, _, chosen = _puzzle(seed)
    found = _count(chosen, limit=10)
    return found == [(P, D)]


def setup(folder: Path, seed: int) -> str:
    people, drinks, _, _, texts, _ = _puzzle(seed)
    clues = "\n".join("%d. %s" % (i + 1, t) for i, t in enumerate(texts))
    return (
        "Six people sit in a row of six seats numbered 1 to 6 from left to right; \"left\" always "
        "means a lower seat number. Each person drinks exactly one drink and no two drink the same.\n"
        "People: %s.\nDrinks: %s.\n\nClues:\n%s\n\n"
        "Exactly one arrangement satisfies all clues. Find it.\n"
        "%s Do not create or edit any files.\n"
        "End your reply with exactly one final line of this form, listing seat 1 to seat 6 in order:\n"
        "ANSWER: Name:drink,Name:drink,Name:drink,Name:drink,Name:drink,Name:drink"
        % (", ".join(sorted(people)), ", ".join(sorted(drinks)), clues, NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    value = last_answer(response)
    if value is None:
        return 0.0, "no ANSWER line"
    pairs = re.findall(r"([A-Za-z]+)\s*:\s*([A-Za-z]+)", value)
    if len(pairs) != N:
        return 0.0, "could not read 6 Name:drink pairs"
    got = ",".join("%s:%s" % (p.capitalize(), d.lower()) for p, d in pairs)
    want = solution_text(seed)
    if got == want:
        return 1.0, "correct"
    right = sum(1 for g, w in zip(got.split(","), want.split(",")) if g == w)
    return 0.0, "wrong (%d/6 seats right)" % right


def reference(folder: Path, seed: int) -> str:
    return "Worked through the clues.\nANSWER: " + solution_text(seed)

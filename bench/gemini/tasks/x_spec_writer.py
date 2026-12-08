"""Many constraints (hard): write manifest.txt meeting 22 coupled constraints.

The seeded numbers (entry count, id sum, acrostic word, vowel count, size sum, red size sum,
group counts, link count, fan-in of the largest entry, longest chain) come from a hidden
solution, so the constraints are always satisfiable. They pull against each other: name lengths
follow sizes, sizes must hit two exact sums, the first letters are fixed, ids must hit an exact
sum under a gap rule and a forbidden digit, the dependency graph must meet a link count, a
fan-in and a chain length at once, groups may not repeat back to back, and a positional
checksum covers every size. Score: share of the 22 constraints met.
"""
import functools
import random
import re
import string
from pathlib import Path

from tasks._common import NO_RUN, write

NAME = "x_spec_writer"
KIND = "constraints"
TIMEOUT = 600

GROUPS = ("red", "green", "blue")
VOWELS = set("aeiou")
CONSONANTS = [c for c in string.ascii_lowercase if c not in VOWELS]


def _length(size):
    return size % 6 + 4


def _chain(deps, order):
    """Number of entries on the longest path that follows dependencies."""
    best = {}
    for i in order:
        best[i] = 1 + max((best[j] for j in deps[i]), default=0)
    return max(best.values())


def _name(rng, first, length, banned):
    while True:
        letters = [first]
        while len(letters) < length:
            pool = [c for c in string.ascii_lowercase if c not in banned and c != letters[-1]]
            vowel_next = letters[-1] not in VOWELS and rng.random() < 0.6
            pick = [c for c in pool if (c in VOWELS) == vowel_next] or pool
            letters.append(rng.choice(pick))
        return "".join(letters)


@functools.lru_cache(maxsize=None)
def _build(seed):
    rng = random.Random("manifest-%d" % seed)
    while True:
        n = rng.choice([10, 11])
        banned = rng.sample("qxzjwvk", 2)
        digit = rng.choice("23456789")
        word = "".join(rng.choice([c for c in "abcdefghilmnoprstu" if c not in banned]) for _ in range(n))
        sizes = rng.sample(range(10, 100), n)
        names = [_name(rng, word[i], _length(sizes[i]), banned) for i in range(n)]
        if len(set(names)) != n:
            continue
        groups = []
        for i in range(n):
            groups.append(rng.choice([g for g in GROUPS if not groups or g != groups[-1]]))
        counts = {g: groups.count(g) for g in GROUPS}
        if min(counts.values()) < 2 or groups[0] != "red":
            continue
        nums, cur = [], rng.randint(100, 160)
        while len(nums) < n:
            if digit not in str(cur):
                nums.append(cur)
                cur += rng.randint(7, 70)
            else:
                cur += 1
        if nums[-1] > 999:
            continue
        ids = ["M%03d" % x for x in nums]
        deps = {0: []}
        for i in range(1, n):
            earlier = list(range(i))
            k = rng.choice([0, 1, 1, 2, 2, 3])
            chosen = set(rng.sample(earlier, min(k, len(earlier))))
            if groups[i] == "blue" and not any(groups[j] == "red" for j in chosen):
                chosen.add(rng.choice([j for j in earlier if groups[j] == "red"]))
            deps[i] = sorted(chosen)
        top = max(range(n), key=lambda i: sizes[i])
        fan_in = sum(1 for i in range(n) if top in deps[i])
        if top == n - 1 or not 2 <= fan_in <= 4:
            continue
        links = sum(len(d) for d in deps.values())
        chain = _chain(deps, range(n))
        if not 4 <= chain <= n - 2:
            continue
        lines = ["MANIFEST %d" % n, "GROUPS red=%d green=%d blue=%d" % (counts["red"], counts["green"], counts["blue"])]
        for i in range(n):
            dep_text = ",".join(ids[j] for j in deps[i]) or "-"
            lines.append("%s %s %s %d %s" % (ids[i], names[i], groups[i], sizes[i], dep_text))
        lines.append("CHECK %d" % (sum((i + 1) * sizes[i] for i in range(n)) % 997))
        params = {
            "n": n, "banned": "".join(sorted(banned)), "digit": digit, "id_sum": sum(nums), "word": word,
            "vowels": sum(1 for x in names for c in x if c in VOWELS), "size_sum": sum(sizes),
            "red_sum": sum(sizes[i] for i in range(n) if groups[i] == "red"), "counts": counts,
            "links": links, "fan_in": fan_in, "chain": chain,
        }
        return params, "\n".join(lines) + "\n"


def _rules(p):
    c = p["counts"]
    return [
        "manifest.txt has exactly %d lines; no line is empty and no line has spaces at its start or end." % (p["n"] + 3),
        "Line 1 is exactly `MANIFEST <k>` where <k> is the number of entry lines in the file.",
        "Line 2 is exactly `GROUPS red=<r> green=<g> blue=<b>` and the three numbers are the true counts of entries in each group.",
        "Lines 3 to %d are the entry lines, each `<id> <name> <group> <size> <deps>`: five fields separated by single spaces." % (p["n"] + 2),
        "Every id is `M` followed by three digits, and the ids are strictly increasing from top to bottom.",
        "No id contains the digit %s, and the numbers of two consecutive ids differ by at least 7." % p["digit"],
        "The numbers of all ids (the three digits read as a number) add up to exactly %d." % p["id_sum"],
        "Every name is 4 to 9 lowercase letters a-z, all names are different, and no name has the same letter twice in a row.",
        "For every entry, the number of letters in its name equals (size mod 6) + 4.",
        "The first letters of the names, top to bottom, spell `%s`." % p["word"],
        "The names contain exactly %d vowels in total (a, e, i, o, u; y is not a vowel)." % p["vowels"],
        "No name contains the letter %s or the letter %s." % tuple(p["banned"]),
        "Every group is red, green or blue; there are exactly %d red, %d green and %d blue entries." % (c["red"], c["green"], c["blue"]),
        "No two consecutive entry lines have the same group.",
        "Every size is an integer from 10 to 99, all sizes are different, and the sizes add up to exactly %d." % p["size_sum"],
        "The sizes of the red entries add up to exactly %d." % p["red_sum"],
        "<deps> is `-` or a comma-separated list (no spaces) of ids of entries that appear on earlier lines, with no id twice in one list.",
        "There are exactly %d dependency links in total (each id listed in a <deps> field is one link)." % p["links"],
        "Every blue entry lists at least one red entry in its <deps>.",
        "The entry with the largest size is listed in the <deps> of exactly %d entries." % p["fan_in"],
        "The longest dependency chain has exactly %d entries (a chain is a sequence of entries in which each one lists the next one in its <deps>)." % p["chain"],
        "The last line is exactly `CHECK <c>` where <c> is (sum over the entry lines of position * size) mod 997, position being 1 for the first entry line, 2 for the second, and so on.",
    ]


_ENTRY = re.compile(r"^(M\d{3}) ([a-z]+) (red|green|blue) (\d{2}) (-|M\d{3}(?:,M\d{3})*)$")


def _checks(text, p):
    raw = text[:-1] if text.endswith("\n") else text
    lines = raw.split("\n")
    n = p["n"]
    body = lines[2:-1] if len(lines) >= 4 else []
    parsed = [_ENTRY.match(x) for x in body]
    entries = None
    if len(body) == n and all(parsed):
        entries = [{"id": m.group(1), "num": int(m.group(1)[1:]), "name": m.group(2), "group": m.group(3),
                    "size": int(m.group(4)), "deps": [] if m.group(5) == "-" else m.group(5).split(",")}
                   for m in parsed]

    def need():
        if entries is None:
            raise ValueError("entries do not parse")
        return entries

    def c_groups_line():
        e = need()
        cnt = {g: sum(1 for x in e if x["group"] == g) for g in GROUPS}
        return lines[1] == "GROUPS red=%d green=%d blue=%d" % (cnt["red"], cnt["green"], cnt["blue"])

    def c_ids():
        e = need()
        return all(e[i]["num"] < e[i + 1]["num"] for i in range(n - 1))

    def c_digit():
        e = need()
        return all(p["digit"] not in x["id"][1:] for x in e) and all(e[i + 1]["num"] - e[i]["num"] >= 7 for i in range(n - 1))

    def c_names():
        e = need()
        names = [x["name"] for x in e]
        return (len(set(names)) == n and all(4 <= len(v) <= 9 for v in names)
                and all(v[i] != v[i + 1] for v in names for i in range(len(v) - 1)))

    def c_sizes():
        e = need()
        s = [x["size"] for x in e]
        return len(set(s)) == n and all(10 <= v <= 99 for v in s) and sum(s) == p["size_sum"]

    def c_deps():
        e = need()
        pos = {x["id"]: i for i, x in enumerate(e)}
        return all(len(set(x["deps"])) == len(x["deps"]) and all(d in pos and pos[d] < i for d in x["deps"])
                   for i, x in enumerate(e))

    def c_blue():
        e = need()
        group = {x["id"]: x["group"] for x in e}
        return all(any(group.get(d) == "red" for d in x["deps"]) for x in e if x["group"] == "blue")

    def c_fan_in():
        e = need()
        sizes = [x["size"] for x in e]
        top = [x for x in e if x["size"] == max(sizes)]
        return len(top) == 1 and sum(1 for x in e if top[0]["id"] in x["deps"]) == p["fan_in"]

    def c_chain():
        e = need()
        if not c_deps():
            return False
        pos = {x["id"]: i for i, x in enumerate(e)}
        deps = {i: [pos[d] for d in x["deps"]] for i, x in enumerate(e)}
        return _chain(deps, range(n)) == p["chain"]

    return [
        lambda: len(lines) == n + 3 and all(x and x == x.strip() for x in lines),
        lambda: lines[0] == "MANIFEST %d" % len(body) and len(body) == n,
        c_groups_line,
        lambda: entries is not None,
        c_ids,
        c_digit,
        lambda: sum(x["num"] for x in need()) == p["id_sum"],
        c_names,
        lambda: all(len(x["name"]) == _length(x["size"]) for x in need()),
        lambda: "".join(x["name"][0] for x in need()) == p["word"],
        lambda: sum(1 for x in need() for ch in x["name"] if ch in VOWELS) == p["vowels"],
        lambda: not any(b in x["name"] for x in need() for b in p["banned"]),
        lambda: all(sum(1 for x in need() if x["group"] == g) == p["counts"][g] for g in GROUPS),
        lambda: all(need()[i]["group"] != need()[i + 1]["group"] for i in range(n - 1)),
        c_sizes,
        lambda: sum(x["size"] for x in need() if x["group"] == "red") == p["red_sum"],
        c_deps,
        lambda: sum(len(x["deps"]) for x in need()) == p["links"],
        c_blue,
        c_fan_in,
        c_chain,
        lambda: lines[-1] == "CHECK %d" % (sum((i + 1) * x["size"] for i, x in enumerate(need())) % 997),
    ]


def setup(folder: Path, seed: int) -> str:
    params, _ = _build(seed)
    rules = "\n".join("%d. %s" % (i + 1, r) for i, r in enumerate(_rules(params)))
    return (
        "Create the file manifest.txt in this folder so that it meets ALL of these %d constraints:\n%s\n\n"
        "Every constraint is checked by a program and scored separately; a solution exists. The "
        "constraints pull against each other, so plan the numbers before writing (sizes decide name "
        "lengths, sums must come out exact, the dependency graph must meet several counts at once), "
        "then write the file, then re-check every constraint by hand and fix what fails.\n%s\n"
        "When the file is written, reply with one short line."
        % (len(_rules(params)), rules, NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    params, _ = _build(seed)
    total = len(_rules(params))
    try:
        text = (Path(folder) / "manifest.txt").read_text()
    except (OSError, ValueError):
        return 0.0, "manifest.txt missing or unreadable (0/%d)" % total
    missed = []
    for i, fn in enumerate(_checks(text, params)):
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
    write(folder, "manifest.txt", solution)
    return "Wrote manifest.txt."

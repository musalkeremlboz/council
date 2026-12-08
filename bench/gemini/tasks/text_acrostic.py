"""Many constraints: write out.txt meeting 13 interlocking text constraints.

An acrostic with fixed word counts, a forbidden letter, alphabetical order
inside each line, strictly growing line lengths, a chain from each line's last
letter to the next line's first letter, an exact letter count and an exact
letter-value sum. The seeded numbers come from a hidden solution, so the
constraints are always satisfiable.
"""
import functools
import random
import re
import string
from pathlib import Path

from tasks._common import NO_RUN, write

NAME = "text_acrostic"
KIND = "constraints"
TIMEOUT = 300


def _value(text):
    return sum(ord(c) - 96 for c in text.lower() if c in string.ascii_lowercase)


def _split(total, parts, low, high, rng):
    """Random list of parts integers in [low, high] adding up to total, or None."""
    if not low * parts <= total <= high * parts:
        return None
    out = [low] * parts
    left = total - low * parts
    while left:
        i = rng.randrange(parts)
        if out[i] < high:
            out[i] += 1
            left -= 1
    return out


@functools.lru_cache(maxsize=None)
def _build(seed):
    rng = random.Random("acrostic-%d" % seed)
    while True:
        forbidden = rng.choice("eiou")
        allowed = [c for c in string.ascii_lowercase if c != forbidden]
        n = rng.choice([6, 7])
        acro = rng.sample([c for c in "abcdfgh" if c != forbidden], n)
        acro_text = "".join(acro).upper()
        length = rng.randint(14, 18)
        lines, counts, ok = [], [], True
        for i in range(n):
            last_line = i == n - 1
            length += rng.randint(2, 5) if i else 0
            options = [c for c in range(3, 7) if 3 * c - 1 <= length <= 9 * c - 1]
            if not options:
                ok = False
                break
            c = rng.choice(options)
            if last_line:
                parts = _split(length - (c - 1) - 9, c - 1, 2, 8, rng)
                if parts is not None:
                    parts.append(9)
                    rng.shuffle(parts)
            else:
                parts = _split(length - (c - 1), c, 2, 8, rng)
            if parts is None:
                ok = False
                break
            later = [x for x in allowed if x > acro[i]]
            starts = [acro[i]] + sorted(rng.sample(later, c - 1))
            words = []
            for k, (start, size) in enumerate(zip(starts, parts)):
                body = [rng.choice(allowed + ["a"]) for _ in range(size - 1)]
                if k == c - 1 and not last_line:
                    body[-1] = acro[i + 1]
                word = start + "".join(body)
                words.append(word)
            words[0] = words[0].capitalize()
            lines.append(" ".join(words))
            counts.append(c)
        if not ok:
            continue
        all_words = [w.lower() for line in lines for w in line.split()]
        if len(set(all_words)) != len(all_words):
            continue
        params = {
            "acro": acro_text, "counts": counts, "forbidden": forbidden,
            "a_count": sum(line.lower().count("a") for line in lines),
            "last_value": _value(lines[-1]),
        }
        return params, "\n".join(lines) + "\n"


def _rules(p):
    n = len(p["acro"])
    return [
        "out.txt has exactly %d lines and no empty lines (one final newline is allowed)." % n,
        "The first letters of the lines, top to bottom, spell %s. Each line's first letter is uppercase; every other letter in the file is lowercase." % p["acro"],
        "Each line is words made only of ASCII letters, separated by single spaces, with no space at the start or end of a line and no other characters.",
        "The lines have exactly these numbers of words, top to bottom: %s." % ", ".join(map(str, p["counts"])),
        "The letter %s does not appear anywhere (in either case)." % p["forbidden"],
        "Every word is 2 to 9 letters long. Words need not be real English words.",
        "No word appears twice in the file (ignoring case).",
        "Each line is strictly longer (in characters, spaces included) than the line above it.",
        "For every line except the last, its last word ends with the letter that starts the next line (in lowercase).",
        "Inside each line the words are in strictly increasing alphabetical order, ignoring case.",
        "The file contains the letter a (either case) exactly %d times." % p["a_count"],
        "In the last line, the letter values (a=1, b=2, ..., z=26, ignoring case) add up to exactly %d." % p["last_value"],
        "Exactly one word in the whole file has the greatest length, and that word is in the last line.",
    ]


_LINE = re.compile(r"^[A-Za-z]+( [A-Za-z]+)*$")


def _checks(text, p):
    lines = text[:-1].split("\n") if text.endswith("\n") else text.split("\n")
    n = len(p["acro"])
    words = [line.split(" ") for line in lines]
    flat = [w for ws in words for w in ws]

    def c2():
        if "".join(line[:1] for line in lines) != p["acro"]:
            return False
        rest = "".join(line[1:] for line in lines)
        return not any(ch.isupper() for ch in rest)

    def c13():
        longest = max(len(w) for w in flat)
        top = [w for w in flat if len(w) == longest]
        return len(top) == 1 and top[0] in words[-1]

    return [
        lambda: len(lines) == n and all(lines),
        c2,
        lambda: all(_LINE.match(line) for line in lines),
        lambda: [len(ws) for ws in words] == p["counts"],
        lambda: p["forbidden"] not in text.lower(),
        lambda: all(2 <= len(w) <= 9 for w in flat),
        lambda: len({w.lower() for w in flat}) == len(flat),
        lambda: all(len(lines[i]) < len(lines[i + 1]) for i in range(len(lines) - 1)),
        lambda: len(lines) == n and all(words[i][-1][-1] == p["acro"][i + 1].lower() for i in range(n - 1)),
        lambda: all(all(ws[k].lower() < ws[k + 1].lower() for k in range(len(ws) - 1)) for ws in words),
        lambda: text.lower().count("a") == p["a_count"],
        lambda: _value(lines[-1]) == p["last_value"],
        c13,
    ]


def setup(folder: Path, seed: int) -> str:
    params, _ = _build(seed)
    rules = "\n".join("%d. %s" % (i + 1, r) for i, r in enumerate(_rules(params)))
    return (
        "Create the file out.txt in this folder so that it meets ALL of these constraints:\n%s\n\n"
        "Every constraint is checked by a program; one miss fails the task. Plan the lines "
        "first, then write the file, then re-check every constraint by hand, counting letters "
        "carefully.\n%s\n"
        "When the file is written, reply with one short line." % (rules, NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    params, _ = _build(seed)
    total = len(_rules(params))
    try:
        text = (Path(folder) / "out.txt").read_text()
    except (OSError, UnicodeDecodeError):
        return 0.0, "out.txt missing or unreadable (0/%d)" % total
    if not text.strip():
        return 0.0, "out.txt is empty (0/%d)" % total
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
    _, text = _build(seed)
    write(folder, "out.txt", text)
    return "Wrote out.txt."

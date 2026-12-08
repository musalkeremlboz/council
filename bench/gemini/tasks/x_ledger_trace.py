"""Long state tracking (hard): three event streams, about 3000 lines, merged by time.

Forty accounts, five of which are asked about. The worker must merge bank.log, pos.csv and
adjust.jsonl by timestamp (ties: bank, then pos, then adjust, then line order), drop test and
training lines and unknown accounts, count each event id once, convert currencies at the rate in
force at each event (rates change at given instants, inclusive), reject debits that would break
an account's floor or hit a frozen account (fees are exempt), and apply reversals with the EUR
amounts of the original event (only for an earlier, applied, not yet reversed event).

The answer has six fields: the five balances and the number of rejected debits on those five
accounts. Score: share of fields exactly right; passed only when all are. An instance is kept
only if each of six tempting simplifications (tie order, exclusive rate boundary, counting
duplicates, re-converting reversals, fees treated as ordinary debits, keeping test lines)
changes at least one field, so each rule matters.
"""
import functools
import json
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from tasks._common import NO_RUN, last_answer, write

NAME = "x_ledger_trace"
KIND = "long-context"
TIMEOUT = 600

START = 1709251200  # 2024-03-01T00:00:00Z
DAYS = 28
CURRENCIES = ("USD", "GBP", "CHF")
CENT = Decimal("0.01")
SYLLABLES = ["al", "bor", "cen", "dal", "ek", "fen", "gar", "hol", "ist", "jor", "kel", "lum", "mor",
             "nor", "ost", "pel", "rin", "sol", "tam", "ul", "ver", "wen", "yar", "zel"]

RULES = """\
# How to read the books

Files: accounts.csv, rates.txt, bank.log, pos.csv, adjust.jsonl. Amounts in the answer are EUR.

1. Accounts. accounts.csv gives each account's opening balance (EUR) and its floor (EUR): the
   lowest balance a debit may leave. An event that names an account not in accounts.csv is
   ignored entirely (a transfer with either side unknown is ignored entirely).
2. Order. Process all events of the three event files in one sequence ordered by timestamp.
   Equal timestamps: bank.log events first, then pos.csv, then adjust.jsonl; within one file,
   in line order. The files are mostly in time order, but not strictly: always go by timestamp.
3. Ignored lines. bank.log lines carrying status=TEST and pos.csv lines from terminal T-00
   (training mode) are ignored entirely, as if they were not there. Lines starting with # and
   the pos.csv header are not events.
4. Duplicates. Every event has an id. When an id occurs more than once (among events that are
   not ignored), only its first occurrence in the processing order counts; later ones do nothing.
5. Currency. rates.txt lines `<timestamp> <currency> <rate>` mean: from that instant on
   (inclusive), 1 unit of the currency is worth <rate> EUR, until the next line for the same
   currency. EUR is always 1. Each event's amount is converted at the rate in force at the
   event's own timestamp and rounded to the cent, halves away from zero.
6. Debits and credits. Debits: bank WITHDRAW, bank FEE, pos SALE, and the `from` side of a bank
   TRANSFER. Credits: bank DEPOSIT, pos REFUND, and the `to` side of a TRANSFER.
   A debit other than FEE is rejected when its account is frozen, or when the balance after it
   would be below the account's floor. A FEE is never rejected: it applies even to a frozen
   account and even below the floor. Credits always apply, also to frozen accounts.
   A rejected event changes nothing (a rejected transfer changes neither side).
7. Freezing. adjust.jsonl `freeze` / `unfreeze` events freeze or unfreeze an account from that
   point of the processing order on.
8. Corrections. adjust.jsonl `correction` events add amount_eur (it may be negative) to the
   account, never rejected, whatever the floor or freezing.
9. Reversals. bank `REVERSE ref=<id>` and adjust.jsonl `reverse` events undo the event <id>: every
   balance change that event made is made again with the opposite sign, using the same EUR
   amounts as the original (not today's rate), never rejected, whatever the floor or freezing.
   A reversal does nothing when the referenced event was not processed earlier in the order
   (unknown id, ignored line, or an event that comes later), was rejected, is not a DEPOSIT,
   WITHDRAW, TRANSFER, FEE, SALE or REFUND, or has already been reversed.
"""


def _fmt_ts(t):
    import datetime as dt
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(text):
    import datetime as dt
    return int(dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp())


def _money(x):
    return Decimal(x).quantize(CENT, rounding=ROUND_HALF_UP)


def _amt(rng, lo, hi):
    return (Decimal(rng.randint(lo * 100, hi * 100)) / 100).quantize(CENT)


# --- generation ------------------------------------------------------------------------------

def _accounts(rng):
    names = set()
    while len(names) < 40:
        names.add("ACC-" + (rng.choice(SYLLABLES) + rng.choice(SYLLABLES)).upper())
    names = sorted(names)
    rng.shuffle(names)
    accounts = {}
    for i, name in enumerate(names):
        if i < 5:
            opening, floor = _amt(rng, 60, 260), rng.choice([Decimal("0.00"), Decimal("-100.00"), Decimal("-250.00")])
        else:
            opening, floor = _amt(rng, 100, 5000), rng.choice([Decimal("0.00"), Decimal("-500.00")])
        accounts[name] = (opening, floor)
    return accounts, names[:5], names[5:]


def _rates(rng):
    base = {"USD": Decimal("0.9200"), "GBP": Decimal("1.1700"), "CHF": Decimal("1.0400")}
    changes = []
    for cur in CURRENCIES:
        rate = base[cur]
        changes.append((START - 86400, cur, rate))
        for _ in range(rng.randint(8, 11)):
            t = START + rng.randint(1, DAYS * 24 - 1) * 3600
            rate = (rate * Decimal(1 + rng.uniform(-0.03, 0.03))).quantize(Decimal("0.0001"))
            changes.append((t, cur, rate))
    changes.sort(key=lambda x: (x[0], x[1]))
    return changes


class _Gen:
    def __init__(self, rng, accounts, targets, others, rates):
        self.rng = rng
        self.accounts = accounts
        self.targets = targets
        self.others = others
        self.rates = rates
        self.events = []
        self.ids = {0: 1000, 1: 1000, 2: 100}

    def new_id(self, src):
        self.ids[src] += self.rng.randint(1, 3)
        return "%s%05d" % ("BPJ"[src], self.ids[src])

    def ts(self):
        return START + self.rng.randint(0, DAYS * 24 * 60 - 1) * 60

    def cur(self, foreign=0.35):
        return self.rng.choice(CURRENCIES) if self.rng.random() < foreign else "EUR"

    def add(self, src, ts, kind, **fields):
        ev = {"src": src, "ts": ts, "kind": kind, "id": fields.pop("id", None) or self.new_id(src)}
        ev.update(fields)
        self.events.append(ev)
        return ev

    def bank(self, ts, kind, **f):
        return self.add(0, ts, kind, **f)

    def random_event(self, acct, other_pool, big):
        """One random event on acct. big: a noise account (large amounts, more foreign currency);
        otherwise one of the five asked about (smaller amounts, credits and debits roughly even)."""
        rng = self.rng
        roll = rng.random()
        ts = self.ts()
        hi = 900 if big else 220
        foreign = 0.35 if big else 0.2
        if roll < 0.24:
            return self.bank(ts, "DEPOSIT", acct=acct, amt=_amt(rng, 10, hi if big else 300), cur=self.cur(foreign))
        if roll < 0.42:
            return self.bank(ts, "WITHDRAW", acct=acct, amt=_amt(rng, 10, hi), cur=self.cur(foreign))
        if roll < 0.52:
            other = rng.choice([x for x in other_pool if x != acct])
            pair = (acct, other) if rng.random() < 0.5 else (other, acct)
            return self.bank(ts, "TRANSFER", frm=pair[0], to=pair[1], amt=_amt(rng, 10, hi // 2), cur=self.cur(foreign / 2))
        if roll < 0.56:
            return self.bank(ts, "FEE", acct=acct, amt=_amt(rng, 1, 15), cur="EUR")
        if roll < 0.80:
            return self.add(1, ts, "SALE", acct=acct, amt=_amt(rng, 3, hi // 3), cur=self.cur(foreign * 0.7),
                            terminal="T-%02d" % rng.randint(1, 12))
        return self.add(1, ts, "REFUND", acct=acct, amt=_amt(rng, 3, hi // 3), cur=self.cur(foreign * 0.7),
                        terminal="T-%02d" % rng.randint(1, 12))

    def build(self):
        rng = self.rng
        # Noise: most lines concern the 35 other accounts.
        for _ in range(2350):
            self.random_event(rng.choice(self.others), self.others, big=True)
        for _ in range(140):
            src = rng.choice([0, 1])
            ev = self.random_event(rng.choice(self.others), self.others, big=True)
            if ev["src"] == 0:
                ev["test"] = True
            else:
                ev["terminal"] = "T-00"
        for _ in range(60):
            self.add(2, self.ts(), "correction", acct=rng.choice(self.others),
                     amt=_amt(rng, -80, 80))
        for _ in range(12):
            acct = rng.choice(self.others)
            t = self.ts()
            self.add(2, t, "freeze", acct=acct)
            self.add(2, min(t + rng.randint(2, 72) * 3600, START + DAYS * 86400 - 60), "unfreeze", acct=acct)
        for _ in range(20):
            self.bank(self.ts(), "DEPOSIT", acct="ACC-" + rng.choice(SYLLABLES).upper() + "X", amt=_amt(rng, 10, 300), cur="EUR")
        # The five accounts asked about.
        for acct in self.targets:
            for _ in range(rng.randint(30, 38)):
                pool = self.others + [t for t in self.targets if t != acct]
                self.random_event(acct, pool, big=False)
            self.traps(acct)
        # Reversals over everything, some pointing at later, ignored or rejected events.
        for _ in range(90):
            target = rng.choice(self.events)
            if target["kind"] in ("freeze", "unfreeze"):
                continue
            t = target["ts"] + rng.randint(-600, 4000) * 60
            t = max(START, min(t, START + DAYS * 86400 - 60))
            if rng.random() < 0.6:
                self.bank(t, "REVERSE", ref=target["id"])
            else:
                self.add(2, t, "reverse", ref=target["id"])

    def traps(self, acct):
        rng = self.rng
        # A freeze window with a withdrawal (rejected), a fee (applied) and a deposit (applied).
        t = self.ts()
        self.add(2, t, "freeze", acct=acct)
        self.bank(t + 600, "WITHDRAW", acct=acct, amt=_amt(rng, 5, 40), cur="EUR")
        self.bank(t + 1200, "FEE", acct=acct, amt=_amt(rng, 2, 9), cur="EUR")
        self.add(1, t + 1500, "SALE", acct=acct, amt=_amt(rng, 3, 30), cur="EUR", terminal="T-07")
        self.bank(t + 1800, "DEPOSIT", acct=acct, amt=_amt(rng, 20, 80), cur="EUR")
        self.add(2, t + 3600, "unfreeze", acct=acct)
        # Same-instant events in two files: the bank debit comes before the pos refund / freeze.
        t = self.ts()
        self.bank(t, "WITHDRAW", acct=acct, amt=_amt(rng, 60, 200), cur="EUR")
        self.add(1, t, "REFUND", acct=acct, amt=_amt(rng, 60, 200), cur="EUR", terminal="T-03")
        t = self.ts()
        self.bank(t, "WITHDRAW", acct=acct, amt=_amt(rng, 5, 30), cur="EUR")
        self.add(2, t, "freeze", acct=acct)
        self.add(2, t + 7200, "unfreeze", acct=acct)
        # Foreign amounts exactly at a rate change.
        for _ in range(2):
            change = rng.choice([c for c in self.rates if c[0] >= START])
            kind = rng.choice(["DEPOSIT", "WITHDRAW"])
            self.bank(change[0], kind, acct=acct, amt=_amt(rng, 40, 200), cur=change[1])
        # A foreign deposit reversed after the rate moved.
        cur = rng.choice(CURRENCIES)
        t = START + rng.randint(1, 10) * 86400 + rng.randint(0, 1000) * 60
        dep = self.bank(t, "DEPOSIT", acct=acct, amt=_amt(rng, 100, 300), cur=cur)
        self.add(2, t + rng.randint(5, 15) * 86400, "reverse", ref=dep["id"])
        # A big fee that may cross the floor.
        self.bank(self.ts(), "FEE", acct=acct, amt=_amt(rng, 15, 60), cur="EUR")
        # A test line and a training line on this account.
        self.bank(self.ts(), "DEPOSIT", acct=acct, amt=_amt(rng, 100, 400), cur="EUR", test=True)
        self.add(1, self.ts(), "SALE", acct=acct, amt=_amt(rng, 50, 150), cur="EUR", terminal="T-00")
        # A big withdrawal (often rejected) that is later "reversed" (does nothing if rejected).
        w = self.bank(self.ts(), "WITHDRAW", acct=acct, amt=_amt(rng, 250, 600), cur="EUR")
        self.bank(min(w["ts"] + 3600, START + DAYS * 86400 - 60), "REVERSE", ref=w["id"])
        # A correction.
        self.add(2, self.ts(), "correction", acct=acct, amt=_amt(rng, -40, 60))

    def duplicates(self):
        """Exact re-deliveries of some events, a few hundred lines later in the same file."""
        rng = self.rng
        picks = rng.sample([e for e in self.events if e["src"] in (0, 1)], 70)
        targets = [e for e in self.events if e["src"] in (0, 1) and
                   (e.get("acct") in self.targets or e.get("frm") in self.targets or e.get("to") in self.targets)
                   and not e.get("test") and e.get("terminal") != "T-00"]
        picks += rng.sample(targets, 8)
        return [dict(e, dup=True) for e in picks]


def _render(gen, dups):
    rng = gen.rng
    by_src = {0: [], 1: [], 2: []}
    for i, ev in enumerate(gen.events):
        by_src[ev["src"]].append((ev["ts"], i, ev))
    for src in by_src:
        by_src[src].sort(key=lambda x: (x[0], x[1]))
        rows = [ev for _, _, ev in by_src[src]]
        # Mostly in time order: a few events are delivered late.
        for _ in range(len(rows) // 60):
            i = rng.randrange(len(rows) - 30)
            ev = rows.pop(i)
            rows.insert(i + rng.randint(5, 25), ev)
        by_src[src] = rows
    for d in dups:
        rows = by_src[d["src"]]
        i = next(k for k, ev in enumerate(rows) if ev["id"] == d["id"] and not ev.get("dup"))
        rows.insert(min(len(rows), i + rng.randint(40, 400)), d)

    bank = ["# bank feed, one event per line"]
    for ev in by_src[0]:
        ts = _fmt_ts(ev["ts"])
        if ev["kind"] == "REVERSE":
            line = "%s %s REVERSE ref=%s" % (ts, ev["id"], ev["ref"])
        elif ev["kind"] == "TRANSFER":
            line = "%s %s TRANSFER from=%s to=%s amt=%s cur=%s" % (ts, ev["id"], ev["frm"], ev["to"], ev["amt"], ev["cur"])
        else:
            line = "%s %s %s acct=%s amt=%s cur=%s" % (ts, ev["id"], ev["kind"], ev["acct"], ev["amt"], ev["cur"])
        if ev.get("test"):
            line += " status=TEST"
        bank.append(line)
        if rng.random() < 0.01:
            bank.append("# feed heartbeat %s" % ts)
    pos = ["ts,id,terminal,account,kind,amount,currency"]
    for ev in by_src[1]:
        pos.append(",".join([_fmt_ts(ev["ts"]), ev["id"], ev["terminal"], ev["acct"], ev["kind"], str(ev["amt"]), ev["cur"]]))
    adj = []
    for ev in by_src[2]:
        row = {"ts": _fmt_ts(ev["ts"]), "id": ev["id"], "type": ev["kind"]}
        if ev["kind"] == "reverse":
            row["ref"] = ev["ref"]
        else:
            row["account"] = ev["acct"]
        if ev["kind"] == "correction":
            row["amount_eur"] = str(ev["amt"])
        adj.append(json.dumps(row))
    return "\n".join(bank) + "\n", "\n".join(pos) + "\n", "\n".join(adj) + "\n"


def _render_static(accounts, rates):
    acc = ["account,opening_eur,floor_eur"] + ["%s,%s,%s" % (n, o, f) for n, (o, f) in sorted(accounts.items())]
    rt = ["# timestamp currency eur_per_unit"] + ["%s %s %s" % (_fmt_ts(t), c, r) for t, c, r in rates]
    return "\n".join(acc) + "\n", "\n".join(rt) + "\n"


# --- processing (from the rendered text, so it reads exactly what the worker reads) ------------

_KV = re.compile(r"(\w+)=(\S+)")


def _read(files):
    accounts = {}
    for line in files["accounts.csv"].splitlines()[1:]:
        name, opening, floor = line.split(",")
        accounts[name] = (Decimal(opening), Decimal(floor))
    rates = {}
    for line in files["rates.txt"].splitlines():
        if not line or line.startswith("#"):
            continue
        ts, cur, rate = line.split()
        rates.setdefault(cur, []).append((_parse_ts(ts), Decimal(rate)))
    events = []
    for n, line in enumerate(files["bank.log"].splitlines()):
        if not line or line.startswith("#"):
            continue
        ts, eid, kind, rest = line.split(" ", 3)
        kv = dict(_KV.findall(rest))
        events.append({"src": 0, "n": n, "ts": _parse_ts(ts), "id": eid, "kind": kind,
                       "acct": kv.get("acct"), "frm": kv.get("from"), "to": kv.get("to"),
                       "amt": Decimal(kv["amt"]) if "amt" in kv else None, "cur": kv.get("cur"),
                       "ref": kv.get("ref"), "ignored": kv.get("status") == "TEST"})
    for n, line in enumerate(files["pos.csv"].splitlines()[1:]):
        ts, eid, terminal, acct, kind, amount, cur = line.split(",")
        events.append({"src": 1, "n": n, "ts": _parse_ts(ts), "id": eid, "kind": kind, "acct": acct,
                       "amt": Decimal(amount), "cur": cur, "ignored": terminal == "T-00"})
    for n, line in enumerate(files["adjust.jsonl"].splitlines()):
        row = json.loads(line)
        events.append({"src": 2, "n": n, "ts": _parse_ts(row["ts"]), "id": row["id"], "kind": row["type"],
                       "acct": row.get("account"), "ref": row.get("ref"),
                       "amt": Decimal(row["amount_eur"]) if "amount_eur" in row else None, "ignored": False})
    return accounts, rates, events


def process(files, targets, variant=None):
    """Final balances of targets and their rejected debits. variant: a tempting wrong reading."""
    accounts, rates, events = _read(files)
    if variant == "tie":
        key = lambda e: (e["ts"], -e["src"], e["n"])  # noqa: E731
    else:
        key = lambda e: (e["ts"], e["src"], e["n"])  # noqa: E731
    events.sort(key=key)

    def rate(cur, ts):
        if cur == "EUR":
            return Decimal(1)
        found = None
        for t, r in rates[cur]:
            if t <= ts if variant != "rate" else t < ts:
                found = r
        return found

    def eur(ev):
        return _money(ev["amt"] * rate(ev["cur"], ev["ts"]))

    bal = {name: o for name, (o, _) in accounts.items()}
    frozen = set()
    seen = {}
    rejected = 0
    for ev in events:
        if ev["ignored"] and variant != "ignore":
            continue
        names = [x for x in (ev.get("acct"), ev.get("frm"), ev.get("to")) if x]
        if any(x not in accounts for x in names):
            continue
        if ev["id"] in seen and variant != "dup":
            continue
        rec = {"kind": ev["kind"], "applied": False, "reversed": False, "effects": [], "ev": ev}
        seen[ev["id"]] = rec
        kind = ev["kind"]
        if kind in ("freeze", "unfreeze"):
            (frozen.add if kind == "freeze" else frozen.discard)(ev["acct"])
            continue
        if kind == "correction":
            bal[ev["acct"]] += ev["amt"]
            continue
        if kind in ("REVERSE", "reverse"):
            orig = seen.get(ev["ref"])
            if orig is None or not orig["applied"] or orig["reversed"] or orig is rec:
                continue
            if orig["kind"] not in ("DEPOSIT", "WITHDRAW", "TRANSFER", "FEE", "SALE", "REFUND"):
                continue
            orig["reversed"] = True
            if variant == "revrate":
                amount = _money(orig["ev"]["amt"] * rate(orig["ev"]["cur"], ev["ts"]))
                for name, delta in orig["effects"]:
                    bal[name] -= amount if delta > 0 else -amount
            else:
                for name, delta in orig["effects"]:
                    bal[name] -= delta
            continue
        amount = eur(ev)
        if kind in ("DEPOSIT", "REFUND"):
            effects = [(ev["acct"], amount)]
            debit = None
        elif kind == "TRANSFER":
            effects = [(ev["frm"], -amount), (ev["to"], amount)]
            debit = ev["frm"]
        else:
            effects = [(ev["acct"], -amount)]
            debit = ev["acct"]
        if debit is not None and (kind != "FEE" or variant == "fee"):
            if debit in frozen or bal[debit] - amount < accounts[debit][1]:
                if debit in targets:
                    rejected += 1
                continue
        for name, delta in effects:
            bal[name] += delta
        rec["applied"] = True
        rec["effects"] = effects
    return [bal[t] for t in targets], rejected


VARIANTS = ("tie", "rate", "dup", "revrate", "fee", "ignore")


@functools.lru_cache(maxsize=None)
def _build(seed):
    rng = random.Random("ledger-%d" % seed)
    while True:
        accounts, targets, others = _accounts(rng)
        rates = _rates(rng)
        gen = _Gen(rng, accounts, targets, others, rates)
        gen.build()
        dups = gen.duplicates()
        bank, pos, adj = _render(gen, dups)
        acc, rt = _render_static(accounts, rates)
        files = {"accounts.csv": acc, "rates.txt": rt, "bank.log": bank, "pos.csv": pos, "adjust.jsonl": adj}
        want = process(files, targets)
        if any(process(files, targets, v) == want for v in VARIANTS):
            continue
        if not 4 <= want[1] <= 14:
            continue
        return files, tuple(targets), want


def answer_text(seed):
    _, targets, (balances, rejected) = _build(seed)
    parts = ["%s=%s" % (t, b) for t, b in zip(targets, balances)]
    return ", ".join(parts + ["rejected=%d" % rejected])


def setup(folder: Path, seed: int) -> str:
    files, targets, _ = _build(seed)
    for name, text in files.items():
        write(folder, name, text)
    write(folder, "RULES.md", RULES)
    lines = sum(text.count("\n") for text in files.values())
    example = ", ".join("%s=0.00" % t for t in targets) + ", rejected=0"
    return (
        "This folder holds the books of a small payment service: accounts.csv, rates.txt and three "
        "event files (bank.log, pos.csv, adjust.jsonl), %d lines in all, plus RULES.md, which says "
        "exactly how the events are to be applied. Read RULES.md first and follow it to the letter.\n"
        "Question: after every event has been applied, what are the final balances in EUR of the "
        "accounts %s, and how many debits on these five accounts were rejected in total (a "
        "rejected transfer counts for its `from` account only)?\n"
        "%s Do not create or edit any files.\n"
        "End your reply with exactly one final line in this form, balances with two decimals and a "
        "leading minus sign when negative, the accounts in the order given above:\n"
        "ANSWER: %s"
        % (lines, ", ".join(targets), NO_RUN, example)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    value = last_answer(response)
    if value is None:
        return 0.0, "no ANSWER line"
    want = dict(p.split("=") for p in answer_text(seed).split(", "))
    got = {}
    for key, val in re.findall(r"([A-Za-z][\w-]*)\s*[=:]\s*(-?[\d.,]+)", value):
        got[key.upper() if key.upper().startswith("ACC-") else key.lower()] = val.replace(",", "").rstrip(".")
    right = 0
    for key, val in want.items():
        g = got.get(key)
        if g is None:
            continue
        try:
            ok = Decimal(g) == Decimal(val)
        except Exception:
            ok = False
        right += ok
    score = right / len(want)
    return score, ("correct" if right == len(want) else "%d/%d fields right" % (right, len(want)))


def reference(folder: Path, seed: int) -> str:
    return "Applied the rules.\nANSWER: " + answer_text(seed)

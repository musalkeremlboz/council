"""The expense book: a note an app writes the owner's spending into, one line each, becomes money records by itself.

    - 24.12 18:05 · 295 TL · market · bread and milk (as said)

``budget.ledger`` in ``panels.json`` names the note. The lines that are there when this begins are taken as known. After that a
new line becomes one expense, a few minutes later, unless a record of the same day and amount is there already (somebody wrote
it in both places). A line whose amount is changed changes its record; at 0 the record counts for nothing. A record the owner
took out does not come back.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
from collections import Counter

from .store import StoreError

log = logging.getLogger("council.ledger")

LINE = re.compile(r"^- (\d\d)\.(\d\d)(?:\.(\d{4}))?(?: (\d\d:\d\d))? · ([\d.]+(?:,\d{1,2})?) TL · ([^·\n]{1,40}?) · (\S.*)$")
WAIT = 180          # seconds a new line waits: an app that writes in both places needs that long
TITLE = 80
KEPT = 2000


def read(text: str, today: dt.date) -> list[dict]:
    """[{key, date, amount, category, title}] of a note's lines; a day without a year is the last one that was."""
    out, seen = [], Counter()
    for line in text.splitlines():
        m = LINE.match(line.rstrip())
        if not m:
            continue
        day, month, year, clock, amount, category, words = m.groups()
        try:
            date = dt.date(int(year or today.year), int(month), int(day))
            if not year and date > today + dt.timedelta(2):
                date = date.replace(year=date.year - 1)
            value = float(amount.replace(".", "").replace(",", "."))
        except ValueError:
            continue
        title = re.split(r" · | \(|, ", words)[0].strip()[:TITLE] or category
        # what stays when somebody corrects the line: its day, its hour and how it begins
        base = f"{date} {clock or ''} {title.casefold()[:24]}"
        seen[base] += 1
        out.append({"key": f"{base} {seen[base]}", "date": date.isoformat(), "amount": round(value, 2),
                    "category": category.strip(), "title": title[:1].replace("i", "İ").upper() + title[1:]})
    return out


class Ledger:
    def __init__(self, files):
        from .panels_more import Kept
        self.files, self.kept = files, Kept(files, "panels.ledger.json")
        self._last: tuple = ()
        self._due = False

    def _path(self) -> str:
        try:
            budget = self.files._read(self.files.root / "panels.json").get("budget")
        except (OSError, ValueError):
            return ""
        found = budget.get("ledger") if isinstance(budget, dict) else None
        return found if isinstance(found, str) and found.endswith(".md") else ""

    def step(self, items, store, now: dt.datetime) -> int:
        """How many records were made or changed. Looks at the note only when it changed, or when a line of it waits."""
        path = self._path()
        if not path:
            return 0
        try:
            seen = store().resolve(path)[1].stat()
        except (OSError, StoreError):
            return 0
        mark = (path, seen.st_mtime_ns, seen.st_size)
        if mark == self._last and not self._due:
            return 0
        lines = read(store().read(path).text, now.date())
        try:
            done = self._book(items(), lines, now)
        except StoreError as e:   # the next change of the note, or the next start, tries again
            log.warning("the expense book was not read in: %s", type(e).__name__)
            done, self._due = 0, False
        self._last = mark
        return done

    def _book(self, items, lines: list[dict], now: dt.datetime) -> int:
        done, self._due = 0, False
        with self.kept.change() as kept:
            known = kept.get("lines")
            money = items.all("money")
            taken = {x["id"] for x in (known or {}).values() if x.get("id")}

            def twin(x) -> str | None:
                return next((r["id"] for r in money if r["id"] not in taken and r.get("flow", "expense") == "expense"
                             and str(r.get("date"))[:10] == x["date"] and abs(abs(r.get("amount") or 0) - x["amount"]) < 0.005), None)
            if known is None:
                known = kept["lines"] = {}
                for x in lines:
                    if found := twin(x):
                        taken.add(found)
                    known[x["key"]] = {"id": found, "amount": x["amount"]}
                return 0
            names = {}
            for r in money:
                if r.get("category"):
                    names.setdefault(str(r["category"]).casefold(), str(r["category"]))
            for x in lines:
                have = known.get(x["key"])
                if have and "since" not in have:
                    if have["amount"] != x["amount"]:
                        done += self._change(items, have, x["amount"])
                        have["amount"] = x["amount"]
                    continue
                if found := twin(x):
                    taken.add(found)
                    known[x["key"]] = {"id": found, "amount": x["amount"]}
                    continue
                since = dt.datetime.fromisoformat(have["since"]) if have else now
                if (now - since).total_seconds() < WAIT:
                    known[x["key"]] = {"since": since.isoformat(), "amount": x["amount"]}
                    self._due = True
                    continue
                category = names.get(x["category"].casefold()) or x["category"][:1].replace("i", "İ").upper() + x["category"][1:]
                record = items.add("money", x["title"], {"flow": "expense", "amount": x["amount"], "date": x["date"], "category": category})
                taken.add(record["id"])
                known[x["key"]] = {"id": record["id"], "amount": x["amount"]}
                done += 1
            here = {x["key"] for x in lines}
            for key in [k for k, x in known.items() if "since" in x and k not in here]:
                del known[key]   # it was taken out before it counted
            for key in list(known)[:-KEPT]:
                del known[key]
        return done

    @staticmethod
    def _change(items, have: dict, amount: float) -> int:
        with items.change("money", "expense book") as records:
            record = next((r for r in records if r["id"] == have.get("id") and not r.get("removed")), None)
            if record is None:
                return 0
            record["amount"] = amount
        return 1

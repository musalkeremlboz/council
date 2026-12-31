"""The user's own lists: tasks, health, money with its accounts and budgets, habits, training.

Each list is one note under ``personal/``, a bullet per record with its fields under it, so it can be read, searched
and corrected like any other note. This module is the only one that writes them: agents through ``council_item``,
the Notion mirror through ``Items.change``. A line it does not understand is kept, at the end of the note.
"""
from __future__ import annotations

import datetime as dt
import math
import re
import secrets
from contextlib import contextmanager

from .learn import find_secret
from .store import Store, StoreError, now_local

FOLDER = "personal"
PLANS = f"{FOLDER}/plans/"
OPEN = ("todo", "planned", "doing")
STATUS = (*OPEN, "done", "cancelled")
FLOW = ("expense", "income", "payment")
DAY = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
TITLE_MAX, TEXT_MAX, OPTION_MAX = 200, 10_000, 80
LIST_MAX = 50

# field -> how its value is kept: choice (one of our words, or a word the user added in Notion), option (free, short),
# date, number, flag, text
FIELDS = {
    "task": {"status": "choice", "due": "date", "area": "option", "waiting": "flag", "next": "text", "note": "text",
             "later": "date", "steps": "text"},   # put off until a day; what has to be ready, "[ ] tickets" a line
    "health": {"date": "date", "type": "option", "value": "number", "unit": "option", "note": "text"},
    # `account` is where the money left (or came in); with `to` it only moved from one account to another
    "money": {"date": "date", "flow": "choice", "amount": "number", "category": "option", "account": "option",
              "to": "option", "paid": "flag", "note": "text", "repeat": "flag"},   # comes again the month after it is paid
    # `balance` is what the bank said on `checked` (a debt is below zero); `now` adds the money records after that day
    "account": {"type": "option", "balance": "number", "checked": "date", "now": "number", "limit": "number",
                "free": "number", "pay": "date", "note": "text"},
    # the title is the category it counts, or `covers` lists several; `start` is the day of the month it begins on
    "budget": {"limit": "number", "spent": "number", "left": "number", "bar": "text", "start": "number",
               "covers": "text", "note": "text"},
    "total": {"amount": "number", "bar": "text", "note": "text"},  # the few sums over the three above
    # kilos of up to three sets; `log` keeps the heaviest of each day it changed
    "exercise": {"program": "option", "order": "number", "muscle": "option", "sets": "number", "reps": "text",
                 "first": "number", "second": "number", "third": "number", "best": "number", "course": "text",
                 "log": "text", "note": "text"},
    # with a `day` and no date it is the weekly routine; ticked there, it becomes a dated record
    "workout": {"date": "date", "day": "choice", "program": "option", "minutes": "number", "done": "flag",
                "note": "text"},
    # one record per habit: `days` is what is known, the three before it are worked out from it (settle)
    "habit": {"today": "flag", "week": "text", "streak": "number", "days": "text", "excused": "text", "note": "text"},
}
# fields nobody fills in
WORKED_OUT = {"habit": ("week", "streak", "days", "excused"), "account": ("now", "free"), "budget": ("spent", "left", "bar"),
              "total": ("amount", "bar", "note"), "exercise": ("best", "course", "log")}
CHOICES = {"status": STATUS, "flow": FLOW, "day": DAY}
ONCE = ("task", "habit", "account", "budget", "exercise")  # one record of a name
TOTALS = ("income", "expense", "left", "owned", "owed", "net", "due")
PATHS = {"task": f"{FOLDER}/tasks.md", "health": f"{FOLDER}/health.md", "money": f"{FOLDER}/money.md",
         "account": f"{FOLDER}/accounts.md", "budget": f"{FOLDER}/budgets.md", "total": f"{FOLDER}/totals.md",
         "habit": f"{FOLDER}/habits.md", "exercise": f"{FOLDER}/exercises.md", "workout": f"{FOLDER}/workouts.md"}
DAYS_KEPT = 800  # days of a habit, or of an exercise
WORDS = {
    "en": {"task": "Tasks", "health": "Health", "money": "Money", "habit": "Habits",
           "account": "Accounts", "budget": "Budgets", "total": "Totals", "exercise": "Exercises", "workout": "Workouts",
           "income": "Income", "expense": "Spending", "left": "Left in the budget", "owned": "Owned", "owed": "Owed",
           "net": "Net", "due": "Waiting to be paid",
           "followed": "Followed", "open": "Open", "closed": "Closed",
           "removed": "Removed", "undated": "No date", "other": "Other lines"},
    "tr": {"task": "Görevler", "health": "Sağlık", "money": "Para", "habit": "Alışkanlıklar",
           "account": "Hesaplar", "budget": "Bütçeler", "total": "Özet", "exercise": "Egzersizler", "workout": "Antrenmanlar",
           "income": "Gelir", "expense": "Gider", "left": "Bütçeden kalan", "owned": "Varlık", "owed": "Borç",
           "net": "Net", "due": "Bekleyen ödeme",
           "followed": "Takip edilen", "open": "Açık", "closed": "Biten",
           "removed": "Kaldırılan", "undated": "Tarihsiz", "other": "Diğer satırlar"},
}

_HEAD = re.compile(r"^- \*\*(.+)\*\* · `([a-z0-9]{8})`$")
_FIELD = re.compile(r"^  - ([a-z]+): (.+)$")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})?)?")
_OURS = {w for words in WORDS.values() for w in words.values()}  # headings this module writes itself
_MONTH = re.compile(r"\d{4}-\d{2}")


def new_id(taken) -> str:
    while (key := secrets.token_hex(4)) in taken:
        pass
    return key


def one(text: object, limit: int) -> str:
    return " ".join(str(text).split())[:limit].strip()


def value_of(form: str, value: object):
    """A value as a record keeps it; None when it is empty (a flag that is off is empty). ValueError when it is not one."""
    if value is None or value == "":
        return None
    if form == "flag":
        if isinstance(value, str):
            word = value.strip().casefold()
            if word not in ("yes", "true", "1", "evet", "no", "false", "0", "hayır"):
                raise ValueError("yes or no")
            value = word in ("yes", "true", "1", "evet")
        return True if value else None
    if form == "number":
        if isinstance(value, bool):
            raise ValueError("a number")
        number = float(value) if not isinstance(value, str) else float(value.strip())
        if not math.isfinite(number):
            raise ValueError("a number")
        return int(number) if number.is_integer() else number
    if form == "date":
        text = str(value).strip()
        if not _DAY.fullmatch(text):
            raise ValueError("a date like 2026-12-31")
        dt.datetime.fromisoformat(text)
        return text
    if form in ("option", "choice"):  # Notion refuses a comma in an option's name
        return one(value, OPTION_MAX).replace(",", " /") or None
    return "\n".join(str(value).splitlines()).strip()[:TEXT_MAX].rstrip() or None


def tick(record: dict, done: bool, day: str) -> None:
    """Mark a habit as done, or not done, on a day."""
    days = set(str(record.get("days") or "").split())
    (days.add if done else days.discard)(day)
    record["days"] = " ".join(sorted(days))


def days_in(text: object) -> set[dt.date]:
    """The days written in a field, one word each."""
    days = set()
    for word in str(text or "").split():
        try:
            days.add(dt.date.fromisoformat(word))
        except ValueError:
            continue
    return days


def settle(record: dict, today: str) -> None:
    """Work out a habit's tick, week (Monday to Sunday) and streak from its days. The tick is gone the next morning;
    a streak lives until a whole day is missed. A day that was excused is not missed, and not counted."""
    now, days, off = dt.date.fromisoformat(today), days_in(record.get("days")), days_in(record.get("excused"))
    day, streak = now if now in days else now - dt.timedelta(1), 0
    while day in days or day in off:
        day, streak = day - dt.timedelta(1), streak + (day in days)
    monday = now - dt.timedelta(now.weekday())
    new = {"today": True if now in days else None, "streak": streak,
           "week": " ".join("#" if monday + dt.timedelta(i) in days else "·" for i in range(7)),
           "days": " ".join(d.isoformat() for d in sorted(days)[-DAYS_KEPT:]) or None}
    for name, value in new.items():
        if value is None:
            record.pop(name, None)
        else:
            record[name] = value


def period(start: object, today: str) -> tuple[str, str]:
    """The first and last day of the month a day falls in, when months begin on ``start``."""
    now, day = dt.date.fromisoformat(today), min(max(int(start or 1), 1), 28)
    first = now.replace(day=day) if now.day >= day else (now.replace(day=1) - dt.timedelta(1)).replace(day=day)
    after = (first.replace(day=1) + dt.timedelta(32)).replace(day=day)
    return first.isoformat(), (after - dt.timedelta(1)).isoformat()


def _same(a: object, b: object) -> bool:
    return bool(a) and str(a).casefold() == str(b or "").casefold()


def _happened(money: dict, today: str) -> bool:
    """Whether a money record has changed a balance: a payment does when it is ticked as paid, the others on their day."""
    return str(money.get("date") or today)[:10] <= today and (money.get("flow") != "payment" or bool(money.get("paid")))


def _spending(money: dict) -> bool:
    """Money that is gone. A payment into another account of the user's (a card's debt) is not."""
    return money.get("flow") == "expense" or money.get("flow") == "payment" and not money.get("to")


def _put(record: dict, **values) -> None:
    for name, value in values.items():
        value = value_of("number", round(value, 2)) if isinstance(value, float) else value
        if value is None:
            record.pop(name, None)
        else:
            record[name] = value


def _bar(part: float, whole: float | None, lang: str) -> str | None:
    if not whole or whole <= 0:
        return None
    share = part / whole
    cells, percent = min(max(round(share * 10), 0), 10), f"{share * 100:.0f}"
    return "#" * cells + "-" * (10 - cells) + (f" %{percent}" if lang == "tr" else f" {percent}%")


def _covered(budget: dict) -> list[str]:
    words = re.split(r"[,\n]", str(budget.get("covers") or budget["title"]))
    return [w.strip().casefold() for w in words if w.strip()]


def _lift(record: dict, today: str, lang: str) -> None:
    """Keep the heaviest set of the day in ``log`` when it changed, and work out the best and the course from it."""
    log = {}
    for word in str(record.get("log") or "").split():
        day, _, kilos = word.partition(":")
        try:
            log[value_of("date", day)] = float(kilos)
        except ValueError:
            continue
    sets = [record[f] for f in ("first", "second", "third") if record.get(f) is not None]
    if sets and (not log or log[max(log)] != max(sets)):
        log[today] = float(max(sets))
    days = sorted(log)[-DAYS_KEPT:]
    shown = " > ".join(f"{log[d]:g}" for d in days[-6:])
    _put(record, best=max(log.values(), default=None), course=(shown.replace(".", ",") if lang == "tr" else shown) or None,
         log=" ".join(f"{d}:{log[d]:g}" for d in days) or None)


def _dump(value) -> str:
    if value is True:
        return "yes"
    return str(value).replace("<br>", "&lt;br>").replace("\n", "<br>")


def parse(kind: str, text: str) -> tuple[list[dict], list[str]]:
    """The records of a note and the lines that belong to none."""
    records, extra, seen, current = [], [], set(), None
    for line in text.splitlines():
        if m := _HEAD.match(line):
            key = m.group(2)
            if key in seen:  # a line copied by hand: a record of its own
                key = new_id(seen)
            seen.add(key)
            current = {"id": key, "title": m.group(1)}
            records.append(current)
            continue
        m = _FIELD.match(line)
        if m and current is not None:
            name, raw = m.group(1), m.group(2).replace("<br>", "\n").replace("&lt;br>", "<br>")
            form = "date" if name == "removed" else FIELDS[kind].get(name)
            try:
                if form is None:
                    raise ValueError(name)
                value = value_of(form, raw)
                if value is not None:
                    current[name] = value
                continue
            except ValueError:
                pass
        head = re.match(r"#{1,2} +(.+?)\s*$", line)
        if head:
            current = None
        if line.strip() and not (head and (head.group(1) in _OURS or _MONTH.fullmatch(head.group(1)))):
            extra.append(line)
    return records, extra


def _entry(kind: str, record: dict) -> str:
    lines = [f"- **{record['title']}** · `{record['id']}`"]
    lines += [f"  - {name}: {_dump(record[name])}" for name in (*FIELDS[kind], "removed") if record.get(name) is not None]
    return "\n".join(lines)


def render(kind: str, records: list[dict], extra: list[str], lang: str) -> str:
    words = WORDS[lang]
    groups: dict[str, list[dict]] = {}
    live = [r for r in records if not r.get("removed")]
    if kind == "task":
        for r in live:
            groups.setdefault(words["closed" if r.get("status") in ("done", "cancelled") else "open"], []).append(r)
        order = [w for w in (words["open"], words["closed"]) if w in groups]
    elif "date" not in FIELDS[kind]:
        groups, order = ({words["followed"]: live}, [words["followed"]]) if live else ({}, [])
    else:
        for r in live:
            groups.setdefault(str(r.get("date") or "")[:7] or words["undated"], []).append(r)
        order = sorted(groups, reverse=True)
        for rows in groups.values():
            rows.sort(key=lambda r: str(r.get("date") or ""), reverse=True)
    if gone := [r for r in records if r.get("removed")]:
        order.append(words["removed"])
        groups[words["removed"]] = gone
    parts = [f"# {words[kind]}"]
    for name in order:
        parts.append(f"## {name}\n\n" + "\n".join(_entry(kind, r) for r in groups[name]))
    if extra:
        parts.append(f"## {words['other']}\n\n" + "\n".join(f"\n{x}\n" if x.startswith("#") else x for x in extra).strip("\n"))
    return "\n\n".join(parts) + "\n"


class Items:
    def __init__(self, store: Store, lang: str = "en"):
        self.store, self.lang = store, lang if lang in WORDS else "en"

    def _text(self, kind: str) -> str:
        return self.store.read(PATHS[kind]).text if self.store.exists(PATHS[kind]) else ""

    def all(self, kind: str) -> list[dict]:
        return parse(kind, self._text(kind))[0]

    @contextmanager
    def change(self, kind: str, reason: str):
        """The records, open for change under the note lock; written when the block ends, if anything differs."""
        with self.store._locked():
            before = self._text(kind)
            records, extra = parse(kind, before)
            ids = [m.group(2) for line in before.splitlines() if (m := _HEAD.match(line))]
            old = [dict(r) for r in records]
            yield records
            if records != old or len(ids) != len(set(ids)):  # a note nothing changed in stays as its writer left it
                after = render(kind, records, extra, self.lang)
                if after != before:
                    self.store._write_many({PATHS[kind]: after}, reason)

    # ---------- for agents ----------
    def _clean(self, kind: str, title: str | None, fields: dict) -> dict:
        out = {}
        if title is not None:
            out["title"] = one(title, TITLE_MAX)
        for name, raw in (fields or {}).items():
            form = FIELDS[kind].get(name)
            if form is None or name in WORKED_OUT.get(kind, ()):
                usable = [f for f in FIELDS[kind] if f not in WORKED_OUT.get(kind, ())]
                raise StoreError(f"{kind} has no field {name!r} to fill in; it has: {', '.join(usable)}")
            try:
                value = value_of(form, raw)
            except (ValueError, TypeError) as e:
                raise StoreError(f"{name} must be {e if str(e).startswith(('a ', 'yes')) else 'a valid ' + form}") from None
            if name in CHOICES and value is not None and value not in CHOICES[name]:
                raise StoreError(f"{name} must be one of: {', '.join(CHOICES[name])}")
            out[name] = value
        if secret := find_secret("\n".join(str(v) for v in out.values() if isinstance(v, str))):
            raise StoreError(f"refused: looks like a secret ({secret})")
        return out

    def add(self, kind: str, title: str, fields: dict) -> dict:
        self._ours(kind)
        new = self._clean(kind, title, fields)
        if not new["title"]:
            raise StoreError("title is required")
        today = now_local().date().isoformat()
        with self.change(kind, f"add {kind}") as records:
            if kind in ONCE:
                same = [r for r in records if r["title"].casefold() == new["title"].casefold()
                        and not r.get("removed") and r.get("status") not in ("done", "cancelled")]
                if same:
                    raise StoreError(f"this {kind} is already {'open' if kind == 'task' else 'followed'} (id {same[0]['id']}); update it instead")
            if kind == "task":
                new.setdefault("status", "todo")
            elif "date" in FIELDS[kind] and not new.get("day"):
                new.setdefault("date", today)
            record = {"id": new_id({r["id"] for r in records}), **{k: v for k, v in new.items() if v is not None}}
            records.append(record)
            self._after(kind, record, new, today)
            self.work_out(kind, records, today)
        return record

    def update(self, kind: str, key: str, title: str, fields: dict) -> dict:
        self._ours(kind)
        new = self._clean(kind, title or None, fields)
        if not new:
            raise StoreError("nothing to change: pass a title or fields")
        today = now_local().date().isoformat()
        with self.change(kind, f"update {kind}") as records:
            record = next((r for r in records if r["id"] == key), None)
            if record is None:
                raise StoreError(f"no {kind} with id {key!r}; action=list shows them")
            if record.get("removed"):
                raise StoreError("the user removed this record; add a new one if it is needed again")
            for name, value in new.items():
                if value is None:
                    record.pop(name, None)
                else:
                    record[name] = value
            self._after(kind, record, new, today)
            self.work_out(kind, records, today)
        return record

    @staticmethod
    def _ours(kind: str) -> None:
        if kind == "total":
            raise StoreError("COUNCIL works out this list from money, accounts and budgets; change those")

    @staticmethod
    def _after(kind: str, record: dict, new: dict, today: str) -> None:
        if kind == "habit" and "today" in new:
            tick(record, bool(new["today"]), today)
        if kind == "account" and new.get("balance") is not None and "checked" not in new:
            record["checked"] = today

    # ---------- what COUNCIL fills in ----------
    def _live(self, kind: str) -> list[dict]:
        return [r for r in self.all(kind) if not r.get("removed")]

    def work_out(self, kind: str, records: list[dict], today: str) -> None:
        """Fill in what follows from the rest: a habit's streak, an account's balance now, what is left of a budget."""
        live = [r for r in records if not r.get("removed")]
        if kind == "habit":
            for r in live:
                settle(r, today)
        elif kind == "exercise":
            for r in live:
                _lift(r, today, self.lang)
        elif kind == "money":
            for r in live:
                if r.get("amount") is not None:
                    r.setdefault("flow", "expense")
                    r.setdefault("date", today)
        elif kind == "workout":
            self._routine(records, live, today)
        elif kind == "account":
            money = [m for m in self._live("money") if _happened(m, today) and m.get("amount")]
            for r in live:
                self._account(r, money)
        elif kind == "budget":
            money = [m for m in self._live("money") if _happened(m, today) and m.get("amount") and _spending(m)]
            for r in live:
                self._budget(r, money, today)
        elif kind == "total":
            self._totals(records, today)

    @staticmethod
    def _routine(records: list[dict], live: list[dict], today: str) -> None:
        """A day of the weekly routine the user ticked: written down with today's date, and open again for next week."""
        for r in live:
            if not r.get("day") or r.get("date") or not r.pop("done", None):
                continue
            if any(_same(x["title"], r["title"]) and str(x.get("date") or "")[:10] == today for x in live):
                continue
            records.append({"id": new_id({x["id"] for x in records}), "title": r["title"], "date": today, "done": True,
                            **{f: r[f] for f in ("program", "minutes") if r.get(f) is not None}})

    @staticmethod
    def _account(record: dict, money: list[dict]) -> None:
        if record.get("balance") is None:
            return _put(record, now=None, free=None)
        now, since = float(record["balance"]), str(record.get("checked") or "")[:10]
        for m in money:
            if str(m.get("date") or "")[:10] <= since:
                continue  # already in what the bank said
            amount = abs(m["amount"])
            if _same(m.get("account"), record["title"]):
                now += amount if m.get("flow") == "income" else -amount
            if m.get("flow") == "payment" and _same(m.get("to"), record["title"]):
                now += amount
        limit = record.get("limit")
        _put(record, now=now, free=None if limit is None else float(limit + min(now, 0)))

    def _budget(self, record: dict, money: list[dict], today: str) -> None:
        first, last = period(record.get("start"), today)
        names = _covered(record)
        spent = float(sum(abs(m["amount"]) for m in money if first <= str(m.get("date") or today)[:10] <= last
                          and str(m.get("category") or "").casefold() in names))
        limit = record.get("limit")
        _put(record, spent=spent, left=None if limit is None else float(limit - spent), bar=_bar(spent, limit, self.lang))

    def _totals(self, records: list[dict], today: str) -> None:
        money = [m for m in self._live("money") if m.get("amount")]
        accounts, budgets = self._live("account"), self._live("budget")
        self.work_out("account", accounts, today)
        self.work_out("budget", budgets, today)
        first, last = period(next((b["start"] for b in budgets if b.get("start")), 1), today)
        here = [m for m in money if _happened(m, today) and first <= str(m.get("date") or today)[:10]]
        # a share of a wider budget is already in it
        top = [b for b in budgets if b.get("limit") is not None
               and not any(o is not b and o.get("covers") and b["title"].casefold() in _covered(o) for o in budgets)]
        due = [m for m in money if m.get("flow") == "payment" and not m.get("paid")
               and str(m.get("date") or today)[:10] <= last]
        span = f"{first[8:]}.{first[5:7]} - {last[8:]}.{last[5:7]}"
        now = [a["now"] for a in accounts if a.get("now") is not None]
        limit, spent = float(sum(b["limit"] for b in top)), float(sum(b["spent"] for b in top))
        found = {
            "income": (sum(abs(m["amount"]) for m in here if m.get("flow") == "income"), None, span),
            "expense": (sum(abs(m["amount"]) for m in here if _spending(m)), None, span),
            "left": (limit - spent, _bar(spent, limit, self.lang), span) if top else None,
            "owned": (sum(x for x in now if x > 0), None, None) if now else None,
            "owed": (-sum(x for x in now if x < 0), None, None) if now else None,
            "net": (sum(now), None, None) if now else None,
            "due": (sum(abs(m["amount"]) for m in due), None, f"{len(due)} · {last[8:]}.{last[5:7]}"),
        }
        at = {r["id"]: r for r in records}
        for i, name in enumerate(TOTALS, 1):
            record = at.get(key := f"total{i:03}")
            if record is None:
                record = {"id": key, "title": WORDS[self.lang][name]}
                records.append(record)
            if record.get("removed"):
                continue
            amount, bar, note = found[name] or (None, None, None)
            _put(record, amount=None if amount is None else float(amount), bar=bar, note=note)

    def list(self, kind: str, query: str = "", closed: bool = False) -> dict:
        words, found = query.casefold().split(), self.all(kind)
        if kind in ("account", "budget", "total"):  # they follow from other lists, which may just have changed
            self.work_out(kind, found, now_local().date().isoformat())
        rows = [r for r in found if not r.get("removed")
                and (closed or r.get("status") not in ("done", "cancelled"))
                and all(w in " ".join(str(v) for v in r.values()).casefold() for w in words)]
        if kind == "task":
            rows.sort(key=lambda r: str(r.get("due") or "9999"))
        elif kind == "exercise":
            rows.sort(key=lambda r: (str(r.get("program") or ""), r.get("order") or 0))
        elif "date" in FIELDS[kind]:
            rows.sort(key=lambda r: str(r.get("date") or ""), reverse=True)
        return {"items": rows[:LIST_MAX], **({"more": len(rows) - LIST_MAX} if len(rows) > LIST_MAX else {})}

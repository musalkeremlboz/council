"""The panels of the home page (council/panels.py), and what both modules share.

Two kinds. The local ones (``LOCAL``) show COUNCIL's own records and notes and never wait for Notion. The others
read the owner's Notion lists named in ``panels.json``. Nothing here gives the browser a Notion id, a record id or
a path: it gets ``handle_of`` of them.

This module imports nothing from panels.py, which imports from here.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import re
from collections import Counter

from . import mirror, notion
from .items import DAY, OPEN, PLANS, Items, _covered, _happened, _spending, period
from .learn import find_secret
from .notion_api import NotionError
from .store import StoreError

LOCAL = ("habit", "wait", "doing", "dates", "budget", "pay", "train", "plans", "health", "memory",
         "exam", "today", "timer", "morning", "debt", "weather", "bring", "ask")
HOME = ("wait", "doing", "dates", "month", "people", "budget", "pay", "train", "plans", "health", "memory",
        "market", "watch", "podcast")

UNREACHABLE = "Notion'a şu an ulaşılamıyor."
MISCONFIGURED = "Panel ayarı eksik ya da listeyle uyuşmuyor."
UNKNOWN = "Bilinmeyen işlem."
NOT_KEPT = "Bu ad kaydedilemedi."

NAME_SHOWN, NEXT_SHOWN = 80, 160
TASKS_SHOWN, DATES_SHOWN, DATES_BACK = 24, 8, 30
MONTHS, EVENTS_SHOWN = 4, 160
PEOPLE_SHOWN, PEOPLE_EDITED = 8, 200
CATEGORIES_SHOWN, AMOUNT_MAX = 12, 1_000_000
PAYS_SHOWN, PAYS_WITHIN = 10, 31
STOPS_SHOWN, STOP_NAME = 9, 60
MOVES_SHOWN = 12
WEIGHTS_SHOWN, OTHERS_SHOWN = 60, 6
NOTES_SHOWN, PROJECTS_SHOWN, MEMORY_FOR = 28, 14, 300
MARKET_SHOWN, MARKET_NAME = 30, 60
SHOWS_SHOWN, NOW_SHOWN, QUEUE_SHOWN = 6, 3, 5
SLEEVE_FOR = 600      # seconds a podcast's picture is known; Notion's address of it is good for an hour
WEIGHT_TYPES = ("kilo", "weight")
LIST_OF = {kind: name for name, kind in notion.KIND.items()}


STILL, MORNING, STOP_TEXT, OFTEN = 7, "Sabah", 1200, 6   # also used by panels_more


class Refused(Exception):
    """A request that is not carried out, with the sentence the panel shows."""

    def __init__(self, text: str, status: int = 400, code: str = ""):
        super().__init__(text)
        self.status, self.code = status, code


def handle_of(page: str) -> str:
    """What the browser gets instead of a Notion id."""
    return hashlib.sha256(page.encode()).hexdigest()[:12]


def _number(args: dict, name: str, low: int, high: int) -> int:
    value = args.get(name)
    if type(value) is not int or not low <= value <= high:
        raise Refused(f"Sayı {low} ile {high} arasında olmalı.")
    return value


def _choice(args: dict, name: str, allowed) -> str:
    value = args.get(name)
    if not isinstance(value, str) or value not in allowed:
        raise Refused("Bu seçenek listede yok.")
    return value


def _text(cell: dict | None) -> str:
    cell = cell or {}
    return notion._read_text(cell.get(cell.get("type", "")))


def _plain(row: dict, name: str):
    """A cell's value: text, number, option name(s), related ids or the date's start."""
    cell = row["properties"].get(name)
    if cell is None:
        raise Refused(MISCONFIGURED, 500)
    kind = cell["type"]
    raw = cell.get(kind)
    if kind in ("title", "rich_text"):
        return _text(cell)
    if kind in ("select", "status"):
        return raw["name"] if raw else None
    if kind == "multi_select":
        return [o["name"] for o in raw or []]
    if kind == "relation":
        return [o["id"] for o in raw or []]
    if kind == "date":
        return raw["start"] if raw else None
    return raw


def _picture(row: dict, column: str | None) -> str:
    """The address of the first picture in a files cell, or "". Notion signs its own for an hour, so it is never kept."""
    cell = row["properties"].get(column) or {}
    for file in cell.get("files") or []:
        address = (file.get(file.get("type")) or {}).get("url") or ""
        if address.startswith("https://"):
            return address
    return ""


def _cover(address: str) -> dict:
    return {"cover": address} if address else {}


def _title(row: dict) -> str:
    return _text(next((c for c in row["properties"].values() if c.get("type") == "title"), None))


def _name(args: dict, high: int) -> str:
    value = args.get("name")
    name = " ".join(value.split()) if isinstance(value, str) else ""
    if not 1 <= len(name) <= high:
        raise Refused(f"Ad 1 ile {high} harf arasında olmalı.")
    return name


def _decimal(args: dict, name: str, low: float, high: float, places: int) -> float | int:
    value = args.get(name)
    if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
        raise Refused(f"Sayı {_said(low)} ile {_said(high)} arasında olmalı.")
    return _round(value, places)


def _round(value: float, places: int = 2) -> float | int:
    value = round(float(value), places)
    return int(value) if value.is_integer() else value


def _said(value: float) -> str:
    """A number as a Turkish sentence writes it."""
    return str(_round(value)).replace(".", ",")


def _date(value) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def _word(value) -> str:
    """A cell or field as one short line."""
    if isinstance(value, list):
        value = ", ".join(str(v) for v in value)
    return str(value or "")[:NAME_SHOWN]


def _bare(line: str) -> str:
    """A line of a note as plain words: a heading, a bullet and a link lose their signs."""
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line.strip())
    line = re.sub(r"^#{3,} +", "", re.sub(r"^[-*+] +(\[[ x]\] +)?", "• ", line))
    return re.sub(r"\*\*|__|`", "", line)


def birthday_in(year: int, born: dt.date) -> dt.date:
    """The day of a year a birthday falls on; 29 February is 1 March in a year without it."""
    try:
        return born.replace(year=year)
    except ValueError:
        return dt.date(year, 3, 1)


class Home:
    """Mixed into panels.Panels, which gives it ``config``, ``now``, ``_rows`` and the rest."""

    # ---------- the user's own records ----------
    def _mine(self) -> Items:
        return Items(self._own_store(), self.files.config().get("lang", "en"))

    def _records(self, kind: str) -> list[dict]:
        return [r for r in self._mine().all(kind) if not r.get("removed")]

    def _add_record(self, panel: str, kind: str, title: str, fields: dict) -> None:
        try:
            record = self._mine().add(kind, title, fields)
        except StoreError:
            raise Refused(NOT_KEPT) from None
        self._remember(panel, ("added", kind, record["id"]))

    def _change_record(self, panel: str, kind: str, ref: str, new: dict) -> str:
        """Set fields (None empties one) on the record a handle stands for; the caller has checked it may be."""
        items = self._mine()
        with items.change(kind, f"panel: {panel}") as records:
            live = {handle_of(r["id"]): r for r in records if not r.get("removed")}
            if ref not in live:
                raise Refused("Bu seçenek listede yok.")
            record = live[ref]
            old = {f: record.get(f) for f in new}
            for f, value in new.items():
                if value is None:
                    record.pop(f, None)
                else:
                    record[f] = value
            items.work_out(kind, records, self.now().date().isoformat())
        self._remember(panel, ("changed", kind, record["id"], old))
        return record["title"]

    def _take_back(self, step: tuple) -> None:
        """Undo one change to a record. One that was added is marked as removed; the mirror would bring it back from
        its page, so that page goes to Notion's trash first. One that was taken out gets its page back first."""
        what, kind, key = step[:3]
        if what == "added":
            with notion.HANDS:
                self._trash_record(kind, key)
                return self._put_back(kind, key, {"removed": self.now().date().isoformat()})
        if what == "removed" and step[4]:
            self._page_call(step[4], {"in_trash": False})
        self._put_back(kind, key, step[3])

    def _put_back(self, kind: str, key: str, fields: dict) -> None:
        items = self._mine()
        with items.change(kind, "panel: undo") as records:
            record = next((r for r in records if r["id"] == key), None)
            if record is None:
                return
            for f, value in fields.items():
                if value is None:
                    record.pop(f, None)
                else:
                    record[f] = value
            items.work_out(kind, records, self.now().date().isoformat())

    def _trash_record(self, kind: str, key: str) -> str:
        """Puts the page of a record in Notion's trash; answers with the page, or "" when there is none."""
        page = self._page_of(kind, key)
        if page:
            self._page_call(page, {"in_trash": True})
        return page

    def _page_call(self, page: str, body: dict) -> None:
        token = self.files.token()
        if not token:
            raise Refused(UNREACHABLE, 502)
        try:  # a client of its own: the one the Notion panels use is theirs
            self._new_client(token).call("PATCH", f"/v1/pages/{page}", body)
        except NotionError as e:
            if e.code != "object_not_found":
                raise Refused(UNREACHABLE, 502) from None

    def _days_to(self, value) -> int | None:
        day = _date(value)
        return (day - self.now().date()).days if day else None

    # ---------- tasks ----------
    def _tasks(self, panel: str) -> list[dict]:
        waiting = panel == "wait"
        found = [r for r in self._records("task") if r.get("status", "todo") in OPEN and not self._is_later(r)
                 and bool(r.get("waiting")) == waiting and (waiting or r.get("status") == "doing")]
        return sorted(found, key=lambda r: str(r.get("due") or "9999")[:10])

    def _task_state(self, panel: str) -> dict:
        records = self._tasks(panel)
        still = self._still(records) if panel == "doing" else {}
        records.sort(key=lambda r: still.get(r["id"], 0) < STILL)   # what nobody touched for a week comes first
        tasks = [{"id": handle_of(r["id"]), "name": r["title"][:NAME_SHOWN],
                  "next": str(r.get("next") or "")[:NEXT_SHOWN], "area": _word(r.get("area")),
                  "days": self._days_to(r.get("due")), **({"still": still[r["id"]]} if still else {})} for r in records]
        if panel == "wait":
            tasks = [{k: v for k, v in w.items() if k != "wish"} for w in self._wishes()] + tasks
        return {"tasks": tasks[:TASKS_SHOWN], "undo": self._can_undo(panel)}

    def _task_press(self, panel: str, action, args) -> str:
        if action == "undo":
            return self._undo(panel)
        if action == "done":
            refs = {handle_of(r["id"]) for r in self._tasks(panel)}
            wishes = {w["id"]: w["wish"] for w in self._wishes()} if panel == "wait" else {}
            ref = _choice(args, "task", refs | set(wishes))
            if ref in wishes:
                name, year = wishes[ref]
                self._keep(panel, ("wished", name), year)
                return f"{name} kutlandı."
            name = self._change_record(panel, "task", ref, {"status": "done", "waiting": None})
            return f"{name} bitti."
        if action == "later":
            return self._put_off(panel, args, {handle_of(r["id"]) for r in self._tasks(panel)})
        if action not in ("add", "edit", "remove"):
            raise Refused(UNKNOWN)
        return self._edit_press(panel, action, args)

    def _state_wait(self) -> dict:
        return self._task_state("wait")

    def _do_wait(self, action, args) -> str:
        return self._task_press("wait", action, args)

    def _state_doing(self) -> dict:
        return self._task_state("doing")

    def _do_doing(self, action, args) -> str:
        return self._task_press("doing", action, args)

    def _due_tasks(self) -> list[tuple[dt.date, dict]]:
        found = [(_date(r.get("due")), r) for r in self._records("task") if r.get("status", "todo") in OPEN]
        return sorted(((day, r) for day, r in found if day), key=lambda x: x[0])

    def _state_dates(self) -> dict:
        today = self.now().date()
        return {"today": today.isoformat(), "dates": [
            {"id": handle_of(r["id"]), "name": r["title"][:NAME_SHOWN], "date": day.isoformat(),
             "days": (day - today).days, "area": _word(r.get("area")), "note": str(r.get("note") or "")[:NEXT_SHOWN],
             "steps": self._steps(r)}
            for day, r in self._due_tasks() if (today - day).days <= DATES_BACK][:DATES_SHOWN],
            "undo": self._can_undo("dates")}

    def _do_dates(self, action, args) -> str:
        if action == "undo":
            return self._undo("dates")
        if action in ("plan", "step", "unplan"):
            return self._step_press(action, args)
        if action not in ("add", "edit", "remove"):
            raise Refused(UNKNOWN)
        return self._edit_press("dates", action, args)

    # ---------- the calendar ----------
    def _payments(self) -> list[tuple[dt.date, dict]]:
        found = [(_date(r.get("date")), r) for r in self._records("money")
                 if r.get("flow") == "payment" and not r.get("paid")]
        return sorted(((day, r) for day, r in found if day), key=lambda x: x[0])

    def _state_month(self) -> dict:
        today = self.now().date()
        first = today.replace(day=1)
        year, month = divmod(first.month - 1 + MONTHS, 12)
        last = dt.date(first.year + year, month + 1, 1) - dt.timedelta(1)
        found = [(day, r["title"], "task") for day, r in self._due_tasks()]
        found += [(day, r["title"], "pay") for day, r in self._payments()]
        found += [(_date(r.get("date")), r["title"], "workout") for r in self._records("workout") if r.get("done")]
        if "people" in self.config:
            try:
                births = self._born()
                self._hear_births(births)
                for name, born, _ in births:
                    found += [(birthday_in(y, born), name, "birthday")
                              for y in range(first.year, last.year + 1) if y >= born.year]
            except (NotionError, Refused, KeyError):
                pass  # the calendar is still worth showing
        found += self._aired()
        inside = sorted((x for x in found if x[0] and first <= x[0] <= last), key=lambda x: x[0])
        return {"today": today.isoformat(), "events": [
            {"date": day.isoformat(), "name": name[:NAME_SHOWN], "kind": kind}
            for day, name, kind in inside[:EVENTS_SHOWN]],
            "off": sorted(d for d in self.kept.read().get("off") or {} if first.isoformat() <= d <= last.isoformat()),
            "undo": self._can_undo("month")}

    def _do_month(self, action, args) -> str:
        if action == "undo":
            return self._undo("month")
        day = self._cells_of("dates", args, True)["date"]
        if action == "off":   # a day without work, in a colour of its own
            on = args.get("on") is True
            self._keep("month", ("off", day), True if on else None)
            return "İzinli gün." if on else "İzin kaldırıldı."
        if action != "add":
            raise Refused(UNKNOWN)
        name = self._new_name("dates", args, NAME_SHOWN)
        self._no_twin("task", name)
        self._add_record("month", "task", name, {"due": day})
        return f"{name} eklendi."

    # ---------- birthdays ----------
    def _born(self) -> list[tuple[str, dt.date, dict]]:
        """(name, day of birth, row) of everybody whose birthday is written."""
        c = self.config["people"]
        column, source = c["fields"]["birthday"], c["people"]
        where = {"property": column, self._kind(source, column): {"is_not_empty": True}}
        found = [(_title(row), _date(_plain(row, column)), row) for row in self._rows(source, c["fields"], where)]
        return [x for x in found if x[1]]

    def _everybody(self) -> list[dict]:
        return self._rows(self.config["people"]["people"], self.config["people"]["fields"])

    def _state_people(self) -> dict:
        c, today = self.config["people"], self.now().date()
        group, column, out, edit = c["fields"].get("group"), c["fields"]["birthday"], [], []
        everybody = self._everybody()
        self._hear_births([(_title(r), b, r) for r in everybody if (b := _date(_plain(r, column)))])
        for row in everybody:
            name, born = _title(row), _date(_plain(row, column))
            edit.append({"id": handle_of(row["id"]), "name": name, "date": born.isoformat() if born else ""})
            if not born:
                continue
            day = birthday_in(today.year, born)
            if day < today:
                day = birthday_in(today.year + 1, born)
            out.append({"id": handle_of(row["id"]), "name": name[:NAME_SHOWN], "date": day.isoformat(),
                        "days": (day - today).days, "age": day.year - born.year if born.year >= 1905 else None,
                        "group": _word(_plain(row, group)) if group else ""})
        return {"today": today.isoformat(), "people": sorted(out, key=lambda p: p["days"])[:PEOPLE_SHOWN],
                "edit": sorted(edit, key=lambda p: p["name"].casefold())[:PEOPLE_EDITED], "undo": self._can_undo("people")}

    def _do_people(self, action, args) -> str:
        if action == "undo":
            return self._undo("people")
        if action not in ("add", "edit", "remove"):
            raise Refused(UNKNOWN)
        c = self.config["people"]
        source, column = c["people"], c["fields"]["birthday"]
        if action == "add":
            name, day = self._new_name("people", args, NAME_SHOWN), self._cells_of("people", args, True)["date"]
            self._remember("people", self._create(source, name, {column: day}, icon=c.get("icon")))
            return f"{name} eklendi."
        return self._edit_row("people", source, self._everybody(), action, args, {"date": column})

    # ---------- the budget ----------
    def _categories(self, budgets: list[dict], money: list[dict]) -> list[str]:
        names: dict[str, str] = {}
        for b in budgets:
            for word in re.split(r"[,\n]", str(b.get("covers") or b["title"])):
                if word := word.strip():
                    names.setdefault(word.casefold(), word)
        used = Counter(str(m.get("category") or "").casefold() for m in money)
        return [names[k] for k in sorted(names, key=lambda k: -used[k])][:CATEGORIES_SHOWN]

    def _state_budget(self) -> dict:
        items, day = self._mine(), self.now().date()
        today = day.isoformat()
        budgets, money = self._records("budget"), self._records("money")
        items.work_out("budget", budgets, today)
        first, last = period(next((b["start"] for b in budgets if b.get("start")), 1), today)
        here = [m for m in money if m.get("amount") and _happened(m, today)
                and first <= str(m.get("date") or today)[:10]]
        limited = [b for b in budgets if b.get("limit") is not None]
        # a share of a wider budget is already in it
        top = [b for b in limited
               if not any(o is not b and o.get("covers") and b["title"].casefold() in _covered(o) for o in budgets)]
        limit, spent = sum(b["limit"] for b in top), sum(b["spent"] for b in top)

        def total(rows) -> float | int:
            return _round(sum(abs(m["amount"]) for m in rows))

        def full(b) -> float:
            return b["spent"] / b["limit"] if b["limit"] > 0 else (math.inf if b["spent"] else 0)

        start = dt.date.fromisoformat(first)
        return {"first": first, "last": last, "day": (day - start).days + 1,
                "days": (dt.date.fromisoformat(last) - start).days + 1,
                "limit": _round(limit), "spent": _round(spent), "left": _round(limit - spent),
                "income": total(m for m in here if m.get("flow") == "income"),
                "expense": total(m for m in here if _spending(m)),
                "today": total(m for m in here if _spending(m) and str(m.get("date") or today)[:10] == today),
                "rows": [{"name": b["title"][:NAME_SHOWN], "limit": _round(b["limit"]), "spent": _round(b["spent"]),
                          "left": _round(b["left"])} for b in sorted(limited, key=full, reverse=True)],
                "categories": self._categories(budgets, money),
                "recent": [{"id": handle_of(r["id"]), "name": r["title"][:NAME_SHOWN], "amount": _round(abs(r["amount"])),
                            "category": _word(r.get("category")), "date": str(r.get("date") or today)[:10]}
                           for r in self._last_spent()], "undo": self._can_undo("budget")}

    def _do_budget(self, action, args) -> str:
        if action == "undo":
            return self._undo("budget")
        if action in ("fix", "drop"):
            return self._spent_press(action, args, self._categories(self._records("budget"), self._records("money")))
        if action != "spend":
            raise Refused(UNKNOWN)
        amount = _decimal(args, "amount", 0.01, AMOUNT_MAX, 2)
        category = _choice(args, "category", self._categories(self._records("budget"), self._records("money")))
        self._add_record("budget", "money", category, {
            "flow": "expense", "amount": amount, "category": category, "date": self.now().date().isoformat()})
        return f"{_said(amount)} TL {category} yazıldı."

    # ---------- payments ----------
    def _state_pay(self) -> dict:
        today, found = self.now().date(), self._payments()
        return {"today": today.isoformat(), "pays": [
            {"id": handle_of(r["id"]), "name": r["title"][:NAME_SHOWN], "amount": r.get("amount"),
             "date": day.isoformat(), "days": (day - today).days, "to": _word(r.get("to")), "repeat": bool(r.get("repeat"))}
            for day, r in found[:PAYS_SHOWN]],
            "due": _round(sum(abs(r.get("amount") or 0) for day, r in found if (day - today).days < PAYS_WITHIN)),
            "undo": self._can_undo("pay")}

    def _do_pay(self, action, args) -> str:
        """Marks the record only: no money moves."""
        if action == "undo":
            return self._undo("pay")
        if action in ("add", "edit", "remove"):
            return self._edit_press("pay", action, args)
        if action not in ("paid", "repeat"):
            raise Refused(UNKNOWN)
        ref = _choice(args, "pay", {handle_of(r["id"]) for _, r in self._payments()})
        if action == "paid":
            return self._pay_it("pay", ref)
        name = self._change_record("pay", "money", ref, {"repeat": True if args.get("on") is True else None})
        return f"{name[:NAME_SHOWN]} her ay gelir." if args.get("on") is True else f"{name[:NAME_SHOWN]} bir kez gelir."

    # ---------- training ----------
    def _week(self) -> tuple[dict[int, dict], set[str]]:
        """The routine by weekday, and the dates that have a done workout."""
        plan, done = {}, set()
        for r in self._records("workout"):
            if r.get("date"):
                if r.get("done"):
                    done.add(str(r["date"])[:10])
            elif r.get("day") in DAY:
                plan.setdefault(DAY.index(r["day"]), r)
        return plan, done

    def _state_train(self) -> dict:
        today = self.now().date()
        monday = today - dt.timedelta(today.weekday())
        plan, done = self._week()
        week = []
        for i in range(7):
            r = plan.get(i) or {}
            week.append({"day": i, "name": r.get("title", "")[:NAME_SHOWN], "program": _word(r.get("program")),
                         "minutes": r.get("minutes"), "done": (monday + dt.timedelta(i)).isoformat() in done,
                         "note": str(r.get("note") or "")[:NEXT_SHOWN], "part": "", "moves": []})
        self._fill_moves(week, monday)
        return {"today": today.isoformat(), "weekday": today.weekday(), "week": week, "undo": self._can_undo("train")}

    def _fill_moves(self, week: list[dict], monday: dt.date) -> None:
        """What each day is made of: the exercises of its program. A day named after several ("Strength A / B") takes
        them in turn, and goes on where the weeks before this one stopped."""
        programs: dict[str, list[dict]] = {}
        for r in self._records("exercise"):
            if r.get("program"):
                programs.setdefault(_word(r["program"]), []).append(r)
        turns: dict[tuple, int] = {}
        for day in week:
            if not day["name"]:
                continue
            fits = [day["program"]] if day["program"] in programs else [] if day["program"] else sorted(
                p for p in programs if p.split()[0].casefold() == day["name"].split()[0].casefold())
            if not fits:
                continue
            key = tuple(fits)
            if key not in turns:
                turns[key] = sum(1 for r in self._records("workout") if r.get("done") and r.get("date")
                                 and str(r["date"])[:10] < monday.isoformat() and r["title"] == day["name"])
            part = fits[turns[key] % len(fits)]
            turns[key] += 1
            day["part"] = part
            day["moves"] = [{"name": r["title"][:NAME_SHOWN], "sets": r.get("sets"), "reps": _word(r.get("reps")),
                             "muscle": _word(r.get("muscle")), "note": str(r.get("note") or "")[:NEXT_SHOWN],
                             "kilos": [r[f] for f in ("first", "second", "third") if r.get(f) is not None]}
                            for r in sorted(programs[part], key=lambda r: r.get("order") or 0)[:MOVES_SHOWN]]

    def _do_train(self, action, args) -> str:
        if action == "undo":
            return self._undo("train")
        if action != "done":
            raise Refused(UNKNOWN)
        today = self.now().date()
        ago = _number(args, "ago", 0, 6) if "ago" in args else 0
        if ago > today.weekday():
            raise Refused("Yalnız bu haftanın günleri işaretlenir.")
        return self._trained("train", today - dt.timedelta(ago))

    def _trained(self, panel: str, day: dt.date) -> str:
        """The day's workout is done, and with it the habit the settings tie to training."""
        plan, done = self._week()
        record = plan.get(day.weekday())
        if day.isoformat() in done:
            raise Refused("Bu gün zaten işaretli.", 409)
        if not record:
            raise Refused("Bu gün için düzende antrenman yok.", 409)
        habit = str((self.config.get("train") or {}).get("habit") or "")
        with self._as_one(panel):
            self._add_record(panel, "workout", record["title"], {
                "date": day.isoformat(), "done": True,
                **{f: record[f] for f in ("program", "minutes") if record.get(f) is not None}})
            if habit and self._mark_habit(panel, habit, day.isoformat(), True):
                return f"{record['title']} ve {habit} işaretlendi."
        return f"{record['title']} işaretlendi."

    # ---------- plans ----------
    def _state_plans(self) -> dict:
        store, plans = self._own_store(), []
        for path in store.list(PLANS):
            try:
                text = store.read(path).text
            except (StoreError, OSError, ValueError):
                continue
            if find_secret(text):
                continue
            name, body = mirror._split_title(path, text)
            area = next((m.group(1) for x in body.splitlines()[:10] if (m := mirror._AREA.match(x.strip()))), "")
            stops, texts, fence = [], [], False
            for line in body.splitlines():
                if line.lstrip().startswith(("```", "~~~")):
                    fence = not fence
                elif not fence and (m := re.match(r"^## +(\S.*)$", line)):
                    stops.append(m.group(1).strip()[:STOP_NAME])
                    texts.append([])
                elif texts and line.strip():
                    texts[-1].append(_bare(line))
            plans.append({"id": handle_of(path), "name": name[:NAME_SHOWN], "area": _word(area),
                          "stops": stops[:STOPS_SHOWN], "size": len(body.split()),
                          "texts": ["\n".join(t)[:STOP_TEXT] for t in texts[:STOPS_SHOWN]]})
        return {"plans": plans}

    def _do_plans(self, action, args) -> str:
        raise Refused(UNKNOWN)

    # ---------- health ----------
    def _weights(self) -> list[dict]:
        found = [r for r in self._records("health") if str(r.get("type") or "").casefold() in WEIGHT_TYPES
                 and r.get("value") is not None and _date(r.get("date"))]
        return sorted(found, key=lambda r: str(r["date"])[:10])  # stable: the last written of a day stays last

    def _state_health(self) -> dict:
        days = {str(r["date"])[:10]: r["value"] for r in self._weights()}
        latest: dict[str, dict] = {}
        before: dict[str, dict] = {}
        for r in sorted(self._records("health"), key=lambda r: str(r.get("date") or "")[:10]):
            kind = str(r.get("type") or "").casefold()
            if kind and kind not in WEIGHT_TYPES and r["type"] != MORNING and r.get("value") is not None:
                if kind in latest:
                    before[kind] = latest[kind]
                latest[kind] = r
        others = sorted(latest.values(), key=lambda r: str(r.get("date") or "")[:10], reverse=True)
        return {"today": self.now().date().isoformat(),
                "weight": [{"date": d, "value": v} for d, v in list(days.items())[-WEIGHTS_SHOWN:]],
                "others": [{"name": _word(r["type"]), "value": r["value"], "unit": _word(r.get("unit")),
                            "date": str(r.get("date") or "")[:10],
                            "before": {"value": b["value"], "date": str(b.get("date") or "")[:10]}
                            if (b := before.get(str(r["type"]).casefold())) else None} for r in others[:OTHERS_SHOWN]],
                "undo": self._can_undo("health")}

    def _do_health(self, action, args) -> str:
        if action == "undo":
            return self._undo("health")
        if action == "lab":
            return self._lab(args)
        if action != "weight":
            raise Refused(UNKNOWN)
        value = _decimal(args, "value", 20, 400, 1)
        today, found = self.now().date().isoformat(), self._weights()
        if here := [r for r in found if str(r["date"])[:10] == today]:
            key = here[-1]["id"]
            self._change_record("health", "health", handle_of(key), {"value": value, "unit": "kg"})
        else:
            tr = self._mine().lang == "tr"
            kind = found[-1]["type"] if found else "kilo" if tr else "weight"
            self._add_record("health", "health", "Kilo" if tr else "Weight",
                             {"type": kind, "value": value, "unit": "kg", "date": today})
        return f"{_said(value)} kg yazıldı."

    def _lab(self, args) -> str:
        """A result from a laboratory: a health record of its own type; a second one of a day takes the first one's place."""
        name = _name(args, 40)
        unit = " ".join(str(args.get("unit") or "").split())[:12]
        if find_secret(name) or name.casefold() in (*WEIGHT_TYPES, MORNING.casefold()):
            raise Refused(NOT_KEPT)
        value, today = _decimal(args, "value", 0, 1_000_000, 3), self.now().date().isoformat()
        same = [r for r in self._records("health") if str(r.get("type") or "").casefold() == name.casefold()]
        if here := next((r for r in same if str(r.get("date"))[:10] == today), None):
            self._change_record("health", "health", handle_of(here["id"]), {"value": value, **({"unit": unit} if unit else {})})
        else:
            unit = unit or (str(same[-1].get("unit") or "") if same else "")
            self._add_record("health", "health", same[-1]["title"] if same else name, {
                "type": same[-1]["type"] if same else name, "value": value, "date": today, **({"unit": unit} if unit else {})})
        return f"{name} yazıldı."

    # ---------- the memory ----------
    def _state_memory(self) -> dict:
        state, asked = self._all_notes(), getattr(self._here, "asked", None)
        self._here.asked = None
        return {**state, "query": asked, "hits": self._find(asked)} if asked else state

    def _all_notes(self) -> dict:
        """The notes the mirror would copy to Notion, by the same sieve; reading them all is kept for a while."""
        store = self._own_store()
        exclude = tuple(self.files.config().get("exclude", ()))
        key = (tuple(p for p in store.list() if not p.startswith(mirror.LEFT_OUT)), exclude)
        kept = self._memory
        if kept and kept[1] == key and self._mono() - kept[0] < MEMORY_FOR:
            return kept[2]
        dated = store.wait_dates(5)
        docs, _ = mirror.docs(store, ("notes", "skills", "rules"), exclude)
        count = Counter(d.list for d in docs)
        projects = Counter(d.props["project"] for d in docs if d.list == "notes" and d.props["project"])
        found = sorted(((store.updated(d.source), d) for d in docs if d.list != "rules"),
                       key=lambda x: x[0], reverse=True)
        out = {"total": count["notes"], "skills": count["skills"], "rules": count["rules"],
               "projects": [{"name": _word(n), "count": c}
                            for n, c in sorted(projects.items(), key=lambda x: (-x[1], x[0]))[:PROJECTS_SHOWN]],
               "notes": [{"name": d.title[:NAME_SHOWN], "project": _word(d.props["project"]),
                          "kind": "skill" if d.list == "skills" else "note", "date": day}
                         for day, d in found[:NOTES_SHOWN]]}
        if dated:  # without the days it is not worth keeping
            self._memory = (self._mono(), key, out)
        return out

    def _do_memory(self, action, args) -> str:
        if action != "search":
            raise Refused(UNKNOWN)
        query = " ".join(str(args.get("query") or "").split())
        if not 2 <= len(query) <= 80:
            raise Refused("2 ile 80 harf arasında yaz.")
        self._here.asked = query   # the answer to this press carries what was found
        return ""

    # ---------- shopping ----------
    def _shopping(self) -> tuple[list[dict], list[dict]]:
        """The rows to buy, and the rows bought today."""
        c, today = self.config["market"], self.now().date()
        f, source = c["fields"], c["list"]
        kind = self._kind(source, f["list"])
        where = {"property": f["list"], kind: {"contains" if kind == "multi_select" else "equals": c["value"]}}
        wanted, bought, self._here.old = [], [], []
        for row in self._rows(source, f, where):
            day, every = _date(_plain(row, f["day"])), (c.get("repeats") or {}).get(_plain(row, f["repeat"]))
            if not _plain(row, f["taken"]) or (every and day and day + dt.timedelta(every) <= today):
                wanted.append(row)
            elif day == today:
                bought.append(row)
            else:
                self._here.old.append(row)
        return wanted, bought

    def _often(self, wanted: list[dict], bought: list[dict]) -> list[str]:
        """Names that were on the list before and are not now, those taken most often first."""
        tally, here = self.kept.read().get("market") or {}, {_title(r).casefold() for r in (*wanted, *bought)}
        names = {_title(r)[:MARKET_NAME]: 0 for r in self._here.old} | tally
        return sorted((n for n in names if n and n.casefold() not in here), key=lambda n: -names[n])[:OFTEN]

    def _state_market(self) -> dict:
        wanted, bought = self._shopping()
        count = self.config["market"]["fields"]["count"]
        return {"items": [{"id": handle_of(r["id"]), "name": _title(r)[:NAME_SHOWN], "count": _plain(r, count) or 1}
                          for r in wanted[:MARKET_SHOWN]],
                "basket": [{"id": handle_of(r["id"]), "name": _title(r)[:NAME_SHOWN]} for r in bought[:MARKET_SHOWN]],
                "edit": [{"id": handle_of(r["id"]), "name": _title(r), "count": _plain(r, count) or 1} for r in wanted],
                "often": self._often(wanted, bought),
                "undo": self._can_undo("market")}

    def _do_market(self, action, args) -> str:
        if action == "undo":
            return self._undo("market")
        if action not in ("add", "take", "edit", "remove", "receipt"):
            raise Refused(UNKNOWN)
        c = self.config["market"]
        if action == "receipt":   # what was paid at the till leaves the budget
            amount, category = _decimal(args, "amount", 0.01, AMOUNT_MAX, 2), str(c.get("category") or "Market")
            self._add_record("market", "money", category, {"flow": "expense", "amount": amount, "category": category,
                                                           "date": self.now().date().isoformat()})
            return f"{_said(amount)} TL {category} yazıldı."
        f, source = c["fields"], c["list"]
        if action in ("edit", "remove"):
            return self._edit_row("market", source, self._shopping()[0], action, args, {"count": f["count"]})
        if action == "add":
            name = _name(args, MARKET_NAME)
            if find_secret(name):
                raise Refused(NOT_KEPT)
            self._shopping()
            if same := next((r for r in self._here.old if _title(r).casefold() == name.casefold()), None):   # it comes back
                self._set_row("market", source, same, {f["taken"]: False, f["count"]: self._cells_of("market", args, True).get("count", 1)})
                return f"{_title(same)[:NAME_SHOWN]} eklendi."
            values = {f["list"]: c["value"], f["count"]: self._cells_of("market", args, True).get("count", 1), **(c.get("new") or {})}
            values = {col: [v] if isinstance(v, str) and self._kind(source, col) == "multi_select" else v
                      for col, v in values.items()}
            if template := c.get("template", ""):  # its title is not the item's name
                values[self._heading(source)] = name
            self._remember("market", self._create(source, name, values, template))
            return f"{name} eklendi."
        rows = {handle_of(r["id"]): r for r in self._shopping()[0]}
        row = rows[_choice(args, "item", rows)]
        self._set_row("market", source, row, {f["taken"]: True, f["day"]: self.now().date()})
        with self.kept.change() as kept:
            tally = kept.setdefault("market", {})
            tally[_title(row)[:MARKET_NAME]] = tally.get(_title(row)[:MARKET_NAME], 0) + 1
        return f"{_title(row)[:NAME_SHOWN]} alındı."

    def _set_row(self, panel: str, source: str, row: dict, values: dict) -> None:
        """Write cells of a row and keep what they held, for undo."""
        old = {column: _plain(row, column) for column in values}
        self._update(source, row["id"], values)
        self._remember(panel, ("write", source, row["id"], old))

    # ---------- series and films ----------
    def _shows(self) -> list[dict]:
        c = self.config["watch"]
        fields = self._seen_with(c["shows"], c["fields"])
        return self._rows(c["shows"], fields, self._among(c["shows"], fields["status"], c["watching"]))

    def _show(self, row: dict) -> dict:
        f = self.config["watch"]["fields"]
        words = str(_plain(row, f["seasons"]) or "").split(",")
        counts = [int(w) for w in words] if all(re.fullmatch(r"\s*[1-9]\d{0,3}\s*", w) for w in words) else []
        season, episode = int(_plain(row, f["season"]) or 1), int(_plain(row, f["episode"]) or 0)
        coming = self._next_of(_title(row), _plain(row, f["original"]) if f.get("original") else "") \
            if self.config["watch"].get("air") is True and str(_plain(row, f["kind"])).casefold() not in ("film", "movie") else None
        after = self._after((self.known.read().get(row["id"]) or {}).get("episodes") or [], season, episode)
        return {"id": handle_of(row["id"]), "name": _title(row)[:NAME_SHOWN], **_cover(_picture(row, f.get("cover"))), "next": coming,
                **({"called": after["name"][:NAME_SHOWN]} if after else {}),
                "kind": _word(_plain(row, f["kind"])),
                "season": season, "episode": episode, "counts": counts, "minutes": _plain(row, f["minutes"]),
                "left": max(0, sum(counts[max(season, 1) - 1:]) - episode) if counts else None}

    def _state_watch(self) -> dict:
        return {"shows": [self._show(r) for r in self._shows()[:SHOWS_SHOWN]], **self._watch_shelf(self.config["watch"]),
                "undo": self._can_undo("watch")}

    def _do_watch(self, action, args) -> str:
        if action == "undo":
            return self._undo("watch")
        if action != "next":
            return self._watch_press(action, args)
        c = self.config["watch"]
        f = c["fields"]
        rows = {handle_of(r["id"]): r for r in self._shows()}
        row = rows[_choice(args, "show", rows)]
        show = self._show(row)
        counts, season, episode = show["counts"], show["season"], show["episode"]
        film = not counts and show["kind"].casefold() in ("film", "movie")
        length = counts[season - 1] if 1 <= season <= len(counts) else None
        if film or (counts and season >= len(counts) and episode >= counts[-1]):
            with self._as_one("watch"):
                self._set_row("watch", c["shows"], row, {f["status"]: c["watched"], f["finished"]: self.now().date()})
                self._finished("watch", row)
            return f"{show['name']} bitti."
        if length is not None and episode >= length:
            season, episode = season + 1, 1
        else:
            episode += 1
        self._set_row("watch", c["shows"], row, {f["season"]: season, f["episode"]: episode})
        return f"S{season} B{episode}"

    # ---------- podcasts ----------
    def _episodes(self, which: str) -> list[dict]:
        c = self.config["podcast"]
        fields = {name: column for name, column in c["fields"].items() if name not in ("cover", "podcast")}
        if "podcast" in c["fields"] and c["fields"]["podcast"] in self._schema(c["episodes"]):
            fields["podcast"] = c["fields"]["podcast"]
        return self._rows(c["episodes"], fields, self._among(c["episodes"], fields["status"], c[which]))

    def _sleeve(self, row: dict) -> str:
        """An episode has no picture of its own: it is its podcast's, a row of another list."""
        f = self.config["podcast"]["fields"]
        cell = row["properties"].get(f.get("podcast")) or {}
        if not f.get("cover") or not cell.get("relation"):
            return ""
        page, now = cell["relation"][0]["id"], self._mono()
        kept = self._sleeves.get(page)
        if not kept or now - kept[0] > SLEEVE_FOR:
            try:
                kept = (now, _picture(self._client.call("GET", f"/v1/pages/{page}"), f["cover"]))
            except NotionError:  # the other list may not be shared: the panel does without it
                kept = (now, "")
            self._sleeves = {k: v for k, v in self._sleeves.items() if now - v[0] <= SLEEVE_FOR} | {page: kept}
        return kept[1]

    def _state_podcast(self) -> dict:
        f = self.config["podcast"]["fields"]

        def shown(row) -> dict:
            return {"id": handle_of(row["id"]), "name": _title(row)[:NAME_SHOWN], "minutes": _plain(row, f["minutes"])}

        return {"now": [{**shown(r), "minute": _plain(r, f["minute"]) or 0, **_cover(self._sleeve(r))}
                        for r in self._episodes("listening")[:NOW_SHOWN]],
                "queue": [{**shown(r), **_cover(self._sleeve(r))} for r in self._episodes("queue")[:QUEUE_SHOWN]],
                **self._cast_shelf(self.config["podcast"]), "fresh": self._fresh_episodes(), "undo": self._can_undo("podcast")}

    def _do_podcast(self, action, args) -> str:
        if action == "undo":
            return self._undo("podcast")
        if action in ("rate", "follow"):
            return self._cast_press(action, args)
        if action == "queue":
            return self._queue_episode("podcast", args)
        if action not in ("start", "forward", "heard"):
            raise Refused(UNKNOWN)
        c = self.config["podcast"]
        f, source = c["fields"], c["episodes"]
        lists = {"start": ("queue",), "forward": ("listening",), "heard": ("listening", "queue")}[action]
        rows = {handle_of(r["id"]): r for which in lists for r in self._episodes(which)}
        row = rows[_choice(args, "episode", rows)]
        name = _title(row)[:NAME_SHOWN]
        if action == "start":
            self._set_row("podcast", source, row, {f["status"]: c["listening"][0]})
            return f"{name} başladı."
        if action == "heard":
            self._set_row("podcast", source, row, {f["status"]: c["heard"], f["finished"]: self.now().date()})
            return f"{name} dinlendi."
        by = _number(args, "by", 1, 120)
        minute = (_plain(row, f["minute"]) or 0) + by
        if length := _plain(row, f["minutes"]):
            minute = min(minute, length)
        self._set_row("podcast", source, row, {f["minute"]: minute})
        return f"{_said(minute)}. dakika kaydedildi."

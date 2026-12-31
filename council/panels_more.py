"""More panels: the exam, today, the timer, the morning, the sentence of the day, the week, the debts, the weather; and what the
older panels remember between two looks.

``Kept`` is that memory: small things only the panels need, beside the key and the look, never in a note. The questions of the
exam are the owner's own file, ``<data>/notion/panels.questions.json``. Two of the owner's wishes ask somebody else and are off
until ``panels.json`` names them: the weather of a place, and when the next episode of a series comes.

This module imports nothing from panels.py, which imports from here.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import math
import re
import threading
import urllib.request
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote, urlencode

from . import mirror, notion
from .items import OPEN, _spending, days_in, tick
from .learn import find_secret
from .notion_api import NotionError
from .panels_home import (MORNING, NAME_SHOWN, NEXT_SHOWN, NOT_KEPT, UNKNOWN, Refused, _choice, _date, _decimal, _name, _number, _plain,
                          _round, _said, _title, _word, birthday_in, handle_of)

log = logging.getLogger("council.panels")

MORE = ("exam", "today", "timer", "morning", "diary", "week", "debt", "weather")

GOAL = 20             # questions a day
AGAIN = 3             # days until a question that was answered wrong comes back
REST = (AGAIN, 4, 7, 14)   # days a question rests by how often in a row it was right
TIMES = (5, 10, 25)
TIMER_FORGOTTEN = 12 * 3600
BREATH = ("medit", "nefes")
LEVELS = ("Çok iyi", "İyi", "Orta", "Kötü", "Çok kötü")
# what the body says in the morning; True: it does not wait
SIGNS = {"Baş ağrısı": False, "Baş dönmesi": False, "Halsizlik": False, "Bulantı": False, "Çarpıntı": True, "Bayılma": True,
         "Bilinç bulanıklığı": True, "Göğüs ağrısı": True, "Durmayan kusma": True}
SENTENCE = 200
WISH_FROM = 3         # days before a birthday it waits for the owner
STEPS_MAX, STEP_LONG = 12, 60
LAST_SPENT = 5
HITS, HIT_TEXT = 6, 220
WEATHER_FOR, AIR_FOR = 1800, 86400
AMOUNTS = (200, 330, 500)
MONTH_NAMES = {"tr": ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım",
                      "Aralık"),
               "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                      "November", "December")}


def fetch_json(address: str) -> dict:
    """One quick question to a public service, without saying who asks."""
    request = urllib.request.Request(address, headers={"User-Agent": "council", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=8) as answer:   # noqa: S310  (the address is ours)
        found = json.loads(answer.read(2_000_000).decode("utf-8"))
    return found if isinstance(found, dict) else {}


def month_after(day: dt.date) -> dt.date:
    """The same day of the next month, or its last one."""
    first = (day.replace(day=1) + dt.timedelta(32)).replace(day=1)
    last = ((first + dt.timedelta(32)).replace(day=1) - dt.timedelta(1)).day
    return first.replace(day=min(day.day, last))


def next_title(title: str, day: dt.date, then: dt.date) -> str:
    """ "Rent (May)" is "Rent (June)" a month later."""
    for names in MONTH_NAMES.values():
        title = re.sub(rf"\b{names[day.month - 1]}\b", names[then.month - 1], title)
    return title


def why_less(nights: list[tuple[int, list[str]]], factors: list[str]) -> list[dict]:
    """What goes with shorter nights: [{name, minutes}], minutes below zero. Nothing until there are nights enough to say so."""
    if len(nights) < 14:
        return []
    out = []
    for name in factors:
        with_, without = [m for m, f in nights if name in (f or [])], [m for m, f in nights if name not in (f or [])]
        if len(with_) >= 4 and len(without) >= 4:
            less = round(sum(with_) / len(with_) - sum(without) / len(without))
            if less <= -15:
                out.append({"name": name, "minutes": less})
    return sorted(out, key=lambda x: x["minutes"])[:2]


class Kept:
    """A small JSON file; reading a missing or damaged one gives {}."""

    def __init__(self, files: notion.Files, name: str = "panels.kept.json"):
        self.files, self.path, self._lock = files, files.root / name, threading.RLock()

    def read(self) -> dict:
        try:
            return self.files._read(self.path)
        except (OSError, ValueError):
            return {}

    @contextmanager
    def change(self):
        """The file, open for change; written when the block ends, if anything differs."""
        with self._lock:
            found = self.read()
            if not found and self.path.exists() and self.path.stat().st_size > 2:
                self.path.replace(self.path.with_suffix(".damaged"))
            before = json.dumps(found, sort_keys=True)
            yield found
            if json.dumps(found, sort_keys=True) != before:
                self.files.write(self.path, json.dumps(found, ensure_ascii=False, separators=(",", ":")) + "\n")


class More:
    """Mixed into panels.Panels, which gives it ``config``, ``now``, ``_rows`` and the rest."""

    def _start_more(self, outside) -> None:
        self.kept = Kept(self.files)
        self.progress = Kept(self.files, "panels.exam.json")
        self._outside = outside
        self._sky: tuple | None = None
        self._errands: dict[str, threading.Thread] = {}
        self._asked_of: tuple = (0, 0, {})   # the questions, and the file they were read from

    # ---------- what is remembered, and how it is taken back ----------
    def _keep(self, panel: str, path: tuple, value) -> None:
        """Set one thing in the memory (None takes it out); a press of ``panel`` can take that back."""
        with self.kept.change() as kept:
            at = kept
            for name in path[:-1]:
                at = at.setdefault(name, {})
            old = at.get(path[-1])
            if value is None:
                at.pop(path[-1], None)
            else:
                at[path[-1]] = value
        if panel:
            self._remember(panel, ("kept", path, old))

    @contextmanager
    def _as_one(self, panel: str):
        """What is done inside is one press: undo takes all of it back."""
        start = len(self._made.setdefault(panel, []))
        yield
        made = self._made[panel]
        if len(made) - start > 1:
            made[start:] = [(("many", tuple(step for step, _ in made[start:])), made[-1][1])]

    def errand(self, name: str, job) -> None:
        """Does something that asks somebody else beside the answers, one at a time of a name."""
        running = self._errands.get(name)
        if running and running.is_alive():
            return

        def work():
            try:
                job()
            except Exception as e:   # their trouble, not ours
                log.info("%s not asked: %s", name, type(e).__name__)
        thread = self._errands[name] = threading.Thread(target=work, name=f"council-{name}", daemon=True)
        thread.start()

    # ---------- water: the amounts the owner drinks ----------
    def _amounts(self) -> list[int]:
        tally = {int(ml): n for ml, n in (self.kept.read().get("amounts") or {}).items()}
        out = list(AMOUNTS)
        own = max((ml for ml in tally if ml not in AMOUNTS), key=lambda ml: tally[ml], default=None)
        if own is not None and tally[own] >= 3:
            least = min(AMOUNTS, key=lambda ml: tally.get(ml, 0))
            if tally[own] > tally.get(least, 0):
                out[out.index(least)] = own
        return sorted(out)

    # ---------- books: how fast, and what is worth keeping ----------
    def _pace(self, book: dict) -> dict:
        """When the book ends at the pace of the last two weeks. A page changed in Notion counts too."""
        today, page = self.now().date(), int(book["page"])
        seen = (self.kept.read().get("pages") or {}).get(book["id"]) or []
        if not seen or seen[-1][1] != page:
            turned = page - seen[-1][1] if seen else 0
            seen = [x for x in seen if x[0] != today.isoformat()] + [[today.isoformat(), page]]
            with self.kept.change() as kept:
                kept.setdefault("pages", {})[book["id"]] = seen[-40:]
                self._turned(kept, turned)
        near = [x for x in seen if (today - dt.date.fromisoformat(x[0])).days <= 14]
        if len(near) < 2 or not book["pages"]:
            return {"end": None}
        days, read = (today - dt.date.fromisoformat(near[0][0])).days or 1, page - near[0][1]
        left = int(book["pages"]) - page
        if read <= 0 or left <= 0:
            return {"end": None}
        return {"end": (today + dt.timedelta(math.ceil(left / (read / days)))).isoformat()}

    def _quote(self, page: str, args: dict) -> None:
        text = " ".join(str(args.get("text") or "").split())
        if not 3 <= len(text) <= 500 or find_secret(text):
            raise Refused("Cümle 3 ile 500 harf arasında olmalı.")
        made = self._client.call("PATCH", f"/v1/blocks/{page}/children", {"children": [
            {"type": "quote", "quote": {"rich_text": [{"type": "text", "text": {"content": text}}]}}]}, repeat=False)
        self._remember("book", ("block", made["results"][0]["id"]))

    # ---------- habits ----------
    def _mark_habit(self, panel: str, name: str, day: str, done: bool) -> bool:
        """Ticks the habit of a name on a day for another panel; False when there is none or nothing to change."""
        items = self._mine()
        with items.change("habit", f"panel: {panel or 'undo'}") as records:
            record = next((r for r in records if not r.get("removed") and r["title"].casefold() == name.casefold()), None)
            if record is None or (dt.date.fromisoformat(day) in days_in(record.get("days"))) == done:
                return False
            tick(record, done, day)
            items.work_out("habit", records, self.now().date().isoformat())
        if panel:
            self._remember(panel, ("ticked", name, day))
        return True

    def _excuse(self, args: dict) -> str:
        """A day that does not break the run: two in a month."""
        items, today = self._mine(), self.now().date()
        day = today - dt.timedelta(_number(args, "ago", 0, 6) if "ago" in args else 0)
        with items.change("habit", "panel: habit") as records:
            live = {handle_of(r["id"]): r for r in records if not r.get("removed")}
            record = live[_choice(args, "habit", live)]
            off = days_in(record.get("excused"))
            if day in off:
                off.discard(day)
                note = f"{record['title']}: mazeret kaldırıldı."
            else:
                if sum((d.year, d.month) == (day.year, day.month) for d in off) >= 2:
                    raise Refused("Bu ayın iki mazeret günü kullanıldı.", 409)
                tick(record, False, day.isoformat())
                off.add(day)
                note = f"{record['title']}: mazeret günü."
            record["excused"] = " ".join(d.isoformat() for d in sorted(off)) or None
            if not record["excused"]:
                record.pop("excused")
            items.work_out("habit", records, today.isoformat())
        return note

    # ---------- birthdays that come near wait for the owner ----------
    def _hear_births(self, found: list[tuple]) -> None:
        births = sorted([name[:NAME_SHOWN], born.isoformat()] for name, born, _ in found)
        if births != self.kept.read().get("births"):
            with self.kept.change() as kept:
                kept["births"] = births

    def _wishes(self) -> list[dict]:
        kept, today, out = self.kept.read(), self.now().date(), []
        for name, iso in kept.get("births") or []:
            born = _date(iso)
            for year in (today.year, today.year + 1):
                day = birthday_in(year, born)
                if 0 <= (day - today).days <= WISH_FROM and (kept.get("wished") or {}).get(name) != year:
                    out.append({"id": handle_of(f"birth {name} {year}"), "name": f"{name}: doğum günü", "next": "",
                                "area": "Kutlama", "days": (day - today).days, "wish": [name, year]})
        return sorted(out, key=lambda x: x["days"])

    def _put_off(self, panel: str, args: dict, refs) -> str:
        """The task is out of sight until tomorrow or the weekend."""
        today = self.now().date()
        to = _choice(args, "to", ("tomorrow", "weekend"))
        days = 1 if to == "tomorrow" else 5 - today.weekday() if today.weekday() < 5 else 1 if today.weekday() == 5 else 6
        name = self._change_record(panel, "task", _choice(args, "task", refs), {"later": (today + dt.timedelta(days)).isoformat()})
        return f"{name[:NAME_SHOWN]}: {'yarına' if to == 'tomorrow' else 'hafta sonuna'} kaldı."

    def _is_later(self, record: dict) -> bool:
        day = _date(record.get("later"))
        return bool(day and day > self.now().date())

    def _still(self, records: list[dict]) -> dict[str, int]:
        """{record id: days since it was last changed}, as far as was seen here."""
        today, kept = self.now().date(), self.kept.read().get("touched") or {}
        new = {}
        for r in records:
            sha = hashlib.sha256(json.dumps([r.get(f) for f in ("title", "status", "next", "due", "area", "note", "steps")],
                                            ensure_ascii=False).encode()).hexdigest()[:12]
            old = kept.get(r["id"])
            new[r["id"]] = old if old and old[0] == sha else [sha, today.isoformat()]
        if new != kept:
            with self.kept.change() as now:
                now["touched"] = new
        return {key: (today - dt.date.fromisoformat(day)).days for key, (_, day) in new.items()}

    # ---------- the steps of a date ----------
    @staticmethod
    def _steps(record: dict) -> list[dict]:
        out = []
        for line in str(record.get("steps") or "").splitlines():
            if m := re.match(r"\[( |x)\] (\S.*)$", line):
                out.append({"text": m[2][:STEP_LONG], "done": m[1] == "x"})
        return out[:STEPS_MAX]

    def _step_press(self, action: str, args: dict) -> str:
        rows = {handle_of(r["id"]): r for _, r in self._due_tasks()}
        ref = _choice(args, "item", rows)
        steps = self._steps(rows[ref])
        if action == "plan":
            text = " ".join(str(args.get("text") or "").split())
            if not 1 <= len(text) <= STEP_LONG or find_secret(text):
                raise Refused(f"Adım 1 ile {STEP_LONG} harf arasında olmalı.")
            if len(steps) >= STEPS_MAX:
                raise Refused(f"En çok {STEPS_MAX} adım olur.", 409)
            steps.append({"text": text, "done": False})
        else:
            at = _number(args, "step", 0, len(steps) - 1) if steps else None
            if at is None:
                raise Refused(UNKNOWN)
            if action == "unplan":
                steps.pop(at)
            else:
                steps[at]["done"] = not steps[at]["done"]
        self._change_record("dates", "task", ref, {
            "steps": "\n".join(f"[{'x' if s['done'] else ' '}] {s['text']}" for s in steps) or None})
        return ""

    # ---------- payments that come every month ----------
    def _pay_it(self, panel: str, ref: str) -> str:
        """Marks a payment as paid; one that repeats opens the next month's. No money moves."""
        records = {handle_of(r["id"]): (day, r) for day, r in self._payments()}
        day, record = records[ref]
        with self._as_one(panel):
            name = self._change_record(panel, "money", ref, {"paid": True})
            if not record.get("repeat"):
                return f"{name[:NAME_SHOWN]} ödendi olarak işaretlendi."
            then = month_after(day)
            title = next_title(record["title"], day, then)
            there = next((r for d, r in self._payments() if r["title"].casefold() == title.casefold()
                          and (d.year, d.month) == (then.year, then.month)), None)
            if there:
                if not there.get("repeat"):
                    self._change_record(panel, "money", handle_of(there["id"]), {"repeat": True})
            else:
                self._add_record(panel, "money", title, {"flow": "payment", "date": then.isoformat(), "repeat": True, **{
                    f: record[f] for f in ("amount", "category", "account", "to") if record.get(f) is not None}})
        return f"{name[:NAME_SHOWN]} ödendi, {then.day} {MONTH_NAMES['tr'][then.month - 1]} için yenisi açıldı."

    # ---------- the last things money was spent on ----------
    def _last_spent(self) -> list[dict]:
        today = self.now().date().isoformat()
        found = [r for r in self._records("money") if r.get("flow") == "expense" and r.get("amount")
                 and str(r.get("date") or today)[:10] <= today]
        return sorted(found, key=lambda r: str(r.get("date") or today)[:10], reverse=True)[:LAST_SPENT]

    def _spent_press(self, action: str, args: dict, categories: list[str]) -> str:
        rows = {handle_of(r["id"]): r for r in self._last_spent()}
        ref = _choice(args, "item", rows)
        if action == "drop":
            return f"{self._remove_record('budget', 'money', rows[ref]['id'])[:NAME_SHOWN]} silindi."
        new = {"amount": _decimal(args, "amount", 0.01, 1_000_000, 2)}
        if "category" in args and args["category"] != rows[ref].get("category"):
            new["category"] = _choice(args, "category", categories)
            if rows[ref]["title"] == rows[ref].get("category"):
                new["title"] = new["category"]
        return f"{self._change_record('budget', 'money', ref, new)[:NAME_SHOWN]} düzeltildi."

    # ---------- the memory: a question ----------
    def _find(self, query: str) -> list[dict]:
        """Notes, skills and rules that hold the words, from what the mirror would show in Notion and nothing else."""
        words = [w for w in query.casefold().split() if len(w) > 1]
        found, _ = mirror.docs(self._own_store(), ("notes", "skills", "rules"), tuple(self.files.config().get("exclude", ())))
        hits = []
        for doc in found:
            body = doc.body or str(doc.props.get("text") or "")
            title, text = doc.title.casefold(), body.casefold()
            if not words or not all(w in title or w in text for w in words):
                continue
            at = min((text.find(w) for w in words if w in text), default=0)
            start = max(0, body.rfind("\n", 0, at) + 1, at - 80)
            piece = re.sub(r"[*`#>|]+|\[([^\]]*)\]\([^)]*\)", r"\1", body[start:start + HIT_TEXT * 2])
            hits.append((sum(5 * (w in title) + min(3, text.count(w)) for w in words), {
                "name": doc.title[:NAME_SHOWN], "project": _word(doc.props.get("project")),
                "text": " ".join(piece.split())[:HIT_TEXT]}))
        return [hit for _, hit in sorted(hits, key=lambda x: -x[0])[:HITS]]

    # ---------- the calendar ----------
    def _aired(self) -> list[tuple[dt.date, str, str]]:
        return [(_date(x["date"]), f"{x['name']} S{x['season']} B{x['episode']}", "show")
                for x in (self.kept.read().get("air") or {}).values() if x.get("date")]

    # ---------- series: when the next episode comes ----------
    def _next_of(self, name: str, original: str) -> dict | None:
        known, today = (self.kept.read().get("air") or {}).get(name), self.now().date().isoformat()
        if not known or known.get("asked") != today:
            self.errand("air", lambda: self._ask_air(name, original, today))
        if not known or not known.get("date") or known["date"] < today:
            return None
        return {f: known[f] for f in ("date", "season", "episode")}

    def _ask_air(self, name: str, original: str, today: str) -> None:
        found = {"asked": today}
        for title in dict.fromkeys(x for x in (original, name) if x):
            show = self._outside(f"https://api.tvmaze.com/singlesearch/shows?q={quote(title)}&embed=nextepisode")
            if str(show.get("name") or "").casefold() != title.casefold():
                continue   # another series of a like name says nothing
            coming = (show.get("_embedded") or {}).get("nextepisode") or {}
            if _date(coming.get("airdate")):
                found |= {"name": name, "date": coming["airdate"], "season": int(coming.get("season") or 0),
                          "episode": int(coming.get("number") or 0)}
            break
        with self.kept.change() as kept:
            kept.setdefault("air", {})[name] = found

    # ---------- the weather ----------
    def _state_weather(self) -> dict:
        c = self.config["weather"]
        if not self._sky or self._mono() - self._sky[0] > WEATHER_FOR:
            zone = self.config.get("timezone") or "auto"
            self.errand("weather", lambda: self._ask_weather(float(c["lat"]), float(c["lon"]), zone))
        return self._sky[1] if self._sky else {}

    def _do_weather(self, action, args) -> str:
        raise Refused(UNKNOWN)

    def _ask_weather(self, lat: float, lon: float, zone: str) -> None:
        found = self._outside("https://api.open-meteo.com/v1/forecast?" + urlencode({
            "latitude": lat, "longitude": lon, "timezone": zone, "forecast_days": 1, "current": "temperature_2m,weather_code",
            "hourly": "temperature_2m,precipitation_probability,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,sunrise,sunset"}))
        hours, day, here = found["hourly"], found["daily"], str(found["current"]["time"])[11:13]
        rise, sets = int(day["sunrise"][0][11:13]) + 1, int(day["sunset"][0][11:13])
        best = None
        for i, at in enumerate(hours["time"]):
            hour = int(at[11:13])
            if not rise <= hour < sets or hour < int(here):
                continue
            rain, warm = hours["precipitation_probability"][i] or 0, hours["temperature_2m"][i]
            cost = rain * 0.5 + abs(warm - 17) + (hours["wind_speed_10m"][i] or 0) * 0.25
            if rain <= 50 and (best is None or cost < best[0]):
                best = (cost, f"{hour:02d}:00")
        self._sky = (self._mono(), {
            "now": round(found["current"]["temperature_2m"]), "code": int(found["current"]["weather_code"]),
            "high": round(day["temperature_2m_max"][0]), "low": round(day["temperature_2m_min"][0]),
            "walk": best[1] if best else None})

    # ---------- the exam ----------
    def _questions(self) -> dict:
        """{"lessons": {id: {...}}, "all": {question id: question}}, read again when the owner's file changed."""
        path: Path = self.files.root / "panels.questions.json"
        try:
            seen = path.stat()
        except OSError:
            raise Refused("Soru dosyası yok.", 404, "off") from None
        if self._asked_of[:2] != (seen.st_mtime_ns, seen.st_size):
            found = self.files._read(path)
            lessons = {x["id"]: x for x in found["lessons"]}
            every = {}
            for q in found["questions"]:
                if q["lesson"] in lessons and len(q["options"]) == 5 and 0 <= q["answer"] < 5:
                    every[handle_of(q["lesson"] + q["text"])] = q
            self._asked_of = (seen.st_mtime_ns, seen.st_size, {"lessons": lessons, "all": every})
        return self._asked_of[2]

    @staticmethod
    def _ready(lesson: str, every: dict, known: dict) -> float:
        """How much of a lesson sits: a question right once counts for most of it, right again later for all."""
        mine = [known.get(q, [0])[0] for q, x in every.items() if x["lesson"] == lesson]
        return round(sum((0, 0.7, 1)[min(box, 2)] for box in mine) / len(mine), 3) if mine else 0

    def _days_left(self) -> int:
        return max(0, (dt.date.fromisoformat(str(self.config["exam"]["date"])) - self.now().date()).days)

    def _exam_day(self, p: dict, book: dict) -> dict:
        """Today's row of the progress; a new day takes the lesson that had the fewest days, then the least ready one. On the
        last day all of them come together."""
        today = self.now().date().isoformat()
        days = p.setdefault("days", {})
        if today not in days:
            worked = Counter(d["lesson"] for d in days.values() if d.get("done", 0) >= 5)
            order = list(book["lessons"])
            lesson = "" if self._days_left() <= 1 else min(order, key=lambda x: (
                worked[x], self._ready(x, book["all"], p.get("q", {})), order.index(x)))
            days[today] = {"lesson": lesson, "goal": int(self.config["exam"].get("goal") or GOAL), "done": 0, "right": 0,
                           "weak": [], "asked": []}
            p["now"] = None
        return days[today]

    def _pick(self, p: dict, day: dict, book: dict) -> str | None:
        """The next question: wrong ones that are due, then new ones, then those known least."""
        today, known, every = self.now().date().isoformat(), p.setdefault("q", {}), book["all"]
        mine = [q for q, x in every.items() if day["lesson"] in ("", x["lesson"])]
        free = [q for q in mine if q not in day["asked"]] or mine
        again = [q for q in free if q in known and known[q][0] == 0 and known[q][1] <= today]
        if not again and day["done"] % 4 == 3:   # one in four may be an old mistake of another lesson
            again = [q for q in every if q not in day["asked"] and q in known and known[q][0] == 0 and known[q][1] <= today]
        new = [q for q in free if q not in known]
        turn = lambda q: hashlib.sha256(f"{today}{q}".encode()).hexdigest()   # noqa: E731  (mixed, and the same all day)
        if again:
            return min(again, key=turn)
        if new:
            return min(new, key=turn)
        return min(free, key=lambda q: (known[q][0], known[q][1], turn(q)), default=None)

    def _state_exam(self) -> dict:
        book = self._questions()
        with self.progress.change() as p:
            day, now = self._exam_day(p, book), p.get("now")
            if (not now or now["q"] not in book["all"]) and day["done"] < day["goal"]:
                q = self._pick(p, day, book)
                now = p["now"] = {"q": q, "choice": None} if q else None
        q = book["all"].get(now["q"]) if now else None
        chosen = now["choice"] if now else None
        return {"days": self._days_left(), "date": self.config["exam"]["date"], "lesson": day["lesson"],
                "goal": day["goal"], "done": day["done"], "right": day["right"], "again": min(AGAIN, max(1, self._days_left())),
                "weak": day["weak"][:8],
                "question": {"id": now["q"], "topic": q["topic"], "text": q["text"], "options": q["options"]} if q else None,
                "answered": {"choice": chosen, "answer": q["answer"], "why": q["why"]} if q and chosen is not None else None,
                "lessons": [{"id": x["id"], "name": x["name"], "short": x["short"],
                             "ready": self._ready(x["id"], book["all"], p.get("q", {}))} for x in book["lessons"].values()]}

    def _do_exam(self, action, args) -> str:
        book, today = self._questions(), self.now().date()
        with self.progress.change() as p:
            day, now = self._exam_day(p, book), p.get("now")
            if action == "answer":
                choice = _number(args, "choice", 0, 4)
                if not now or args.get("question") != now["q"] or now["choice"] is not None:
                    raise Refused("Bu soru değişmiş. Yeniden bak.", 409)
                q = book["all"][now["q"]]
                right, box = choice == q["answer"], p.setdefault("q", {}).get(now["q"], [0])[0]
                box = min(box + 1, len(REST) - 1) if right else 0
                p["q"][now["q"]] = [box, (today + dt.timedelta(REST[box])).isoformat()]
                now["choice"] = choice
                day["asked"].append(now["q"])
                day["done"] += 1
                day["right"] += right
                if not right and q["topic"] not in day["weak"]:
                    day["weak"].append(q["topic"])
            elif action == "next":
                p["now"] = None
            elif action == "more":
                day["goal"] = day["done"] + 10
                p["now"] = None
            elif action == "lesson":
                day["lesson"] = _choice(args, "lesson", book["lessons"])
                p["now"] = None
            else:
                raise Refused(UNKNOWN)
        return ""

    # ---------- today ----------
    def _today_items(self) -> list[dict]:
        """What is left of the day and what was ticked, from the panels on our own records that are on."""
        c, day, out = self.config, self.now().date(), []
        iso = day.isoformat()
        if "exam" in c:
            try:
                exam = self._state_exam()
                if exam["days"] or exam["date"] == iso:
                    name = next((x["name"] for x in exam["lessons"] if x["id"] == exam["lesson"]), "Genel tekrar")
                    out.append({"id": "exam", "kind": "exam", "name": name, "note": f"{exam['done']} / {exam['goal']} soru",
                                "done": exam["done"] >= exam["goal"], "fixed": True})
            except (Refused, KeyError, ValueError):
                pass
        for due, r in self._due_tasks():
            if due <= day and (day - due).days <= 30 and not self._is_later(r):
                out.append({"id": handle_of(r["id"]), "kind": "task", "name": r["title"][:NAME_SHOWN],
                            "note": str(r.get("next") or "")[:NEXT_SHOWN], "done": False})
        for due, r in self._payments():
            if due <= day:
                late = (day - due).days
                out.append({"id": handle_of(r["id"]), "kind": "pay", "name": r["title"][:NAME_SHOWN], "done": False,
                            "note": f"{_thousands(r.get('amount') or 0)} TL" + (f", {late} gün geçti" if late else "")})
        plan, done = self._week()
        train, tied = plan.get(day.weekday()), ""
        if train and not train["title"].casefold().startswith(("dinlen", "rest")):
            tied = str((c.get("train") or {}).get("habit") or "").casefold()
            out.append({"id": handle_of(train["id"]), "kind": "train", "name": train["title"][:NAME_SHOWN], "done": iso in done,
                        "note": f"{train['minutes']} dakika" if train.get("minutes") else "", "fixed": iso in done})
        for r in self._records("habit"):
            if r["title"].casefold() != tied:
                out.append({"id": handle_of(r["id"]), "kind": "habit", "name": r["title"][:NAME_SHOWN], "note": "",
                            "done": day in days_in(r.get("days"))})
        ticked = self.kept.read().get("ticked") or {}
        known = {x["id"] for x in out}
        if ticked.get("date") == iso:
            out += [{"id": x["id"], "kind": x["kind"], "name": x["name"], "note": "", "done": True, "fixed": x["kind"] != "task"}
                    for x in ticked["items"] if x["id"] not in known]
        return out

    def _state_today(self) -> dict:
        return {"items": self._today_items(), "undo": self._can_undo("today")}

    def _do_today(self, action, args) -> str:
        if action == "undo":
            return self._undo("today")
        if action not in ("done", "undone", "later"):
            raise Refused(UNKNOWN)
        rows = {x["id"]: x for x in self._today_items() if not x.get("fixed")}
        item, day = rows[_choice(args, "item", rows)], self.now().date()
        kind, ref = item["kind"], item["id"]
        if item["done"] != (action == "undone"):
            raise Refused("Bu değişmiş. Yeniden bak.", 409)
        if action == "later":
            if kind != "task":
                raise Refused(UNKNOWN)
            return self._put_off("today", {"task": ref, "to": "tomorrow"}, {ref})
        if kind == "habit":
            title = next(r["title"] for r in self._records("habit") if handle_of(r["id"]) == ref)
            self._mark_habit("today" if action == "done" else "", title, day.isoformat(), action == "done")
            return ""
        with self._as_one("today"):
            if action == "undone":
                kept = self.kept.read().get("ticked") or {}
                old = next(x["old"] for x in kept["items"] if x["id"] == ref)
                self._change_record("today", "task", ref, old)
                self._keep("today", ("ticked",), {**kept, "items": [x for x in kept["items"] if x["id"] != ref]})
                return ""
            old = None
            if kind == "task":
                record = next(r for r in self._records("task") if handle_of(r["id"]) == ref)
                old = {"status": record.get("status") or "todo", "waiting": record.get("waiting")}
                self._change_record("today", "task", ref, {"status": "done", "waiting": None})
                note = ""
            elif kind == "pay":
                note = self._pay_it("today", ref)
            else:
                note = self._trained("today", day)
            if kind != "train":
                kept = self.kept.read().get("ticked") or {}
                before = kept["items"] if kept.get("date") == day.isoformat() else []
                self._keep("today", ("ticked",), {"date": day.isoformat(), "items": [
                    *before, {"id": ref, "kind": kind, "name": item["name"], "old": old}][-30:]})
        return note

    # ---------- the timer ----------
    def _timed(self) -> list[dict]:
        """What can be timed: the names in the settings, else the habits themselves."""
        names = [str(n) for n in (self.config["timer"].get("names") or [r["title"] for r in self._records("habit")])][:4]
        today = self.now().date()
        done = {r["title"].casefold(): today in days_in(r.get("days")) for r in self._records("habit")}
        return [{"id": handle_of(f"timer {n.casefold()}"), "name": n, "done": done.get(n.casefold(), False),
                 "breath": any(w in n.casefold() for w in BREATH)} for n in names]

    def _clock_running(self) -> tuple[dict, float] | None:
        found = self.kept.read().get("timer")
        if not found:
            return None
        gone = (self._exact() - dt.datetime.fromisoformat(found["at"])).total_seconds()
        return (found, gone) if 0 <= gone < TIMER_FORGOTTEN else None

    def _state_timer(self) -> dict:
        names, running, today = self._timed(), self._clock_running(), self.now().date().isoformat()
        timed = (self.kept.read().get("timed") or {}).get(today) or {}
        return {"habits": names, "minutes": list(TIMES), "today": sum(timed.values()),
                "running": {"id": handle_of(f"timer {running[0]['name'].casefold()}"), "name": running[0]["name"],
                            "minutes": running[0]["minutes"],
                            "left": max(0, round(running[0]["minutes"] * 60 - running[1]))} if running else None}

    def _do_timer(self, action, args) -> str:
        running, today = self._clock_running(), self.now().date().isoformat()
        if action == "start":
            names = {x["id"]: x["name"] for x in self._timed()}
            name = names[_choice(args, "habit", names)]
            minutes = args.get("minutes")
            if minutes not in TIMES or isinstance(minutes, bool):
                raise Refused("Bu seçenek listede yok.")
            if running:
                raise Refused("Zaten süren bir sayaç var.", 409)
            self._keep("", ("timer",), {"name": name, "minutes": minutes, "at": self._exact().isoformat()})
            return ""
        if action not in ("stop", "finish"):
            raise Refused(UNKNOWN)
        if not running:
            raise Refused("Süren bir sayaç yok.", 409)
        self._keep("", ("timer",), None)
        if action == "stop":
            return ""
        name, minutes = running[0]["name"], min(running[0]["minutes"], max(1, round(running[1] / 60)))
        with self.kept.change() as kept:
            days = kept.setdefault("timed", {})
            days.setdefault(today, {})[name] = days.get(today, {}).get(name, 0) + minutes
            for old in sorted(days)[:-60]:
                del days[old]
        return f"{name} işaretlendi." if self._mark_habit("", name, today, True) else f"{minutes} dakika yazıldı."

    # ---------- the morning ----------
    def _mornings(self) -> dict[str, dict]:
        return {str(r.get("date"))[:10]: r for r in self._records("health") if str(r.get("type") or "") == MORNING}

    def _state_morning(self) -> dict:
        today, days = self.now().date(), self._mornings()
        here = days.get(today.isoformat()) or {}
        on = str(here.get("note") or "").split(", ")

        def level(r: dict | None) -> int | None:
            return 5 - int(r["value"]) if r and r.get("value") else None
        return {"date": today.isoformat(), "level": level(here), "levels": list(LEVELS),
                "signs": [{"name": n, "stop": stop, "on": n in on} for n, stop in SIGNS.items()],
                "week": [{"date": d, "level": level(days.get(d))}
                         for d in ((today - dt.timedelta(6 - i)).isoformat() for i in range(7))],
                "undo": self._can_undo("morning")}

    def _do_morning(self, action, args) -> str:
        if action == "undo":
            return self._undo("morning")
        today, here = self.now().date().isoformat(), self._mornings().get(self.now().date().isoformat())
        on = [x for x in str((here or {}).get("note") or "").split(", ") if x]
        if action == "level":
            value = 5 - _number(args, "value", 0, 4)
            new = {"value": None if here and here.get("value") == value else value}
        elif action == "sign":
            sign = _choice(args, "value", SIGNS)
            new = {"note": ", ".join(x for x in SIGNS if (x in on) != (x == sign)) or None}
        else:
            raise Refused(UNKNOWN)
        if here:
            self._change_record("morning", "health", handle_of(here["id"]), new)
        else:
            self._add_record("morning", "health", MORNING, {"type": MORNING, "date": today, **new})
        return ""

    # ---------- the sentence of the day ----------
    def _sentences(self, day: dt.date, back: int) -> list[tuple[str, dict]]:
        """(date, row) of the journal's rows of our kind, from ``back`` days before a day up to it, newest first."""
        c = self.config["diary"]
        source, column = c["list"], c["fields"]["date"]
        self._kind(source, column)
        where = [{"property": column, "date": {"on_or_after": (day - dt.timedelta(back)).isoformat()}},
                 {"property": column, "date": {"on_or_before": day.isoformat()}}]
        if c["fields"].get("kind"):
            where.append({"property": c["fields"]["kind"], self._kind(source, c["fields"]["kind"]): {"equals": c["value"]}})
        rows = self._rows(source, c["fields"], {"and": where})
        return sorted(((str(_plain(r, column))[:10], r) for r in rows), key=lambda x: x[0], reverse=True)

    def _state_diary(self) -> dict:
        today = self.now().date()
        near = self._sentences(today, 10)
        old = [{"date": d, "text": _title(r)[:SENTENCE]} for d, r in near if d != today.isoformat()][:2]
        try:
            year = birthday_in(today.year - 1, today)
            old += [{"date": d, "label": "Geçen yıl bugün", "text": _title(r)[:SENTENCE]} for d, r in self._sentences(year, 0)[:1]]
        except NotionError:
            pass
        return {"today": next((_title(r)[:SENTENCE] for d, r in near if d == today.isoformat()), ""), "old": old,
                "undo": self._can_undo("diary")}

    def _do_diary(self, action, args) -> str:
        if action == "undo":
            return self._undo("diary")
        if action != "write":
            raise Refused(UNKNOWN)
        text = " ".join(str(args.get("text") or "").split())
        if not 1 <= len(text) <= SENTENCE:
            raise Refused(f"Cümle en çok {SENTENCE} harf olur.")
        if find_secret(text):
            raise Refused(NOT_KEPT)
        c, today = self.config["diary"], self.now().date()
        source, f = c["list"], c["fields"]
        here = next((r for d, r in self._sentences(today, 0) if d == today.isoformat()), None)
        if here:
            self._set_row("diary", source, here, {self._heading(source): text})
            return "Değişti."
        values = {self._heading(source): text, f["date"]: today, **({f["kind"]: c["value"]} if f.get("kind") else {})}
        self._remember("diary", self._create(source, text, values, c.get("template", "")))
        return "Seyir defterine yazıldı." if c.get("name") is None else f"{c['name']} yazıldı."

    # ---------- the week beside the one before ----------
    def _state_week(self) -> dict:
        c, today = self.config, self.now().date()
        first = today - dt.timedelta(6)
        before = first - dt.timedelta(7)
        this = {(first + dt.timedelta(i)).isoformat() for i in range(7)}
        last = {(before + dt.timedelta(i)).isoformat() for i in range(7)}
        rows = []

        def row(name: str, count, said) -> None:
            """``count(days)`` gives the number of a week, or None when there is nothing to say."""
            try:
                now, then = count(this), count(last)
            except (NotionError, Refused, KeyError):
                return
            if now or then:
                rows.append({"name": name, "now": _round(now or 0), "before": _round(then or 0), "text": said(now or 0),
                             "old": said(then or 0)})

        if "water" in c:
            row("Su", self._water_of(before), lambda v: f"{_thousands(v)} ml")
        if "sleep" in c:
            row("Uyku", self._sleep_of(before), lambda v: f"{int(v) // 60}:{int(v) % 60:02d}" if v else "yok")
        if "train" in c:
            done = Counter(str(r["date"])[:10] for r in self._records("workout") if r.get("done") and r.get("date"))
            row("Spor", lambda days: sum(1 for d in done if d in days), lambda v: f"{int(v)} gün")
        if "habit" in c:
            habits = [{d.isoformat() for d in days_in(r.get("days"))} for r in self._records("habit")]
            row("Alışkanlık", lambda days: sum(len(h & days) for h in habits), lambda v: f"{int(v)} / {7 * len(habits)}")
        if "game" in c:
            row("Oyun", self._play_of(before), lambda v: f"{_said(round(v, 1))} sa")
        if "budget" in c:
            spent = [(str(m.get("date") or "")[:10], abs(m["amount"])) for m in self._records("money")
                     if m.get("flow") == "expense" and m.get("amount")]
            row("Harcama", lambda days: sum(a for d, a in spent if d in days), lambda v: f"{_thousands(v)} TL")
        if "exam" in c:
            asked = self.progress.read().get("days") or {}
            row("Sınav", lambda days: sum(x.get("done", 0) for d, x in asked.items() if d in days), lambda v: f"{int(v)} soru")
        return {"from": first.isoformat(), "to": today.isoformat(), "rows": rows}

    def _do_week(self, action, args) -> str:
        raise Refused(UNKNOWN)

    def _water_of(self, since: dt.date):
        c = self.config["water"]
        f = c["fields"]
        days = {r["id"]: str(_plain(r, f["days"]["date"]))[:10]
                for r in self._rows(c["days"], f["days"], self._since(c["days"], f["days"]["date"], since))}
        drunk: Counter = Counter()
        if days:
            column = f["drinks"]["day"]
            self._kind(c["drinks"], column)
            for r in self._rows(c["drinks"], f["drinks"], {"or": [{"property": column, "relation": {"contains": i}} for i in days]}):
                for page in _plain(r, column):
                    if page in days:
                        drunk[days[page]] += _plain(r, f["drinks"]["amount"]) or 0
        return lambda week: sum(ml for d, ml in drunk.items() if d in week) / 7

    def _sleep_of(self, since: dt.date):
        c = self.config["sleep"]
        nights = {}
        for r in self._rows(c["nights"], c["fields"], self._since(c["nights"], c["fields"]["date"], since)):
            day = str(_plain(r, c["fields"]["date"]))[:10]
            if minutes := self._slept(self._times(c, r, dt.date.fromisoformat(day))):
                nights[day] = minutes

        def of(week):
            here = [m for d, m in nights.items() if d in week]
            return sum(here) / len(here) if here else None
        return of

    def _play_of(self, since: dt.date):
        c = self.config["game"]
        f = c["fields"]["sessions"]
        rows = [(str(_plain(r, f["date"]))[:10], self._played(r, f))
                for r in self._rows(c["sessions"], f, self._since(c["sessions"], f["date"], since))]
        return lambda week: sum(h for d, h in rows if d in week)

    # ---------- the debts ----------
    def _state_debt(self) -> dict:
        """Accounts below zero. What a debt was at most is remembered, so what is behind can be shown."""
        c, today = self.config["debt"], self.now().date()
        accounts = self._records("account")
        self._mine().work_out("account", accounts, today.isoformat())
        owed = {r["id"]: (r["title"], -float(r["now"])) for r in accounts if r.get("now") is not None and float(r["now"]) < 0}
        total = sum(left for _, left in owed.values())
        known = self.kept.read().get("debt") or {}
        first = {**(known.get("first") or {})}
        for key, (title, left) in owed.items():
            first[key] = max(first.get(key, 0), left, float((c.get("first") or {}).get(title) or 0))
        days = {**(known.get("total") or {}), today.isoformat(): round(total)}
        days = {d: days[d] for d in sorted(days)[-400:]}
        if (new := {"first": first, "total": days}) != known:
            with self.kept.change() as kept:
                kept["debt"] = new
        month = [v for d, v in days.items() if 20 <= (today - dt.date.fromisoformat(d)).days <= 45]
        pays = self._payments()

        def coming(title: str) -> tuple[float | None, int | None]:
            named = str((c.get("pays") or {}).get(title) or "").casefold()
            for day, r in pays:
                if str(r.get("to") or "").casefold() == title.casefold() or named and r["title"].casefold().startswith(named):
                    return _round(r.get("amount") or 0), (day - today).days
            return None, None
        debts = []
        for r in accounts:
            if r["id"] in owed or first.get(r["id"]) and float(r.get("now") or 0) >= 0:
                title, left = owed.get(r["id"], (r["title"], 0))
                amount, when = coming(title)
                debts.append({"id": handle_of(r["id"]), "name": title[:NAME_SHOWN], "left": round(left),
                              "first": round(first[r["id"]]), "next": amount, "days": when})
        return {"total": round(total), "gone": round(month[0] - total) if month else 0,
                "debts": sorted(debts, key=lambda d: (d["left"] == 0, d["left"]))}

    def _do_debt(self, action, args) -> str:
        raise Refused(UNKNOWN)


def _thousands(value: float) -> str:
    return f"{round(value):,}".replace(",", ".")

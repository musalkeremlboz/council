"""Small button panels, embedded in a Notion page, that change rows in the owner's own Notion lists.

Off until ``council notion panels on``. ``<data>/notion/panels.json`` (written by the owner) names the lists and their
columns; the code carries no column names of its own. A panel key opens these routes and nothing else: only its
SHA-256 is kept, in ``<data>/notion/panels.key``. Every date and time comes from this side, never from the browser.

See docs/notion-tuslar.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import logging
import re
import secrets
import threading
import time
from collections import OrderedDict
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from . import notion
from .items import Items, days_in, settle, tick
from .notion_api import Client, NotionError, Unsure
from .panels_library import LOOKS, Library
from .panels_look import Painter
from .panels_edit import EDITS, HABIT_NAME, HABITS_MAX, SHOWS, Edits
from .panels_home import (HOME, LOCAL, MISCONFIGURED, UNREACHABLE, Home, Refused, _choice, _number, _plain, _title,
                          _cover, _picture, _round, handle_of)
from .panels_more import MORE, More, fetch_json, why_less
from .panels_shelf import Shelf, _worked
from .panels_talk import TALK, Talk
from .store import Store, StoreError, now_local

log = logging.getLogger("council.panels")

PANELS = ("water", "sleep", "game", "book", "habit", *HOME, *MORE, *TALK, "library")
ON_SHELVES = ("book", "game", "watch", "podcast", "library")   # they show the same rows
BODY_MAX = 64_000     # a long note
PER_MINUTE = 240      # requests with the right key
WRONG_MAX = 10        # wrong keys from one address before it is shut out
WRONG_WINDOW = 900
UNDO_FOR = 600        # seconds a row made here can be taken back
FORGOTTEN = 12 * 60   # minutes; a longer running session was not stopped in time
SCHEMA_FOR = 600
SEEN_MAX = 500        # request ids remembered
SHOWN = 4             # last drinks
WEEK = 7              # days of water and sleep in an answer
NIGHTS = 60           # nights looked at to see what costs sleep
KEPT_FOR = 20         # seconds the answer of a Notion panel is given again
HABIT_GOAL = 60       # days until a habit counts as built; a missed day does not take any back
EXCUSES = 2           # days a month that do not break a habit's run
HABIT_SHOWN = 182     # days of a habit's past in an answer
REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{8,64}")
THEME = re.compile(r"[a-z][a-z0-9]{1,19}")   # the page knows which looks there are; an unknown one is shown as its first

OFF = "Paneller kapalı."
BAD_KEY = "Bu panel bağlı değil."
LOST = "Notion'dan yanıt gelmedi. Yazılmış olabilir; yeni değere bakmadan tekrar basma."


# ---------------------------------------------------------------- the key

def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def key_file(data: Path) -> Path:
    return notion.Files(data).root / "panels.key"


def window_file(data: Path) -> Path:
    """The key of the Mac's note window: it opens the panel ``note`` and nothing else, and outlives the key of the embeds."""
    return notion.Files(data).root / "panels.window.key"


def config_file(data: Path) -> Path:
    return notion.Files(data).root / "panels.json"


def theme_file(data: Path) -> Path:
    return notion.Files(data).root / "panels.theme"


def stored_hash(data: Path, file=key_file) -> str:
    try:
        return file(data).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def new_key(data: Path, file=key_file) -> str:
    """Make and keep a key; the caller puts it where it belongs and forgets it."""
    key = secrets.token_urlsafe(32)
    notion.Files(data).write(file(data), _hash(key) + "\n")
    return key


def forget_key(data: Path) -> None:
    key_file(data).unlink(missing_ok=True)


def load_config(data: Path) -> dict:
    """The owner's panels.json; {} when there is none. A damaged file raises ValueError."""
    return notion.Files._read(config_file(data))


# ---------------------------------------------------------------- small helpers

def night_of(moment: dt.datetime) -> dt.date:
    """The evening a night is dated by; a new night begins at 18:00."""
    return (moment + dt.timedelta(hours=6)).date() - dt.timedelta(days=1)


def hours_of(minutes: float) -> float:
    return round(round(minutes / 60 * 20) / 20, 2)


def _moment(value, day: dt.date | None, zone) -> dt.datetime | None:
    """A time cell: a date with a time, or "HH:MM" text which then needs the day it belongs to."""
    if not value:
        return None
    try:
        if found := re.fullmatch(r"\s*(\d{1,2})[:.](\d\d)\s*", value):
            return dt.datetime.combine(day, dt.time(int(found[1]), int(found[2])), zone) if day else None
        if len(value) <= 10:
            return None
        out = dt.datetime.fromisoformat(value)
    except ValueError:
        return None
    return out.astimezone(zone) if out.tzinfo else out.replace(tzinfo=zone)


# ---------------------------------------------------------------- the service

class Panels(Edits, More, Library, Shelf, Talk, Home):
    def __init__(self, data: Path, client=None, clock=None, monotonic=time.monotonic, store: Store | None = None,
                 outside=fetch_json, door=None, works=None):
        self.data, self.files, self._store = Path(data), notion.Files(data), store
        self._make, self._clock, self._mono = client, clock, monotonic
        self.stop = threading.Event()
        self.painter = Painter(self.data, self.look, lambda token, stop: (self._make or Client)(token, stop), self.stop)
        self.ask = lambda kinds, changed=False: False   # the service puts notion.Worker.ask here
        self._lock = threading.Lock()   # all Notion work, so one write at a time
        self._near = threading.Lock()   # writes to COUNCIL's own records: they do not wait for Notion
        self._opening = threading.Lock()
        self._here = threading.local()  # config and zone of the request this thread answers
        self._kept: dict[str, tuple] = {}
        self._memory: tuple | None = None
        self._client, self._token = None, ""
        self._schemas: dict[str, tuple[float, dict]] = {}
        self._sleeves: dict[str, tuple[float, str]] = {}   # podcast page -> its picture's address
        self._seen: OrderedDict[tuple, tuple] = OrderedDict()
        self._made: dict[str, list[tuple[str, float]]] = {}
        self._hits: list[float] = []
        self._wrong: OrderedDict[str, list[float]] = OrderedDict()
        self._counted: dict[str, tuple] = {}   # panel -> what was finished this year, and when that was asked
        self._start_more(outside)
        self._start_talk(door)
        self._start_library(works)

    @property
    def config(self) -> dict:
        return getattr(self._here, "config", {})

    @property
    def zone(self):
        return getattr(self._here, "zone", None)

    # ---------- the door ----------
    def check(self, headers, address: str, name: str = "") -> None:
        """Raises Refused unless this request may be answered. Quick: no Notion, no lock."""
        kept = [k for k in (stored_hash(self.data), name == "note" and stored_hash(self.data, window_file)) if k]
        if not kept:
            raise Refused(OFF, 404, "off")
        origin = headers.get("origin")
        if headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none") \
                or origin is not None and urlsplit(origin).netloc != headers.get("host"):
            raise Refused("Bu istek kabul edilmiyor.", 403)
        now = self._mono()
        wrong = [t for t in self._wrong.get(address, []) if now - t < WRONG_WINDOW]
        if len(wrong) >= WRONG_MAX:
            raise Refused("Çok fazla hatalı deneme. Biraz bekle.", 429, "locked")
        scheme, _, key = headers.get("authorization", "").partition(" ")
        if scheme != "Panel" or not any([hmac.compare_digest(_hash(key).encode(), k.encode()) for k in kept]):
            self._wrong[address] = [*wrong, now]
            while len(self._wrong) > 1000:
                self._wrong.popitem(last=False)
            raise Refused(BAD_KEY, 401, "key")
        self._hits = [t for t in self._hits if now - t < 60]
        if len(self._hits) >= PER_MINUTE:
            raise Refused("Çok sık basıldı. Bir dakika bekle.", 429, "slow")
        self._hits.append(now)

    @staticmethod
    def parse(content_type: str, raw: bytes) -> dict:
        if len(raw) > BODY_MAX:
            raise Refused("İstek çok büyük.", 413)
        if content_type.partition(";")[0].strip().lower() != "application/json":
            raise Refused("İstek biçimi yanlış.", 415)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            raise Refused("İstek biçimi yanlış.") from None
        if not isinstance(body, dict) or not isinstance(body.get("id"), str) or not REQUEST_ID.fullmatch(body["id"]):
            raise Refused("İstek biçimi yanlış.")
        return body

    # ---------- one request ----------
    def act(self, name: str, body: dict | None = None) -> tuple[int, dict]:
        """What ``_act`` answers, with the look the owner chose: an open page notices here that it changed elsewhere."""
        status, answer = self._look(body) if name == "theme" else self._act(name, body)
        if status == 200 and (look := self.look()):
            answer = {**answer, "theme": look}
        return status, answer

    def look(self) -> str:
        """The look of the embedded pages, "" until one was chosen."""
        try:
            name = theme_file(self.data).read_text(encoding="utf-8").strip()
        except (OSError, ValueError):
            return ""
        return name if THEME.fullmatch(name) else ""

    def follow(self) -> None:
        """Called every few seconds: what was written in the expense book goes on to the money records (ledger.py), and now and then
        the empty cells of the works are filled (panels_library.py)."""
        self.book_in()
        self._fill_soon()

    def _look(self, body: dict | None) -> tuple[int, dict]:
        """The panel "theme" needs no settings and no Notion: one word, kept beside the key."""
        if body is not None:
            name = body.get("value")
            if body.get("action") != "set" or not isinstance(name, str) or not THEME.fullmatch(name):
                return 400, {"error": "İstek biçimi yanlış."}
            try:
                self.files.write(theme_file(self.data), name + "\n")
            except OSError as e:
                log.error("the look was not kept: %s", type(e).__name__)
                return 500, {"error": "Tema kaydedilemedi."}
            self.painter.paint()   # the dividers and card pictures follow, one by one
        return 200, {"state": {"theme": self.look()}}

    def _act(self, name: str, body: dict | None) -> tuple[int, dict]:
        """The panel's state, after the body's action if there is one. A Notion panel blocks on Notion."""
        try:
            self._ahead(name, body)
            if name not in LOCAL:
                with self._lock:
                    self._open(name)
                    return (200, {"state": self._kept_state(name)}) if body is None else self._once(name, body)
            self._open(name)
            if body is None:  # a look at our own records needs no lock
                soon = self.ask(SHOWS.get(name, ()))
                return 200, {"state": self._state(name), **({"soon": True} if soon else {})}
            with self._near:
                done = self._once(name, body)
            self.ask(SHOWS.get(name, ()), True)
            return done
        except Refused as e:
            return e.status, {"error": str(e), **({"code": e.code} if e.code else {})}
        except NotionError as e:
            return self._failed(e)
        except Exception as e:  # never a trace, an id or Notion's own words to the browser
            log.error("panel %s failed: %s", name if name in PANELS else "?", type(e).__name__)
            return 500, {"error": MISCONFIGURED}

    def _kept_state(self, name: str) -> dict:
        """The state of a moment ago, unless the minute or the settings changed."""
        kept, key = self._kept.get(name), (self.now().isoformat(), json.dumps(self.config, sort_keys=True))
        if kept and self._mono() - kept[0] < KEPT_FOR and kept[1] == key:
            return kept[2]
        state = self._state(name)
        self._kept[name] = (self._mono(), key, state)
        return state

    def _failed(self, e: NotionError) -> tuple[int, dict]:
        log.warning("panel request failed at Notion: %s %s", e.status, e.code)
        if e.code in ("validation_error", "object_not_found"):
            self._schemas.clear()
            return 500, {"error": MISCONFIGURED}
        return 502, {"error": UNREACHABLE}

    def _once(self, name: str, body: dict) -> tuple[int, dict]:
        seen = (name, body["id"])
        outcome, looks = self._seen.get(seen), name == "library" and body.get("action") in LOOKS
        if outcome is None or looks:
            for other in () if looks else ON_SHELVES if name in ON_SHELVES else (name,):
                self._kept.pop(other, None)
            try:
                outcome = (True, getattr(self, f"_do_{name}")(body.get("action"), body), getattr(self._here, "extra", None))
            except Unsure:
                outcome = (False, LOST, None)
            self._seen[seen] = outcome
            while len(self._seen) > SEEN_MAX:
                self._seen.popitem(last=False)
        try:
            state = self._state(name) if name in LOCAL else self._kept[name][2] if looks and name in self._kept else self._kept_state(name)
        except (NotionError, Refused):
            state = None  # what was written stays written: the answer must still say so
        ok, note, extra = outcome
        if state is not None and extra:
            state = {**state, **extra}   # what this one press asked to see
        if not ok:
            return 502, {"error": note, "state": state}
        return 200, {"state": state, **({"note": note} if note else {})}

    def _set_up(self, name: str) -> None:
        """The settings, for this thread's request."""
        if name not in PANELS:
            raise Refused("Böyle bir panel yok.", 404)
        self._here.config = load_config(self.data)
        if name not in self.config:
            raise Refused("Bu panel ayarlanmamış.", 404, "off")
        zone = self.config.get("timezone")
        self._here.zone = ZoneInfo(zone) if zone else None

    def _open(self, name: str) -> None:
        self._set_up(name)
        if name in LOCAL:
            return
        token = self.files.token()
        if not token:
            raise Refused(OFF, 404, "off")
        if token != self._token:
            self._client, self._token = self._new_client(token), token

    def _new_client(self, token: str):
        return (self._make or Client)(token, self.stop)

    def _own_store(self) -> Store:
        with self._opening:
            if self._store is None:
                self._store = Store(self.data)
            return self._store

    def _exact(self, zone=None) -> dt.datetime:
        moment = self._clock() if self._clock else now_local()
        zone = zone or self.zone
        return moment.astimezone(zone) if zone else moment

    def now(self) -> dt.datetime:
        return self._exact().replace(second=0, microsecond=0)

    # ---------- Notion ----------
    def _schema(self, source: str) -> dict:
        kept = self._schemas.get(source)
        if not kept or self._mono() - kept[0] > SCHEMA_FOR:
            kept = (self._mono(), self._client.call("GET", f"/v1/data_sources/{source}")["properties"])
            self._schemas[source] = kept
        return kept[1]

    def _kind(self, source: str, column: str) -> str:
        found = self._schema(source).get(column)
        if not found:
            self._schemas.pop(source, None)
            raise Refused(MISCONFIGURED, 500)
        return found["type"]

    def _heading(self, source: str) -> str:
        found = next((n for n, p in self._schema(source).items() if p["type"] == "title"), None)
        if not found:
            raise Refused(MISCONFIGURED, 500)
        return found

    def _seen_with(self, source: str, fields: dict) -> dict:
        """The columns without a ``cover`` that is not (or no longer) a files column: no panel fails for a picture."""
        column = fields.get("cover")
        if column and self._schema(source).get(column, {}).get("type") != "files":
            return {name: c for name, c in fields.items() if name != "cover"}
        return fields

    def _rows(self, source: str, fields: dict, where: dict | None = None, newest: bool = False,
              limit: int = 0) -> list[dict]:
        """Rows with their title and the columns of ``fields``: Notion sends the title alone unless they are named."""
        columns = dict.fromkeys([self._heading(source), *fields.values()])
        for column in columns:
            self._kind(source, column)
        schema = self._schema(source)
        path = f"/v1/data_sources/{source}/query?" + "&".join(f"filter_properties={schema[c]['id']}" for c in columns)
        out, cursor = [], None
        while True:
            body: dict = {"page_size": min(limit or 100, 100)}
            if where:
                body["filter"] = where
            if newest:
                body["sorts"] = [{"timestamp": "created_time", "direction": "descending"}]
            if cursor:
                body["start_cursor"] = cursor
            answer = self._client.call("POST", path, body)
            out += [r for r in answer.get("results", []) if not r.get("in_trash")]
            cursor = answer.get("next_cursor")
            if limit and len(out) >= limit:
                return out[:limit]
            if not answer.get("has_more") or not cursor or len(out) >= 2000:
                return out

    def _on(self, source: str, column: str, day: dt.date) -> dict:
        self._kind(source, column)
        return {"property": column, "date": {"equals": day.isoformat()}}

    def _among(self, source: str, column: str, values: list[str]) -> dict:
        kind = self._kind(source, column)
        return {"or": [{"property": column, kind: {"equals": v}} for v in values]}

    def _cells(self, source: str, values: dict) -> dict:
        """{column: value} as a write carries it, by the column's type; None empties the cell."""
        out = {}
        for column, value in values.items():
            kind = self._kind(source, column)
            if kind in ("title", "rich_text"):
                out[column] = {kind: [{"type": "text", "text": {"content": str(value)[:2000]}}] if value else []}
            elif kind in ("select", "status"):
                out[column] = {kind: {"name": value} if value else None}
            elif kind == "multi_select":
                out[column] = {kind: [{"name": v} for v in value or []]}
            elif kind == "checkbox":
                out[column] = {kind: bool(value)}
            elif kind == "relation":
                out[column] = {kind: [{"id": v} for v in value or []]}
            elif kind == "date":
                value = value if value is None or isinstance(value, str) else value.isoformat()
                out[column] = {kind: {"start": value} if value else None}
            elif kind in ("number", "url"):
                out[column] = {kind: value or None if kind == "url" else value}
            elif kind == "files":
                out[column] = {kind: [{"type": "external", "name": "kapak.jpg", "external": {"url": value}}] if value else []}
            else:
                raise Refused(MISCONFIGURED, 500)
        return out

    def _stamp(self, source: str, column: str, moment: dt.datetime):
        return moment if self._kind(source, column) == "date" else f"{moment:%H:%M}"

    def _create(self, source: str, title: str, values: dict, template: str = "", icon: dict | None = None,
                wide: str = "", text: str = "") -> str:
        """A new row. A template brings its own title and icon; the values given here stay. ``wide`` is the picture across the
        top of the page, ``text`` what stands in it (Markdown)."""
        if not template:
            values = {self._heading(source): title, **values}
        body: dict = {"parent": {"type": "data_source_id", "data_source_id": source},
                      "properties": self._cells(source, values)}
        if wide:
            body["cover"] = {"type": "external", "external": {"url": wide}}
        if text and not template:
            body |= {"markdown": text, "markdown_version": "v2"}
        if icon and not template:
            body["icon"] = {"type": "icon", "icon": {"name": icon["name"], "color": icon["color"]}}
        if template:
            body["template"] = {"type": "default"} if template == "default" else \
                {"type": "template_id", "template_id": template}
            if self.config.get("timezone"):
                body["template"]["timezone"] = self.config["timezone"]
        return self._client.call("POST", "/v1/pages", body, repeat=False)["id"]

    def _update(self, source: str, page: str, values: dict) -> None:
        self._client.call("PATCH", f"/v1/pages/{page}", {"properties": self._cells(source, values)})

    # ---------- undo ----------
    # A step is the id of a page made here, ("write", source, page, old cells), or a change to a record (Home).
    def _remember(self, name: str, step) -> None:
        self._made.setdefault(name, []).append((step, self._mono()))

    def _fresh(self, name: str) -> list:
        return [m for m in self._made.get(name, []) if self._mono() - m[1] < UNDO_FOR]

    def _can_undo(self, name: str) -> bool:
        return bool(self._fresh(name))  # changes nothing: looks at our own records run without a lock

    def _undo(self, name: str) -> str:
        self._made[name] = self._fresh(name)
        if not self._made[name]:
            raise Refused("Geri alınacak yeni bir kayıt yok.", 409)
        self._undo_step(self._made[name][-1][0])
        self._made[name].pop()
        return "Geri alındı."

    def _undo_step(self, step) -> None:
        if isinstance(step, str):
            self._client.call("PATCH", f"/v1/pages/{step}", {"in_trash": True})
        elif step[0] == "write":
            self._update(*step[1:])
        elif step[0] == "trashed":
            self._client.call("PATCH", f"/v1/pages/{step[1]}", {"in_trash": False})
        elif step[0] == "block":
            self._client.call("PATCH", f"/v1/blocks/{step[1]}", {"in_trash": True})
        elif step[0] == "many":   # what one press did in several places
            for one in reversed(step[1]):
                self._undo_step(one)
        elif step[0] == "kept":
            self._keep("", step[1], step[2])
        elif step[0] == "ticked":
            self._mark_habit("", step[1], step[2], False)
        else:
            self._take_back(step)

    def _state(self, name: str) -> dict:
        state = getattr(self, f"_state_{name}")()
        if name in EDITS and EDITS[name][0]:
            state["edit"] = self._editable(name)
        return state

    # ---------- water ----------
    def _day(self, c: dict) -> dict | None:
        rows = self._rows(c["days"], c["fields"]["days"], self._on(c["days"], c["fields"]["days"]["date"], self.now().date()), limit=1)
        return rows[0] if rows else None

    def _since(self, source: str, column: str, day: dt.date) -> dict:
        self._kind(source, column)
        return {"property": column, "date": {"on_or_after": day.isoformat()}}

    def _state_water(self) -> dict:
        c = self.config["water"]
        f, today = c["fields"], self.now().date()
        week = [(today - dt.timedelta(WEEK - 1 - i)).isoformat() for i in range(WEEK)]
        days: dict[str, dict] = {}  # date -> its row
        for row in self._rows(c["days"], f["days"], self._since(c["days"], f["days"]["date"], today - dt.timedelta(WEEK - 1))):
            days.setdefault(str(_plain(row, f["days"]["date"]))[:10], row)
        ids = [days[d]["id"] for d in week if d in days]
        rows = []
        if ids:
            column = f["drinks"]["day"]
            self._kind(c["drinks"], column)
            rows = self._rows(c["drinks"], f["drinks"],
                              {"or": [{"property": column, "relation": {"contains": i}} for i in ids]}, newest=True)

        def of(date: str) -> list[dict]:
            row = days.get(date)
            return [r for r in rows if row["id"] in _plain(r, f["drinks"]["day"])] if row else []

        def ml(drinks: list[dict]):
            return sum(_plain(r, f["drinks"]["amount"]) or 0 for r in drinks)

        day = days.get(today.isoformat())
        drinks = of(today.isoformat())
        goal = (_plain(day, f["days"]["goal"]) if day else None) or c.get("goal")
        kinds = {v: k for k, v in c["kinds"].items()}
        last = []
        for row in drinks[:SHOWN]:
            at = _moment(_plain(row, f["drinks"]["time"]), today, self.now().tzinfo)
            last.append({"time": f"{at:%H:%M}" if at else "", "ml": _plain(row, f["drinks"]["amount"]) or 0,
                         "kind": kinds.get(_plain(row, f["drinks"]["kind"]))})
        return {"total": ml(drinks), "goal": goal, "drinks": last, "kinds": list(c["kinds"]), "amounts": self._amounts(),
                "week": [{"date": d, "ml": ml(of(d))} for d in week], "undo": self._can_undo("water")}

    def _do_water(self, action, args) -> str:
        if action == "undo":
            return self._undo("water")
        if action != "add":
            raise Refused("Bilinmeyen işlem.")
        c = self.config["water"]
        ml = _number(args, "ml", 10, 3000)
        kind = c["kinds"][_choice(args, "kind", c["kinds"])]
        f, now = c["fields"], self.now()
        day = self._day(c)
        if day:
            day_id = day["id"]
        else:
            values = {f["days"]["date"]: now.date()}
            if c.get("goal") and not c.get("template"):
                values[f["days"]["goal"]] = c["goal"]
            day_id = self._create(c["days"], now.date().isoformat(), values, c.get("template", ""))
        d = f["drinks"]
        self._remember("water", self._create(c["drinks"], kind, {
            d["amount"]: ml, d["time"]: self._stamp(c["drinks"], d["time"], now), d["kind"]: kind, d["day"]: [day_id]},
            icon=c.get("icon")))
        with self.kept.change() as kept:
            tally = kept.setdefault("amounts", {})
            tally[str(ml)] = tally.get(str(ml), 0) + 1
        return f"{ml} ml eklendi."

    # ---------- sleep ----------
    def _night(self, c: dict, day: dt.date) -> dict | None:
        rows = self._rows(c["nights"], c["fields"], self._on(c["nights"], c["fields"]["date"], day), limit=1)
        return rows[0] if rows else None

    def _times(self, c: dict, row: dict | None, day: dt.date) -> dict:
        """bed and wake of a night as moments. Text times: from 18:00 on the night's own date, before it the next."""
        out = {}
        for which in ("bed", "wake"):
            value = _plain(row, c["fields"][which]) if row else None
            at = _moment(value, day, self.now().tzinfo)
            if at and len(value) <= 5 and at.hour < 18:
                at += dt.timedelta(days=1)
            out[which] = at
        return out

    @staticmethod
    def _slept(times: dict) -> int | None:
        bed, wake = times["bed"], times["wake"]
        return int((wake - bed).total_seconds() // 60) if bed and wake and wake > bed else None

    def _state_sleep(self) -> dict:
        c = self.config["sleep"]
        f, now = c["fields"], self.now()
        night = night_of(now)
        week = [night - dt.timedelta(WEEK - 1 - i) for i in range(WEEK)]
        rows: dict[str, dict] = {}  # date -> its row
        for found in self._rows(c["nights"], f, self._since(c["nights"], f["date"], night - dt.timedelta(NIGHTS))):
            rows.setdefault(str(_plain(found, f["date"]))[:10], found)
        row = rows.get(night.isoformat())
        times = self._times(c, row, night)
        out: dict = {"night": night.isoformat()}
        for which, at in times.items():
            out[which] = f"{at:%H:%M}" if at else None
            out[f"{which}_ago"] = int((now - at).total_seconds() // 60) if at else None
        bed, wake = times["bed"], times["wake"]
        out["minutes"] = self._slept(times)
        out["quality"] = _plain(row, f["quality"]) if row else None
        out["factors"] = _plain(row, f["factors"]) if row else []
        out["options"] = {"quality": c["quality"], "factors": c["factors"]}
        out["week"] = []
        for day in week:
            past = rows.get(day.isoformat())
            out["week"].append({"date": day.isoformat(), "minutes": self._slept(self._times(c, past, day)),
                                "quality": _plain(past, f["quality"]) if past else None})
        out["next"] = None if wake else "wake" if bed or 4 <= now.hour < 15 else "bed"
        slept = [(self._slept(self._times(c, past, dt.date.fromisoformat(day))), _plain(past, f["factors"]))
                 for day, past in rows.items()]
        out["why"] = why_less([x for x in slept if x[0]], c["factors"])
        return out

    def _do_sleep(self, action, args) -> str:
        c = self.config["sleep"]
        f, now = c["fields"], self.now()
        source = c["nights"]
        night = night_of(now)
        row = self._night(c, night)

        def write(day, row, values):
            if row:
                self._update(source, row["id"], values)
            else:
                self._create(source, day.isoformat(), {f["date"]: day, **values}, c.get("template", ""))

        if action in ("bed", "wake"):
            ago = _number(args, "minutes_ago", 0, 720) if "minutes_ago" in args else None
            at = now - dt.timedelta(minutes=ago or 0)
            # a correction stays with the night that holds the time; otherwise the time says which night it is
            if not (ago is not None and row and _plain(row, f[action])) and night_of(at) != night:
                night = night_of(at)
                row = self._night(c, night)
            times = self._times(c, row, night)
            if times[action] and ago is None:
                raise Refused("Bu saat zaten yazılı. Değiştirmek için önce sil.", 409)
            if action == "wake" and times["bed"] and at <= times["bed"]:
                raise Refused("Uyanış yatıştan önce olamaz.", 409)
            if action == "bed" and times["wake"] and at >= times["wake"]:
                raise Refused("Yatış uyanıştan sonra olamaz.", 409)
            write(night, row, {f[action]: self._stamp(source, f[action], at)})
            return f"{'Yatış' if action == 'bed' else 'Uyanış'} {at:%H:%M} yazıldı."
        if action == "quality":
            write(night, row, {f["quality"]: _choice(args, "value", c["quality"])})
        elif action == "factor":
            value = _choice(args, "value", c["factors"])
            chosen = _plain(row, f["factors"]) if row else []
            write(night, row, {f["factors"]: [x for x in chosen if x != value] if value in chosen
                               else [*chosen, value]})
        elif action == "clear":
            which = _choice(args, "what", ("bed", "wake"))
            if row:
                self._update(source, row["id"], {f[which]: None})
            return "Silindi."
        else:
            raise Refused("Bilinmeyen işlem.")
        return "Kaydedildi."

    # ---------- games ----------
    def _games(self, c: dict) -> list[dict]:
        """Those of ``playing``, in its order: what is being finished before what never ends."""
        f = self._seen_with(c["games"], c["fields"]["games"])
        rows = self._rows(c["games"], f, self._among(c["games"], f["status"], c["playing"]))
        return sorted(rows, key=lambda r: c["playing"].index(_plain(r, f["status"])) if _plain(r, f["status"]) in c["playing"] else 99)

    def _running(self, c: dict) -> tuple[dict, dt.datetime] | None:
        f, source = c["fields"]["sessions"], c["sessions"]
        where = {"and": [{"property": f["start"], self._kind(source, f["start"]): {"is_not_empty": True}},
                         {"property": f["end"], self._kind(source, f["end"]): {"is_empty": True}}]}
        for row in self._rows(source, f, where, newest=True, limit=10):
            day = _plain(row, f["date"])
            start = _moment(_plain(row, f["start"]), dt.date.fromisoformat(day[:10]) if day else None,
                            self.now().tzinfo)
            if start:
                return row, start
        return None

    def _state_game(self) -> dict:
        c = self.config["game"]
        f, now = c["fields"]["sessions"], self.now()
        rows = self._games(c)
        cover = c["fields"]["games"].get("cover")
        total = c["fields"]["games"].get("total")
        games = [{"id": handle_of(g["id"]), "name": _title(g), **_cover(_picture(g, cover)),
                  **({"hours": _round(hours, 1)} if (hours := _worked(g, total)) else {})} for g in rows]
        running = self._running(c)
        names = {g["id"]: _title(g) for g in rows}
        known = next((g for g in _plain(running[0], f["game"]) if g in names), None) if running else None
        name = (names[known] if known else _title(running[0])) if running else ""
        monday = now.date() - dt.timedelta(now.weekday())
        week = self._rows(c["sessions"], f, self._since(c["sessions"], f["date"], monday))
        today = [r for r in week if str(_plain(r, f["date"]))[:10] == now.date().isoformat()]
        return {"games": games,
                "running": {"name": name, **({"id": handle_of(known)} if known else {}), "since": f"{running[1]:%H:%M}",
                            "seconds": max(0, int((now - running[1]).total_seconds()))} if running else None,
                "today": round(sum(self._played(r, f) for r in today), 2),
                "week": round(sum(self._played(r, f) for r in week), 2), "limit": self.kept.read().get("play") or None,
                **self._game_shelf(c), "undo": self._can_undo("game")}

    def _played(self, row: dict, f: dict) -> float:
        """Hours of a session: what is written, else the time between its start and its end (Notion's own buttons write
        only those two)."""
        if written := _plain(row, f["hours"]):
            return written
        day = _plain(row, f["date"])
        day = dt.date.fromisoformat(day[:10]) if day else None
        start, end = (_moment(_plain(row, f[x]), day, self.now().tzinfo) for x in ("start", "end"))
        minutes = (end - start).total_seconds() / 60 if start and end else 0
        return hours_of(minutes) if 0 < minutes <= FORGOTTEN else 0

    def _game(self, c: dict, args: dict) -> dict:
        games = {handle_of(g["id"]): g for g in self._games(c)}
        return games[_choice(args, "game", games)]

    def _do_game(self, action, args) -> str:
        if action == "undo":
            return self._undo("game")
        if action == "limit":
            hours = _number(args, "hours", 0, 80)
            self._keep("game", ("play",), hours or None)
            return f"Haftalık süre {hours} saat." if hours else "Haftalık süre kaldırıldı."
        c = self.config["game"]
        f, source, now = c["fields"]["sessions"], c["sessions"], self.now()
        if action == "start":
            game = self._game(c, args)
            if self._running(c):
                raise Refused("Zaten süren bir oyun var. Önce onu bitir.", 409)
            self._remember("game", self._create(source, _title(game), {
                f["game"]: [game["id"]], f["date"]: now.date(), f["start"]: self._stamp(source, f["start"], now)},
                c.get("template", "")))
            return "Başladı."
        if action == "stop":
            running = self._running(c)
            if not running:
                raise Refused("Süren bir oyun yok.", 409)
            row, start = running
            elapsed = int((now - start).total_seconds() // 60)
            if "minutes" in args:
                minutes = _number(args, "minutes", 5, 720)
                if minutes > elapsed:
                    raise Refused("Süre, başlangıçtan bu yana geçenden uzun olamaz.", 409)
            elif elapsed > FORGOTTEN:
                raise Refused("12 saati geçmiş; unutulmuş olmalı. Kaç dakika oynadığını yaz.", 409, "forgotten")
            else:
                minutes = max(0, elapsed)
            self._update(source, row["id"], {
                f["end"]: self._stamp(source, f["end"], start + dt.timedelta(minutes=minutes)),
                f["hours"]: hours_of(minutes)})
            return f"{minutes} dakika yazıldı."
        if action == "add":
            game = self._game(c, args)
            minutes = _number(args, "minutes", 5, 720)
            start = now - dt.timedelta(minutes=minutes)  # a session belongs to the day it began
            self._remember("game", self._create(source, _title(game), {
                f["game"]: [game["id"]], f["date"]: start.date(), f["hours"]: hours_of(minutes),
                f["start"]: self._stamp(source, f["start"], start), f["end"]: self._stamp(source, f["end"], now)},
                c.get("template", "")))
            return f"{minutes} dakika eklendi." + (" Dünün tarihine yazıldı." if start.date() != now.date() else "")
        return self._game_press(action, args)

    # ---------- books ----------
    def _books(self, c: dict) -> list[dict]:
        fields = self._seen_with(c["books"], c["fields"])
        return self._rows(c["books"], fields, self._among(c["books"], fields["status"], c["reading"]))

    def _state_book(self) -> dict:
        c = self.config["book"]
        f = c["fields"]
        rows = self._book_rows(c)
        books = [({**self._book_line(b, f), "page": _plain(b, f["page"]) or 0}, b) for b in rows if _plain(b, f["status"]) in c["reading"]]
        for b, _ in books:
            b.update(self._pace(b))   # it also counts the pages that went by, so before the days are looked at
        shelf = self._book_shelf(c, rows, books)
        return {"books": [b for b, _ in books], **shelf, "undo": self._can_undo("book")}

    def _do_book(self, action, args) -> str:
        if action == "undo":
            return self._undo("book")
        if action not in ("page", "quote"):
            return self._book_press(action, args)
        c = self.config["book"]
        f = c["fields"]
        books = {handle_of(b["id"]): b for b in self._books(c)}
        book = books[_choice(args, "book", books)]
        if action == "quote":
            self._quote(book["id"], args)
            return "Cümle kitabın sayfasına yazıldı."
        pages = int(_plain(book, f["pages"]) or 0)
        if not pages:
            raise Refused("Bu kitabın sayfa sayısı yazılı değil.", 409)
        page = _number(args, "page", 0, pages)
        self._set_row("book", c["books"], book, {f["page"]: page})
        return f"Sayfa {page} kaydedildi."

    # ---------- habits ----------
    # They are COUNCIL's own records (personal/habits.md), not rows of a Notion list: an answer does not wait for
    # Notion, and the list there follows within a minute.
    def _state_habit(self) -> dict:
        today = self.now().date()
        monday = today - dt.timedelta(today.weekday())
        habits = []
        for record in self._mine().all("habit"):
            if record.get("removed"):
                continue
            settle(record, today.isoformat())
            days, off = days_in(record.get("days")), days_in(record.get("excused"))
            habits.append({
                "id": handle_of(record["id"]), "name": record["title"], "done": today in days,
                "total": len(days), "streak": record.get("streak", 0), "best": longest(days, off),
                "week": [monday + dt.timedelta(i) in days for i in range(7)],
                "excused": [monday + dt.timedelta(i) in off for i in range(7)],
                "excuses": max(0, EXCUSES - sum((d.year, d.month) == (today.year, today.month) for d in off)),
                "days": [d.isoformat() for d in sorted(days) if (today - d).days < HABIT_SHOWN]})
        return {"today": today.isoformat(), "weekday": today.weekday(), "goal": HABIT_GOAL, "habits": habits,
                "full": len(habits) >= HABITS_MAX, "undo": self._can_undo("habit")}

    def _do_habit(self, action, args) -> str:
        items, today = self._mine(), self.now().date()
        if action == "undo":
            return self._undo("habit")
        if action in ("add", "edit", "remove"):
            return self._edit_press("habit", action, args)
        if action == "excuse":
            return self._excuse(args)
        if action != "tick" or type(args.get("done")) is not bool:
            raise Refused("Bilinmeyen işlem.")
        day = today - dt.timedelta(_number(args, "ago", 0, 6) if "ago" in args else 0)
        with items.change("habit", "panel: habit") as records:
            live = {handle_of(r["id"]): r for r in records if not r.get("removed")}
            record = live[_choice(args, "habit", live)]
            tick(record, args["done"], day.isoformat())
            items.work_out("habit", records, today.isoformat())
            name, streak = record["title"], record.get("streak", 0)
        return (f"{name}: {streak} gün üst üste." if streak > 1 else f"{name} tamam.") if args["done"] else "Geri alındı."


def longest(days: set, off: set = frozenset()) -> int:
    """The longest run of days in a row; an excused day neither breaks it nor counts."""
    best, both = 0, days | off
    for day in both:
        if day - dt.timedelta(1) not in both:
            run, at = 0, day
            while at in both:
                run, at = run + (at in days), at + dt.timedelta(1)
            best = max(best, run)
    return best


# ---------------------------------------------------------------- connecting the embeds

def clock_of(url: str) -> bool:
    """Whether an embed of the small widgets is one that shows the time: only that one asks COUNCIL for something."""
    return re.search(r"[?&]w=(saat|telefon)(?:&|$)", url.split("#")[0]) is not None


def embeds(client, root: str, address: str, clocks: str = "") -> list[tuple[str, str]]:
    """(block id, url) of every embed below a page that shows our panel address, or a clock of ours that can tell the weather."""
    found, queue, seen = [], [root], set()
    while queue:
        parent = queue.pop()
        if parent in seen:
            continue
        seen.add(parent)
        for block in client.children(parent):
            if block.get("in_trash"):
                continue
            kind = block.get("type")
            if kind == "embed":
                url = (block.get("embed") or {}).get("url", "")
                if url.split("#")[0].startswith(address) or (clocks and url.startswith(clocks) and clock_of(url)):
                    found.append((block["id"], url))
                continue
            original = ((block.get("synced_block") or {}).get("synced_from") or {}).get("block_id")
            if original:
                queue.append(original)
            elif kind == "child_page" or block.get("has_children"):
                queue.append(block["id"])
    return list(dict(found).items())

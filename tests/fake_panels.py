"""The fake Notion with what the button panels also use: filtered queries, embed blocks, templates and the trash.
The lists, their columns and every row are made up."""
import datetime as dt
import json

from council.notion_api import NotionError
from council.openbot_api import OpenBotError
from council.works import Unavailable
from fake_notion import Notion, nid

ADDRESS = "https://memory.example.com/hafiza/tus/"


def _plain(value):
    return "".join(t["plain_text"] for t in value)


def _holds(row, rule):
    if "and" in rule:
        return all(_holds(row, r) for r in rule["and"])
    if "or" in rule:
        return any(_holds(row, r) for r in rule["or"])
    cell = row["properties"][rule["property"]]
    kind = cell["type"]
    (name, want), = [(k, v) for k, v in rule.items() if k != "property"]
    assert name == kind, f"filter {name} on a {kind} column"
    (test, arg), = want.items()
    raw = cell[kind]
    if test == "equals":
        if kind == "date":
            return bool(raw) and raw["start"][:10] == arg
        return bool(raw) and raw["name"] == arg
    if test == "on_or_after":
        return bool(raw) and raw["start"][:10] >= arg
    if test == "on_or_before":
        return bool(raw) and raw["start"][:10] <= arg
    if test == "contains":
        return any(arg in (r.get("id"), r.get("name")) for r in raw or [])
    empty = not raw
    return empty if test == "is_empty" else not empty


class PanelNotion(Notion):
    def __init__(self):
        super().__init__()
        self.blocks = {}  # parent id -> blocks
        self.made = 0

    def new_source(self, **columns):
        schema = {name: {kind: {}} for name, kind in columns.items()}
        source = {"object": "data_source", "id": nid(), "properties": self._properties(schema)}
        self.sources[source["id"]] = source
        return source["id"]

    def add(self, source, **cells):
        """A row the user made, by column name."""
        page = self._page({"type": "data_source_id", "data_source_id": source}, self._empty(self.sources[source]))
        self._stamp(page)
        for name, value in cells.items():
            kind = self.sources[source]["properties"][name]["type"]
            form = {"title": lambda v: [{"plain_text": v}], "rich_text": lambda v: [{"plain_text": v}],
                    "select": lambda v: {"name": v}, "status": lambda v: {"name": v},
                    "multi_select": lambda v: [{"name": x} for x in v], "relation": lambda v: [{"id": x} for x in v],
                    "date": lambda v: {"start": v},
                    "files": lambda v: [{"type": "file", "file": {"url": x}} for x in v]}.get(kind, lambda v: v)
            page["properties"][name][kind] = form(value)
        return page

    def _stamp(self, page):
        self.made += 1
        page["created_time"] = f"{self.made:08d}"

    def live(self, source):
        return [p for p in self.pages.values() if p["parent"].get("data_source_id") == source and not p["in_trash"]]

    def cell(self, page, name):
        cell = page["properties"][name]
        raw = cell[cell["type"]]
        if cell["type"] in ("title", "rich_text"):
            return _plain(raw)
        if cell["type"] in ("select", "status"):
            return raw and raw["name"]
        if cell["type"] == "multi_select":
            return [o["name"] for o in raw or []]
        if cell["type"] == "relation":
            return [o["id"] for o in raw or []]
        if cell["type"] == "date":
            return raw and raw["start"]
        return raw

    def block(self, parent, kind, has_children=False, **content):
        made = {"object": "block", "id": nid(), "type": kind, kind: content, "has_children": has_children,
                "in_trash": False}
        self.blocks.setdefault(parent, []).append(made)
        return made

    def embed(self, parent, url):
        return self.block(parent, "embed", url=url)

    def _cell(self, prop, given, user=False):
        kind = prop["type"]
        if kind == "multi_select":
            return {"id": prop["id"], "type": kind, kind: [{"name": o["name"]} for o in given[kind]]}
        if kind == "relation":
            return {"id": prop["id"], "type": kind, kind: [{"id": o["id"]} for o in given[kind]]}
        return super()._cell(prop, given, user=True)

    def _do(self, method, path, body):
        bare, _, query = path.partition("?")
        parts = bare.split("/")[2:]
        match method, *parts:
            case "GET", "blocks", parent, "children":
                return {"results": self.blocks.get(parent, []), "has_more": False, "next_cursor": None}
            case "PATCH", "blocks", parent, "children":
                (new,), = body.values()
                return {"results": [self.block(parent, new["type"], **new[new["type"]])]}
            case "PATCH", "blocks", bid if "in_trash" in body:
                block = next(b for bs in self.blocks.values() for b in bs if b["id"] == bid)
                block["in_trash"] = body["in_trash"]
                return block
            case "PATCH", "blocks", bid:
                block = next((b for bs in self.blocks.values() for b in bs if b["id"] == bid), None)
                if block is None:
                    raise NotionError("no", "object_not_found", 404)
                (kind, given), = body.items()
                if block["type"] != kind:
                    raise NotionError("no", "validation_error", 400)
                if kind == "image":   # another picture takes the place of the whole old one
                    assert set(given) == {"external"} and given["external"]["url"].startswith("https://")
                    block["image"] = {"type": "external", **given}
                else:
                    block[kind].update(given)
                return block
            case "GET", "pages", pid, "markdown":
                return {"object": "page_markdown", "id": pid, "markdown": self.pages[pid]["markdown"], "truncated": False}
            case "PATCH", "pages", pid if "in_trash" in body:
                assert body in ({"in_trash": True}, {"in_trash": False})
                self.pages[pid]["in_trash"] = body["in_trash"]
                return self.pages[pid]
            case "POST", "pages" if "data_source_id" in body["parent"]:
                page = super()._do(method, path, body)
                self._stamp(page)
                page["icon"] = body.get("icon")
                if "template" in body and not any(c["type"] == "title" and c["title"] for c in page["properties"].values()):
                    title = next(c for c in page["properties"].values() if c["type"] == "title")
                    title["title"] = [{"plain_text": "From the template"}]
                return page
            case "POST", "data_sources", sid, "query":
                rows = [p for p in self.live(sid) if "filter" not in body or _holds(p, body["filter"])]
                if body.get("sorts"):
                    assert body["sorts"] == [{"timestamp": "created_time", "direction": "descending"}]
                    rows.sort(key=lambda p: p["created_time"], reverse=True)
                at, size = int(body.get("start_cursor") or 0), body["page_size"]
                more = at + size < len(rows)
                # a query answers with the title alone unless it names the columns it wants
                asked = [part.partition("=")[2] for part in query.split("&") if part.startswith("filter_properties=")]
                shown = [{**p, "properties": {n: c for n, c in p["properties"].items()
                                              if (c["id"] in asked if asked else c["type"] == "title")}}
                         for p in rows[at:at + size]]
                return {"results": shown, "has_more": more, "next_cursor": str(at + size) if more else None}
        return super()._do(method, path, body)


def world(notion: PanelNotion) -> tuple[dict, dict]:
    """Made-up lists for the panels: (the panels.json that names them, their data source ids)."""
    ids = {"days": notion.new_source(Name="title", Date="date", Goal="number")}
    ids["drinks"] = notion.new_source(Name="title", Amount="number", Time="date", Kind="select", Day="relation")
    ids["nights"] = notion.new_source(Name="title", Date="date", Bed="date", Wake="date", Quality="select",
                                      Factors="multi_select")
    ids["games"] = notion.new_source(Name="title", Status="status", Cover="files")
    ids["sessions"] = notion.new_source(Name="title", Game="relation", Date="date", Hours="number", Start="date",
                                        End="date")
    ids["books"] = notion.new_source(Name="title", Status="status", Page="number", Pages="number",
                                     Cover="files")
    ids["people"] = notion.new_source(Name="title", Birthday="date", Group="select")
    ids["shopping"] = notion.new_source(Name="title", Category="select", Taken="checkbox", Day="date", Count="number",
                                        Repeat="select")
    ids["shows"] = notion.new_source(Name="title", Status="status", Kind="select", Season="number", Episode="number",
                                     Seasons="rich_text", Minutes="number", Finished="date", Cover="files")
    ids["episodes"] = notion.new_source(Name="title", Status="status", Minute="number", Minutes="number",
                                        Finished="date", Podcast="relation")
    ids["podcasts"] = notion.new_source(Name="title", Cover="files")
    ids["journal"] = notion.new_source(Name="title", Date="date", Kind="select")
    ids["notes"] = notion.new_source(Name="title")
    for sid, column, names in ((ids["drinks"], "Kind", ("Water", "Tea", "Coffee")),
                               (ids["nights"], "Quality", ("Great", "Good", "Fair", "Bad")),
                               (ids["games"], "Status", ("Playing", "Shelved")),
                               (ids["books"], "Status", ("Reading", "Read")),
                               (ids["people"], "Group", ("Aile", "Arkadaş", "İş")),
                               (ids["shopping"], "Category", ("Market", "Ev")),
                               (ids["shopping"], "Repeat", ("haftalık", "aylık")),
                               (ids["shows"], "Status", ("İzliyorum", "İzledim")),
                               (ids["shows"], "Kind", ("Dizi", "Film")),
                               (ids["episodes"], "Status", ("Dinliyorum", "Dinlenecek", "Dinledim")),
                               (ids["journal"], "Kind", ("Günlük", "Rüya"))):
        prop = notion.sources[sid]["properties"][column]
        prop[prop["type"]]["options"] = [{"id": nid()[:4], "name": n} for n in names]
    config = {
        "address": ADDRESS,
        "water": {"days": ids["days"], "drinks": ids["drinks"], "goal": 2500,
                  "kinds": {"water": "Water", "tea": "Tea", "coffee": "Coffee"},
                  "fields": {"days": {"date": "Date", "goal": "Goal"},
                             "drinks": {"amount": "Amount", "time": "Time", "kind": "Kind", "day": "Day"}}},
        "sleep": {"nights": ids["nights"], "quality": ["Great", "Good", "Fair", "Bad"],
                  "factors": ["Late meal", "Screen", "Walk"],
                  "fields": {"date": "Date", "bed": "Bed", "wake": "Wake", "quality": "Quality", "factors": "Factors"}},
        "game": {"games": ids["games"], "sessions": ids["sessions"], "playing": ["Playing"],
                 "fields": {"games": {"status": "Status", "cover": "Cover"},
                            "sessions": {"game": "Game", "date": "Date", "hours": "Hours", "start": "Start",
                                         "end": "End"}}},
        "book": {"books": ids["books"], "reading": ["Reading"],
                 "fields": {"status": "Status", "page": "Page", "pages": "Pages", "cover": "Cover"}},
        "habit": {},
        "people": {"people": ids["people"], "fields": {"birthday": "Birthday", "group": "Group"}},
        "market": {"list": ids["shopping"], "value": "Market", "new": {"Category": "Market"},
                   "repeats": {"haftalık": 7, "aylık": 30}, "template": "",
                   "fields": {"list": "Category", "taken": "Taken", "day": "Day", "count": "Count",
                              "repeat": "Repeat"}},
        "watch": {"shows": ids["shows"], "watching": ["İzliyorum"], "watched": "İzledim",
                  "fields": {"status": "Status", "kind": "Kind", "season": "Season", "episode": "Episode",
                             "seasons": "Seasons", "minutes": "Minutes", "finished": "Finished", "cover": "Cover"}},
        "podcast": {"episodes": ids["episodes"], "listening": ["Dinliyorum"], "queue": ["Dinlenecek"],
                    "heard": "Dinledim", "fields": {"status": "Status", "minute": "Minute", "minutes": "Minutes",
                                                    "finished": "Finished", "podcast": "Podcast", "cover": "Cover"}},
        "diary": {"list": ids["journal"], "value": "Günlük", "fields": {"date": "Date", "kind": "Kind"}},
        "exam": {"date": "2030-03-27"}, "weather": {"lat": 1.5, "lon": 2.5},
        **{name: {} for name in ("today", "timer", "morning", "week", "debt")},
        **{name: {} for name in ("wait", "doing", "dates", "month", "budget", "pay", "train", "plans", "health",
                                 "memory")},
        "note": {"list": ids["notes"], "icon": {"name": "pencil", "color": "purple"}},
        "bring": {"agent": "Nara", "recipe": "projects/raf/tarif.md"}, "ask": {"agent": "Nara"},
        "library": {name: {"words": {}} for name in ("book", "watch", "game", "podcast")},
    }
    return config, ids


class Library:
    """What anybody could look up about a work, made up; ``down`` is the time nobody answers."""

    def __init__(self):
        self.works, self.asked, self.down = {}, [], False   # (kind, ref) -> {"facts", "episodes", "achievements", "feed"}

    def put(self, kind, ref, facts, **more):
        self.works[kind, ref] = {"facts": facts, **more}

    def _told(self, what, *about):
        self.asked.append((what, *about))
        if self.down:
            raise Unavailable("nobody answers")

    def search(self, kind, text):
        self._told("search", kind, text)
        return [{"ref": ref, "name": w["facts"]["name"], "year": w["facts"].get("year"), "by": "", "cover": w["facts"].get("cover", "")}
                for (k, ref), w in self.works.items() if k == kind and text.casefold() in w["facts"]["name"].casefold()]

    def facts(self, kind, ref):
        self._told("facts", kind, ref)
        if (kind, ref) not in self.works:
            raise ValueError("no such work")
        return dict(self.works[kind, ref]["facts"])

    def _more(self, name, ref):
        self._told(name, ref)
        return next(w.get(name, []) for (_, r), w in self.works.items() if r == ref)

    def episodes(self, ref):
        return self._more("episodes", ref)

    def achievements(self, ref):
        return self._more("achievements", ref)

    def feed(self, ref):
        return self._more("feed", ref)


class Agents:
    """OpenBot's door, made up: it takes messages for one agent and answers when it is told to."""

    def __init__(self):
        self.names, self.sent, self.answers, self.down = ["Nara"], [], {}, False

    def agents(self):
        if self.down:
            raise OpenBotError("no")
        return [{"name": n} for n in self.names]

    def send(self, agent, message, subject=""):
        if self.down:
            raise OpenBotError("no")
        self.sent.append((agent, message))
        return {"status": "working", "delivery": f"d{len(self.sent)}"}

    def reply(self, agent, delivery):
        if self.down:
            raise OpenBotError("no")
        return self.answers.get(delivery) or {"status": "working"}


def questions(each: int = 3) -> dict:
    """An exam in two made-up lessons; the right answer is always the third."""
    return {"lessons": [{"id": "a", "name": "Bulut Bilgisi", "short": "Bulut"}, {"id": "b", "name": "Taş Bilgisi", "short": "Taş"}],
            "questions": [{"lesson": lesson, "unit": 1, "topic": f"Konu {lesson}{i % 2}", "text": f"Soru {lesson}{i}?",
                           "options": ["bir", "iki", "üç", "dört", "beş"], "answer": 2, "why": "Çünkü üç."}
                          for lesson in "ab" for i in range(each)]}


def demo_rows(notion: PanelNotion, ids: dict, now: dt.datetime) -> None:
    """Made-up rows for a look in the browser."""
    today = now.date()

    def on(days: int) -> str:
        return (today + dt.timedelta(days)).isoformat()

    for back, drinks in enumerate(((330, 200, 500), (500, 500, 330, 500, 200), (300, 300, 500, 500, 500),
                                   (500, 250, 500), (500, 500, 500, 500, 600), (200, 330), (500, 500, 500, 300))):
        day = notion.add(ids["days"], Name=on(-back), Date=on(-back), Goal=2500)
        for i, ml in enumerate(drinks):
            at = now - dt.timedelta(days=back, minutes=80 * (len(drinks) - i))
            notion.add(ids["drinks"], Name=f"{ml} ml", Amount=ml, Time=at.isoformat(timespec="seconds"),
                       Kind=("Water", "Tea", "Water", "Coffee")[i % 4], Day=[day["id"]])
    qualities = [o["name"] for o in _options(notion, ids["nights"], "Quality")]
    for back, (bed, wake, quality) in enumerate(((None, None, None), ("23:40", "07:10", 1), ("00:30", "07:00", 2),
                                                 ("23:05", "07:20", 0), ("01:15", "07:45", 3),
                                                 ("23:30", "07:00", 1), ("23:50", "08:30", 0)), 0):
        if bed is None:
            continue
        night = today - dt.timedelta(back)
        went = night if bed > "12" else night + dt.timedelta(1)
        notion.add(ids["nights"], Name=night.isoformat(), Date=night.isoformat(),
                   Bed=f"{went.isoformat()}T{bed}:00{now.isoformat()[-6:]}",
                   Wake=f"{(night + dt.timedelta(1)).isoformat()}T{wake}:00{now.isoformat()[-6:]}", Quality=qualities[quality])
    for name in ("Fener Yolu", "Kağıt Liman"):
        notion.add(ids["games"], Name=name, Status="Playing")
    notion.add(ids["books"], Name="Cam Bahçe", Status="Reading", Page=84, Pages=312)
    notion.add(ids["books"], Name="Rüzgarın Haritası", Status="Reading", Page=201, Pages=240)
    for name, days, year, group in (("Ada Yıldız", 0, 1996, "Arkadaş"), ("Bora Denizci", 4, 1990, "İş"),
                                    ("Ceren Ak", 17, 1967, "Aile"), ("Doruk Tepe", 33, 1900, "Arkadaş"),
                                    ("Elif Çınar", 51, 2001, "Aile"), ("Fırat Koru", 80, 1988, "İş")):
        born = today + dt.timedelta(days)
        born = f"{year}-{born:%m-%d}" if (born.month, born.day) != (2, 29) else f"{year}-03-01"
        notion.add(ids["people"], Name=name, Birthday=born, Group=group)
    for name, count, repeat in (("Süt", 2, "haftalık"), ("Yumurta", 1, "haftalık"), ("Domates", 6, None),
                                ("Zeytinyağı", 1, "aylık"), ("Çay", 1, None), ("Bulaşık deterjanı", 1, "aylık")):
        notion.add(ids["shopping"], Name=name, Category="Market", Count=count, **({"Repeat": repeat} if repeat else {}))
    for name in ("Ekmek", "Muz"):
        notion.add(ids["shopping"], Name=name, Category="Market", Count=1, Taken=True, Day=on(0))
    for name, kind, season, episode, seasons, minutes in (
            ("Kuzey Feneri", "Dizi", 2, 4, "8,10", 48), ("Sisli Vadi", "Dizi", 1, 7, "8", 32),
            ("Son Vapur", "Film", None, None, "", 112)):
        notion.add(ids["shows"], Name=name, Status="İzliyorum", Kind=kind, Seasons=seasons, Minutes=minutes,
                   **({"Season": season, "Episode": episode} if season else {}))
    notion.add(ids["episodes"], Name="Derin Denizin Sesleri", Status="Dinliyorum", Minute=23, Minutes=54)
    notion.add(ids["episodes"], Name="Haritaların Tarihi", Status="Dinliyorum", Minute=8, Minutes=41)
    for name, minutes in (("Arıların Dili", 37), ("Eski Saatler", 62), ("Kahvenin Yolculuğu", 45)):
        notion.add(ids["episodes"], Name=name, Status="Dinlenecek", Minutes=minutes)


def _options(notion: PanelNotion, source: str, column: str) -> list[dict]:
    prop = notion.sources[source]["properties"][column]
    return prop[prop["type"]]["options"]

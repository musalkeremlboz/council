"""Everything the owner reads, watches, plays and listens to, in one place: what is open now, what comes soon, the whole
collection of each kind, and one work with all that is known about it.

The rows stay in the owner's four Notion lists (panels ``book``, ``watch``, ``game`` and ``podcast``); this only looks at them
together. What anybody could look up (episodes and their days, pages, achievements, a podcast's new episodes) is never asked
from the owner: ``works.Works`` finds it, once a day for what is alive, and only empty cells are filled. What Notion has no
column for is remembered in ``panels.works.json``; it can be deleted, it is found again.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
from concurrent.futures import ThreadPoolExecutor

from .notion_api import NotionError
from .panels_home import NAME_SHOWN, UNKNOWN, Refused, _choice, _cover, _date, _number, _picture, _plain, _title, handle_of
from .panels_shelf import _worked
from .works import KINDS, Unavailable, Works, fetch_calmly

log = logging.getLogger("council.panels")

SHELVES = ("watch", "game", "book", "podcast")
STANDS = ("now", "next", "wish", "paused", "done", "dropped")
LOOKS = ("show", "find")          # presses that change nothing
WORKS_SHOWN, SOON_SHOWN, FRESH_SHOWN = 400, 12, 10
FRESH_FOR = 21                    # days an episode of a followed podcast counts as new
FIRST_FILL, FILL_AGAIN = 90.0, 6 * 3600.0   # seconds after the start, and between two rounds
FILL_ROWS, FILL_PAUSE = 60, 1.5
FINDS = 12                        # searches a minute
ASK_EMPTY_AGAIN = 30              # days until something that was not found is looked for again
NOT_ON_A_CARD = ("about", "platforms", "isbn", "publisher", "cast", "genres")
ABOUT_MAX = 360
GONE = "Şu an bulunamadı. Biraz sonra yeniden dene."
LINKS = (("steam", r"store\.steampowered\.com/app/(\d+)"), ("tvmaze", r"tvmaze\.com/shows/(\d+)"), ("ol", r"openlibrary\.org/works/(OL\d+W)"),
         ("itunes", r"podcasts\.apple\.com/.*?id(\d+)"), ("wd", r"wikidata\.org/wiki/(Q\d+)"))


def _same(a: str, b: str) -> bool:
    a, b = ("".join(c for c in str(x or "").casefold() if c.isalnum()) for x in (a, b))
    return bool(a) and a == b


def _all(words) -> list[str]:
    return [words] if isinstance(words, str) else list(words or [])


def _in_turkish(text: str) -> str:
    """The first sentences of a description, if they are Turkish; the owner's lists hold no other language."""
    if len(re.findall(r"[ğışĞİŞ]|\b(?:ve|bir|bu|ile)\b", text)) < 3:
        return ""
    short = ""
    for sentence in re.split(r"(?<=[.!?]) (?=[A-ZÇĞİÖŞÜ])", text):
        if short and len(short) + len(sentence) > ABOUT_MAX:
            break
        short = f"{short} {sentence}".strip()
    return short if len(short) <= 2 * ABOUT_MAX else ""


def ref_in(link: str) -> str:
    """The work a link already names, so that nothing has to be guessed from a title."""
    return next((f"{kind}:{m[1]}" for kind, form in LINKS if (m := re.search(form, str(link or "")))), "")


class Library:
    """Mixed into panels.Panels, which gives it ``config``, ``now``, ``_rows``, ``kept`` and the rest."""

    def _start_library(self, works) -> None:
        from .panels_more import Kept
        self._works: Works = works or Works()
        self._calm: Works = works or Works(fetch_calmly)   # for the rounds: nobody waits for them
        self.known = Kept(self.files, "panels.works.json")
        self._met: dict[str, dict] = {}        # handle -> what is needed to look a work up without Notion
        self._finds: list[float] = []
        self._fill_at = self._mono() + FIRST_FILL

    # ---------- the four lists as one ----------
    def _shelf_of(self, panel: str) -> dict:
        """{"source", "fields", "words", ...}: the panel's own settings and what ``library`` adds to them."""
        own, more = self.config[panel], self.config["library"].get(panel) or {}
        source, fields = {"book": lambda: (own["books"], own["fields"]), "watch": lambda: (own["shows"], own["fields"]),
                          "game": lambda: (own["games"], own["fields"]["games"]),
                          "podcast": lambda: (own["podcasts"], own["show"])}[panel]()
        fields = {**fields, **(more.get("fields") or {})}
        return {**more, "source": source, "words": more.get("words") or {},
                "fields": self._seen_with(source, {n: c for n, c in fields.items() if c in self._schema(source)})}

    def _shelves(self) -> list[tuple[str, dict]]:
        return [(p, self._shelf_of(p)) for p in SHELVES if p in self.config and (p != "podcast" or self.config[p].get("podcasts"))]

    def _sort_of(self, panel: str, shelf: dict, row: dict) -> str:
        if panel != "watch":
            return panel
        return "film" if _plain(row, shelf["fields"]["kind"]) == (shelf.get("kinds") or {}).get("film", "Film") else "series"

    def _stand(self, panel: str, shelf: dict, row: dict) -> str:
        if panel == "podcast":
            return "now" if _plain(row, shelf["fields"]["follow"]) else "done"
        word = _plain(row, shelf["fields"]["status"])
        return next((stand for stand in STANDS if word in _all(shelf["words"].get(stand))), "wish")

    def _line(self, panel: str, shelf: dict, row: dict) -> dict:
        f = shelf["fields"]
        kind = self._sort_of(panel, shelf, row)
        out = {"id": handle_of(row["id"]), "kind": kind, "name": _title(row)[:NAME_SHOWN], "is": self._stand(panel, shelf, row),
               **_cover(_picture(row, f.get("cover")))}
        if stars := self._stars(row, f.get("rating")):
            out["stars"] = stars
        for name in ("by", "year", "released", "finished"):
            if f.get(name) and (value := _plain(row, f[name])):
                out[name] = value[:10] if name in ("released", "finished") else str(value)[:NAME_SHOWN] if name == "by" else int(value)
        if panel == "book":
            out |= {"page": int(_plain(row, f["page"]) or 0), "pages": int(_plain(row, f["pages"]) or 0)}
        elif panel == "watch":
            out["minutes"] = _plain(row, f["minutes"])
            if kind == "series":
                counts = self._counts(_plain(row, f["seasons"]))
                season, episode = int(_plain(row, f["season"]) or 1), int(_plain(row, f["episode"]) or 0)
                out |= {"season": season, "episode": episode, "counts": counts}
        elif panel == "game" and (hours := _worked(row, f.get("total"))):
            out["hours"] = round(hours, 1)
        return out

    @staticmethod
    def _counts(text) -> list[int]:
        words = str(text or "").split(",")
        return [int(w) for w in words] if all(re.fullmatch(r"\s*[1-9]\d{0,3}\s*", w) for w in words) else []

    def _every_row(self, all_of_it: bool = False) -> list[tuple[str, dict, dict]]:
        found = []
        for panel, shelf in self._shelves():
            fields = {n: c for n, c in shelf["fields"].items() if all_of_it or n not in NOT_ON_A_CARD}
            found += [(panel, shelf, row) for row in self._rows(shelf["source"], fields)]
        return found

    def _state_library(self, rows: list | None = None) -> dict:
        facts, today, works, soon, fresh = self.known.read(), self.now().date().isoformat(), [], [], []
        heard = None
        for panel, shelf, row in self._every_row() if rows is None else rows:
            line, known, f = self._line(panel, shelf, row), facts.get(row["id"]) or {}, shelf["fields"]
            self._met[line["id"]] = {"page": row["id"], "panel": panel, "kind": line["kind"], "name": line["name"], "year": line.get("year"),
                                     "original": _plain(row, f["original"]) if f.get("original") else "",
                                     "link": _plain(row, f["link"]) if f.get("link") else ""}
            if line["kind"] == "series" and line["is"] in ("now", "next", "wish"):
                if coming := next((e for e in known.get("episodes") or [] if e["date"] >= today), None):
                    soon.append({"id": line["id"], "date": coming["date"], "season": coming["season"], "episode": coming["number"],
                                 "called": coming["name"][:NAME_SHOWN]})
                if after := self._after(known.get("episodes") or [], line["season"], line["episode"]):
                    line["called"] = after["name"][:NAME_SHOWN]
            elif line["is"] in ("next", "wish") and (day := line.get("released") or known.get("released") or "") > today:
                soon.append({"id": line["id"], "date": day})
            elif panel == "podcast" and line["is"] == "now" and known.get("feed"):
                heard = self._heard_of() if heard is None else heard
                fresh += [{"id": line["id"], **e} for e in self._new_ones(known["feed"], heard)]
            if line["is"] == "now" and known.get("wide"):
                line["wide"] = known["wide"]
            if won := (self.kept.read().get("won") or {}).get(row["id"]):
                line["won"] = len(won)
            if known.get("achievements"):
                line["prizes"] = len(known["achievements"])
            works.append(line)
        stands = {p: [s for s in STANDS if s in s_["words"]] if p != "podcast" else ["now", "done"] for p, s_ in self._shelves()}
        return {"today": today, "stands": stands, "works": works[:WORKS_SHOWN], "soon": sorted(soon, key=lambda x: x["date"])[:SOON_SHOWN],
                "fresh": sorted(fresh, key=lambda e: e["date"], reverse=True)[:FRESH_SHOWN], "undo": self._can_undo("library")}

    @staticmethod
    def _after(episodes: list[dict], season: int, episode: int) -> dict | None:
        """The episode that comes after the last one seen."""
        return next((e for e in episodes if (e["season"], e["number"]) > (season, episode)), None)

    # ---------- a podcast's new episodes ----------
    def _heard_of(self) -> set[str]:
        """The names of all episodes that are in the owner's list already."""
        c = self.config["podcast"]
        return {_title(r).casefold() for r in self._rows(c["episodes"], {"status": c["fields"]["status"]})}

    def _new_ones(self, feed: list[dict], heard: set[str]) -> list[dict]:
        since = (self.now().date() - dt.timedelta(FRESH_FOR)).isoformat()
        return [{"episode": handle_of(e["name"] + e["date"]), "name": e["name"][:NAME_SHOWN], "date": e["date"], "minutes": e["minutes"]}
                for e in feed if e["date"] >= since and e["name"].casefold() not in heard]

    def _fresh_episodes(self) -> list[dict]:
        """For the podcast panel: what came out lately, with the podcast's picture."""
        if "library" not in self.config or not self.config["podcast"].get("podcasts"):
            return []
        shelf, facts, heard, out = self._shelf_of("podcast"), self.known.read(), None, []
        for row in self._casts(self.config["podcast"]):
            feed = (facts.get(row["id"]) or {}).get("feed")
            if feed and _plain(row, shelf["fields"]["follow"]):
                heard = self._heard_of() if heard is None else heard
                out += [{"id": handle_of(row["id"]), "cast": _title(row)[:NAME_SHOWN], **e, **_cover(_picture(row, shelf["fields"].get("cover")))}
                        for e in self._new_ones(feed, heard)]
        return sorted(out, key=lambda e: e["date"], reverse=True)[:FRESH_SHOWN]

    def _queue_episode(self, panel: str, args: dict) -> str:
        """An episode goes into the owner's list with all that is known about it."""
        c, shelf, facts = self.config["podcast"], self._shelf_of("podcast"), self.known.read()
        casts = {handle_of(r["id"]): r for r in self._casts(c)}
        cast = casts[_choice(args, "item", casts)]
        feed = {handle_of(e["name"] + e["date"]): e for e in (facts.get(cast["id"]) or {}).get("feed") or []}
        one = feed[_choice(args, "episode", feed)]
        if one["name"].casefold() in self._heard_of():
            raise Refused("Bu bölüm zaten listende.", 409)
        f, more, source = c["fields"], shelf.get("episode") or {}, c["episodes"]
        values = {self._heading(source): one["name"], f["status"]: c["queue"][0], f["minutes"]: one["minutes"],
                  more.get("released"): one["date"] or None, more.get("link"): one["link"] or None}
        if f.get("podcast") in self._schema(source) and self._kind(source, f["podcast"]) == "relation":
            values[f["podcast"]] = [cast["id"]]
        self._remember(panel, self._create(source, one["name"], {k: v for k, v in values.items() if k and v is not None},
                                           shelf.get("episode_template") or ""))
        return "Sıraya girdi."

    # ---------- what has to be asked outside ----------
    def _ahead(self, name: str, body: dict | None) -> None:
        """Asked before the lock is taken, so that the other panels do not wait for somebody else's answer."""
        self._here.extra, self._here.outside = None, None
        if name != "library" or body is None or body.get("action") not in ("show", "find", "bring"):
            return
        self._set_up(name)
        try:
            self._here.outside = {"show": self._ahead_show, "find": self._ahead_find, "bring": self._ahead_bring}[body["action"]](body)
        except (Unavailable, ValueError) as e:
            log.info("a work was not found: %s", type(e).__name__)

    def _ahead_find(self, body: dict) -> list[dict] | None:
        text, now = " ".join(str(body.get("text") or "").split()), self._mono()
        self._finds = [t for t in self._finds if now - t < 60]
        if not 2 <= len(text) <= 80 or body.get("kind") not in (None, *KINDS) or len(self._finds) >= FINDS:
            return None
        self._finds.append(now)

        def ask(kind: str) -> list[dict] | None:
            try:
                return [{"kind": kind, **x} for x in self._works.search(kind, text)[:6 if body.get("kind") else 3]]
            except (Unavailable, ValueError):
                return None
        with ThreadPoolExecutor(len(KINDS)) as all_at_once:
            answers = list(all_at_once.map(ask, [body["kind"]] if body.get("kind") else KINDS))
        return None if all(a is None for a in answers) else [x for a in answers for x in a or []]

    def _ahead_bring(self, body: dict) -> dict | None:
        kind, ref = body.get("kind"), body.get("ref")
        return self._works.facts(kind, ref) if kind in KINDS and isinstance(ref, str) else None

    def _ahead_show(self, body: dict) -> None:
        met = self._met.get(str(body.get("item")))
        old = self.known.read().get(met["page"]) or {} if met else {}
        if met and not old.get("asked") and old.get("tried") != self.now().date().isoformat():
            self._learn(met, old, "tried")   # the empty cells wait for the next round

    def _learn(self, met: dict, old: dict, as_: str = "asked", calmly: bool = False) -> dict:
        """What there is to know about a work of the lists: its facts; the rest is kept in ``panels.works.json``."""
        ask_them = self._calm if calmly else self._works
        kind, entry = met["kind"], {k: v for k, v in old.items() if k not in ("asked", "tried")}
        ref, facts = entry.get("ref") or ref_in(met["link"]), {}
        if not ref:
            for title in dict.fromkeys(x for x in (met["original"], met["name"]) if x):
                alike = [x for x in ask_them.search(kind, title) if _same(x["name"], title)
                         and (not met["year"] or not x["year"] or abs(x["year"] - met["year"]) <= 1)]
                if alike:
                    ref = alike[0]["ref"]
                    break
        if ref:
            entry["ref"] = ref
            facts = ask_them.facts(kind, ref)
            entry |= {name: facts[name] for name in ("wide", "released") if facts.get(name)}
            for name, wanted, ask in (("episodes", "series", ask_them.episodes), ("achievements", "game", ask_them.achievements),
                                      ("feed", "podcast", ask_them.feed)):
                if kind == wanted:
                    try:
                        entry[name] = ask(ref) or entry.get(name) or []
                    except (Unavailable, ValueError):   # the other facts are good without it
                        pass
        entry[as_] = self.now().date().isoformat()
        with self.known.change() as kept:
            kept[met["page"]] = entry
        return facts

    # ---------- the empty cells ----------
    def _fill_soon(self) -> None:
        """Called every few seconds; a round a few times a day looks after what is alive and what is empty."""
        if self._mono() < self._fill_at:
            return
        self._fill_at = self._mono() + FILL_AGAIN
        self.errand("works", self.fill)

    def fill(self, pause: float = FILL_PAUSE) -> int:
        """One round; answers how many rows got something. Notion is used under the lock, the others are asked outside it."""
        try:
            with self._lock:
                self._open("library")
                rows = self._every_row(True)
                self._state_library(rows)   # so that every row has been met
        except Refused:
            return 0
        today, written, asked = self.now().date(), 0, 0
        for panel, shelf, row in rows:
            met, old = self._met[handle_of(row["id"])], self.known.read().get(row["id"]) or {}
            stand, empty = self._stand(panel, shelf, row), self._empty_cells(panel, shelf, row)
            alive = met["kind"] in ("series", "podcast", "game") and stand in ("now", "next", "wish")
            last = _date(old.get("asked"))
            if last and (today - last).days < (1 if alive else ASK_EMPTY_AGAIN) or last and not alive and not empty:
                continue
            if asked >= FILL_ROWS or self.stop.wait(pause if asked else 0):
                break
            asked += 1
            try:
                facts = self._learn(met, old, calmly=True)
                if facts:
                    with self._lock:
                        written += self._write_facts(panel, shelf, row, facts, empty)
            except (Unavailable, ValueError, NotionError, Refused) as e:   # the others still get theirs
                log.info("a row was not filled: %s", type(e).__name__)
        with self.known.change() as kept:   # rows that are gone
            for page in set(kept) - {row["id"] for _, _, row in rows}:
                del kept[page]
        return written

    FACTS = ("by", "year", "released", "publisher", "genres", "platforms", "original", "isbn", "cast", "link", "pages", "minutes", "seasons",
             "season_count", "episode_count", "about")

    def _empty_cells(self, panel: str, shelf: dict, row: dict) -> list[str]:
        f = shelf["fields"]
        names = [n for n in self.FACTS if f.get(n) and f[n] in row["properties"]]
        return [n for n in names if not _plain(row, f[n])] + (["cover"] if f.get("cover") and not _picture(row, f["cover"]) else [])

    def _fact_cells(self, shelf: dict, facts: dict, names) -> dict:
        f, source, out = shelf["fields"], shelf["source"], {}
        if counts := self._counts(facts.get("seasons")):
            facts = {**facts, "season_count": len(counts), "episode_count": sum(counts)}
        for name in names:
            value, column = facts.get(name), f.get(name)
            if name == "about":
                value = _in_turkish(value or "")
            if not value or not column:
                continue
            kind = self._kind(source, column)
            if kind == "multi_select":   # only the choices the list has: a new one is the owner's to make
                has = {o["name"] for o in self._schema(source)[column][kind].get("options") or []}
                value = [v for v in value if v in has]
            elif isinstance(value, list):
                value = ", ".join(value)
            if value:
                out[column] = value
        return out

    def _write_facts(self, panel: str, shelf: dict, row: dict, facts: dict, empty: list[str]) -> int:
        cells, f = self._fact_cells(shelf, facts, empty), shelf["fields"]
        if facts.get("seasons") and f.get("seasons") and "seasons" not in empty:   # a new season is news, not the owner's word
            before = self._counts(_plain(row, f["seasons"]))
            if before and sum(self._counts(facts["seasons"])) > sum(before):
                cells |= self._fact_cells(shelf, facts, ("seasons", "season_count", "episode_count"))
        if cells:
            self._update(shelf["source"], row["id"], cells)
        return bool(cells)

    # ---------- the presses ----------
    def _row_of(self, args: dict) -> tuple[str, dict, dict]:
        """One work, with all its cells."""
        if args.get("item") not in self._met:
            self._state_library()
        met = self._met[_choice(args, "item", self._met)]
        return met["panel"], self._shelf_of(met["panel"]), self._client.call("GET", f"/v1/pages/{met['page']}")

    def _do_library(self, action, args) -> str:
        if action == "undo":
            return self._undo("library")
        if action == "find":
            return self._found(args)
        if action == "bring":
            return self._bring(args)
        if action == "queue":
            return self._queue_episode("library", args)
        if action not in ("show", "status", "rate", "seen", "won", "page"):
            raise Refused(UNKNOWN)
        panel, shelf, row = self._row_of(args)
        if action == "show":
            self._here.extra = {"open": self._opened(panel, shelf, row)}
            return ""
        f, source, name = shelf["fields"], shelf["source"], _title(row)[:NAME_SHOWN]
        if action == "rate":
            stars = _number(args, "stars", 0, 5)
            if not f.get("rating"):
                raise Refused(UNKNOWN)
            self._set_row("library", source, row, {f["rating"]: self._star_cell(source, f["rating"], stars)})
            return ""
        if action == "status":
            return self._move(panel, shelf, row, args)
        if action == "page" and panel == "book":
            pages = int(_plain(row, f["pages"]) or 0)
            self._set_row("library", source, row, {f["page"]: _number(args, "page", 0, pages or 20_000)})
            return "Sayfa kaydedildi."
        if action == "won" and panel == "game":
            prizes = {handle_of(a["name"]): a["name"] for a in (self.known.read().get(row["id"]) or {}).get("achievements") or []}
            prize = prizes[_choice(args, "prize", prizes)]
            has = list((self.kept.read().get("won") or {}).get(row["id"]) or [])
            self._keep("library", ("won", row["id"]), [x for x in has if x != prize] if prize in has else [*has, prize])
            return ""
        if action == "seen" and self._sort_of(panel, shelf, row) == "series":
            return self._saw(shelf, row, args)
        raise Refused(f"{name}: {UNKNOWN}")

    def _move(self, panel: str, shelf: dict, row: dict, args: dict) -> str:
        f, source, today = shelf["fields"], shelf["source"], self.now().date()
        if panel == "podcast":
            on = _choice(args, "to", ("now", "done")) == "now"
            self._set_row("library", source, row, {f["follow"]: on})
            return "Takipte." if on else "Takipten çıktı."
        to = _choice(args, "to", [s for s in STANDS if _all(shelf["words"].get(s))])
        word = _all(shelf["words"][to])[0]
        values = {f["status"]: word}
        if to == "now" and f.get("started") and not _plain(row, f["started"]):
            values[f["started"]] = today
        if to == "done" and f.get("finished"):
            values[f["finished"]] = today
        if to == "done" and panel == "book" and _plain(row, f["pages"]):
            values[f["page"]] = _plain(row, f["pages"])
        if to == "done" and self._sort_of(panel, shelf, row) == "series" and (counts := self._counts(_plain(row, f["seasons"]))):
            values |= {f["season"]: len(counts), f["episode"]: counts[-1]}
        if f.get("order") and to != "next" and _plain(row, f["order"]) is not None:
            values[f["order"]] = None
        self._set_row("library", source, row, values)
        return f"{_title(row)[:NAME_SHOWN]}: {word}."

    def _saw(self, shelf: dict, row: dict, args: dict) -> str:
        """Seen up to here; the last one seen, pressed again, is not seen any more."""
        f, counts = shelf["fields"], self._counts(_plain(row, shelf["fields"]["seasons"]))
        season, number = _number(args, "season", 1, 99), _number(args, "number", 1, 2000)
        if counts and (season > len(counts) or number > counts[season - 1]):
            raise Refused("Böyle bir bölüm yok.")
        was = (int(_plain(row, f["season"]) or 1), int(_plain(row, f["episode"]) or 0))
        if was == (season, number):
            season, number = (season, number - 1) if number > 1 or season == 1 else (season - 1, counts[season - 2] if counts else 0)
        values, words, today = {f["season"]: season, f["episode"]: number}, shelf["words"], self.now().date()
        if counts and (season, number) == (len(counts), counts[-1]):
            values[f["status"]] = _all(words["done"])[0]
            if f.get("finished"):
                values[f["finished"]] = today
        elif _plain(row, f["status"]) not in _all(words["now"]):
            values[f["status"]] = _all(words["now"])[0]
            if f.get("started") and not _plain(row, f["started"]):
                values[f["started"]] = today
        self._set_row("library", shelf["source"], row, values)
        return f"S{season} B{number}"

    def _opened(self, panel: str, shelf: dict, row: dict) -> dict:
        f, known = shelf["fields"], self.known.read().get(row["id"]) or {}
        out = self._line(panel, shelf, row)
        for name in ("about", "genres", "original", "publisher", "platforms", "cast", "link", "started", "average"):
            if f.get(name) and f[name] in row["properties"] and (value := _plain(row, f[name])):
                out[name] = value
        if str(out.get("link") or "https://")[:8] != "https://":
            del out["link"]
        if known.get("wide"):
            out["wide"] = known["wide"]
        if out["kind"] == "series":
            out["episodes"] = [{k: e[k] for k in ("season", "number", "name", "date")} for e in known.get("episodes") or []]
        elif panel == "game":
            won = set((self.kept.read().get("won") or {}).get(row["id"]) or [])
            out["achievements"] = [{**a, "id": handle_of(a["name"]), "won": a["name"] in won} for a in known.get("achievements") or []]
        elif panel == "podcast":
            heard = self._heard_of()
            out["feed"] = [{"id": handle_of(e["name"] + e["date"]), "name": e["name"][:NAME_SHOWN], "date": e["date"], "minutes": e["minutes"],
                            "have": e["name"].casefold() in heard} for e in known.get("feed") or []]
        return out

    def _found(self, args: dict) -> str:
        found = getattr(self._here, "outside", None)
        if found is None:
            raise Refused(GONE, 502)
        have = {(m["kind"], "".join(c for c in t.casefold() if c.isalnum())) for m in self._met.values() for t in (m["name"], m["original"]) if t}
        self._here.extra = {"found": {"text": " ".join(str(args.get("text")).split()), "works": [
            {**x, "have": (x["kind"], "".join(c for c in x["name"].casefold() if c.isalnum())) in have} for x in found]}}
        return ""

    def _bring(self, args: dict) -> str:
        """A work found outside becomes a row, with everything that is known about it."""
        facts, kind = getattr(self._here, "outside", None), _choice(args, "kind", KINDS)
        if not facts or not facts.get("name"):
            raise Refused(GONE, 502)
        panel = "watch" if kind in ("film", "series") else kind
        shelf = self._shelf_of(panel)
        self._state_library()   # what is in the lists now
        if any(m["kind"] == kind and any(_same(t, x) for t in (m["name"], m["original"]) for x in (facts["name"], facts.get("original")))
               and (not m["year"] or not facts.get("year") or m["year"] == facts["year"]) for m in self._met.values()):
            raise Refused("Bu zaten listende.", 409)
        f, source, name = shelf["fields"], shelf["source"], str(facts["name"])[:NAME_SHOWN]
        values = {self._heading(source): name, **self._fact_cells(shelf, facts, (*self.FACTS, "cover"))}
        if panel == "podcast":
            values[f["follow"]] = True
        else:
            to = _choice(args, "to", ("now", "next", "wish")) if "to" in args else "wish"
            values[f["status"]] = _all(shelf["words"].get(to) or shelf["words"]["wish"])[0]
            if to == "now" and f.get("started"):
                values[f["started"]] = self.now().date()
        if panel == "watch":
            values[f["kind"]] = (shelf.get("kinds") or {}).get(kind, "Film" if kind == "film" else "Dizi")
        template = shelf.get("template") or ""
        page = self._create(source, name, values, template.get(kind, "") if isinstance(template, dict) else template,
                            wide=facts.get("wide") or "")
        self._remember("library", page)
        with self.known.change() as kept:
            kept[page] = {"ref": args["ref"], **({"wide": facts["wide"]} if facts.get("wide") else {})}
        self._fill_at = min(self._fill_at, self._mono() + 5)   # its episodes and achievements follow at once
        return f"{name} eklendi."

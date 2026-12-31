"""What the four shelves (books, games, series and films, podcasts) do beyond the work that is open now: what waits for its turn,
what was finished, stars, a clock for reading, and how many pages went by.

All of it is off for a shelf whose settings do not name the columns and the words it needs (docs/notion-tuslar.md), so an
older ``panels.json`` keeps working. What Notion has no place for (minutes read, the goal of the year) is remembered beside
the settings.
"""
from __future__ import annotations

import datetime as dt

from .panels_home import NAME_SHOWN, UNKNOWN, Refused, _choice, _cover, _number, _picture, _plain, _title, _word, handle_of

QUEUE_SHOWN, SHELF_SHOWN, SOON_SHOWN, CASTS_SHOWN = 12, 40, 12, 12
SITTING_MAX = 240      # minutes; a longer one was forgotten, and says nothing about how fast somebody reads
ENOUGH = 10            # pages with a clock beside them before a book is told how long it still takes
RATE_FOR = 3           # days a finished work asks for its stars
DAYS_KEPT = 400


def _worked(row: dict, column: str | None):
    """The number a formula column shows, or None."""
    cell = row["properties"].get(column) or {}
    found = cell.get("formula") if cell.get("type") == "formula" else cell
    value = (found or {}).get("number")
    return value if isinstance(value, (int, float)) else None


class Shelf:
    """Mixed into panels.Panels, which gives it ``config``, ``now``, ``_rows``, ``kept`` and the rest."""

    # ---------- stars ----------
    def _stars(self, row: dict, column: str | None) -> int:
        """0 when there are none: "★★★" as a choice, or a number."""
        if not column or column not in row["properties"]:
            return 0
        value = _plain(row, column)
        return value.count("★") if isinstance(value, str) else int(value) if isinstance(value, (int, float)) else 0

    def _star_cell(self, source: str, column: str, stars: int):
        return stars or None if self._kind(source, column) == "number" else "★" * stars or None

    def _finished(self, panel: str, row: dict) -> None:
        """Asks for the stars of what has just been finished, until they are given or a few days went by."""
        self._keep(panel, ("last", panel), {"id": row["id"], "name": _title(row)[:NAME_SHOWN], "date": self.now().date().isoformat()})

    def _last(self, panel: str) -> dict:
        last = (self.kept.read().get("last") or {}).get(panel)
        if not last or (self.now().date() - dt.date.fromisoformat(last["date"])).days > RATE_FOR:
            return {}
        return {"rate": {"id": handle_of(last["id"]), "name": last["name"]}}

    def _rate(self, panel: str, source: str, column: str | None, rows: list[dict], args: dict) -> str:
        if not column:
            raise Refused(UNKNOWN)
        last = (self.kept.read().get("last") or {}).get(panel) or {}
        known = {handle_of(r["id"]): r for r in rows}
        stars, item = _number(args, "stars", 0, 5), args.get("item")
        asked = bool(last) and item == handle_of(last["id"])
        if asked:
            row = known.get(item) or self._client.call("GET", f"/v1/pages/{last['id']}")
        else:
            row = known[_choice(args, "item", known)]
        with self._as_one(panel):
            if stars or not asked:   # no stars for what was just finished: the question is put away
                self._set_row(panel, source, row, {column: self._star_cell(source, column, stars)})
            if asked:
                self._keep(panel, ("last", panel), None)
        return f"{_title(row)[:NAME_SHOWN]}: {stars} yıldız." if stars else ""

    # ---------- books ----------
    def _turned(self, kept: dict, pages: int) -> None:
        """Pages that went by today; turned back, they are taken off again."""
        days, today = kept.setdefault("read", {}), self.now().date().isoformat()
        days[today] = max(0, days.get(today, 0) + pages)
        for old in sorted(days)[:-DAYS_KEPT]:
            del days[old]

    def _waiting_books(self, c: dict, rows: list[dict]) -> list[dict]:
        """In the owner's order; without a number, the one marked as next before the others."""
        f = c["fields"]
        words, order = c.get("waiting") or [], f.get("order")
        found = [r for r in rows if _plain(r, f["status"]) in words]

        def place(r):
            at = _plain(r, order) if order else None
            return (at is None, at or 0, words.index(_plain(r, f["status"])))
        return sorted(found, key=place)

    def _book_rows(self, c: dict) -> list[dict]:
        fields = self._seen_with(c["books"], c["fields"])
        return self._rows(c["books"], fields, self._among(c["books"], fields["status"], [*c["reading"], *(c.get("waiting") or [])]))

    def _book_line(self, row: dict, f: dict) -> dict:
        return {"id": handle_of(row["id"]), "name": _title(row), "pages": _plain(row, f["pages"]) or 0,
                **({"author": _word(_plain(row, f["author"]))} if f.get("author") else {}), **_cover(_picture(row, f.get("cover")))}

    def _this_year(self, panel: str, source: str, status: str, word: str, day: str) -> int:
        """How many were finished this year, asked again when one more was."""
        today = self.now().date()
        key = (panel, today.isoformat(), len(self._made.get(panel, [])))
        if self._counted.get(panel, (None,))[0] != key:
            where = {"and": [{"property": status, self._kind(source, status): {"equals": word}},
                             {"property": day, "date": {"on_or_after": dt.date(today.year, 1, 1).isoformat()}}]}
            self._kind(source, day)
            self._counted[panel] = (key, len(self._rows(source, {"status": status}, where)))
        return self._counted[panel][1]

    def _book_shelf(self, c: dict, rows: list[dict], books: list[dict]) -> dict:
        """What is beside the open books: the queue, the year, the days, and the clock."""
        if not c.get("waiting"):
            return {}
        f, kept, today = c["fields"], self.kept.read(), self.now().date()
        queue, days = self._waiting_books(c, rows), kept.get("read") or {}
        week = [(today - dt.timedelta(6 - i)).isoformat() for i in range(7)]
        run, at = 0, today if days.get(today.isoformat()) else today - dt.timedelta(1)
        while days.get(at.isoformat()):
            run, at = run + 1, at - dt.timedelta(1)
        out = {"queue": [self._book_line(r, f) for r in queue[:QUEUE_SHOWN]], "waiting": len(queue),
               "today": days.get(today.isoformat(), 0), "streak": run, "week": [{"date": d, "pages": days.get(d, 0)} for d in week],
               "goal": kept.get("bookgoal") or None, "year": today.year, **self._last("book")}
        if c.get("read") and f.get("finished"):
            out["finished"] = self._this_year("book", c["books"], f["status"], c["read"], f["finished"])
        if sitting := self._sitting():
            out["sitting"] = {"id": handle_of(sitting[0]["id"]), "seconds": sitting[1]}
        speeds = kept.get("speed") or {}
        for b, row in books:
            one = speeds.get(row["id"]) or {}
            pages, minutes = one.get("pages", 0), one.get("minutes", 0)
            if pages < ENOUGH:   # this book says too little: as fast as the others
                pages, minutes = sum(s["pages"] for s in speeds.values()), sum(s["minutes"] for s in speeds.values())
            if pages >= ENOUGH and b["pages"]:
                b["left"] = round((b["pages"] - b["page"]) * minutes / pages)
        return out

    def _sitting(self) -> tuple[dict, int] | None:
        """The clock that runs beside a book, and its seconds."""
        found = self.kept.read().get("sitting")
        if not found:
            return None
        gone = int((self._exact() - dt.datetime.fromisoformat(found["at"])).total_seconds())
        return (found, gone) if 0 <= gone < 86400 else None

    def _book_press(self, action, args: dict) -> str:
        """The presses that came with the shelf; raises Refused for any other."""
        c = self.config["book"]
        f, source, today = c["fields"], c["books"], self.now().date()
        if action == "goal":
            goal = _number(args, "books", 0, 200)
            self._keep("book", ("bookgoal",), goal or None)
            return f"Bu yıl {goal} kitap." if goal else "Hedef kaldırıldı."
        if not c.get("waiting"):
            raise Refused(UNKNOWN)
        rows = self._book_rows(c)
        if action == "rate":
            return self._rate("book", source, f.get("rating"), rows, args)
        queue = self._waiting_books(c, rows)
        reading = [r for r in rows if _plain(r, f["status"]) in c["reading"]]
        if action in ("start", "first"):
            known = {handle_of(r["id"]): r for r in queue}
            row = known[_choice(args, "book", known)]
            if action == "start":
                self._set_row("book", source, row, {f["status"]: c["reading"][0], **({f["order"]: None} if f.get("order") else {}),
                                                    **({f["started"]: today} if f.get("started") and not _plain(row, f["started"]) else {})})
                return f"{_title(row)[:NAME_SHOWN]} başladı."
            if not f.get("order"):
                raise Refused(UNKNOWN)
            with self._as_one("book"):
                for at, r in enumerate([row, *(r for r in queue if r is not row)][:SHELF_SHOWN], 1):
                    if _plain(r, f["order"]) != at:
                        self._set_row("book", source, r, {f["order"]: at})
            return f"{_title(row)[:NAME_SHOWN]} ilk sırada."
        known = {handle_of(r["id"]): r for r in reading}
        if action == "finish":
            row = known[_choice(args, "book", known)]
            pages, page = int(_plain(row, f["pages"]) or 0), int(_plain(row, f["page"]) or 0)
            read = self.kept.read().get("read") or {}
            with self._as_one("book"):
                self._set_row("book", source, row, {f["status"]: c["read"], **({f["page"]: pages} if pages else {}),
                                                    **({f["finished"]: today} if f.get("finished") else {})})
                if pages > page:
                    self._keep("book", ("read", today.isoformat()), read.get(today.isoformat(), 0) + pages - page)
                self._finished("book", row)
            return f"{_title(row)[:NAME_SHOWN]} bitti."
        sitting = self._sitting()
        if action == "sit":
            row = known[_choice(args, "book", known)]
            if sitting:
                raise Refused("Zaten okuyorsun. Önce onu bitir.", 409)
            self._keep("book", ("sitting",), {"id": row["id"], "at": self._exact().isoformat(), "page": int(_plain(row, f["page"]) or 0)})
            return "İyi okumalar."
        if action != "rise":
            raise Refused(UNKNOWN)
        if not sitting:
            raise Refused("Süren bir okuma yok.", 409)
        row = next((r for r in reading if r["id"] == sitting[0]["id"]), None)
        minutes = max(1, round(sitting[1] / 60))
        with self._as_one("book"):
            self._keep("book", ("sitting",), None)
            if row is None:
                return "Bitti."
            pages, page = int(_plain(row, f["pages"]) or 0), int(_plain(row, f["page"]) or 0)
            if "page" in args:
                now = _number(args, "page", 0, pages or 20_000)
                if now != page:
                    self._set_row("book", source, row, {f["page"]: now})
                turned = now - sitting[0]["page"]
                if turned > 0 and minutes <= SITTING_MAX:
                    old = (self.kept.read().get("speed") or {}).get(row["id"]) or {"pages": 0, "minutes": 0}
                    self._keep("book", ("speed", row["id"]), {"pages": old["pages"] + turned, "minutes": old["minutes"] + minutes})
                if turned > 0:
                    return f"{minutes} dakikada {turned} sayfa." if minutes <= SITTING_MAX else f"{turned} sayfa yazıldı."
        return f"{minutes} dakika okudun." if minutes <= SITTING_MAX else "Süre sayılmadı, uzun kalmış."

    # ---------- games ----------
    def _game_shelf(self, c: dict) -> dict:
        """The whole collection by what became of each game, and how many there are of each."""
        words = c.get("statuses")
        if not words:
            return {}
        f = self._seen_with(c["games"], c["fields"]["games"])
        rows = self._rows(c["games"], f, self._among(c["games"], f["status"], [*words.values()]))
        names = {word: name for name, word in words.items()}
        order = [n for n in ("paused", "wish", "done", "dropped") if n in words]
        by = {n: [r for r in rows if names[_plain(r, f["status"])] == n] for n in words}
        shelf = [{"id": handle_of(r["id"]), "name": _title(r)[:NAME_SHOWN], "is": n, "stars": self._stars(r, f.get("rating")),
                  **_cover(_picture(r, f.get("cover")))} for n in order for r in by[n]]
        return {"shelf": shelf[:SHELF_SHOWN], "counts": {n: len(by[n]) for n in words}, **self._last("game")}

    def _game_press(self, action, args: dict) -> str:
        c = self.config["game"]
        words, f, source = c.get("statuses"), c["fields"]["games"], c["games"]
        if action not in ("status", "rate") or not words:
            raise Refused(UNKNOWN)
        endless = [w for w in c["playing"] if w not in words.values()]
        rows = self._rows(source, f, self._among(source, f["status"], [*words.values(), *endless]))
        if action == "rate":
            return self._rate("game", source, f.get("rating"), rows, args)
        known = {handle_of(r["id"]): r for r in rows}
        row, to, today = known[_choice(args, "game", known)], _choice(args, "to", words), self.now().date()
        values = {f["status"]: words[to]}
        if to == "playing" and f.get("started") and not _plain(row, f["started"]):
            values[f["started"]] = today
        if to == "done" and f.get("finished"):
            values[f["finished"]] = today
        with self._as_one("game"):
            self._set_row("game", source, row, values)
            if to == "done":
                self._finished("game", row)
        return f"{_title(row)[:NAME_SHOWN]}: {words[to]}."

    # ---------- series and films ----------
    def _soon(self, c: dict) -> list[dict]:
        """What waits to be watched, the one marked as next first."""
        f = self._seen_with(c["shows"], c["fields"])
        rows = self._rows(c["shows"], f, self._among(c["shows"], f["status"], c["waiting"]))
        return sorted(rows, key=lambda r: c["waiting"].index(_plain(r, f["status"])) if _plain(r, f["status"]) in c["waiting"] else 99)

    def _watch_shelf(self, c: dict) -> dict:
        if not c.get("waiting"):
            return {}
        f, soon = c["fields"], self._soon(c)
        return {"soon": [{"id": handle_of(r["id"]), "name": _title(r)[:NAME_SHOWN], "kind": _word(_plain(r, f["kind"])),
                          "minutes": _plain(r, f["minutes"]), **_cover(_picture(r, f.get("cover")))} for r in soon[:SOON_SHOWN]],
                "waiting": len(soon), "year": self.now().year,
                "finished": self._this_year("watch", c["shows"], f["status"], c["watched"], f["finished"]), **self._last("watch")}

    def _watch_press(self, action, args: dict) -> str:
        c = self.config["watch"]
        f = c["fields"]
        if action not in ("start", "rate") or not c.get("waiting"):
            raise Refused(UNKNOWN)
        rows = self._soon(c)
        if action == "rate":
            return self._rate("watch", c["shows"], f.get("rating"), rows, args)
        known = {handle_of(r["id"]): r for r in rows}
        row = known[_choice(args, "show", known)]
        self._set_row("watch", c["shows"], row, {f["status"]: c["watching"][0], **(
            {f["started"]: self.now().date()} if f.get("started") and not _plain(row, f["started"]) else {})})
        return f"{_title(row)[:NAME_SHOWN]} başladı."

    # ---------- podcasts ----------
    def _casts(self, c: dict) -> list[dict]:
        """The podcasts themselves, those the owner follows first."""
        f = self._seen_with(c["podcasts"], c["show"])
        rows = self._rows(c["podcasts"], f)
        return sorted(rows, key=lambda r: (not _plain(r, f["follow"]), -self._stars(r, f.get("rating")), _title(r).casefold()))

    def _cast_shelf(self, c: dict) -> dict:
        if not c.get("podcasts"):
            return {}
        f = c["show"]
        return {"casts": [{"id": handle_of(r["id"]), "name": _title(r)[:NAME_SHOWN], "follow": bool(_plain(r, f["follow"])),
                           "stars": self._stars(r, f.get("rating")), **_cover(_picture(r, f.get("cover")))}
                          for r in self._casts(c)[:CASTS_SHOWN]]}

    def _cast_press(self, action, args: dict) -> str:
        c = self.config["podcast"]
        if not c.get("podcasts"):
            raise Refused(UNKNOWN)
        f, source, rows = c["show"], c["podcasts"], self._casts(c)
        if action == "rate":
            return self._rate("podcast", source, f.get("rating"), rows, args)
        known = {handle_of(r["id"]): r for r in rows}
        row = known[_choice(args, "cast", known)]
        on = not _plain(row, f["follow"])
        self._set_row("podcast", source, row, {f["follow"]: on})
        return f"{_title(row)[:NAME_SHOWN]} {'takipte' if on else 'takipten çıktı'}."

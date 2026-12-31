"""Editing in a panel what it shows: a new row, a row's name and the few cells each panel has, taking a row out.

The rows are COUNCIL's own records, or for birthdays and shopping those of the owner's Notion lists. Taking one out puts
its page in Notion's trash, where it can be restored; for ten minutes the panel does that itself (undo).
"""
from __future__ import annotations

import datetime as dt

from . import notion
from .items import OPEN
from .learn import find_secret
from .notion_api import NotionError
from .panels_home import (LIST_OF, NAME_SHOWN, NOT_KEPT, Refused, _choice, _decimal, _name, _number, _title, handle_of)

TITLE = 200       # what a list holds; panels show less, and a new row is given a short name
HABITS_MAX = 12
HABIT_NAME = 40
TEXT = 300
ROWS = 100
AMOUNT = 1_000_000
# panel -> the kind of its records, or None for rows of a Notion list, and the cells that can be changed
EDITS = {"habit": ("habit", ()), "wait": ("task", ("next", "date")), "doing": ("task", ("next", "date")),
         "dates": ("task", ("date", "note")), "pay": ("money", ("amount", "date")),
         "people": (None, ("date",)), "market": (None, ("count",))}
NEEDED = {"dates": ("date",), "pay": ("amount", "date"), "people": ("date",)}   # a row without it is not in the panel
STARTS = {"wait": {"waiting": True}, "doing": {"status": "doing"}, "pay": {"flow": "payment"}}
# panel -> the kinds of records it shows, whose Notion lists are read again while somebody looks at it
SHOWS = {"habit": ("habit",), "wait": ("task",), "doing": ("task",), "dates": ("task",), "pay": ("money",),
         "budget": ("money", "budget"), "train": ("workout", "exercise", "habit"), "health": ("health",),
         "today": ("task", "money", "workout", "habit"), "timer": ("habit",), "morning": ("health",),
         "debt": ("account", "money")}


class Edits:
    """Mixed into panels.Panels beside Home."""

    # ---------- what can be changed, in full: a panel shows its names shortened ----------
    def _editable(self, panel: str) -> list[dict]:
        return [{"id": handle_of(r["id"]), "name": r["title"][:TITLE],
                 **{f: self._shown_cell(panel, r, f) for f in EDITS[panel][1]}} for r in self._own_rows(panel)[:ROWS]]

    def _own_rows(self, panel: str) -> list[dict]:
        if panel == "habit":
            return self._records("habit")
        if panel in ("wait", "doing"):
            return self._tasks(panel)
        return [r for _, r in (self._payments() if panel == "pay" else self._due_tasks())]

    @staticmethod
    def _column(panel: str, field: str) -> str:
        return "due" if field == "date" and EDITS[panel][0] == "task" else field

    def _shown_cell(self, panel: str, record: dict, field: str):
        value = record.get(self._column(panel, field))
        if field == "date":
            return str(value or "")[:10]
        return value if field == "amount" else str(value or "")[:TEXT]

    # ---------- what the browser sent ----------
    def _cells_of(self, panel: str, args: dict, new: bool) -> dict:
        """{cell: value} of those that were sent; None empties one."""
        out, needed = {}, NEEDED.get(panel, ())
        for field in EDITS[panel][1]:
            if field not in args and not (new and field in needed):
                continue
            value = args.get(field)
            if field == "amount":
                out[field] = _decimal(args, field, 0.01, AMOUNT, 2)
            elif field == "count":
                out[field] = _number(args, field, 1, 99)
            elif value in ("", None):
                if field in needed:
                    raise Refused("Tarih gerekli.")
                out[field] = None
            elif field == "date":
                try:
                    if not isinstance(value, str) or len(value) != 10:
                        raise ValueError
                    out[field] = dt.date.fromisoformat(value).isoformat()
                except ValueError:
                    raise Refused("Tarih anlaşılmadı.") from None
            else:
                text = " ".join(value.split()) if isinstance(value, str) else ""
                if not text or len(text) > TEXT or find_secret(text):
                    raise Refused("Bu yazı kaydedilemedi.")
                out[field] = text
        return out

    def _new_name(self, panel: str, args: dict, high: int = TITLE) -> str:
        name = _name(args, HABIT_NAME if panel == "habit" else high)
        if find_secret(name):
            raise Refused(NOT_KEPT)
        return name

    # ---------- the presses ----------
    def _edit_press(self, panel: str, action: str, args: dict) -> str:
        """``add``, ``edit`` or ``remove`` on COUNCIL's own records."""
        kind = EDITS[panel][0]
        if action == "add":
            name, cells = self._new_name(panel, args, NAME_SHOWN), self._cells_of(panel, args, True)
            if panel == "habit" and len(self._records("habit")) >= HABITS_MAX:
                raise Refused(f"En çok {HABITS_MAX} alışkanlık olur.", 409)
            self._no_twin(kind, name)
            self._add_record(panel, kind, name, {**STARTS.get(panel, {}), **{
                self._column(panel, f): v for f, v in cells.items() if v is not None}})
            return f"{name[:NAME_SHOWN]} eklendi."
        rows = {handle_of(r["id"]): r for r in self._own_rows(panel)}
        ref = _choice(args, "item", rows)
        if action == "remove":
            return f"{self._remove_record(panel, kind, rows[ref]['id'])[:NAME_SHOWN]} silindi."
        new = {self._column(panel, f): v for f, v in self._cells_of(panel, args, False).items()}
        if "name" in args and (name := self._new_name(panel, args)) != rows[ref]["title"]:
            self._no_twin(kind, name, rows[ref]["id"])
            new["title"] = name
        if not new:
            return ""
        return f"{self._change_record(panel, kind, ref, new)[:NAME_SHOWN]} kaydedildi."

    def _no_twin(self, kind: str, name: str, but: str = "") -> None:
        """Refuses a second open record of a name. The user's list is read about once a minute, so a page is looked at
        before it stands in the way: one they have just put in the trash is marked as removed here."""
        if kind not in ("habit", "task"):
            return
        for r in self._records(kind):
            if r["id"] == but or r["title"].casefold() != name.casefold() \
                    or kind == "task" and r.get("status", "todo") not in OPEN:
                continue
            if not self._thrown_away(kind, r["id"]):
                raise Refused("Bu alışkanlık zaten var." if kind == "habit" else "Bu görev zaten açık.", 409)

    def _page_of(self, kind: str, key: str) -> str:
        pages = self.files.state().get("lists", {}).get(LIST_OF[kind], {}).get("pages", {})
        return (pages.get(key) or {}).get("page") or ""

    def _thrown_away(self, kind: str, key: str) -> bool:
        page, token = self._page_of(kind, key), self.files.token()
        if not page or not token:
            return False
        try:
            gone = self._new_client(token).call("GET", f"/v1/pages/{page}").get("in_trash") is True
        except NotionError as e:
            gone = e.code == "object_not_found"
        if gone:
            self._mark_removed("list", kind, key)
        return gone

    def _mark_removed(self, panel: str, kind: str, key: str) -> tuple[str, dict]:
        """The title of the record, and the fields as they were."""
        items, today = self._mine(), self.now().date().isoformat()
        with items.change(kind, f"panel: {panel}") as records:
            record = next(r for r in records if r["id"] == key)
            old = {"removed": None}
            if kind == "task" and record.get("status") != "done":
                old["status"], record["status"] = record.get("status"), "cancelled"
            record["removed"] = today
            items.work_out(kind, records, today)
        return record["title"], old

    def _remove_record(self, panel: str, kind: str, key: str) -> str:
        with notion.HANDS:   # a round that has read the list with this row in it would bring the record back
            page = self._trash_record(kind, key)
            title, old = self._mark_removed(panel, kind, key)
        self._remember(panel, ("removed", kind, key, old, page))
        return title

    # ---------- rows of a Notion list ----------
    def _edit_row(self, panel: str, source: str, rows: list[dict], action: str, args: dict, columns: dict) -> str:
        """``edit`` or ``remove`` on one of ``rows``; ``columns`` says which column holds which cell."""
        known = {handle_of(r["id"]): r for r in rows}
        row = known[_choice(args, "item", known)]
        name = _title(row)
        if action == "remove":
            self._client.call("PATCH", f"/v1/pages/{row['id']}", {"in_trash": True})
            self._remember(panel, ("trashed", row["id"]))
            return f"{name[:NAME_SHOWN]} silindi."
        new = {columns[f]: v for f, v in self._cells_of(panel, args, False).items()}
        if "name" in args and (named := self._new_name(panel, args)) != name:
            new[self._heading(source)] = name = named
        if not new:
            return ""
        self._set_row(panel, source, row, new)
        return f"{name[:NAME_SHOWN]} kaydedildi."

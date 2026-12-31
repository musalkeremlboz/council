"""A Notion in memory, strict where the documentation is (version 2026-12-01): ids for columns and options, only the
title in a query unless columns are asked for, no new status options from a page write, no commas in options, and
search-and-replace that must hit exactly one place."""
import copy
import json
import re
import urllib.parse
import uuid

from council.notion_api import Client


def nid():
    return str(uuid.uuid4())


def own_words(text):
    """Notion gives a page's text back in its own spelling (seen 2026-12-25)."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text).replace("```python", "```py")


def error(status, code):
    return status, {}, {"object": "error", "status": status, "code": code, "message": "secret-echo"}


class Notion:
    def __init__(self):
        self.pages, self.databases, self.sources, self.log = {}, {}, {}, []
        self.faults = []  # callables (method, path, body) -> None, "lost" (done, the answer is lost) or an answer
        self.root = self._page({"type": "workspace"}, {"title": self._title("COUNCIL")})["id"]
        self.closed = False  # the user took the access back

    @staticmethod
    def _title(text):
        return {"id": "title", "type": "title", "title": [{"plain_text": text}] if text else []}

    def _page(self, parent, props, body=""):
        parent = {"type": next(iter(parent)), **parent} if "type" not in parent else parent  # Notion's answers name it
        page = {"object": "page", "id": nid(), "parent": parent, "properties": props, "in_trash": False,
                "is_archived": False, "is_locked": False, "url": "https://app.notion.com/p/x", "markdown": body}
        self.pages[page["id"]] = page
        return page

    # ---------- what a test, as the user, does ----------
    def source(self, title):
        db = next(d for d in self.databases.values() if d["title"] == title)
        return self.sources[db["source"]]

    def rows(self, title):
        source = self.source(title)["id"]
        return [p for p in self.pages.values() if p["parent"].get("data_source_id") == source and not p["in_trash"]]

    def row(self, title, name):
        return next(p for p in self.rows(title) if self.value(p, "title") == name)

    def value(self, page, column):
        cell = next(c for n, c in page["properties"].items() if n == column or c["id"] == column)
        raw = cell[cell["type"]]
        if cell["type"] in ("title", "rich_text"):
            return "".join(t["plain_text"] for t in raw)
        if cell["type"] in ("select", "status"):
            return raw["name"] if raw else None
        if cell["type"] == "date":
            return raw["start"] if raw else None
        return raw

    def type(self, page, **cells):
        """The user fills cells by the column's name (underscores are spaces)."""
        source = self.sources[page["parent"]["data_source_id"]]
        for column, value in cells.items():
            name = next(n for n, p in source["properties"].items() if n == column.replace("_", " ") or p["id"] == column)
            kind = source["properties"][name]["type"]
            form = {"title": lambda v: [{"text": {"content": v}}] if v else [],
                    "rich_text": lambda v: [{"text": {"content": v}}] if v else [],
                    "select": lambda v: {"name": v} if v else None, "status": lambda v: {"name": v} if v else None,
                    "date": lambda v: {"start": v} if v else None}.get(kind, lambda v: v)
            page["properties"][name] = self._cell(source["properties"][name], {kind: form(value)}, user=True)

    def new_row(self, title, **cells):
        source = self.source(title)
        page = self._page({"type": "data_source_id", "data_source_id": source["id"]}, self._empty(source))
        self.type(page, **cells)
        return page

    def rename_column(self, title, old, new):
        props = self.source(title)["properties"]
        props[new] = {**props.pop(old), "name": new}
        for p in self.rows(title):
            p["properties"][new] = p["properties"].pop(old)

    def drop_column(self, title, name):
        del self.source(title)["properties"][name]
        for p in self.rows(title):
            del p["properties"][name]

    def rename_option(self, title, column, old, new):
        kind = self.source(title)["properties"][column]["type"]
        for o in self.source(title)["properties"][column][kind]["options"]:
            if o["name"] == old:
                o["name"] = new
        for p in self.rows(title):
            if (v := p["properties"][column][kind]) and v["name"] == old:
                v["name"] = new

    # ---------- the API ----------
    def _empty(self, source):
        blank = {"title": [], "rich_text": [], "checkbox": False}
        return {n: {"id": p["id"], "type": p["type"], p["type"]: copy.copy(blank.get(p["type"]))}
                for n, p in source["properties"].items()}

    def _cell(self, prop, given, user=False):
        kind = prop["type"]
        if kind not in given:
            raise ValueError("type")
        raw = given[kind]
        if kind in ("title", "rich_text"):
            if len(raw) > 100 or any(len(t["text"]["content"]) > 2000 for t in raw):
                raise ValueError("long")
            raw = [{"plain_text": t["text"]["content"]} for t in raw]
        elif kind in ("select", "status") and raw:
            options = prop[kind]["options"]
            found = next((o for o in options if o["id"] == raw.get("id") or o["name"] == raw.get("name")), None)
            if not found:
                if "name" not in raw or "," in raw["name"] or (kind == "status" and not user):
                    raise ValueError("option")
                found = {"id": nid()[:4], "name": raw["name"]}
                options.append(found)
            raw = dict(found)
        elif kind == "number" and raw is not None and not isinstance(raw, (int, float)):
            raise ValueError("number")
        elif kind == "checkbox" and not isinstance(raw, bool):
            raise ValueError("checkbox")
        return {"id": prop["id"], "type": kind, kind: raw}

    def _set(self, page, given):
        source = self.sources.get(page["parent"].get("data_source_id"))
        for key, cell in given.items():
            if source is None:
                assert key == "title"
                page["properties"]["title"] = self._title(cell["title"][0]["text"]["content"])
                continue
            name = next((n for n, p in source["properties"].items() if key in (n, p["id"])), None)
            if name is None:
                raise ValueError("column")
            page["properties"][name] = self._cell(source["properties"][name], cell)

    def _properties(self, schema):
        out = {}
        for name, form in schema.items():
            (kind, config), = form.items()
            config = copy.deepcopy(config)
            for o in config.get("options", []):
                assert "," not in o["name"]
                o["id"] = nid()[:4]
            out[name] = {"id": "title" if kind == "title" else f"%3A{nid()[:4]}", "name": name, "type": kind, kind: config}
        return out

    def handle(self, method, path, body):
        self.log.append((method, path, body))
        lost = False
        for fault in self.faults:
            if (got := fault(method, path, body)) == "lost":
                lost = True
            elif got:
                return got
        if self.closed:
            return error(404, "object_not_found")
        try:
            answer = self._do(method, path, body)
        except (ValueError, KeyError) as e:
            return error(400, "validation_error") if isinstance(e, ValueError) else error(404, "object_not_found")
        if lost:
            raise ConnectionResetError
        return 200, {}, json.loads(json.dumps(answer))

    def _do(self, method, path, body):
        path, _, query = path.partition("?")
        parts = path.split("/")[2:]
        assert "in_trash" not in (body or {}) and "is_archived" not in (body or {}), "the mirror must never delete"
        assert "allow_deleting_content" not in json.dumps(body or {})
        match method, *parts:
            case "GET", "users", "me":
                return {"object": "user", "id": nid(), "type": "bot", "bot": {"workspace_name": "Test"}}
            case "POST", "search":
                return {"results": [p for p in self.pages.values() if not p["in_trash"]], "has_more": False}
            case "GET", "blocks", pid, "children":
                self.pages[pid]
                out = [{"id": p["id"], "type": "child_page", "child_page": {"title": self.value(p, "title")},
                        "in_trash": p["in_trash"]} for p in self.pages.values() if p["parent"].get("page_id") == pid]
                out += [{"id": d["id"], "type": "child_database", "child_database": {"title": d["title"]},
                         "in_trash": d["in_trash"]} for d in self.databases.values() if d["page"] == pid]
                return {"results": out, "has_more": False, "next_cursor": None}
            case "POST", "pages":
                parent = body["parent"]
                if "data_source_id" in parent:
                    page = self._page(parent, self._empty(self.sources[parent["data_source_id"]]), own_words(body.get("markdown", "")))
                else:
                    self.pages[parent["page_id"]]
                    page = self._page(parent, {})
                try:
                    self._set(page, body["properties"])
                except ValueError:
                    del self.pages[page["id"]]
                    raise
                return page
            case "GET", "pages", pid:
                return self.pages[pid]
            case "PATCH", "pages", pid:
                page = self.pages[pid]
                if page["in_trash"]:
                    raise ValueError("in the trash")
                self._set(page, body.get("properties", {}))
                page["is_locked"] = body.get("is_locked", page["is_locked"])
                return page
            case "PATCH", "pages", pid, "markdown":
                page, text = self.pages[pid], self.pages[pid]["markdown"]
                if page["in_trash"]:
                    raise ValueError("in the trash")
                warnings = []
                if body["type"] == "replace_content":
                    text = body["replace_content"]["new_str"]
                else:
                    for step in body["update_content"]["content_updates"]:
                        if text.count(step["old_str"]) != 1:
                            warnings.append({"code": "no_match", "message": ""})
                        else:
                            text = text.replace(step["old_str"], step["new_str"])
                    if len(warnings) == len(body["update_content"]["content_updates"]):
                        raise ValueError("no match")
                page["markdown"] = own_words(text)
                return {"object": "page_markdown", "markdown": text, **({"warnings": warnings} if warnings else {})}
            case "POST", "databases":
                self.pages[body["parent"]["page_id"]]
                source = {"object": "data_source", "id": nid(),
                          "properties": self._properties(body["initial_data_source"]["properties"])}
                self.sources[source["id"]] = source
                db = {"object": "database", "id": nid(), "title": body["title"][0]["text"]["content"],
                      "page": body["parent"]["page_id"], "source": source["id"], "in_trash": False}
                self.databases[db["id"]] = db
                return {"object": "database", "id": db["id"]}
            case "GET", "databases", did:
                db = self.databases[did]
                return {"object": "database", "id": did, "in_trash": db["in_trash"],
                        "parent": {"type": "page_id", "page_id": db["page"]}, "data_sources": [{"id": self.databases[did]["source"], "name": ""}]}
            case "GET", "data_sources", sid:
                return self.sources[sid]
            case "PATCH", "data_sources", sid:
                self.sources[sid]["properties"].update(self._properties(body["properties"]))
                for p in self.pages.values():  # rows already there show the new column, empty
                    if p["parent"].get("data_source_id") == sid:
                        p["properties"] = {**self._empty(self.sources[sid]), **p["properties"]}
                return self.sources[sid]
            case "POST", "data_sources", sid, "query":
                source = self.sources[sid]
                asked = [urllib.parse.unquote(q.split("=")[1]) for q in query.split("&") if q]
                ids = {urllib.parse.unquote(p["id"]) for p in source["properties"].values()} | set(source["properties"])
                if set(asked) - ids:
                    raise ValueError("unknown column")
                rows = [p for p in self.pages.values() if p["parent"].get("data_source_id") == sid and not p["in_trash"]]
                at = int(body.get("start_cursor") or 0)
                size = min(body["page_size"], 100)
                out = [{**p, "properties": {n: c for n, c in p["properties"].items()
                                            if urllib.parse.unquote(c["id"]) in asked or n in asked or c["type"] == "title"}}
                       for p in rows[at:at + size]]
                more = at + size < len(rows)
                return {"object": "list", "results": out, "has_more": more, "next_cursor": str(at + size) if more else None,
                        "request_status": {"type": "complete"}}
        raise AssertionError(f"not in the fake: {method} {path}")

    def client(self, token="k", stop=None):
        notion = self

        class Direct(Client):
            def _once(self, method, path, data):
                if self.stop.is_set():
                    self._pause(0)
                return notion.handle(method, path, json.loads(data) if data else None)

            def _pause(self, seconds):
                super()._pause(0)

        return Direct(token, stop)

    def wrote(self, since=0):
        """Requests that change something, from a point in the log on."""
        return [(m, p, b) for m, p, b in self.log[since:]
                if m != "GET" and not re.search(r"/(query|search)$", p.split("?")[0])]

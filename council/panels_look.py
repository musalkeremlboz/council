"""Pictures in the owner's Notion pages that follow the look of the button panels: the dividers between the parts of a page and
the pictures on cards. Notion has no frame as low as a divider, so these stay pictures and are changed there, one by one, after
the owner chooses another look.

``panels.json`` names them under ``pictures`` (docs/notion-tuslar.md). Nothing else is touched. The files lie next to the panel
page under a path that does not change, ``<address>/<look>/<name>.svg``. Notion keeps its own copy of a picture by its address:
after a picture was drawn anew, a higher ``version`` there gives it a new address (``?v=2``).
"""
from __future__ import annotations

import logging
import re
import threading
from pathlib import Path

from . import notion
from .notion_api import Client, NotionError, Stopped

log = logging.getLogger("council.panels")

NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
NOTION_ID = re.compile(r"[0-9a-f-]{32,36}")
ROWS = 60        # the newest cards of a list; older ones keep the picture they have
GIVE_UP = 5      # failures in a row: Notion is not there


class Painter:
    def __init__(self, data: Path, look, make=None, stop: threading.Event | None = None):
        """``look`` answers with the name of the look; ``make`` makes a Notion client of (token, stop)."""
        self.files, self.look, self._make = notion.Files(data), look, make
        self.stop = stop or threading.Event()
        self._one = threading.Lock()
        self._again = False

    @property
    def _mark(self) -> Path:
        return self.files.root / "panels.painted"

    def painted(self) -> str:
        """The look the pictures have, "" when that is not known."""
        try:
            return self._mark.read_text(encoding="utf-8").strip()
        except (OSError, ValueError):
            return ""

    def config(self) -> dict:
        try:
            found = self.files._read(self.files.root / "panels.json").get("pictures")
        except (OSError, ValueError):
            return {}
        address = found.get("address") if isinstance(found, dict) else None
        return found if isinstance(address, str) and address.startswith("https://") else {}

    def paint(self) -> threading.Thread | None:
        """Sees to it that the pictures get the present look. Returns at once."""
        if not self.look() or self.look() == self.painted() or not self.config():
            return None
        if not self._one.acquire(blocking=False):
            self._again = True   # the one at work looks again before it ends
            return None
        thread = threading.Thread(target=self._work, name="council-pictures", daemon=True)
        thread.start()
        return thread

    def _work(self) -> None:
        try:
            while True:
                self._again = False
                self.run()
                if not self._again or self.stop.is_set():
                    return
        except Exception as e:   # never the end of the service, and never Notion's own words in the log
            log.error("the pictures were not changed: %s", type(e).__name__)
        finally:
            self._one.release()
            if self._again and not self.stop.is_set():
                self.paint()

    def run(self) -> tuple[int, list[str]]:
        """Changes every picture; (how many, the names of those that could not be). Begins again when the look changes meanwhile."""
        while True:
            look, config, token = self.look(), self.config(), self.files.token()
            if not look or not config or not token:
                return 0, []
            client = (self._make or Client)(token, self.stop)
            done, failed, row = 0, [], 0
            for name, request in self._jobs(client, config, look, failed):
                if self.look() != look:
                    break
                try:
                    client.call(*request)
                    done, row = done + 1, 0
                except Stopped:
                    return done, failed
                except NotionError as e:
                    log.warning("picture %s not changed: %s %s", name, e.status, e.code)
                    failed.append(name)
                    row = 0 if e.status in (400, 404) else row + 1   # a block that is gone or out of reach says nothing of the rest
                    if row >= GIVE_UP:
                        return done, failed
            else:
                if not failed:
                    self.files.write(self._mark, look + "\n")
                return done, failed

    @staticmethod
    def _jobs(client, config: dict, look: str, failed: list[str]):
        base, version = f"{config['address'].rstrip('/')}/{look}", config.get("version")
        mark = f"?v={version}" if type(version) is int and version > 0 else ""

        def picture(name) -> dict:
            return {"url": f"{base}/{name}.svg{mark}"}

        def cell(page: str, column: str, name: str):
            files = [{"name": f"{name}.svg", "external": picture(name)}]
            return name, ("PATCH", f"/v1/pages/{page}", {"properties": {column: {"files": files}}})

        good = lambda i, name: NOTION_ID.fullmatch(str(i)) and NAME.fullmatch(str(name))   # noqa: E731
        for block, name in (config.get("blocks") or {}).items():
            if good(block, name):
                yield name, ("PATCH", f"/v1/blocks/{block}", {"image": {"external": picture(name)}})
        for c in config.get("cells") or []:
            if good(c.get("page"), c.get("name")):
                yield cell(c["page"], str(c["column"]), c["name"])
        for c in config.get("lists") or []:
            if not good(c.get("source"), c.get("name")):
                continue
            newest = {"page_size": ROWS, "sorts": [{"timestamp": "created_time", "direction": "descending"}]}
            try:
                rows = client.call("POST", f"/v1/data_sources/{c['source']}/query", newest).get("results", [])
            except NotionError as e:
                log.warning("cards of %s not read: %s %s", c["name"], e.status, e.code)
                failed.append(c["name"])
                continue
            for r in rows:
                if not r.get("in_trash"):
                    yield cell(r["id"], str(c["column"]), c["name"])

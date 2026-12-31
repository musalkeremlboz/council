"""The one place that talks to Notion's REST API.

Plain ``urllib``: no package is added for a feature most installations leave off. The key goes into one request
header and nowhere else: not into an error text, a return value or a log. Requests are spaced out, a refusal that
says when to come back is waited for, and a write whose answer was lost is never blindly repeated: it raises
``Unsure`` and the caller looks before it writes again.
"""
from __future__ import annotations

import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.notion.com"
VERSION = "2026-12-01"
GAP = 0.4        # seconds between two requests: 150 a minute, under Notion's 180
TIMEOUT = 30.0
TRIES = 4        # of one request, the first included
WAIT_MAX = 60    # seconds; a longer Retry-After ends the round instead of blocking it
PAGE = 100       # rows in one answer
BUSY = (429, 529)
BROKEN = (500, 502, 503, 504)


class NotionError(Exception):
    """A failure with a plain sentence. ``code`` is Notion's own word for it, "" when there was none."""

    def __init__(self, text: str, code: str = "", status: int = 0):
        super().__init__(text)
        self.code, self.status = code, status


class Unsure(NotionError):
    """The answer to a write that cannot be repeated was lost: it may or may not have happened."""


class Stopped(NotionError):
    """The service is shutting down."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib would send the key along to wherever the redirect points


SAY = {
    "unauthorized": "Notion did not accept the key. Make a new one and run `council notion setup` again.",
    "object_not_found": "Notion does not show this page or list to the connection. Was it removed, or the access taken back?",
    "restricted_resource": "Notion refused: the connection lacks a permission, or the free workspace is full.",
}


class Client:
    def __init__(self, token: str, stop: threading.Event | None = None, base: str = BASE, gap: float = GAP):
        if not re.fullmatch(r"[!-~]+", token):  # the library would quote it in its own error
            raise NotionError("The Notion key must be one line, without spaces.")
        self._token, self._base, self._gap = token, base, gap
        self.stop = stop or threading.Event()
        self._next = 0.0
        self._opener = urllib.request.build_opener(_NoRedirect)

    def _pause(self, seconds: float) -> None:
        if self.stop.wait(max(0.0, seconds)):
            raise Stopped("stopping")

    def _once(self, method: str, path: str, data: bytes | None) -> tuple[int, dict, object]:
        self._pause(self._next - time.monotonic())
        self._next = time.monotonic() + self._gap
        request = urllib.request.Request(self._base + path, data=data, method=method)
        request.add_header("Authorization", f"Bearer {self._token}")
        request.add_header("Notion-Version", VERSION)
        request.add_header("User-Agent", "council")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with self._opener.open(request, timeout=TIMEOUT) as r:
                code, headers, raw = r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            code, headers, raw = e.code, e.headers, e.read()
        try:
            body = json.loads(raw.decode("utf-8") or "null")
        except ValueError:
            body = None
        return code, headers, body

    def call(self, method: str, path: str, body: dict | None = None, *, repeat: bool = True) -> dict:
        """One request. ``repeat=False`` marks a write that must not happen twice."""
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        for attempt in range(1, TRIES + 1):
            last = attempt == TRIES
            try:
                code, headers, answer = self._once(method, path, data)
            except (OSError, http.client.HTTPException) as e:  # URLError and timeouts are OSErrors
                if not repeat:
                    raise Unsure("the connection to Notion broke during a write") from None
                if last:
                    raise NotionError(f"Notion could not be reached ({type(e).__name__}).") from None
                self._pause(2 ** attempt)
                continue
            if 200 <= code < 300:
                if not isinstance(answer, dict):
                    raise (NotionError if repeat else Unsure)("Notion's answer could not be read.", status=code)
                return answer
            answer = answer if isinstance(answer, dict) else {}
            word = str(answer.get("code") or "")
            extra = answer.get("additional_data")
            extra = extra if isinstance(extra, dict) else {}
            if code in BUSY and extra.get("rate_limit_reason") != "public_api_request_blocked":
                try:  # Notion did not carry it out, so any request may be sent again
                    wait = float(headers.get("Retry-After") or 2 ** attempt)
                except ValueError:
                    wait = 2 ** attempt
                if last or wait > WAIT_MAX:
                    raise NotionError("Notion asks to slow down.", word, code)
                self._pause(wait)
                continue
            if code in BROKEN:
                if not repeat:
                    raise Unsure("Notion failed during a write", word, code)
                if not last:
                    self._pause(2 ** attempt)
                    continue
            raise NotionError(SAY.get(word) or f"Notion answered {code}" + (f" ({word})" if word else "") + ".", word, code)
        raise AssertionError("unreachable")

    def rows(self, source: str, props: list[str]) -> list[dict]:
        """Every live row of a list, with the properties whose ids are given (ids come URL-encoded from Notion)."""
        query = "&".join(f"filter_properties={p}" for p in props)
        path = f"/v1/data_sources/{source}/query" + (f"?{query}" if query else "")
        out, cursor = [], None
        while True:
            body = {"page_size": PAGE, "archive_status": "all"}
            if cursor:
                body["start_cursor"] = cursor
            answer = self.call("POST", path, body)
            out += [r for r in answer.get("results", []) if r.get("object") == "page" and not r.get("in_trash")]
            if (answer.get("request_status") or {}).get("type") == "incomplete":
                raise NotionError("The list is too long to be read whole.", "too_long")
            cursor = answer.get("next_cursor")
            if not answer.get("has_more") or not cursor:
                return out

    def children(self, page: str) -> list[dict]:
        out, cursor = [], None
        while True:
            query = {"page_size": PAGE, **({"start_cursor": cursor} if cursor else {})}
            answer = self.call("GET", f"/v1/blocks/{page}/children?" + urllib.parse.urlencode(query))
            out += answer.get("results", [])
            cursor = answer.get("next_cursor")
            if not answer.get("has_more") or not cursor:
                return out

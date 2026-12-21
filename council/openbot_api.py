"""The memory's door to the agents of an OpenBot on the same machine.

An app that is wired to the memory (Claude Duet, say) sometimes has a job that belongs to one of the user's
OpenBot agents. OpenBot opens an HTTP interface for that when the agent's "Local scripts" setting is on, and
writes its address and key into `<OpenBot data folder>/automation/url` and `token`. This module is the one place
that talks to it: list the agents, send one a message, wait a while for the answer, ask again later.

The door is reached only on this machine: `url` must name 127.0.0.1 or localhost, so the key never leaves it.
OpenBot writes a new address and key at every start, so both files are read on every call, and once more if the
first try fails (a restart in between). The key goes into one request header and nowhere else: not into a
return value, an error text or a log. Every failure is an `OpenBotError` whose text is a plain sentence.
"""

from __future__ import annotations

import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

try:
    import pwd  # Unix only
except ImportError:  # Windows
    pwd = None

WAIT = 45.0  # how long `send` waits for the answer; shorter than a connector's call timeout
POLL = 2.0  # how often the delivery is asked about while waiting
TIMEOUT = 20.0  # one HTTP request
MAX_TEXT = 20_000
ENV = "COUNCIL_OPENBOT_AUTOMATION"
HOSTS = ("127.0.0.1", "localhost")
DONE = {"completed": "done"}
FAILED = ("failed", "interrupted", "cancelled")
OPEN = ("queued", "running")  # the delivery has not finished
ASKS = ("prompts", "approvals", "browserTakeovers")  # in /pending: things only the owner can answer
HINT_WORKING = "Ask again later with the delivery number."
HINT_OWNER = "The agent waits for its owner: the owner has to answer in OpenBot."

# Never follow a proxy from the environment: this traffic stays on the machine.


class OpenBotError(Exception):
    """A failure with a plain sentence for the user."""


def automation_dir() -> Path | None:
    """The folder OpenBot writes `url` and `token` into, or None when there is none.

    The environment variable wins and is the only place looked at when it is set. Otherwise the first that
    exists: the `openbot` user's folder (a Linux server install), then the OpenBot folder of the user running
    this server (macOS `Application Support`, Windows `%APPDATA%`, Linux `$XDG_CONFIG_HOME` or `~/.config`)."""
    given = os.environ.get(ENV, "").strip()
    if given:
        path = Path(given)
        return path if _is_dir(path) else None
    candidates = []
    if pwd is not None:
        try:
            candidates.append(Path(pwd.getpwnam("openbot").pw_dir) / ".config" / "OpenBot" / "automation")
        except (KeyError, OSError):
            pass
    try:
        home = Path.home()
    except (RuntimeError, OSError):
        home = None
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", "").strip() or (str(home / "AppData" / "Roaming") if home else "")
        if base:
            candidates.append(Path(base) / "OpenBot" / "automation")
    elif home is not None and sys.platform == "darwin":
        candidates.append(home / "Library" / "Application Support" / "OpenBot" / "automation")
    else:
        base = os.environ.get("XDG_CONFIG_HOME", "").strip() or (str(home / ".config") if home else "")
        if base:
            candidates.append(Path(base) / "OpenBot" / "automation")
    return next((c for c in candidates if _is_dir(c)), None)


def _is_dir(path: Path) -> bool:
    """is_dir() that says no, not raises, when a parent folder cannot be read."""
    try:
        return Path(path).is_dir()
    except OSError:
        return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib would send the key along to wherever the redirect points


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def _plain(code: int, body: object) -> str:
    """The sentence for a refusal: OpenBot's own when it gave one."""
    text = body.get("error") if isinstance(body, dict) else None
    if isinstance(text, str) and text.strip():
        return text.strip()
    return f"OpenBot answered HTTP {code}."


class Door:
    def __init__(self, folder: Path | None = None, wait: float = WAIT, poll: float = POLL):
        self._folder = folder
        self.wait = wait
        self.poll = poll

    # --- the door itself -------------------------------------------------------------------------------

    def _target(self) -> tuple[str, str]:
        """The address and the key as the files hold them now."""
        folder = self._folder if self._folder is not None else automation_dir()
        if folder is None or not _is_dir(folder):
            raise OpenBotError("OpenBot's local interface was not found on this machine. Is OpenBot running here?")
        try:
            url = (Path(folder) / "url").read_text().strip()
            token = (Path(folder) / "token").read_text().strip()
        except (OSError, ValueError):
            raise OpenBotError(
                "OpenBot's local interface is not open. Turn on Local scripts for the agent in OpenBot."
            ) from None
        parts = urllib.parse.urlsplit(url)
        try:
            port = parts.port
        except ValueError:
            port = None
        if parts.scheme != "http" or parts.hostname not in HOSTS or port is None or not token:
            raise OpenBotError("OpenBot's address is not a local one, so it is not used.")
        return f"http://{parts.hostname}:{port}", token

    def _once(self, base: str, token: str, method: str, path: str, body: dict | None) -> tuple[int, object]:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(base + path, data=data, method=method)
        request.add_header("Authorization", f"Bearer {token}")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with _OPENER.open(request, timeout=TIMEOUT) as response:
                code, raw = response.status, response.read()
        except urllib.error.HTTPError as e:
            code, raw = e.code, e.read()
        try:
            return code, json.loads(raw.decode() or "null")
        except ValueError:
            return code, None

    def _request(self, method: str, path: str, body: dict | None = None) -> object:
        target = self._target()
        try:
            code, data = self._once(*target, method, path, body)
        except (OSError, http.client.HTTPException):
            code, data = 0, None
        if code in (0, 401):
            again = self._target()  # OpenBot may have restarted with a new address and key
            # No answer: always one more try. A wrong key: only if the files hold another one now.
            if code == 0 or again != target:
                try:
                    code, data = self._once(*again, method, path, body)
                except (OSError, http.client.HTTPException):
                    code, data = 0, None
        if code == 0:
            raise OpenBotError("OpenBot did not answer. Is it running on this machine?")
        if not 200 <= code < 300:
            raise OpenBotError(_plain(code, data))
        return data

    # --- what a caller can do --------------------------------------------------------------------------

    def agents(self) -> list[dict]:
        data = self._request("GET", "/v1/agents")
        if not isinstance(data, list):
            raise OpenBotError("OpenBot's list of agents was not understood.")
        return [{"id": a["id"], "name": a.get("name") or ""} for a in data if isinstance(a, dict) and "id" in a]

    def _find(self, agent: str) -> dict:
        wanted = str(agent).strip().casefold()
        if not wanted:
            raise OpenBotError("Say which agent.")
        known = self.agents()
        for a in known:
            if a["id"] == str(agent).strip():
                return a
        named = [a for a in known if a["name"].strip().casefold() == wanted]
        if len(named) == 1:
            return named[0]
        if named:
            raise OpenBotError(f"More than one agent is called {agent.strip()}. Give the agent's ID instead.")
        names = ", ".join(a["name"] for a in known) or "none"
        raise OpenBotError(f"No agent is called {agent.strip()}. The agents here: {names}.")

    def send(self, agent: str, text: str, sender: str = "COUNCIL") -> dict:
        if not isinstance(text, str) or not text.strip():
            raise OpenBotError("There is nothing to send: the text is empty.")
        if len(text) > MAX_TEXT:
            raise OpenBotError(f"The text is too long: at most {MAX_TEXT} characters.")
        found = self._find(agent)
        body = {"text": f"[COUNCIL · {sender or 'COUNCIL'}]\n{text}", "clientMessageId": f"council-{uuid.uuid4().hex}"}
        made = self._request("POST", f"/v1/agents/{urllib.parse.quote(found['id'], safe='')}/messages", body)
        deliveries = made.get("deliveries") if isinstance(made, dict) else None
        if not deliveries or not isinstance(deliveries[0], dict) or "id" not in deliveries[0]:
            raise OpenBotError("OpenBot took the message but named no delivery.")
        if deliveries[0].get("recipientAgentId", found["id"]) != found["id"]:
            raise OpenBotError("OpenBot returned a different recipient.")
        delivery = str(deliveries[0]["id"])
        end = time.monotonic() + self.wait
        while True:
            out = self._state(found, delivery)
            if out["status"] not in ("working",) or time.monotonic() >= end:
                return out
            time.sleep(min(self.poll, max(0.0, end - time.monotonic())))

    def reply(self, agent: str, delivery: str) -> dict:
        return self._state(self._find(agent), str(delivery).strip())

    def _state(self, found: dict, delivery: str) -> dict:
        """One look at a delivery, as the tools return it."""
        aid = urllib.parse.quote(found["id"], safe="")
        d = self._request("GET", f"/v1/agents/{aid}/deliveries/{urllib.parse.quote(delivery, safe='')}")
        if not isinstance(d, dict):
            raise OpenBotError("OpenBot's answer about the delivery was not understood.")
        if str(d.get("id", delivery)) != delivery or str(d.get("recipientAgentId", found["id"])) != found["id"]:
            raise OpenBotError("OpenBot returned a different delivery.")
        status, name = d.get("status"), found["name"]
        if status in DONE:
            return {"status": "done", "agent": name, "delivery": delivery, "answer": d.get("answer") or ""}
        if status in FAILED:
            error = d.get("error") or f"The agent's turn ended as {status}."
            return {"status": "failed", "agent": name, "delivery": delivery, "error": str(error)}
        try:
            pending = self._request("GET", f"/v1/agents/{aid}/pending")
        except OpenBotError:
            pending = None  # the delivery state is known; a failed side look does not end the wait
        if isinstance(pending, dict) and any(pending.get(k) for k in ASKS):
            return {"status": "waiting_for_owner", "agent": name, "delivery": delivery, "hint": HINT_OWNER}
        return {"status": "working", "agent": name, "delivery": delivery, "hint": HINT_WORKING}

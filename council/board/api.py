"""The board's switch and its doors: the flag, the three MCP tools and the two hook routes.

`council/server.py` calls `register` only when the flag is on, so with the add-on off none of this
exists. The board machinery (store, views) and the SDK and Starlette names are imported inside `register`,
so checking the flag needs the standard library alone: a server with the add-on off never depends on them.
"""

# No `from __future__ import annotations`: the tool's annotations name classes imported inside `register`,
# and the SDK resolves string annotations against this module's globals, where those names are not.
import json
import logging
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import FLAG, MAX_PROOF_BYTES, MIMES

ACTIONS = ("start", "ask", "finish", "project")
SHOWN_NAMES = 30  # project names an unknown-project error lists
MAX_SIGNAL_BYTES = 4096  # a signal is a few short fields; anything longer is not one


def enabled(data: Path) -> bool:
    """Whether the add-on is on: only an exact `{"on": true}` counts, anything unreadable is off."""
    try:
        flag = json.loads((Path(data) / FLAG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(flag, dict) and flag.get("on") is True


def set_enabled(data: Path, on: bool) -> None:
    data = Path(data)
    data.mkdir(parents=True, exist_ok=True)
    (data / FLAG).write_text(json.dumps({"on": bool(on)}), encoding="utf-8")


def upload(cfg: dict, data: bytes, mime: str, timeout: float = 20.0) -> str:
    """Send one proof image to the memory server (`council board proof`); the id it answers is what a
    finished paper names the image by. A refusal raises OSError with the server's own words."""
    from .. import hook

    req = urllib.request.Request(
        cfg["url"].rstrip("/") + "/api/board/proof", data=data, method="POST",
        headers={"Authorization": f"Bearer {hook.token_of(cfg)}", "Content-Type": mime})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=hook.ssl_context()) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:  # the server answers a refusal as JSON with an `error`
        try:
            reason = json.loads(e.read().decode())["error"]
        except (ValueError, KeyError, TypeError):
            reason = e.reason
        raise OSError(f"{reason} (HTTP {e.code})") from None
    except urllib.error.URLError as e:
        raise OSError(str(e.reason)) from None
    try:
        answer = json.loads(raw.decode())
    except ValueError:
        answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("id"), str) or not answer["id"]:
        raise OSError("the server gave no id")
    return answer["id"]


def slugs(store) -> set[str]:
    """Folder names directly under projects/ in the vault; only paths are listed, no note is opened."""
    return {parts[1] for path in store.list("projects/") if len(parts := path.split("/")) > 2}


def unknown_project(name: str, known: set[str]) -> str:
    names = sorted(known)
    listed = ", ".join(names[:SHOWN_NAMES]) + (", …" if len(names) > SHOWN_NAMES else "") if names else "none"
    return f"no project named '{name}' in memory. Known: {listed}. Open its notes under projects/<name>/ first."


async def read_body(request, limit: int) -> bytes | None:
    """The body of a Starlette request, or None as soon as it is known to be longer than `limit`."""
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > limit:
        return None
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:  # a sender may lie about the length or send none
            return None
    return bytes(body)


def register(mcp, store, authorized, caller) -> None:
    """Add the board's tools and routes to the server; never raises into the server's build."""
    # Imported here so that a server with the add-on off never loads the board's machinery.
    import sqlite3

    import anyio
    from mcp.server.mcpserver import Context
    from mcp.server.mcpserver.utilities.types import Image
    from mcp.types import ToolAnnotations
    from starlette.requests import Request
    from starlette.responses import JSONResponse

    from . import views
    from .rules import BoardError, family_of
    from .store import Board

    log = logging.getLogger("council")
    board, broken = None, ""
    try:
        board = Board(store.data)  # the server is the only writer of the board, for its whole life
    except Exception as e:
        log.exception("the board could not be opened")
        broken = f"the board is unavailable: {str(e) or type(e).__name__}"

    def known(project: str) -> bool:
        return project in slugs(store) or board.project(project) is not None

    @mcp.tool()
    def council_board(action: str, project: str = "", topic: str = "", kind: str = "", agent: str = "",
                      question: str = "", title: str = "", sentence: str = "", layout: str = "side",
                      proofs: list[dict] | None = None, try_link: str = "", try_text: str = "",
                      done_tasks: list[str] | None = None, name: str = "", summary: str = "",
                      stages: list[str] | None = None, current: int | None = None, tasks: list[dict] | None = None,
                      session_id: str = "", ctx: Context = None) -> dict:
        """Show the owner your work on the project board; pass your session_id. Call `start` when you begin
        real work: `project` (a folder under projects/ in memory), `topic` (one sentence anyone understands).
        Call `ask` with a `question` when you wait for the owner's answer. Call `finish` when done: `title`,
        one `sentence`, `proofs` [{"image": id, "caption": ...}], `done_tasks`; a proof is a picture of what
        the owner will see, uploaded with `council board proof FILE`, which prints its id. Call `project` when
        a plan is made or the stage changes: `name`, `summary`, `stages`, `current`, `tasks`; empty fields
        stay as they are."""
        if broken:
            return {"error": broken}
        if action not in ACTIONS:
            return {"error": "action must be start, ask, finish or project"}
        session = caller(ctx, session_id)
        if action != "project" and not session:
            return {"error": "pass your session_id"}
        try:
            if action in ("start", "project") and not known(project):
                return {"error": unknown_project(project, slugs(store))}
            if action == "project":
                board.put_project(project, name=name or None, summary=summary or None, stages=stages,
                                  current=current, tasks=tasks)
                return {"ok": True, "project": project}
            if action == "start":
                family = family_of(agent) if agent else ""
                paper = board.start(session, project, topic, kind=kind or "think", agent=agent,
                                    family="" if family == "other" else family)
            elif action == "ask":
                paper = board.ask(session, question)
            else:
                paper = board.finish(session, title=title, sentence=sentence, layout=layout, proofs=proofs or (),
                                     try_link=try_link, try_text=try_text, done_tasks=done_tasks or ())
                return {"ok": True, "paper": paper["id"], "unknown_tasks": paper["unknown_tasks"]}
            return {"ok": True, "paper": paper["id"]}
        except BoardError as e:
            return {"error": str(e)}
        except sqlite3.Error as e:  # a full disk or a locked file: an answer the agent can read, not a traceback
            return {"error": f"the board is unavailable: {str(e) or type(e).__name__}"}

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def council_board_read(since: str = "", project: str = "") -> dict:
        """For the board page: every project and who works on it now, or one project's page when `project` is
        given (with `since` set to the last `mark`, only whether anything changed)."""
        if broken:
            return {"error": broken}
        if project:
            return views.page(board, project, time.time())
        return views.table(board, time.time(), since)

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def council_board_proof(id: str) -> Image:
        """For the board page: the proof image with this id."""
        if broken:
            raise ValueError(broken)
        found = board.proof(id)
        if found is None:
            raise ValueError("no such proof")
        data, mime = found
        return Image(data=data, format=MIMES[mime])

    @mcp.custom_route("/api/board/signal", methods=["POST"])
    async def board_signal(request: Request):
        """What a session's hook says it is doing; the hook never waits on an answer, so it is always empty."""
        if not authorized(request):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        if broken:
            return JSONResponse({"error": broken}, status_code=503)
        raw = await read_body(request, MAX_SIGNAL_BYTES)
        try:
            body = json.loads(raw) if raw is not None else None
        except ValueError:
            body = None
        if isinstance(body, dict):
            # The store may wait on the board lock a tool thread holds; the event loop must not wait with it.
            await anyio.to_thread.run_sync(lambda: board.signal(
                body.get("session"), host=body.get("host", ""), family=body.get("family", ""),
                kind=body.get("kind", ""), helper=body.get("helper")))
        return JSONResponse({})

    @mcp.custom_route("/api/board/proof", methods=["POST"])
    async def board_proof(request: Request):
        """An image sent by `council board proof`; answers the id a finished paper names it by."""
        if not authorized(request):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        if broken:
            return JSONResponse({"error": broken}, status_code=503)
        mime = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if mime not in MIMES:
            return JSONResponse({"error": "proof must be PNG, JPEG or WebP"}, status_code=415)
        data = await read_body(request, MAX_PROOF_BYTES)
        if data is None:
            return JSONResponse({"error": f"proof is larger than {MAX_PROOF_BYTES} bytes: shrink it, "
                                          "at most 1200 pixels wide, JPEG"}, status_code=413)
        try:
            return JSONResponse({"id": await anyio.to_thread.run_sync(board.add_proof, data, mime)})
        except BoardError as e:  # empty, or the bytes are not the type declared
            return JSONResponse({"error": str(e)}, status_code=415)

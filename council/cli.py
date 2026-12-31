"""Command line: `council install | status | update | uninstall | openbot | duet | import | serve | token | context | search | ...`."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from pathlib import Path

DEFAULT_DATA = os.environ.get("COUNCIL_DATA", "~/.council")
# Commands that work on a memory that is already there: run against a folder without one (a mistyped --data),
# they say so instead of starting an empty memory in it.
NEEDS_MEMORY = {"context", "search", "check", "repair", "reindex", "usage", "backup", "watch-size", "door", "project", "notion"}
# Commands that only read the notes: they seed nothing and commit nothing, so an edit made by hand stays
# an uncommitted edit.
READS_ONLY = {"context", "search", "check", "repair", "reindex", "usage"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="council", description="COUNCIL memory system")
    ap.add_argument("--data", default=DEFAULT_DATA, help="data directory (default: $COUNCIL_DATA or ~/.council)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ins = sub.add_parser("install", aliases=["kur"], help="set COUNCIL up on this computer: service, Claude Code, import, updates")
    ins.add_argument("--port", type=int, default=None, help="port of the local service (default 8765)")
    ins.add_argument("--no-auto-update", action="store_true", help="do not install new releases automatically")
    ins.add_argument("--no-import", action="store_true", help="do not look for an existing memory to import")
    ins.add_argument("--from", dest="sources", action="append", default=[], metavar="FOLDER",
                     help="import this folder instead of what is found automatically (repeatable)")
    ins.add_argument("--force", action="store_true", help="replace a connection to another COUNCIL memory")

    for name, alias, text in (("uninstall", "kaldir", "remove the service, hooks and MCP tools; notes are kept"),
                              ("status", "durum", "is the service running, are hooks and updates on"),
                              ("update", "guncelle", "install the latest published release if it is newer")):
        x = sub.add_parser(name, aliases=[alias], help=text)
        x.add_argument("--port", type=int, default=None)
        if name == "update":
            x.add_argument("--force", action="store_true", help="reinstall the latest release even if it is not newer")

    ss = sub.add_parser("sessions", aliases=["oturumlar"], help="your assistant sessions as short records in the memory: sync, list, show, off, on")
    ss.add_argument("rest", nargs=argparse.REMAINDER, metavar="sync|list|show|off|on ...")

    cn = sub.add_parser("connect", aliases=["bagla"], help="connect another assistant to the memory: connect codex [--force] [--replace]")
    cn.add_argument("rest", nargs=argparse.REMAINDER, metavar="codex [--force] [--replace]")

    im = sub.add_parser("import", help="import an existing memory: a folder of notes, one file, or everything found on this computer")
    im.add_argument("source", nargs="?", help="folder or Markdown file to import; without it, whatever is found automatically")

    s = sub.add_parser("serve", help="run the MCP + API server")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--public-host", action="append", default=[], help="extra allowed Host header, e.g. memory.example.com")

    project = sub.add_parser("project", help="register a working folder without copying its contents")
    actions = project.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    actions.add_parser("create").add_argument("name")
    link = actions.add_parser("link")
    link.add_argument("name")
    link.add_argument("folder", type=Path)

    dr = sub.add_parser("door", help="ask for the owner password in front of a page behind your own reverse proxy")
    dr.add_argument("--host", default="127.0.0.1")
    dr.add_argument("--port", type=int, default=8766)
    dr.add_argument("--base-path", default="/panel")
    dr.add_argument("--open", default="", metavar="PATH", help="the protected page, opened after signing in")

    t = sub.add_parser("token", help="create (or show) the access token")
    t.add_argument("--rotate", action="store_true")

    c = sub.add_parser("context", help="print the memory context")
    c.add_argument("query", nargs="?", default="")

    q = sub.add_parser("search", help="full-text search")
    q.add_argument("query")
    q.add_argument("--limit", type=int, default=8)

    k = sub.add_parser("check", help="do saved questions still find their notes, do links still lead to a note (changes no note)")
    k.add_argument("what", nargs="?", choices=["search", "links", "flags", "recall", "similar", "skills", "add", "remove"],
                   help='one report alone, or: add "question" NOTE [NOTE ...] / remove "question"')
    k.add_argument("args", nargs="*")

    sub.add_parser("reindex", help="rebuild the search index from the notes")

    z = sub.add_parser("watch-size", help="open a thread in threads.md once the vault has grown past a size (run daily)")
    z.add_argument("--notes", type=int, default=0, help="fire at this many notes")
    z.add_argument("--chunks", type=int, default=0, help="fire at this many indexed sections")
    z.add_argument("--title", required=True, help="title of the thread to open")
    z.add_argument("--body", default="", help="what to do, written into the thread")

    sub.add_parser("repair", help="reconcile note history and search without replaying writes")
    backup = sub.add_parser("backup", help="push the vault history to its backup remote")
    backup.add_argument("--state-key", type=Path, help="also send authenticated state to the council-state branch")
    backup.add_argument("--state-daily", action="store_true", help="send encrypted state at most once per day")
    for cmd in ("snapshot", "recover"):
        job = sub.add_parser(cmd, help="encrypt private state" if cmd == "snapshot" else "recover to a new directory")
        job.add_argument("--key-file", type=Path, required=True)
        job.add_argument("--output", type=Path, required=True)
        if cmd == "recover":
            job.add_argument("--source", required=True, help="vault repository path or URL")
            job.add_argument("--archive", type=Path)
            job.add_argument("--revision")

    u = sub.add_parser("usage", help="what the memory handed out lately")
    u.add_argument("--days", type=float, default=7)

    pw = sub.add_parser("set-password", help="set the owner password used to approve Claude app connections")
    pw.add_argument("--generate", action="store_true", help="generate a random password and print it once")

    ob = sub.add_parser("openbot", help="put the memory's hooks into the folders of the OpenBot agents on this computer")
    ob.add_argument("action", choices=["connect", "status", "disconnect"])
    ob.add_argument("--agents", default=None, metavar="FOLDER", help="folder that holds the agent folders (default ~/OpenBot/Agents)")
    ob.add_argument("--url", default=None, help="address of the memory, when this computer has none on record")
    ob.add_argument("--token-file", default=None, metavar="FILE", help="file that holds the access token (kept as a path, not copied)")
    ob.add_argument("--timezone", default=None, help="the user's timezone when the computer's clock is another, e.g. Europe/Istanbul")
    ob.add_argument("--skip", action="append", default=[], metavar="AGENT",
                    help="with connect: leave this agent folder out, now and on later runs (whole name or its start; repeatable)")
    ob.add_argument("--unskip", action="append", default=[], metavar="AGENT",
                    help="with connect: connect an agent folder that was left out (repeatable)")

    du = sub.add_parser("duet", help="print the plain text to paste into a Claude Duet channel's instructions")
    du.add_argument("project", nargs="?", default="", metavar="PROJECT",
                    help="the project folder the channel belongs to; without it, the front-desk text")
    du.add_argument("--lang", choices=["en", "tr"], default="en")

    from . import notion_cli

    notion_cli.add_parser(sub)

    a = ap.parse_args(argv)
    data = Path(a.data).expanduser()
    if a.cmd in NEEDS_MEMORY and not (data / "vault").is_dir():
        print(f"council: no memory at {data} (no vault folder there); check --data or COUNCIL_DATA", file=sys.stderr)
        return 2

    if a.cmd == "duet":  # only prints: it needs no memory and no settings, and creates no data folder
        from . import duet

        try:
            print(duet.text(a.project, a.lang))
        except ValueError as e:
            print(f"council duet: {e}", file=sys.stderr)
            return 2
        return 0

    if a.cmd in ("sessions", "oturumlar", "connect", "bagla"):  # the hook's own commands, run through it: no data folder
        from . import hook

        return (hook.sessions_cli if a.cmd in ("sessions", "oturumlar") else hook.connect_cli)(a.rest)

    if a.cmd == "openbot":  # works on the agents' folders and the client settings: it creates no data folder
        from . import local, openbot

        setup = local.Setup(data)
        root = Path(a.agents).expanduser() if a.agents else openbot.default_root(setup.home)
        if a.action == "connect":
            return openbot.connect(setup, root, url=a.url, token_file=a.token_file, timezone=a.timezone,
                                   skip=a.skip, unskip=a.unskip)
        return openbot.status(setup, root) if a.action == "status" else openbot.disconnect(setup, root)

    data.mkdir(parents=True, exist_ok=True)

    if a.cmd == "token":
        f = data / "token"
        if a.rotate or not f.exists():
            f.write_text(secrets.token_urlsafe(32) + "\n")
            os.chmod(f, 0o600)
        print(f.read_text().strip())
        return 0

    if a.cmd == "set-password":
        import getpass

        from . import oauth

        if a.generate:
            words = secrets.token_urlsafe(18)
            password = "-".join(words[i:i + 6] for i in range(0, 18, 6))
        else:
            password = getpass.getpass("New owner password: ")
            if len(password) < oauth.MIN_PASSWORD or password != getpass.getpass("Repeat: "):
                print(f"passwords differ or shorter than {oauth.MIN_PASSWORD} characters", file=sys.stderr)
                return 1
        try:
            oauth.write_owner(data, password)
        except ValueError as e:
            print(f"council: {e}", file=sys.stderr)  # the words carry no character of the password
            return 1
        print(password if a.generate else "owner password set")
        return 0

    if a.cmd in ("install", "kur", "uninstall", "kaldir", "status", "durum", "update", "guncelle"):
        from . import local

        setup = local.Setup(data, port=a.port)
        if a.cmd in ("install", "kur"):
            return local.install(setup, auto_update=not a.no_auto_update, do_import=not a.no_import,
                                 sources=a.sources, force=a.force)
        if a.cmd in ("uninstall", "kaldir"):
            return local.uninstall(setup)
        if a.cmd in ("status", "durum"):
            return local.status(setup)
        return local.update(setup, force=a.force)

    if a.cmd == "serve":
        import uvicorn

        from .server import build

        if sys.stderr is None:  # started without a console (Windows, at login): keep a log instead
            sys.stdout = sys.stderr = open(data / "service.log", "a", buffering=1, encoding="utf-8")
        (data / "service.pid").write_text(str(os.getpid()))
        try:  # an installation older than the sub-agent hook gets it; a hand-run or system-wide server edits nothing
            from . import local

            setup = local.Setup(data, port=a.port)
            if setup.service_installed():
                setup.ensure_tool_hooks()
        except Exception:
            pass
        try:  # an installation updated from a release that copied only hook.py gets the files next to it; a hand-run
            # server, another data folder or no installed service edits nothing (refresh_hook decides)
            from . import local

            local.refresh_hook(local.Setup(data, port=a.port))
        except Exception:
            pass

        app, _ = build(str(data), public_hosts=a.public_host)
        uvicorn.run(app, host=a.host, port=a.port, log_level="warning", proxy_headers=True, timeout_graceful_shutdown=3)
        return 0

    if a.cmd == "door":
        import uvicorn

        from .door import build as build_door

        if not (data / "owner.json").exists():
            print("council door: set the owner password first: council set-password", file=sys.stderr)
            return 2
        try:
            app = build_door(data, base_path=a.base_path, open_path=a.open)
        except ValueError as e:
            print(f"council door: {e}", file=sys.stderr)
            return 2
        try:
            uvicorn.run(app, host=a.host, port=a.port, log_level="warning", proxy_headers=True,
                        timeout_graceful_shutdown=3)
        finally:
            app.state.gate.close()
        return 0

    if a.cmd == "notion":
        return notion_cli.run(a, data)

    from .store import Store

    if a.cmd == "project":
        from .projects import projects
        from .store import StoreError
        store = Store(data, readonly=True)
        try:
            result = projects(store, a.action, getattr(a, "name", ""), getattr(a, "folder", None))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        except (OSError, ValueError, StoreError) as e:
            print(f"council project: {e}", file=sys.stderr)
            return 2
        finally:
            store.index.db.close()

    if a.cmd in ("snapshot", "recover"):
        from . import portable
        from .store import StoreError

        try:
            if a.cmd == "snapshot":
                if not (data / "vault" / ".git").is_dir():
                    raise StoreError("no vault history")
                frozen = Store(data, frozen=True)
                try:
                    head = portable.snapshot(frozen, a.key_file, a.output)
                finally:
                    frozen.index.db.close()
            else:
                head = portable.recover(a.source, a.key_file, a.output, a.archive, a.revision)
            print(f"{a.cmd} ok ({head})")
            return 0
        except portable.FAILURES as exc:
            print(f"{a.cmd} failed ({exc if isinstance(exc, StoreError) else type(exc).__name__})", file=sys.stderr)
            return 1

    store = Store(data, readonly=a.cmd in READS_ONLY)
    if a.cmd == "context" or (a.cmd == "check" and a.what not in ("add", "remove")):
        store.wait_dates(5)  # a one-shot process has no warm map: its notes keep their dates
    if a.cmd == "context":
        from .context import bootstrap

        sys.stdout.write(bootstrap(store, a.query))
    elif a.cmd == "search":
        for h in store.index.search(a.query, limit=a.limit, synonyms=True):
            print(f"{h['path']} › {h['heading']}  ({h['score']})" + (f"  via {h['via']}" if h.get("via") else ""))
        if absent := store.index.absent(a.query):
            print(f"no note contains: {', '.join(absent)}")
    elif a.cmd == "check":
        return run_check(store, a.what, a.args)
    elif a.cmd == "repair":
        store.repair()
        print("note history and search reconciled")
    elif a.cmd == "reindex":
        store.index.db.execute("DELETE FROM files")
        store.index.db.commit()
        print(f"indexed {store.index.sync(store.vault)} notes")
    elif a.cmd == "watch-size":
        return watch_size(store, a.notes, a.chunks, a.title, a.body)
    elif a.cmd == "backup":
        schedule = data / "state-key.path"
        if not a.state_key and schedule.is_file():
            a.state_key = Path(schedule.read_text(encoding="utf-8").strip())
            if not a.state_key.is_absolute() or a.state_key.resolve().is_relative_to(data.resolve()):
                ap.error("state-key.path must point to an absolute key path outside the data directory")
            a.state_daily = True
        if a.state_daily and not a.state_key:
            ap.error("--state-daily requires --state-key")
        res = store.backup(state_key=a.state_key, state_daily=a.state_daily)
        print("backup ok" if res["ok"] else f"backup failed: {res['error']}")
        return 0 if res["ok"] else 1
    elif a.cmd == "usage":
        from .usage import Usage

        s = Usage(store.data / "usage.sqlite3").summary(a.days)
        inj = s["inject"]
        print(f"last {a.days:g} days: " + (", ".join(f"{k} {v}" for k, v in sorted(s["events"].items())) or "no events"))
        print(f"messages {inj['messages']}, given notes {inj['with_notes']}, mean {inj['chars_mean']} chars when given")
        for path, n in sorted(s["notes"].items(), key=lambda kv: -sum(kv[1].values())):
            print(f"  {n['injected']:4d} injected {n['read']:4d} read {n['found']:4d} found  {path}")
        unused = [p for p in store.list() if p not in s["notes"]]
        print(f"never injected, read or found: {len(unused)} of {len(store.list())} notes" + "".join(f"\n  {p}" for p in unused))
        from .learn import Learning

        ls = Learning(store).summary(a.days)
        print(f"learning: {ls['reviews_asked']} reviews asked, {ls['skills_new']} skills learned, "
              f"{ls['skills_revised']} revised, {ls['rules']} rules, {ls['undone']} undone")
        rate = "no feedback yet" if ls["helped_rate"] is None else f"helped {ls['helped_rate']:.0%}"
        print(f"skills now: {ls['established']} established, {ls['retired']} retired, {rate}")
        print(f"skills: {s['skills']['pointers']} pointers sent, {s['skills']['opened']} opened")
        cohort = Learning(store).reuse()
        print(f"first 30 days, other sessions: {cohort['eligible']} observed, "
              f"{cohort['applied']} applied, {cohort['helped']} helpful")
        for r in ls["possible_repeats"]:
            print(f"possible repeat: {r['line']}  ~  {r['repeat_of']}")
    elif a.cmd == "import":
        from . import migrate

        if a.source:
            src = Path(a.source).expanduser().resolve()
            if not src.exists():
                print(f"not found: {src}", file=sys.stderr)
                return 1
            found, explicit = [{"kind": migrate.kind_of(src), "path": str(src)}], True
        else:
            found, explicit = migrate.detect(Path.home()), False
        total = migrate.run(store, found, explicit=explicit)
        print(f"{total} notes imported" if total else "nothing new to import")
    return 0


def run_check(store, what: str | None, args: list[str]) -> int:
    """`council check`: 0 when nothing needs attention, 1 when a question missed its note, a note is gone,
    a link is broken or the question to remove was not there, 2 when the command cannot be carried out."""
    from . import check

    try:
        if what == "add":
            if len(args) < 2:
                raise check.CheckError('usage: council check add "question" NOTE [NOTE ...]')
            q = check.add_question(store, args[0], args[1:])
            print(f'saved: "{q["question"]}" should find {", ".join(q["expect"])}')
            return 0
        if what == "remove":
            if len(args) != 1:
                raise check.CheckError('usage: council check remove "question"')
            removed = check.remove_question(store, args[0])
            print("removed" if removed else "no such question")
            return 0 if removed else 1
        if args:
            raise check.CheckError(f"unexpected: {' '.join(args)}")
        attention = False
        if what in (None, "search"):
            r = check.search_report(store)
            sys.stdout.write(check.render_search(r))
            attention |= bool(r["missed"] or r["gone"])
        if what in (None, "links"):
            r = check.link_report(store)
            sys.stdout.write(check.render_links(r))
            attention |= bool(r["broken"])
        if what in (None, "flags"):
            from . import flags

            f = flags.report(store)
            sys.stdout.write(flags.render(f))
            attention |= bool(f)
        if what == "recall":  # odd lines of the withdrawn-topics note, one per line; asked for by name
            from .recall import Recall

            found = Recall(store).problems()
            for line in found:
                print(line)
            attention |= bool(found)
        if what == "similar":  # a list to look at weekly, not a fault: asked for by name, never needs attention
            from . import similar

            sys.stdout.write(similar.render(similar.groups(store)))
        if what == "skills":  # the librarian's report: asked for by name, needs attention when a shelf is full
            from . import librarian
            from .learn import Learning

            r = librarian.Librarian(Learning(store)).report()
            sys.stdout.write(librarian.render(r))
            attention |= r["total"] >= r["total_max"] or any(n >= r["shelf_max"] for n in r["shelves"].values())
        return 1 if attention else 0
    except check.CheckError as e:
        print(f"council check: {e}", file=sys.stderr)
        return 2


def watch_size(store, notes: int, chunks: int, title: str, body: str) -> int:
    """Open a thread, once, when the vault holds at least ``notes`` notes or ``chunks`` indexed sections."""
    import hashlib

    from .store import now_local

    state = store.data / "watch" / f"size-{hashlib.sha1(title.encode()).hexdigest()[:12]}.json"
    if state.exists():
        print("already fired")
        return 0
    have_notes = len(store.list())
    have_chunks = store.index.db.execute("SELECT count(*) FROM chunks").fetchone()[0]
    if not ((notes and have_notes >= notes) or (chunks and have_chunks >= chunks)):
        print(f"not yet: {have_notes} notes, {have_chunks} sections")
        return 0
    limit = " or ".join(x for x in (f"{notes} notes" if notes else "", f"{chunks} sections" if chunks else "") if x)
    store.open_thread((
        f"### {title}\n"
        f"- **Status:** on {now_local():%Y-%m-%d} the vault reached {have_notes} notes / {have_chunks} sections "
        f"(threshold: {limit}). {body}\n\n"
    ), f"size threshold reached: {title}")
    state.parent.mkdir(exist_ok=True)
    state.write_text(json.dumps({"fired": now_local().isoformat(), "notes": have_notes, "sections": have_chunks}))
    print(f"threshold reached: {have_notes} notes, {have_chunks} sections")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""`council notion ...`: choose, look, start, stop. The key is typed where nobody sees it, or read from a file."""
from __future__ import annotations

import datetime as dt
import getpass
import os
import sys
from pathlib import Path

from . import notion, panels
from .items import Items
from .learn import find_secret
from .mirror import blocks, docs
from .notion_api import Client, NotionError
from .store import Store

HOW = """No page is shown to this connection yet. In Notion:
  1. Make a new, empty page (call it COUNCIL).
  2. On that page: the ••• menu at the top right > Connections > Add connection > the connection you made.
Then run this command again."""
KEY = """In Notion, open https://app.notion.com/developers/connections, choose New connection, API token, and give it
read, update and insert content. Copy its API token and paste it here. It is not shown and not sent anywhere but Notion."""


def add_parser(sub) -> None:
    p = sub.add_parser("notion", help="see the memory in Notion, with your own lists if you want: setup, preview, start, stop, status, no, panels")
    p.add_argument("action", choices=["setup", "preview", "start", "stop", "status", "no", "panels"])
    p.add_argument("switch", nargs="?", choices=["on", "off", "status", "pictures", "window"],
                   help="with panels: connect the button panels embedded in your page, disconnect them, look, give the "
                        "pictures of your pages the look you chose, or make a key for the note window of a Mac")
    p.add_argument("--show", choices=["memory", "personal"],
                   help="memory: notes, skills, rules. personal: those and tasks, plans, health, money, habits, training")
    p.add_argument("--without", action="append", default=[], choices=list(notion.ORDER), metavar="LIST",
                   help="leave a list out: health, money, ... (repeatable)")
    p.add_argument("--with", dest="with_", action="append", default=[], choices=list(notion.ORDER), metavar="LIST",
                   help="bring back a list left out before (repeatable)")
    p.add_argument("--exclude", action="append", default=[], metavar="FOLDER",
                   help="notes that stay out of Notion, e.g. projects/work/ (repeatable, remembered)")
    p.add_argument("--include", action="append", default=[], metavar="FOLDER",
                   help="bring back a folder excluded before (repeatable)")
    p.add_argument("--page", default="", help="address of the empty Notion page to use")
    p.add_argument("--lang", choices=sorted(notion.LABELS), default=None, help="language of the page")
    p.add_argument("--key-file", type=Path, default=None, metavar="FILE", help="file that holds the Notion key")
    p.add_argument("--new-key", action="store_true", help="ask for the key again")


def run(a, data: Path, client=Client, say=print, ask=getpass.getpass) -> int:
    files = notion.Files(data)
    if a.switch and a.action != "panels":
        say(f"council notion: {a.action} takes no {a.switch}")
        return 2
    try:
        return {"setup": setup, "preview": preview, "start": start, "stop": stop, "status": status, "no": no,
                "panels": connect_panels}[a.action](
            a, data, files, client, say, ask)
    except (NotionError, OSError) as e:
        say(f"council notion: {e}")
        return 1


def _title(page: dict) -> str:
    cell = next((c for c in (page.get("properties") or {}).values() if c.get("type") == "title"), {})
    return notion._read_text(cell.get("title")) or "(no title)"


def _choose_page(a, files, api, config, say) -> str | None:
    if a.page:
        page = notion.page_id(a.page)
        if not page:
            say("council notion: --page must be the address of a Notion page")
            return None
        api.call("GET", f"/v1/pages/{page}")  # is it shown to the connection
        return page
    if config.get("page"):
        return config["page"]
    found = api.call("POST", "/v1/search", {"filter": {"property": "object", "value": "page"}, "page_size": 100})["results"]
    ids = {p["id"] for p in found}
    top = [p for p in found if not p.get("in_trash") and (p.get("parent") or {}).get("page_id") not in ids
           and (p.get("parent") or {}).get("type") not in ("data_source_id", "database_id", "block_id")]
    if len(top) == 1:
        return top[0]["id"]
    if not top:
        say(HOW)
        return None
    say("The connection sees more than one page. Run this again with --page and the address of the right one:")
    for p in top[:20]:
        say(f"  {_title(p)}  {p.get('url', '')}")
    return None


def _folder(text: str) -> str:
    """An excluded place as it is kept: from the memory's root, a folder with its slash at the end."""
    text = text.strip().replace("\\", "/").removeprefix("./").strip("/")
    return text if not text or text.endswith(".md") else text + "/"


def setup(a, data, files, client, say, ask) -> int:
    config = files.config()
    show = a.show or config.get("show")
    if not show:
        say("Choose what is shown: --show memory (notes, skills, rules) or --show personal (also tasks, plans, health, money, habits, training).")
        say("With personal, what you keep there is also stored on Notion's servers.")
        return 2
    exclude = [x for x in map(_folder, a.exclude) if x]
    if exclude:
        store = Store(data, frozen=True)
        try:
            paths = [p.casefold() for p in store.list()]
        finally:
            store.index.db.close()
        for x in exclude:
            if not any(p.startswith(x.casefold()) for p in paths):
                say(f"council notion: --exclude {x} matches no note; nothing was changed")
                return 2
    token = files.token()
    if a.key_file:
        token = a.key_file.expanduser().read_text(encoding="utf-8").strip()
    elif not token or a.new_key:
        if ask is getpass.getpass and not sys.stdin.isatty():
            say("council notion: run this in a terminal (it asks for the key), or pass --key-file")
            return 2
        say(KEY)
        token = ask("Notion key: ").strip()
    if not token:
        say("council notion: no key given")
        return 2
    api = client(token)
    me = api.call("GET", "/v1/users/me")
    if not os.environ.get("COUNCIL_NOTION_TOKEN"):
        files.write(files.token_file, token + "\n")
    page = _choose_page(a, files, api, config, say)
    if not page:
        return 2
    if page != config.get("page"):
        if api.children(page):
            say("council notion: this page is not empty. Give an empty page: nothing of yours should end up mixed with it.")
            return 2
    without = sorted({*config.get("without", []), *a.without} - set(a.with_))
    back = {_folder(x).casefold() for x in a.include}
    kept = dict.fromkeys(x for x in [*config.get("exclude", []), *exclude] if x.casefold() not in back)
    lists = [x for x in notion.ORDER if x not in without and (show == "personal" or x in notion.MEMORY)]
    config.update(show=show, lists=lists, without=without, exclude=list(kept), page=page, lang=a.lang or config.get("lang", "en"), on=config.get("on") is True)
    config.pop("declined", None)
    files.save_config(config)
    say(f"workspace    {(me.get('bot') or {}).get('workspace_name') or '-'}")
    preview(a, data, files, client, say, ask)
    if not config["on"]:
        say("Nothing has been written to Notion. To begin: council notion start")
    return 0


def preview(a, data, files, client, say, ask) -> int:
    """What the first copy will hold. Reads the notes only."""
    config = files.config()
    if not config.get("lists"):
        say("Not set up: council notion setup")
        return 2
    store = Store(data, frozen=True)
    try:
        pages, held = docs(store, config["lists"], config.get("exclude", ()))
        label, total = notion.LABELS[config["lang"]], 0
        for name in config["lists"]:
            if name in notion.KIND:
                rows = [r for r in Items(store).all(notion.KIND[name]) if not r.get("removed")]
                count, size = len(rows), len(rows)
                held += [(r["title"], why) for r in rows if (why := find_secret("\n".join(str(v) for v in r.values())))]
            else:
                mine = [d for d in pages if d.list == name]
                count, size = len(mine), sum(blocks(d) for d in mine)
            total += size
            say(f"{label[name]:<12} {count}")
        folders: dict[str, int] = {}
        for d in pages:
            if d.list == "notes":
                folder = "/".join(d.key.split("/")[:2]) + "/" if d.key.startswith("projects/") else "(general)"
                folders[folder] = folders.get(folder, 0) + 1
        for folder, n in sorted(folders.items()):
            say(f"  {folder} {n}")
        say(f"About {total} Notion blocks. A free workspace may have a lifetime limit: https://www.notion.com/pricing")
        for path, why in held:
            say(f"held back    {path} (looks like it carries a secret: {why})")
    finally:
        store.index.db.close()
    return 0


def start(a, data, files, client, say, ask) -> int:
    config = files.config()
    if not config.get("page") or not files.token():
        say("Not set up: council notion setup")
        return 2
    config["on"] = True
    files.save_config(config)
    say("On. The service writes the first pages within a minute; `council notion status` shows how it goes.")
    return 0


def stop(a, data, files, client, say, ask) -> int:
    config = files.config()
    if config:
        config["on"] = False
        files.save_config(config)
    say("Off. The pages stay in Notion as they are.")
    return 0


def no(a, data, files, client, say, ask) -> int:
    config = files.config()
    config.update(on=False, declined=True)
    files.save_config(config)
    say("Fine: COUNCIL stays as it is. If you change your mind: council notion setup")
    return 0


def connect_panels(a, data, files, client, say, ask) -> int:
    """on: a new key into every embed of our panel address. The key is never printed."""
    if a.switch == "off":
        panels.forget_key(data)
        say("Panels off. The key is forgotten; the embeds stay where they are.")
        return 0
    try:
        config = panels.load_config(data)
    except ValueError as e:
        say(f"council notion: {e}")
        return 1
    if a.switch == "window":
        if sys.stdout.isatty():
            say("This makes a new key and prints it, so send it straight on: council notion panels window | HizliNot --anahtar")
            return 2
        say(panels.new_key(data, panels.window_file))  # opens the panel "note" only; the window's old key is dead
        return 0
    if a.switch == "pictures":
        painter = panels.Panels(data, client=lambda token, stop: client(token)).painter
        if not painter.look() or not painter.config():
            say("No look was chosen yet." if painter.config() else f"No pictures are named in {panels.config_file(data)}.")
            return 2
        done, failed = painter.run()
        say(f"{done} pictures changed to {painter.look()}." + (f" Not changed: {', '.join(failed)}" if failed else ""))
        return 1 if failed else 0
    if a.switch != "on":
        say("panels       " + ("on" if panels.stored_hash(data) else "off"))
        say("set up       " + (", ".join(n for n in panels.PANELS if n in config) or "nothing"))
        return 0
    address = str(config.get("address", "")).rstrip("/")
    page = files.config().get("page")
    if not address.startswith("https://") or not any(n in config for n in panels.PANELS):
        say(f"council notion: write {panels.config_file(data)} first, with an https \"address\" (docs/notion-tuslar.md)")
        return 2
    if not page or not files.token():
        say("Not set up: council notion setup")
        return 2
    api = client(files.token())
    clocks = str(config.get("clock", "")).rstrip("/")
    found = panels.embeds(api, page, address + "/", clocks + "/" if clocks.startswith("https://") and "weather" in config else "")
    if not found:
        say(f"0 panels connected: no embed of {address}/ on the COUNCIL page. Nothing was changed.")
        return 2
    key = panels.new_key(data)  # from here on the old key is dead
    done = 0
    try:
        for block, url in found:
            api.call("PATCH", f"/v1/blocks/{block}", {"embed": {"url": f"{url.split('#')[0]}#k={key}"}})
            done += 1
    except NotionError as e:
        say(f"council notion: {e}")
    say(f"{done} panels connected." + ("" if done == len(found) else f" {len(found) - done} failed: run it again."))
    return 0 if done == len(found) else 1


def status(a, data, files, client, say, ask) -> int:
    config = files.config()
    if not config.get("lists"):
        say("notion       " + ("not wanted" if config.get("declined") else "not set up"))
        return 0
    try:
        state = files.state()
    except (OSError, ValueError) as e:
        say(f"notion       its record cannot be read: {e}")
        return 1
    label = notion.LABELS[config["lang"]]
    say(f"notion       {'on' if config.get('on') else 'off'}")
    if state.get("ok"):
        say(f"last round   {dt.datetime.fromtimestamp(state['ok']):%Y-%m-%d %H:%M:%S}")
    for name in config["lists"]:
        entry = state.get("lists", {}).get(name)
        say(f"{label[name]:<12} {len(entry['pages']) if entry else 0} pages")
    if state.get("waiting"):
        say(f"waiting      {state['waiting']} pages still to be written")
    for path in state.get("held", []):
        say(f"held back    {path} (looks like it carries a secret)")
    for problem in state.get("problems", []):
        say(f"problem      {problem}")
    if state.get("error"):
        say(f"error        {state['error']}")
    return 1 if config.get("on") and state.get("error") else 0

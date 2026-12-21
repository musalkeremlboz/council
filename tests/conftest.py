import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

PASSWORD = "dogru-sifre-123"


class Recorder:
    """Stands in for subprocess: remembers every command and answers with a chosen exit code.

    It keeps just enough launchd state for `launchctl print` to tell a loaded job from an unloaded one.
    """

    def __init__(self, fail=()):
        self.calls, self.fail, self.loaded = [], fail, set()

    def __call__(self, cmd):
        self.calls.append(cmd)
        bad = any(word in cmd for word in self.fail)
        if cmd[:2] == ["launchctl", "bootstrap"]:
            self.loaded.add(cmd[-1].rsplit("/", 1)[-1].removesuffix(".plist"))
        elif cmd[:2] == ["launchctl", "bootout"]:
            self.loaded.discard(cmd[-1].rsplit("/", 1)[-1])
        elif cmd[:2] == ["launchctl", "print"] and cmd[-1].count("/") == 2:
            bad = cmd[-1].rsplit("/", 1)[-1] not in self.loaded
        return subprocess.CompletedProcess(cmd, 1 if bad else 0, "", "boom" if bad else "")

    def ran(self, *words):
        return [c for c in self.calls if all(w in c for w in words)]


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    (h / ".claude").mkdir(parents=True)
    return h


def make(home, system="Darwin", **kw):
    run = kw.pop("run", Recorder())
    from council import __version__, local

    s = local.Setup(home / ".council", port=8799, home=home, system=system, run=run, say=lambda *_: None, **kw)
    s.healthy = lambda wait=0: __version__
    return s


@pytest.fixture(autouse=True)
def outside_a_host_app(monkeypatch):
    """The suite gives the same result when an agent inside a host app runs it: the hook adds a note there."""
    monkeypatch.delenv("OPENBOT_AGENT_PROCESS", raising=False)


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """No test reads or writes the real home folder, client config or hook state."""
    home = tmp_path / "fake-home"
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.delenv("CODEX_HOME", raising=False)  # Codex's folder is looked up there before the home
    from council import hook

    monkeypatch.setattr(hook, "CONFIG", home / ".config" / "council" / "config.json")
    monkeypatch.setattr(hook, "STATE", home / ".council" / "state")
    # A session start begins a background `sessions sync`: a real one would run outside the fake home.
    from council import transfer

    monkeypatch.setattr(transfer, "detached", lambda argv: None)


def remove_history(vault: Path) -> None:
    """Delete a vault's .git folder. Git marks its object files read-only, and Windows refuses to delete those."""

    def unlock(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)

    shutil.rmtree(vault / ".git", onerror=unlock)


@pytest.fixture
def api(tmp_path, monkeypatch):
    from starlette.testclient import TestClient
    from council.server import build

    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    app, store = build(str(tmp_path / "data"))
    with TestClient(app, base_url="http://127.0.0.1:8765", headers={"Authorization": "Bearer t0k"}) as c:
        yield c, store


def built(data: Path, monkeypatch):
    """A server built on `data`: its app, its store and the MCPServer it made, kept so a test can call its tools."""
    from council import server

    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    app, store = server.build(str(data))
    return app, store, made[0]


@pytest.fixture
def panel_data(tmp_path) -> Path:
    from council.oauth import hash_password
    from council.store import Store

    data = tmp_path / "data"
    store = Store(data)
    store.index.db.close()
    (data / "owner.json").write_text(json.dumps(hash_password(PASSWORD)))
    return data


@pytest.fixture
def panel(panel_data):
    from starlette.testclient import TestClient

    from council.panel.app import build

    app = build(panel_data, background=False)
    client = TestClient(app, base_url="http://127.0.0.1:8766", follow_redirects=False)
    try:
        yield client
    finally:
        client.close()
        app.state.gate.close()


@pytest.fixture
def panel_signed_in(panel):
    r = panel.post("/panel/login", data={"password": PASSWORD})
    assert r.status_code == 303
    return panel


@pytest.fixture
def static_dir() -> Path:
    import council.panel

    return Path(council.panel.__file__).parent / "static"


SECRETS = ("GOVDE-SIRRI", "BASLIK-SIRRI", "MESAJ-SIRRI", "KURAL-SIRRI", "ACIKLAMA-SIRRI", "SORU-SIRRI",
           # the skill's text, the notes every session starts with and a session card, with Turkish letters
           "TARİF-SIRRI", "ZAMAN-SIRRI", "ÇEKİRDEK-SIRRI", "İPLİK-SIRRI", "KART-SIRRI", "OTURUM-SIRRI")
ODD_FOLDER = "not & 'adı' 🗂"  # a space, an ampersand, an apostrophe, a non-ASCII letter and an emoji; legal on every system


@pytest.fixture
def leaky(tmp_path) -> Path:
    """A memory whose every kind of text (body, heading, message, rule, commit reason, question, skill, the notes
    loaded at every start, a session card) carries a marker from SECRETS, so a test can prove an address gives
    none of them away."""
    import time

    from council.check import add_question
    from council.learn import Learning
    from council.oauth import hash_password
    from council.store import Store
    from council.usage import Usage

    data = tmp_path / "data"
    store = Store(data)
    try:
        store.write(f"projects/{ODD_FOLDER}/plan.md", "# Plan\n\nGOVDE-SIRRI is in the body.\n\n## BASLIK-SIRRI\n\nmore\n",
                    reason="ACIKLAMA-SIRRI")
        store.write("projects/ev/kaynak.md", "# Kaynak\n\nGOVDE-SIRRI again.\n\n### BASLIK-SIRRI\n")
        store.write("projects/ev/baglanti.md",
                    "# Bağlantı\n\nSee [[kaynak]] and [again](kaynak.md) and [[yok-boyle-bir-not]].\n")
        Learning(store).write_skill("kira odeme", "when the rent is due ZAMAN-SIRRI", "1. open the bank app TARİF-SIRRI",
                                    "the user said so")
        for path, marker in (("core.md", "ÇEKİRDEK-SIRRI"), ("threads.md", "İPLİK-SIRRI")):
            note = store.read(path)
            store.write(path, note.text + f"\n## {marker}\n\n{marker} is in the body.\n", expected_sha=note.sha)
        store.upsert_session("sess0001", "KART-SIRRI", "OTURUM-SIRRI is on the card.")
        Learning(store).add_rule("KURAL-SIRRI always answer short")
        add_question(store, "SORU-SIRRI where is the rent", ["projects/ev/kaynak.md"])
    finally:
        store.index.db.close()
    now = time.time()
    usage = Usage(data / "usage.sqlite3")
    try:
        hit = [{"path": "projects/ev/kaynak.md", "heading": "BASLIK-SIRRI", "score": 2.5},
               {"path": f"projects/{ODD_FOLDER}/plan.md", "heading": "BASLIK-SIRRI", "score": 1.0}]
        usage.record("start", "s1", "MESAJ-SIRRI", 10, None, [], ts=now - 50)
        usage.record("inject", "s1", "MESAJ-SIRRI", 300, 2.5, hit, ts=now - 40)
        usage.record("read", "s1", "MESAJ-SIRRI", 80, None, hit[:1], ts=now - 30)
        usage.record("search", "s1", "MESAJ-SIRRI", 120, 2.5, hit, ts=now - 20)
    finally:
        usage.db.close()
    (data / "backup.json").write_text(json.dumps({"first_run": now - 100, "last_ok": now - 10, "error": ""}))
    (data / "owner.json").write_text(json.dumps(hash_password(PASSWORD)))
    return data


@pytest.fixture
def leaky_panel(leaky):
    from starlette.testclient import TestClient

    from council.panel.app import build

    app = build(leaky, background=False)
    client = TestClient(app, base_url="http://127.0.0.1:8766", follow_redirects=False)
    try:
        assert client.post("/panel/login", data={"password": PASSWORD}).status_code == 303
        yield client
    finally:
        client.close()
        app.state.gate.close()


def approve_scope(shop, sid, project="atlas", area="."):
    """Act as the owner, separately from a tool caller."""
    from council import assignments
    from council.workshop import key

    with shop.change() as state:
        agent = shop._session(state, sid)
        if assignments.select(state, key(sid), agent, project, area, ""):
            return
        request = assignments.request(state, key(sid), agent, project, area, "test")
    return shop.decide(request["id"], "approved")["id"]

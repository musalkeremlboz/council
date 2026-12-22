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
def owner_data(tmp_path) -> Path:
    from council.oauth import hash_password
    from council.store import Store

    data = tmp_path / "data"
    store = Store(data)
    store.index.db.close()
    (data / "owner.json").write_text(json.dumps(hash_password(PASSWORD)))
    return data

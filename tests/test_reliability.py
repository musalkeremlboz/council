import json
import sqlite3
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest

from conftest import make
from council import local, server
from council.context import bootstrap
from council.store import Store, StoreError


@pytest.mark.parametrize("command", ["commit", "diff", "add"])
def test_failed_history_can_be_repaired_without_replaying_log(tmp_path, command):
    s = Store(tmp_path)
    real = s._git
    with patch.object(s, "_git", side_effect=lambda *a: subprocess.CompletedProcess(a, 128, "", "")
                      if a[0] == command else real(*a)):
        with pytest.raises(StoreError, match="Disk change saved.*history"):
            s.append_log("once only", [], "abcdef01")
    assert s.diagnostics()["history"] == "pending"
    s.repair()
    s.repair()
    assert s.diagnostics()["ok"]
    assert s._git("show", "HEAD:" + s.list("log/")[0]).stdout.count("once only") == 1


def test_only_requested_paths_committed_and_restored(tmp_path):
    s = Store(tmp_path / "data")
    (s.vault / "unrelated.txt").write_text("not a note")
    s._git("add", "unrelated.txt")
    (s.vault / "scratch.txt").write_text("scratch")
    s.write("note[1].md", "content")
    s.move("note[1].md", "moved.md")
    s.write("discard.md", "discard")
    s.remove("discard.md")
    remote = tmp_path / "remote"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    s._git("remote", "add", "backup", str(remote))
    with patch.object(s, "_mirror", side_effect=OSError()):
        assert not s.backup()["ok"]
        assert s.diagnostics()["backup"] == "failed"
    assert s.backup()["ok"]
    restored = tmp_path / "restored"
    subprocess.run(["git", "clone", "-q", "-b", "main", str(remote), str(restored / "vault")], check=True)
    copy = Store(restored, readonly=True)
    assert copy.read("moved.md").text == "content"
    assert copy.index.search("content")
    assert s._git("diff", "--cached", "--name-only").stdout.strip() == "unrelated.txt"
    assert not any(copy.vault.glob("*.txt"))
    assert not copy.exists("discard.md") and not copy.exists("note[1].md")


def test_failed_index_self_heals(tmp_path):
    s = Store(tmp_path)
    with patch.object(s.index, "update_file", side_effect=sqlite3.OperationalError()):
        with pytest.raises(StoreError, match="Pending: index"):
            s.write("repair.md", "quicksilver")
    assert s.diagnostics()["index_lag"] == 1
    s.index.sync(s.vault, incremental=True)
    assert s.index.search("quicksilver") and s.diagnostics()["ok"]


def test_external_changes_become_searchable_without_restart(api, monkeypatch):
    c, s = api
    monkeypatch.setattr(server, "SCAN_SECONDS", 0.05)
    s.write("outside.md", "sunflower")
    (s.vault / "outside.md").write_text("cucumber")
    deadline = time.monotonic() + 8
    while not s.index.search("cucumber") and time.monotonic() < deadline:
        time.sleep(0.05)
    assert s.index.search("cucumber") and not s.index.search("sunflower")
    (s.vault / "outside.md").unlink()
    while s.index.search("cucumber") and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not s.index.search("cucumber")


def test_diagnostics_private_and_liveness_independent(api):
    c, s = api
    assert c.get("/api/health", headers={"Authorization": "Bearer wrong"}).status_code == 401
    with patch.object(s, "_git", side_effect=StoreError("secret")):
        result = c.get("/api/health").json()
        assert not result["ok"] and result["history"] == "unavailable" and "secret" not in str(result)
        assert c.get("/health").json()["ok"]


def test_slow_hook_does_not_block_liveness(api, monkeypatch):
    c, s = api
    entered, release = threading.Event(), threading.Event()

    def slow(*a, **kw):
        entered.set()
        release.wait(8)
        return "ok"

    monkeypatch.setattr(server, "bootstrap", slow)
    with ThreadPoolExecutor(max_workers=2) as pool:
        slow_request = pool.submit(c.post, "/api/context", json={"session_id": "one"})
        try:
            assert entered.wait(4)
            assert pool.submit(c.get, "/health").result(timeout=3).status_code == 200
            assert not slow_request.done()
        finally:
            release.set()
        assert slow_request.result().status_code == 200


@pytest.mark.parametrize("restored", [True, False])
def test_unverified_update_rolls_back_and_never_announces(home, restored):
    setup = make(home, system="Windows")
    setup.service_installed = lambda: True
    setup.restart_service = lambda: True
    setup.healthy = lambda wait, expected: local.__version__ if restored else None
    assert local.update(setup, latest=lambda: "v9.0.0") == 1
    state = json.loads((setup.data / "update.json").read_text())
    assert "installed" not in state and not local.update_notice(setup.data)
    assert ("previous version restored" if restored else "restart failed") in state["error"]
    assert setup.run.ran("pip")[-1][-1].endswith("@v" + local.__version__)


def test_oversize_fixed_notes_leave_room_for_recent_card(tmp_path):
    s = Store(tmp_path)
    s.upsert_session("abcd1234", "latest", "recent-card-marker" + "x" * 400)
    rules = "\n".join(f"- {i} " + "a" * 130 for i in range(80))
    s.write("rules.md", rules, expected_sha=s.read("rules.md").sha)
    text = bootstrap(s)
    assert "recent-card-marker" in text and "not shown" in text
    assert s.read("rules.md").text == rules


@pytest.mark.parametrize("line", [90, 101, 113, 124, 130, 137, 149, 160])
def test_the_recent_card_has_its_room_whatever_the_length_of_the_lines(tmp_path, line):
    s = Store(tmp_path)
    s.upsert_session("abcd1234", "latest", "recent-card-marker" + "x" * 400)
    s.write("rules.md", "\n".join(f"- {i} " + "a" * line for i in range(120)), expected_sha=s.read("rules.md").sha)
    first, second = bootstrap(s), bootstrap(s)  # with the notice about long notes, and without it
    assert "council_shorten" in first and "council_shorten" not in second
    assert all("recent-card-marker" in t and len(t) <= 9000 for t in (first, second))


def test_repair_retries_staged_deletion(tmp_path):
    s = Store(tmp_path)
    s.write("gone.md", "x")
    real = s._git
    with patch.object(s, "_git", side_effect=lambda *a: subprocess.CompletedProcess(a, 128, "", "")
                      if a[0] == "commit" else real(*a)):
        with pytest.raises(StoreError, match="Pending"):
            s.remove("gone.md")
    s.repair()
    assert s.diagnostics()["ok"]
    assert "gone.md" not in s._git("ls-tree", "-r", "--name-only", "HEAD").stdout

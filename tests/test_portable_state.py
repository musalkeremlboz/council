"""Real git history and a separate authenticated state archive, with made-up records."""
import json
import os
import sqlite3
import subprocess

import pytest

from council import cli
from council.learn import Learning
from council.store import Store
from council.usage import Usage


@pytest.fixture
def source(tmp_path):
    s = Store(tmp_path / "original")
    key = tmp_path / "key"
    key.write_bytes(os.urandom(32))
    key.chmod(0o600)
    l = Learning(s)
    path = l.write_skill("Verify backup", "When moving files", "1. Copy\n2. Check hashes", "A partial copy",
                         session="creation")["path"]
    l.feedback(path, "helped", "independent")
    for _ in range(8):
        l.note_pointed([path])
    assert path in l._muted()
    usage = Usage(s.data / "usage.sqlite3")
    usage.record("read", session="private-session", hits=[{"path": path}])
    usage.db.close()
    (s.data / "token").write_text("do-not-copy")
    (s.data / "owner.json").write_text("do-not-copy")
    (s.data / "questions.json").write_text("[]")
    return s, key, path


def test_roundtrip_in_new_dir_and_undo(source, tmp_path):
    s, key, path = source
    archive, target = tmp_path / "state", tmp_path / "new"
    assert cli.main(["--data", str(s.data), "snapshot", "--key-file", str(key), "--output", str(archive)]) == 0
    assert b"private-session" not in archive.read_bytes()
    old = s._checked("rev-parse", "HEAD")
    s.write("later.md", "# later")
    args = ["recover", "--source", str(s.vault), "--archive", str(archive), "--key-file", str(key),
            "--output", str(target)]
    assert cli.main(args) == 0
    copy = Store(target)
    assert copy._checked("rev-parse", "HEAD") == old and not copy.exists("later.md")
    assert not copy._checked("remote")
    assert (target / "learning.json").read_bytes() == (s.data / "learning.json").read_bytes()
    assert not (target / "token").exists() and not (target / "owner.json").exists()
    with sqlite3.connect(target / "usage.sqlite3") as db:
        assert db.execute("select session from events").fetchone()[0] == "private-session"
    l = Learning(copy)
    assert path in l._muted()
    assert len(l._load()["feedback"]) == 1
    l.unlearn("creation")
    assert not copy.exists(path) and s.exists(path)
    assert cli.main(args) != 0
    assert not copy.exists(path)


def test_invalid_key_corruption_and_existing_file(source, tmp_path):
    s, key, _ = source
    arc = tmp_path / "snapshot"
    cmd = ["--data", str(s.data), "snapshot", "--key-file", str(key), "--output", str(arc)]
    assert cli.main(cmd) == 0
    assert cli.main(cmd) != 0
    raw = arc.read_bytes()
    old = key.read_bytes()
    args = ["recover", "--source", str(s.vault), "--archive", str(arc), "--key-file", str(key),
            "--output", str(tmp_path / "test")]
    key.write_bytes(os.urandom(32))
    assert cli.main(args) != 0
    key.write_bytes(old)
    arc.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    assert cli.main(args) != 0
    assert not (tmp_path / "test").exists()


def test_remote_restore_and_versions(source, tmp_path):
    s, key, path = source
    remote = tmp_path / "offsite"
    subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
    s._checked("remote", "add", "backup", str(remote))
    cmd = ["--data", str(s.data), "backup", "--state-key", str(key)]
    assert cli.main(cmd) == 0
    first = s._checked("ls-remote", "backup", "refs/heads/council-state").split()[0]
    assert s.diagnostics()["state_backup"] == "ok"
    s.write("between.md", "# independent")
    assert cli.main([*cmd, "--state-daily"]) == 0
    assert s._checked("ls-remote", "backup", "refs/heads/council-state").split()[0] == first
    assert s._checked("ls-remote", "backup", "refs/heads/main").split()[0] == s._checked("rev-parse", "HEAD").strip()
    s.write("second.md", "# new")
    assert cli.main(cmd) == 0
    assert "learning.json" not in s._checked("ls-tree", "-r", "HEAD")
    assert s._checked("ls-tree", "--name-only", "backup/council-state").strip() == "state.enc"
    for name, revision in [("latest", []), ("previous", ["--revision", first])]:
        dest = tmp_path / name
        assert cli.main(["recover", "--source", str(remote), "--key-file", str(key),
                         "--output", str(dest), *revision]) == 0
        restored = Store(dest)
        assert restored.exists("second.md") == (name == "latest")
        assert (dest / "questions.json").read_text() == "[]"
        assert path in Learning(restored)._muted()
    key.write_bytes(os.urandom(32))
    assert cli.main(cmd) != 0
    assert json.loads((s.data / "backup.json").read_text())["state_error"]
    assert s.backup()["ok"]
    assert s.diagnostics()["state_backup"] == "failed"


def test_corrupt_learning_stops_snapshot(source, tmp_path):
    s, key, _ = source
    (s.data / "learning.json").write_text("{")
    out = tmp_path / "bad"
    assert cli.main(["--data", str(s.data), "snapshot", "--key-file", str(key), "--output", str(out)]) != 0
    assert not out.exists()


def test_existing_timer_opts_in_with_a_local_path(source, monkeypatch):
    store, key, _ = source
    calls = []
    monkeypatch.setattr(Store, "backup", lambda self, **args: calls.append(args) or {"ok": True})
    (store.data / "state-key.path").write_text(str(key), encoding="utf-8")
    assert cli.main(["--data", str(store.data), "backup"]) == 0
    assert calls == [dict(state_daily=True, state_key=key)]

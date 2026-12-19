"""`council sessions …` and `council connect codex …` reach the hook's commands, and the files `copy_hook`
installs work on their own, next to nothing else of the package."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from council import cli, hook, local


def test_council_sessions_and_connect_reach_the_hooks_commands(monkeypatch):
    seen = []
    monkeypatch.setattr(hook, "sessions_cli", lambda argv: seen.append(("sessions", argv)) or 0)
    monkeypatch.setattr(hook, "connect_cli", lambda argv: seen.append(("connect", argv)) or 3)
    assert cli.main(["sessions", "list"]) == 0
    assert cli.main(["oturumlar", "list", "--limit", "3"]) == 0
    assert cli.main(["sessions", "sync", "--dry-run"]) == 0
    assert cli.main(["bagla", "codex"]) == 3                               # the hook's exit code is the command's
    assert cli.main(["connect", "codex", "--force", "--replace"]) == 3
    assert seen == [("sessions", ["list"]), ("sessions", ["list", "--limit", "3"]), ("sessions", ["sync", "--dry-run"]),
                    ("connect", ["codex"]), ("connect", ["codex", "--force", "--replace"])]


def test_these_commands_create_no_data_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(hook, "sessions_cli", lambda argv: 0)
    data = tmp_path / "nowhere"
    assert cli.main(["--data", str(data), "sessions", "list"]) == 0
    assert not data.exists()


def test_the_installed_files_work_alone(tmp_path):
    """What ``copy_hook`` installs, in a folder of its own, run as the computer would run it: the `sessions`
    command works, and a hook without ``transfer.py`` still answers a Stop event."""
    home, config = tmp_path / "home", tmp_path / "no-such-config.json"
    home.mkdir()
    folder = tmp_path / "installed"
    setup = local.Setup(tmp_path / "data", home=home, system="Darwin", run=lambda cmd: None, say=lambda *_: None)
    setup.hook = folder / "hook.py"
    setup.copy_hook()
    assert sorted(p.name for p in folder.iterdir()) == ["codex_link.py", "hook.py", "transfer.py"]
    env = {"HOME": str(home), "USERPROFILE": str(home), "COUNCIL_CONFIG": str(config), "PATH": "/usr/bin:/bin"}

    r = subprocess.run([sys.executable, str(folder / "hook.py"), "sessions", "list"], env=env, cwd=folder,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert "No sessions of yours on this computer." in r.stdout

    (folder / "transfer.py").unlink()
    stop = json.dumps({"hook_event_name": "Stop", "session_id": "x", "stop_hook_active": True})
    r = subprocess.run([sys.executable, str(folder / "hook.py")], env=env, cwd=folder, input=stop,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr

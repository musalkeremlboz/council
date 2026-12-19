import contextlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

from council import __version__, local, migrate
from council.context import bootstrap
from council.store import Store

from conftest import Recorder, make  # noqa: F401


def hook_commands(home, event):
    settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    return [h["command"] for e in settings["hooks"][event] for h in e["hooks"]]


def test_install_sets_everything_up_and_keeps_other_settings(home):
    (home / ".claude" / "settings.json").write_text(json.dumps({
        "model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other-tool"}]}]}}), encoding="utf-8")
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {"other": {"url": "http://x"}}, "projects": {}}), encoding="utf-8")
    s = make(home)
    assert local.install(s) == 0

    assert (home / "Library/LaunchAgents/ai.council.memory.plist").exists()
    assert (home / "Library/LaunchAgents/ai.council.update.plist").exists()
    assert s.run.ran("launchctl", "bootstrap")
    cfg = json.loads((home / ".config/council/config.json").read_text(encoding="utf-8"))
    assert cfg["url"] == "http://127.0.0.1:8799" and cfg["token"] == (home / ".council/token").read_text(encoding="utf-8").strip()
    assert (home / ".council/hook.py").exists()

    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["model"] == "x"
    assert hook_commands(home, "Stop")[0] == "other-tool" and ".council/hook.py" in hook_commands(home, "Stop")[1]
    assert all(".council/hook.py" in hook_commands(home, e)[-1] for e in ("SessionStart", "UserPromptSubmit"))
    assert (home / ".claude/settings.json.before-council").exists()
    cj = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
    assert cj["mcpServers"]["other"] and cj["mcpServers"]["council"]["url"] == "http://127.0.0.1:8799/mcp"
    assert s.hooks_installed()


def test_install_twice_does_not_duplicate(home):
    s = make(home)
    local.install(s)
    local.install(make(home))
    assert len(hook_commands(home, "SessionStart")) == 1
    threads = Store(home / ".council").read("threads.md").text
    assert threads.count("Bring the user's existing memory over") == 1


def test_install_strips_old_board_hooks_and_keeps_the_others(home):
    mine = "python3 /h/.council/hook.py"
    board = {"type": "command", "command": mine + " board", "async": True, "timeout": 10}
    (home / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
        "SubagentStart": [{"hooks": [board]}],  # only the board's: the entry and the event go
        "Stop": [{"hooks": [board, {"type": "command", "command": "other-tool"}]}],
        "PreToolUse": [{"matcher": "*", "hooks": [board]}]}}), encoding="utf-8")
    cfg = home / ".config/council/config.json"
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({"url": "http://127.0.0.1:8799", "board": "on"}), encoding="utf-8")
    local.install(make(home))
    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "SubagentStart" not in settings["hooks"]
    assert not any(local.is_board(h) for es in settings["hooks"].values() for e in es for h in e["hooks"])
    assert hook_commands(home, "Stop")[0] == "other-tool" and ".council/hook.py" in hook_commands(home, "Stop")[1]
    assert all(e["hooks"] for es in settings["hooks"].values() for e in es)
    assert "board" not in json.loads(cfg.read_text(encoding="utf-8"))


def test_install_refuses_to_replace_another_memory(home):
    cfg = home / ".config/council/config.json"
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({"url": "https://memory.example.com", "token": "t"}), encoding="utf-8")
    s = make(home)
    assert local.install(s) == 1
    assert json.loads(cfg.read_text(encoding="utf-8"))["url"] == "https://memory.example.com"
    assert not s.run.calls and not (home / ".claude/settings.json").exists()
    assert local.install(make(home), force=True) == 0
    assert json.loads(cfg.read_text(encoding="utf-8"))["url"] == "http://127.0.0.1:8799"


def test_install_without_auto_update(home):
    s = make(home)
    local.install(s, auto_update=False)
    assert not (home / "Library/LaunchAgents/ai.council.update.plist").exists()
    assert not s.updater_installed()


def test_uninstall_removes_only_ours_and_keeps_notes(home):
    (home / ".claude/settings.json").write_text(json.dumps(
        {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other-tool"}]}]}}), encoding="utf-8")
    s = make(home)
    local.install(s)
    local.uninstall(s)
    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["hooks"] == {"Stop": [{"hooks": [{"type": "command", "command": "other-tool"}]}]}
    assert "council" not in json.loads((home / ".claude.json").read_text(encoding="utf-8"))["mcpServers"]
    assert not (home / "Library/LaunchAgents/ai.council.memory.plist").exists()
    assert not (home / ".config/council/config.json").exists()
    assert (home / ".council/vault/core.md").exists()


def test_invalid_settings_file_is_left_alone(home):
    (home / ".claude/settings.json").write_text("{not json", encoding="utf-8")
    assert local.install(make(home)) == 0
    assert (home / ".claude/settings.json").read_text(encoding="utf-8") == "{not json"


def test_linux_uses_systemd_user_units(home):
    s = make(home, system="Linux")
    assert local.install(s) == 0
    unit = (home / ".config/systemd/user/council.service").read_text(encoding="utf-8")
    assert "council.cli" in unit and "serve --port 8799" in unit
    assert s.run.ran("systemctl", "--user", "enable", "council-update.timer")
    local.uninstall(s)
    assert not (home / ".config/systemd/user/council.service").exists()


def test_linux_without_user_systemd_reports_it(home):
    s = make(home, system="Linux", run=Recorder(fail=("daemon-reload",)))
    assert local.install(s) == 1


def test_windows_uses_login_entry_and_scheduled_task(home, monkeypatch):
    registry, spawned = {}, []

    def run_value(self, command):
        if command is None:
            registry.clear()
        elif command:
            registry["cmd"] = command
        return bool(registry)

    monkeypatch.setattr(local.Setup, "_win_run_value", run_value)
    s = make(home, system="Windows", spawn=spawned.append)
    assert local.install(s) == 0
    assert "council.cli" in registry["cmd"] and "serve" in registry["cmd"]
    assert spawned and spawned[0][-3:] == ["serve", "--port", "8799"]
    assert s.run.ran("schtasks", "/Create", "COUNCIL Update")
    assert "\\" not in hook_commands(home, "SessionStart")[0] or sys.platform != "win32"
    (home / ".council/service.pid").write_text("4242", encoding="utf-8")
    s.healthy = lambda wait=0: None
    local.uninstall(s)
    assert not registry and s.run.ran("taskkill", "4242") and s.run.ran("schtasks", "/Delete")


class FakeWinreg:
    """A Run key that allows reading only, as in a sandbox that refuses registry writes (Codex on Windows)."""

    HKEY_CURRENT_USER, KEY_QUERY_VALUE, KEY_SET_VALUE, REG_SZ = object(), 1, 2, 1

    def __init__(self, values=None, readable=True):
        self.values, self.readable = dict(values or {}), readable

    def _key(self, access):
        if access & self.KEY_SET_VALUE or not self.readable:
            raise PermissionError(5, "Access is denied")
        return contextlib.nullcontext(self)

    def OpenKey(self, root, path, reserved=0, access=1):
        return self._key(access)

    def CreateKeyEx(self, root, path, reserved=0, access=2):
        return self._key(access)

    def QueryValueEx(self, key, name):
        if name not in self.values:
            raise FileNotFoundError(2, "not found")
        return self.values[name], self.REG_SZ


@pytest.mark.parametrize("values, expected", [({local.WIN_RUN_NAME: "pythonw serve"}, True), ({}, False)])
def test_windows_status_reads_the_login_entry_without_write_access(home, monkeypatch, values, expected):
    monkeypatch.setitem(sys.modules, "winreg", FakeWinreg(values))
    s = make(home, system="Windows")
    assert s.service_installed() is expected
    assert local.status(s) == 0


def test_windows_status_survives_an_unreadable_registry(home, monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", FakeWinreg(readable=False))
    said = []
    s = make(home, system="Windows")
    s.say = said.append
    assert s.service_installed() is None
    assert local.status(s) == 0
    assert any("could not be read" in line for line in said)


def test_port_is_remembered(home):
    local.install(make(home))
    assert local.Setup(home / ".council", home=home).port == 8799


# ---------------------------------------------------------------- updates

def test_version_order():
    assert local.version_tuple("v0.10.0") > local.version_tuple("0.9.3")
    assert local.version_tuple("v0.2.0") == local.version_tuple("0.2.0")


def test_update_installs_newer_release_and_tells_the_agent_once(home):
    s = make(home)
    local.install(s)
    s.run.calls.clear()
    s.healthy = lambda wait=0, expected=None: "9.0.0"
    assert local.update(s, latest=lambda: "v9.0.0") == 0
    pip = s.run.ran("pip", "install")
    assert pip and pip[0][-1].endswith("@v9.0.0") and pip[0][0] == sys.executable
    assert s.run.ran("launchctl", "kickstart")
    store = Store(home / ".council")
    first = bootstrap(store)
    assert f"updated itself from {__version__} to 9.0.0" in first
    assert "updated itself" not in bootstrap(store)


def test_update_does_nothing_when_current(home):
    s = make(home)
    assert local.update(s, latest=lambda: "v" + __version__) == 0
    assert not s.run.ran("pip")
    assert local.update(s, latest=lambda: "v0.0.1") == 0
    assert not s.run.ran("pip")


def test_update_failures_are_recorded(home):
    s = make(home, run=Recorder(fail=("pip",)))
    s.data.mkdir(parents=True, exist_ok=True)
    assert local.update(s, latest=lambda: None) == 1
    assert local.update(s, latest=lambda: "v9.0.0") == 1
    state = json.loads((s.data / "update.json").read_text(encoding="utf-8"))
    assert "v9.0.0" in state["error"] and "installed" not in state
    store = Store(s.data)
    assert "automatic update" not in bootstrap(store)  # one failed check (a laptop offline) is not news
    state["error_since"] = time.time() - 4 * 86400
    (s.data / "update.json").write_text(json.dumps(state), encoding="utf-8")
    assert "automatic update is failing" in bootstrap(store)
    assert "automatic update" not in bootstrap(store)  # told once, then again only after a week


# ---------------------------------------------------------------- existing memory

def agent_home(home):
    (home / ".claude/CLAUDE.md").write_text("# About me\n\nShort answers, please.", encoding="utf-8")
    # Claude Code names a project's folder after its path, every other character turned into a dash
    mem = home / ".claude/projects" / (re.sub(r"[^A-Za-z0-9]", "-", str(home)) + "-blog") / "memory"
    mem.mkdir(parents=True)
    (mem / "MEMORY.md").write_text("- [Db](db-choice.md)", encoding="utf-8")
    (mem / "db-choice.md").write_text("---\nname: db-choice\n---\n\nThe blog uses SQLite.", encoding="utf-8")
    (home / ".codex").mkdir()
    (home / ".codex/AGENTS.md").write_text("Always run the tests.", encoding="utf-8")
    return home


def test_agent_memory_files_are_found_and_copied_once(home):
    store = Store(home / ".council")
    found = migrate.detect(agent_home(home))
    assert found == [{"kind": "agents", "path": str(home), "notes": 3}]
    assert migrate.run(store, found, say=lambda *_: None) == 3
    notes = sorted(n for n in store.list() if n.startswith("imported/"))
    assert notes == ["imported/claude-code/blog/db-choice.md", "imported/claude-code/claude.md", "imported/codex/agents.md"]
    assert "The blog uses SQLite." in store.read(notes[0]).text and "Imported from" in store.read(notes[0]).text
    thread = store.read("threads.md").text
    assert "Bring the user's existing memory over" in thread and "offer to retire them" in thread
    assert migrate.summary(store) == (3, [str(home)])
    assert store.index.search("SQLite")[0]["path"] == "imported/claude-code/blog/db-choice.md"
    assert migrate.run(store, migrate.detect(home), say=lambda *_: None) == 0
    assert (home / ".claude/CLAUDE.md").read_text(encoding="utf-8") == "# About me\n\nShort answers, please."


def test_agent_is_asked_even_when_nothing_was_found(home):
    store = Store(home / ".council")
    assert migrate.detect(home) == []
    migrate.run(store, [], say=lambda *_: None)
    assert "not under `imported/` yet" in store.read("threads.md").text


def vault_folder(tmp_path):
    v = tmp_path / "Brain"
    (v / "01-Companion").mkdir(parents=True)
    (v / "01-Companion/Core.md").write_text("# Core\n\nLikes tea.", encoding="utf-8")
    return v


def test_known_vault_maps_onto_core_only_while_memory_is_fresh(home, tmp_path):
    v = vault_folder(tmp_path)
    (home / ".claude.json").write_text(json.dumps({"projects": {str(v): {}, str(tmp_path / "gone"): {}}}), encoding="utf-8")
    found = migrate.detect(home)
    assert found == [{"kind": "vault", "path": str(v), "notes": 1}]

    used = Store(home / "used")
    used.write("projects/a/project.md", "# A")
    said = []
    assert migrate.run(used, found, say=said.append) == 0 and "already in use" in said[0]
    assert "Likes tea" not in used.read("core.md").text

    fresh = Store(home / "fresh")
    assert migrate.run(fresh, found, say=lambda *_: None) == 1
    assert "Likes tea." in fresh.read("core.md").text


def test_named_folder_is_copied_with_its_layout(home, tmp_path):
    src = tmp_path / "My Notes"
    (src / "work" / ".hidden").mkdir(parents=True)
    (src / "work/plan one.md").write_text("Ship it.", encoding="utf-8")
    (src / "work/.hidden/x.md").write_text("no", encoding="utf-8")
    (src / "readme.txt").write_text("no", encoding="utf-8")
    store = Store(home / ".council")
    assert migrate.kind_of(src) == "folder"
    migrate.run(store, [{"kind": "folder", "path": str(src)}], say=lambda *_: None, explicit=True)
    assert [n for n in store.list() if n.startswith("imported/")] == ["imported/my-notes/work/plan-one.md"]


def test_single_file_can_be_imported_and_repeating_adds_nothing(home, tmp_path):
    f = tmp_path / "Facts About Me.md"
    f.write_text("Lives in Izmir.", encoding="utf-8")
    store = Store(home / ".council")
    assert migrate.kind_of(f) == "file"
    said = []
    assert migrate.run(store, [{"kind": "file", "path": str(f)}], say=said.append, explicit=True) == 1
    assert "imported 1 note from" in said[0]
    assert "imported/files/facts-about-me.md" in store.list()
    assert migrate.run(store, [{"kind": "file", "path": str(f)}], say=said.append, explicit=True) == 0


def test_install_stops_when_the_port_belongs_to_another_program(home, monkeypatch):
    s = make(home)
    s.healthy = lambda wait=0: None
    monkeypatch.setattr(local, "_port_taken", lambda port: True)
    said = []
    s.say = said.append
    assert local.install(s) == 1
    assert any("--port 8800" in line for line in said) and not s.run.ran("launchctl", "bootstrap")


def test_status_reports_connections_and_imports(home):
    agent_home(home)
    s = make(home)
    local.install(s)
    said = []
    s.say = said.append
    assert local.status(s) == 0
    text = "\n".join(said)
    assert "mcp tools    connected to Claude Code" in text and "imported     3 notes, from:" in text


def tool_entries(home):
    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    return [e for e in settings["hooks"].get("PreToolUse", []) if any(".council/hook.py" in h["command"] for h in e["hooks"])]

def test_install_registers_the_sub_agent_hook_with_its_matcher(home):
    (home / ".claude/settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "other-tool"}]}]}}), encoding="utf-8")
    s = make(home)
    local.install(s); local.install(s)                                   # twice: no duplicate
    entries = tool_entries(home)
    assert len(entries) == 1 and entries[0]["matcher"] == "Agent|Task|mcp__ccd_session__start_session" and entries[0]["hooks"][0]["timeout"] == 5
    assert hook_commands(home, "PreToolUse")[0] == "other-tool"          # the user's own entry survives
    assert s.hooks_installed() and s.tool_hooks_installed()

def test_an_old_matcher_of_ours_is_refreshed_in_place(home):
    s = make(home); local.install(s)
    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    settings["hooks"]["PreToolUse"][0]["matcher"] = "Task"
    (home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
    local.install(s)
    assert [e["matcher"] for e in tool_entries(home)] == ["Agent|Task|mcp__ccd_session__start_session"]

def three_hook_install(home):
    """An installation made by a release that knew only the memory hooks."""
    s = make(home); local.install(s)
    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    del settings["hooks"]["PreToolUse"]
    (home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
    return s

def test_an_older_installation_still_counts_as_installed_and_gets_the_hook_added(home):
    s = three_hook_install(home)
    assert s.hooks_installed() and not s.tool_hooks_installed()
    assert s.ensure_tool_hooks() is True and s.tool_hooks_installed()
    assert s.ensure_tool_hooks() is False                                 # nothing left to do

def test_ensure_leaves_a_computer_without_our_hooks_alone(home):
    (home / ".claude/settings.json").write_text(json.dumps({"hooks": {"Stop": [
        {"hooks": [{"type": "command", "command": "other-tool"}]}]}}), encoding="utf-8")
    before = (home / ".claude/settings.json").read_text(encoding="utf-8")
    assert make(home).ensure_tool_hooks() is False
    assert (home / ".claude/settings.json").read_text(encoding="utf-8") == before

def test_ensure_leaves_invalid_settings_alone(home):
    s = three_hook_install(home)
    (home / ".claude/settings.json").write_text("{not json", encoding="utf-8")
    assert s.ensure_tool_hooks() is False and (home / ".claude/settings.json").read_text(encoding="utf-8") == "{not json"

def test_uninstall_removes_the_sub_agent_hook_and_keeps_the_users(home):
    (home / ".claude/settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "other-tool"}]}]}}), encoding="utf-8")
    s = make(home); local.install(s); local.uninstall(s)
    assert json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"] == {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "other-tool"}]}]}

def test_status_reports_delegation_on_its_own_line(home):
    s = three_hook_install(home)
    said = []; s.say = said.append
    local.status(s)
    text = "\n".join(said)
    assert "hooks        installed" in text and "delegation   enforce · hook not registered" in text
    s.ensure_tool_hooks()
    cfg = json.loads((home / ".config/council/config.json").read_text(encoding="utf-8"))
    (home / ".config/council/config.json").write_text(json.dumps({**cfg, "delegation": "off"}), encoding="utf-8")
    said.clear(); local.status(s)
    assert "delegation   off" in "\n".join(said) and "not registered" not in "\n".join(said)

def test_the_service_adds_the_hook_only_on_an_installer_made_setup(home, monkeypatch):
    from council import cli
    s = three_hook_install(home)
    seen = []
    monkeypatch.setattr(local, "Setup", lambda *a, **k: s)
    monkeypatch.setattr(s, "ensure_tool_hooks", lambda: seen.append("ensured") or True)
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: None)
    monkeypatch.setattr(s, "service_installed", lambda: True)
    cli.main(["--data", str(home / ".council"), "serve", "--port", "8799"])
    monkeypatch.setattr(s, "service_installed", lambda: False)             # e.g. a server run by hand or by systemd
    cli.main(["--data", str(home / ".council"), "serve", "--port", "8799"])
    assert seen == ["ensured"]

def test_our_hook_hand_merged_into_a_users_entry_is_moved_to_its_own(home):
    s = make(home); local.install(s)
    ours = tool_entries(home)[0]["hooks"][0]
    settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    settings["hooks"]["PreToolUse"] = [{"matcher": "Bash", "hooks": [{"type": "command", "command": "other-tool"}, ours]}]
    (home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
    local.install(s)
    entries = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert entries[0] == {"matcher": "Bash", "hooks": [{"type": "command", "command": "other-tool"}]}
    assert [e["matcher"] for e in tool_entries(home)] == ["Agent|Task|mcp__ccd_session__start_session"] and len(entries) == 2

def test_status_survives_a_config_that_is_not_an_object(home):
    s = three_hook_install(home)
    (home / ".config/council/config.json").write_text("[]", encoding="utf-8")
    said = []; s.say = said.append
    local.status(s)
    assert "delegation   enforce · hook not registered" in "\n".join(said)

def test_the_services_own_edit_keeps_a_copy_of_the_settings_it_changed(home):
    s = three_hook_install(home)
    settings = home / ".claude/settings.json"
    before = settings.read_text(encoding="utf-8")
    backup = home / ".claude/settings.json.before-council-delegation"
    assert s.ensure_tool_hooks() is True
    assert backup.read_text(encoding="utf-8") == before and "PreToolUse" not in before
    three_hook_install(home)                                             # a second edit keeps the first copy
    assert s.ensure_tool_hooks() is True and backup.read_text(encoding="utf-8") == before

def test_the_service_starts_even_when_adding_the_hook_fails(home, monkeypatch):
    from council import cli
    s = three_hook_install(home)
    started = []
    monkeypatch.setattr(local, "Setup", lambda *a, **k: s)
    monkeypatch.setattr(s, "service_installed", lambda: True)
    def broken(): raise RuntimeError("boom")
    monkeypatch.setattr(s, "ensure_tool_hooks", broken)
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: started.append(True))
    assert cli.main(["--data", str(home / ".council"), "serve", "--port", "8799"]) == 0
    assert started == [True]


# ---------------------------------------------------------------- the `council` command on Windows

@pytest.mark.parametrize("path, add, expected", [
    (r"C:\a;C:\b", True, r"C:\a;C:\b;C:\c"),
    ("", True, r"C:\c"),
    (r"C:\a;c:\C\;C:\b", True, r"C:\a;c:\C\;C:\b"),  # already there, spelled otherwise: untouched
    (r"C:\a;C:\c;C:\b", False, r"C:\a;C:\b"),
    (r"C:\a;;C:\b", False, r"C:\a;;C:\b"),  # nothing to take out: untouched, empty entry and all
])
def test_path_with(path, add, expected):
    assert local.path_with(path, r"C:\c", add) == expected


def test_windows_install_puts_council_on_the_users_path_and_uninstall_takes_it_off(home, monkeypatch):
    user_path = {"value": "C:\\Tools"}

    def fake_path(self, value=None):
        if value is not None:
            user_path["value"] = value
        return user_path["value"]

    monkeypatch.setattr(local.Setup, "_win_user_path", fake_path)
    monkeypatch.setattr(local.Setup, "_win_run_value", lambda self, command: bool(command))
    said = []
    s = make(home, system="Windows", spawn=lambda argv: None)
    s.say = said.append
    assert local.install(s) == 0
    launcher = s.data / "bin" / "council.cmd"
    text = launcher.read_bytes().decode("utf-8")
    assert "council" in text and "--data" in text and str(s.data) in text and text.endswith("%*\r\n")
    assert user_path["value"] == "C:\\Tools;" + str(s.data / "bin")
    assert any("new terminal" in line for line in said)
    assert local.install(s) == 0  # a second install adds nothing
    assert user_path["value"].count(str(s.data / "bin")) == 1
    s.healthy = lambda wait=0: None
    local.uninstall(s)
    assert user_path["value"] == "C:\\Tools" and not launcher.parent.exists()


def test_windows_install_names_the_launcher_when_path_cannot_be_written(home, monkeypatch):
    def refused(self, value=None):
        raise PermissionError(5, "Access is denied")

    monkeypatch.setattr(local.Setup, "_win_user_path", refused)
    monkeypatch.setattr(local.Setup, "_win_run_value", lambda self, command: bool(command))
    said = []
    s = make(home, system="Windows", spawn=lambda argv: None)
    s.say = said.append
    assert local.install(s) == 0
    assert any("council.cmd" in line and "could not be put on PATH" in line for line in said)


def test_install_on_macos_starts_the_job_again_and_reports_launchd_when_it_never_answers(home):
    s = make(home)
    s.healthy = lambda wait=0: None
    said = []
    s.say = said.append
    assert local.install(s) == 1
    assert s.run.ran("launchctl", "kickstart")
    assert any("did not answer" in line for line in said) and any("launchd" in line for line in said)


def test_install_on_macos_survives_a_job_that_only_starts_after_the_kick(home):
    s = make(home)
    answers = iter([None, "0.4.0"])
    s.healthy = lambda wait=0: next(answers, "0.4.0") if wait else None
    assert local.install(s) == 0
    assert s.run.ran("launchctl", "kickstart")


# ---------------------------------------------------------------- Codex and session records

def keep_said(s):
    said = []
    s.say = said.append
    return said


@pytest.fixture
def memory(monkeypatch):
    """A fake memory behind the hook's sender: takes every record, remembers each request."""
    from council import hook

    class Posted(list):
        asked: list  # the config file each request was asked to use

    held, posted = set(), Posted()
    asked = posted.asked = []

    def post(records, config=None):
        posted.append(list(records))
        asked.append(config)
        held.update(r["id"] for r in records)
        return {"saved": len(records), "same": 0, "rejected": 0, "total": len(held)}

    monkeypatch.setattr(hook, "post_history", post)
    return posted


def two_sessions(home):
    from claude_sessions import human, said, write_session

    write_session(home, "aaaaaaaa-1", [human("Sitenin sürümü kaç?"), said("0.4.3")])
    write_session(home, "bbbbbbbb-2", [human("Kira ödemesi ne zaman?"), said("Ayın 5'i")])


def with_codex(home):
    (home / ".codex").mkdir()


def test_copy_hook_brings_the_two_files(home):
    s = make(home)
    s.copy_hook()
    package = Path(local.__file__).parent
    for name in ("hook.py", "transfer.py", "codex_link.py"):
        assert (home / ".council" / name).read_bytes() == (package / name).read_bytes()


def test_install_connects_codex_and_carries_sessions_over(home, memory, monkeypatch):
    monkeypatch.delenv("CODEX_HOME", raising=False)
    with_codex(home)
    two_sessions(home)
    s = make(home)
    said = keep_said(s)
    assert local.install(s) == 0
    text = "\n".join(said)
    assert [ln for ln in said if ln.startswith("1/4")] and [ln for ln in said if ln.startswith("4/4")]
    codex = [ln for ln in said if ln.startswith("    Codex         ")]
    assert codex == ["    Codex         connected"]
    assert (home / ".codex" / "AGENTS.md").exists() and "[mcp_servers.council]" in (home / ".codex/config.toml").read_text(encoding="utf-8")
    line = [ln for ln in said if ln.startswith("    sessions      ")]
    assert len(line) == 1 and "2 sessions found" in line[0] and "2 sent" in line[0]
    assert sum(len(batch) for batch in memory) == 2
    key = (home / ".council/token").read_text(encoding="utf-8").strip()
    assert key not in text.replace("(token)", "")                          # the key is never printed
    assert said.index(codex[0]) < said.index(line[0])                       # Codex, then the bulk run


def test_install_without_codex_still_carries_sessions_over(home, memory, monkeypatch):
    monkeypatch.delenv("CODEX_HOME", raising=False)
    two_sessions(home)
    s = make(home)
    said = keep_said(s)
    assert local.install(s) == 0
    assert not [ln for ln in said if ln.startswith("    Codex")]
    assert [ln for ln in said if ln.startswith("    sessions      ") and "2 sent" in ln]
    assert not (home / ".codex").exists()


def test_a_second_install_connects_a_codex_that_appeared_since(home, memory, monkeypatch):
    monkeypatch.delenv("CODEX_HOME", raising=False)
    s = make(home)
    local.install(s)
    with_codex(home)
    said = keep_said(s)
    assert local.install(s) == 0
    assert [ln for ln in said if ln.startswith("    Codex         ")]
    assert "[mcp_servers.council]" in (home / ".codex/config.toml").read_text(encoding="utf-8")


def test_a_codex_problem_does_not_fail_the_install(home, memory, monkeypatch):
    from council import hook

    monkeypatch.delenv("CODEX_HOME", raising=False)
    with_codex(home)
    (home / ".codex/config.toml").write_text("[mcp_servers.council]\nurl = \"http://elsewhere.test/mcp\"\n", encoding="utf-8")
    two_sessions(home)
    s = make(home)
    said = keep_said(s)
    assert local.install(s) == 0                                           # refused by connect: the install goes on
    assert [ln for ln in said if ln.startswith("    Codex         ") and "--force" in ln]
    assert [ln for ln in said if ln.startswith("    sessions      ") and "2 sent" in ln]

    def boom(*_a, **_k):
        raise RuntimeError("disk on fire")

    monkeypatch.setattr(hook.codex_link, "connect", boom)
    monkeypatch.setattr(hook.transfer, "cli", boom)
    said.clear()
    assert local.install(s) == 0
    assert [ln for ln in said if ln.startswith("    Codex         ") and "disk on fire" in ln]
    assert [ln for ln in said if ln.startswith("    sessions      ") and "disk on fire" in ln]
    assert said[-3].startswith("Done.")


def test_install_on_a_remotely_connected_computer_names_the_hook_command(home):
    (home / ".config/council").mkdir(parents=True)
    (home / ".config/council/config.json").write_text(json.dumps({"url": "https://memory.example.test", "token": "k"}), encoding="utf-8")
    s = make(home)
    said = keep_said(s)
    assert local.install(s) == 1
    assert [ln for ln in said if "python3 ~/.council/hook.py connect codex" in ln]
    assert not (home / ".council/hook.py").exists()


def test_uninstall_takes_the_codex_parts_back(home, memory, monkeypatch):
    monkeypatch.delenv("CODEX_HOME", raising=False)
    with_codex(home)
    s = make(home)
    local.install(s)
    assert (home / ".codex/AGENTS.md").exists()
    assert local.uninstall(s) == 0
    assert not (home / ".codex/config.toml").exists() and not (home / ".codex/AGENTS.md").exists()
    for name in ("hook.py", "transfer.py", "codex_link.py"):
        assert not (home / ".council" / name).exists()


def test_status_names_codex_and_the_record_count(home, memory, monkeypatch):
    from council import history

    monkeypatch.delenv("CODEX_HOME", raising=False)
    s = make(home)
    local.install(s)
    said = keep_said(s)
    local.status(s)
    assert "codex        not found" in said
    with_codex(home)
    local.install(s)
    said.clear()
    local.status(s)
    assert "codex        connected" in said
    assert "sessions     0 session records" in said
    store = Store(s.data)
    try:
        history.upsert(store, [{"id": "cccccccc-3", "assistant": "claude-code", "started": "2026-12-19T10:00:00+03:00",
                                "title": "Kira", "first_request": "Kira ödemesi?", "folder": "~/Projects/ornek"}])
    finally:
        store.index.db.close()
    said.clear()
    local.status(s)
    assert "sessions     1 session record" in said


def test_an_update_copies_the_new_files(home):
    s = make(home)
    s.copy_hook()
    for name in ("transfer.py", "codex_link.py"):
        (home / ".council" / name).write_text("# old\n", encoding="utf-8")
    s.healthy = lambda wait=0, expected=None: "9.0.0"
    s.service_installed = lambda: True
    assert local.update(s, latest=lambda: "v9.0.0") == 0
    package = Path(local.__file__).parent
    for name in ("transfer.py", "codex_link.py"):
        assert (home / ".council" / name).read_bytes() == (package / name).read_bytes()


def test_the_sessions_run_obeys_the_switch_in_the_installs_own_config(home, memory):
    two_sessions(home)
    s = make(home)
    s.config.parent.mkdir(parents=True)
    s.config.write_text(json.dumps({"history": False}), encoding="utf-8")
    said = keep_said(s)
    assert local.install(s) == 0
    assert memory == []                                                    # nothing was sent
    assert [ln for ln in said if ln.startswith("    sessions      ") and "Session history is off" in ln]
    assert not (home / ".council/state/history.json").exists()


def test_the_sessions_run_uses_the_installs_own_config_and_state(home, memory, monkeypatch):
    """``hook.CONFIG`` (and ``hook.STATE``) name other files, as ``$COUNCIL_CONFIG`` can: the run still goes by
    the config this install wrote and keeps its state next to the install's hook."""
    from council import hook

    other = home.parent / "other-config.json"
    other.write_text(json.dumps({"url": "http://elsewhere.test", "token": "x", "history": False}), encoding="utf-8")
    monkeypatch.setattr(hook, "CONFIG", other)
    two_sessions(home)
    s = make(home)
    said = keep_said(s)
    assert local.install(s) == 0
    assert memory.asked and set(memory.asked) == {s.config}                 # the sender reads the install's config
    assert sum(len(batch) for batch in memory) == 2                         # the other file's switch did not count
    assert (home / ".council/state/history.json").exists()
    assert not hook.STATE.exists() or not (hook.STATE / "history.json").exists()
    assert [ln for ln in said if ln.startswith("    sessions      ") and "2 sent" in ln]


def test_the_service_brings_the_hooks_missing_neighbours(home):
    s = make(home)
    s.service_installed = lambda: True
    s.hook.parent.mkdir(parents=True)
    package = Path(local.__file__).parent
    s.hook.write_bytes((package / "hook.py").read_bytes())                 # an install updated from 0.4.x
    assert local.refresh_hook(s) is True
    for name in ("hook.py", "transfer.py", "codex_link.py"):
        assert (home / ".council" / name).read_bytes() == (package / name).read_bytes()


def test_the_service_replaces_a_neighbour_that_differs(home):
    s = make(home)
    s.service_installed = lambda: True
    s.copy_hook()
    (home / ".council/transfer.py").write_text("# old\n", encoding="utf-8")
    assert local.refresh_hook(s) is True
    assert (home / ".council/transfer.py").read_bytes() == (Path(local.__file__).parent / "transfer.py").read_bytes()


def test_the_service_leaves_identical_files_alone(home, monkeypatch):
    s = make(home)
    s.service_installed = lambda: True
    s.copy_hook()
    copied = []
    monkeypatch.setattr(s, "copy_hook", lambda: copied.append(True))
    assert local.refresh_hook(s) is False and copied == []


def test_the_service_creates_no_hook_where_there_is_none(home):
    s = make(home)
    s.service_installed = lambda: True
    assert local.refresh_hook(s) is False
    assert not (home / ".council").exists() or not any((home / ".council").iterdir())


def test_a_server_on_another_data_folder_refreshes_nothing(home):
    s = make(home)
    s.copy_hook()
    (home / ".council/transfer.py").write_text("# old\n", encoding="utf-8")
    s.service_installed = lambda: True
    s.data = (home / "baska-veri").resolve()
    assert local.refresh_hook(s) is False
    assert (home / ".council/transfer.py").read_text(encoding="utf-8") == "# old\n"


def test_a_server_without_an_installed_service_refreshes_nothing(home):
    s = make(home)
    s.copy_hook()
    (home / ".council/transfer.py").write_text("# old\n", encoding="utf-8")
    s.service_installed = lambda: False
    assert local.refresh_hook(s) is False
    assert (home / ".council/transfer.py").read_text(encoding="utf-8") == "# old\n"


def test_a_service_that_cannot_be_told_still_refreshes(home):
    s = make(home)
    s.copy_hook()
    (home / ".council/transfer.py").unlink()
    s.service_installed = lambda: None
    assert local.refresh_hook(s) is True
    assert (home / ".council/transfer.py").exists()


def test_the_service_starts_when_the_hook_files_cannot_be_copied(home, monkeypatch):
    from council import cli
    s = make(home)
    local.install(s)
    (home / ".council/codex_link.py").unlink()
    started = []
    monkeypatch.setattr(local, "Setup", lambda *a, **k: s)
    monkeypatch.setattr(s, "service_installed", lambda: True)
    def broken(): raise OSError("read-only")
    monkeypatch.setattr(s, "copy_hook", broken)
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: started.append(True))
    with pytest.raises(OSError):
        local.refresh_hook(s)
    assert cli.main(["--data", str(home / ".council"), "serve", "--port", "8799"]) == 0
    assert started == [True]


def test_serve_refreshes_the_hook_files(home, monkeypatch):
    from council import cli
    s = make(home)
    local.install(s)
    (home / ".council/transfer.py").unlink()
    monkeypatch.setattr(local, "Setup", lambda *a, **k: s)
    monkeypatch.setattr(s, "service_installed", lambda: True)
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: None)
    assert cli.main(["--data", str(home / ".council"), "serve", "--port", "8799"]) == 0
    assert (home / ".council/transfer.py").exists()


def codex_line(s, said):
    said.clear()
    local.connect_codex(s)
    lines = [ln for ln in said if ln.startswith("    Codex")]
    assert len(lines) <= 1
    return lines[0][len("    Codex         "):] if lines else None


def test_installs_codex_line_says_what_the_table_is(home, monkeypatch):
    with_codex(home)
    s = make(home)
    said = keep_said(s)
    assert codex_line(s, said) == "connected"
    assert codex_line(s, said) == "already connected"
    config = home / ".codex/config.toml"
    config.write_text('[mcp_servers.council]\nurl = "http://elsewhere.test/mcp"\n', encoding="utf-8")
    assert codex_line(s, said) == "points at http://elsewhere.test/mcp: run council connect codex --force"


def test_installs_codex_line_names_hand_written_instructions(home):
    with_codex(home)
    (home / ".codex/AGENTS.md").write_text("# Mine\n\nCall council_context first.\n", encoding="utf-8")
    s = make(home)
    said = keep_said(s)
    assert codex_line(s, said) == ("connected; instructions written by hand were kept: "
                                   "run council connect codex --replace to replace them")
    assert codex_line(s, said) == ("already connected; instructions written by hand were kept: "
                                   "run council connect codex --replace to replace them")


def test_installs_codex_line_keeps_the_unread_form_and_not_found_lines(home):
    s = make(home)
    said = keep_said(s)
    assert codex_line(s, said) is None                                     # no Codex: no line, as before
    with_codex(home)
    (home / ".codex/config.toml").write_text('mcp_servers = { council = { url = "x" } }\n', encoding="utf-8")
    line = codex_line(s, said)
    assert line.startswith("Change it by hand to url = ") and "run the command again" in line


def test_installs_codex_line_for_a_config_that_is_not_text(home):
    with_codex(home)
    (home / ".codex/config.toml").write_bytes(b"\xff\xfe model")
    s = make(home)
    said = keep_said(s)
    assert codex_line(s, said).startswith("Could not read Codex's config.toml")


def test_installs_codex_line_for_marks_that_do_not_pair_up(home):
    with_codex(home)
    from council import codex_link
    (home / ".codex/AGENTS.md").write_text(codex_link.START + "\nhalf\n", encoding="utf-8")
    s = make(home)
    said = keep_said(s)
    assert "do not pair up" in codex_line(s, said)

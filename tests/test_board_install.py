import json
from pathlib import Path

from conftest import make

from council import local, openbot


def settings(home):
    return json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))


def board_entries(home):
    return {event: [e for e in entries if any(local.is_board(h) for h in e["hooks"])]
            for event, entries in settings(home)["hooks"].items()}


def switch(s, on):
    cfg = {"url": "http://127.0.0.1:8799", "token": "t", **({"board": "on"} if on else {})}
    s._write_json(s.config, cfg)


def test_off_writes_exactly_todays_settings(home, tmp_path):
    s = make(home)
    switch(s, False)
    s.add_hooks(s.settings)
    assert not any(board_entries(home).values())
    assert "async" not in json.dumps(settings(home))


def test_on_adds_one_async_entry_per_event_and_keeps_ours(home):
    s = make(home)
    switch(s, True)
    s.add_hooks(s.settings)
    s.add_hooks(s.settings)  # twice: refreshed, not doubled
    found = board_entries(home)
    for event, matcher in local.BOARD_HOOKS.items():
        assert len(found[event]) == 1
        entry = found[event][0]
        assert entry.get("matcher") == matcher and entry["hooks"][0]["async"] is True
        assert entry["hooks"][0]["command"].endswith(" board")
    pre = [e for e in settings(home)["hooks"]["PreToolUse"] if not any(local.is_board(h) for h in e["hooks"])]
    assert [e["matcher"] for e in pre] == [local.TOOL_HOOKS["PreToolUse"][0]]
    assert s.hooks_installed() and s.tool_hooks_installed() and s.board_hooks_installed()


def test_the_user_hooks_stay(home):
    (home / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "*", "hooks": [{"type": "command", "command": "my-own-logger"}]}]}}), encoding="utf-8")
    s = make(home)
    switch(s, True)
    s.add_hooks(s.settings)
    switch(s, False)
    s.add_hooks(s.settings)
    pre = settings(home)["hooks"]["PreToolUse"]
    assert {"matcher": "*", "hooks": [{"type": "command", "command": "my-own-logger"}]} in pre
    assert not any(board_entries(home).values())


def test_board_entries_do_not_count_as_ours(home):
    s = make(home)
    hooks = {}
    switch(s, True)
    s.put_board_hooks(hooks, True)
    s._write_json(s.settings, {"hooks": hooks})
    assert not s.hooks_installed() and not s.tool_hooks_installed() and s.board_hooks_installed()


def test_uninstall_takes_the_board_entries_too(home):
    s = make(home)
    switch(s, True)
    s.add_hooks(s.settings)
    s.remove_hooks(s.settings)
    assert "hook.py" not in json.dumps(settings(home))


def test_openbot_folders_get_them_and_stay_connected(home, tmp_path):
    s = make(home)
    switch(s, True)
    root = tmp_path / "Agents"
    (root / "helper-one").mkdir(parents=True)
    assert openbot.connect(s, root) == 0
    ws = root / "helper-one"
    assert openbot.connected(s, ws) and s.board_hooks_installed(openbot.settings_of(ws))


def test_a_config_that_is_not_an_object_means_off(home):
    s = make(home)
    s.config.parent.mkdir(parents=True)
    for text in ("[]", '"on"', "7", "null"):
        s.config.write_text(text, encoding="utf-8")
        assert s.board_wanted() is False


def test_the_tool_hook_is_added_beside_the_board_entries(home):
    s = make(home)
    switch(s, True)
    s.add_hooks(s.settings)
    data = settings(home)
    for event in local.TOOL_HOOKS:  # an installation made before the tool hook existed
        data["hooks"][event] = [e for e in data["hooks"][event] if not any(local.is_ours(h) for h in e["hooks"])]
    s._write_json(s.settings, data)
    before = board_entries(home)
    assert not s.tool_hooks_installed() and s.hooks_installed()
    assert s.ensure_tool_hooks() is True
    assert s.tool_hooks_installed() and board_entries(home) == before and s.board_hooks_installed()


def test_openbot_status_connected_with_board_entries(home, tmp_path, monkeypatch):
    monkeypatch.setattr(openbot, "reachable", lambda url: "9.9.9")
    lines = []
    s = make(home)
    s.say = lines.append
    switch(s, True)
    root = tmp_path / "Agents"
    (root / "helper-one").mkdir(parents=True)
    openbot.connect(s, root)
    lines.clear()
    assert openbot.status(s, root) == 0
    assert any("helper-one" in line and "not connected" not in line and "connected" in line for line in lines)


from council import cli  # noqa: E402


def client(home, board=None):
    cfg = home / ".config" / "council" / "config.json"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps({"url": "https://m.example", "token": "t", **({"board": board} if board else {})}),
                   encoding="utf-8")
    return cfg


def test_switch_on_a_client_computer(home):
    s = make(home)
    s.add_hooks(s.settings)  # installed before the board existed
    client(home)
    lines = s.set_board(True)
    assert json.loads(s.config.read_text(encoding="utf-8"))["board"] == "on" and s.board_hooks_installed()
    assert all(line.startswith("this computer: ") for line in lines)
    assert any("connector" in line for line in lines) and any("openbot connect" in line for line in lines)
    assert (home / ".claude" / "settings.json.before-council-board").exists()
    assert s.set_board(False) and "board" not in json.loads(s.config.read_text(encoding="utf-8"))
    assert not s.board_hooks_installed() and s.hooks_installed()


def test_switch_on_copies_the_hook_before_writing_the_entries(home, monkeypatch):
    s = make(home)
    s.add_hooks(s.settings)
    client(home)
    s.hook.parent.mkdir(parents=True, exist_ok=True)
    s.hook.write_text("# old hook\n", encoding="utf-8")
    order = []
    real_copy, real_write = local.Setup.copy_hook, local.Setup._write_json
    monkeypatch.setattr(local.Setup, "copy_hook", lambda self: (order.append("copy"), real_copy(self))[1])
    monkeypatch.setattr(local.Setup, "_write_json",
                        lambda self, path, data, **kw: (order.append(path.name), real_write(self, path, data, **kw))[1])
    s.set_board(True)
    assert s.hook.read_bytes() == (Path(local.__file__).with_name("hook.py")).read_bytes()
    assert s.board_hooks_installed()
    assert order.index("copy") < order.index("settings.json")


def test_switch_on_without_a_hook_copy_adds_no_entries(home, monkeypatch):
    s = make(home)
    s.add_hooks(s.settings)
    client(home)
    before = s.settings.read_bytes()

    def boom(self):
        raise OSError("locked")
    monkeypatch.setattr(local.Setup, "copy_hook", boom)
    lines = s.set_board(True)
    assert s.settings.read_bytes() == before and not s.board_hooks_installed()
    assert json.loads(s.config.read_text(encoding="utf-8"))["board"] == "on"
    assert any("could not copy the hook" in line for line in lines)
    assert not any("entries added" in line for line in lines)
    assert any("openbot connect" in line for line in lines)


def test_switch_without_claude_code_hooks_only_writes_the_key(home):
    s = make(home)
    client(home)
    s.set_board(True)
    assert not (home / ".claude" / "settings.json").exists()


def test_no_client_config_means_none(home):
    assert make(home).set_board(True) is None and make(home).board_status() is None


def test_status_lines(home):
    s = make(home)
    client(home, "on")
    agy = home / ".gemini" / "config" / "hooks.json"
    agy.parent.mkdir(parents=True)
    agy.write_text(json.dumps({"council": {e: [] for e in ("SessionStart", "PreInvocation", "Stop")}}), encoding="utf-8")
    lines = s.board_status()
    assert lines[0] == "this computer: on" and "not registered" in lines[1] and "found in" in lines[2]


def test_cli_on_a_client_only_computer(tmp_path, capsys):
    from pathlib import Path
    home = Path.home()  # the isolated fake home
    client(home)
    data = tmp_path / "no-memory-here"
    assert cli.main(["--data", str(data), "board", "on"]) == 0
    assert "this computer: " in capsys.readouterr().out and not data.exists()
    assert cli.main(["--data", str(data), "board", "status"]) == 0
    assert "this computer: on" in capsys.readouterr().out


def test_cli_with_neither_memory_nor_config(tmp_path, capsys):
    data = tmp_path / "none"
    assert cli.main(["--data", str(data), "board", "on"]) == 2
    assert "no memory at" in capsys.readouterr().err and not data.exists()

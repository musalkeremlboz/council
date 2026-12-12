import json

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

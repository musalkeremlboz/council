import io
import json
import re

import pytest

from council import hook, local, openbot

EVENTS = ("SessionStart", "UserPromptSubmit", "Stop", "PreToolUse")


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    for name in ("agent-a", "agent-b"):
        (h / "OpenBot" / "Agents" / name).mkdir(parents=True)
    monkeypatch.setattr(openbot, "reachable", lambda url: "9.9.9")
    return h


def make(home):
    said = []
    s = local.Setup(home / ".council", home=home, system="Linux", say=said.append)
    s.said = said
    return s


def root(home):
    return openbot.default_root(home)


def settings(home, agent):
    return json.loads((root(home) / agent / ".claude" / "settings.json").read_text(encoding="utf-8"))


def commands(home, agent, event):
    return [h["command"] for e in settings(home, agent)["hooks"][event] for h in e["hooks"]]


def token_file(home):
    f = home / "secrets" / "COUNCIL_TOKEN"
    f.parent.mkdir()
    f.write_text("t0k\n", encoding="utf-8")
    return f


def test_connect_puts_the_hooks_in_every_agent_folder_and_keeps_what_is_there(home):
    mine = root(home) / "agent-a" / ".claude" / "settings.json"
    mine.parent.mkdir()
    mine.write_text(json.dumps({"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}),
                    encoding="utf-8")
    s = make(home)
    assert openbot.connect(s, root(home), url="http://127.0.0.1:8765/", token_file=str(token_file(home)),
                           timezone="Europe/Istanbul") == 0
    for agent in ("agent-a", "agent-b"):
        for event in EVENTS:
            assert any(local.HOOK_MARK in c for c in commands(home, agent, event)), (agent, event)
    assert settings(home, "agent-a")["model"] == "x"
    assert "other" in commands(home, "agent-a", "Stop")
    assert settings(home, "agent-b")["hooks"]["PreToolUse"][0]["matcher"] == "Agent|Task"
    assert s.hook.exists()
    cfg = json.loads(s.config.read_text(encoding="utf-8"))
    assert cfg == {"url": "http://127.0.0.1:8765", "token_file": str(token_file_path(home)), "timezone": "Europe/Istanbul"}
    assert "t0k" not in s.config.read_text(encoding="utf-8")  # the token stays where its owner keeps it


def token_file_path(home):
    return home / "secrets" / "COUNCIL_TOKEN"


def test_connect_twice_adds_nothing_twice_and_reuses_the_settings_on_record(home):
    s = make(home)
    openbot.connect(s, root(home), url="http://127.0.0.1:8765", token_file=str(token_file(home)))
    assert openbot.connect(make(home), root(home)) == 0  # the address and the token are on record now
    for event in EVENTS:
        assert len(commands(home, "agent-a", event)) == 1


def test_connect_without_an_address_or_a_token_changes_nothing(home):
    s = make(home)
    assert openbot.connect(s, root(home)) == 1
    assert openbot.connect(s, root(home), url="http://127.0.0.1:8765") == 1
    assert not s.config.exists() and not s.hook.exists()
    assert not (root(home) / "agent-a" / ".claude").exists()


def test_connect_says_so_when_there_is_no_agent_folder(home, tmp_path):
    s = make(home)
    assert openbot.connect(s, tmp_path / "nowhere", url="http://x", token_file=str(token_file(home))) == 1
    assert not s.config.exists()


def test_status_tells_a_new_agent_from_the_connected_ones(home):
    s = make(home)
    openbot.connect(s, root(home), url="http://127.0.0.1:8765", token_file=str(token_file(home)))
    assert openbot.status(make(home), root(home)) == 0
    (root(home) / "agent-c").mkdir()
    s = make(home)
    assert openbot.status(s, root(home)) == 1
    assert any("agent-c" in line and "not connected" in line for line in s.said)
    assert not any("t0k" in line for line in s.said)


def test_disconnect_takes_out_only_our_hooks(home):
    mine = root(home) / "agent-a" / ".claude" / "settings.json"
    mine.parent.mkdir()
    mine.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}), encoding="utf-8")
    s = make(home)
    openbot.connect(s, root(home), url="http://127.0.0.1:8765", token_file=str(token_file(home)))
    assert openbot.disconnect(s, root(home)) == 0
    assert settings(home, "agent-a") == {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}
    assert settings(home, "agent-b") == {"hooks": {}}
    assert s.config.exists() and s.hook.exists()


def test_command_line_creates_no_data_folder(home, monkeypatch, capsys):
    from council import cli

    monkeypatch.setattr(local.Path, "home", classmethod(lambda cls: home))
    data = home / "no-such-data"
    assert cli.main(["--data", str(data), "openbot", "status", "--agents", str(root(home))]) == 1
    assert not data.exists()
    assert "agent-a  not connected" in capsys.readouterr().out


# ---------- the hook inside a host app ----------

WRAPPED = ("<openbot_saved_memories>\nThe following saved memories are the user's lasting preferences.\n"
           "<agent_memories count=\"0\">\n[]\n</agent_memories>\n</openbot_saved_memories> <openbot_turn_style>\n"
           "If you use a tool, first write one plain line.\n</openbot_turn_style> havuz vardiyası ne zaman")
FORWARDED = ("<openbot_turn_style>\nplain line\n</openbot_turn_style> This message comes from your own chat.\n"
             "Do the work here.\n--- collaborator message ---\nkulüp ödemelerini özetle")


@pytest.mark.parametrize("prompt, words", [
    (WRAPPED, "havuz vardiyası ne zaman"),
    (FORWARDED, "kulüp ödemelerini özetle"),
    ("düz bir soru", "düz bir soru"),
    ("<div>havuz</div> bu neden çalışmıyor", "<div>havuz</div> bu neden çalışmıyor"),  # a person's own markup stays
    ("<system-reminder>\nbağlam\n</system-reminder>", ""),
])
def test_user_words_drops_what_the_host_app_wrapped_around_them(prompt, words):
    assert hook.user_words(prompt) == words


def run_hook(monkeypatch, event):
    sent = []
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t"})
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: sent.append(payload) or "ctx")
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(event).encode("utf-8")), encoding="utf-8"))
    hook.main()
    return sent


def test_hook_matches_notes_to_the_words_and_not_to_the_wrapping(monkeypatch, capsys):
    sent = run_hook(monkeypatch, {"hook_event_name": "UserPromptSubmit", "session_id": "s9", "prompt": WRAPPED})
    assert sent[0]["query"] == "havuz vardiyası ne zaman"
    sent = run_hook(monkeypatch, {"hook_event_name": "UserPromptSubmit", "session_id": "s9",
                                  "prompt": "<openbot_turn_style>\nx\n</openbot_turn_style>"})
    assert sent == []  # nothing a person wrote: no notes are asked for
    assert "COUNCIL session=s9" in capsys.readouterr().out  # the stamp is still given


def test_session_start_explains_the_two_memories_only_inside_a_host_app(monkeypatch, capsys):
    monkeypatch.delenv(hook.HOST_ENV, raising=False)
    run_hook(monkeypatch, {"hook_event_name": "SessionStart", "session_id": "s1"})
    assert "[Host app]" not in capsys.readouterr().out
    monkeypatch.setenv(hook.HOST_ENV, "1")
    run_hook(monkeypatch, {"hook_event_name": "SessionStart", "session_id": "s1"})
    out = json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]
    assert "[Host app]" in out and "council_rule" in out
    run_hook(monkeypatch, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "merhaba"})
    assert "[Host app]" not in capsys.readouterr().out  # once per session, not with every message


def test_token_comes_from_the_file_the_settings_name(tmp_path, monkeypatch):
    f = tmp_path / "COUNCIL_TOKEN"
    f.write_text("  t0k-from-file\n", encoding="utf-8")
    assert hook.token_of({"token_file": str(f)}) == "t0k-from-file"
    assert hook.token_of({"token": "inline", "token_file": str(f)}) == "inline"
    pasted = tmp_path / "pasted"
    pasted.write_text("Bearer t0k-from-header\n", encoding="utf-8")  # the header's value, pasted whole
    assert hook.token_of({"token_file": str(pasted)}) == "t0k-from-header"
    seen = {}

    class Reply(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen(req, timeout, context):
        seen["auth"] = req.get_header("Authorization")
        return Reply(json.dumps({"context": "ctx"}).encode())

    monkeypatch.setattr(hook.urllib.request, "urlopen", urlopen)
    assert hook.fetch({"url": "http://x", "token_file": str(f)}, {"mode": "start"}) == "ctx"
    assert seen["auth"] == "Bearer t0k-from-file"


def test_missing_token_file_reads_as_memory_unreachable_and_fails_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token_file": str(tmp_path / "gone")})
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(
        {"hook_event_name": "SessionStart", "session_id": "s1"}).encode("utf-8")), encoding="utf-8"))
    assert hook.main() == 0
    assert "unreachable" in capsys.readouterr().out


# ---------- an agent no hook speaks to ----------

def test_context_tool_gives_the_time_and_a_session_id_of_its_own():
    from council.server import own_stamp

    a, b = own_stamp(), own_stamp()
    m = re.match(r"COUNCIL now=\d{4}-\d\d-\d\d \d\d:\d\d [+-]\d{4}\. .*yours is ([0-9a-f]{8}):", a)
    assert m, a
    assert m.group(1) not in b  # each call hands out another id

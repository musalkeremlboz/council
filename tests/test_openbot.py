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
    assert settings(home, "agent-b")["hooks"]["PreToolUse"][0]["matcher"] == "Agent|Task|mcp__ccd_session__start_session"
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
    m = re.match(r"COUNCIL now=\d{4}-\d\d-\d\d \d\d:\d\d [+-]\d{4}\. .*yours is ([0-9a-f]{32}):", a)
    assert m, a
    assert m.group(1) not in b  # each call hands out another id


# ---------- leaving an agent out ----------
def connect_all(home, **more):
    s = make(home)
    code = openbot.connect(s, root(home), url="http://127.0.0.1:8765", token_file=str(token_file_path(home)), **more)
    return s, code


def has_hooks(home, agent):
    f = root(home) / agent / ".claude" / "settings.json"
    return f.exists() and local.HOOK_MARK in f.read_text(encoding="utf-8")


def test_skip_leaves_an_agent_out_and_the_next_connect_remembers_it(home):
    token_file(home)
    s, code = connect_all(home, skip=["agent-b"])
    assert code == 0  # an agent left out on purpose is not a failure
    assert has_hooks(home, "agent-a") and not has_hooks(home, "agent-b")
    assert not (root(home) / "agent-b" / ".claude").exists()  # nothing is written into a folder that is left out
    assert json.loads(s.config.read_text(encoding="utf-8"))["openbot_skip"] == ["agent-b"]
    assert any("agent-b" in line and "left out" in line for line in s.said)
    assert any("1 of 1" in line for line in s.said)

    (root(home) / "agent-c").mkdir()  # a new agent: the plain command is run again
    s, code = connect_all(home)
    assert code == 0
    assert has_hooks(home, "agent-c") and not has_hooks(home, "agent-b")


def test_skip_takes_our_hooks_out_of_an_agent_that_was_connected_and_keeps_the_rest(home):
    token_file(home)
    mine = root(home) / "agent-b" / ".claude" / "settings.json"
    mine.parent.mkdir()
    mine.write_text(json.dumps({"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}),
                    encoding="utf-8")
    connect_all(home)
    assert has_hooks(home, "agent-b")
    s, code = connect_all(home, skip=["agent-b"])
    assert code == 0 and not has_hooks(home, "agent-b")
    assert settings(home, "agent-b")["model"] == "x"
    assert commands(home, "agent-b", "Stop") == ["other"]


def test_unskip_brings_the_agent_back(home):
    token_file(home)
    connect_all(home, skip=["agent-b"])
    s, code = connect_all(home, unskip=["agent-b"])
    assert code == 0 and has_hooks(home, "agent-b")
    assert "openbot_skip" not in json.loads(s.config.read_text(encoding="utf-8"))


def test_skip_takes_the_start_of_a_folder_name_when_it_names_one_agent(home):
    token_file(home)
    (root(home) / "agent-b2").mkdir()
    s, code = connect_all(home, skip=["agent-b"])  # the whole name wins over a longer one that starts the same
    assert code == 0 and has_hooks(home, "agent-b2") and not has_hooks(home, "agent-b")
    s, code = connect_all(home, skip=["agent-b2"])
    assert code == 0 and not has_hooks(home, "agent-b2") and has_hooks(home, "agent-a")
    (root(home) / "agent-1a2b3c4d-0000").mkdir()
    s, code = connect_all(home, skip=["agent-1a2b"])  # the start of a name, when only one folder begins so
    assert code == 0 and not has_hooks(home, "agent-1a2b3c4d-0000")


def test_skip_of_a_name_that_fits_no_agent_or_several_changes_nothing(home):
    token_file(home)
    for name in (["agent-x"], ["agent-"]):
        s, code = connect_all(home, skip=name)
        assert code == 1
        assert not has_hooks(home, "agent-a") and not has_hooks(home, "agent-b")
        assert not s.config.exists()
        assert any(name[0] in line for line in s.said)


def test_status_shows_the_agent_left_out_and_does_not_count_it(home):
    token_file(home)
    connect_all(home, skip=["agent-b"])
    s = make(home)
    assert openbot.status(s, root(home)) == 0
    assert any("agent-b" in line and "left out" in line for line in s.said)
    assert any("agent-a" in line and "connected" in line and "not connected" not in line for line in s.said)


def test_disconnect_keeps_the_list_of_agents_left_out(home):
    token_file(home)
    connect_all(home, skip=["agent-b"])
    s = make(home)
    assert openbot.disconnect(s, root(home)) == 0
    assert not has_hooks(home, "agent-a")
    assert json.loads(s.config.read_text(encoding="utf-8"))["openbot_skip"] == ["agent-b"]


def test_command_line_takes_skip_more_than_once(home, monkeypatch, capsys):
    from council import cli

    token_file(home)
    monkeypatch.setattr(local.Path, "home", classmethod(lambda cls: home))
    code = cli.main(["openbot", "connect", "--url", "http://127.0.0.1:8765", "--token-file", str(token_file_path(home)),
                     "--skip", "agent-a", "--skip", "agent-b"])
    assert code == 1  # nothing is left to connect
    assert not has_hooks(home, "agent-a") and not has_hooks(home, "agent-b")
    assert "left out" in capsys.readouterr().out


def test_openbot_member_is_taken_only_from_the_agent_workspace(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(hook.HOST_ENV, "1")
    monkeypatch.setattr(hook.Path, "home", lambda: tmp_path)
    wd = tmp_path / "OpenBot" / "Agents" / "Ada" / "notes"
    wd.mkdir(parents=True)
    monkeypatch.chdir(wd)
    sent = run_hook(monkeypatch, {"hook_event_name": "SessionStart", "session_id": "s1"})
    assert sent[0]["app"] == "openbot" and sent[0]["member"] == "Ada"
    assert str(tmp_path) not in json.dumps(sent[0])

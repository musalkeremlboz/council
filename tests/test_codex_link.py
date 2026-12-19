"""Connecting Codex: the COUNCIL server in Codex's config.toml and a marked block in its AGENTS.md, edited as text
so that every byte of the owner's own stays (`council/codex_link.py`, `hook.py connect codex`)."""

import json
import os
import sys
import tomllib

import pytest

from council import codex_link, hook

LOCAL = "http://127.0.0.1:8765"
REMOTE = "https://x.test"
KEY = "test-key"
POSIX = os.name == "posix"


@pytest.fixture
def codex(tmp_path, monkeypatch):
    """A fake home with an empty Codex folder; ``$CODEX_HOME`` unset so the folder is ``home/.codex``."""
    monkeypatch.delenv("CODEX_HOME", raising=False)
    home = tmp_path / "home"
    (home / ".codex").mkdir(parents=True)
    return home


@pytest.fixture
def said():
    return []


def config_of(home):
    return home / ".codex" / "config.toml"


def agents_of(home):
    return home / ".codex" / "AGENTS.md"


def connect(home, url=LOCAL, said=None, **kw):
    return codex_link.connect(home, url, KEY, say=(said.append if said is not None else lambda *_: None), **kw)


def block_count(home):
    return agents_of(home).read_text(encoding="utf-8").count(codex_link.START)


def test_a_fresh_local_codex_gets_table_and_block(codex):
    assert connect(codex) == 0
    config = config_of(codex).read_text(encoding="utf-8")
    parsed = tomllib.loads(config)["mcp_servers"]["council"]
    assert parsed["url"] == LOCAL + "/mcp"
    assert parsed["http_headers"] == {"Authorization": f"Bearer {KEY}"}
    assert codex_link.TABLE_MARK in config
    if POSIX:
        assert config_of(codex).stat().st_mode & 0o777 == 0o600
    assert block_count(codex) == 1
    before = (config_of(codex).read_bytes(), agents_of(codex).read_bytes())
    assert connect(codex) == 0
    assert (config_of(codex).read_bytes(), agents_of(codex).read_bytes()) == before


def test_the_key_is_never_in_agents_md(codex, said):
    agents_of(codex).write_text("# Mine\n", encoding="utf-8")
    connect(codex, said=said)
    assert KEY not in agents_of(codex).read_text(encoding="utf-8")
    assert not any(KEY in line for line in said)
    assert "\n".join(codex_link.BLOCK) in agents_of(codex).read_text(encoding="utf-8")


def test_a_remote_memory_writes_no_table_and_names_the_login_command(codex, said):
    assert connect(codex, REMOTE, said) == 0
    assert not config_of(codex).exists()
    assert f"codex mcp add council --url {REMOTE}/mcp" in "\n".join(said)
    assert not any(KEY in line for line in said)
    assert block_count(codex) == 1


def test_a_table_that_points_here_is_left_alone(codex, said):
    original = b'[mcp_servers.council]\nurl = "https://x.test/mcp"\n'
    config_of(codex).write_bytes(original)
    assert connect(codex, REMOTE, said) == 0
    assert config_of(codex).read_bytes() == original
    assert any("already connected" in line for line in said)
    assert block_count(codex) == 1


def test_a_table_that_points_elsewhere_stops_the_run(codex, said):
    original = b'[mcp_servers.council]\nurl = "https://other.test/mcp"\n'
    config_of(codex).write_bytes(original)
    agents_of(codex).write_bytes(b"# Mine\n")
    assert connect(codex, REMOTE, said) == 1
    assert config_of(codex).read_bytes() == original
    assert agents_of(codex).read_bytes() == b"# Mine\n"
    assert any("https://other.test/mcp" in line for line in said)
    assert connect(codex, REMOTE, force=True) == 0
    assert tomllib.loads(config_of(codex).read_text())["mcp_servers"]["council"] == {"url": REMOTE + "/mcp"}
    assert block_count(codex) == 1


def test_force_on_a_local_install_replaces_the_key_line_too(codex):
    config_of(codex).write_bytes(b'[mcp_servers.council]\nurl = "http://127.0.0.1:9999/mcp"\n'
                                 b'http_headers = { Authorization = "Bearer old-key" }\n')
    assert connect(codex, LOCAL, force=True) == 0
    text = config_of(codex).read_text()
    assert "old-key" not in text
    assert tomllib.loads(text)["mcp_servers"]["council"] == {
        "url": LOCAL + "/mcp", "http_headers": {"Authorization": f"Bearer {KEY}"}}


def test_hand_written_instructions_are_not_doubled(codex, said):
    original = b"# Notes\n\nAt the start call `council_context` first.\n"
    agents_of(codex).write_bytes(original)
    assert connect(codex, said=said) == 0
    assert agents_of(codex).read_bytes() == original
    assert any("--replace" in line for line in said)


def test_replace_swaps_hand_written_paragraphs_for_the_block(codex):
    agents_of(codex).write_text("# Notes\n\nBe brief.\n\nCall `council_context` first.\nThen `council_log`.\n\n"
                                "Use tabs.\n", encoding="utf-8")
    assert connect(codex, replace=True) == 0
    text = agents_of(codex).read_text(encoding="utf-8")
    assert text == "# Notes\n\nBe brief.\n\nUse tabs.\n\n" + "\n".join(codex_link.BLOCK) + "\n"


def test_the_block_is_renewed_in_place(codex):
    old = f"# Notes\n\n{codex_link.START}\nold words with council_context\n{codex_link.END}\n\nMore.\n"
    agents_of(codex).write_text(old, encoding="utf-8")
    assert connect(codex) == 0
    assert agents_of(codex).read_text(encoding="utf-8") == ("# Notes\n\n" + "\n".join(codex_link.BLOCK)
                                                            + "\n\nMore.\n")


OTHER_CONFIG = (b'# my settings\nmodel = "o4"  # the default\n\n[mcp_servers.docs]\nurl = "https://docs.test/mcp"\n\n'
                b'[projects."/Users/ornek/Projects/ornek"]\ntrust_level = "trusted"\n')


def test_other_text_and_other_tables_are_untouched(codex):
    config_of(codex).write_bytes(OTHER_CONFIG)
    agents_of(codex).write_bytes(b"# Mine\n\nWrite in English.\n")
    assert connect(codex) == 0
    assert config_of(codex).read_bytes().startswith(OTHER_CONFIG)
    assert agents_of(codex).read_bytes().startswith(b"# Mine\n\nWrite in English.\n")
    parsed = tomllib.loads(config_of(codex).read_text())
    assert parsed["model"] == "o4" and parsed["mcp_servers"]["docs"] == {"url": "https://docs.test/mcp"}
    assert parsed["projects"] == {"/Users/ornek/Projects/ornek": {"trust_level": "trusted"}}


@pytest.mark.parametrize("config", [b'mcp_servers.council = { url = "https://x.test/mcp" }\n',
                                    b'[mcp_servers."council"]\nurl = "https://x.test/mcp"\n',
                                    b'[mcp_servers]\ncouncil = { url = "https://x.test/mcp" }\n'])
def test_a_form_we_do_not_read_is_left_alone(codex, config):
    config_of(codex).write_bytes(config)
    assert codex_link.table_url(config.decode()) in ("", "https://x.test/mcp")
    connect(codex, LOCAL)
    connect(codex, LOCAL, force=True)
    assert config_of(codex).read_bytes() == config


@pytest.mark.parametrize("config", [b'mcp_servers = { docs = { url = "https://docs.test/mcp" } }\n',
                                    b'[mcp_servers.council.env]\nA = "1"\n',
                                    b'[mcp_servers.council]\nurl = "https://x.test/mcp"\n[mcp_servers.council]\n'])
def test_other_unread_forms_are_left_alone(codex, config):
    config_of(codex).write_bytes(config)
    assert codex_link.table_url(config.decode()) == ""
    assert connect(codex, LOCAL) == 1
    assert config_of(codex).read_bytes() == config


def test_a_header_inside_a_multi_line_value_is_not_a_table(codex):
    text = 'notes = """\n[mcp_servers.council]\nurl = "x"\n"""\nargs = [\n  ["a"],\n]\n'
    assert codex_link.table_url(text) is None
    for before in ['model = "o4"  # not """ here\n', "a = '\"\"\"'\n", "b = \"'''\"\n"]:  # no string opens here
        assert codex_link.table_url(before + '[mcp_servers.council]\nurl = "https://o.test/mcp"\n') == \
            "https://o.test/mcp"
    config_of(codex).write_text(text)
    assert connect(codex) == 0
    assert tomllib.loads(config_of(codex).read_text())["mcp_servers"]["council"]["url"] == LOCAL + "/mcp"


def test_crlf_and_a_missing_last_line_break_survive(codex):
    original = b'# mine\r\nmodel = "o4"'
    config_of(codex).write_bytes(original)
    agents_of(codex).write_bytes(b"# Mine\r\nkeep this")
    assert connect(codex) == 0
    config = config_of(codex).read_bytes()
    assert config.startswith(original) and config.count(b"\n") == config.count(b"\r\n")
    assert tomllib.loads(config.decode())["mcp_servers"]["council"]["url"] == LOCAL + "/mcp"
    agents = agents_of(codex).read_bytes()
    assert agents.startswith(b"# Mine\r\nkeep this") and agents.count(b"\n") == agents.count(b"\r\n")


def test_a_missing_config_file_is_created_and_a_backup_is_made_once(codex):
    agents_of(codex).write_bytes(b"# Mine\n")
    assert connect(codex) == 0
    assert config_of(codex).exists()
    assert not (codex / ".codex" / "config.toml.before-council").exists()  # there was nothing to keep
    agents_backup = codex / ".codex" / "AGENTS.md.before-council"
    assert agents_backup.read_bytes() == b"# Mine\n"
    first = config_of(codex).read_bytes()
    assert connect(codex, "http://127.0.0.1:9999", force=True) == 0
    config_backup = codex / ".codex" / "config.toml.before-council"
    assert config_backup.read_bytes() == first
    assert connect(codex, LOCAL, force=True) == 0
    assert config_backup.read_bytes() == first
    assert agents_backup.read_bytes() == b"# Mine\n"


def test_a_file_that_cannot_be_written_changes_nothing(codex, monkeypatch, said):
    config_of(codex).write_bytes(OTHER_CONFIG)
    agents_of(codex).write_bytes(b"# Mine\n")
    real = os.replace

    def failing(src, dst):
        if str(dst).endswith("AGENTS.md"):
            raise PermissionError(13, "Permission denied", str(dst))
        real(src, dst)

    monkeypatch.setattr(os, "replace", failing)
    assert connect(codex, said=said) == 1
    assert config_of(codex).read_bytes() == OTHER_CONFIG
    assert agents_of(codex).read_bytes() == b"# Mine\n"
    assert sorted(p.name for p in (codex / ".codex").iterdir()) == ["AGENTS.md", "config.toml"]
    assert len(said) == 1 and KEY not in said[0]


def test_disconnect_removes_only_what_connect_added(codex, said):
    config_of(codex).write_bytes(OTHER_CONFIG)
    agents_of(codex).write_bytes(b"# Mine\n\nWrite in English.\n")
    assert connect(codex) == 0
    assert codex_link.disconnect(codex, say=said.append) == 0
    assert config_of(codex).read_bytes() == OTHER_CONFIG
    assert agents_of(codex).read_bytes() == b"# Mine\n\nWrite in English.\n"
    by_hand = b'[mcp_servers.council]\nurl = "https://x.test/mcp"\n'
    config_of(codex).write_bytes(by_hand)
    assert codex_link.disconnect(codex, say=said.append) == 0
    assert config_of(codex).read_bytes() == by_hand


def test_disconnect_keeps_the_comment_above_a_table_that_follows(codex):
    config_of(codex).write_bytes(b'model = "o4"\n')
    assert connect(codex) == 0
    with config_of(codex).open("ab") as f:
        f.write(b"\n# my tui settings\n[tui]\nx = 1\n")
    assert codex_link.disconnect(codex, say=lambda *_: None) == 0
    assert config_of(codex).read_bytes() == b'model = "o4"\n\n# my tui settings\n[tui]\nx = 1\n'


def test_force_to_a_remote_memory_drops_the_local_key_and_names_the_login_command(codex, said):
    assert connect(codex, LOCAL) == 0
    assert connect(codex, REMOTE, said, force=True) == 0
    text = config_of(codex).read_text()
    assert KEY not in text and "http_headers" not in text
    assert tomllib.loads(text)["mcp_servers"]["council"] == {"url": REMOTE + "/mcp"}
    assert f"codex mcp add council --url {REMOTE}/mcp" in "\n".join(said)
    assert not any(KEY in line for line in said)


def test_state_reads_the_connection(codex):
    assert codex_link.state(codex, LOCAL) == "not connected"
    connect(codex)
    assert codex_link.state(codex, LOCAL) == "connected"
    assert codex_link.state(codex, REMOTE) == "connected elsewhere"
    assert codex_link.state(codex.parent / "elsewhere", LOCAL) == "not found"


def test_codex_home_honours_the_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "custom"))
    assert codex_link.codex_home(tmp_path) is None
    (tmp_path / "custom").mkdir()
    assert codex_link.codex_home(tmp_path) == tmp_path / "custom"


def test_no_codex_folder_says_so(tmp_path, said, monkeypatch):
    monkeypatch.delenv("CODEX_HOME", raising=False)
    assert codex_link.connect(tmp_path, LOCAL, KEY, say=said.append) == 1
    assert len(said) == 1 and "Codex was not found" in said[0]
    assert list(tmp_path.iterdir()) == []


def test_every_written_config_parses(codex):
    starts = [b'model = "o4"  # not """ here\n[mcp_servers.council]\nurl = "https://o.test/mcp"\n',
              b"a = '\"\"\"'\n[mcp_servers.council]\nurl = \"https://o.test/mcp\"\n",
              b"", OTHER_CONFIG, b'# mine\r\nmodel = "o4"', b'[mcp_servers.council]\nurl = "https://other.test/mcp"\n',
              b'[mcp_servers.council]\nurl = "http://127.0.0.1:1/mcp"\nhttp_headers = { A = "b" }\n[tui]\nx = 1\n']
    for start in starts:
        config_of(codex).write_bytes(start)
        for url, force in [(LOCAL, False), (LOCAL, True), (REMOTE, True)]:
            connect(codex, url, force=force)
            tomllib.loads(config_of(codex).read_text())
        codex_link.disconnect(codex, say=lambda *_: None)
        tomllib.loads(config_of(codex).read_text() if config_of(codex).exists() else "")


def test_the_hook_runs_connect_and_then_the_bulk_run(monkeypatch, tmp_path, capsys):
    hook.CONFIG.parent.mkdir(parents=True)
    hook.CONFIG.write_text(json.dumps({"url": LOCAL + "/", "token": KEY}))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    (tmp_path / "codex").mkdir()
    runs = []
    monkeypatch.setattr(hook, "sessions_cli", lambda argv: runs.append(argv) or 1)  # a failed run: still connected
    monkeypatch.setattr(sys, "argv", ["hook.py", "connect", "codex"])
    assert hook.main() == 0
    assert runs == [["sync"]]
    assert tomllib.loads((tmp_path / "codex" / "config.toml").read_text())["mcp_servers"]["council"]["url"] == \
        LOCAL + "/mcp"
    assert KEY not in capsys.readouterr().out


def test_the_hook_without_a_config_is_not_set_up(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    (tmp_path / "codex").mkdir()
    runs = []
    monkeypatch.setattr(hook, "sessions_cli", lambda argv: runs.append(argv) or 0)
    assert hook.connect_cli(["codex"]) == 1
    assert "not set up" in capsys.readouterr().out
    assert runs == [] and list((tmp_path / "codex").iterdir()) == []


def test_the_hook_does_not_run_the_bulk_run_when_connect_fails(monkeypatch, tmp_path):
    hook.CONFIG.parent.mkdir(parents=True)
    hook.CONFIG.write_text(json.dumps({"url": LOCAL, "token": KEY}))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "absent"))
    runs = []
    monkeypatch.setattr(hook, "sessions_cli", lambda argv: runs.append(argv) or 0)
    assert hook.connect_cli(["codex"]) == 1
    assert runs == []


@pytest.mark.parametrize("value", [b'args = [\n  "x",\n]\n', b'note = """\nan old\nnote\n"""\n'])
def test_disconnect_removes_a_value_that_spans_lines(codex, value):
    config_of(codex).write_bytes(b'model = "o4"\n')
    assert connect(codex) == 0
    with config_of(codex).open("ab") as f:
        f.write(value + b"\n[other]\na = 1\n")
    assert codex_link.disconnect(codex, say=lambda *_: None) == 0
    text = config_of(codex).read_text(encoding="utf-8")
    assert text == 'model = "o4"\n\n[other]\na = 1\n'
    assert tomllib.loads(text) == {"model": "o4", "other": {"a": 1}}


BOM = "\ufeff".encode("utf-8")


def test_a_bom_does_not_hide_the_table_on_the_first_line(codex, said):
    mine = BOM + b'[mcp_servers.council]\nurl = "' + (LOCAL + "/mcp").encode() + b'"\n'
    config_of(codex).write_bytes(mine)
    assert connect(codex, said=said) == 0
    assert config_of(codex).read_bytes() == mine
    assert any("already connected" in line for line in said)
    assert codex_link.state(codex, LOCAL) == "connected"


def test_a_bom_is_kept_through_connect_and_disconnect(codex):
    config_of(codex).write_bytes(BOM + b'model = "o4"\n')
    assert connect(codex) == 0
    written = config_of(codex).read_bytes()
    assert written.startswith(BOM) and written.count(b"[mcp_servers.council]") == 1
    assert tomllib.loads(written.decode("utf-8-sig"))["mcp_servers"]["council"]["url"] == LOCAL + "/mcp"
    assert codex_link.disconnect(codex, say=lambda *_: None) == 0
    assert config_of(codex).read_bytes() == BOM + b'model = "o4"\n'


def test_a_bom_before_our_own_mark_is_kept_when_the_table_goes(codex):
    config_of(codex).write_bytes(BOM)
    assert connect(codex) == 0
    lines = config_of(codex).read_bytes().split(b"\n")
    config_of(codex).write_bytes(BOM + b"\n".join(line for line in lines if line.strip(BOM)))  # our mark on line 1
    assert config_of(codex).read_bytes().startswith(BOM + codex_link.TABLE_MARK.encode())
    assert codex_link.disconnect(codex, say=lambda *_: None) == 0
    assert not config_of(codex).exists() or config_of(codex).read_bytes() in (BOM, b"")

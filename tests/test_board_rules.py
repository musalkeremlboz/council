import pytest
from council.board import rules
from council.board.rules import BoardError


def test_clean_collapses_breaks_and_control_characters():
    assert rules.clean("  Giriş\n ekranına\timza\x00 koyuyor ", 200, "topic") == "Giriş ekranına imza koyuyor"


@pytest.mark.parametrize("text", ["", "   ", "\n\t", None, "x" * 201])
def test_clean_refuses_empty_and_overlong(text):
    with pytest.raises(BoardError) as e:
        rules.clean(text, 200, "topic")
    assert "topic" in str(e.value)


def test_clean_accepts_exactly_the_limit():
    assert len(rules.clean("ş" * 200, 200, "topic")) == 200


def test_session_key_is_the_first_eight_characters():
    assert rules.session_key(" 0a1b2c3d-1111-4222-8333-444455556666 ") == "0a1b2c3d"
    assert rules.session_key("0a1b2c3d") == "0a1b2c3d"
    assert rules.session_key(None) == ""


@pytest.mark.parametrize("model,family", [("claude-opus-5-5", "claude"), ("sonnet", "claude"), ("Fable 5.2", "claude"),
                                          ("gemini-4-neon", "gemini"), ("gpt-6", "other"), ("", "other"), (None, "other")])
def test_family_of(model, family):
    assert rules.family_of(model) == family


def test_sniff_knows_the_three_image_types_and_nothing_else():
    assert rules.sniff(b"\x89PNG\r\n\x1a\n....") == "image/png"
    assert rules.sniff(b"\xff\xd8\xff\xe0....") == "image/jpeg"
    assert rules.sniff(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert rules.sniff(b"hello, I am text") is None and rules.sniff(b"") is None


def paper(**kw):
    return {"state": "working", "kind": "write", "touched": 1000.0, **kw}


def test_shown_state():
    assert rules.shown(paper(), 1000 + 120) == "working"
    assert rules.shown(paper(), 1000 + 121) == "stopped"
    assert rules.shown(paper(kind="stopped"), 1001) == "stopped"
    assert rules.shown(paper(state="waiting"), 1000 + 5000) == "waiting"
    assert rules.shown(paper(state="waiting"), 1000 + 7 * 86400 + 1) == "dropped"
    assert rules.shown(paper(state="done"), 1000 + 10**9) == "done"


def test_archived_after_thirty_days():
    assert not rules.archived(0.0, 30 * 86400)
    assert rules.archived(0.0, 30 * 86400 + 1)


def test_shown_drops_only_after_the_drop_age():
    from council.board import DROP_AFTER
    assert rules.shown(paper(), 1000 + DROP_AFTER) != "dropped"
    assert rules.shown(paper(), 1000 + DROP_AFTER + 1) == "dropped"


@pytest.mark.parametrize("session", ["src/secret_payroll.py", "rm -rf customer-db", "a.b", "ab cd", "ş1234567", "a/"])
def test_a_session_key_is_only_letters_digits_and_a_few_marks(session):
    assert rules.session_key(session) == ""


def test_a_session_key_may_be_an_mcp_connection_key():
    assert rules.session_key("m:4f2a_b-c9d0e1") == "m:4f2a_b"


def test_clean_drops_c1_controls_and_invisible_format_marks():
    assert rules.clean("imza‮koyuyor\x9b bitti​﻿", 200, "topic") == "imza koyuyor bitti"


def running(**kw):
    return {"id": "h1", "family": "claude", "started": 1000.0, "ended": None, **kw}


def test_a_stopped_agent_with_a_running_helper_shows_working_and_delegating():
    # The agent ended its turn but its helper goes on: the job is still being done.
    busy = paper(kind="stopped", helpers=[running()])
    assert (rules.shown(busy, 1001), rules.shown_kind(busy)) == ("working", "delegate")
    done = paper(kind="stopped", helpers=[running(ended=1001.0)])
    assert (rules.shown(done, 1002), rules.shown_kind(done)) == ("stopped", "stopped")
    # A helper never quiets the clock: no signal for QUIET_AFTER still shows stopped.
    assert rules.shown(busy, 1000 + 121) == "stopped"
    # An agent at work keeps its own kind, a helper or not.
    assert rules.shown_kind(paper(kind="write", helpers=[running()])) == "write"
    assert rules.shown(paper(kind="stopped", state="waiting", helpers=[running()]), 1001) == "waiting"

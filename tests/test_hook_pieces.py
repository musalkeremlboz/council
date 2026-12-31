"""The context a hook adds is kept under the size the agent's program passes on whole."""

import io
import json
import re

import pytest

from council import hook

LIMIT = 10_000  # what the agent's program keeps of one hook's text; the rest it puts in a file nobody reads


@pytest.fixture(autouse=True)
def own_state(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "STATE", tmp_path / "state")
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t", "delegation": "off"})


def section(title, lines, width=60):
    return f"[{title}]\n" + "".join(f"{title[:4]} {i:04d} " + "x" * width + "\n" for i in range(lines))


def memory(threads=40, cards=40, skills=45):
    """A start context as the server sends it: instructions, then the sections."""
    return ("Instructions for the agent.\n" * 40 + "\n" + section("Core · core.md", 15) + section("Rules · rules.md", 20)
            + section("Active threads · threads.md", threads) + section("Latest sessions · sessions.md", cards)
            + section("COUNCIL · saved skills · when the work asked for is one of these", skills))


def run(monkeypatch, capsys, event, served):
    asked = []
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: asked.append(payload) or served)
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(event).encode("utf-8")), encoding="utf-8"))
    assert hook.main() == 0
    return json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]


def start(monkeypatch, capsys, served, sid="s1"):
    return run(monkeypatch, capsys, {"hook_event_name": "SessionStart", "session_id": sid}, served)


def message(monkeypatch, capsys, served="", sid="s1", prompt="merhaba"):
    return run(monkeypatch, capsys, {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": prompt}, served)


def body_lines(text):
    """The numbered lines the made-up sections consist of."""
    return {line for line in text.splitlines() if re.match(r".{4} \d{4} x+$", line)}


def test_a_short_context_is_given_whole_and_nothing_is_put_aside(monkeypatch, capsys):
    text = start(monkeypatch, capsys, "MEMORY\n[Core · core.md]\nad\n")
    assert text.endswith("MEMORY\n[Core · core.md]\nad\n") and "more characters" not in text
    assert not list((hook.STATE).glob("*.rest")) if hook.STATE.exists() else True
    assert hook.REST_HEAD not in message(monkeypatch, capsys, "NOTES")


def test_a_long_start_context_comes_in_pieces_that_each_fit_and_lose_nothing(monkeypatch, capsys):
    served = memory()
    assert len(served) > LIMIT
    first = start(monkeypatch, capsys, served)
    assert len(first) <= LIMIT
    assert "more characters of this context come with your next message" in first
    second = message(monkeypatch, capsys, "[COUNCIL · notes relevant to this message]\n- a note\n")
    assert len(second) <= LIMIT
    assert "- a note" in second and hook.REST_HEAD in second
    assert second.index("- a note") < second.index(hook.REST_HEAD)  # the message's own notes come first
    assert body_lines(served) == body_lines(first) | body_lines(second)
    assert not (hook.STATE / "s1.rest").exists()
    assert hook.REST_HEAD not in message(monkeypatch, capsys, "NOTES")  # handed over once


def numbered(text):
    return [line for line in text.splitlines() if re.match(r".{4} \d{4} .+$", line)]


def test_every_line_arrives_once_and_in_order_and_a_cut_section_says_so(monkeypatch, capsys):
    served = memory(threads=40, cards=30, skills=60)
    first = start(monkeypatch, capsys, served)
    second = message(monkeypatch, capsys)
    assert numbered(first) + numbered(second) == numbered(served)
    for title in ("[Core · core.md]", "[Rules · rules.md]"):  # sections that fit go in whole
        assert next(p for p in hook.sections(served) if p.startswith(title)) in first
    cut = next(p for p in hook.sections(served) if p not in first and p.strip("\n") not in second)
    assert f"[{hook.title_of(cut)} · continued]" in second  # the section that was cut names itself again
    assert len(first.encode("utf-8")) > LIMIT * 0.9  # the first piece is filled, not left half empty


def test_what_one_message_cannot_take_waits_for_the_next(monkeypatch, capsys):
    served = memory(threads=60, cards=60, skills=60)  # more than two pieces hold
    first = start(monkeypatch, capsys, served)
    notes = "[COUNCIL · notes relevant to this message]\n" + "- note " + "y" * 3000 + "\n"
    second = message(monkeypatch, capsys, notes)
    assert (hook.STATE / "s1.rest").exists()
    third = message(monkeypatch, capsys, notes)
    assert all(len(t) <= LIMIT for t in (first, second, third))
    assert body_lines(served) == body_lines(first) | body_lines(second) | body_lines(third)
    assert not (hook.STATE / "s1.rest").exists()


def test_a_section_longer_than_a_piece_is_cut_at_line_ends(monkeypatch, capsys):
    served = "intro\n" + section("Active threads · threads.md", 300)
    parts = [start(monkeypatch, capsys, served)]
    while (hook.STATE / "s1.rest").exists():
        parts.append(message(monkeypatch, capsys))
        assert len(parts) < 10
    assert all(len(p) <= LIMIT for p in parts)
    got = [line for p in parts for line in p.splitlines() if line.startswith("Acti ")]
    assert got == [line for line in served.splitlines() if line.startswith("Acti ")]  # every line, whole, in order
    assert all("[Active threads · threads.md · continued]" in p for p in parts[1:])


def test_a_new_session_start_forgets_what_the_old_one_left(monkeypatch, capsys):
    start(monkeypatch, capsys, memory())
    assert (hook.STATE / "s1.rest").exists()
    start(monkeypatch, capsys, "short\n")  # resumed or compacted: a fresh context replaces the old one
    assert not (hook.STATE / "s1.rest").exists()
    assert hook.REST_HEAD not in message(monkeypatch, capsys, "NOTES")


def test_sessions_do_not_get_each_others_rest(monkeypatch, capsys):
    start(monkeypatch, capsys, memory(), sid="s1")
    assert hook.REST_HEAD not in message(monkeypatch, capsys, "NOTES", sid="s2")
    assert hook.REST_HEAD in message(monkeypatch, capsys, "NOTES", sid="s1")


def test_without_a_session_id_the_agent_is_told_how_to_get_the_rest(monkeypatch, capsys):
    text = start(monkeypatch, capsys, memory(), sid="")
    assert len(text) <= LIMIT and "call council_context" in text
    assert not hook.STATE.exists() or not list(hook.STATE.glob("*.rest"))


def test_a_state_folder_that_cannot_be_written_still_gives_a_piece_that_fits(monkeypatch, capsys, tmp_path):
    blocked = tmp_path / "file-in-the-way"
    blocked.write_text("x")
    monkeypatch.setattr(hook, "STATE", blocked / "state")
    text = start(monkeypatch, capsys, memory())
    assert len(text) <= LIMIT and "call council_context" in text


def test_pieces_fit_however_the_limit_is_counted(monkeypatch, capsys):
    """Characters, UTF-16 units or UTF-8 bytes: text full of letters that take two bytes still fits."""
    served = memory().replace("x", "ş")
    parts = [start(monkeypatch, capsys, served)]
    while (hook.STATE / "s1.rest").exists():
        parts.append(message(monkeypatch, capsys))
        assert len(parts) < 12
    assert all(len(p.encode("utf-8")) <= LIMIT for p in parts)
    lines = lambda text: {line for line in text.splitlines() if re.match(r".{4} \d{4} ş+$", line)}
    assert lines(served) == set().union(*(lines(p) for p in parts))


def test_fit_gives_back_every_character():
    text = memory()
    for room in (0, 1, 399, 500, 3000, 9000, len(text), len(text) + 1):
        taken, left = hook.fit(text, room)
        assert len(taken) <= max(room, 0) and numbered(taken) + numbered(left) == numbered(text)
        assert hook.fit(left, hook.size(left))[0] == left  # what is left can be handed to fit again as it is
    turkish = "giriş\n" + section("Active threads · threads.md", 400).replace("x", "ğ")
    taken, left = hook.fit(turkish, 5000)
    assert len(taken.encode("utf-8")) <= 5000 and taken.endswith("\n")
    assert left.startswith("[Active threads · threads.md · continued]\n") and numbered(taken) + numbered(left) == numbered(turkish)
    endless = "[Core · core.md]\n" + "z" * 30000  # no line end to cut at
    taken, left = hook.fit(endless, 2000)
    assert len(taken.encode("utf-8")) == 2000 and (taken + left).count("z") == 30000
    pieces = 0
    while left:  # and it does go out, piece by piece
        taken, left = hook.fit(left, 9000)
        assert taken
        pieces += 1
    assert pieces < 8


@pytest.mark.parametrize("entry", ["board", "board-send"])
def test_leftover_board_entries_exit_quietly(monkeypatch, capsys, entry):
    # Claude Code settings written before the board was removed still call these two.
    monkeypatch.setattr(hook.sys, "argv", ["hook.py", entry])
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(b'{"hook_event_name": "Stop"}'), encoding="utf-8"))
    assert hook.main() == 0
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


# ---------- a conversation that is opened again ----------


def again(monkeypatch, capsys, tmp_path, served, sid="s1", source="resume", held=True):
    record = tmp_path / "record.jsonl"
    line = {"attachment": {"hookEvent": "SessionStart", "stdout": f"COUNCIL session={sid} now="}} if held else {"type": "user"}
    record.write_text(json.dumps(line) + "\n")
    return run(monkeypatch, capsys, {"hook_event_name": "SessionStart", "session_id": sid, "source": source,
                                     "transcript_path": str(record)}, served)


SHORT = "Instructions.\n\n" + section("Core · core.md", 3) + section("Rules · rules.md", 3) + section("Latest sessions · sessions.md", 3)


def test_a_return_is_given_only_what_changed(monkeypatch, capsys, tmp_path):
    start(monkeypatch, capsys, SHORT)
    text = again(monkeypatch, capsys, tmp_path, SHORT.replace("Rule 0001", "Rule 0009"))
    assert "Rule 0009" in text and "Rule 0000" in text  # the changed section goes whole
    assert "Core 0000" not in text and "Instructions." not in text and "Late 0000" not in text
    assert text.startswith("COUNCIL session=s1 now=") and hook.RESUMED in text


def test_a_return_with_nothing_new_is_short(monkeypatch, capsys, tmp_path):
    start(monkeypatch, capsys, SHORT)
    assert len(again(monkeypatch, capsys, tmp_path, SHORT)) < 400


def test_a_section_that_changes_back_is_given_again(monkeypatch, capsys, tmp_path):
    start(monkeypatch, capsys, SHORT)
    again(monkeypatch, capsys, tmp_path, SHORT.replace("Rule 0001", "Rule 0009"))
    assert "Rule 0001" in again(monkeypatch, capsys, tmp_path, SHORT)


@pytest.mark.parametrize("source", ["compact", "clear", "startup"])
def test_any_other_start_gets_everything(monkeypatch, capsys, tmp_path, source):
    start(monkeypatch, capsys, SHORT)
    assert body_lines(again(monkeypatch, capsys, tmp_path, SHORT, source=source)) == body_lines(SHORT)


def test_a_return_gets_everything_when_it_is_not_certain_what_it_holds(monkeypatch, capsys, tmp_path):
    assert body_lines(again(monkeypatch, capsys, tmp_path, SHORT, sid="unknown")) == body_lines(SHORT)
    start(monkeypatch, capsys, SHORT)
    assert body_lines(again(monkeypatch, capsys, tmp_path, SHORT, held=False)) == body_lines(SHORT)


def test_what_was_still_waiting_is_not_taken_as_given(monkeypatch, capsys, tmp_path):
    served = memory()
    start(monkeypatch, capsys, served)  # its second piece goes with a message that never came
    first = again(monkeypatch, capsys, tmp_path, served)
    assert body_lines(first) | body_lines(message(monkeypatch, capsys)) == body_lines(served)


def test_a_return_while_the_memory_is_away_forgets_nothing(monkeypatch, capsys, tmp_path):
    start(monkeypatch, capsys, SHORT)
    before = (hook.STATE / "s1.start").read_text()

    def away(*a, **k):
        raise OSError("refused")
    with monkeypatch.context() as m:
        m.setattr(hook, "fetch", away)
        m.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(
            {"hook_event_name": "SessionStart", "session_id": "s1", "source": "resume"}).encode()), encoding="utf-8"))
        hook.main()
    assert "unreachable" in capsys.readouterr().out
    assert (hook.STATE / "s1.start").read_text() == before


def test_a_topic_changed_with_council_thread_counts_as_a_changed_note():
    assert "mcp__council__council_thread".endswith(hook.MUTATING)

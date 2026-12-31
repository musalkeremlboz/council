"""council_thread changes one topic of threads.md: the rest of the note is neither sent nor touched, a topic
stays short, and nothing is overwritten unseen. Measured on 2026-12-25 over 14 days: threads.md was read 446
times (1.5 million characters) and written 394 times, mostly for one topic."""
import asyncio
import json

import pytest

from council import server
from council.store import now_local
from council.threads import CLOSE_CHARS, TOPIC_CHARS, TOPIC_LINES

NOTE = ("# Threads\n\nKural: konu başına en fazla 2-3 satır.\n\n## Active\n\n### COUNCIL\n- Sürüm kurulu.\n- Sırada: araç.\n\n"
        "### Halka\nÖnce oku: `projects/halka/project.md`\n- Pilot açık.\n\n#### Mağaza\n- İncelemede.\n\n"
        "### Kısa konular\n- Notlar.\n\n## Closed\n- 22.12 · Eski iş bitti.\n")


@pytest.fixture
def tools(tmp_path, monkeypatch):
    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    _, store = server.build(str(tmp_path / "data"))
    store.write("threads.md", NOTE, expected_sha=store.read("threads.md").sha)

    def call(topic, **args):
        return json.loads(asyncio.run(made[0].call_tool("council_thread", {"topic": topic, **args})).content[0].text)

    call.store = store
    call.note = lambda: store.read("threads.md").text
    return call


def test_without_text_it_shows_one_topic_and_changes_nothing(tools):
    got = tools("council")
    assert got["topic"] == "COUNCIL" and got["text"] == "- Sürüm kurulu.\n- Sırada: araç." and got["sha"]
    assert tools.note() == NOTE and "Halka" not in json.dumps(got, ensure_ascii=False)


def test_an_update_replaces_that_topic_and_leaves_every_other_character(tools):
    got = tools("COUNCIL", text="- Araç kuruldu.", sha=tools("COUNCIL")["sha"])
    assert "error" not in got and got["path"] == "threads.md"
    assert tools.note() == NOTE.replace("- Sürüm kurulu.\n- Sırada: araç.", "- Araç kuruldu.")
    assert tools("COUNCIL")["sha"] == got["sha"]  # the next change needs no read


def test_an_update_without_the_sha_shows_what_would_be_lost(tools):
    got = tools("COUNCIL", text="- Yeni.")
    assert "error" in got and "Sürüm kurulu" in got["text"] and got["sha"] == tools("COUNCIL")["sha"]
    assert tools.note() == NOTE


def test_a_topic_changed_by_someone_else_is_not_overwritten(tools):
    sha = tools("COUNCIL")["sha"]
    tools("COUNCIL", text="- Başkası yazdı.", sha=sha)
    got = tools("COUNCIL", text="- Eski bilgi.", sha=sha)
    assert "error" in got and got["text"] == "- Başkası yazdı."
    assert "Başkası yazdı" in tools.note() and "Eski bilgi" not in tools.note()


def test_a_change_in_another_topic_does_not_get_in_the_way(tools):
    sha = tools("COUNCIL")["sha"]
    tools("Halka", text="- Kapandı.", sha=tools("Halka")["sha"])
    assert "error" not in tools("COUNCIL", text="- Yeni.", sha=sha)


def test_a_topic_comes_with_the_headings_under_it(tools):
    assert tools("Halka")["text"].endswith("#### Mağaza\n- İncelemede.")
    tools("Halka", text="- Tek satır.", sha=tools("Halka")["sha"])
    assert "Mağaza" not in tools.note() and "### Halka\n- Tek satır.\n\n### Kısa konular" in tools.note()


@pytest.mark.parametrize("text", ["- a\n" * (TOPIC_LINES + 1), "- " + "x" * TOPIC_CHARS])
def test_a_long_text_is_refused_with_the_way_out(tools, text):
    got = tools("COUNCIL", text=text, sha=tools("COUNCIL")["sha"])
    assert str(TOPIC_LINES) in got["error"] and str(TOPIC_CHARS) in got["error"] and "project note" in got["error"]
    assert tools.note() == NOTE


def test_a_topic_already_over_the_limit_may_shrink_but_not_grow(tools):
    lines = [f"- satır {i}" for i in range(6)]
    long = NOTE.replace("- Sürüm kurulu.\n- Sırada: araç.", "\n".join(lines))
    tools.store.write("threads.md", long, expected_sha=tools.store.read("threads.md").sha)
    sha = tools("COUNCIL")["sha"]
    assert "error" in tools("COUNCIL", text="\n".join(lines + ["- bir daha"]), sha=sha)
    got = tools("COUNCIL", text="\n".join(lines[:5]), sha=sha)
    assert "error" not in got and "error" not in tools("COUNCIL", text="\n".join(lines[:5]).replace("4", "9"), sha=got["sha"])


def test_an_unknown_topic_is_not_opened_by_mistake(tools):
    got = tools("Counsil", text="- Yazım hatası.")
    assert "open" in got["error"] and got["topics"] == ["COUNCIL", "Halka", "Kısa konular"]
    assert tools.note() == NOTE


def test_open_puts_a_new_topic_first_and_refuses_one_that_is_there(tools):
    got = tools("Yeni iş", text="- Başladı.", action="open")
    assert got["topic"] == "Yeni iş" and "## Active\n\n### Yeni iş\n- Başladı.\n\n### COUNCIL\n" in tools.note()
    assert tools.note().replace("### Yeni iş\n- Başladı.\n\n", "") == NOTE
    assert "error" in tools("council", text="- x", action="open")


def test_close_moves_a_topic_to_the_closed_list_as_one_dated_line(tools):
    got = tools("Halka", text="Yayınlandı: `projects/halka/project.md`", sha=tools("Halka")["sha"], action="close")
    assert "error" not in got and "### Halka" not in tools.note() and "Mağaza" not in tools.note()
    line = f"- {now_local():%Y-%m-%d} · Halka · Yayınlandı: `projects/halka/project.md`"
    assert f"## Closed\n{line}\n- 22.12 · Eski iş bitti.\n" in tools.note()
    assert "error" in tools("Halka")  # a closed line is not an active topic


@pytest.mark.parametrize("args", [{"text": "Bitti."}, {"text": "", "sha": "x"}, {"text": "a\nb"}, {"text": "x" * (CLOSE_CHARS + 1)}])
def test_close_needs_the_sha_and_one_short_line(tools, args):
    sha = {"sha": tools("Halka")["sha"]} if args["text"] != "Bitti." else {}
    assert "error" in tools("Halka", action="close", **{**args, **sha})
    assert tools.note() == NOTE


@pytest.mark.parametrize("text", ["## Closed\n- x", "- x\n### Halka\n- y", "```\nx", "- x\n# Threads"])
def test_text_cannot_break_the_shape_of_the_note(tools, text):
    assert "error" in tools("COUNCIL", text=text, sha=tools("COUNCIL")["sha"])
    assert tools.note() == NOTE


def test_the_topics_own_heading_and_blank_lines_in_the_text_are_forgiven(tools):
    tools("COUNCIL", text="\n### COUNCIL\n\n- Bir.\n\n- İki.\n", sha=tools("COUNCIL")["sha"])
    assert "### COUNCIL\n- Bir.\n- İki.\n\n### Halka\n" in tools.note()


@pytest.mark.parametrize("topic", ["", "  ", "###", "iki\nsatır", "x" * 200])
def test_a_topic_needs_a_plain_name(tools, topic):
    assert "error" in tools(topic, text="- x", action="open") and tools.note() == NOTE


def test_an_unknown_action_is_refused(tools):
    assert "action" in tools("COUNCIL", text="- x", action="delete")["error"]


def test_a_note_without_the_usual_headings_still_works(tools):
    tools.store.write("threads.md", "# Threads\n", expected_sha=tools.store.read("threads.md").sha)
    sha = tools("Yeni", text="- Bir.", action="open")["sha"]
    assert tools.note() == "# Threads\n\n## Active\n\n### Yeni\n- Bir.\n"
    tools("Yeni", text="Bitti.", sha=sha, action="close")
    assert tools.note() == f"# Threads\n\n## Active\n\n## Closed\n- {now_local():%Y-%m-%d} · Yeni · Bitti.\n"


def test_the_change_is_in_the_history(tools):
    tools("COUNCIL", text="- Yeni.", sha=tools("COUNCIL")["sha"], session_id="abcd1234-gizli")
    assert "topic COUNCIL" in tools.store._git("log", "-1", "--format=%s").stdout

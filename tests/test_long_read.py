"""Very long texts are read in parts, and the outline of a note with hundreds of headings stays short."""
import asyncio
import json
import sqlite3

import pytest

from council import server
from council.index import OUTLINE_CHARS, PART_CHARS, newest_last, outline, parts, sections, short_outline
from council.server import READ_PARTS_FROM

WORDS = "sunucu yedeği alındı ve deneme geçti, sonraki adım kullanıcıda; "
LOG = "# Log 2026-12\n\n" + "\n".join(f"## 2026-12-{d:02d} {h:02d}:00 · iş {d}-{h}\n\n- {WORDS * 5}\n" for d in range(1, 26) for h in range(1, 13))
DECISIONS = "# Proje\n\n## Kararlar\n\n" + "\n".join(f"- Karar {i}: {WORDS * 6}" for i in range(120)) + "\n\n## Açık\n\n- Son iş.\n"
CODE = "# K\n\n```\n" + "\n".join(f"- satir {i} {WORDS}" for i in range(400)) + "\n```\n"


# ---------- cutting ----------

@pytest.mark.parametrize("text", [LOG, DECISIONS, CODE, "x" * 50000, "# A\n\n" + WORDS * 900, WORDS * 900 + "\n\n# Son\n",
                                  "\n" * 30000, "# A\r\n\r\n" + ("- b " + WORDS + "\r\n") * 600, "kısa", ""])
def test_parts_joined_are_the_text_and_none_is_as_long_as_what_is_cut(text):
    got = parts(text)
    assert "".join(got) == text and all(len(p) < READ_PARTS_FROM for p in got)
    assert all(got) or text == ""


def test_parts_are_cut_between_entries_and_are_about_the_same_size():
    got = parts(LOG)
    assert len(got) == round(len(LOG) / PART_CHARS) and all(p.startswith("## 2026-12-") for p in got[1:])
    assert all(0.7 * PART_CHARS < len(p) < 1.4 * PART_CHARS for p in got)
    assert all(p.startswith("- Karar") for p in parts(DECISIONS)[1:-1])


def test_the_order_of_dated_entries_is_seen():
    back = "# G\n\n" + "\n".join(reversed(["## 2026-12-01 10:00 · a\n", "## 2026-12-01 12:00 · b\n"]))
    assert newest_last(LOG) and not newest_last(back) and not newest_last(DECISIONS) and not newest_last("")


# ---------- outlines ----------

def test_a_short_outline_is_left_as_it_is():
    assert short_outline(DECISIONS) == (outline(DECISIONS), 0)


def test_an_outline_of_hundreds_of_headings_keeps_the_newest():
    rows, left = short_outline(LOG)
    assert sum(len(r["heading"]) + 40 for r in rows) <= OUTLINE_CHARS and left == len(outline(LOG)) - len(rows) > 200
    assert rows[-1]["heading"].endswith("iş 25-12") and rows == outline(LOG)[-len(rows):]


def test_the_deepest_headings_go_first_and_their_size_stays_with_the_one_above():
    text = "# A\n\n" + "\n".join(f"## Bölüm {i}\n\ngiriş\n\n" + "\n".join(f"### Alt başlık {i}-{j}\n\n{WORDS}\n" for j in range(12)) for i in range(10))
    rows, left = short_outline(text)
    assert left == 120 and [r["level"] for r in rows] == [1] + [2] * 10
    assert sum(r["chars"] for r in rows) == len(text)


# ---------- the tools ----------

@pytest.fixture
def tools(tmp_path, monkeypatch):
    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    _, store = server.build(str(tmp_path / "data"))
    store.write("log/2026-12.md", LOG)
    store.write("notes/kararlar.md", DECISIONS)

    def call(name, **args):
        return json.loads(asyncio.run(made[0].call_tool(name, args)).content[0].text)

    call.store = store
    call.events = lambda: sqlite3.connect(store.data / "usage.sqlite3").execute(
        "select kind, chars from events order by ts, rowid").fetchall()
    return call


def test_the_whole_of_a_log_starts_with_its_newest_part(tools):
    got = tools("council_read", path="log/2026-12.md", full=True, session_id="s1")
    assert got["part"] == got["parts"] == len(got["parts_start"]) and "iş 25-12" in got["text"]
    assert got["chars"] == len(LOG) and got["sha"] == tools.store.read("log/2026-12.md").sha
    assert "newest" in got["hint"] and "not all of it" in got["hint"]
    assert tools.events()[-1] == ("read", len(got["text"]))


def test_all_parts_together_are_the_note(tools):
    of = tools("council_read", path="log/2026-12.md", full=True)["parts"]
    assert "".join(tools("council_read", path="log/2026-12.md", part=n)["text"] for n in range(1, of + 1)) == LOG


def test_a_note_without_dates_starts_at_its_beginning(tools):
    got = tools("council_read", path="notes/kararlar.md", full=True)
    assert got["part"] == 1 and got["text"].startswith("# Proje") and "newest" not in got["hint"]


def test_a_very_long_section_comes_in_parts_too(tools):
    whole = next(s["text"] for s in sections(DECISIONS) if s["heading"].endswith("Kararlar"))
    got = tools("council_read", path="notes/kararlar.md", section="Kararlar")
    assert got["section"] == "Proje > Kararlar" and got["parts"] > 1
    assert whole == "".join(tools("council_read", path="notes/kararlar.md", section="Kararlar", part=n)["text"]
                            for n in range(1, got["parts"] + 1))


def test_a_text_just_under_the_limit_is_whole(tools):
    text = ("# A\n\n" + WORDS * 400)[:READ_PARTS_FROM - 1]
    tools.store.write("notes/a.md", text)
    got = tools("council_read", path="notes/a.md", full=True)
    assert got["text"] == text and "part" not in got
    assert tools("council_read", path="notes/a.md", part=1)["text"] == text


def test_a_part_that_is_not_there_says_how_many_there_are(tools):
    assert "has" in tools("council_read", path="log/2026-12.md", part=99)["error"]
    assert "error" in tools("council_read", path="log/2026-12.md", part=-1)


def test_the_first_look_at_a_log_is_short(tools):
    got = tools("council_read", path="log/2026-12.md")
    assert "text" not in got and got["headings_left_out"] > 200 and len(json.dumps(got, ensure_ascii=False)) < 9000
    assert "headings_left_out" not in tools("council_read", path="notes/kararlar.md")


# ---------- a part is not the note ----------

def test_a_note_read_in_part_cannot_be_replaced_by_that_reader(tools):
    got = tools("council_read", path="notes/kararlar.md", full=True, session_id="s1")
    args = dict(path="notes/kararlar.md", content="# Proje\n\nözet\n", expected_sha=got["sha"], session_id="s1")
    out = tools("council_write", **args)
    assert "1 of the" in out["error"] and tools.store.read("notes/kararlar.md").text == DECISIONS
    for n in range(2, got["parts"] + 1):
        tools("council_read", path="notes/kararlar.md", part=n, session_id="s1")
    assert "error" not in tools("council_write", **args)


def test_a_note_read_in_part_can_still_be_edited(tools):
    got = tools("council_read", path="notes/kararlar.md", full=True, session_id="s1")
    out = tools("council_edit", path="notes/kararlar.md", edits=[{"old": "- Son iş.", "new": "- Bitti."}],
                expected_sha=got["sha"], session_id="s1")
    assert "error" not in out and tools.store.read("notes/kararlar.md").text.endswith("- Bitti.\n")

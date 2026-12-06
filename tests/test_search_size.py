"""council_search sends less: weak sections dropped, long and later ones shortened (measured 2026-12-06)."""
import asyncio
import json

import pytest

from council import server
from council.index import excerpt
from council.server import SEARCH_EXCERPT, SEARCH_FULL, SEARCH_FULL_MAX, SEARCH_KEEP, SEARCH_KEEP_SCORE, compact

FILL = "dolgu sözü burada. "


def hit(score, text, path="a.md"):
    return {"path": path, "heading": "H", "text": text, "score": score}


def test_the_measured_settings_are_the_ones_in_use():
    assert (SEARCH_FULL, SEARCH_FULL_MAX, SEARCH_EXCERPT, SEARCH_KEEP_SCORE, SEARCH_KEEP) == (4, 1500, 300, 0.6, 3)


def test_a_short_text_is_returned_as_it_is():
    assert excerpt("Turnike kartı okumaz.", "turnike", 300) == "Turnike kartı okumaz."


def test_an_excerpt_is_cut_around_the_words_searched_and_marked():
    text = FILL * 60 + "Havuzun turnikesi kartı okumadı. " + FILL * 60
    got = excerpt(text, "turnike kartı", 300)
    assert "turnikesi kartı okumadı" in got and got.startswith("… ") and got.endswith(" …")
    assert len(got) <= 300 + 4


def test_an_excerpt_prefers_the_stretch_with_more_of_the_words():
    text = "turnike tek başına. " + FILL * 60 + "Şifre ve turnike birlikte geçer. " + FILL * 60
    assert "Şifre ve turnike birlikte" in excerpt(text, "turnike şifre", 200)


def test_words_are_matched_without_turkish_letters_and_with_suffixes():
    text = FILL * 60 + "ŞİFRELERİ değişti. " + FILL * 60
    assert "ŞİFRELERİ değişti" in excerpt(text, "sifre", 200)


def test_when_no_word_is_in_the_text_the_start_is_kept():
    text = "Baş kısım. " + FILL * 60
    got = excerpt(text, "turnike", 100)
    assert got.startswith("Baş kısım.") and got.endswith(" …") and not got.startswith("…")


def test_a_match_at_the_very_end_still_fills_the_excerpt():
    text = FILL * 60 + "turnike"
    got = excerpt(text, "turnike", 200)
    assert got.endswith("turnike") and len(got) >= 190


def test_the_first_sections_come_whole_and_later_ones_as_excerpts():
    long = FILL * 30 + "turnike " + FILL * 30  # about 1,150 characters
    got = compact([hit(20 - i, long, f"n{i}.md") for i in range(8)], "turnike")
    assert [h.get("excerpt", False) for h in got] == [False] * SEARCH_FULL + [True] * 4
    assert all(h["text"] == long for h in got[:SEARCH_FULL])
    assert all(len(h["text"]) <= SEARCH_EXCERPT + 4 and "turnike" in h["text"] for h in got[SEARCH_FULL:])


def test_a_very_long_first_section_is_cut_too():
    got = compact([hit(20, FILL * 400 + "turnike " + FILL * 400)], "turnike")
    assert got[0]["excerpt"] is True and len(got[0]["text"]) <= SEARCH_FULL_MAX + 4 and "turnike" in got[0]["text"]


def test_weak_sections_past_the_third_are_left_out():
    got = compact([hit(s, "kısa", f"n{i}.md") for i, s in enumerate([20, 5, 4, 12, 11.9, 3])], "kısa")
    assert [h["score"] for h in got] == [20, 5, 4, 12]  # the first three stay whatever they score; 12 = 0.6 × 20 stays


def test_the_hits_given_are_not_changed():
    long = FILL * 100
    hits = [hit(20, "kısa")] * 4 + [hit(19, long)]
    got = compact(hits, "dolgu")
    assert hits[4]["text"] == long and "excerpt" not in hits[4] and got[4]["excerpt"] is True
    assert got[0] is hits[0]


def test_nothing_found_stays_nothing():
    assert compact([], "turnike") == []


@pytest.fixture
def tool(tmp_path, monkeypatch):
    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    _, store = server.build(str(tmp_path / "data"))

    def call(query, **more):
        result = asyncio.run(made[0].call_tool("council_search", {"query": query, **more}))
        return json.loads(result.content[0].text)

    call.mcp = made[0]
    return call, store


def test_the_tool_description_says_what_an_excerpt_is(tool):
    call, _ = tool
    described = asyncio.run(call.mcp.list_tools())
    text = next(t.description for t in described if t.name == "council_search")
    assert "excerpt" in text and "council_read" in text


def test_the_search_tool_sends_later_sections_as_excerpts(tool):
    call, store = tool
    for i in range(6):
        store.write(f"n{i}.md", f"# Not {i}\n\n" + "turnike " * (8 - i) + FILL * 30)
    got = call("turnike")["hits"]
    assert len(got) == 6
    assert [h.get("excerpt", False) for h in got] == [False] * 4 + [True] * 2
    assert all(len(h["text"]) <= SEARCH_EXCERPT + 4 for h in got[4:]) and all(len(h["text"]) > 500 for h in got[:4])


def test_the_search_tool_still_answers_when_shortening_fails(tool, monkeypatch):
    call, store = tool
    store.write("n.md", "# Not\n\nturnike " + FILL * 30)
    monkeypatch.setattr(server, "compact", lambda *a: 1 / 0)
    got = call("turnike")
    assert got["hits"][0]["path"] == "n.md" and len(got["hits"][0]["text"]) > 500


def test_of_two_equal_stretches_the_first_is_kept():
    text = FILL * 30 + "ilk turnike burada. " + FILL * 60 + "ikinci turnike burada. " + FILL * 30
    assert "ilk turnike" in excerpt(text, "turnike", 200)

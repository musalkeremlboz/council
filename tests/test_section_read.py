"""council_read opens one section, a large note answers with its headings first, and council_search can stay
inside one note or folder (measured 2026-12-08: reading cost 14 times what searching did)."""
import asyncio
import json
import sqlite3

import pytest

from council import server
from council.index import find_section, outline, sections
from council.learn import Learning
from council.server import READ_OUTLINE_FROM

FILL = "Dolgu cümlesi burada durur. "
NOTE = ("Giriş satırı.\n\n# Havuz\n\nGenel bilgi.\n\n## Turnike\n\nTurnike kartı okumazsa kayıt tarihine bakılır.\n\n"
        "### Kart\n\nKart 42 numaralı dolapta.\n\n## Vardiya\n\nVardiya sabah yedide başlar.\n\n"
        "```\n# kod içinde başlık değil\n```\n\n## Turnike\n\nİkinci turnike kapalı.\n")
BIG = "# Büyük\n\nÖzet.\n\n## Birinci\n\n" + FILL * 150 + "\n\n## İkinci\n\nAranan kirmizi-fener-7 burada.\n\n" + FILL * 150
SK = dict(when="Çalışan bir servisin üstüne yeniden kurulum yapılırken",
          steps="1. Eski işi durdur\n2. Bittiğini doğrula\n3. Yenisini yükle",
          learned_from="Yeniden kurulum hata verdi; bekleyince düzeldi.")


def test_the_measured_threshold_is_the_one_in_use():
    assert READ_OUTLINE_FROM == 5000


def test_sections_follow_the_headings_the_search_index_uses():
    got = sections(NOTE)
    assert [s["heading"] for s in got] == ["", "Havuz", "Havuz > Turnike", "Havuz > Turnike > Kart", "Havuz > Vardiya",
                                           "Havuz > Turnike"]
    assert [s["level"] for s in got] == [0, 1, 2, 3, 2, 2]
    assert "".join(s["text"] for s in got) == NOTE  # nothing lost, nothing twice
    assert "# kod içinde başlık değil" in got[4]["text"]  # a fenced line is not a heading


def test_a_note_without_headings_is_one_section():
    assert [(s["heading"], s["text"]) for s in sections("düz metin")] == [("", "düz metin")]


def test_the_outline_lists_every_heading_with_its_own_size():
    got = outline(NOTE)
    assert got[1] == {"heading": "Havuz", "level": 1, "chars": len("# Havuz\n\nGenel bilgi.\n\n")}
    assert [o["heading"] for o in got] == [s["heading"] for s in sections(NOTE)]


@pytest.mark.parametrize("asked", ["Havuz > Turnike > Kart", "Kart", "kart", "KART ", "### Kart", "Turnike > Kart"])
def test_a_section_is_found_by_its_path_its_title_or_the_end_of_its_path(asked):
    assert find_section(NOTE, asked)["text"].startswith("### Kart\n\nKart 42")


def test_the_full_path_wins_over_a_title_and_a_repeated_heading_gives_the_first():
    assert "kayıt tarihine" in find_section(NOTE, "Havuz > Turnike")["text"]
    assert "kayıt tarihine" in find_section(NOTE, "Turnike")["text"]


def test_a_section_comes_with_its_own_text_only_and_names_what_is_under_it():
    got = find_section(NOTE, "Turnike")
    assert "Kart 42" not in got["text"] and got["subsections"] == ["Havuz > Turnike > Kart"]
    assert find_section(NOTE, "Vardiya")["subsections"] == []


def test_turkish_letters_do_not_have_to_be_typed():
    assert find_section("# Şifre değişimi\n\nYeni.", "sifre degisimi")["text"].endswith("Yeni.")


def test_a_heading_that_is_not_there_is_not_found():
    assert find_section(NOTE, "Olmayan") is None and find_section(NOTE, "") is None


@pytest.fixture
def tools(tmp_path, monkeypatch):
    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    _, store = server.build(str(tmp_path / "data"))
    store.write("projects/havuz/turnike.md", NOTE)
    store.write("projects/havuz/buyuk.md", BIG)
    store.write("projects/finans/borc.md", "# Borç\n\nTurnike için ödenen borç kirmizi-fener-7 değil.")

    def call(name, **args):
        return json.loads(asyncio.run(made[0].call_tool(name, args)).content[0].text)

    call.mcp, call.store = made[0], store
    call.events = lambda: sqlite3.connect(store.data / "usage.sqlite3").execute(
        "select kind, chars from events order by ts, rowid").fetchall()
    return call


def test_a_small_note_is_read_whole_as_before(tools):
    assert tools.store.wait_dates()  # dates come from a background map; wait so both sides see the same day
    got = tools("council_read", path="projects/havuz/turnike.md")
    assert got == {"path": "projects/havuz/turnike.md", "text": NOTE, "sha": tools.store.read("projects/havuz/turnike.md").sha,
                   "updated": tools.store.updated("projects/havuz/turnike.md")}


def test_a_large_note_answers_with_its_headings_and_the_sha(tools):
    got = tools("council_read", path="projects/havuz/buyuk.md")
    assert "text" not in got and got["sha"] == tools.store.read("projects/havuz/buyuk.md").sha
    assert got["chars"] == len(BIG) and [o["heading"] for o in got["outline"]] == ["Büyük", "Büyük > Birinci", "Büyük > İkinci"]
    assert "section" in got["hint"] and "full" in got["hint"]
    assert len(json.dumps(got, ensure_ascii=False)) < 700


def test_a_note_just_under_the_threshold_is_still_whole(tools):
    text = "# A\n\n" + "x" * (READ_OUTLINE_FROM - 5)
    tools.store.write("a.md", text)
    assert len(text) == READ_OUTLINE_FROM and "outline" in tools("council_read", path="a.md")
    tools.store.write("b.md", text[:-1])
    assert tools("council_read", path="b.md")["text"] == text[:-1]


def test_full_gives_the_whole_of_a_large_note(tools):
    assert tools("council_read", path="projects/havuz/buyuk.md", full=True)["text"] == BIG


def test_one_section_is_read_with_the_sha_of_the_whole_note(tools):
    got = tools("council_read", path="projects/havuz/buyuk.md", section="İkinci")
    assert got["text"].startswith("## İkinci\n\nAranan kirmizi-fener-7") and "## Birinci" not in got["text"]
    assert got["section"] == "Büyük > İkinci" and got["sha"] == tools.store.read("projects/havuz/buyuk.md").sha
    assert got["chars"] == len(BIG)


def test_the_text_of_a_section_can_be_edited_with_that_sha(tools):
    from tests.conftest import approve_scope
    from council.workshop import Workshop

    shop = Workshop(tools.store)
    shop.identify("codex", session_id="editor")
    approve_scope(shop, "editor", "havuz", "buyuk.md")
    shop.work("start", "editor", "havuz", "buyuk.md", "Edit section")
    got = tools("council_read", path="projects/havuz/buyuk.md", section="İkinci")
    done = tools("council_edit", session_id="editor", path="projects/havuz/buyuk.md", expected_sha=got["sha"],
                 edits=[{"old": "Aranan kirmizi-fener-7 burada.", "new": "Değişti."}])
    assert "error" not in done and "Değişti." in tools.store.read("projects/havuz/buyuk.md").text


def test_a_section_of_a_small_note_can_be_asked_for_too(tools):
    got = tools("council_read", path="projects/havuz/turnike.md", section="Kart")
    assert got["text"].startswith("### Kart") and got["subsections"] == []


def test_a_section_that_is_not_there_answers_with_the_headings(tools):
    got = tools("council_read", path="projects/havuz/buyuk.md", section="Olmayan")
    assert "Olmayan" in got["error"] and len(got["outline"]) == 3 and "text" not in got


def test_a_skill_is_always_read_whole_and_counted_as_opened(tools, monkeypatch):
    monkeypatch.setattr(server, "READ_OUTLINE_FROM", 50)
    assert "outline" in tools("council_read", path="projects/havuz/turnike.md")
    path = Learning(tools.store).write_skill("Servisi yeniden kurarken beklet", session="s1", **SK)["path"]
    text = tools.store.read(path).text
    assert len(text) > 50 and tools("council_read", path=path)["text"] == text
    assert [k for k, _ in tools.events()] == ["read", "read", "open"]


def test_the_log_counts_what_was_sent_not_the_size_of_the_note(tools):
    tools("council_read", path="projects/havuz/buyuk.md")
    part = tools("council_read", path="projects/havuz/buyuk.md", section="İkinci")
    tools("council_read", path="projects/havuz/buyuk.md", full=True)
    sent = [c for k, c in tools.events() if k == "read"]
    assert sent[1] == len(part["text"]) and sent[2] == len(BIG) and 0 < sent[0] < 400


def test_a_missing_note_is_still_an_error(tools):
    assert "error" in tools("council_read", path="yok.md", section="A")


def test_search_stays_inside_a_folder_or_a_single_note(tools):
    everywhere = {h["path"] for h in tools("council_search", query="turnike")["hits"]}
    assert everywhere == {"projects/finans/borc.md", "projects/havuz/turnike.md"}
    folder = {h["path"] for h in tools("council_search", query="turnike", path="projects/havuz/")["hits"]}
    assert folder == {"projects/havuz/turnike.md"}
    note = tools("council_search", query="kirmizi-fener-7", path="projects/havuz/buyuk.md")["hits"]
    assert [h["path"] for h in note] == ["projects/havuz/buyuk.md"] and "kirmizi-fener-7" in note[0]["text"]


def test_a_path_filter_is_not_a_pattern_and_ignores_a_leading_slash(tools):
    assert tools("council_search", query="turnike", path="projects/h_vuz/")["hits"] == []
    assert tools("council_search", query="turnike", path="projects/%")["hits"] == []
    assert tools("council_search", query="turnike", path="/projects/havuz/")["hits"]


def test_a_path_filter_with_nothing_under_it_says_the_match_is_weak(tools):
    got = tools("council_search", query="turnike", path="projects/yok/")
    assert got["hits"] == [] and got["hint"]


def test_a_filtered_search_finds_what_is_deep_in_the_ranking(tools):
    for i in range(60):
        tools.store.write(f"projects/dolgu/n{i}.md", f"# N{i}\n\nturnike turnike turnike turnike kart {i}")
    got = tools("council_search", query="turnike", path="projects/havuz/")["hits"]
    assert got and all(h["path"].startswith("projects/havuz/") for h in got)


def test_the_tools_show_the_new_arguments_and_say_what_they_do(tools):
    shown = {t.name: t for t in asyncio.run(tools.mcp.list_tools())}
    assert sorted(shown["council_read"].input_schema["properties"]) == ["full", "path", "section", "session_id"]
    assert sorted(shown["council_search"].input_schema["properties"]) == ["limit", "path", "query", "session_id"]
    assert shown["council_read"].input_schema["required"] == ["path"]
    assert "section" in shown["council_read"].description and "outline" in shown["council_read"].description
    assert "path" in shown["council_search"].description
    assert "section" in server.INSTRUCTIONS and "inside that note" in server.INSTRUCTIONS


def test_a_whole_path_is_tried_before_a_title():
    text = "# A\n\n## B\n\nalttaki\n\n# B\n\nüstteki\n"
    assert "üstteki" in find_section(text, "B")["text"] and "alttaki" in find_section(text, "A > B")["text"]

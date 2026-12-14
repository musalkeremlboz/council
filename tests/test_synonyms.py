"""Synonyms note: a search keeps what it finds and its order; what only a synonym finds comes after, marked."""
import pytest

from council import check
from council.index import SYNONYM_EXTRA, SYNONYMS_NOTE, parse_synonyms, synonyms_for
from council.server import compact
from council.store import Store


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "data")
    s.write("projects/ornek/turnike.md", "# Turnike\n\nTurnike kartı okumazsa iş kaydına bakılır.")
    s.write("projects/ornek/kurs.md", "# Kurs\n\nKurs açarken iş planı yazılır.")
    s.write("profil.md", "# Profil\n\nKahraman bir kasabada memur olarak çalışıyor.")
    s.write("projects/ev/gorev.md", "# Ev\n\nHaftalık görevler: çamaşır, bulaşık.")
    return s


def put(store, path, text):
    store.write(path, text, expected_sha=store.read(path).sha if store.exists(path) else "")


def paths(hits):
    return [h["path"] for h in hits]


def test_lines_with_equals_are_groups_and_the_rest_is_left_out():
    text = "# Eşanlamlılar\n\n- İş = Memur = görev\nbir açıklama\n- tek = \n```\na = b\n```\n1. araba = otomobil\n"
    assert parse_synonyms(text) == [["is", "memur", "gorev"], ["araba", "otomobil"]]


def test_groups_sharing_a_term_are_one_group():
    assert parse_synonyms("- iş = memur\n- memur = görevli\n") == [["is", "memur", "gorevli"]]


def test_a_short_term_matches_only_the_whole_word():
    groups = [["is", "memur"]]
    assert synonyms_for("bunu istiyorum", groups) == [] and synonyms_for("isim", groups) == []
    assert synonyms_for("ne iş yapıyorum", groups) == ["memur"]
    assert synonyms_for("memurluk nasıl", groups) == ["is"]


def test_without_the_note_a_search_is_what_it_was(store):
    assert store.index.search("ne iş yapıyorum", synonyms=True) == store.index.search("ne iş yapıyorum")


def test_direct_hits_keep_their_order_and_synonym_hits_come_after_marked(store):
    put(store, SYNONYMS_NOTE, "# Eşanlamlılar\n\n- iş = memur = görev\n")
    direct = store.index.search("turnike iş yapıyorum")
    got = store.index.search("turnike iş yapıyorum", synonyms=True)
    assert got[:len(direct)] == direct and direct
    extra = got[len(direct):]
    assert {h["path"] for h in extra} == {"profil.md", "projects/ev/gorev.md"}
    assert all(h["via"] in ("memur", "gorev") for h in extra)
    assert SYNONYMS_NOTE not in paths(got[len(direct):])
    assert len(set((h["path"], h["text"]) for h in got)) == len(got)


def test_at_most_a_few_are_added(store):
    for i in range(SYNONYM_EXTRA + 3):
        store.write(f"n/memur{i}.md", f"# M{i}\n\nmemur {i}")
    put(store, SYNONYMS_NOTE, "- iş = memur\n")
    direct = store.index.search("iş")
    assert len(store.index.search("iş", synonyms=True)) == len(direct) + SYNONYM_EXTRA


def test_a_changed_note_is_read_again(store):
    put(store, SYNONYMS_NOTE, "- iş = memur\n")
    assert "profil.md" in paths(store.index.search("iş", synonyms=True))
    put(store, SYNONYMS_NOTE, "- iş = görev\n")
    got = store.index.search("iş", synonyms=True)
    assert "profil.md" not in paths(got) and "projects/ev/gorev.md" in paths(got)


def test_search_inside_a_folder_keeps_synonym_hits_inside_it(store):
    put(store, SYNONYMS_NOTE, "- iş = memur = görev\n")
    assert all(p.startswith("projects/") for p in paths(store.index.search("iş", synonyms=True, prefix="projects/")))


def test_compact_keeps_a_synonym_hit_however_weak():
    hits = [{"path": f"{i}.md", "heading": "", "text": "x", "score": 10.0} for i in range(4)]
    hits.append({"path": "s.md", "heading": "", "text": "memur", "score": 0.1, "via": "memur"})
    assert compact(hits, "iş")[-1]["path"] == "s.md"


def test_check_counts_a_question_found_through_a_synonym(store):
    check.add_question(store, "ne iş yapıyorum", ["profil.md"])
    assert check.search_report(store)["search"] == 0
    put(store, SYNONYMS_NOTE, "- iş = memur\n")
    assert check.search_report(store)["search"] == 1


def test_each_synonym_takes_its_turn(store):
    for i in range(5):
        store.write(f"n/memur{i}.md", f"# M{i}\n\nmemur memur memur {i}")
    put(store, SYNONYMS_NOTE, "- iş = memur = görev\n")
    extra = [h for h in store.index.search("iş", synonyms=True) if "via" in h]
    assert [h["via"] for h in extra][:2] == ["memur", "gorev"]


def test_the_synonyms_note_itself_is_found_only_by_a_search_inside_it(store):
    put(store, SYNONYMS_NOTE, "- iş = memur = görev\n")
    assert SYNONYMS_NOTE not in paths(store.index.search("memur görev"))
    assert SYNONYMS_NOTE not in paths(store.index.search("memur görev", synonyms=True))
    assert paths(store.index.search("memur", prefix=SYNONYMS_NOTE)) == [SYNONYMS_NOTE]


def test_a_sentence_that_holds_an_equals_sign_is_not_a_group():
    text = ("Arama bir satırdaki sözcükleri aynı sayar. Bir satır: `- sözcük = sözcük = sözcük`. Kısa olanlar birebir.\n"
            "- iş = işi = memur\n- yapay zeka = yapay zekâ = ai\n")
    assert parse_synonyms(text) == [["is", "isi", "memur"], ["yapay zeka", "ai"]]

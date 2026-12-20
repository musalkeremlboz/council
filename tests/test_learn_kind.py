"""Skill kinds: recipe and lesson; lessons are sharpened before they multiply; no retirement by age."""
import pytest

from council import learn
from council.learn import Learning, parse_skill, render_skill
from council.recall import Recall
from council.store import Store

STEPS = "1. Yedek al\n2. Değiştir"
FROM = "Bir dosya bozulunca yedek olmadığı için iki saat kaybedildi."


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


@pytest.fixture
def L(store):
    return Learning(store)


def lesson(L, name, when, **kw):
    return L.write_skill(name, when, STEPS, FROM, kind="lesson", **kw)


def test_kind_roundtrip():
    text = render_skill("Önce yedek", "Bir şey değişirken", STEPS, FROM, kind="lesson")
    assert "- **Kind:** lesson\n" in text and parse_skill(text)["kind"] == "lesson"
    assert text.index("**Status:**") < text.index("**Kind:**")
    plain = render_skill("Önce yedek", "Bir şey değişirken", STEPS, FROM)
    assert parse_skill(plain)["kind"] == "recipe" and "Kind" not in plain
    assert "Kind" not in render_skill("Önce yedek", "Bir şey değişirken", STEPS, FROM, kind="recipe")
    odd = plain.replace("- **Status:**", "- **Kind:** başka\n- **Status:**")
    assert parse_skill(odd)["kind"] == "recipe"


def test_revision_keeps_kind(L, store):
    first = lesson(L, "Önce yedek al, sonra değiştir", "Bir şey değişmeden önce")
    again = L.write_skill("Önce yedek al, sonra değiştir", "Bir şey değişmeden önce", "1. Yedek\n2. Değiştir", FROM,
                          expected_sha=first["sha"])
    assert parse_skill(store.read(again["path"]).text)["kind"] == "lesson"
    assert L.skills()[first["path"]][1]["kind"] == "lesson"


def test_recipe_stays_a_recipe_without_a_line(L, store):
    r = L.write_skill("Servisi kur", "Servis kurulurken", STEPS, FROM)
    assert "Kind" not in store.read(r["path"]).text


def test_similar_lesson_returns_pointer(L, store):
    first = lesson(L, "Önce yedek al, sonra değiştir", "Bir dosyayı değiştirmeden önce yedek almak gerekince")
    before = set(store.list())
    out = lesson(L, "Değiştirmeden önce yedek al", "Bir dosyayı değiştirmeden önce yedek almak gerekince")
    assert out["similar"] == first["path"] and "new_lesson" in out["notice"] and first["path"] in out["notice"]
    assert set(store.list()) == before
    made = lesson(L, "Değiştirmeden önce yedek al", "Bir dosyayı değiştirmeden önce yedek almak gerekince",
                  new_lesson=True)
    assert "similar" not in made and store.exists(made["path"])


def test_soft_max_notice(L, monkeypatch):
    monkeypatch.setattr(learn, "LESSON_SOFT_MAX", 1)
    one = lesson(L, "Önce yedek al", "Dosya değişirken")
    assert "Lessons are many" not in one["notice"]
    two = lesson(L, "Zamanı ölç", "Yavaşlık aranırken", new_lesson=True)
    assert "Lessons are many (2); consider merging." in two["notice"]


def test_lesson_display_kinds(L):
    new = lesson(L, "Önce yedek al", "Dosya değişirken")
    assert "Ders öğrenildi" in new["display"]
    assert learn.DISPLAY_WORDS["en"]["lesson_new"] == "Lesson learned"
    assert learn.DISPLAY_WORDS["en"]["lesson_edit"] == "Lesson sharpened"
    edit = L.write_skill("Önce yedek al", "Dosya değişirken", STEPS, FROM, expected_sha=new["sha"])
    assert "Ders keskinleştirildi" in edit["display"]


RECIPE = dict(when="Eski projede servis kurulurken", steps=STEPS, learned_from=FROM)


def test_index_lists_recipes_only(L):
    r = L.write_skill("Servisi kur", session="s", **RECIPE)["path"]
    les = lesson(L, "Önce yedek al", "Dosya değişirken")["path"]
    paths, left = L.index()
    assert paths == [r] and left == 0 and les not in paths


def withdraw_old(store, L):
    r = L.write_skill("Eski servis tarifi", project="eski", **RECIPE)["path"]
    les = lesson(L, "Eski dersi hatırla", "Eski projede servis kurulurken", project="eski")["path"]
    assert r.startswith("projects/eski/skills/")
    Recall(store).apply("retract", "projects/eski/", "kapandı")
    return r, les


def test_index_skips_withdrawn_recipes(store, L):
    r, _ = withdraw_old(store, L)
    keep = L.write_skill("Servisi kur", **RECIPE)["path"]
    assert L.index()[0] == [keep]
    assert L.is_live_skill(r)


def test_live_among_drops_withdrawn_recipes_not_lessons(store, L):
    r, les = withdraw_old(store, L)
    assert L.live_among([r, les]) == [les]


def test_match_skips_withdrawn_recipe_keeps_lesson(store, L):
    r, les = withdraw_old(store, L)
    got = L.match("Eski projede servis kurulurken ne yapmalı eski servis")
    assert [m["path"] for m in got] == [les] and got[0]["kind"] == "lesson"


def test_match_carries_kind_for_recipes(L):
    L.write_skill("Servisi yeniden kurarken beklet", **RECIPE)
    got = L.match("Eski projede servis kurulurken ne yapmalı")
    assert got and got[0]["kind"] == "recipe"


def test_lessons_listing_order(L):
    a = lesson(L, "Önce yedek al", "Dosya değişirken")
    b = lesson(L, "Zamanı ölç", "Yavaşlık aranırken", new_lesson=True)
    L.write_skill("Servisi kur", **RECIPE)
    got = L.lessons()
    assert [p for p, _ in got] == [b["path"], a["path"]] or [p for p, _ in got] == [a["path"], b["path"]]
    assert all(f["kind"] == "lesson" for _, f in got) and len(got) == 2


def test_established_lessons_first(L, store):
    a = lesson(L, "Önce yedek al", "Dosya değişirken")
    b = lesson(L, "Zamanı ölç", "Yavaşlık aranırken", new_lesson=True)
    text = store.read(a["path"]).text.replace("- **Status:** candidate", "- **Status:** established")
    store.write(a["path"], text, a["sha"], "test")
    assert [p for p, _ in L.lessons()][0] == a["path"]


def test_no_age_retirement():
    assert not hasattr(learn, "RETIRE_UNUSED_DAYS") and not hasattr(Learning, "tidy")


def test_display_words():
    line = learn.display_line("rule", "x", "tr", "established")
    assert "yerleşik" in line and "kalıcı" not in line
    for lang, expect in (("tr", "Geri çekildi"), ("en", "Withdrawn")):
        assert learn.DISPLAY_WORDS[lang]["recall_retract"] == expect


def test_promoting_a_recipe_checks_for_a_similar_lesson(L, store):
    first = lesson(L, "Önce yedek al, sonra değiştir", "Bir dosyayı değiştirmeden önce yedek almak gerekince")
    recipe = L.write_skill("Değiştirmeden önce yedek al", "Bir dosyayı değiştirmeden önce yedek almak gerekince",
                           STEPS, FROM)
    before = store.read(recipe["path"]).text
    out = L.write_skill("Değiştirmeden önce yedek al", "Bir dosyayı değiştirmeden önce yedek almak gerekince",
                        STEPS, FROM, expected_sha=recipe["sha"], kind="lesson")
    assert out["similar"] == first["path"] and store.read(recipe["path"]).text == before
    done = L.write_skill("Değiştirmeden önce yedek al", "Bir dosyayı değiştirmeden önce yedek almak gerekince",
                         STEPS, FROM, expected_sha=recipe["sha"], kind="lesson", new_lesson=True)
    assert "similar" not in done and parse_skill(store.read(recipe["path"]).text)["kind"] == "lesson"


def test_promotion_ignores_its_own_path(L, store):
    recipe = L.write_skill("Servisi yeniden kur", "Çalışan bir servisin üstüne yeniden kurulum yapılırken",
                           STEPS, FROM)
    out = L.write_skill("Servisi yeniden kur", "Çalışan bir servisin üstüne yeniden kurulum yapılırken",
                        STEPS, FROM, expected_sha=recipe["sha"], kind="lesson")
    assert "similar" not in out and parse_skill(store.read(recipe["path"]).text)["kind"] == "lesson"
    again = L.write_skill("Servisi yeniden kur", "Çalışan bir servisin üstüne yeniden kurulum yapılırken",
                          STEPS, FROM, expected_sha=out["sha"], kind="lesson")  # a lesson revised: no check
    assert "similar" not in again

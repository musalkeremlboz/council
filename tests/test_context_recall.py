"""Context: lessons at start, closed topics withdrawn from what is pushed, dates on served notes."""
import pytest

from council.context import bootstrap, lessons_block, relevant, skills_block, skills_start
from council.learn import INDEX_BUDGET, LESSON_BUDGET, Learning
from council.recall import RECALL, Recall
from council.store import Store, now_local

STEPS = "1. Önce yedek al\n2. Sonra değiştir"
FROM = "Bir kez veri kaybolmuştu."


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def note(store, path, text):
    store.write(path, text)


def test_updated_is_local_date_or_empty(store):
    note(store, "projects/a/project.md", "# A\n\nzürafa notu\n")
    assert store.updated("projects/a/project.md") == now_local().strftime("%Y-%m-%d")
    assert store.updated("projects/yok.md") == ""


def test_withdrawn_note_not_in_relevant(store):
    note(store, "projects/eski/project.md", "# Eski\n\n## Plan\nzürafa tarlası kurulumu\n")
    assert "projects/eski/project.md" in relevant(store, "zürafa tarlası")
    Recall(store).apply("retract", "projects/eski/", "Bitti.")
    assert "projects/eski" not in relevant(store, "zürafa tarlası")
    assert "projects/eski" not in bootstrap(store, "zürafa tarlası")
    assert store.index.search("zürafa tarlası", limit=5)  # a deliberate search still finds it


def test_kept_note_still_relevant(store):
    note(store, "projects/eski/project.md", "# Eski\n\n## Plan\nzürafa tarlası kurulumu\n")
    r = Recall(store)
    r.apply("retract", "projects/eski/", "Bitti.")
    r.apply("keep", "projects/eski/project.md", "hâlâ lazım")
    assert "projects/eski/project.md" in relevant(store, "zürafa tarlası")


def test_relevant_head_has_date(store):
    note(store, "projects/a/project.md", "# A\n\n## Plan\nzürafa tarlası kurulumu\n")
    today = now_local().strftime("%Y-%m-%d")
    for text in (relevant(store, "zürafa tarlası"), bootstrap(store, "zürafa tarlası")):
        head = next(l for l in text.splitlines() if l.startswith("- projects/a/project.md"))
        assert head.endswith(" · " + today)


def start_context(store, learning, query):
    return bootstrap(store, query) + "\n" + skills_start(learning)


def make_lessons(store, n=2):
    L = Learning(store)
    for i in range(n):
        L.write_skill(f"Ders numara {i} farklı", f"Durum {i} ortaya çıkınca", STEPS, FROM, kind="lesson")
    return L


def test_lessons_block_at_start(store):
    L = make_lessons(store)
    L.write_skill("Tarif bir", "Bir tarifin zamanı", STEPS, FROM)
    text = start_context(store, L, "")
    assert "[COUNCIL · lessons" in text and text.index("[COUNCIL · lessons") < text.index("[COUNCIL · saved skills")
    index = text[text.index("[COUNCIL · saved skills"):]
    assert "tarif-bir" in index and "ders-numara" not in index
    assert "- Ders numara 0 farklı — Durum 0 ortaya çıkınca" in text


def test_lessons_block_fits_budget_and_names_the_rest(store):
    L = Learning(store)
    names = "elma armut kiraz üzüm incir nar şeftali erik vişne kayısı muz portakal".split()
    for n in names:  # distinct words, so none is taken for a sharpening of another
        L.write_skill(f"{n} kuralı {n}", f"{n} " * 12 + "durumunda", STEPS, FROM, kind="lesson")
    block = lessons_block(L)
    assert len(block) <= LESSON_BUDGET and "more not listed" in block
    assert lessons_block(Learning(Store(store.data.parent / "bos"))) == ""


def test_index_gets_what_lessons_leave(store):
    L = make_lessons(store)
    text = start_context(store, L, "")
    assert len(text) - len(bootstrap(store, "")) <= INDEX_BUDGET + 1


def test_registry_broken_serves_normally(store):
    note(store, "projects/a/project.md", "# A\n\n## Plan\nzürafa tarlası kurulumu\n")
    before = (relevant(store, "zürafa tarlası"), bootstrap(store, "zürafa tarlası"))
    note(store, RECALL, "## Geri çekilen konular\n- ```\x00 ?? `\n\n## ??\n- `../x` · bozuk\n")
    assert (relevant(store, "zürafa tarlası"), bootstrap(store, "zürafa tarlası")) == before


def test_pointer_marks_kind(store):
    L = Learning(store)
    L.write_skill("Servisi yeniden kur", "Servis yeniden kurulurken çalışan işi bekle", STEPS, FROM)
    L.write_skill("Önce yedek alınır", "Servis yeniden kurulurken önce yedek al", STEPS, FROM, kind="lesson")
    block, shown = skills_block(L, "servis yeniden kurulurken", None)
    assert any(l.startswith("- [tarif] skills/servisi-yeniden-kur.md — ") for l in block.splitlines())
    assert any(l.startswith("- [ders] skills/") for l in block.splitlines())


def test_lesson_in_withdrawn_folder_still_pointed_recipe_not(store):
    L = Learning(store)
    L.write_skill("Eski tarif", "Eski iş yeniden kurulurken", STEPS, FROM, project="eski")
    L.write_skill("Eski ders", "Eski iş yeniden kurulurken", STEPS, FROM, project="eski", kind="lesson")
    Recall(store).apply("retract", "projects/eski/", "Bitti.")
    block, _ = skills_block(L, "eski iş yeniden kurulurken", None)
    assert "[ders]" in block and "[tarif]" not in block
    assert "Eski ders" in lessons_block(L)


# ---------- fix wave: the date is the last commit, not the mtime ----------
def test_updated_is_commit_date_not_mtime(store, monkeypatch):
    import os
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2020-03-05T12:00:00+00:00")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2020-03-05T12:00:00+00:00")
    note(store, "projects/a/project.md", "# A\n\nzürafa notu\n")
    monkeypatch.undo()
    os.utime(store.vault / "projects/a/project.md", (1_900_000_000, 1_900_000_000))
    assert store.updated("projects/a/project.md") == "2020-03-05"


def test_updated_empty_without_commit(store):
    (store.vault / "projects").mkdir(exist_ok=True)
    (store.vault / "projects/yeni.md").write_text("# Yeni\n", encoding="utf-8")  # never committed
    assert store.updated("projects/yeni.md") == ""
    assert store.updated("projects/yok.md") == ""
    assert store.updated("../disari.md") == ""


def test_updated_runs_git_once_per_head(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    note(store, "projects/b/project.md", "# B\n\nbir\n")
    calls = []
    real = store._git
    monkeypatch.setattr(store, "_git", lambda *a, **k: (calls.append(a) if a[0] == "log" else None, real(*a, **k))[1])
    first = [store.updated("projects/a/project.md"), store.updated("projects/b/project.md")]
    n = len(calls)
    assert n == 2 and all(first)
    assert [store.updated("projects/a/project.md"), store.updated("projects/b/project.md")] == first
    assert len(calls) == n  # same HEAD: nothing ran again
    note(store, "projects/c/project.md", "# C\n\nbir\n")  # a new commit moves HEAD: asked again
    store.updated("projects/a/project.md")
    assert len(calls) == n + 1


def test_updated_cost_with_fifty_notes(store):
    import time
    for i in range(50):
        note(store, f"projects/p{i}/project.md", f"# P{i}\n\nzürafa {i}\n")
    paths = [f"projects/p{i}/project.md" for i in range(50)]
    t = time.perf_counter()
    days = [store.updated(p) for p in paths]
    cold = (time.perf_counter() - t) / 50
    t = time.perf_counter()
    [store.updated(p) for p in paths]
    warm = (time.perf_counter() - t) / 50
    print(f"updated(): cold {cold * 1000:.1f} ms/note, warm {warm * 1000:.4f} ms/note")
    assert all(days) and warm < cold / 20


def test_updated_git_is_short_and_a_timeout_gives_empty_uncached(store, monkeypatch):
    import subprocess
    from council import store as store_mod
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    real, seen = store_mod.run_hidden, []

    def hung(cmd, **kw):
        if "log" in cmd:
            seen.append(kw["timeout"])
            raise subprocess.TimeoutExpired(cmd, kw["timeout"])
        return real(cmd, **kw)

    monkeypatch.setattr(store_mod, "run_hidden", hung)
    assert store.updated("projects/a/project.md") == "" and seen == [3]
    monkeypatch.setattr(store_mod, "run_hidden", real)
    assert store.updated("projects/a/project.md") != ""  # the empty answer was not cached

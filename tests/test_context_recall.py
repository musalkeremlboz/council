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
    assert store.wait_dates()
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
    assert store.wait_dates()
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
    assert "Önce yedek al" in text and "(skills/ders-numara-0-farkli.md)" in text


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
    assert store.wait_dates()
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


# ---------- fix wave: the date is the last commit, kept in a map built off the message path ----------
import subprocess
import threading
import time

from council import store as store_mod


def git(store, *args):
    return subprocess.run(["git", "-C", str(store.vault), *args], check=True, capture_output=True, text=True).stdout


def counting(store, monkeypatch, wait_for=None):
    """Patch store._git; returns the list of (args) of every call made from now on."""
    calls, real = [], store._git

    def spy(*a, **k):
        calls.append(a)
        if wait_for is not None and "log" in a:
            wait_for.wait(10)
        return real(*a, **k)

    monkeypatch.setattr(store, "_git", spy)
    return calls


def test_updated_is_commit_date_not_mtime(store, monkeypatch):
    import os
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2020-03-05T12:00:00+00:00")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2020-03-05T12:00:00+00:00")
    note(store, "projects/a/project.md", "# A\n\nzürafa notu\n")
    monkeypatch.undo()
    os.utime(store.vault / "projects/a/project.md", (1_900_000_000, 1_900_000_000))
    assert store.wait_dates()
    assert store.updated("projects/a/project.md") == "2020-03-05"


def test_updated_empty_without_commit(store):
    (store.vault / "projects").mkdir(exist_ok=True)
    (store.vault / "projects/yeni.md").write_text("# Yeni\n", encoding="utf-8")  # never committed
    note(store, "projects/eski.md", "# Eski\n")
    assert store.wait_dates()
    assert store.updated("projects/eski.md") != ""
    assert store.updated("projects/yeni.md") == ""
    assert store.updated("projects/yok.md") == ""
    assert store.updated("../disari.md") == ""


def test_updated_does_not_block_while_the_map_builds(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    gate = threading.Event()
    counting(store, monkeypatch, wait_for=gate)
    t = time.perf_counter()
    assert store.updated("projects/a/project.md") == ""  # starts the build, answers at once
    assert store.updated("projects/a/project.md") == ""
    assert time.perf_counter() - t < 1
    gate.set()
    assert store.wait_dates()
    assert store.updated("projects/a/project.md") != ""


def test_a_new_commit_updates_the_map_in_one_log_call(store, monkeypatch):
    for n in "abcdefghij":
        note(store, f"projects/{n}/project.md", f"# {n}\n\nbir\n")
    assert store.wait_dates()
    paths = [f"projects/{n}/project.md" for n in "abcdefghij"]
    calls = counting(store, monkeypatch)
    assert all(store.updated(p) for p in paths)
    assert calls == []  # at HEAD: nothing runs, however many notes
    monkeypatch.undo()
    note(store, "projects/k/project.md", "# k\n\nbir\n")  # a new commit moves HEAD
    calls = counting(store, monkeypatch)
    assert all(store.updated(p) for p in paths)  # one HEAD behind: the map as it is
    assert store.wait_dates()
    assert store.updated("projects/k/project.md")
    assert sum("log" in c for c in calls) == 1 and not any("-1" in c for c in calls)
    assert len(calls) <= 2  # the ancestor check and the one log


def test_updated_never_runs_git_in_the_calling_thread(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    threads, real = [], store._git

    def spy(*a, **k):
        threads.append(threading.current_thread())
        return real(*a, **k)

    monkeypatch.setattr(store, "_git", spy)
    store.updated("projects/a/project.md")  # starts the build
    assert store.wait_dates()
    note(store, "projects/b/project.md", "# B\n\nbir\n")
    threads.clear()
    monkeypatch.setattr(store, "_git", spy)
    store.updated("projects/a/project.md")  # a HEAD behind: a catch-up in the background
    assert store.wait_dates() and threads
    assert threading.current_thread() not in threads and all(t.daemon for t in threads)


def test_a_rewritten_history_rebuilds(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    note(store, "projects/b/project.md", "# B\n\nbir\n")
    assert store.wait_dates()
    git(store, "reset", "-q", "--hard", "HEAD~1")  # the head the map reflects is no longer an ancestor
    calls = counting(store, monkeypatch)
    assert store.wait_dates()
    assert store.updated("projects/a/project.md") != ""
    assert store.updated("projects/b/project.md") == ""  # gone with the reset
    full = [c for c in calls if "log" in c and not any(".." in str(x) for x in c)]
    assert len(full) == 1


def test_a_stale_head_keeps_the_map(store):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    old = git(store, "rev-parse", "HEAD").strip()
    note(store, "projects/b/project.md", "# B\n\nbir\n")
    assert store.wait_dates()
    assert store._catch_up(old) is True  # a caller that read HEAD before the map moved on
    assert store._dates_ok and store._dates_head == git(store, "rev-parse", "HEAD").strip()
    assert store.updated("projects/b/project.md") != ""


def hang_logs(monkeypatch, seen):
    real = store_mod.run_hidden

    def hung(cmd, **kw):
        if "log" in cmd:
            seen.append(kw["timeout"])
            raise subprocess.TimeoutExpired(cmd, kw["timeout"])
        return real(cmd, **kw)

    monkeypatch.setattr(store_mod, "run_hidden", hung)
    return real


def wait_idle(store):
    assert store._dates_idle.wait(10)


def test_a_failed_build_gives_empty_and_retries_later(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    seen = []
    real = hang_logs(monkeypatch, seen)
    assert store.updated("projects/a/project.md") == ""
    wait_idle(store)
    assert seen == [store_mod.DATE_BUILD_TIMEOUT] and not store._dates_ok and not store._dates_building
    assert store.updated("projects/a/project.md") == "" and len(seen) == 1  # not retried at once
    monkeypatch.setattr(store_mod, "run_hidden", real)
    store._dates_retry_at = 0  # the retry delay has passed
    assert store.wait_dates() and store.updated("projects/a/project.md") != ""


def test_a_catch_up_timeout_keeps_the_old_dates(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    assert store.wait_dates()
    day = store.updated("projects/a/project.md")
    note(store, "projects/b/project.md", "# B\n\nbir\n")
    seen = []
    real = hang_logs(monkeypatch, seen)
    assert store.updated("projects/a/project.md") == day
    wait_idle(store)
    assert seen == [store_mod.DATE_GIT_TIMEOUT]
    assert store._dates_ok and store.updated("projects/a/project.md") == day  # kept, not thrown away
    assert store.updated("projects/b/project.md") == ""
    monkeypatch.setattr(store_mod, "run_hidden", real)
    store._dates_retry_at = 0
    assert store.wait_dates() and store.updated("projects/b/project.md") != ""


def test_a_thread_that_cannot_start_or_a_worker_that_raises_does_not_stick(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")

    class NoStart(threading.Thread):
        def start(self):
            raise RuntimeError("can't start new thread")

    monkeypatch.setattr(store_mod.threading, "Thread", NoStart)
    assert store.updated("projects/a/project.md") == ""
    assert not store._dates_building and store._dates_idle.is_set()
    monkeypatch.undo()
    store._dates_retry_at = 0
    monkeypatch.setattr(store, "_log_days", lambda *a, **k: 1 / 0)  # something unexpected inside the worker
    assert store.updated("projects/a/project.md") == ""
    wait_idle(store)
    assert not store._dates_building and store._dates_retry_at > 0
    monkeypatch.undo()
    store._dates_retry_at = 0
    assert store.wait_dates() and store.updated("projects/a/project.md") != ""


def test_updated_never_raises(store, monkeypatch):
    note(store, "projects/a/project.md", "# A\n\nbir\n")
    assert store.wait_dates()
    monkeypatch.setattr(store, "_head", lambda: (_ for _ in ()).throw(ValueError("boom")))
    assert store.updated("projects/a/project.md") == ""
    monkeypatch.setattr(store, "_head", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    assert store.updated("projects/a/project.md") == ""


def test_updated_cost_after_a_commit_with_2000_commits_and_300_notes(store):
    branch = git(store, "symbolic-ref", "--short", "HEAD").strip()
    parent = git(store, "rev-parse", "HEAD").strip()
    stream = []
    for i in range(2000):
        body = f"# n{i % 300}\n\nrevision {i}\n"
        stream.append(f"commit refs/heads/{branch}\ncommitter c <c@x> {1_600_000_000 + i * 60} +0000\n"
                      f"data 3\nc{i % 10}\n" + (f"from {parent}\n" if i == 0 else "")
                      + f"M 644 inline projects/p{i % 300}/project.md\ndata {len(body.encode())}\n{body}\n")
    subprocess.run(["git", "-C", str(store.vault), "fast-import", "--quiet"], input="".join(stream).encode(),
                   check=True)
    git(store, "reset", "-q", "--hard")
    assert store.wait_dates(30)
    note(store, "projects/p0/yeni.md", "# Yeni\n\nbir\n")  # a memory write: HEAD moves
    paths = [f"projects/p{i}/project.md" for i in range(10)]
    t = time.perf_counter()
    days = [store.updated(p) for p in paths]
    ms = (time.perf_counter() - t) * 1000
    print(f"updated() x10 right after a commit, 2000 commits / 300 notes: {ms:.1f} ms")
    assert all(days) and ms < 250


def test_cli_context_waits_for_the_dates(tmp_path, capsys):
    from council import cli
    data = tmp_path / "data"
    Store(data).write("projects/a/project.md", "# A\n\n## Plan\nzürafa tarlası kurulumu\n")
    assert cli.main(["--data", str(data), "context", "zürafa tarlası"]) == 0  # a fresh process: no warm map
    out = capsys.readouterr().out
    head = next(l for l in out.splitlines() if l.startswith("- projects/a/project.md"))
    assert head.endswith(" · " + now_local().strftime("%Y-%m-%d"))


def test_registry_reason_only_appears_in_deliberate_search(store):
    query = "ceviztasi"
    r = Recall(store)
    r.apply("retract", "projects/eski/", query)
    for action in ("withdrawn", "restored"):
        if action == "restored":
            r.apply("restore", "projects/eski/")
        assert any(h["path"] == RECALL for h in store.index.search(query))
        for text in (bootstrap(store, query), relevant(store, query)):
            assert RECALL not in text and query not in text


def test_visible_note_after_more_than_200_withdrawn_sections(store):
    query = "ceviztasi"
    path = "projects/yeni/kitap.md"
    note(store, "projects/eski/kitap.md", "".join(f"# Kayıt {i}\n{query}\n" for i in range(220)))
    note(store, path, f"# Ek not\n{query}" + " başka" * 70)
    r = Recall(store)
    r.apply("retract", "projects/eski/", "kapandı")
    assert store.index.search(query, prefix="projects/yeni/")[0]["path"] == path
    assert [h["path"] for h in store.index.search(query, limit=1, where=r.filter())] == [path]
    assert path in relevant(store, query, min_score=0)
    assert path in bootstrap(store, query)


def test_filtered_ranking_prefers_note_to_log_and_stops_at_limit(store):
    query = "ceviztasi"
    note(store, "log/2026-12.md", "# Günlük\nceviztasi\n")
    note(store, "projects/yeni/not.md", "# Günlük\nceviztasi\n")
    # Ensure the term has a nonzero rounded BM25 score.
    note(store, "projects/yeni/baska.md", "".join(f"# Ek {i}\nbaşka\n" for i in range(5)))
    seen = []

    def visible(path):
        seen.append(path)
        return True

    hits = store.index.search(query, limit=1, where=visible)
    assert seen == ["projects/yeni/not.md"] and hits[0]["path"] == seen[0]
    assert store.index.search(query, where=lambda path: False) == []


def test_first_question_has_room_when_fixed_notes_are_full(store):
    for path in ("core.md", "rules.md", "threads.md"):
        lines = "".join(f"### Dosya {i}\n" + "bilgi " * 44 + "\n" for i in range(40))
        store.write(path, lines, store.read(path).sha)
    note(store, "projects/kilit/plan.md", "# Kilit\nAmetist taşı")
    text = bootstrap(store, "ametist taşı")
    assert "projects/kilit/plan.md" in text and not text.rstrip().endswith("[Relevant notes]")
    assert "[Relevant notes]" not in bootstrap(store, "kuvars kristali")
    assert len(text) <= 9000


def test_start_index_matches_project_and_respects_mute(store):
    l = Learning(store)
    x = l.write_skill("Süreyi ölç", "Çizim yapılırken", STEPS, FROM, project="atlas")["path"]
    y = l.write_skill("Süreyi ölç", "Çizim yapılırken", STEPS, FROM, project="kuzey")["path"]
    text = skills_start(l, query="Atlas projesini gözden geçir")
    assert x in text and y not in text
    for i in range(4):
        l.note_pointed([x], session=str(i))
    assert x not in skills_start(l, query="Atlas projesini gözden geçir")
    assert x in store.list()


def test_explicit_project_query_scopes_automatic_notes_only(store):
    note(store, "projects/atlas/old.md", "# Eski\nYeni sürüm taslağı")
    note(store, "projects/atlas/decisions.md", "# Kurul kararları\nYeni sürüm için kararları derledik.")
    note(store, "projects/other/plan.md", "# Atlas projesinde yeni sürüm\nHangi kararları aldık?")
    note(store, "projects/atlas/closed.md", "# Yeni sürüm kararları\nYeni sürüm için kararları derledik.")
    Recall(store).apply("retract", "projects/atlas/closed.md", "bitti")
    for render in (bootstrap, relevant):
        text = render(store, "Atlas projesinde yeni sürüm için hangi kararları aldık?")
        assert "projects/atlas/decisions.md" in text
        assert "projects/other" not in text and "closed.md" not in text
        assert "projects/other" in render(store, "Atlas ve Other projesinde hangi kararları aldık?")
        assert "projects/other" in render(store, "Yeni sürüm için hangi kararları aldık?")

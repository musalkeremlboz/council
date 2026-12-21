"""The withdrawal registry: a vault note that lists closed topics, read by people and by the server."""
import pytest

from council import recall
from council.recall import RECALL, Entry, Recall, covers, parse
from council.store import StoreError
from tests.conftest import built

REGISTRY = """# Geri çekilenler

Giriş.

## Geri çekilen konular
- `projects/eski/` · 2026-12-20 · Bitti.

## Kalıcı
- `projects/eski/project.md` · 2026-12-20 · kullanıcı istedi

## Geçmiş
- 2026-12-21 · geri çekildi `projects/eski/`: Bitti.
"""


@pytest.fixture
def store(tmp_path, monkeypatch):
    return built(tmp_path / "data", monkeypatch)[1]


def test_parse_reads_three_sections():
    withdrawn, kept, history, problems = parse(REGISTRY)
    assert withdrawn[0] == Entry("projects/eski/", "2026-12-20", "Bitti.")
    assert kept[0].path == "projects/eski/project.md"
    assert history == ["- 2026-12-21 · geri çekildi `projects/eski/`: Bitti."]
    assert problems == []


def test_odd_lines_are_problems_not_errors():
    text = ("## Geri çekilen konular\n"
            "- projects/x/ · 2026-12-20 · a\n"
            "- `../a.md` · 2026-12-20 · b\n"
            "- `core.md` · 2026-12-20 · c\n"
            "- `log/2026-12.md` · 2026-12-20 · c2\n"
            "- `projects/y/` · dün · d\n"
            "-   `projects/z/`  ·  2026-12-20  ·  boşluklu\n"
            "- `projects/ok/` · 2026-12-20 · tamam\n")
    withdrawn, _, _, problems = parse(text)
    assert [e.path for e in withdrawn] == ["projects/z/", "projects/ok/"]
    assert len(problems) == 5


def test_covers_is_exact():
    assert covers("projects/hermes/", "projects/hermes/a.md")
    assert not covers("projects/hermes/", "projects/hermes-2/a.md")
    assert covers("projects/a.md", "projects/a.md")
    assert not covers("projects/a.md", "projects/a.md.bak")


def test_kept_wins(store):
    store.write(RECALL, REGISTRY)
    r = Recall(store)
    assert r.withdrawn("projects/eski/project.md") is None
    assert r.withdrawn("projects/eski/baska.md").path == "projects/eski/"
    assert r.filter()("projects/eski/baska.md") is False
    assert r.filter()("projects/yeni/a.md") is True


def test_never_withdrawable_paths_are_ignored(store):
    store.write(RECALL, "## Geri çekilen konular\n- `projects/` · 2026-12-20 · x\n")
    r = Recall(store)
    assert r.withdrawn("core.md") is None and r.withdrawn(RECALL) is None
    assert r.withdrawn("log/2026-12.md") is None
    assert r.withdrawn("projects/a/b.md") is None
    assert len(r.problems()) == 1 and "projects/" in r.problems()[0]


def test_missing_registry_withdraws_nothing(store):
    r = Recall(store)
    assert r.withdrawn("projects/x/a.md") is None
    assert r.filter()("projects/x/a.md") is True
    assert r.problems() == []


def test_broken_registry_withdraws_nothing(store, monkeypatch):
    store.write(RECALL, REGISTRY)
    monkeypatch.setattr(store, "read", lambda p: (_ for _ in ()).throw(OSError("bad")))
    assert Recall(store).withdrawn("projects/eski/baska.md") is None


def test_apply_retract_restore_roundtrip(store):
    r = Recall(store)
    out = r.apply("retract", "projects/eski/", "Bitti.")
    text = store.read(RECALL).text
    assert out["path"] == RECALL and out["notes"] == 0
    assert "- `projects/eski/` · " in text and "geri çekildi `projects/eski/`: Bitti." in text
    assert "Withdrawn" in out["display"] and "undo" not in out["display"]
    assert "Geri çekildi" in r.apply("retract", "projects/ışık/", "Işık bitti.")["display"]
    store.write("projects/eski/a.md", "# A\n")
    assert r.apply("keep", "projects/eski/a.md", "lazım")["notes"] == 1
    assert r.withdrawn("projects/eski/a.md") is None
    r.apply("unkeep", "projects/eski/a.md")
    assert r.withdrawn("projects/eski/a.md") is not None
    out = r.apply("restore", "projects/eski/")
    text = store.read(RECALL).text
    assert "- `projects/eski/` · " not in text and "geri getirildi `projects/eski/`" in text
    assert r.withdrawn("projects/eski/a.md") is None
    assert recall.parse(text)[3] == []
    for bad in (("retract", "core.md", "x"), ("retract", "projects/x/", ""), ("keep", "projects/x/", ""),
                ("retract", "../a/", "x"), ("explode", "projects/x/", "x")):
        with pytest.raises(StoreError):
            r.apply(*bad)


def test_reopen_if_inside(store):
    r = Recall(store)
    r.apply("retract", "projects/eski/", "Bitti.")
    assert r.reopen_if_inside("projects/eski/n.md", "council_edit") == "projects/eski/"
    assert r.withdrawn("projects/eski/n.md") is None
    assert "yeniden açıldı `projects/eski/`: `projects/eski/n.md` yazıldı" in store.read(RECALL).text
    assert r.reopen_if_inside("projects/eski/n.md", "council_edit") is None
    assert r.reopen_if_inside(RECALL, "x") is None


def test_reopen_never_raises(store, monkeypatch):
    Recall(store).apply("retract", "projects/eski/", "Bitti.")
    monkeypatch.setattr(store, "write", lambda *a, **k: (_ for _ in ()).throw(StoreError("boom")))
    assert Recall(store).reopen_if_inside("projects/eski/n.md", "x") is None


HAND_MADE = """# Geri çekilenler

Benim kendi yazdığım giriş.

## Geri çekilen konular
- projects/bozuk/ · 2026-12-20 · ters tırnak yok
- `projects/eski/` · 2026-12-20 · Bitti.

## Notlarım
Bunlara dokunma.
"""


def test_hand_written_text_survives_apply_and_reopen(store):
    store.write(RECALL, HAND_MADE)
    r = Recall(store)
    r.apply("retract", "projects/yeni/", "Bitti.")
    text = store.read(RECALL).text
    for kept_line in ("Benim kendi yazdığım giriş.", "- projects/bozuk/ · 2026-12-20 · ters tırnak yok",
                      "## Notlarım\nBunlara dokunma."):
        assert kept_line in text
    assert "## Geçmiş" in text  # a missing heading is added when a line needs it
    assert r.withdrawn("projects/yeni/a.md") is not None
    assert r.reopen_if_inside("projects/eski/n.md", "council_edit") == "projects/eski/"
    text = store.read(RECALL).text
    for kept_line in ("Benim kendi yazdığım giriş.", "- projects/bozuk/ · 2026-12-20 · ters tırnak yok",
                      "## Notlarım\nBunlara dokunma.", "- `projects/yeni/` · "):
        assert kept_line in text
    assert "- `projects/eski/` ·" not in text
    assert len(r.problems()) == 1


def test_reopen_removes_every_entry_that_covers_the_path(store):
    r = Recall(store)
    r.apply("retract", "projects/eski/", "Bitti.")
    r.apply("retract", "projects/eski/sub/", "Alt konu bitti.")
    r.apply("retract", "projects/baska/", "Dokunma.")
    assert r.reopen_if_inside("projects/eski/sub/n.md", "council_write") == "projects/eski/"
    assert r.withdrawn("projects/eski/sub/n.md") is None
    assert r.withdrawn("projects/baska/x.md") is not None
    text = store.read(RECALL).text
    assert "yeniden açıldı `projects/eski/`" in text and "yeniden açıldı `projects/eski/sub/`" in text


def test_an_empty_why_leaves_no_trailing_separator(store):
    r = Recall(store)
    r.apply("retract", "projects/eski/", "Bitti.")
    out = r.apply("restore", "projects/eski/", "  ")
    history = [ln for ln in store.read(RECALL).text.splitlines() if "geri getirildi `projects/eski/`" in ln]
    assert len(history) == 1 and history[0].endswith("`projects/eski/`")
    assert "panel" not in history[0]
    assert out["display"] == out["display"].rstrip(" ·:") and "projects/eski/" in out["display"]
    assert out["notice"].startswith("projects/eski/: geri getirildi")


# ---------- fix wave: bad paths, wide targets, unreadable registry ----------
@pytest.mark.parametrize("bad", ["projects/x/a`b.md", "projects/x/a\nb.md", "projects/x/a\tb.md",
                                 "projects/x/\x07.md", "projects/x/a\r.md"])
def test_control_and_backtick_paths_are_refused(store, bad):
    r = Recall(store)
    r.apply("retract", "projects/ok/", "bitti")
    before = store.read(RECALL).text
    for action in ("retract", "keep"):
        with pytest.raises(StoreError):
            r.apply(action, bad, "neden")
    assert store.read(RECALL).text == before


def test_newline_cannot_inject_a_heading(store):
    with pytest.raises(StoreError):
        Recall(store).apply("retract", "projects/x/a.md\n## Kalıcı", "bitti")
    assert not store.exists(RECALL)


@pytest.mark.parametrize("wide", ["projects/", "skills/", "history/", "log/", "skills/retired/",
                                  "history/2026/", "history/a.md"])
def test_whole_roots_cannot_be_withdrawn_or_kept(store, wide):
    r = Recall(store)
    for action in ("retract", "keep"):
        with pytest.raises(StoreError):
            r.apply(action, wide, "neden")
    assert not store.exists(RECALL)


def test_deep_folder_and_single_note_still_work(store):
    r = Recall(store)
    r.apply("retract", "projects/x/", "bitti")
    r.apply("retract", "skills/retired/eski.md", "bitti")
    assert [e.path for e in r.entries()[0]] == ["projects/x/", "skills/retired/eski.md"]


def test_non_utf8_registry_is_nothing_withdrawn_and_logs_once(store, caplog, monkeypatch):
    monkeypatch.setattr(recall, "_warned", False)
    (store.vault / RECALL).write_bytes(b"# Geri \xff\xfe\n## Geri \xe7ekilen konular\n")
    r = Recall(store)
    with caplog.at_level("DEBUG", logger="council.recall"):
        for _ in range(4):
            assert r.entries() == ([], []) and r.withdrawn("projects/x/a.md") is None
            assert "UTF-8" in r.problems()[0]
    assert len(caplog.records) == 1 and caplog.records[0].exc_info is None
    with pytest.raises(StoreError, match="UTF-8"):
        r.apply("retract", "projects/x/", "bitti")
    assert (store.vault / RECALL).read_bytes().startswith(b"# Geri \xff")
    assert r.reopen_if_inside("projects/x/a.md", "t") is None


def test_hand_written_wide_line_can_be_restored_and_unkept(store):
    store.write(RECALL, "# Geri çekilenler\n\n## Geri çekilen konular\n- `projects/` · 2026-12-20 · elle\n\n"
                        "## Kalıcı\n- `skills/` · 2026-12-20 · elle\n\n## Geçmiş\n")
    r = Recall(store)
    assert r.entries() == ([], []) and len(r.problems()) == 2
    r.apply("restore", "projects/")
    r.apply("unkeep", "skills/")
    assert r.problems() == []
    withdrawn, kept = r.entries()
    assert withdrawn == [] and kept == []
    with pytest.raises(StoreError):
        r.apply("retract", "projects/", "yine")


@pytest.mark.parametrize("section,action,index", [("Geri çekilen konular", "restore", 0), ("Kalıcı", "unkeep", 1)])
def test_duplicate_sections_reported_and_all_copies_removed(store, section, action, index):
    row = "- `projects/a/` · 2026-12-20 · ilk"
    other = "- `projects/b/` · 2026-12-20 · başka"
    store.write(RECALL, f"## {section}\n{row}\n## Kendi notum\n{row}\n## {section}\n{other}\n{row}\n")
    r = Recall(store)
    assert f"## {section}" in r.problems() and row in r.problems()
    assert [e.path for e in r.entries()[index]] == ["projects/a/", "projects/b/"]
    r.apply(action, "projects/a/")
    assert [e.path for e in r.entries()[index]] == ["projects/b/"]
    assert store.read(RECALL).text.count(row) == 1
    assert f"## Kendi notum\n{row}" in store.read(RECALL).text


def test_restore_blocked_by_parent_changes_nothing(store):
    r = Recall(store)
    child, parent = "projects/eski/not.md", "projects/eski/"
    for path in (child, parent):
        r.apply("retract", path, "bitti")
    before = store.read(RECALL)
    with pytest.raises(StoreError, match="projects/eski/"):
        r.apply("restore", child)
    assert store.read(RECALL).sha == before.sha
    r.apply("restore", parent)
    assert r.withdrawn(child).path == child
    r.apply("restore", child)
    assert r.withdrawn(child) is None

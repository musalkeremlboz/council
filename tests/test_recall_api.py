"""The council_recall tool, the dates on search and read, and the writes that reopen a closed topic."""
import asyncio
import json

import pytest

from council import cli
from council.recall import Recall
from tests.conftest import approve_scope, built

NOTE = "# Eski iş\n\nTurnike kartı okumazsa kayıt tarihine bakılır.\n"
SK = dict(when="Çalışan bir servisin üstüne yeniden kurulum yapılırken",
          steps="1. Eski işi durdur\n2. Bittiğini doğrula\n3. Yenisini yükle",
          learned_from="Yeniden kurulum hata verdi; bekleyince düzeldi.")


@pytest.fixture
def tools(tmp_path, monkeypatch):
    app, store, mcp = built(tmp_path / "data", monkeypatch)
    store.write("projects/eski/not.md", NOTE)

    from council.workshop import Workshop
    shop = Workshop(store)
    shop.identify("codex", session_id="editor")
    jobs = {}
    for project in ("eski", "yeni"):
        approve_scope(shop, "editor", project)
        jobs[project] = shop.work("start", "editor", project, ".", "Review recall")["job"]

    def call(_tool, **args):
        if _tool in ("council_write", "council_edit", "council_recall", "council_skill"):
            args.setdefault("session_id", "editor")
        if _tool == "council_skill":
            args.setdefault("job", jobs[args.get("project", "eski")])
        result = json.loads(asyncio.run(mcp.call_tool(_tool, args)).content[0].text)
        if _tool == "council_skill" and args.get("basis") == "requested":
            assert result["reason"] == "owner_required"
            shop.decide(result["decision"], "approved")
            return json.loads(asyncio.run(mcp.call_tool(_tool, args)).content[0].text)
        return result

    call.store = store
    return call


def test_recall_tool_retract_restore(tools):
    r = tools("council_recall", path="projects/eski/", action="retract", why="iş bitti")
    assert r["path"] == "geri-cekilenler.md" and r["display"] and "sha" in r
    assert Recall(tools.store).withdrawn("projects/eski/not.md")
    assert "error" in tools("council_recall", path="projects/eski/", action="retract")  # why is required
    r = tools("council_recall", path="projects/eski/", action="restore")
    assert "error" not in r and Recall(tools.store).withdrawn("projects/eski/not.md") is None
    assert "error" in tools("council_recall", path="../x.md", action="retract", why="x")


def test_write_inside_withdrawn_reopens(tools):
    tools("council_recall", path="projects/eski/", action="retract", why="iş bitti")
    sha = tools.store.read("projects/eski/not.md").sha
    r = tools("council_edit", path="projects/eski/not.md", edits=[{"old": "Turnike", "new": "Kapı"}], expected_sha=sha)
    assert r["reopened"] == "projects/eski/" and "sha" in r
    assert Recall(tools.store).withdrawn("projects/eski/not.md") is None


def test_write_outside_does_not_say_reopened(tools):
    r = tools("council_write", path="projects/yeni/not.md", content="# Yeni\n\nmerhaba\n")
    assert "reopened" not in r and "sha" in r


def test_feedback_does_not_reopen(tools):
    r = tools("council_skill", basis="requested", evidence="Kullanıcı istedi.", name="Servisi yeniden kurarken beklet", project="eski", **SK)
    path = r["path"]
    assert path.startswith("projects/eski/")
    tools("council_recall", path="projects/eski/", action="retract", why="iş bitti")
    tools("council_skill_feedback", name=path, outcome="helped")
    assert Recall(tools.store).withdrawn(path) is not None


def test_search_marks_withdrawn(tools):
    tools.store.write("projects/acik.md", "# Açık\n\nTurnike kartı için ayrı bir not.\n")
    tools("council_recall", path="projects/eski/", action="retract", why="iş bitti")
    assert tools.store.wait_dates()
    hits = tools("council_search", query="turnike kartı")["hits"]
    assert hits and all(len(h["updated"]) == 10 for h in hits)
    old = [h for h in hits if h["path"] == "projects/eski/not.md"]
    assert old and old[0]["recalled_from"].endswith(" · iş bitti")
    assert all("recalled_from" not in h for h in hits if h["path"] != "projects/eski/not.md")
    note = tools("council_read", path="projects/eski/not.md")
    assert len(note["updated"]) == 10 and note["recalled_from"].endswith(" · iş bitti")
    assert "recalled_from" not in tools("council_read", path="projects/acik.md")


def test_check_recall_exit_code(tools, capsys):
    assert cli.run_check(tools.store, "recall", []) == 0
    sha = tools.store.read("geri-cekilenler.md").sha if "geri-cekilenler.md" in tools.store.list() else ""
    tools.store.write("geri-cekilenler.md", "## Geri çekilen konular\n\n- `core.md` · 2026-12-01 · olmaz\n", sha)
    assert cli.run_check(tools.store, "recall", []) == 1
    assert "core.md" in capsys.readouterr().out


def test_reopen_failure_does_not_fail_write(tools, monkeypatch):
    def boom(self, path, reason):
        raise RuntimeError("registry broke")
    monkeypatch.setattr(Recall, "reopen_if_inside", boom)
    sha = tools.store.read("projects/eski/not.md").sha
    r = tools("council_edit", path="projects/eski/not.md", edits=[{"old": "Turnike", "new": "Kapı"}], expected_sha=sha)
    assert "sha" in r and "reopened" not in r


def test_skill_tool_passes_kind_and_new_lesson(tools):
    r = tools("council_skill", basis="requested", evidence="Kullanıcı istedi.", name="Beklemeyi unutma", kind="lesson", new_lesson=True, **SK)
    assert "error" not in r and "Kind:** lesson" in tools.store.read(r["path"]).text


def test_search_reads_the_registry_once(tools, monkeypatch):
    for i in range(6):
        tools.store.write(f"projects/eski/n{i}.md", f"# N{i}\n\nTurnike kartı notu {i}.\n")
    tools("council_recall", path="projects/eski/", action="retract", why="iş bitti")
    assert tools.store.wait_dates()
    reads = []
    real = type(tools.store).read
    monkeypatch.setattr(type(tools.store), "read",
                        lambda self, p: (reads.append(p), real(self, p))[1])
    hits = tools("council_search", query="turnike kartı")["hits"]
    assert len(hits) >= 6 and all(len(h["updated"]) == 10 for h in hits)
    assert reads.count("geri-cekilenler.md") == 1
    assert all(h["recalled_from"].endswith(" · iş bitti") for h in hits if h["path"].startswith("projects/eski/"))


def test_recall_conflict_says_try_again(tools, monkeypatch):
    from council.store import Conflict, Store
    real = Store.write

    def write(self, path, *a, **k):
        if path == "geri-cekilenler.md":
            raise Conflict("geri-cekilenler.md changed since you read it (now sha=x); read it again")
        return real(self, path, *a, **k)

    monkeypatch.setattr(Store, "write", write)
    out = tools("council_recall", path="projects/eski/", action="retract", why="iş bitti")
    assert "try again" in out["error"] and "read it again" not in out["error"]


def test_recall_tool_reports_blocking_parent(tools):
    child = "projects/eski/not.md"
    for path in ("projects/eski/", child):
        tools("council_recall", path=path, action="retract", why="kapandı")
    out = tools("council_recall", path=child, action="restore")
    assert "projects/eski/" in out["error"] and "display" not in out
    assert len(Recall(tools.store).entries()[0]) == 2


def test_read_and_search_only_mark_the_recipe_in_a_withdrawn_folder(tools):
    lesson = tools("council_skill", basis="requested", evidence="Kullanıcı istedi.", name="Beklemeyi unutma", project="eski", kind="lesson", **SK)["path"]
    recipe = tools("council_skill", basis="requested", evidence="Kullanıcı istedi.", name="Servisi kur", project="eski", kind="recipe", **SK)["path"]
    tools("council_recall", path="projects/eski/", action="retract", why="kapandı")
    assert "recalled_from" not in tools("council_read", path=lesson)
    assert "recalled_from" in tools("council_read", path=recipe)
    hits = tools("council_search", query="bekleyince")["hits"]
    marked = {h["path"]: "recalled_from" in h for h in hits}
    assert not marked[lesson] and marked[recipe]


def test_check_recall_reports_unreadable_registry(tools, capsys):
    (tools.store.vault / "geri-cekilenler.md").write_bytes(b"\xff")
    assert cli.run_check(tools.store, "recall", []) == 1
    assert "UTF-8" in capsys.readouterr().out

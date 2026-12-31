import json
import os
import stat
import time

import pytest

from conftest import built
from council import notion
from council.items import Items
from council.mirror import docs, patches, to_notion
from council.store import Store
from fake_notion import Notion, error

SECRET = "ntn_" + "a1B2" * 10


@pytest.fixture
def world(tmp_path):
    return World(tmp_path / "data")


class World:
    """A memory, a Notion and the settings between them."""

    def __init__(self, data, lang="en", **config):
        self.store, self.n = Store(data), Notion()
        self.files = notion.Files(self.store.data)
        self.files.write(self.files.token_file, SECRET)
        self.files.save_config({"on": True, "show": "personal", "lists": list(notion.ORDER), "lang": lang,
                                "page": self.n.root, **config})
        self.items = Items(self.store, lang)
        self.worker = notion.Worker(self.store, client=self.n.client)

    def round(self, ok=True):
        at = len(self.n.log)
        self.worker.step()
        if ok:
            assert not self.state.get("error"), self.state
            assert not self.state.get("problems"), self.state["problems"]
        return self.n.wrote(at)

    @property
    def state(self):
        return self.files.state()

    def task(self, title):
        return next(r for r in self.items.all("task") if r["title"] == title)


# ---------- off, and first round ----------

def test_nothing_happens_until_it_is_started(tmp_path):
    w = World(tmp_path / "d", on=False)
    assert w.worker.step() == notion.IDLE
    assert w.n.log == [] and notion.start_lines(w.store) == "" and notion.kinds_on(w.store.data) == []


def test_first_round_makes_the_lists_and_the_second_writes_nothing(world):
    world.items.add("task", "Book the dentist", {"due": "2026-12-30", "area": "Health", "waiting": True})
    world.store.write("projects/garden/project.md", "# Garden\n\nTomatoes in May.\n")
    world.round()
    assert {d["title"] for d in world.n.databases.values()} == {notion.LABELS["en"][x] for x in notion.ORDER}
    row = world.n.row("Tasks", "Book the dentist")
    assert world.n.value(row, "Status") == "To do" and world.n.value(row, "Due") == "2026-12-30"
    assert world.n.value(row, "Waiting for me") is True
    note = world.n.row("Notes", "Garden")
    assert note["markdown"] == "Tomatoes in May." and note["is_locked"] is True
    assert world.n.value(note, "Project") == "garden"
    assert world.round() == []


def test_memory_only_leaves_the_personal_part_out(tmp_path):
    w = World(tmp_path / "d", lists=["notes", "skills", "rules"], show="memory")
    w.store.write("personal/plans/run.md", "# Run\n\n5 km\n")
    w.round()
    assert {d["title"] for d in w.n.databases.values()} == {"Notes", "Skills", "Rules"}
    assert not [p for p in w.n.rows("Notes") if "Run" in w.n.value(p, "title")]
    assert notion.kinds_on(w.store.data) == [] and "council_item" not in notion.start_lines(w.store)


def test_turkish_labels(tmp_path):
    w = World(tmp_path / "d", lang="tr")
    w.items.add("task", "Dişçi", {"status": "doing"})
    w.round()
    assert w.n.value(w.n.row("Görevler", "Dişçi"), "Durum") == "Yapılıyor"
    assert w.round() == []


# ---------- both ways ----------

def test_the_user_finishes_a_task_in_notion(world):
    world.items.add("task", "Pay rent", {})
    world.round()
    world.n.type(world.n.row("Tasks", "Pay rent"), Status="Done")
    assert world.round() == []
    assert world.task("Pay rent")["status"] == "done"
    assert 'task "Pay rent": status=Done' in notion.start_lines(world.store)


def test_an_agent_changes_a_task(world):
    key = world.items.add("task", "Pay rent", {"note": "x", "due": "2026-12-30"})["id"]
    world.round()
    world.items.update("task", key, "", {"status": "doing", "note": None})
    wrote = world.round()
    assert len(wrote) == 1 and len(wrote[0][2]["properties"]) == 2  # only what changed
    row = world.n.row("Tasks", "Pay rent")
    assert world.n.value(row, "Status") == "Doing" and world.n.value(row, "Notes") == ""
    assert world.round() == []


def test_both_sides_change_the_same_task(world):
    key = world.items.add("task", "Trip", {"due": "2026-12-30", "next": "a"})["id"]
    world.round()
    world.items.update("task", key, "", {"due": "2027-01-01", "next": "agent", "area": "Travel"})
    world.n.type(world.n.row("Tasks", "Trip"), Due="2027-02-02", Next_step="user", Notes="mine")
    world.round()
    task, row = world.task("Trip"), world.n.row("Tasks", "Trip")
    assert (task["due"], task["next"], task["area"], task["note"]) == ("2027-02-02", "agent", "Travel", "mine")
    assert world.n.value(row, "Next step") == "agent" and world.n.value(row, "Area") == "Travel"
    assert world.n.value(row, "Due") == "2027-02-02"
    assert world.round() == []


def test_the_user_adds_rows(world):
    world.round()
    world.n.new_row("Health", Name="Weight", Value=81.5, Unit="kg", Date="2026-12-25")
    empty = world.n.new_row("Tasks")
    world.round()
    record, = world.items.all("health")
    assert (record["title"], record["value"], record["unit"], record["date"]) == ("Weight", 81.5, "kg", "2026-12-25")
    assert world.items.all("task") == []  # a row just opened, still blank
    world.n.type(empty, Name="Call mum")
    world.round()
    assert world.task("Call mum") and world.round() == []


def test_a_duplicated_row_becomes_its_own_record(world):
    world.items.add("money", "Rent", {"amount": 100, "flow": "expense"})
    world.round()
    row = world.n.row("Money", "Rent")
    twin = world.n.new_row("Money")
    twin["properties"] = json.loads(json.dumps(row["properties"]))
    world.round()
    assert len(world.items.all("money")) == 2
    assert world.n.value(row, "COUNCIL ID") != world.n.value(twin, "COUNCIL ID")
    assert world.round() == []


def test_a_row_the_user_trashed_is_not_written_again_and_may_come_back(world):
    world.items.add("task", "Old", {})
    world.items.add("task", "Tidy", {"status": "done"})
    world.round()
    row = world.n.row("Tasks", "Old")
    row["in_trash"] = world.n.row("Tasks", "Tidy")["in_trash"] = True
    assert world.round() == []
    assert world.task("Old")["removed"] and world.task("Old")["status"] == "cancelled"
    assert world.task("Tidy")["status"] == "done"
    assert world.round() == [] and world.items.list("task")["items"] == []
    row["in_trash"] = False
    world.round()
    assert not world.task("Old").get("removed") and world.task("Old")["status"] == "todo"


def test_a_new_page_not_listed_yet_is_not_taken_for_a_removed_one(world):
    world.items.add("task", "New", {})
    world.round()
    row = world.n.row("Tasks", "New")
    parent, row["parent"] = row["parent"], {"type": "workspace"}  # the list lags behind; the page itself is there
    assert world.round() == []
    row["parent"] = parent
    assert not world.task("New").get("removed") and world.round() == []


def test_losing_access_removes_nothing(world):
    world.items.add("task", "Keep", {})
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.round()
    world.n.closed = True
    world.round(ok=False)
    assert world.state["error"]
    assert not world.task("Keep").get("removed")
    world.n.closed = False
    assert world.round() == []


# ---------- an answer that never came ----------

@pytest.mark.parametrize("what", ["pages", "databases"])
def test_a_lost_answer_makes_no_second_page(world, what):
    world.items.add("task", "Once", {})
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    lose = [True] * 6

    def fault(method, path, body):
        if method == "POST" and path == f"/v1/{what}" and lose:
            lose.pop()
            return "lost"

    world.n.faults.append(fault)
    for _ in range(10):
        world.round(ok=False)
    assert not lose
    assert world.round() == []
    assert len(world.n.databases) == len(notion.ORDER) and len(world.n.rows("Tasks")) == 1 and len(world.items.all("task")) == 1
    assert len([p for p in world.n.rows("Notes") if world.n.value(p, "title") == "A"]) == 1
    assert len([p for p in world.n.pages.values() if p["parent"].get("page_id") == world.n.root]) == 2


def test_a_lost_record_of_the_pages_is_rebuilt_without_doubles(world):
    world.items.add("task", "Once", {"due": "2026-12-30"})
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.round()
    world.n.type(world.n.row("Tasks", "Once"), Due="2027-01-01")
    before = len(world.n.pages)
    world.files.state_file.unlink()
    world.round()
    assert len(world.n.pages) == before and len(world.n.databases) == len(notion.ORDER)
    assert world.task("Once")["due"] == "2027-01-01"
    assert world.round() == []


def test_a_damaged_record_stops_instead_of_writing_everything_again(world):
    world.round()
    world.files.state_file.write_text("{oops")
    at = len(world.n.log)
    world.worker.step()
    assert world.n.log[at:] == [] and world.files.state_file.read_text() == "{oops"


# ---------- the user arranges the page ----------

def test_renamed_columns_and_options_keep_working(world):
    key = world.items.add("task", "T", {"status": "todo"})["id"]
    world.round()
    world.n.rename_column("Tasks", "Status", "Where is it")
    world.n.rename_option("Tasks", "Where is it", "Doing", "On my desk")
    world.items.update("task", key, "", {"status": "doing"})
    world.round()
    row = world.n.row("Tasks", "T")
    assert world.n.value(row, "Where is it") == "On my desk" and world.task("T")["status"] == "doing"
    world.n.rename_option("Tasks", "Where is it", "Done", "Finished!")
    world.n.type(row, Where_is_it="Finished!")
    world.round()
    assert world.task("T")["status"] == "done" and world.round() == []


def test_a_dropped_column_empties_nothing(world):
    world.items.add("task", "T", {"note": "keep me", "area": "Home"})
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.round()
    world.n.drop_column("Tasks", "Notes")
    world.n.drop_column("Notes", "Project")
    world.store.write("projects/a/more.md", "# More\n\nx\n")
    world.round(ok=False)
    world.round(ok=False)
    world.round()
    assert world.task("T")["note"] == "keep me"
    assert world.n.row("Notes", "More")
    world.n.type(world.n.row("Tasks", "T"), Area="Work")
    world.round()
    assert world.task("T")["area"] == "Work" and world.round() == []


def test_an_option_the_user_invents(world):
    world.items.add("task", "T", {})
    world.round()
    world.n.type(world.n.row("Tasks", "T"), Status="Someday")
    world.round()
    assert world.task("T")["status"] == "Someday" and world.round() == []
    assert world.items.list("task")["items"]


def test_one_record_notion_refuses_does_not_hold_up_the_rest(world):
    world.items.add("task", "Bad", {})
    world.items.add("task", "Good", {})
    world.n.faults.append(lambda m, p, b: error(400, "validation_error")
                          if m == "POST" and p == "/v1/pages" and '"Bad"' in json.dumps(b) else None)
    world.round(ok=False)
    assert world.n.row("Tasks", "Good") and any("Bad" in p for p in world.state["problems"])


# ---------- one way ----------

def test_a_plan_appears_and_changes_in_place(world):
    lines = "\n".join(f"- Day {i}: run {i} km" for i in range(1, 15))
    note = world.store.write("personal/plans/spring.md", f"# Spring training\n\n- Area: Sport\n\n{lines}\n")
    world.round()
    row = world.n.row("Plans", "Spring training")
    assert world.n.value(row, "Area") == "Sport" and "- Day 7: run 7 km" in row["markdown"] and row["is_locked"]
    world.store.edit("personal/plans/spring.md", [{"old": "run 7 km", "new": "rest"}], note.sha)
    wrote = world.round()
    assert [b["type"] for m, p, b in wrote if p.endswith("/markdown")] == ["update_content"]
    assert "- Day 7: rest" in row["markdown"] and len(world.n.rows("Plans")) == 1
    assert not [p for p in world.n.rows("Notes") if world.n.value(p, "title") == "Spring training"]
    assert world.round() == []


def test_a_passage_notion_wrote_differently_is_written_whole(world):
    note = world.store.write("projects/a/project.md", "# A\n\none\n\n**two** x\n\nthree\n\nfour\n")
    world.round()
    row = world.n.row("Notes", "A")
    world.store.edit("projects/a/project.md", [{"old": "**two** x", "new": "2"}, {"old": "four", "new": "4"}], note.sha)
    world.round()
    assert row["markdown"] == "one\n\n2\n\nthree\n\n4"


def test_a_note_that_goes_is_marked_and_one_that_moves_is_followed(world):
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.store.write("projects/a/old.md", "# B\n\ny\n")
    world.round()
    page = world.n.row("Notes", "B")["id"]
    world.store.move("projects/a/old.md", "projects/b/new.md")
    world.store.remove("projects/a/project.md")
    world.round()
    assert world.n.row("Notes", "B")["id"] == page and world.n.value(world.n.row("Notes", "B"), "Project") == "b"
    assert world.n.value(world.n.row("Notes", "A"), "State") == "Removed"
    assert world.round() == []
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.round()
    assert world.n.value(world.n.row("Notes", "A"), "State") == "Current" and world.round() == []


def test_rules_are_rows_with_their_day(world):
    world.store.write("projects/a/rules.md", "# Rules\n\n- 2026-12-01 19:30: Short: and clear\n- " + "long words " * 30 + "\n")
    world.round()
    row = world.n.row("Rules", "Short: and clear")
    assert world.n.value(row, "Date") == "2026-12-01" and world.n.value(row, "Project") == "a"
    assert any(world.n.value(p, "Full text").startswith("long words") for p in world.n.rows("Rules"))
    assert world.round() == []


def test_what_stays_out(world):
    for path in ("log/2026-12.md", "history/2026-12.md", "sessions/2026-11.md", "projects/p/a.md"):
        world.store.write(path, "# Out\n\nx\n") if not world.store.exists(path) else None
    world.store.write("projects/k/leak.md", f"# Leak\n\npassword: hunter2hunter2\n{SECRET}\n")
    world.files.save_config({**world.files.config(), "exclude": ["projects/p/"]})
    world.round()
    titles = {world.n.value(p, "title") for p in world.n.rows("Notes")}
    assert "Out" not in titles and "Leak" not in titles and world.state["held"] == ["projects/k/leak.md"]
    assert "hunter2" not in json.dumps(world.n.log)


def test_a_password_typed_in_notion_is_not_taken_over(world):
    world.round()
    world.n.new_row("Tasks", Name="wifi", Notes="password: hunter2hunter2")
    world.round(ok=False)
    assert "hunter2" not in "".join(world.store.read(p).text for p in world.store.list())
    assert any("password" in p for p in world.state["problems"])


def test_a_large_first_copy_goes_in_rounds(world, monkeypatch):
    monkeypatch.setattr(notion, "WRITES_MAX", 5)
    for i in range(12):
        world.store.write(f"projects/a/n{i}.md", f"# N{i}\n\nx{i}\n")
    assert world.worker.step() == notion.IDLE and world.state["waiting"] > 0
    for _ in range(5):
        world.worker.step()
    assert not world.state["waiting"] and len(world.n.rows("Notes")) >= 12 and world.round() == []


def test_an_unreadable_memory_marks_nothing_as_removed(world, monkeypatch):
    world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.round()
    monkeypatch.setattr(world.store, "list", lambda prefix="": [])
    monkeypatch.setattr(world.store, "skill_paths", lambda: [])
    world.round(ok=False)
    assert world.n.value(world.n.row("Notes", "A"), "State") == "Current" and world.state["error"]


# ---------- failures ----------

def test_a_failure_is_remembered_and_said_only_when_it_lasts(world):
    world.round()
    world.n.faults.append(lambda m, p, b: error(401, "unauthorized"))
    first, second = world.worker.step(), world.worker.step()
    assert first == notion.EVERY and second == 2 * notion.EVERY
    assert "key" in world.state["error"] and "maintenance" not in notion.start_lines(world.store)
    state = world.state
    state["since"] = time.time() - 7200
    world.files.save_state(state)
    assert "Notion has not been updated since" in notion.start_lines(world.store)
    world.n.faults.clear()
    world.round()
    assert "maintenance" not in notion.start_lines(world.store)


def test_an_error_of_ours_never_leaves_the_loop(world, monkeypatch):
    monkeypatch.setattr(notion.Sync, "run", lambda self: 1 / 0)
    assert world.worker.step() == notion.EVERY and "ZeroDivisionError" in world.state["error"]


@pytest.mark.skipif(os.name == "nt", reason="file modes")
def test_the_key_is_readable_by_its_owner_only(world):
    world.round()
    for f in (world.files.token_file, world.files.state_file, world.files.config_file):
        assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert SECRET not in world.files.state_file.read_text() + world.files.config_file.read_text()


# ---------- text ----------

def test_text_keeps_its_meaning_in_notion():
    assert to_notion("a < b costs $5 or $6 `<x> $y`") == "a \\< b costs \\$5 or \\$6 `<x> $y`"
    assert to_notion("##### Deep\nsee [[projects/a.md]]") == "#### Deep\nsee `projects/a.md`"
    assert to_notion("```\n<b> $\n\n\n[[x]]\n```") == "```\n<b> $\n\n\n[[x]]\n```"
    assert to_notion("```\nopen").endswith("```")
    assert "(The rest of this note is in COUNCIL.)" in to_notion("- x\n" * 5000)


def test_patches_prove_themselves():
    old = "\n".join(f"line {i}" for i in range(40))
    new = old.replace("line 7\n", "").replace("line 20\n", "line 20\nadded\n").replace("line 39", "end")
    steps = patches(old, new)
    text = old
    for s in steps:
        assert text.count(s["old_str"]) == 1
        text = text.replace(s["old_str"], s["new_str"])
    assert text == new and len(steps) == 3
    assert patches("one\ntwo", "entirely\nother") is None and patches("", "x") is None


def test_docs_reads_a_vault_without_writing(tmp_path):
    store = Store(tmp_path / "d")
    head = store._head()
    docs(store, notion.ORDER)
    assert store._head() == head and not (store.data / "notion").exists()


@pytest.mark.parametrize("text, want", [
    ("https://app.notion.com/p/cafe-0123456789abcdef0123456789abcdef?pvs=4", "01234567-89ab-cdef-0123-456789abcdef"),
    ("01234567-89ab-cdef-0123-456789abcdef", "01234567-89ab-cdef-0123-456789abcdef"),
    ("https://example.com", ""),
])
def test_page_id(text, want):
    assert notion.page_id(text) == want


# ---------- in the service ----------

def test_the_tool_is_there_only_for_those_who_keep_lists(tmp_path, monkeypatch):
    import anyio

    app, store, mcp = built(tmp_path / "data", monkeypatch)

    def names():
        return {t.name for t in anyio.run(mcp.list_tools)}

    assert "council_item" not in names()
    files = notion.Files(store.data)
    files.save_config({"on": True, "lists": ["tasks"], "lang": "en", "page": "x"})
    app, store, mcp = built(tmp_path / "data", monkeypatch)
    assert "council_item" in names()

    def call(**kw):
        return json.loads(anyio.run(mcp.call_tool, "council_item", kw).content[0].text)

    made = call(action="add", title="Dentist", fields={"due": "2026-12-30"})
    assert call(action="list")["items"][0]["id"] == made["id"]
    assert "already open" in call(action="add", title="dentist")["error"]
    assert "not kept" in call(action="add", kind="health", title="Weight")["error"]
    assert "one of" in call(action="update", id=made["id"], fields={"status": "later"})["error"]
    assert call(action="update", id=made["id"], fields={"status": "done"})["status"] == "done"
    refused = json.loads(anyio.run(mcp.call_tool, "council_write", {
        "path": "personal/tasks.md", "content": "x", "expected_sha": store.read("personal/tasks.md").sha}).content[0].text)
    assert "council_item" in refused["error"]


def test_session_start_is_unchanged_when_it_is_off(tmp_path):
    from council.context import bootstrap

    store = Store(tmp_path / "d")
    before = bootstrap(store)
    assert "Notion" not in before
    files = notion.Files(store.data)
    files.save_config({"on": True, "lists": ["tasks", "plans"], "lang": "en", "page": "x"})
    after = bootstrap(store)
    assert "council_item" in after and "personal/plans/" in after and len(after) <= 9000


def test_the_service_runs_the_rounds(tmp_path, monkeypatch):
    from starlette.testclient import TestClient

    w = World(tmp_path / "data", lists=["tasks"])
    w.items.add("task", "From the service", {})
    monkeypatch.setattr(notion.Worker.__init__, "__defaults__", (None, w.n.client))
    app, store, _ = built(tmp_path / "data", monkeypatch)
    with TestClient(app, base_url="http://127.0.0.1:8765"):
        end = time.time() + 20
        while time.time() < end and not (w.n.databases and w.n.rows("Tasks")):
            time.sleep(0.05)
    assert w.n.row("Tasks", "From the service")


# ---------- found by review ----------

def test_a_trashed_list_or_page_removes_no_record(world):
    for i in range(3):
        world.items.add("task", f"T{i}", {})
    world.round()
    db = next(d for d in world.n.databases.values() if d["title"] == "Tasks")
    for holder in (db, world.n.pages[db["page"]], world.n.pages[world.n.root]):
        holder["in_trash"] = True
        for row in (rows := world.n.rows("Tasks")):
            row["in_trash"] = True
        world.round(ok=False)
        assert [r["status"] for r in world.items.all("task")] == ["todo"] * 3
        assert not any(r.get("removed") for r in world.items.all("task")) and "trash" in json.dumps(world.state)
        holder["in_trash"] = False
        for row in rows:
            row["in_trash"] = False
        world.round()
    assert world.round() == []


def test_a_note_kept_by_hand_is_left_as_it_is(world):
    text = "# My health\n\n## Allergies\n\n- penicillin\n\n## Surgeries\n\n- 2019 knee\n"
    world.store.write("personal/health.md", text)
    world.round()
    assert world.store.read("personal/health.md").text == text
    world.items.add("health", "Weight", {"value": 80})
    after = world.store.read("personal/health.md").text
    assert after.index("## Allergies") < after.index("penicillin") < after.index("## Surgeries") < after.index("2019 knee")
    world.items.add("health", "Weight", {"value": 81})
    assert world.store.read("personal/health.md").text.count("## Allergies") == 1


def test_a_change_after_a_lost_answer_is_kept(world):
    world.round()
    key = world.items.add("task", "T", {"note": "v1"})["id"]
    lose = [True]
    world.n.faults.append(lambda m, p, b: "lost" if m == "POST" and p == "/v1/pages" and lose and lose.pop() else None)
    world.round(ok=False)
    world.items.update("task", key, "", {"note": "v2"})
    world.round()
    assert world.task("T")["note"] == "v2" and world.n.value(world.n.row("Tasks", "T"), "Notes") == "v2"
    assert world.round() == [] and len(world.n.rows("Tasks")) == 1


def test_a_copied_page_the_user_trashed_stays_there(world):
    note = world.store.write("projects/a/project.md", "# A\n\nx\n")
    world.store.write("projects/a/b.md", "# B\n\nx\n")
    world.round()
    world.n.row("Notes", "A")["in_trash"] = world.n.row("Notes", "B")["in_trash"] = True
    world.store.edit("projects/a/project.md", [{"old": "x", "new": "y"}], note.sha)
    world.store.remove("projects/a/b.md")
    world.round()
    assert world.round() == [] and not [p for p in world.n.rows("Notes") if world.n.value(p, "title") in "AB"]


def test_another_page_starts_afresh(world):
    world.items.add("task", "T", {})
    world.round()
    other = world.n._page({"type": "workspace"}, {"title": world.n._title("Second")})["id"]
    world.files.save_config({**world.files.config(), "page": other})
    world.round()
    assert len(world.n.databases) == 2 * len(notion.ORDER) and world.round() == []
    assert len(world.items.all("task")) == 1


def test_a_time_and_a_line_break_word_survive(world):
    world.items.add("task", "T", {"note": "write <br> here\nand there"})
    world.round()
    world.n.type(world.n.row("Tasks", "T"), Due="2026-12-30T14:30:00.000+03:00")
    world.round()
    assert world.task("T")["note"] == "write <br> here\nand there"
    assert world.task("T")["due"] == "2026-12-30T14:30:00.000+03:00" and world.round() == []


# ---------- habits, and a reading without a name ----------

def on_day(monkeypatch, day):
    import datetime as dt
    when = dt.datetime.fromisoformat(f"{day}T09:00:00+03:00")
    monkeypatch.setattr("council.notion.now_local", lambda: when)
    monkeypatch.setattr("council.items.now_local", lambda: when)


def test_a_habit_is_ticked_in_notion_and_opens_again_in_the_morning(world, monkeypatch):
    on_day(monkeypatch, "2026-12-24")
    world.round()
    row = world.n.new_row("Habits", Name="Run", Today=True)
    world.round()
    assert world.n.value(row, "Streak") == 1 and world.n.value(row, "This week") == "· · · # · · ·"
    assert world.round() == []
    on_day(monkeypatch, "2026-12-25")
    world.round()
    assert world.n.value(row, "Today") is False and world.n.value(row, "Streak") == 1
    assert world.round() == []
    world.n.type(row, Today=True, Streak=99)  # the count is not the user's to fill in
    world.round()
    assert world.n.value(row, "Streak") == 2 and world.items.all("habit")[0]["days"] == "2026-12-24 2026-12-25"
    world.n.type(row, Today=False)
    world.round()
    assert world.n.value(row, "Streak") == 1 and world.round() == []


def test_a_tick_read_after_midnight_counts_for_the_day_it_was_made(world, monkeypatch):
    on_day(monkeypatch, "2026-12-24")
    world.items.add("habit", "Run", {})
    world.round()
    row = world.n.row("Habits", "Run")
    world.n.type(row, Today=True)
    row["last_edited_time"] = "2026-12-24T20:30:00.000Z"
    on_day(monkeypatch, "2026-12-25")
    world.round()
    assert world.items.all("habit")[0]["days"] == "2026-12-24" and world.n.value(row, "Today") is False
    assert world.round() == []


def test_a_type_and_a_value_are_enough_for_a_reading(world):
    world.round()
    row = world.n.new_row("Health", Type="Sleep")
    world.round()
    assert world.items.all("health") == []  # still being written
    world.n.type(row, Value=7.5)
    world.round()
    record, = world.items.all("health")
    assert record["title"] == "Sleep" and record["value"] == 7.5 and record["date"]
    assert world.n.value(row, "title") == "Sleep" and world.n.value(row, "Date") == record["date"]
    assert world.round() == []


def test_a_number_typed_as_the_name_is_the_value(world):
    world.round()
    row = world.n.new_row("Health", Type="Sleep", Name="7")
    world.round()
    record, = world.items.all("health")
    assert (record["title"], record["value"]) == ("Sleep", 7) and world.n.value(row, "title") == "Sleep"
    assert world.n.value(row, "Value") == 7 and world.n.value(row, "Date") == record["date"]
    world.n.type(row, Name="7,5")
    world.round()
    assert world.items.all("health")[0]["value"] == 7.5 and world.n.value(row, "title") == "Sleep"
    assert world.n.value(row, "Value") == 7.5 and world.round() == []
    world.n.new_row("Health", Name="10")  # no type: the name stays as it was written
    world.round()
    assert world.items.all("health")[-1]["title"] == "10" or world.items.all("health")[0]["title"] == "10"


# ---------- money and training in detail ----------

def test_a_spending_typed_in_notion_reaches_the_account_the_budget_and_the_totals(world, monkeypatch):
    on_day(monkeypatch, "2026-12-25")
    world.items.add("account", "Bank", {"balance": 1000, "checked": "2026-12-24"})
    world.items.add("budget", "Food", {"limit": 500})
    world.round()
    row = world.n.new_row("Money", Name="Market", Amount=120, Category="Food", Account="Bank")
    world.round()
    assert world.n.value(row, "Kind") == "Expense" and world.n.value(row, "Date") == "2026-12-25"
    assert world.n.value(world.n.row("Accounts", "Bank"), "Now") == 880
    food = world.n.row("Budgets", "Food")
    assert world.n.value(food, "Left") == 380 and world.n.value(food, "Used") == "##-------- 24%"
    assert world.n.value(world.n.row("Totals", "Spending"), "Amount") == 120
    assert world.round() == []
    world.n.type(food, Spent=1)  # not the user's to fill in
    world.n.type(world.n.row("Accounts", "Bank"), Balance=500)
    world.n.new_row("Totals", Name="Mine")
    world.round()
    bank = world.n.row("Accounts", "Bank")
    assert world.n.value(food, "Spent") == 120 and world.n.value(bank, "Now") == 500
    assert world.n.value(bank, "Checked on") == "2026-12-25"
    assert len(world.items.all("total")) == 7 and world.round() == []


def test_a_total_the_user_put_away_stays_away(world):
    world.round()
    world.n.row("Totals", "Net")["in_trash"] = True
    world.round()
    assert world.round() == [] and len(world.n.rows("Totals")) == 6


def test_the_routine_is_ticked_in_notion(world, monkeypatch):
    on_day(monkeypatch, "2027-02-05")
    world.items.add("workout", "Strength", {"day": "fri", "program": "A"})
    world.round()
    row = world.n.row("Workouts", "Strength")
    assert world.n.value(row, "Day") == "Friday"
    world.n.type(row, Done=True)
    world.round()
    assert world.n.value(row, "Done") is False and len(world.n.rows("Workouts")) == 2
    log = next(r for r in world.n.rows("Workouts") if r is not row)
    assert world.n.value(log, "Date") == "2027-02-05" and world.n.value(log, "Done") is True and world.round() == []


def test_a_list_made_before_a_column_existed_gets_it_once(world, monkeypatch):
    old = {k: v for k, v in notion.COLUMNS["money"].items() if k not in ("account", "to")}
    monkeypatch.setitem(notion.COLUMNS, "money", old)
    world.items.add("money", "Rent", {"amount": 5, "account": "Bank"})
    world.round()
    monkeypatch.setitem(notion.COLUMNS, "money", {**old, "account": "select", "to": "select"})
    world.round()
    assert world.n.value(world.n.row("Money", "Rent"), "Account") == "Bank" and world.round() == []
    world.n.drop_column("Money", "To account")
    world.items.add("money", "Card", {"amount": 5, "to": "Card"})
    world.round(ok=False)
    world.round()
    assert "To account" not in world.n.source("Money")["properties"] and world.round() == []

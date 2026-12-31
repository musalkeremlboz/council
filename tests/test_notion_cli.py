import pytest

from council import notion, notion_cli
from council.cli import main
from council.store import Store
from fake_notion import Notion


@pytest.fixture
def run(tmp_path, monkeypatch):
    import argparse

    data, n, said = tmp_path / "data", Notion(), []
    Store(data)

    def go(*argv, key="ntn_x"):
        ap = argparse.ArgumentParser()
        notion_cli.add_parser(ap.add_subparsers(dest="cmd"))
        said.clear()
        code = notion_cli.run(ap.parse_args(["notion", *argv]), data, n.client, said.append, lambda _: key)
        return code, "\n".join(said)

    go.n, go.data, go.files = n, data, notion.Files(data)
    return go


def test_the_whole_way(run):
    code, text = run("setup", "--show", "personal", "--without", "health", "--lang", "tr")
    assert code == 0 and "Nothing has been written" in text and "ntn_x" not in text
    assert run.n.wrote() == [] and run.files.config()["on"] is False
    assert run.files.config()["lists"] == [x for x in notion.ORDER if x != "health"]
    assert run("start")[0] == 0 and notion.kinds_on(run.data) == [k for k in notion.KIND.values() if k != "health"]
    notion.Worker(Store(run.data), client=run.n.client).step()
    code, text = run("status")
    assert code == 0 and "Notlar" in text and "on" in text
    code, text = run("setup", "--without", "health", "--without", "money")  # changing one's mind keeps the pages
    assert code == 0 and run.files.config()["on"] is True and notion.kinds_on(run.data) == [k for k in notion.KIND.values() if k not in ("health", "money")]
    assert run("stop")[0] == 0 and notion.kinds_on(run.data) == [] and run.n.databases


def test_no_means_no(run):
    assert run("no")[0] == 0
    assert "not wanted" in run("status")[1] and run.n.log == []


def test_a_page_with_something_on_it_is_refused(run):
    run.n._page({"page_id": run.n.root}, {"title": run.n._title("My diary")})
    code, text = run("setup", "--show", "memory", "--page", run.n.root)
    assert code == 2 and "not empty" in text and not run.files.config()


def test_no_page_or_too_many(run):
    run.n._page({"type": "workspace"}, {"title": run.n._title("Other")})
    code, text = run("setup", "--show", "memory")
    assert code == 2 and "Other" in text and "--page" in text
    run.n.pages.clear()
    code, text = run("setup", "--show", "memory")
    assert code == 2 and "empty page" in text


def test_preview_names_what_is_held_back(run):
    store = Store(run.data)
    store.write("projects/a/leak.md", "# L\n\npassword: hunter2hunter2\n")
    run("setup", "--show", "memory")
    code, text = run("preview")
    assert code == 0 and "projects/a/leak.md" in text and "hunter2" not in text


def test_from_the_real_command_line(tmp_path, capsys):
    data = tmp_path / "data"
    assert main(["--data", str(data), "notion", "status"]) == 2  # no memory there
    Store(data)
    assert main(["--data", str(data), "notion", "status"]) == 0 and "not set up" in capsys.readouterr().out
    assert main(["--data", str(data), "notion", "setup"]) == 2


def test_what_was_left_out_stays_out(run):
    store = Store(run.data)
    for path in ("projects/Work/a.md", "projects/workshop/b.md", "projects/other/c.md"):
        store.write(path, "# X\n\nx\n")
    run("setup", "--show", "personal", "--without", "health", "--exclude", "/projects/work")
    run("setup", "--exclude", "projects/other/")
    config = run.files.config()
    assert "health" not in config["lists"] and config["exclude"] == ["projects/work/", "projects/other/"]
    text = run("preview")[1]
    assert "workshop" in text and "projects/Work/" not in text and "other" not in text
    run("setup", "--with", "health", "--include", "projects/other")
    config = run.files.config()
    assert "health" in config["lists"] and config["exclude"] == ["projects/work/"]
    code, text = run("setup", "--exclude", "projects/wrok/")
    assert code == 2 and "projects/wrok/" in text and run.files.config() == config


def test_a_key_with_a_line_break_is_refused_without_showing_it(run, tmp_path):
    bad = tmp_path / "key"
    bad.write_text("ntn_top\nsecret\n")
    code, text = run("setup", "--show", "memory", "--key-file", str(bad))
    assert code == 1 and "ntn_top" not in text and not run.files.token()

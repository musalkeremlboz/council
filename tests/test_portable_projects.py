import json
from council.cli import main
from council.store import Store


def test_projects_keep_private_files_and_paths_local(tmp_path, capsys):
    store = Store(tmp_path / "memory")
    cli = ["--data", str(store.data), "project"]
    assert main(cli + ["create", "atlas"]) == 0
    folder = store.data / "workspace" / "atlas"
    assert folder.is_dir()
    assert main(cli + ["create", "atlas"]) == 2
    assert main(cli + ["create", "../out"]) == 2
    other = tmp_path / "some folder"
    other.mkdir()
    (other / "not-for-sync.md").write_text("private")
    assert main(cli + ["link", "demo", str(other)]) == 0
    assert main(cli + ["link", "wrong", str(store.vault)]) == 2
    assert store.read("projects/demo/project.md").text.strip() == "# demo"
    assert not any("not-for-sync" in p for p in store.list())
    capsys.readouterr()
    assert main(cli + ["list"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {"project": "atlas", "folder": str(folder)}, {"project": "demo", "folder": str(other.resolve())}]
    store.index.db.close()

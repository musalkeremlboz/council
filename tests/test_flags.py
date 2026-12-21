"""A note flagged wrong or out of date: the warning goes with the same text wherever it is handed out, and
drops once that text changes. Search order is not touched."""
import asyncio
import json

import pytest

from council import cli, flags
from council.context import bootstrap, relevant
from council.flags import FLAGS_FILE, Flags
from council.store import MIRROR_DIR, MIRRORED, StoreError
from tests.conftest import approve_scope, built
from council.workshop import Workshop

NOTE = ("# Havuz\n\nGenel bilgi.\n\n## Vardiya\n\nVardiya sabah yedide başlar.\n\n"
        "## Turnike\n\nTurnike kartı okumazsa kayıt tarihine bakılır.\n")


@pytest.fixture
def tools(tmp_path, monkeypatch):
    app, store, mcp = built(tmp_path / "data", monkeypatch)
    store.write("projects/ornek/havuz.md", NOTE)
    store.write("projects/ornek/diger.md", "# Diğer\n\nVardiya listesi panoda asılı.\n")

    shop = Workshop(store)
    shop.identify("codex", session_id="reviewer")
    approve_scope(shop, "reviewer", "ornek")
    shop.work("start", "reviewer", "ornek", ".", "Review notes")

    def call(name, **args):
        if name == "council_flag":
            args.setdefault("session_id", "reviewer")
        return json.loads(asyncio.run(mcp.call_tool(name, args)).content[0].text)

    call.store = store
    return call


def edit(store, path, old, new):
    store.edit(path, [{"old": old, "new": new}], store.read(path).sha)


def test_a_flagged_section_carries_its_warning_in_search_read_and_context(tools):
    r = tools("council_flag", path="projects/ornek/havuz.md", section="Vardiya", kind="stale",
              why="vardiya artık sekizde başlıyor")
    assert r["section"] == "Havuz > Vardiya" and r["sections"] == 1
    hits = tools("council_search", query="vardiya sabah")["hits"]
    flagged = [h for h in hits if h.get("flags")]
    assert [h["heading"] for h in flagged] == ["Havuz > Vardiya"]
    assert "out of date" in flagged[0]["flags"][0] and "sekizde" in flagged[0]["flags"][0]
    assert tools("council_read", path="projects/ornek/havuz.md", section="Vardiya")["flags"]
    assert "flags" not in tools("council_read", path="projects/ornek/havuz.md", section="Turnike")
    assert "sekizde" in tools("council_read", path="projects/ornek/havuz.md")["flags"][0]
    assert "⚠ Flagged out of date" in relevant(tools.store, "vardiya sabah")
    assert "⚠ Flagged out of date" in bootstrap(tools.store, "vardiya sabah")
    assert "⚠" not in relevant(tools.store, "turnike kartı")


def test_the_flag_drops_when_its_text_changes_and_stays_when_another_part_does(tools):
    tools("council_flag", path="projects/ornek/havuz.md", section="Vardiya", kind="wrong", why="saat yanlış")
    edit(tools.store, "projects/ornek/havuz.md", "Turnike kartı okumazsa", "Turnike kartı çalışmazsa")
    assert flags.report(tools.store) and "⚠" in relevant(tools.store, "vardiya sabah")
    edit(tools.store, "projects/ornek/havuz.md", "sabah yedide", "sabah sekizde")
    assert flags.report(tools.store) == []
    assert "⚠" not in relevant(tools.store, "vardiya sabah")
    assert "flags" not in tools("council_read", path="projects/ornek/havuz.md")


def test_a_whole_note_flag_covers_every_section_and_lasts_while_one_is_unchanged(tools):
    r = tools("council_flag", path="projects/ornek/havuz.md", why="havuz kapandı")
    assert r["section"] == "" and r["sections"] == 3
    edit(tools.store, "projects/ornek/havuz.md", "sabah yedide", "sabah sekizde")
    [f] = flags.report(tools.store)
    assert len(f["parts"]) == 2
    assert "⚠" not in relevant(tools.store, "vardiya sabah sekizde")  # the changed section is no longer flagged
    assert "⚠" in relevant(tools.store, "turnike kartı")


def test_search_order_is_the_same_with_and_without_flags(tools):
    before = [(h["path"], h["heading"]) for h in tools("council_search", query="vardiya")["hits"]]
    tools("council_flag", path="projects/ornek/havuz.md", section="Vardiya", why="eski")
    after = tools("council_search", query="vardiya")["hits"]
    assert [(h["path"], h["heading"]) for h in after] == before
    assert [bool(h.get("flags")) for h in after] == [h == ("projects/ornek/havuz.md", "Havuz > Vardiya") for h in before]


def test_flagging_again_replaces_and_clear_takes_it_off(tools):
    for why in ("ilk", "ikinci"):
        tools("council_flag", path="projects/ornek/havuz.md", section="Vardiya", why=why)
    assert [f["why"] for f in flags.report(tools.store)] == ["ikinci"]
    assert tools("council_flag", path="projects/ornek/havuz.md", section="Vardiya", kind="clear")["cleared"]
    assert flags.report(tools.store) == []


def test_bad_requests_are_refused_and_nothing_is_saved(tools):
    assert "error" in tools("council_flag", path="projects/ornek/havuz.md", why="")
    assert "error" in tools("council_flag", path="projects/ornek/havuz.md", why="x", kind="maybe")
    assert "error" in tools("council_flag", path="projects/ornek/havuz.md", why="x", section="Yok böyle")
    assert "error" in tools("council_flag", path="yok.md", why="x")
    assert not (tools.store.data / FLAGS_FILE).exists()


def test_flags_are_kept_out_of_the_vault_and_the_backup_keeps_a_copy(tools):
    tools("council_flag", path="projects/ornek/havuz.md", why="eski")
    assert FLAGS_FILE in MIRRORED
    assert not any("flags" in p for p in tools.store.list())
    tools.store._mirror()
    (tools.store.data / FLAGS_FILE).unlink()  # a memory restored from its backup
    assert len(Flags(tools.store).live()) == 1
    assert (tools.store.vault / MIRROR_DIR / FLAGS_FILE).exists()


def test_a_broken_flags_file_never_breaks_serving(tools):
    (tools.store.data / FLAGS_FILE).write_text("{bozuk")
    assert tools("council_search", query="vardiya")["hits"]
    assert "text" in tools("council_read", path="projects/ornek/havuz.md")
    assert relevant(tools.store, "vardiya sabah")


def test_check_flags_lists_them_and_asks_for_attention(tools, capsys):
    assert cli.run_check(tools.store, "flags", []) == 0
    assert "flags: none" in capsys.readouterr().out
    tools("council_flag", path="projects/ornek/havuz.md", section="Turnike", kind="wrong", why="kart sistemi değişti")
    assert cli.run_check(tools.store, "flags", []) == 1
    out = capsys.readouterr().out
    assert "projects/ornek/havuz.md › Havuz > Turnike" in out and "kart sistemi değişti" in out


def test_a_missing_note_cannot_be_flagged_from_the_store(tools):
    with pytest.raises(StoreError):
        Flags(tools.store).set("yok.md", "", "stale", "x")

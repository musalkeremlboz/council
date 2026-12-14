"""Alike skills and rules side by side: a list to look at weekly. Nothing in the memory changes."""
import datetime as dt
import json

import pytest

from council import cli, similar
from council.context import bootstrap
from council.learn import Learning
from council.panel import views
from council.store import Store

MON = dt.date(2026, 12, 14)


def skill(store, name, when):
    Learning(store).write_skill(name, when, "1. bir\n2. iki", "kullanıcı söyledi")


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "data")
    skill(s, "Oturum başı notlarını kısaltma threads rules bütçe", "oturum başı notları bütçeyi aşınca threads rules kısaltma")
    skill(s, "COUNCIL oturum başı notlarını threads rules bütçeye indirme", "oturum başı notları bütçe uyarısı threads rules")
    skill(s, "Örnek şubesine tarayıcıdan yalnız okuma girişi", "banka hesabına tarayıcıdan yalnız okuma girişi")
    skill(s, "Sunum dosyası üretme", "ders için slayt hazırlanacaksa")
    Learning(s).add_rule("oturum başı notları bütçeyi aşınca threads rules kısaltma kendin yap")
    Learning(s).add_rule("cevaplar kısa olsun")
    return s


def snapshot(store):
    files = {p.relative_to(store.vault).as_posix(): p.read_bytes() for p in store.vault.rglob("*") if p.is_file()
             and ".git" not in p.parts}
    return files, sorted(p.name for p in store.data.iterdir())


def test_alike_skills_and_the_rule_on_the_same_work_are_one_group(store):
    [g] = similar.groups(store)
    kinds = sorted(m["kind"] for m in g["members"])
    assert kinds == ["rule", "skill", "skill"]
    assert all("kisalt" in m["path"] or "butce" in m["path"] or m["kind"] == "rule" for m in g["members"])
    assert g["common"] and len(g["common"]) <= similar.COMMON_SHOWN


def test_unlike_items_are_left_alone_and_pointers_to_project_rules_are_not_rules(store):
    note = store.read("rules.md")
    store.write("rules.md", note.text + "- 2026-12-01: [kapsam: ornek] `projects/ornek/rules.md` oturum başı notları bütçe threads rules\n",
                expected_sha=note.sha)
    paths = [m["path"] for g in similar.groups(store) for m in g["members"]]
    assert not any("ornek" in p or "sunum" in p for p in paths)
    assert sum(1 for g in similar.groups(store) for m in g["members"] if m["kind"] == "rule") == 1


def test_a_project_rule_counts_too(store):
    Learning(store).add_rule("oturum başı notları bütçe threads rules kısaltma", project="ornek")
    rules = [m["path"] for g in similar.groups(store) for m in g["members"] if m["kind"] == "rule"]
    assert "projects/ornek/rules.md" in rules


def test_looking_changes_nothing(store):
    before = snapshot(store)
    similar.groups(store)
    assert cli.run_check(store, "similar", []) == 0
    assert snapshot(store) == before


def test_check_similar_prints_the_groups_with_rule_text(store, capsys):
    assert cli.run_check(store, "similar", []) == 0
    out = capsys.readouterr().out
    assert "1 group(s)" in out and "rules.md" in out and "kendin yap" in out


def test_the_weekly_line_comes_once_a_week_and_only_for_a_new_group(store):
    line = similar.weekly_line(store, MON)
    assert "1 new group(s)" in line and "council check similar" in line
    assert similar.weekly_line(store, MON + dt.timedelta(days=2)) == ""  # the same week: said already
    assert similar.weekly_line(store, MON + dt.timedelta(days=7)) == ""  # next week: nothing new
    skill(store, "Örnek bankası hesabına tarayıcıdan yalnız okuma girişi", "banka hesabına tarayıcıdan yalnız okuma")
    assert "1 new group(s)" in similar.weekly_line(store, MON + dt.timedelta(days=14))
    assert json.loads((store.data / similar.SEEN_FILE).read_text())["week"] == "2026-W53"


def test_the_start_context_carries_the_line_and_a_broken_file_never_stops_it(store):
    (store.data / similar.SEEN_FILE).write_text("{bozuk")
    text = bootstrap(store)
    assert "[COUNCIL maintenance]" in text and "look alike" in text
    assert "look alike" not in bootstrap(store)


def test_the_panel_shows_paths_and_dates_but_no_rule_text_or_words(store, monkeypatch):
    class Sampler:
        def runs(self, limit=None):
            return []

        def days(self, now):
            return []

    monkeypatch.setattr(views, "_now_state", lambda s, ts: {"service": "none", "backup": "none", "updates": "none"})
    data = views.health(store.data, dt.datetime.now().astimezone(), Sampler())
    [g] = data["similar"]
    rule = next(m for m in g["members"] if m["kind"] == "rule")
    assert rule == {"kind": "rule", "path": "rules.md", "date": dt.date.today().isoformat()}
    body = json.dumps(data, ensure_ascii=False)
    assert "kendin" not in body and "threads rules" not in body

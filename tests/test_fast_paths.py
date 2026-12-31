"""The quick ways the service lists notes and matches skills give what the plain ways gave."""
import os
import random

import pytest

from council import learn
from council.index import note_paths
from council.learn import Learning, _Held, _stem_hit, as_skill, render_skill
from council.store import Store


def skill(title, when="when the pool list is printed", status="established"):
    return render_skill(title, when, "1. open the list", "it was lost once").replace(
        "- **Status:** candidate", f"- **Status:** {status}")


def test_lookup_agrees_with_comparing_every_stem():
    rnd = random.Random(7)
    word = lambda: "".join(rnd.choice("abc") for _ in range(rnd.randint(1, 8)))
    for _ in range(400):
        stems = {word() for _ in range(rnd.randint(0, 12))}
        held = _Held(stems)
        for _ in range(25):
            s = word()
            assert held.hit(s) == _stem_hit(s, stems), (s, stems)


def test_notes_are_listed_without_hidden_and_linked_ones(tmp_path):
    vault = tmp_path / "vault"
    outside = tmp_path / "outside"
    for rel in ("a.md", "p/b.md", "p/q/c.md", ".git/x.md", "p/.hidden.md", "p/.d/y.md", "p/plain.txt"):
        (vault / rel).parent.mkdir(parents=True, exist_ok=True)
        (vault / rel).write_text("x")
    outside.mkdir()
    (outside / "z.md").write_text("x")
    try:
        os.symlink(outside, vault / "linked")
        os.symlink(outside / "z.md", vault / "linked.md")
    except OSError:
        pytest.skip("no links on this system")
    (vault / "folder.md").mkdir()
    assert sorted(note_paths(vault)) == ["a.md", "p/b.md", "p/q/c.md"]
    assert list(note_paths(tmp_path / "gone")) == []


def test_skill_listing_leaves_out_what_a_read_would_refuse(tmp_path):
    store = Store(tmp_path / "data")
    outside = tmp_path / "outside" / "skills"
    outside.mkdir(parents=True)
    (outside / "far.md").write_text(skill("Far"))
    for rel in ("skills/b.md", "skills/a.md", "projects/p/skills/c.md", "skills/retired/old.md", "projects/p/other/d.md",
                "projects/.h/skills/e.md"):
        (store.vault / rel).parent.mkdir(parents=True, exist_ok=True)
        (store.vault / rel).write_text(skill(rel))
    try:
        os.symlink(outside.parent, store.vault / "projects" / "linked")
    except OSError:
        pytest.skip("no links on this system")
    assert list(store.skill_paths()) == ["skills/a.md", "skills/b.md", "projects/p/skills/c.md"]
    assert set(Learning(store).skills()) == set(store.skill_paths())


def test_a_changed_skill_is_seen_at_once(tmp_path):
    store = Store(tmp_path / "data")
    path = store.vault / "skills" / "pool.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(skill("Printing the pool list"))
    learning = Learning(store)
    ask = "print the pool list for me"
    assert [m["path"] for m in learning.match(ask)] == ["skills/pool.md"]
    path.write_text(skill("Printing the pool list", status="retired"))
    assert learning.match(ask) == []
    path.write_text(skill("Washing the car", when="when the car is dirty"))
    assert learning.match(ask) == []
    assert learning.skills()["skills/pool.md"][1]["title"] == "Washing the car"


def test_a_caller_cannot_change_what_is_remembered(tmp_path):
    text = skill("Printing the pool list")
    as_skill("skills/pool.md", text)["title"] = "changed"
    assert as_skill("skills/pool.md", text)["title"] == "Printing the pool list"


def test_a_message_does_not_check_every_skill_again(tmp_path, monkeypatch):
    store = Store(tmp_path / "data")
    (store.vault / "skills").mkdir(exist_ok=True)
    for i in range(12):
        (store.vault / "skills" / f"s{i}.md").write_text(skill(f"Work number {i} {tmp_path.name}"))
    asked = []
    real = learn.find_secret
    monkeypatch.setattr(learn, "find_secret", lambda t: asked.append(t) or real(t))
    learning = Learning(store)
    learning.match("print the pool list")
    learning.match("print the pool list again")
    assert len(asked) == 12

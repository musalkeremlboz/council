"""The connector shelf: a note that names the connectors kept off, and one line about them at session start."""
import pytest

from council import server
from council.context import bootstrap, relevant, start_plan
from council.recall import Recall
from council.shelf import LINE_CHARS, SHELF, closed, start_line
from council.store import Store, StoreError


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def put(store, text):
    store.write(SHELF, text, store.read(SHELF).sha)


FILLED = ("# Bağdaştırıcı rafı\n\n## Kapalı duranlar\n\n- Vercel · site yayını · 333 araç\n- ElevenLabs · seslendirme\n\n"
          "## Açık duranlar\n\n- Drive · dosyalar\n")


def test_a_new_memory_comes_with_an_empty_shelf(store):
    text = store.read(SHELF).text
    assert "## Kapalı duranlar" in text and "## Açık duranlar" in text
    assert closed(text) == []


def test_a_shelf_already_there_is_left_alone(tmp_path):
    put(Store(tmp_path / "data"), FILLED)
    assert Store(tmp_path / "data").read(SHELF).text == FILLED


def test_an_empty_shelf_costs_nothing_at_start(store):
    assert start_line(store) == ""
    assert "connector shelf" not in bootstrap(store)


def test_closed_ones_are_read_from_their_own_section(store):
    assert closed(FILLED) == ["Vercel · site yayını · 333 araç", "ElevenLabs · seslendirme"]


def test_start_names_the_closed_ones_and_where_the_steps_are(store):
    put(store, FILLED)
    line = next(l for l in bootstrap(store).splitlines() if "connector shelf" in l)
    assert "Vercel · site yayını" in line and "ElevenLabs" in line and SHELF in line
    assert "Drive" not in line


def test_the_line_stays_short_and_says_how_many_are_missing(store):
    put(store, "## Kapalı duranlar\n\n" + "".join(f"- Hizmet{i} · {'uzun açıklama ' * 20}\n" for i in range(30)))
    line = start_line(store)
    assert len(line) <= LINE_CHARS and "\n" not in line and "more" in line and "Hizmet0" in line


def test_the_plan_counts_the_line(store):
    before = start_plan(store, announce=False)["used"]
    put(store, FILLED)
    assert start_plan(store, announce=False)["used"] == before + len(start_line(store)) + 1


def test_a_full_start_does_not_grow_by_the_line(store):
    store.write("core.md", "# Core\n\n" + "bir satır daha\n" * 900, store.read("core.md").sha)
    bare = len(bootstrap(store, budget=4000))
    put(store, FILLED)
    assert len(bootstrap(store, budget=4000)) <= bare + len("bir satır daha\n")  # cut at whole lines


@pytest.mark.parametrize("damage", ["missing", "unreadable"])
def test_a_broken_shelf_never_stops_the_start(store, damage):
    path = store.vault / SHELF
    path.unlink() if damage == "missing" else path.write_bytes(b"\xff")
    assert start_line(store) == ""
    assert "# Core" in bootstrap(store)


def test_the_shelf_is_not_sent_again_with_messages_but_search_finds_it(store):
    put(store, FILLED)
    assert SHELF not in relevant(store, "Vercel site yayını")
    assert any(h["path"] == SHELF for h in store.index.search("Vercel site yayını", limit=5))


def test_the_shelf_cannot_be_withdrawn(store):
    with pytest.raises(StoreError):
        Recall(store).apply("retract", SHELF, "Bitti.")


def test_the_instructions_name_the_shelf():
    assert SHELF in server.INSTRUCTIONS

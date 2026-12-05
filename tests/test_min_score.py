"""Per-message notes: a section that matches the message only weakly is not sent."""
import pytest

from council import context as ctx
from council.context import relevant
from council.store import Store


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def _fill(store, sections=40):
    """Many sections share the word "ortak"; one holds the rare word "kehribar" three times."""
    body = "\n\n".join(f"## Bölüm {i}\n\nortak satır numara{i}" for i in range(sections))
    store.write("genis.md", "# Geniş\n\n" + body)
    store.write("nadir.md", "# Nadir\n\nkehribar kehribar kehribar taşı")


def _scores(store, query):
    trace: dict = {}
    relevant(store, query, min_score=0, trace=trace)
    return trace


def test_sections_below_the_score_are_left_out(store):
    _fill(store)
    weak, strong = _scores(store, "ortak")["top"], _scores(store, "kehribar")["top"]
    assert weak < strong
    cut = (weak + strong) / 2
    assert relevant(store, "ortak", min_score=cut) == ""
    assert "nadir.md" in relevant(store, "kehribar", min_score=cut)
    both = relevant(store, "ortak kehribar", min_score=cut)
    assert "nadir.md" in both and "genis.md" not in both  # the weak sections of a mixed message go, the strong one stays


def test_trace_still_reports_the_best_score_and_only_what_was_sent(store):
    _fill(store)
    weak = _scores(store, "ortak")["top"]
    trace: dict = {}
    assert relevant(store, "ortak", min_score=weak + 1, trace=trace) == ""
    assert trace["top"] == weak and trace["shown"] == []  # the usage log keeps seeing what was turned down


def test_a_dropped_section_is_not_marked_as_sent(store):
    _fill(store)
    weak = _scores(store, "ortak")["top"]
    seen: set = set()
    assert relevant(store, "ortak", min_score=weak + 1, seen=seen) == ""
    assert not seen
    assert "genis.md" in relevant(store, "ortak", min_score=0, seen=seen)


def test_default_score_applies_only_to_a_large_memory(store, monkeypatch):
    _fill(store)
    weak = _scores(store, "ortak")["top"]
    assert weak < ctx.MESSAGE_MIN_SCORE  # the case the default exists for
    assert "genis.md" in relevant(store, "ortak")  # a small memory: scores are low by nature, nothing is dropped
    monkeypatch.setattr(ctx, "MIN_SCORE_SECTIONS", 10)
    assert relevant(store, "ortak") == ""
    assert store.index.size() >= 41


def test_check_measures_what_a_message_really_gets(store, monkeypatch):
    from council.check import search_report

    _fill(store)
    monkeypatch.setattr(ctx, "MIN_SCORE_SECTIONS", 10)
    monkeypatch.setattr("council.check.questions", lambda s: [{"question": "ortak", "expect": ["genis.md"]}])
    assert search_report(store)["auto"] == 0

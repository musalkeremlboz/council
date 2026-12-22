"""What other assistants see of the session records, and what ordinary search and context keep out of them."""
import asyncio
import datetime as dt
import json

import pytest
from conftest import built
from starlette.testclient import TestClient

from council import history

HEAD = "[Other assistants' sessions"


@pytest.fixture
def api(tmp_path, monkeypatch):
    app, store, mcp = built(tmp_path / "data", monkeypatch)
    with TestClient(app, base_url="http://127.0.0.1:8765", headers={"Authorization": "Bearer t0k"}) as c:
        yield c, store, mcp


def record(n: int, title: str = "", days: float = 0, **extra) -> dict:
    """A record of an invented session that started ``n`` hours and ``days`` days before now."""
    started = dt.datetime.now().astimezone().replace(second=0, microsecond=0) - dt.timedelta(days=days, hours=n)
    sid = f"{n:08d}-xxxx"
    return {"id": sid, "assistant": "claude-code", "started": started.isoformat(), "ended": None, "requests": None,
            "title": title or f"Oturum {n}", "first_request": f"istek {n}", "folder": "~/Projects/ornek",
            "branch": "main", "computer": "Evdeki-Mac", **extra}


def post(c, *records):
    return c.post("/api/history", json={"records": list(records)}).json()


def start(c, app="", query="", **extra) -> str:
    return c.post("/api/context", json={"query": query, "session_id": "s1", "app": app, **extra}).json()["context"]


def tool(mcp, name, **args):
    out = asyncio.run(mcp.call_tool(name, args))
    text = out.content[0].text
    return text if name == "council_context" else json.loads(text)


def section(text: str) -> list[str]:
    lines = text[text.index(HEAD):].split("\n")
    return lines[: lines.index("") if "" in lines else len(lines)]


def test_codex_is_shown_claude_codes_recent_sessions(api):
    c, store, mcp = api
    store.write("notes/vardiya.md", "# Vardiya\n\nvardiyaplani her pazartesi yapilir.\n")
    tool(mcp, "council_session", session_id="ffffffff", label="kart", body="Yapilanlar.")
    post(c, record(1), record(2), record(3))
    text = tool(mcp, "council_context", query="vardiyaplani", app="codex")
    lines = section(text)
    assert lines[0].startswith(HEAD) and sum(1 for line in lines if line.startswith("- ")) == 3
    assert [line.split(" · ")[-1] for line in lines[1:4]] == ["00000001", "00000002", "00000003"]
    assert lines[1].split(" · ")[1] == "Claude Code" and "Oturum 1" in lines[1]
    assert text.index("[Latest sessions") < text.index(HEAD) < text.index("[Relevant notes")


def test_claude_code_is_not_shown_its_own_sessions(api):
    c, store, mcp = api
    post(c, record(1))
    assert HEAD not in start(c, app="claude-code")
    assert HEAD in start(c, app="openbot")


def test_an_unnamed_caller_is_shown_them(api):
    c, store, mcp = api
    post(c, record(1))
    assert HEAD in start(c) and HEAD in start(c, app="someone-new")
    assert HEAD in tool(mcp, "council_context", app="unknown")


def test_at_most_five_lines_and_700_characters(api):
    c, store, mcp = api
    post(c, *[record(n, title=f"başlık {n} " + "u" * 111) for n in range(1, 10)])
    block = history.start_section(store)
    assert len(block) <= history.START_CHARS and block.count("\n- ") <= history.START_LINES
    assert block.count("\n- ") == 3  # the oldest lines were dropped until it fit, newest first
    assert "00000001" in block and "00000005" not in block


def test_five_short_lines_fit(api):
    c, store, _ = api
    post(c, *[record(n) for n in range(1, 10)])
    block = history.start_section(store)
    assert block.count("\n- ") == history.START_LINES and "00000005" in block and "00000006" not in block


def test_a_single_long_line_loses_its_title_before_it_is_dropped(api):
    c, store, _ = api
    post(c, record(1, title="x" * 120))
    block = history.start_section(store, now=dt.datetime.now().astimezone())
    assert block.count("\n- ") == 1 and len(block) <= history.START_CHARS


def test_sessions_older_than_14_days_are_left_out(api):
    c, store, mcp = api
    post(c, record(1, days=20), record(2, days=13))
    block = history.start_section(store)
    assert "00000002" in block and "00000001" not in block
    post(c, record(3, days=1))
    old = dt.datetime.now().astimezone() + dt.timedelta(days=30)
    assert history.start_section(store, now=old) == ""


def test_a_session_already_among_the_cards_is_not_repeated(api):
    c, store, mcp = api
    post(c, record(1), record(2))
    tool(mcp, "council_session", session_id="00000001", label="kart", body="Yapilanlar.")
    text = tool(mcp, "council_context", app="codex")
    shown = section(text)
    assert any(line.endswith("00000002") for line in shown) and not any(line.endswith("00000001") for line in shown)
    assert "· 00000001\n" in text[text.index("[Latest sessions"):text.index(HEAD)]


def test_a_memory_without_records_answers_as_before(api):
    c, store, mcp = api
    store.write("notes/vardiya.md", "# Vardiya\n\nvardiyaplani her pazartesi yapilir.\n")
    assert store.wait_dates()
    plain = start(c, query="vardiyaplani")
    for app in ("claude-code", "codex", "x"):
        result = start(c, app=app, query="vardiyaplani", session_id="s1-" + app)
        memory, _, profile = result.partition("\n[COUNCIL work · data] ")
        assert memory == plain
        if app != "x":
            assert json.loads(profile)["experience"] == []
        else:
            assert not profile
    assert HEAD not in plain
    asked = tool(mcp, "council_search", query="vardiyaplani")
    plain_hits = store.index.search("vardiyaplani", limit=8, synonyms=True)
    assert [{k: v for k, v in h.items() if k != "updated"} for h in asked["hits"]] == plain_hits and asked["hits"]
    assert all(h["updated"] for h in asked["hits"])
    tails = {tool(mcp, "council_context", query="vardiyaplani", app=a).split("\n", 1)[1] for a in ("", "codex")}
    assert len(tails) == 2 and all(HEAD not in t for t in tails)  # only the [App] note differs


def test_records_stay_out_of_the_notes_added_to_a_message(api):
    c, store, mcp = api
    store.write("notes/kazan.md", "# Kazan\n\nkazandibi tarifi ve sutlac notlari.\n")
    post(c, record(1, title="kazandibi calismasi"))
    got = c.post("/api/context", json={"query": "kazandibi", "session_id": "s2", "mode": "prompt"}).json()["context"]
    assert "notes/kazan.md" in got and "history/" not in got
    assert "history/" not in start(c, app="codex", query="kazandibi").split("[Relevant notes]")[-1]


def test_search_puts_records_after_notes_and_gives_two(api):
    c, store, mcp = api
    store.write("notes/kazan.md", "# Kazan\n\nkazandibi tarifi.\n")
    records = [record(n, title=f"kazandibi {n}") for n in range(1, 5)]
    post(c, *records)
    hits = tool(mcp, "council_search", query="kazandibi")["hits"]
    assert hits[0]["path"] == "notes/kazan.md" and len(hits) == 3
    months = {f"history/{r['started'][:7]}.md" for r in records}  # each record's own month, whatever today is
    assert all(h["path"] in months for h in hits[1:])


def test_search_inside_history_is_not_limited(api):
    c, store, mcp = api
    post(c, *[record(n, title=f"kazandibi {n}") for n in range(1, 5)])
    hits = tool(mcp, "council_search", query="kazandibi", path="history/")["hits"]
    assert len(hits) == 4 and all(h["path"].startswith("history/") for h in hits)


def test_many_records_do_not_push_the_notes_out(api):
    c, store, mcp = api
    # An ordinary note names the project once in a longer text; the short records name it in every line.
    store.write("projects/ornek.md", "# Ornek\n\n" + "Bu notta projenin durumu, kararlar ve acik isler yazar. " * 8
                + "Ornek icin surum plani hazir.\n")
    for first in (1, 201):
        post(c, *[record(n, title=f"ornek surum {n}") for n in range(first, first + 200)])
    assert len(store.index.search("ornek surum", limit=8, prefix="history/")) == 8
    hits = tool(mcp, "council_search", query="ornek surum")["hits"]
    paths = [h["path"] for h in hits]
    assert paths[0] == "projects/ornek.md"
    assert [p for p in paths if p.startswith("history/")] == paths[-2:] and len(paths) == 3
    got = c.post("/api/context", json={"query": "ornek surum", "session_id": "s3", "mode": "prompt"}).json()["context"]
    assert "projects/ornek.md" in got and "history/" not in got
    assert "projects/ornek.md" in start(c, app="codex", query="ornek surum").split("[Relevant notes]")[-1]


def test_exclude_prefix_leaves_a_folder_out_before_the_limit(api):
    c, store, mcp = api
    store.write("notes/kazan.md", "# Kazan\n\nkazandibi tarifi ve sutlac notlari, uzun bir paragraf.\n")
    post(c, *[record(n, title=f"kazandibi {n}") for n in range(1, 50)])
    assert [h["path"] for h in store.index.search("kazandibi", limit=1, exclude_prefix="history/")] == ["notes/kazan.md"]
    assert store.index.search("kazandibi", limit=3) == store.index.search("kazandibi", limit=3, exclude_prefix="")


def test_a_full_start_context_still_shows_the_sessions(api):
    """A memory that has grown fills the start budget with threads and cards; room is kept for the sessions."""
    c, store, mcp = api
    threads = "# Threads\n\n## Active\n\n" + "".join(f"### Konu {i}\n- kisa not\n\n" for i in range(900))
    store.write("threads.md", threads, expected_sha=store.read("threads.md").sha)
    post(c, record(1), record(2))
    assert HEAD not in start(c, app="claude-code")
    text = start(c, app="codex")
    assert HEAD in text and "Oturum 1" in text and "Oturum 2" in text
    assert "[Active threads" in text and "Konu 0" in text

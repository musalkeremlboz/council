import pytest
from council.board import DROP_AFTER
from council.board.rules import BoardError
from council.board.store import Board

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
LONG, SHORT = "0a1b2c3d-1111-4222-8333-444455556666", "0a1b2c3d"


@pytest.fixture
def clock():
    return {"t": 1000.0}


@pytest.fixture
def board(tmp_path, clock):
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    yield b
    b.close()


def test_start_opens_a_paper_and_the_sheet(board):
    p = board.start(LONG, "halka", "Giriş ekranına\nHalka imzasını koyuyor", kind="write", agent="Claude", family="claude")
    assert (p["project"], p["session"], p["state"], p["kind"]) == ("halka", SHORT, "working", "write")
    assert p["topic"] == "Giriş ekranına Halka imzasını koyuyor"
    assert board.project("halka")["name"] == "halka"


def test_the_long_and_the_short_session_id_are_one_paper(board):
    board.start(LONG, "halka", "konu")
    assert board.ask(SHORT, "Logoyu hangi dosyadan alayım?")["state"] == "waiting"
    assert board.open_paper(LONG)["question"] == "Logoyu hangi dosyadan alayım?"


def test_a_second_start_drops_the_first(board):
    first = board.start(SHORT, "halka", "bir")
    second = board.start(SHORT, "halka", "iki")
    assert [p["id"] for p in board.open_papers()] == [second["id"]]
    assert first["id"] != second["id"]


@pytest.mark.parametrize("call", [lambda b: b.ask(SHORT, "soru"), lambda b: b.finish(SHORT, title="t", sentence="s")])
def test_ask_and_finish_need_an_open_paper(board, call):
    with pytest.raises(BoardError) as e:
        call(board)
    assert "start" in str(e.value)


@pytest.mark.parametrize("kw", [{"topic": " \n "}, {"topic": "x" * 201}, {"kind": "dance"}, {"kind": "stopped"}])
def test_a_bad_start_is_refused(board, kw):
    args = {"topic": "konu", "kind": "write", **kw}
    with pytest.raises(BoardError):
        board.start(SHORT, "halka", args.pop("topic"), **args)
    assert board.open_papers() == []


def test_start_without_a_session_is_refused(board):
    with pytest.raises(BoardError):
        board.start("  ", "halka", "konu")


def test_finish_keeps_the_proof_and_ticks_the_tasks(board, clock):
    board.put_project("halka", tasks=[{"text": "Giriş ekranı imzası", "state": "doing"}, {"text": "Kulüp seçme ekranı"}])
    board.start(SHORT, "halka", "konu", family="claude")
    pid = board.add_proof(PNG, "image/png")
    clock["t"] = 1600.0
    done = board.finish(SHORT, title="Giriş ekranının altına Halka imzası kondu", sentence="Herkes artık imzayı görüyor.",
                        proofs=[{"image": pid, "caption": "sade giriş", "mark": {"x": 14, "y": 92, "w": 70, "h": 7}}],
                        try_link="https://example.org/giris", try_text="uygulamayı aç",
                        done_tasks=[" giriş ekranı İMZASI ", "yok böyle bir iş"])
    assert done["state"] == "done" and done["finished"] == 1600.0 and done["unknown_tasks"] == ["yok böyle bir iş"]
    assert done["proofs"][0] == {"image": pid, "text": "", "caption": "sade giriş",
                                 "mark": {"x": 14, "y": 92, "w": 70, "h": 7}, "chosen": False}
    assert board.project("halka")["tasks"][0]["state"] == "done"
    assert board.open_paper(SHORT) is None and board.counts() == {"halka": 1}
    assert [p["title"] for p in board.papers("halka")] == ["Giriş ekranının altına Halka imzası kondu"]


@pytest.mark.parametrize("kw", [{"layout": "grid"}, {"try_link": "http://example.org"}, {"try_link": "javascript:alert(1)"},
                                {"try_link": "https://example.org/" + "a" * 500}, {"try_link": "https://"},
                                {"try_link": "https://example.org/a b"}, {"try_link": "https://example.org/\x07"},
                                {"done_tasks": "Giriş ekranı imzası"}, {"done_tasks": 5}, {"done_tasks": [3]},
                                {"proofs": [{"image": "0" * 16}]}, {"proofs": [{"caption": "neither image nor text"}]},
                                {"proofs": [{"text": "a"}] * 9}, {"proofs": [{"text": "a", "mark": {"x": 0, "y": 0, "w": 101, "h": 5}}]},
                                {"title": "x" * 201}])
def test_a_bad_finish_is_refused_and_the_paper_stays_open(board, kw):
    board.start(SHORT, "halka", "konu")
    with pytest.raises(BoardError):
        board.finish(SHORT, **{"title": "t", "sentence": "s", **kw})
    assert board.open_paper(SHORT)["state"] == "working"


def test_a_paper_may_finish_with_no_proof_at_all(board):
    board.start(SHORT, "halka", "konu")
    assert board.finish(SHORT, title="t", sentence="s")["proofs"] == []


def test_every_paper_write_raises_the_counter_once_and_a_refusal_not_at_all(board):
    board.start(SHORT, "halka", "bir")
    assert board.rev() == 1
    board.start(SHORT, "halka", "iki")
    board.ask(SHORT, "soru")
    assert board.rev() == 3
    with pytest.raises(BoardError):
        board.finish(SHORT, title="t", sentence="s", layout="grid")
    assert board.rev() == 3
    board.finish(SHORT, title="t", sentence="s")
    assert board.rev() == 4


def test_family_defaults_to_other_and_an_unknown_one_is_refused(board):
    assert (board.start(SHORT, "halka", "konu")["family"], board.open_paper(SHORT)["host"]) == ("other", "")
    with pytest.raises(BoardError):
        board.start(SHORT, "halka", "konu", family="gpt")


def test_finish_links_the_proof_image_to_the_paper(board):
    paper = board.start(SHORT, "halka", "konu")
    pid = board.add_proof(PNG, "image/png")
    board.finish(SHORT, title="t", sentence="s", proofs=[{"image": pid}])
    row = board._db.execute("SELECT paper FROM proofs WHERE id = ?", (pid,)).fetchone()
    assert row == (paper["id"],)


def test_changed_is_the_latest_of_the_sheet_and_its_papers(board, clock):
    board.put_project("halka")
    assert board.changed("halka") == 1000.0
    board.start(SHORT, "halka", "konu")
    clock["t"] = 2000.0
    board.finish(SHORT, title="t", sentence="s")
    assert board.changed("halka") == 2000.0


@pytest.mark.parametrize("project", ["  ", None])
def test_start_without_a_project_is_refused(board, project):
    with pytest.raises(BoardError) as e:
        board.start(SHORT, project, "konu")
    assert "project" in str(e.value) and board.rev() == 0


@pytest.mark.parametrize("names", [(name for name in ["Giriş ekranı imzası"]), None])
def test_done_tasks_may_be_a_generator_or_none(board, names):
    board.put_project("halka", tasks=[{"text": "Giriş ekranı imzası"}])
    board.start(SHORT, "halka", "konu")
    board.finish(SHORT, title="t", sentence="s", done_tasks=names)
    assert board.project("halka")["tasks"][0]["state"] == ("todo" if names is None else "done")


def stored_state(board, paper_id):
    return board._db.execute("SELECT state FROM papers WHERE id = ?", (paper_id,)).fetchone()[0]


WRITES = {"signal": lambda b: b.signal(SHORT, kind="read"), "ask": lambda b: b.ask(SHORT, "soru"),
          "finish": lambda b: b.finish(SHORT, title="t", sentence="s")}


@pytest.mark.parametrize("write", list(WRITES))
def test_a_paper_time_has_dropped_stays_dropped(board, clock, write):
    old = board.start(SHORT, "halka", "konu", kind="write")
    before = board.rev()
    clock["t"] = 1000.0 + DROP_AFTER + 1
    if write == "signal":
        WRITES[write](board)
        assert board.live(SHORT)["kind"] == "read"  # the session is still heard, it just has no paper
    else:
        with pytest.raises(BoardError) as e:
            WRITES[write](board)
        assert "start" in str(e.value)
    assert stored_state(board, old["id"]) == "dropped" and board.rev() == before + 1
    assert board.open_papers() == [] and board.open_paper(SHORT) is None
    fresh = board.start(SHORT, "halka", "yeni")
    assert [p["id"] for p in board.open_papers()] == [fresh["id"]]


def test_a_paper_exactly_at_the_drop_age_is_still_open(board, clock):
    board.start(SHORT, "halka", "konu", kind="write")
    clock["t"] = 1000.0 + DROP_AFTER
    assert board.open_paper(SHORT) is not None
    board.signal(SHORT, kind="test")
    assert board.open_paper(SHORT)["kind"] == "test"


def test_an_explicit_family_wins_over_what_the_session_said(board):
    board.signal(SHORT, host="antigravity", family="gemini", kind="read")
    assert board.start(SHORT, "halka", "konu", family="claude")["family"] == "claude"


def test_start_without_a_host_takes_the_sessions_host(board):
    board.signal(SHORT, host="antigravity", family="gemini", kind="read")
    assert board.start(SHORT, "halka", "konu")["host"] == "antigravity"
    assert board.start(SHORT, "halka", "konu", host="src/secret.py")["host"] == "antigravity"  # not a host: ignored


@pytest.mark.parametrize("link", ["https://example.org/a​b", "https://example.org/‮b", "https://example.org/\x85"])
def test_a_link_with_an_invisible_mark_is_refused(board, link):
    board.start(SHORT, "halka", "konu")
    with pytest.raises(BoardError):
        board.finish(SHORT, title="t", sentence="s", try_link=link)

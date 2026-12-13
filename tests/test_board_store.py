import pytest
from council.board import MAX_PROOF_BYTES
from council.board.rules import BoardError
from council.board.store import Board

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


@pytest.fixture
def board(tmp_path):
    b = Board(tmp_path / "data", clock=lambda: 1000.0)
    yield b
    b.close()


def test_a_new_sheet_has_the_slug_as_its_name(board):
    assert board.project("halka") is None
    sheet = board.put_project("halka")
    assert (sheet["name"], sheet["summary"], sheet["stages"], sheet["current"], sheet["tasks"]) == ("halka", "", [], None, [])
    assert board.rev() == 1


def test_only_the_given_fields_change(board):
    board.put_project("halka", name="Halka", stages=["Fikir", "Tasarım", "Yapım"], current=2,
                      tasks=[{"text": "Veli başvurusu", "state": "done"}, {"text": "Giriş ekranı imzası"}])
    sheet = board.put_project("halka", summary="Spor kulüpleri için uygulama")
    assert sheet["name"] == "Halka" and sheet["current"] == 2
    assert sheet["tasks"][1] == {"text": "Giriş ekranı imzası", "state": "todo"}
    assert [p["slug"] for p in board.projects()] == ["halka"]


@pytest.mark.parametrize("bad", [{"current": 3}, {"current": -1}, {"stages": ["x" * 61]}, {"tasks": [{"text": "a", "state": "soon"}]},
                                 {"stages": [str(i) for i in range(13)]}])
def test_a_bad_sheet_is_refused_and_nothing_changes(board, bad):
    board.put_project("halka", stages=["Fikir", "Tasarım", "Yapım"], current=1)
    before = board.rev()
    with pytest.raises(BoardError):
        board.put_project("halka", **bad)
    assert board.rev() == before and board.project("halka")["current"] == 1


def test_fewer_stages_without_a_current_clear_a_stale_current(board):
    board.put_project("halka", stages=["Fikir", "Tasarım", "Yapım"], current=2)
    assert board.put_project("halka", stages=["Fikir"])["current"] is None
    board.put_project("halka", stages=["a", "b", "c"], current=2)
    assert board.put_project("halka", stages=["a", "b", "c", "d"])["current"] == 2


def test_a_proof_is_kept_and_given_back(board, tmp_path):
    pid = board.add_proof(PNG, "image/png")
    assert len(pid) == 16 and board.proof(pid) == (PNG, "image/png")
    assert (tmp_path / "data" / "board" / "proofs" / pid).read_bytes() == PNG


@pytest.mark.parametrize("data,mime", [(b"", "image/png"), (PNG, "image/gif"), (b"plain text", "image/png"),
                                       (PNG + b"0" * MAX_PROOF_BYTES, "image/png"), (PNG, "image/jpeg")])
def test_a_bad_proof_is_refused_and_no_file_is_written(board, tmp_path, data, mime):
    with pytest.raises(BoardError):
        board.add_proof(data, mime)
    assert list((tmp_path / "data" / "board" / "proofs").iterdir()) == []


@pytest.mark.parametrize("pid", ["", "nope", "../../token", "0" * 16])
def test_an_unknown_proof_is_none(board, pid):
    assert board.proof(pid) is None


def test_the_record_survives_reopening(tmp_path):
    a = Board(tmp_path / "data"); a.put_project("halka", name="Halka"); a.close()
    b = Board(tmp_path / "data")
    assert b.project("halka")["name"] == "Halka" and b.rev() == 1
    b.close()


@pytest.mark.parametrize("slug", ["  ", None])
def test_a_sheet_without_a_project_name_is_refused(board, slug):
    with pytest.raises(BoardError) as e:
        board.put_project(slug)
    assert "project" in str(e.value) and board.projects() == []


def test_the_summary_counts_without_writing(board, tmp_path):
    from council.board.store import summary
    board.put_project("havuz")
    board.start("0a1b2c3d", "havuz", "a topic")
    board.add_proof(PNG, "image/png")
    assert summary(tmp_path / "data") == {"projects": 1, "open": 1, "proofs": 1}  # the board is still open here


def test_the_summary_of_a_folder_without_a_board_creates_nothing(tmp_path):
    from council.board.store import summary
    assert summary(tmp_path / "nothing") is None and not (tmp_path / "nothing").exists()
    (tmp_path / "empty").mkdir()
    assert summary(tmp_path / "empty") is None and list((tmp_path / "empty").iterdir()) == []


def test_a_helper_seen_before_the_paper_survives_reopening(tmp_path):
    a = Board(tmp_path / "data", clock=lambda: 1000.0)
    a.signal("0a1b2c3d", kind="delegate", helper={"id": "h1", "family": "claude", "state": "start"})
    a.close()
    b = Board(tmp_path / "data", clock=lambda: 1010.0)
    assert [one["started"] for one in b.start("0a1b2c3d", "halka", "konu")["helpers"]] == [1000.0]
    b.close()


def test_a_board_written_before_early_helpers_opens_and_keeps_them(tmp_path):
    import sqlite3
    a = Board(tmp_path / "data"); a.put_project("halka", name="Halka"); a.close()
    db = sqlite3.connect(tmp_path / "data" / "board.sqlite3")
    db.execute("DROP TABLE early_helpers"); db.commit(); db.close()
    b = Board(tmp_path / "data", clock=lambda: 1000.0)
    b.signal("0a1b2c3d", helper={"id": "h1", "family": "claude", "state": "start"})
    assert b.project("halka")["name"] == "Halka" and len(b.start("0a1b2c3d", "halka", "konu")["helpers"]) == 1
    b.close()


def test_helpers_seen_before_a_paper_that_never_comes_are_forgotten(tmp_path):
    clock = {"t": 1000.0}
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    b.signal("0a1b2c3d", helper={"id": "h1", "family": "claude", "state": "start"})  # its end is lost
    clock["t"] = 1000.0 + 7 * 86400 + 1
    b.signal("ffffffff", helper={"id": "h2", "family": "claude", "state": "start"})
    assert b.start("0a1b2c3d", "halka", "konu")["helpers"] == []
    b.close()

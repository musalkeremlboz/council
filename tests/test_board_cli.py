import pytest
from council import cli
from council.board import api

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


@pytest.fixture
def data(tmp_path):
    from council.store import Store
    d = tmp_path / "data"
    Store(d).index.db.close()
    return d


def test_on_off_and_status(data, capsys):
    assert cli.main(["--data", str(data), "board", "status"]) == 0 and "board: off" in capsys.readouterr().out
    assert cli.main(["--data", str(data), "board", "on"]) == 0 and api.enabled(data)
    assert "restart" in capsys.readouterr().out
    assert cli.main(["--data", str(data), "board", "on"]) == 0  # twice is fine
    assert cli.main(["--data", str(data), "board", "status"]) == 0 and "board: on" in capsys.readouterr().out
    assert cli.main(["--data", str(data), "board", "off"]) == 0 and not api.enabled(data)


def test_status_counts_what_the_board_holds_without_creating_anything(data, capsys):
    api.set_enabled(data, True)
    assert cli.main(["--data", str(data), "board", "status"]) == 0
    assert "projects: 0" in capsys.readouterr().out
    assert not (data / "board.sqlite3").exists() and not (data / "board").exists()


@pytest.mark.parametrize("action", ["on", "off", "status"])
def test_the_switch_needs_a_memory(tmp_path, capsys, action):
    assert cli.main(["--data", str(tmp_path / "nothing"), "board", action]) == 2
    assert "no memory at" in capsys.readouterr().err and not (tmp_path / "nothing").exists()


def test_proof_uploads_and_prints_the_ids(tmp_path, monkeypatch, capsys):
    sent = []
    monkeypatch.setattr("council.hook.load_config", lambda: {"url": "https://m.example", "token": "t"})
    monkeypatch.setattr(api, "upload", lambda cfg, data, mime, timeout=20.0: sent.append((cfg["url"], mime, len(data))) or f"id{len(sent)}")
    a, b = tmp_path / "a.png", tmp_path / "b.jpg"
    a.write_bytes(PNG); b.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 32)
    assert cli.main(["--data", str(tmp_path / "none"), "board", "proof", str(a), str(b)]) == 0
    assert capsys.readouterr().out.split() == ["id1", "id2"]
    assert sent == [("https://m.example", "image/png", len(PNG)), ("https://m.example", "image/jpeg", 36)]
    assert not (tmp_path / "none").exists()


@pytest.mark.parametrize("body,word", [(b"", "empty"), (b"just text", "PNG"), (PNG + b"0" * 300_000, "shrink")])
def test_proof_refuses_before_sending(tmp_path, monkeypatch, capsys, body, word):
    monkeypatch.setattr("council.hook.load_config", lambda: {"url": "https://m.example", "token": "t"})
    monkeypatch.setattr(api, "upload", lambda *a, **k: pytest.fail("nothing may be sent"))
    f = tmp_path / "x.png"; f.write_bytes(body)
    assert cli.main(["board", "proof", str(f)]) == 1
    err = capsys.readouterr().err
    assert "x.png" in err and word in err


def test_proof_reports_a_missing_file_and_a_server_refusal(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("council.hook.load_config", lambda: {"url": "https://m.example", "token": "t"})
    assert cli.main(["board", "proof", str(tmp_path / "yok.png")]) == 1 and "yok.png" in capsys.readouterr().err

    def refuse(*a, **k):
        raise OSError("the board is off on that server")
    monkeypatch.setattr(api, "upload", refuse)
    f = tmp_path / "a.png"; f.write_bytes(PNG)
    assert cli.main(["board", "proof", str(f)]) == 1 and "board is off" in capsys.readouterr().err


def test_proof_without_a_client_configuration_says_so(tmp_path, monkeypatch, capsys):
    def missing():
        raise FileNotFoundError("config.json")
    monkeypatch.setattr("council.hook.load_config", missing)
    monkeypatch.setattr(api, "upload", lambda *a, **k: pytest.fail("nothing may be sent"))
    f = tmp_path / "a.png"; f.write_bytes(PNG)
    assert cli.main(["board", "proof", str(f)]) == 1
    assert "not connected to a memory" in capsys.readouterr().err


def test_a_refusal_keeps_the_ids_already_printed(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("council.hook.load_config", lambda: {"url": "https://m.example", "token": "t"})
    answers = iter(["id1", OSError("down")])

    def upload(*a, **k):
        answer = next(answers)
        if isinstance(answer, OSError):
            raise answer
        return answer
    monkeypatch.setattr(api, "upload", upload)
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    a.write_bytes(PNG); b.write_bytes(PNG)
    assert cli.main(["board", "proof", str(a), str(b)]) == 1
    out = capsys.readouterr()
    assert out.out.split() == ["id1"] and "b.png" in out.err and "down" in out.err


@pytest.mark.parametrize("on", [True, False])
def test_status_says_when_the_board_file_cannot_be_read(data, capsys, on):
    api.set_enabled(data, on)
    (data / "board.sqlite3").write_bytes(b"this is not a database" * 50)
    assert cli.main(["--data", str(data), "board", "status"]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"board: {'on' if on else 'off'} (the board file cannot be read: ") and "projects" not in out


def test_the_summary_of_a_broken_board_says_why(tmp_path):
    from council.board.rules import BoardError
    from council.board.store import summary
    (tmp_path / "board.sqlite3").write_bytes(b"this is not a database" * 50)
    with pytest.raises(BoardError) as e:
        summary(tmp_path)
    assert str(e.value)


@pytest.mark.parametrize("cfg,missing", [({"url": "https://m.example", "token_file": "/no/such/token"}, "token"),
                                         ({"token": "s3cret-t0ken"}, "url"),
                                         ({"url": "https://m.example"}, "token")])
def test_proof_with_an_incomplete_connection_sends_nothing(tmp_path, monkeypatch, capsys, cfg, missing):
    monkeypatch.setattr("council.hook.load_config", lambda: cfg)
    monkeypatch.setattr(api, "upload", lambda *a, **k: pytest.fail("nothing may be sent"))
    f = tmp_path / "a.png"; f.write_bytes(PNG)
    assert cli.main(["board", "proof", str(f)]) == 1
    err = capsys.readouterr().err
    assert "connection to the memory is incomplete" in err and missing in err
    assert "a.png" not in err and "s3cret-t0ken" not in err


def test_proof_when_the_server_gives_no_id(tmp_path, monkeypatch, capsys):
    import io
    import urllib.request
    monkeypatch.setattr("council.hook.load_config", lambda: {"url": "https://m.example", "token": "t"})

    class Answer(io.BytesIO):
        def __enter__(self):
            return self

    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: Answer(b"{}"))
    f = tmp_path / "a.png"; f.write_bytes(PNG)
    assert cli.main(["board", "proof", str(f)]) == 1
    assert "the server gave no id" in capsys.readouterr().err
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: Answer(b"<html>"))
    assert cli.main(["board", "proof", str(f)]) == 1
    assert "the server gave no id" in capsys.readouterr().err

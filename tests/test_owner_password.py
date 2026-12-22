"""The owner's password file: written whole or not at all, readable only by its owner, never quoted back."""
import json
import stat
import sys
from pathlib import Path

import pytest

from council.oauth import hash_password

NEW = "yepyeni-sifre-456"


def test_a_write_that_fails_leaves_the_old_file_whole_and_no_temporary_file(tmp_path, monkeypatch):
    import os

    from council import oauth

    owner = tmp_path / "owner.json"
    owner.write_text(json.dumps(hash_password("dogru-sifre-123")))
    before = owner.read_bytes()

    def refuse(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(OSError):
        oauth.write_owner(tmp_path, NEW)
    monkeypatch.undo()
    assert owner.read_bytes() == before and [p.name for p in tmp_path.iterdir()] == ["owner.json"]


def test_the_command_refuses_a_password_that_is_too_short(tmp_path, monkeypatch):
    import getpass

    from council import cli, oauth

    monkeypatch.setattr(oauth, "MIN_PASSWORD", 12)
    answers = iter(["on-bir-harf"] * 2)
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": next(answers))
    assert cli.main(["--data", str(tmp_path / "d"), "set-password"]) == 1
    answers = iter(["on-iki-harfl"] * 2)
    assert cli.main(["--data", str(tmp_path / "d"), "set-password"]) == 0
    assert oauth.check_password("on-iki-harfl", json.loads((tmp_path / "d" / "owner.json").read_text()))


def test_hashing_and_checking_never_raise_with_a_character_of_the_password(tmp_path, monkeypatch, capsys):
    import getpass

    from council import cli, oauth

    with pytest.raises(ValueError) as raised:
        oauth.hash_password("abcdefghij\ud800")
    assert "ud800" not in repr(raised.value) and "\ud800" not in str(raised.value) and "position" not in str(raised.value)
    assert raised.value.__cause__ is None and raised.value.__context__ is None  # no UnicodeEncodeError behind it
    assert oauth.check_password("x\udfff", oauth.hash_password("dogru-sifre-123")) is False
    answers = iter(["abcdefghij\ud800"] * 2)
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": next(answers))
    assert cli.main(["--data", str(tmp_path / "d"), "set-password"]) == 1
    assert "ud800" not in capsys.readouterr().err and not (tmp_path / "d" / "owner.json").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX owners only")
def test_a_new_owner_file_takes_the_old_files_owner_and_group_before_it_takes_its_place(tmp_path, monkeypatch):
    import os

    from council import oauth
    from council.oauth import check_password

    data = tmp_path / "data"
    data.mkdir()
    owner = data / "owner.json"
    owner.write_text(json.dumps(hash_password("dogru-sifre-123")))
    old = owner.stat()
    calls, replaced = [], []
    real_replace = os.replace

    def chown(path, uid, gid):
        calls.append((Path(path).name, uid, gid, bool(replaced)))

    def replace(src, dst):
        replaced.append(Path(src).name)
        real_replace(src, dst)

    monkeypatch.setattr(os, "chown", chown, raising=False)
    monkeypatch.setattr(os, "replace", replace)
    oauth.write_owner(data, NEW)
    assert len(calls) == 1
    name, uid, gid, after = calls[0]
    assert (uid, gid) == (old.st_uid, old.st_gid) and name == replaced[0] and not after
    assert check_password(NEW, json.loads(owner.read_text()))

    def refuse(path, uid, gid):
        raise PermissionError("not root")

    monkeypatch.setattr(os, "chown", refuse)
    oauth.write_owner(data, "ucuncu-sifre-789")                      # the write goes on with the file as it is
    assert check_password("ucuncu-sifre-789", json.loads(owner.read_text()))
    assert stat.S_IMODE(owner.stat().st_mode) == 0o600
    monkeypatch.delattr(os, "chown")                                 # a platform without chown
    oauth.write_owner(data, "dorduncu-sifre-0")
    assert check_password("dorduncu-sifre-0", json.loads(owner.read_text()))
    assert sorted(p.name for p in data.iterdir()) == ["owner.json"]


def test_a_first_owner_file_has_no_old_owner_to_copy(tmp_path, monkeypatch):
    import os

    from council import oauth

    data = tmp_path / "data"
    data.mkdir()
    calls = []
    monkeypatch.setattr(os, "chown", lambda *a: calls.append(a), raising=False)
    oauth.write_owner(data, NEW)
    assert calls == [] and (data / "owner.json").exists()

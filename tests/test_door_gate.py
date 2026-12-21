import json

import pytest

from council import oauth
from council.door import SESSION_TTL, Gate

PASSWORD = "dogru-sifre-123"


@pytest.fixture
def gate(tmp_path):
    (tmp_path / "owner.json").write_text(json.dumps(oauth.hash_password(PASSWORD)))
    g = Gate(tmp_path)
    yield g
    g.close()


def test_a_session_ends_after_twelve_hours_and_when_the_owner_signs_out(gate):
    first, second = gate.sign_in(PASSWORD, now=1000.0), gate.sign_in(PASSWORD, now=1000.0)
    assert gate.valid(first, now=1000.0 + SESSION_TTL - 1)
    gate.sign_out(first)
    assert not gate.valid(first, now=1001.0) and gate.valid(second, now=1001.0)
    assert not gate.valid(second, now=1000.0 + SESSION_TTL + 1)
    assert not gate.valid("", now=1.0) and not gate.valid("uydurma", now=1.0)


def test_five_wrong_passwords_lock_the_door_for_fifteen_minutes_even_after_a_restart(gate, tmp_path):
    for i in range(5):
        assert gate.sign_in("yanlis", now=1000.0 + i) is None
    again = Gate(tmp_path)
    try:
        assert again.locked(now=1010.0) and again.sign_in(PASSWORD, now=1010.0) is None
        assert again.sign_in(PASSWORD, now=1005.0 + oauth.FAILURE_WINDOW) is not None
    finally:
        again.close()


def test_a_new_owner_password_ends_every_open_session(gate, tmp_path):
    token = gate.sign_in(PASSWORD, now=1.0)
    oauth.write_owner(tmp_path, "yepyeni-sifre-9")
    assert not gate.valid(token, now=2.0)
    assert gate.sign_in(PASSWORD, now=3.0) is None and gate.sign_in("yepyeni-sifre-9", now=4.0)


def test_no_password_set_opens_nothing_and_tokens_are_never_stored(gate, tmp_path):
    token = gate.sign_in(PASSWORD)
    assert token.encode() not in (tmp_path / "panel.sqlite3").read_bytes()
    (tmp_path / "owner.json").unlink()
    assert not gate.configured() and gate.sign_in("") is None and not gate.locked()
    assert not gate.valid(token)


def test_a_password_that_cannot_be_utf8_is_only_wrong(gate):
    assert gate.sign_in("x\udfff") is None and not gate.valid("x\udfff")

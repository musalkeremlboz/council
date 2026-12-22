"""`council door`: the owner's sign-in for a page a reverse proxy protects. It shows no memory."""
import sqlite3

import pytest
from starlette.testclient import TestClient

from council import cli
from council.door import build
from council.store import Store

PASSWORD = "dogru-sifre-123"


@pytest.fixture
def make_door(owner_data):
    made = []

    def make(**options):
        app = build(owner_data, **options)
        client = TestClient(app, base_url="http://127.0.0.1:8766", follow_redirects=False)
        made.append((app, client))
        return client

    yield make
    for app, client in made:
        client.close()
        app.state.gate.close()


@pytest.fixture
def door(make_door):
    return make_door()


def sign_in(client, password=PASSWORD, **kw):
    return client.post("/panel/login", data={"password": password}, **kw)


@pytest.mark.parametrize("url", ["/panel/check", "/panel/api/settings"])
def test_the_proxy_is_told_no_until_the_owner_signs_in_and_again_after_signing_out(door, url):
    assert door.get(url).status_code == 401
    assert sign_in(door).status_code == 303
    assert door.get(url).status_code == 200
    assert door.post("/panel/logout").status_code == 303
    assert door.get(url).status_code == 401


def test_the_cookie_is_closed_to_scripts_and_other_sites_and_secure_behind_https(door):
    cookie = sign_in(door).headers["set-cookie"].lower()
    assert all(part in cookie for part in ("council_panel=", "httponly", "samesite=strict", "path=/panel"))
    assert "secure" not in cookie
    assert "secure" in sign_in(door, headers={"X-Forwarded-Proto": "https"}).headers["set-cookie"].lower()


def test_a_wrong_password_shows_the_form_again_and_five_lock_the_door(door):
    for _ in range(5):
        r = sign_in(door, "yanlis")
        assert r.status_code == 401 and "<form" in r.text and "yanlis" not in r.text
    assert sign_in(door).status_code == 429


def test_signing_in_leads_to_the_protected_page_when_one_is_named(make_door):
    named = make_door(open_path="/panel/masa/")
    r = sign_in(named)
    assert r.status_code == 303 and r.headers["location"] == "/panel/"
    assert named.get("/panel/").headers["location"] == "/panel/masa/"
    assert named.get("/panel/login").headers["location"] == "/panel/"


def test_without_a_named_page_the_signed_in_owner_can_only_sign_out(door):
    assert door.get("/panel/").headers["location"] == "/panel/login"
    sign_in(door)
    page = door.get("/panel/")
    assert page.status_code == 200 and 'action="/panel/logout"' in page.text


@pytest.mark.parametrize("path", ["//evil.example/", "https://evil.example/", "masa", "/\\evil.example"])
def test_the_protected_page_is_on_this_site(owner_data, path):
    with pytest.raises(ValueError):
        build(owner_data, open_path=path)


def test_a_form_from_another_site_is_refused(door):
    for origin in ("https://baska.example", "null"):
        r = sign_in(door, headers={"Origin": origin})
        assert r.status_code == 403 and "set-cookie" not in r.headers
    assert sign_in(door, headers={"Origin": "http://127.0.0.1:8766"}).status_code == 303


def test_every_answer_is_closed_to_frames_search_engines_and_caches(door):
    for r in (door.get("/panel/login"), door.get("/panel/check"), sign_in(door)):
        h = r.headers
        assert "frame-ancestors 'none'" in h["content-security-policy"] and "noindex" in h["x-robots-tag"]
        assert h["cache-control"] == "no-store" and h["referrer-policy"] == "same-origin"
        assert h["x-content-type-options"] == "nosniff"


def test_the_page_speaks_the_visitors_language(door):
    assert "Sahip şifresi" in door.get("/panel/login", headers={"Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"}).text
    assert "Owner password" in door.get("/panel/login", headers={"Accept-Language": "en-US,en;q=0.9,tr;q=0.8"}).text


def test_no_page_or_section_of_the_old_panel_is_left(door):
    sign_in(door)
    for section in ("workshop", "schema", "today", "health", "map", "notes", "releases", "recall", "pulse"):
        assert door.get(f"/panel/api/{section}").status_code == 404
    assert door.post("/panel/api/workshop/action", json={"id": "all", "action": "open"}).status_code in (404, 405)


def test_a_busy_database_is_a_plain_503_not_a_traceback(door, monkeypatch):
    def busy(*_a, **_k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(door.app.state.gate, "valid", busy)
    r = door.get("/panel/check")
    assert r.status_code == 503 and "Traceback" not in r.text


@pytest.mark.parametrize("base,norm", [("/", ""), ("/panel/", "/panel"), ("ic/panel", "/ic/panel")])
def test_the_base_path_can_be_anything(make_door, base, norm):
    client = make_door(base_path=base)
    assert client.get(norm + "/").headers["location"] == norm + "/login"
    r = client.post(norm + "/login", data={"password": PASSWORD})
    assert r.headers["location"] == norm + "/" and f"path={norm or '/'}" in r.headers["set-cookie"].lower()
    assert client.get(norm + "/check").status_code == 200


def test_without_an_owner_password_the_command_says_how_to_set_one(tmp_path, capsys):
    data = tmp_path / "data"
    Store(data).index.db.close()
    assert cli.main(["--data", str(data), "door"]) == 2
    assert "council set-password" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["panel", "workshop"])
def test_the_panel_commands_are_gone(command):
    with pytest.raises(SystemExit):
        cli.main([command])

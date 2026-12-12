"""The sign-in page a connector's owner approves on: what each way of sending the form does."""
import asyncio
import json
from urllib.parse import parse_qs, urlparse

import pytest
from mcp.server.auth.provider import AuthorizationParams
from mcp.shared.auth import OAuthClientInformationFull
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from council.oauth import OwnerOAuthProvider, hash_password

PASSWORD = "dogru-sifre-123"
CALLBACK = "https://claude.ai/api/mcp/auth_callback"


@pytest.fixture
def door(tmp_path):
    (tmp_path / "owner.json").write_text(json.dumps(hash_password(PASSWORD)))
    provider = OwnerOAuthProvider(tmp_path, "https://memory.example", "t0k")
    client = OAuthClientInformationFull(client_id="c1", redirect_uris=[CALLBACK], client_name="Claude")
    asyncio.run(provider.register_client(client))

    def ask() -> str:
        params = AuthorizationParams(state="s1", scopes=[], code_challenge="x" * 43, redirect_uri=CALLBACK,
                                     redirect_uri_provided_explicitly=True)
        return parse_qs(urlparse(asyncio.run(provider.authorize(client, params))).query)["req"][0]

    app = Starlette(routes=[Route("/login", provider.login_page, methods=["GET", "POST"])])
    with TestClient(app, base_url="https://memory.example", follow_redirects=False) as c:
        yield c, ask
    provider.db.close()


def answer(response) -> dict:
    assert response.status_code == 302
    assert response.headers["location"].startswith(CALLBACK)
    return {k: v[0] for k, v in parse_qs(urlparse(response.headers["location"]).query).items()}


def test_approve_button_with_the_password_returns_a_code(door):
    c, ask = door
    out = answer(c.post("/login", data={"req": ask(), "password": PASSWORD, "action": "approve"}))
    assert out["code"] and out["state"] == "s1" and "error" not in out


def test_enter_in_the_password_field_approves(door):
    """Enter, or a password manager submitting the form itself, names no button."""
    c, ask = door
    out = answer(c.post("/login", data={"req": ask(), "password": PASSWORD}))
    assert out["code"] and "error" not in out


def test_deny_button_denies_even_with_the_right_password(door):
    c, ask = door
    rid = ask()
    out = answer(c.post("/login", data={"req": rid, "password": PASSWORD, "action": "deny"}))
    assert out == {"error": "access_denied", "state": "s1"}
    assert c.post("/login", data={"req": rid, "password": PASSWORD, "action": "approve"}).status_code == 400  # used up


@pytest.mark.parametrize("fields", [{}, {"action": "approve"}, {"password": "yanlis"}, {"password": "yanlis", "action": "approve"}])
def test_nothing_is_approved_without_the_right_password(door, fields):
    c, ask = door
    r = c.post("/login", data={"req": ask(), **fields})
    assert r.status_code == 401 and "Wrong password" in r.text and "location" not in r.headers


def test_approve_is_the_button_enter_presses(door):
    """A browser submits with the form's first button on Enter: it must be Approve, never Deny."""
    c, ask = door
    page = c.get("/login", params={"req": ask()}).text
    assert 0 < page.index('value="approve"') < page.index('value="deny"')

"""`council door`: the owner's sign-in for a page that sits behind the user's own reverse proxy.

The proxy asks ``<base>/check`` before every request of the protected page: 200 means the owner is signed in, 401
means they are not. The door knows the owner password and its own sessions, and shows nothing of the memory.
``<base>/api/settings`` is the same check under the address proxies were set up with up to 0.5."""
from __future__ import annotations

import hashlib
import html
import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from starlette.routing import Route

from .oauth import FAILURE_WINDOW, MAX_FAILURES, check_password, page_html

SESSION_TTL = 12 * 3600
COOKIE = "council_panel"  # this name and panel.sqlite3 are what running installations already have
CSP = ("default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")

TEXTS = {
    "tr": {"password": "Sahip şifresi", "sign_in": "Giriş yap", "wrong": "Şifre yanlış.", "in": "Giriş yapıldı.",
           "sign_out": "Çıkış yap", "locked": "Çok fazla yanlış deneme. {n} dakika sonra yeniden dene.",
           "unset": "Önce sahip şifresini belirle: council set-password", "busy": "Birazdan yeniden dene."},
    "en": {"password": "Owner password", "sign_in": "Sign in", "wrong": "Wrong password.", "in": "You are signed in.",
           "sign_out": "Sign out", "locked": "Too many wrong attempts. Try again in {n} minutes.",
           "unset": "Set the owner password first: council set-password", "busy": "Try again in a moment."},
}


class Gate:
    """Sessions of the owner and a lock after repeated wrong passwords. Both survive a restart."""

    def __init__(self, data_dir: Path):
        self.data = Path(data_dir)
        self._lock = threading.Lock()
        self.db = sqlite3.connect(self.data / "panel.sqlite3", check_same_thread=False, timeout=10)
        with self._lock, self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS sessions (hash TEXT PRIMARY KEY, expires REAL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS failures (ts REAL)")

    def _owner(self) -> bytes | None:
        try:
            return (self.data / "owner.json").read_bytes()
        except OSError:
            return None

    def configured(self) -> bool:
        return self._owner() is not None

    def _hash(self, token: str) -> str:
        """Bound to the password record: a new owner password ends every session opened with the old one."""
        return hashlib.sha256((self._owner() or b"") + token.encode("utf-8", "replace")).hexdigest()

    def _prune(self, now: float) -> None:
        self.db.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
        self.db.execute("DELETE FROM failures WHERE ts <= ?", (now - FAILURE_WINDOW,))

    def _locked(self) -> bool:
        return self.db.execute("SELECT COUNT(*) FROM failures").fetchone()[0] >= MAX_FAILURES

    def locked(self, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        with self._lock, self.db:
            self._prune(now)
            return self._locked()

    def _check(self, password: str) -> bool:
        try:
            return check_password(password, json.loads(self._owner() or b""))
        except (ValueError, KeyError, TypeError):  # never logged: a password cannot leak from here
            return False

    def sign_in(self, password: str, now: float | None = None) -> str | None:
        now = time.time() if now is None else now
        with self._lock, self.db:
            self._prune(now)
            if not self.configured() or self._locked():
                return None
            if not self._check(password):
                self.db.execute("INSERT INTO failures (ts) VALUES (?)", (now,))
                return None
            token = secrets.token_urlsafe(32)
            self.db.execute("INSERT INTO sessions (hash, expires) VALUES (?, ?)", (self._hash(token), now + SESSION_TTL))
            return token

    def valid(self, token: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        if not token:
            return False
        with self._lock, self.db:
            self._prune(now)
            digest = self._hash(token)
            rows = self.db.execute("SELECT hash FROM sessions").fetchall()
            return any([secrets.compare_digest(stored, digest) for (stored,) in rows])

    def sign_out(self, token: str) -> None:
        with self._lock, self.db:
            self.db.execute("DELETE FROM sessions WHERE hash = ?", (self._hash(token),))

    def close(self) -> None:
        with self._lock:
            self.db.close()


class _Headers(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method == "POST" and origin and urlsplit(origin).netloc != request.headers.get("host", ""):
            response: Response = PlainTextResponse("forbidden", status_code=403)
        else:
            response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"  # under no-referrer a browser posts its own form with "Origin: null"
        response.headers["Cache-Control"] = "no-store"
        return response


def _words(request: Request) -> dict:
    first = request.headers.get("accept-language", "").split(",")[0].strip().lower()
    return TEXTS["tr" if first.split(";")[0].split("-")[0] == "tr" else "en"]


def build(data_dir, base_path: str = "/panel", open_path: str = "") -> Starlette:
    """``open_path`` is the protected page: where the owner goes after signing in."""
    if open_path and (not open_path.startswith("/") or open_path.startswith("//") or "\\" in open_path):
        raise ValueError("the protected page must be a path on this site, such as /panel/page/")
    base = "/" + base_path.strip("/") if base_path.strip("/") else ""
    gate = Gate(Path(data_dir))

    def signed_in(request: Request) -> bool:
        return gate.valid(request.cookies.get(COOKIE, ""))

    def go(path: str) -> RedirectResponse:
        return RedirectResponse(path, status_code=303)

    def form(request: Request, error: str = "", status: int = 200) -> HTMLResponse:
        t = _words(request)
        note = f'<p class="err" role="alert">{html.escape(error)}</p>' if error else ""
        return HTMLResponse(page_html(
            f'<h1>COUNCIL</h1>{note}<form method="post" action="{html.escape(base)}/login">'
            f'<p><label for="password">{t["password"]}</label></p>'
            '<input id="password" name="password" type="password" autocomplete="current-password" autofocus required>'
            f'<div class="row"><button class="go">{t["sign_in"]}</button></div></form>'), status)

    async def index(request: Request):
        if not signed_in(request):
            return go(base + "/login")
        if open_path:
            return go(open_path)
        t = _words(request)
        return HTMLResponse(page_html(
            f'<h1>COUNCIL</h1><p>{t["in"]}</p><form method="post" action="{html.escape(base)}/logout">'
            f'<div class="row"><button>{t["sign_out"]}</button></div></form>'))

    async def login_page(request: Request):
        return go(base + "/") if signed_in(request) else form(request)

    async def login(request: Request):
        t = _words(request)
        if not gate.configured():
            return PlainTextResponse(t["unset"], status_code=503)
        if gate.locked():
            return form(request, t["locked"].format(n=FAILURE_WINDOW // 60), 429)
        password = (await request.form()).get("password", "")
        token = gate.sign_in(password if isinstance(password, str) else "")
        if token is None:
            return form(request, t["wrong"], 401)
        response = go(base + "/")
        secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").lower() == "https"
        response.set_cookie(COOKIE, token, max_age=SESSION_TTL, path=base or "/", httponly=True,
                            samesite="strict", secure=secure)
        return response

    async def logout(request: Request):
        if token := request.cookies.get(COOKIE, ""):
            gate.sign_out(token)
        response = go(base + "/login")
        response.delete_cookie(COOKIE, path=base or "/", httponly=True, samesite="strict")
        return response

    async def check(request: Request):
        return JSONResponse({"ok": True}) if signed_in(request) else JSONResponse({"error": "signed_out"}, status_code=401)

    async def busy(request: Request, exc: Exception):
        return PlainTextResponse(_words(request)["busy"], status_code=503)

    routes = [
        Route(base + "/", index),
        Route(base + "/login", login_page, methods=["GET"]),
        Route(base + "/login", login, methods=["POST"]),
        Route(base + "/logout", logout, methods=["POST"]),
        Route(base + "/check", check),
        Route(base + "/api/settings", check),
    ]
    if base:
        routes.insert(0, Route(base, index))
    app = Starlette(routes=routes, middleware=[Middleware(_Headers)], exception_handlers={sqlite3.OperationalError: busy})
    app.state.gate = gate
    return app

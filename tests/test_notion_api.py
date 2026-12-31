import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from council.notion_api import Client, NotionError, Stopped, Unsure

KEY = "ntn_topsecret"


@pytest.fixture
def server():
    answers, seen = [], []

    class Handler(BaseHTTPRequestHandler):
        def do(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            seen.append((self.command, self.path, dict(self.headers), body))
            status, headers, out = answers.pop(0)
            if status is None:
                self.connection.close()
                return
            raw = json.dumps(out).encode()
            self.send_response(status)
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        do_GET = do_POST = do_PATCH = do

        def log_message(self, *a):
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    client = Client(KEY, base=f"http://127.0.0.1:{http.server_port}", gap=0)
    client.waits = []
    client._pause = lambda s: client.waits.append(s) if s > 0 else None
    yield client, answers, seen
    http.shutdown()
    http.server_close()


def bad(status, code, headers=None, **extra):
    return status, headers or {}, {"object": "error", "status": status, "code": code, "message": f"about {KEY}", **extra}


def test_headers_and_body(server):
    client, answers, seen = server
    answers.append((200, {}, {"id": "x"}))
    assert client.call("POST", "/v1/pages", {"a": "ğ"}) == {"id": "x"}
    method, path, headers, body = seen[0]
    assert headers["Authorization"] == f"Bearer {KEY}" and headers["Notion-Version"] == "2026-12-01"
    assert json.loads(body) == {"a": "ğ"}


def test_it_waits_as_long_as_it_is_told(server):
    client, answers, _ = server
    answers += [bad(429, "rate_limited", {"Retry-After": "7"}), bad(529, "service_overload", {"Retry-After": "3"}), (200, {}, {})]
    client.call("POST", "/v1/pages", {}, repeat=False)  # refused, so not carried out: safe to send again
    assert client.waits == [7, 3]


def test_a_block_is_not_retried(server):
    client, answers, seen = server
    answers.append(bad(429, "rate_limited", additional_data={"rate_limit_reason": "public_api_request_blocked"}))
    with pytest.raises(NotionError):
        client.call("GET", "/v1/users/me")
    assert len(seen) == 1


@pytest.mark.parametrize("answer", [bad(503, "service_unavailable"), (None, {}, None)])
def test_a_write_with_an_unknown_end_is_not_repeated(server, answer):
    client, answers, seen = server
    answers += [answer, (200, {}, {"ok": 1})]
    with pytest.raises(Unsure):
        client.call("POST", "/v1/pages", {}, repeat=False)
    assert len(seen) == 1
    answers.insert(0, answer)
    assert client.call("GET", "/v1/users/me") == {"ok": 1}


def test_errors_never_carry_the_key_or_notions_text(server):
    client, answers, _ = server
    for status, code in ((400, "validation_error"), (401, "unauthorized"), (403, "restricted_resource"), (404, "object_not_found")):
        answers.append(bad(status, code))
        with pytest.raises(NotionError) as e:
            client.call("GET", "/v1/users/me")
        assert KEY not in str(e.value) and e.value.code == code and e.value.status == status


def test_a_redirect_is_not_followed(server):
    client, answers, seen = server
    answers.append((302, {"Location": "http://127.0.0.1:1/"}, {}))
    with pytest.raises(NotionError):
        client.call("GET", "/v1/users/me")
    assert len(seen) == 1


def test_stop_ends_a_wait():
    stop = threading.Event()
    stop.set()
    with pytest.raises(Stopped):
        Client(KEY, stop).call("GET", "/v1/users/me")

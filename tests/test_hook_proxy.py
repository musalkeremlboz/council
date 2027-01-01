"""The hook gets through a proxy that refuses a tunnel whose request does not name the server in ``Host``.

Python 3.12 names it by itself; the hook runs on the computer's own ``python3``, which may be older (3.9 on macOS)."""

import socket
import threading

import pytest

from council import hook


class Proxy:
    """Takes one tunnel request, keeps it, and refuses it: 503 without ``Host``, 502 with it."""

    def __init__(self):
        self.server = socket.create_server(("127.0.0.1", 0))
        self.asked = ""
        self.thread = threading.Thread(target=self.answer, daemon=True)
        self.thread.start()

    def answer(self):
        conn, _ = self.server.accept()
        with conn:
            while "\r\n\r\n" not in self.asked:
                self.asked += conn.recv(4096).decode("ascii")
            named = any(line.lower().startswith("host:") for line in self.asked.split("\r\n"))
            conn.sendall(b"HTTP/1.1 502 Named\r\n\r\n" if named else b"HTTP/1.1 503 Fail\r\n\r\n")


@pytest.fixture
def proxy(monkeypatch):
    p = Proxy()
    for name in ("no_proxy", "NO_PROXY", "HTTPS_PROXY", "https_proxy"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("https_proxy", f"http://127.0.0.1:{p.server.getsockname()[1]}")
    yield p
    p.server.close()


@pytest.mark.parametrize("url, server", [
    ("https://memory.example", "memory.example:443"),
    ("https://memory.example:8443", "memory.example:8443"),
])
def test_the_request_to_the_proxy_names_the_server_once(proxy, url, server):
    with pytest.raises(OSError, match="502"):
        hook.fetch({"url": url, "token": "s3cr3t"}, {"mode": "start"}, timeout=5)
    proxy.thread.join(5)
    lines = proxy.asked.split("\r\n")
    assert lines[0].startswith("CONNECT ")
    assert [line for line in lines if line.lower().startswith("host:")] == [f"Host: {server}"]
    assert "s3cr3t" not in proxy.asked  # the token is for the memory alone

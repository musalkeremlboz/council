import json
import os
import sys
import types
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from council import openbot_api
from council.openbot_api import Door, OpenBotError

TOKEN = "tok-secret-1"


class FakeOpenBot:
    """A small OpenBot on 127.0.0.1: the endpoints the door uses, and switches for the odd days."""

    def __init__(self):
        self.token = TOKEN
        self.agents = [{"id": "agent-1", "name": "Hephaistos", "routines": []}]
        self.statuses: dict[str, list[str]] = {}  # delivery -> statuses handed out in turn, the last one stays
        self.answer = "tamam"
        self.error = None
        self.pending = {"prompts": [], "approvals": [], "browserTakeovers": []}
        self.bodies: list[dict] = []  # every POSTed body, retries included
        self.by_message_id: dict[str, str] = {}  # clientMessageId -> delivery: one message per id
        self.messages_queued = 0
        self.requests = 0
        self.unauthorized = 0
        self.refuse: tuple[int, dict] | None = None  # answer every POST with this
        self.restart_on_drop = True  # a drop also rewrites the files; False: they stay as they were
        self.redirect = False  # answer every GET with a 302
        self.fail_pending = False  # answer /pending with HTTP 500
        self.drop_first_post = False  # record the message, then drop the connection, as a restart would
        self.heal_on_401 = False  # on a wrong key, write the right one into the folder (OpenBot restarted)
        self.folder = None
        self.server = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def write_files(self, url_suffix="\n"):
        (self.folder / "url").write_text(self.url + url_suffix)
        (self.folder / "token").write_text(self.token + "\n")

    def restart(self):
        self.token = "tok-secret-2"
        self.write_files()


def make_handler(fake: FakeOpenBot):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body):
            raw = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def allowed(self) -> bool:
            fake.requests += 1
            if self.headers.get("Authorization") == f"Bearer {fake.token}":
                return True
            fake.unauthorized += 1
            if fake.heal_on_401:
                fake.restart()
            self.reply(401, {"error": "Unauthorized."})
            return False

        def do_GET(self):
            if not self.allowed():
                return
            if fake.redirect:
                self.send_response(302)
                self.send_header("Location", fake.url + "/elsewhere")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            parts = self.path.strip("/").split("/")
            if parts == ["v1", "agents"]:
                return self.reply(200, fake.agents)
            if len(parts) == 5 and parts[3] == "deliveries":
                queue = fake.statuses.get(parts[4], ["queued"])
                status = queue.pop(0) if len(queue) > 1 else queue[0]
                body = {"id": parts[4], "status": status, "turnId": "t1", "error": None, "answer": None}
                if status == "completed":
                    body["answer"] = fake.answer
                if status in ("failed", "interrupted", "cancelled"):
                    body["error"] = fake.error
                return self.reply(200, body)
            if len(parts) == 4 and parts[3] == "pending":
                if fake.fail_pending:
                    return self.reply(500, {"error": "boom"})
                return self.reply(200, fake.pending)
            self.reply(404, {"error": "Not found."})

        def do_POST(self):
            if not self.allowed():
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            fake.bodies.append(body)
            if fake.refuse:
                return self.reply(*fake.refuse)
            mid = body["clientMessageId"]
            if mid not in fake.by_message_id:
                fake.messages_queued += 1
                fake.by_message_id[mid] = f"d{fake.messages_queued}"
            if fake.drop_first_post:
                fake.drop_first_post = False
                if fake.restart_on_drop:
                    fake.restart()
                self.close_connection = True
                return  # nothing is written: the client sees the connection die
            agent_id = self.path.strip("/").split("/")[2]
            self.reply(200, {"messageId": "m1", "deliveries": [
                {"id": fake.by_message_id[mid], "recipientAgentId": agent_id, "status": "queued", "position": 1}]})

    return Handler


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "automation"
    path.mkdir()
    return path


@pytest.fixture
def fake(folder):
    fake = FakeOpenBot()
    fake.folder = folder
    fake.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(fake))
    threading.Thread(target=fake.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    fake.write_files(url_suffix="\n  ")  # the url file ends with a line break and spaces
    yield fake
    fake.server.shutdown()
    fake.server.server_close()


@pytest.fixture
def door(fake, folder):
    return Door(folder, wait=1.0, poll=0.05)


def test_lists_agents(door):
    assert door.agents() == [{"id": "agent-1", "name": "Hephaistos"}]


def test_send_waits_for_the_answer(door, fake):
    fake.statuses["d1"] = ["queued", "running", "completed"]
    fake.answer = "tamam"
    out = door.send("Hephaistos", "dene", sender="Claude Duet")
    assert out == {"status": "done", "agent": "Hephaistos", "delivery": "d1", "answer": "tamam"}
    assert fake.bodies[0]["text"] == "[COUNCIL · Claude Duet]\ndene"
    assert fake.bodies[0]["clientMessageId"].startswith("council-")


def test_slow_agent_gives_a_number_then_the_answer(door, fake):
    fake.statuses["d1"] = ["running"] * 1000
    out = door.send("Hephaistos", "uzun iş")
    assert out["status"] == "working" and out["delivery"] == "d1" and "hint" in out
    fake.statuses["d1"] = ["completed"]
    fake.answer = "bitti"
    assert door.reply("Hephaistos", "d1") == {"status": "done", "agent": "Hephaistos", "delivery": "d1", "answer": "bitti"}


def test_agent_waiting_for_owner(door, fake):
    fake.statuses["d1"] = ["running"] * 1000
    fake.pending = {"prompts": [{}], "approvals": [], "browserTakeovers": []}
    out = door.send("Hephaistos", "x")
    assert out["status"] == "waiting_for_owner" and out["delivery"] == "d1" and "hint" in out


def test_failed_turn(door, fake):
    fake.statuses["d1"] = ["failed"]
    fake.error = "boom"
    assert door.send("Hephaistos", "x") == {"status": "failed", "agent": "Hephaistos", "delivery": "d1", "error": "boom"}


def test_interrupted_and_cancelled_turns_are_failures(door, fake):
    for status in ("interrupted", "cancelled"):
        fake.statuses["d1"] = [status]
        fake.error = None
        out = door.reply("Hephaistos", "d1")
        assert out["status"] == "failed" and status in out["error"]


def test_restart_rereads_url_and_token_once(door, fake, folder):
    fake.token = "tok-secret-2"  # OpenBot restarted: the files still hold the old key
    fake.heal_on_401 = True
    assert door.agents() == [{"id": "agent-1", "name": "Hephaistos"}]
    assert fake.unauthorized == 1


def test_a_wrong_key_that_stays_wrong_is_a_plain_error(door, fake):
    fake.token = "something-else"
    with pytest.raises(OpenBotError):
        door.agents()
    assert fake.unauthorized == 1  # files unchanged: no second try


def test_retry_after_restart_reuses_the_message_id(door, fake):
    fake.drop_first_post = True
    fake.statuses["d1"] = ["completed"]
    out = door.send("Hephaistos", "bir kez")
    assert out["status"] == "done"
    assert len(fake.bodies) == 2
    assert len({b["clientMessageId"] for b in fake.bodies}) == 1 and fake.messages_queued == 1


def test_a_dropped_connection_is_retried_even_if_the_files_did_not_change(door, fake):
    fake.drop_first_post = True
    fake.restart_on_drop = False
    fake.statuses["d1"] = ["completed"]
    out = door.send("Hephaistos", "bir kez")
    assert out == {"status": "done", "agent": "Hephaistos", "delivery": "d1", "answer": "tamam"}
    assert fake.messages_queued == 1 and len({b["clientMessageId"] for b in fake.bodies}) == 1


def test_an_agent_without_a_name_does_not_break_the_list(door, fake):
    fake.agents.append({"id": "agent-2", "name": None, "routines": []})
    assert door.agents() == [{"id": "agent-1", "name": "Hephaistos"}, {"id": "agent-2", "name": ""}]
    assert door.send("Hephaistos", "x", sender="COUNCIL")["agent"] == "Hephaistos"


def test_a_failing_pending_look_keeps_the_wait_going(door, fake):
    fake.fail_pending = True
    fake.statuses["d1"] = ["running", "running", "completed"]
    assert door.send("Hephaistos", "x") == {"status": "done", "agent": "Hephaistos", "delivery": "d1", "answer": "tamam"}
    fake.statuses["d1"] = ["running"]
    assert door.reply("Hephaistos", "d1")["status"] == "working"


def test_files_are_read_trimmed(door, fake, folder):
    assert (folder / "url").read_text().endswith("\n  ")
    assert door.agents()


def test_find_agent_by_name_ignores_case_and_space(door, fake):
    fake.statuses["d1"] = fake.statuses["d2"] = ["completed"]
    assert door.send(" hephaistos ", "x")["agent"] == "Hephaistos"
    assert door.send("agent-1", "x")["agent"] == "Hephaistos"


def test_two_agents_with_one_name_is_an_error(door, fake):
    fake.agents.append({"id": "agent-2", "name": "hephaistos", "routines": []})
    with pytest.raises(OpenBotError, match="ID"):
        door.send("Hephaistos", "x")
    assert fake.bodies == []
    fake.statuses["d1"] = ["completed"]
    assert door.send("agent-2", "x")["agent"] == "hephaistos"


def test_unknown_agent_lists_the_known_names(door, fake):
    with pytest.raises(OpenBotError, match="Hephaistos"):
        door.send("Zeus", "x")
    assert fake.bodies == []


@pytest.mark.parametrize("code,body", [
    (403, {"error": "This agent does not allow local scripts."}),
    (429, {"error": "Too many local script messages this hour."}),
])
def test_refusals_become_plain_errors(door, fake, code, body):
    fake.refuse = (code, body)
    with pytest.raises(OpenBotError) as e:
        door.send("Hephaistos", "x")
    assert str(e.value) == body["error"]


def test_a_refusal_without_a_sentence_still_names_the_code(door, fake):
    fake.refuse = (500, {})
    with pytest.raises(OpenBotError, match="HTTP 500"):
        door.send("Hephaistos", "x")


def test_no_folder_is_a_plain_error(tmp_path):
    with pytest.raises(OpenBotError):
        Door(tmp_path / "yok").agents()


def test_a_folder_without_files_is_a_plain_error(folder):
    with pytest.raises(OpenBotError):
        Door(folder).agents()


def test_remote_url_is_refused(folder, fake):
    for url in ("http://10.0.0.5:9", "https://127.0.0.1:9", "http://127.0.0.1", "http://localhost.evil.com:9"):
        (folder / "url").write_text(url)
        (folder / "token").write_text(TOKEN)
        with pytest.raises(OpenBotError):
            Door(folder).agents()
    assert fake.requests == 0


def test_localhost_is_allowed(door, fake, folder):
    (folder / "url").write_text(fake.url.replace("127.0.0.1", "localhost"))
    assert door.agents()


@pytest.mark.parametrize("text", ["", "   ", "x" * 20_001])
def test_empty_or_long_text_is_refused(door, fake, text):
    with pytest.raises(OpenBotError):
        door.send("Hephaistos", text)
    assert fake.requests == 0


def test_token_never_leaks(door, fake):
    seen = [door.agents()]
    fake.statuses["d1"] = ["completed"]
    seen.append(door.send("Hephaistos", "x"))
    fake.statuses["d1"] = ["failed"]
    fake.error = "boom"
    seen.append(door.reply("Hephaistos", "d1"))
    fake.refuse = (403, {"error": "This agent does not allow local scripts."})
    for call in (lambda: door.send("Hephaistos", "x"), lambda: door.send("Zeus", "x")):
        with pytest.raises(OpenBotError) as e:
            call()
        seen.append(str(e.value))
    fake.token = "other"
    with pytest.raises(OpenBotError) as e:
        door.agents()
    seen.append(str(e.value))
    assert all(TOKEN not in json.dumps(s) and "other" not in json.dumps(s) for s in seen)


def test_automation_dir_order(tmp_path, monkeypatch):
    mine, server, env = tmp_path / "mine", tmp_path / "srv", tmp_path / "env"
    monkeypatch.setattr(openbot_api.sys, "platform", "linux")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(mine))
    monkeypatch.delenv(openbot_api.ENV, raising=False)

    def user(name):
        if name != "openbot":
            raise KeyError(name)
        return type("Pw", (), {"pw_dir": str(server)})()

    monkeypatch.setattr(openbot_api, "pwd", types.SimpleNamespace(getpwnam=user))
    assert openbot_api.automation_dir() is None  # nothing exists

    own = mine / "OpenBot" / "automation"
    own.mkdir(parents=True)
    assert openbot_api.automation_dir() == own  # the openbot user's folder is missing: skipped

    theirs = server / ".config" / "OpenBot" / "automation"
    theirs.mkdir(parents=True)
    assert openbot_api.automation_dir() == theirs  # the server install comes first

    env.mkdir()
    monkeypatch.setenv(openbot_api.ENV, str(env))
    assert openbot_api.automation_dir() == env  # the variable wins

    monkeypatch.setenv(openbot_api.ENV, str(tmp_path / "gone"))
    assert openbot_api.automation_dir() is None  # a variable that points nowhere is not second-guessed

    monkeypatch.delenv(openbot_api.ENV)
    monkeypatch.setattr(openbot_api, "pwd", types.SimpleNamespace(getpwnam=lambda n: (_ for _ in ()).throw(KeyError(n))))
    assert openbot_api.automation_dir() == own  # no openbot user at all


def test_automation_dir_on_a_mac(tmp_path, monkeypatch):
    monkeypatch.setattr(openbot_api.sys, "platform", "darwin")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv(openbot_api.ENV, raising=False)
    monkeypatch.setattr(openbot_api, "pwd", types.SimpleNamespace(getpwnam=lambda n: (_ for _ in ()).throw(KeyError(n))))
    path = tmp_path / "Library" / "Application Support" / "OpenBot" / "automation"
    path.mkdir(parents=True)
    assert openbot_api.automation_dir() == path


def test_no_pwd_module_is_fine(tmp_path, monkeypatch):  # Windows has none
    monkeypatch.setattr(openbot_api, "pwd", None)
    monkeypatch.setattr(openbot_api.sys, "platform", "linux")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv(openbot_api.ENV, raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    assert openbot_api.automation_dir() is None
    own = tmp_path / ".config" / "OpenBot" / "automation"
    own.mkdir(parents=True)
    assert openbot_api.automation_dir() == own


def test_the_server_imports_without_pwd():
    import subprocess

    code = "import sys; sys.modules['pwd'] = None; import council.server, council.openbot_api as m; assert m.pwd is None"
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=Path(__file__).parent.parent)
    assert run.returncode == 0, run.stderr


def test_automation_dir_on_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(openbot_api, "pwd", None)
    monkeypatch.setattr(openbot_api.sys, "platform", "win32")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv(openbot_api.ENV, raising=False)
    monkeypatch.delenv("APPDATA", raising=False)
    roaming = tmp_path / "AppData" / "Roaming" / "OpenBot" / "automation"
    roaming.mkdir(parents=True)
    assert openbot_api.automation_dir() == roaming  # APPDATA unset: ~/AppData/Roaming
    other = tmp_path / "appdata" / "OpenBot" / "automation"
    other.mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    assert openbot_api.automation_dir() == other


def test_home_that_cannot_be_found_is_no_candidate(monkeypatch):
    def broken(cls):
        raise RuntimeError("no home")

    monkeypatch.setattr(openbot_api, "pwd", None)
    monkeypatch.setattr(Path, "home", classmethod(broken))
    monkeypatch.delenv(openbot_api.ENV, raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    assert openbot_api.automation_dir() is None


@pytest.mark.skipif(sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0), reason="needs real permissions")
def test_an_unreadable_folder_is_skipped_and_a_plain_error(tmp_path, monkeypatch):
    locked = tmp_path / "locked"
    (locked / ".config" / "OpenBot" / "automation").mkdir(parents=True)
    locked.chmod(0)
    try:
        monkeypatch.setattr(openbot_api, "pwd", types.SimpleNamespace(getpwnam=lambda n: types.SimpleNamespace(pw_dir=str(locked))))
        monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "nohome"))
        monkeypatch.delenv(openbot_api.ENV, raising=False)
        assert openbot_api.automation_dir() is None
        with pytest.raises(OpenBotError):
            Door().agents()
        files = tmp_path / "files"
        files.mkdir()
        (files / "url").write_text("http://127.0.0.1:9")
        (files / "token").write_text(TOKEN)
        (files / "token").chmod(0)
        with pytest.raises(OpenBotError):
            Door(files).agents()
    finally:
        locked.chmod(0o700)


def test_a_redirect_is_not_followed(door, fake):
    fake.redirect = True
    with pytest.raises(OpenBotError, match="HTTP 302"):
        door.agents()
    assert fake.requests == 1


def test_two_open_deliveries_complete_in_reverse_order(door, fake):
    fake.statuses.update(d1=["running"], d2=["running"])
    door.wait = 0
    a, b = [door.send("Hephaistos", text) for text in ("bir", "iki")]
    assert a["delivery"] != b["delivery"]
    for delivery in [b["delivery"], a["delivery"]]:
        fake.answer = "reply to " + delivery
        fake.statuses[delivery] = ["completed"]
        out = door.reply("Hephaistos", delivery)
        assert out["delivery"] == delivery and out["answer"] == fake.answer


def test_wrong_delivery_is_rejected(door, monkeypatch):
    monkeypatch.setattr(door, "_request", lambda *args: {"id": "d2", "status": "completed"})
    with pytest.raises(OpenBotError):
        door._state({"id": "a", "name": "A"}, "d1")

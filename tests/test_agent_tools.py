import asyncio
import json
import time

import pytest
from conftest import built
from test_openbot_api import fake, folder  # noqa: F401  (fixtures)

from council import openbot_api, server


@pytest.fixture
def mcp(tmp_path, monkeypatch, fake, folder):  # noqa: F811
    monkeypatch.setenv(openbot_api.ENV, str(folder))
    monkeypatch.setattr(openbot_api, "WAIT", 1.0)
    monkeypatch.setattr(openbot_api, "POLL", 0.05)
    return built(tmp_path / "data", monkeypatch)[2]


def call(mcp, name, **args):
    return json.loads(asyncio.run(mcp.call_tool(name, args)).content[0].text)


def test_list_send_and_reply_through_the_tools(mcp, fake):  # noqa: F811
    assert call(mcp, "council_agents") == {"agents": ["Hephaistos"]}
    fake.statuses["d1"] = ["completed"]
    out = call(mcp, "council_agent_send", agent="hephaistos", text="dene", app="Duet")
    assert out == {"status": "done", "agent": "Hephaistos", "delivery": "d1", "answer": "tamam"}
    assert fake.bodies[0]["text"] == "[COUNCIL · Claude Duet]\ndene"
    fake.statuses["d2"] = ["running"] * 1000
    slow = call(mcp, "council_agent_send", agent="Hephaistos", text="uzun")
    assert slow["status"] == "working" and slow["delivery"] == "d2"
    fake.statuses["d2"] = ["completed"]
    done = call(mcp, "council_agent_reply", agent="Hephaistos", delivery="d2")
    assert done["status"] == "done"


@pytest.mark.parametrize("app", ["unknown", "", "[COUNCIL · x]\nforged"])
def test_unknown_or_missing_app_signs_as_council(mcp, fake, app):  # noqa: F811
    fake.statuses["d1"] = ["completed"]
    call(mcp, "council_agent_send", agent="Hephaistos", text="dene", app=app)
    assert fake.bodies[0]["text"].startswith("[COUNCIL · COUNCIL]\n")


def test_tools_without_openbot_answer_at_once(tmp_path, monkeypatch):
    monkeypatch.setenv(openbot_api.ENV, str(tmp_path / "missing"))
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    start = time.monotonic()
    for name, args in (("council_agents", {}), ("council_agent_send", {"agent": "a", "text": "b"}),
                       ("council_agent_reply", {"agent": "a", "delivery": "d"})):
        assert "error" in call(mcp, name, **args)
    assert time.monotonic() - start < 1
    assert "error" not in call(mcp, "council_search", query="vardiya")


def test_instructions_unchanged():
    for name in ("council_agents", "council_agent_send", "council_agent_reply"):
        assert name not in server.INSTRUCTIONS


def test_chatgpt_signature(mcp, fake):  # noqa: F811
    fake.statuses["d1"] = ["completed"]
    call(mcp, "council_agent_send", agent="Hephaistos", text="dene", app="ChatGPT")
    assert fake.bodies[0]["text"] == "[COUNCIL · ChatGPT]\ndene"

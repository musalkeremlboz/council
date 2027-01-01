"""``delegation_folders`` in the hook's config: every agent that works in such a folder runs on the model named there."""
import json

import pytest

from council import hook


@pytest.fixture(autouse=True)
def folders(tmp_path, monkeypatch):
    (tmp_path / "game" / "art").mkdir(parents=True)
    (tmp_path / "gamepad").mkdir()
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"delegation_folders": {str(tmp_path / "game"): "opus", str(tmp_path / "x"): "gpt"}}),
                      encoding="utf-8")
    monkeypatch.setattr(hook, "CONFIG", config)


def test_the_folder_and_what_is_below_it_have_the_model(tmp_path):
    assert hook.folder_model(str(tmp_path / "game")) == "opus"
    assert hook.folder_model(str(tmp_path / "game" / "art")) == "opus"


def test_other_folders_and_unknown_models_have_none(tmp_path):
    for folder in (str(tmp_path / "gamepad"), str(tmp_path), str(tmp_path / "x"), "", None, 5):
        assert hook.folder_model(folder) is None


def test_the_call_gets_the_model_and_keeps_its_other_fields():
    new = hook.decide_folder({"prompt": "draw", "model": "haiku", "description": "d"}, "opus", session=False)
    assert new == {"prompt": "draw\n\n" + hook.WORKER_NOTE, "model": "opus", "description": "d"}


@pytest.mark.parametrize("call, session", [
    ({"prompt": "x", "subagent_type": "fork"}, False), ({"prompt": "x", "context": "fork"}, True),
    ({"prompt": "x", "target": "cloud"}, True), ({"prompt": " "}, True)])
def test_a_call_that_takes_no_model_is_left_alone(call, session):
    assert hook.decide_folder(call, "opus", session) is None


def test_the_block_names_the_model_and_not_the_tiers():
    block = hook.FOLDER_BLOCK.format(model="opus")
    assert "runs on opus" in block and "one tier below" not in block and "-> haiku" not in block

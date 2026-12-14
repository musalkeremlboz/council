"""`council duet`: the plain text a person pastes into a Duet channel's instructions."""

import re

import pytest

from council import cli, duet


@pytest.mark.parametrize("lang", ["en", "tr"])
@pytest.mark.parametrize("project", ["", "garden"])
def test_the_text_is_plain_and_says_what_matters(project, lang):
    t = duet.text(project, lang)
    assert not re.search(r"[*#`\[\]<>_]|https?:|\.md\b|\d{1,2}:\d{2}|\b20\d\d\b", t)   # no formatting, link, extension, time or year
    assert "council_context" not in t and "duet" in t.lower() and "COUNCIL" in t
    assert ("garden" in t) == bool(project)
    assert {"en": "say that the app is duet", "tr": "uygulamanın duet olduğunu"}[lang] in t
    assert len(t) <= 1500


def test_the_front_desk_text_names_the_two_jobs():
    t = duet.text("", "en").lower()
    assert "two jobs" in t and "remind" in t and "summarize" in t
    assert "first," in t and "second," in t and "third" not in t
    tr = duet.text("", "tr")
    assert "İki işin var" in tr and "Birincisi" in tr and "İkincisi" in tr and "Üçüncüsü" not in tr


def test_no_board_in_the_text():
    for lang in duet.LANGS:
        for project in ("", "garden"):
            t = duet.text(project, lang).lower()
            assert "board" not in t and "pano" not in t and "panoda" not in t


def test_turkish_is_turkish():
    assert "hatırlat" in duet.text("", "tr") and "remind" not in duet.text("", "tr").lower()


def test_bad_input():
    for bad in ("Garden Plan", "../x", "a/b"):
        with pytest.raises(ValueError):
            duet.text(bad)
    with pytest.raises(ValueError):
        duet.text("", "de")


def test_the_command(capsys):
    assert cli.main(["duet", "garden", "--lang", "tr"]) == 0 and "garden" in capsys.readouterr().out
    assert cli.main(["duet", "Bad Name"]) == 2


def test_the_command_needs_no_memory_folder(tmp_path, capsys):
    """It runs on a computer with no memory and no settings, and makes no folder."""
    data = tmp_path / "nothing-here"
    assert cli.main(["--data", str(data), "duet"]) == 0
    assert "COUNCIL" in capsys.readouterr().out
    assert not data.exists()


def test_the_front_desk_text_passes_work_to_agents():
    en = duet.text("", "en").lower()
    assert "openbot" in en and "agent" in en and "answer in openbot" in en
    tr = duet.text("", "tr")
    assert "OpenBot" in tr and "OpenBot'ta cevaplamasını" in tr

"""The words of a person inside a message an app wrapped, so that notes are matched to those words alone."""

from __future__ import annotations

import re

# Each line is written by the app, the same way every time. Left in, its words ("member", "message", "credentials")
# find the same few notes for every message: on the owner's memory (2026-12-22) more than a third of all notes sent
# went to such text or to the reports of helpers.
_SENDER = re.compile(r"This message is from [^\n]*\bmember [0-9a-f]{8}-[0-9a-f-]{27}\)?\.\n")
_CHAT = re.compile(r"Message from [^\n]*\bOpenBot user\b[^\n]*\n")
_CHAT_TEXT = "\n--- message ---\n"
_NOTE = "OpenBot note, not a message from the user."
_NOTE_GAP = re.compile(re.escape(_NOTE) + r" A check of your last turn found that the request is not finished yet:\n"
                       r"(.*?)(?:\nDo this work now, and continue until|\Z)", re.S)
_HELPER = re.compile(r"<agent-message[\s>]")


def own_words(message: str) -> str:
    """``message`` without the lines an app put around it. Empty when no person wrote any of it: the report of a
    helper, or an app's note to go on. What an unfinished request still lacks is kept, it names the subject."""
    text = message.strip()
    if _HELPER.match(text):
        return ""
    if text.startswith(_NOTE):
        gap = _NOTE_GAP.match(text)
        return gap.group(1).strip() if gap else ""
    if _CHAT.match(text) and _CHAT_TEXT in text:
        return text.rsplit(_CHAT_TEXT, 1)[1].strip()
    return _SENDER.sub("", text, count=1).strip() if _SENDER.match(text) else text

"""Pano: the optional live project board.

This module holds only the constants every other board module shares, so the
limits and timings live in one place.
"""

KINDS = ("think", "read", "search", "write", "run", "test", "draw", "delegate", "stopped")
FAMILIES = ("claude", "gemini", "other")
# The programs a session may run in; a signal names one of these or none, so no free text reaches the record.
HOSTS = ("claude-code", "antigravity", "openbot", "duet", "claude-app", "other")
LAYOUTS = ("side", "steps", "options")
TASK_STATES = ("todo", "doing", "done")

MAX_TEXT = 200  # topic, title, sentence, question
MAX_NAME = 60  # stage and task names
MAX_ANSWER = 1000  # the owner's answer another session carries to a question
MAX_PROOFS = 8  # per paper
MAX_PROOF_BYTES = 300_000
MIMES = {"image/png": "png", "image/jpeg": "jpeg", "image/webp": "webp"}

QUIET_AFTER = 120  # seconds without a signal: a working paper shows as stopped
DROP_AFTER = 7 * 86400  # an open paper without a signal is dropped
ARCHIVE_AFTER = 30 * 86400  # a project without a change is archived
PAGE_PAPERS = 30

FLAG = "board.json"
DB = "board.sqlite3"
PROOFS = ("board", "proofs")

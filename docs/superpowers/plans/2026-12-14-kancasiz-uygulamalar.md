# Apps Without Hooks (Claude Duet, the Claude app) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An app that reaches the memory only through the connector can say which app it is, is told what a hook would have told it, shows as working on the board while it uses the memory, and can carry the owner's answer to another session's board question.

**Architecture:** A new pure module `council/apps.py` holds the known apps, their note and the tool-to-kind table. `council_context` gains an `app` argument. The board module gains two hosts, an `answer` action with a small answers table, and hands the server two callables (`beat`, `answers`) so the server's tools can signal the board and deliver answers without knowing the board's insides. A new `council duet` command prints the text for a Duet channel's instructions.

**Tech Stack:** Python 3.12, the MCP server already in `council/server.py`, SQLite (`council/board/store.py`), pytest. No new dependency.

**Spec:** `docs/tasarim/2026-12-14-kancasiz-uygulamalar.md` (Turkish; read it first).

## Global Constraints

- A session that passes no `app` (every hooked session) gets byte-for-byte the answers it gets today, from `council_context` and from `/api/context`, unless an answer waits for it.
- With the board off the server registers the same tools and routes as today; `council_context(app=...)` still works and its note has no board lines.
- A beat never fails or delays a tool call: wrap it the way `quietly()` in `council/server.py` wraps bookkeeping.
- An answer reaches only the session that asked, once, and never the page (`council/board/views.py` is not changed).
- `INSTRUCTIONS` in `council/server.py` is not changed. Tool signatures of `council_list`, `council_write`, `council_edit` are not changed.
- Known apps, exactly: `duet` → name `Claude Duet`, board host `duet`; `claude` → name `Claude`, board host `claude-app`. Board family for both: `claude`.
- Answer text: at most 1000 characters (`MAX_ANSWER = 1000` in `council/board/__init__.py`). Undelivered answers older than `DROP_AFTER` are deleted.
- Code, comments, tool text and commit messages in English, in the style of the files around them (docstrings that say why; commit subjects like `feat(apps): ...`). No version bump.
- The repository is public: test data uses invented names only; no real person, address, health or work detail.
- Run tests from the worktree root with `.venv/bin/python -m pytest` (the main checkout's virtual environment) (the `-m` form puts the worktree first on the path; check once with `python -c "import council; print(council.__file__)"` that it is the worktree's copy).

## Review Focus

1. `app` given as `"Duet"`, `" duet "`, `"DUET"` → recognised (strip, lower); `"chatgpt"`, `""`, a non-string → ignored, answer as today. (Task 1)
2. The same session with its whole id on one call and the first 8 characters on another → one session: one board row, beats on both. A session that never named an app → no beat, even after other sessions did. (Task 2)
3. The server restarts between `council_context(app="duet")` and the next call → the beat still goes out, read back from the board's live row. (Task 2)
4. `answer` on a paper that is finished, dropped, not waiting, unknown, or with an empty or 1001-character answer → a readable `{"error": ...}`, nothing stored. (Task 3)
5. Two questions asked and answered before the asking session returns → both delivered, in the order answered, each once; a second read delivers nothing. (Task 3)

---

### Task 1: The app names itself

**Files:**
- Create: `council/apps.py`
- Modify: `council/server.py` (`council_context`, `build`)
- Test: `tests/test_apps.py`

**Interfaces:**
- Produces, in `council/apps.py`:
  - `APPS: dict[str, App]` with `App(name: str, host: str)` (a `NamedTuple`); keys `duet`, `claude` as in Global Constraints.
  - `APP_HOSTS: tuple[str, ...]` = `("duet", "claude-app")`.
  - `known(app: object) -> str`: the key after `strip().lower()`, or `""`.
  - `note(app: str, board: bool) -> str`: the `[App]` note, `""` for an unknown app.
  - `kind_of(tool: str) -> str`: `council_search` → `search`; `council_read`, `council_list` → `read`; `council_context`, `council_board` → `think`; every other name → `write`.
  - `class Sessions` with `put(session_id: str, app: str) -> None`, `get(session_id: str) -> str` (the app key or `""`), keyed by the first 8 characters of the stripped id, holding at most `Sessions.LIMIT = 2000` keys and dropping the oldest (see `SessionSeen` in `council/context.py` for the house style of a bounded memory).

- [ ] **Step 1: Write the failing tests** in `tests/test_apps.py`

```python
def test_known_apps_fold_case_and_space():
    assert [apps.known(v) for v in ("Duet", " duet ", "DUET", "claude")] == ["duet", "duet", "duet", "claude"]
    assert [apps.known(v) for v in ("chatgpt", "", None, 7)] == ["", "", "", ""]

def test_the_note_says_what_a_hook_would():
    text = apps.note("duet", board=True)
    assert text.startswith("[App] You run in Claude Duet")
    assert 'agent="Claude Duet"' in text and 'action="answer"' in text and "council_board_read" in text
    plain = apps.note("claude", board=False)
    assert "council_board" not in plain and "Channel instructions" not in plain and 'agent="Claude"' in plain
    assert apps.note("", board=True) == ""

def test_kinds_by_tool():
    assert [apps.kind_of(t) for t in ("council_search", "council_read", "council_list", "council_context",
                                      "council_board", "council_log", "council_rule")] == \
        ["search", "read", "read", "think", "think", "write", "write"]

def test_sessions_are_keyed_by_eight_characters_and_bounded():
    s = apps.Sessions()
    s.put("0a1b2c3d-ffff-4000-8000-000000000000", "duet")
    assert s.get("0a1b2c3d") == "duet" and s.get(" 0a1b2c3d-other ") == "duet" and s.get("ffffffff") == ""
    for n in range(apps.Sessions.LIMIT):
        s.put(f"{n:08x}", "claude")
    assert s.get("0a1b2c3d") == ""
```

And, with the tool-calling helper and app fixture that `tests/test_learn_api.py` or `tests/test_board_api.py` already use for `council_context`-style calls (reuse theirs; do not write a third):

```python
def test_council_context_without_app_is_what_it_was(...):
    # two calls, app omitted and app="chatgpt": after the first line (the stamp, which carries a random id) the texts are equal
    # and neither contains "[App]"

def test_council_context_with_app_puts_the_note_after_the_stamp(...):
    # app=" Duet ": line 1 is the stamp ("COUNCIL now="), line 2 starts "[App] You run in Claude Duet"
    # the list_tools description of council_context mentions both "duet" and "claude"
```

- [ ] **Step 2: Run** `python -m pytest tests/test_apps.py -q` — expected: fails on `import council.apps`.

- [ ] **Step 3: Implement `council/apps.py`.** The note's exact words:

```python
_COMMON = """[App] You run in {name}, an app without hooks: nothing loads the memory, stamps the session or reminds you.
- Pass your session id to every COUNCIL tool that takes one.
- When a meaningful piece of work ends: council_session (your card), update the matching thread in threads.md, then council_log last with agent="{name}"."""
_BOARD = """- The owner watches a live project board. Real work: council_board(action="start", project=<folder under projects/>, topic=<one plain sentence>, agent="{name}"). Before waiting for the owner's answer: action="ask". Done: action="finish"."""
_DUET = """- Channel instructions, routines and reminder times stay in the app. What the owner states, decides or corrects goes to COUNCIL.
- A reminder reads what it says from the note every time it runs, never from an earlier chat; when the note cannot be read, say so instead of reminding from memory.
- Specialist work stays with the agent that owns it: pass on what its note says, add no advice of your own."""
_DUET_BOARD = """- Front desk: council_board_read shows who waits for the owner (state "waiting", with the question and the paper id). Put the question to the owner, then council_board(action="answer", paper=<id>, answer=<the owner's words>, agent="{name}"), and write the answer into that project's note or thread as well: the session that asked may never come back."""
```

Order: common, board (if `board`), duet lines (if `duet`), duet-board line (if both).

- [ ] **Step 4: Wire `council_context`** in `council/server.py`: signature `council_context(query: str = "", session_id: str = "", app: str = "", ctx: Context = None) -> str`; add to its docstring one sentence: ``In an app without hooks pass `app`: "duet" in Claude Duet, "claude" in the Claude app.`` Create `sessions = apps.Sessions()` in `build`; when `apps.known(app)` is non-empty and the caller id is non-empty, `sessions.put(...)`; return `own_stamp() + "\n" + note + "\n" + context` when there is a note, today's string otherwise. `board` for the note is `board_api.enabled(store.data)` (Task 2 replaces how this is known; keep it one expression).

- [ ] **Step 5: Run** `python -m pytest tests/test_apps.py tests/test_board_off.py tests/test_learn_api.py -q` — expected: all pass.

- [ ] **Step 6: Commit** `feat(apps): an app without hooks names itself to council_context`

---

### Task 2: The board sees an app at work

**Files:**
- Modify: `council/board/__init__.py` (`HOSTS`), `council/hook.py` (`BOARD_HOSTS`), `council/board/api.py` (`register`), `council/server.py` (tools call `beat`)
- Test: `tests/test_apps_board.py`; `tests/test_board_hook.py` already asserts the two host lists are equal

**Interfaces:**
- Consumes: `apps.APPS`, `apps.APP_HOSTS`, `apps.kind_of`, `apps.Sessions` (Task 1).
- Produces, in `council/board/api.py`:
  - `class Wiring(NamedTuple)`: `beat: Callable[[str, str], None]` (session id, tool name), `answers: Callable[[str], str]` (session id → text to prepend, `""` when none).
  - `OFF = Wiring(lambda session, tool: None, lambda session: "")`.
  - `register(mcp, store, authorized, caller, sessions) -> Wiring`. In this task `answers` is the `OFF` one; Task 3 fills it.
- `HOSTS = ("claude-code", "antigravity", "openbot", "duet", "claude-app", "other")`, same tuple in `hook.BOARD_HOSTS`.

- [ ] **Step 1: Write the failing tests** in `tests/test_apps_board.py` (fixture `board_app` and helper `call` as in `tests/test_board_api.py`; move `call` to `tests/conftest.py` if importing it is awkward)

```python
S = "0a1b2c3d"

def test_an_app_that_named_itself_shows_as_working_while_it_uses_the_memory(board_app):
    # council_context(app="duet", session_id=S+"-rest-of-id"); council_board start (project made as in test_board_api);
    # then council_search(query="x", session_id=S): the board's live row for S has host "duet", family "claude", kind "search"
    # then council_read of an existing note with session_id=S: kind "read"; council_log(..., session_id=S): kind "write"

def test_a_session_that_named_no_app_sends_no_beat(board_app):
    # another session named duet first; then council_search(session_id="ffffffff"): board.live("ffffffff") is None

def test_the_app_is_read_back_from_the_board_after_a_restart(board_app, ...):
    # after council_context(app="claude", session_id=S), build the app again on the same data folder (a fresh Sessions);
    # council_search(session_id=S) on the new app: live row kind "search", host "claude-app"

def test_a_broken_board_never_fails_the_tool(board_app, monkeypatch):
    # make Board.signal raise; council_search(session_id=S) after naming duet still returns hits/not_found
```

Read the live row through `Board(store.data).live(S)` or the way `tests/test_board_signals.py` reads it.

- [ ] **Step 2: Run** `python -m pytest tests/test_apps_board.py -q` — expected: fails (no beat; `duet` is not a host).

- [ ] **Step 3: Implement.** In `register`: build `beat(session, tool)`: key = first 8 characters; app host = `APPS[sessions.get(key)].host` if known, else the live row's host when it is in `APP_HOSTS`, else return; `board.signal(key, host=..., family="claude", kind=kind_of(tool))`; any exception is logged with `log.exception` and swallowed; a broken board (`broken`) returns at once. `council_board` calls `beat(session, "council_board")` after a successful action. In `server.py`: `wiring = board_api.register(...) if board_api.enabled(store.data) else board_api.OFF`, moved above the tool definitions so the tools can close over it (the board's own tools are then registered before the memory's; if any test pins tool order, keep the order by registering through a late-bound holder instead); each tool that takes `session_id` calls `wiring.beat(caller(ctx, session_id), "<its name>")` as its last bookkeeping step, only when the caller id does not start with `m:`. `council_context` beats after `sessions.put`.

- [ ] **Step 4: Run** `python -m pytest tests/test_apps_board.py tests/test_apps.py tests/test_board_api.py tests/test_board_off.py tests/test_board_hook.py tests/test_board_signals.py -q` — expected: all pass.

- [ ] **Step 5: Commit** `feat(board): a hook-less app that named itself shows as working`

---

### Task 3: The owner's answer, carried by another session

**Files:**
- Modify: `council/board/__init__.py` (`MAX_ANSWER`), `council/board/store.py` (table `answers`, `Board.answer`, `Board.take_answers`), `council/board/api.py` (`ACTIONS`, `council_board`, `Wiring.answers`), `council/server.py` (`council_context`, `/api/context`), `council/hook.py` only if a server line starting `[Board]` does not survive its handling of the context
- Test: `tests/test_board_answers.py`

**Interfaces:**
- Consumes: `Wiring`, `register` (Task 2).
- Produces:
  - `Board.answer(paper_id: str, answer: str, by: str = "") -> dict` (the paper). Raises `BoardError("no such paper")`, `BoardError("this paper is not waiting for an answer")`; `clean(answer, MAX_ANSWER, "answer")` and `clean(by, MAX_NAME, "agent")` when given. Stores `(paper, session, question, answer, by, at, delivered=0)`, sets the paper to `state="working"`, `question=""`, `asked=None`, `touched=now`, bumps the revision.
  - `Board.take_answers(session: object) -> list[dict]`: the undelivered answers of that session key, oldest first, each `{"question", "answer", "by"}`; marks them delivered in the same lock; deletes undelivered rows older than `DROP_AFTER`.
  - `council_board(action="answer", paper: str = "", answer: str = "", agent=..., session_id=...)`: returns `{"ok": True, "paper": id}` or `{"error": ...}`. `paper` and `answer` are new keyword arguments after `tasks`; the docstring gains one sentence: ``Call `answer` with a `paper` id from council_board_read and the owner's `answer` when you carry the owner's reply to another session's question.``
  - `Wiring.answers(session_id)`: `""` or, one line per answer, `[Board] The owner answered your question through {by}: {question} → {answer}` (`through {by}` left out when `by` is empty), joined with newlines.

- [ ] **Step 1: Write the failing tests** in `tests/test_board_answers.py`

```python
ASKER, DESK = "0a1b2c3d", "9f8e7d6c"

def test_another_session_answers_and_the_asker_is_told_once(board_app):
    # ASKER: start + ask "Which logo file?"; paper id from council_board_read (state "waiting")
    # DESK: council_board(action="answer", paper=id, answer="The round one.", agent="Claude Duet", session_id=DESK) -> ok
    # council_board_read: that entry is no longer "waiting" and no key of the whole payload contains "The round one."
    # POST /api/context {"session_id": ASKER + "-rest", "mode": "prompt", "query": "next"}: context starts with
    #   "[Board] The owner answered your question through Claude Duet: Which logo file? → The round one."
    # the same POST again: no "[Board] The owner answered"
    # POST for DESK: no "[Board] The owner answered"

def test_council_context_delivers_too_and_start_mode_as_well(board_app):
    # one answer delivered through council_context(session_id=ASKER) (after the stamp, before any [App] note),
    # another, after a second ask+answer, through POST /api/context without "mode"

def test_two_answers_arrive_in_order_each_once(board_app):
    # ask, answer "one", ask again, answer "two", then one POST: two lines, "one" before "two"; next POST: none

def test_what_cannot_be_answered(board_app):
    # unknown paper id; a paper that is working; a finished paper; answer="" ; answer="x" * 1001
    # each: {"error": ...} naming the reason, and take_answers(ASKER) == []

def test_old_undelivered_answers_are_dropped(tmp_path):
    # Board(tmp_path, clock=...) as tests/test_board_store.py does: answer, advance the clock past DROP_AFTER, take_answers == []
```

- [ ] **Step 2: Run** `python -m pytest tests/test_board_answers.py -q` — expected: fails (`action must be start, ask, finish or project`).

- [ ] **Step 3: Implement the store part** (`answers` table created beside the others, same migration style as the existing `CREATE TABLE IF NOT EXISTS` block), then the API action (update the `ACTIONS` tuple and its error sentence: `action must be start, ask, finish, answer or project`; `answer` needs a `session_id` like the other paper actions), then `Wiring.answers`.

- [ ] **Step 4: Deliver.** In `server.py`: `/api/context` prepends `wiring.answers(sid)` (plus a newline) to `text` in both modes when non-empty; `council_context` puts it right after the stamp. Both wrapped so a failure only logs. Then check the hook: feed a context whose first line is the `[Board] The owner answered ...` line through the code path `council/hook.py` uses for `UserPromptSubmit` and `SessionStart` (see `context_for` and the `SECTION` pattern near line 101) and assert the line is in what the hook prints; add that assertion to `tests/test_board_answers.py`. Change `hook.py` only if the assertion fails.

- [ ] **Step 5: Run** `python -m pytest tests/test_board_answers.py tests/test_apps_board.py tests/test_board_api.py tests/test_board_store.py tests/test_board_views.py tests/test_board_leak.py tests/test_board_off.py tests/test_council.py -q` — expected: all pass.

- [ ] **Step 6: Commit** `feat(board): another session carries the owner's answer; the asker is told once`

---

### Task 4: `council duet` and the documents

**Files:**
- Create: `council/duet.py`
- Modify: `council/cli.py`, `README.md`, `README.en.md`, `docs/kurulum.md`, `docs/setup.md`
- Test: `tests/test_duet.py`

**Interfaces:**
- Produces: `duet.text(project: str = "", lang: str = "en") -> str`; raises `ValueError` for a `project` that is not a folder name (`[a-z0-9][a-z0-9-]*`) or a `lang` other than `en`, `tr`. CLI: `council duet [PROJECT] [--lang en|tr]` prints the text and returns 0; a bad project prints one line to stderr and returns 2. The command needs no memory folder and no settings.

- [ ] **Step 1: Write the failing tests** in `tests/test_duet.py`

```python
@pytest.mark.parametrize("lang", ["en", "tr"])
@pytest.mark.parametrize("project", ["", "garden"])
def test_the_text_is_plain_and_says_what_matters(project, lang):
    t = duet.text(project, lang)
    assert not re.search(r"[*#`\[\]<>_]|https?:|\.md\b|\d{1,2}:\d{2}|\b20\d\d\b", t)   # no formatting, link, extension, time or year
    assert "council_context" not in t and "duet" in t.lower() and "COUNCIL" in t
    assert ("garden" in t) == bool(project)
    assert len(t) <= 1500

def test_the_front_desk_text_names_the_three_jobs():
    t = duet.text("", "en").lower()
    assert "remind" in t and "answer" in t and "waiting" in t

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
```

(If `cli.main` is not the entry point's name, use the one `tests/test_board_cli.py` uses.)

- [ ] **Step 2: Run** `python -m pytest tests/test_duet.py -q` — expected: fails on `import council.duet`.

- [ ] **Step 3: Implement.** The words are yours within the spec's section 4 and these fixed points: plain sentences only; say to name the app as duet when loading the memory (in words: "when you load the COUNCIL memory, say that the app is duet", since tool names with underscores are formatting to the box); front-desk text: the three jobs (remind from the note every time; put waiting questions from the project board to the owner and write the answer back to the board and into the project's note; a short summary of what finished and what waits), specialist work stays with the agent that owns it, sign the log as Claude Duet; project text: read the notes of that project folder before answering, record what the owner states there, sign as Claude Duet. Both languages carry the same content.

- [ ] **Step 4: Documents.** `README.md` and `README.en.md`: one row for Claude Duet in the supported-assistants table, below the claude.ai row (connects with the same custom connector; names itself to the memory; `council duet` gives the channel text). `docs/kurulum.md` and `docs/setup.md`: under the section that connects claude.ai and the phone, a short paragraph: Duet uses the same connector, run `council duet` (or `council duet PROJECT`) and paste the text into the channel's instructions; add `council duet` to the command list near the end of each file. The assistant's name appears only in those places.

- [ ] **Step 5: Run** `python -m pytest tests/test_duet.py -q`, then the whole suite `python -m pytest -q -x` — expected: all pass (the site and README content tests included).

- [ ] **Step 6: Commit** `feat(duet): council duet prints the text for a Duet channel; docs`

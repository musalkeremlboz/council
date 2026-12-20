# Memory and learning (COUNCIL 0.5 step 3) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Skills get a kind (recipe or lesson), lessons are kept few and shown at session start, every served note carries the day it last changed, and notes of closed topics are withdrawn from what memory pushes unasked (never deleted), with one-tap restore in the panel and automatic return when the topic is written to again.

**Architecture:** A new module `council/recall.py` owns the withdrawal registry, a vault note `geri-cekilenler.md` that people can read. The context, search, read, skill index and skill matching consult it. `council/learn.py` gains the `Kind` field, a "sharpen an existing lesson first" check, a lessons listing, and loses age-based retirement. A new MCP tool `council_recall` and a panel section with a POST restore expose it.

**Tech Stack:** Python 3.12, MCP SDK (FastMCP), Starlette (panel), SQLite FTS5 index, pytest; panel front end is plain JS (`council/panel/static/panel.js`).

**Spec:** `docs/tasarim/2026-12-20-hafiza-ve-ogrenme.md` (Turkish). Read it first, including the section "Yapımcı okumasından sonra verilen kararlar". It overrides anything here that seems to disagree.

**Working copy:** `~/Projects/council-hafiza` (git worktree, branch `hafiza-ve-ogrenme`). Run tests with `~/Projects/council/.venv/bin/python -m pytest -q -p no:cacheprovider` from the worktree root. The cwd is first on sys.path, so the worktree's `council/` is the one imported. Baseline: run the full suite once before Task 1 and record the count.

## Global Constraints

- Nothing is ever deleted from the vault by this code. Withdrawal only filters what is pushed; `council_search`, `council_read`, `council_list` still return withdrawn notes.
- Withdrawal criterion is a registry line (topic closed), never age or disuse. Age-based retirement (`RETIRE_UNUSED_DAYS`, `Learning.tidy`) is removed.
- Registry note path: `geri-cekilenler.md` (constant `RECALL` in `council/recall.py`). Sections: `## Geri çekilen konular`, `## Kalıcı`, `## Geçmiş` (exact headings).
- Registry line format: ``- `<path>` · <YYYY-MM-DD> · <why>`` (middle dot U+00B7 with single spaces). A path ending in `/` covers a folder; otherwise exactly one note.
- Never withdrawable: `core.md`, `rules.md`, `threads.md`, `sessions.md`, `geri-cekilenler.md`, anything under `log/`. Lines naming them are ignored and reported as problems.
- Lessons (`Kind: lesson`) are never withdrawn. Notes covered by a `## Kalıcı` line are never withdrawn.
- Skill header field: `- **Kind:** lesson` or `- **Kind:** recipe`. Missing or other value = recipe. Rendered after `Status`, before `Source`.
- `LESSON_SOFT_MAX = 20`, `LESSON_BUDGET = 900` characters (taken out of `INDEX_BUDGET` 3000, total start budget 9000 unchanged).
- Only `council_write`, `council_edit`, `council_skill` reopen a withdrawn topic. Internal writes (feedback settle, unlearn, retire move, migrate, flag, session card, log) do not. A reopen failure never fails the write.
- Withdrawal must never break context serving: any exception in recall code means "nothing withdrawn" plus a logged error.
- Turkish UI copy for the panel follows the existing `council/panel/text_tr.py`. Tests and docs use made-up notes only (no personal data).
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. Registry note edited by hand with odd lines (extra spaces, missing date, no backticks, a path with `..`). Expected: odd lines ignored and listed by `Recall.problems()`, others still apply. Test in Task 1.
2. Folder prefix vs note path collision: `projects/hermes/` must not cover `projects/hermes-2/x.md`; a note line `projects/a.md` must not cover `projects/a.md.bak`. Test in Task 1.
3. A skill inside a withdrawn folder that is the only match for a message. Expected: not offered; when it is a lesson, still offered and listed. Test in Task 3.
4. The registry note itself missing, empty, or unreadable. Expected: nothing withdrawn, context served normally. Tests in Tasks 1 and 4.
5. Two writers at once (panel restore while an agent writes into the topic). Expected: both go through the store lock; no lost registry line, no exception to the agent. Test in Task 5: reopen after a restore is a no-op.

---

### Task 1: Withdrawal registry (`council/recall.py`)

**Files:**
- Create: `council/recall.py`
- Test: `tests/test_recall.py`

**Interfaces:**
- Produces:
  - `RECALL = "geri-cekilenler.md"`, `NEVER = frozenset({"core.md","rules.md","threads.md","sessions.md",RECALL})`, `NEVER_PREFIX = ("log/",)`
  - `@dataclass(frozen=True) class Entry: path: str; day: str; why: str`
  - `parse(text: str) -> tuple[list[Entry], list[Entry], list[Entry|str], list[str]]`: (withdrawn, kept, history_lines, problems). History lines are kept as raw strings.
  - `render(withdrawn: list[Entry], kept: list[Entry], history: list[str]) -> str`: the full note, with the fixed intro paragraph from the spec (section "3. Geri çekme", the example's intro text verbatim) and the three headings.
  - `covers(entry_path: str, note_path: str) -> bool`
  - `class Recall: __init__(self, store: Store)`
    - `entries() -> tuple[list[Entry], list[Entry]]`: reads the note once per call, returns ([], []) on any error (logged).
    - `withdrawn(path: str) -> Entry | None`: the covering withdrawn entry unless a kept entry covers the path or the path is in NEVER/NEVER_PREFIX.
    - `filter() -> Callable[[str], bool]`: True when a path is NOT withdrawn. Reads the registry once; for use as an index `where` filter.
    - `problems() -> list[str]`
    - `apply(action: str, path: str, why: str = "", session: str = "") -> dict` with `action in ("retract","restore","keep","unkeep")`. Writes the note through `store.write` with the sha it read (Conflict propagates), adds a `## Geçmiş` line `- <YYYY-MM-DD> · <action word> `<path>`: <why>` where the action words are `geri çekildi`, `geri getirildi`, `kalıcı yapıldı`, `kalıcılık kaldırıldı`. Returns `{"path": RECALL, "sha": ..., "notes": <number of notes the path covers now>, "display": <line>, "notice": ...}`.
    - `reopen_if_inside(path: str, reason: str) -> str | None`: if `path` is covered by a withdrawn entry (and is not RECALL), removes that entry, adds `- <day> · yeniden açıldı `<entry path>`: `<path>` yazıldı`, writes, returns the entry path; else None. Never raises (logs).

- [ ] **Step 1: Write failing tests** in `tests/test_recall.py`, using the existing store fixture pattern (see `tests/test_flags.py` or `tests/conftest.py` for how a temp Store is made):
  - `test_parse_reads_three_sections`: a registry with one withdrawn folder, one kept note, one history line → `withdrawn[0] == Entry("projects/eski/","2026-12-20","Bitti.")`, `kept[0].path == "projects/eski/project.md"`, `problems == []`.
  - `test_odd_lines_are_problems_not_errors`: lines `- projects/x/ · 2026-12-20 · a` (no backticks), ``- `../a.md` · 2026-12-20 · b``, ``- `core.md` · 2026-12-20 · c``, ``- `projects/y/` · dün · d`` → each in `problems`, none withdrawn; a valid line next to them still parses.
  - `test_covers_is_exact`: `covers("projects/hermes/","projects/hermes/a.md")` is True; `("projects/hermes/","projects/hermes-2/a.md")` False; `("projects/a.md","projects/a.md")` True; `("projects/a.md","projects/a.md.bak")` False.
  - `test_kept_wins`: folder withdrawn, one note in it kept → `withdrawn(kept_note) is None`, `withdrawn(other_note).path == "projects/eski/"`.
  - `test_missing_registry_withdraws_nothing`: no note → `withdrawn("projects/x/a.md") is None`, `filter()("projects/x/a.md") is True`.
  - `test_apply_retract_restore_roundtrip`: retract → note exists, line present, `## Geçmiş` has `geri çekildi`; restore → line gone, history has `geri getirildi`; `apply("retract", "core.md", "x")` raises `StoreError`; `apply("retract", "projects/x/", "")` raises `StoreError` (why required for retract and keep).
  - `test_reopen_if_inside`: retract `projects/eski/`; `reopen_if_inside("projects/eski/n.md","council_edit") == "projects/eski/"`; registry no longer withdraws it; history has `yeniden açıldı`; a second call returns None; `reopen_if_inside(RECALL, "x") is None`.
- [ ] **Step 2: Run** `python -m pytest -q tests/test_recall.py` → fails (module missing).
- [ ] **Step 3: Implement `council/recall.py`.** Validate paths with `store.resolve` semantics (reject `..`, absolute, hidden parts). The display line uses `learn.display_line` (Task 2 adds the kinds `recall_retract`, `recall_restore`, `recall_keep`, `recall_unkeep`). Until Task 2 lands, build it via `display_line` with those kinds; Task 2 adds the words. Do Task 2's word table in this task if needed to pass, and keep it there.
- [ ] **Step 4: Run** the test file → PASS; full suite → still green.
- [ ] **Step 5: Commit** `feat(recall): withdrawal registry for closed topics`.

### Task 2: Skill kind and lessons (`council/learn.py`)

**Files:**
- Modify: `council/learn.py`
- Test: `tests/test_learn_kind.py`; modify `tests/test_learn_unused.py` (see Step 1)

**Interfaces:**
- Consumes: `Recall` (Task 1).
- Produces:
  - `KINDS = ("recipe","lesson")`, `LESSON_SOFT_MAX = 20`, `LESSON_BUDGET = 900`
  - `render_skill(..., kind: str = "recipe")`: writes `- **Kind:** lesson` only for lessons (recipes get no line, so existing notes stay byte-identical when revised as recipes).
  - `parse_skill(text)["kind"]`: `"lesson"` or `"recipe"`.
  - `Learning.write_skill(..., kind: str = "", new_lesson: bool = False)`: `kind=""` keeps the existing kind on revision, `recipe` on creation. On a new lesson (no `expected_sha`, `kind="lesson"`, `new_lesson=False`): if `_closest_lesson(title + " " + when)` finds one, raise nothing, write nothing, and return `{"similar": <path>, "notice": "A lesson like this exists: <path>. Sharpen it (council_read it, then council_skill with its name and expected_sha), or call again with new_lesson=true if this is really a different lesson."}`. When the live lesson count after writing exceeds `LESSON_SOFT_MAX`, append `" Lessons are many (N); consider merging."` to `notice`.
  - `Learning.lessons() -> list[tuple[str, dict]]`: live lessons (path, fields), established first, then newest.
  - `Learning.index(...)`: recipes only, and not withdrawn.
  - `Learning.match(...)`: recipes not withdrawn plus all lessons; each result gains `"kind"`.
  - `Learning.is_live_skill(path)`: unchanged meaning (a withdrawn recipe is still a live skill for feedback).
  - `Learning.live_among(paths)`: drops withdrawn recipes.
  - `DISPLAY_WORDS`: tr `established` becomes `"yerleşik"` (so "kalıcı" means only the new permanent mark). Add kinds for both languages: `recall_retract` ("Geri çekildi" / "Withdrawn"), `recall_restore` ("Geri getirildi" / "Restored"), `recall_keep` ("Kalıcı yapıldı" / "Marked permanent"), `recall_unkeep` ("Kalıcılık kaldırıldı" / "Permanent mark removed"), and `lesson_new` ("Ders öğrenildi" / "Lesson learned"), `lesson_edit` ("Ders keskinleştirildi" / "Lesson sharpened"). `write_skill` uses the lesson kinds for lessons.
  - Removed: `RETIRE_UNUSED_DAYS`, `Learning.tidy`.

- [ ] **Step 1: Tests first.**
  - `test_kind_roundtrip`: `parse_skill(render_skill(..., kind="lesson"))["kind"] == "lesson"`; a note without the line parses as `recipe`; `render_skill(..., kind="recipe")` has no `Kind` line.
  - `test_revision_keeps_kind`: create a lesson, revise it with `kind=""` → still lesson.
  - `test_similar_lesson_returns_pointer`: lesson "Önce yedek al, sonra değiştir" exists; new lesson "Değiştirmeden önce yedek al" with `kind="lesson"` returns `similar` = first path and creates no file; with `new_lesson=True` it is written.
  - `test_soft_max_notice`: with `LESSON_SOFT_MAX` monkeypatched to 1, the second lesson's notice contains `"Lessons are many"`.
  - `test_index_lists_recipes_only`, `test_index_skips_withdrawn_recipes`, `test_match_skips_withdrawn_recipe_keeps_lesson` (both in `projects/eski/skills/`, folder withdrawn via `Recall.apply`).
  - `test_no_age_retirement`: replace the body of `tests/test_learn_unused.py`: a candidate untouched for 400 days stays `candidate`. Assert `not hasattr(learn, "RETIRE_UNUSED_DAYS")` and `not hasattr(Learning, "tidy")`. Keep that file's muting tests if any.
  - `test_display_words`: `display_line("rule", ..., "tr", "established")` contains `"yerleşik"` and not `"kalıcı"`.
- [ ] **Step 2: Run** → failures.
- [ ] **Step 3: Implement.** `_closest_lesson` reuses `_stems`, `REPEAT_SHARE`, `REPEAT_MIN` like `_closest_rule`, comparing against each live lesson's `title + when`. Remove `tidy` and its two calls in `council/server.py` (lines calling `quietly("unused skills not tidied", learning.tidy)`). Leave old `learning.json` keys unread.
- [ ] **Step 4: Run** the new tests plus `tests/test_learn*.py tests/test_skill_*.py` → PASS; full suite green (fix tests that asserted `kalıcı` for established).
- [ ] **Step 5: Commit** `feat(learn): recipe and lesson kinds; no retirement by age`.

### Task 3: Context: lessons block, withdrawal filter, dates (`council/context.py`, `council/store.py`)

**Files:**
- Modify: `council/context.py`, `council/store.py`
- Test: `tests/test_context_recall.py`

**Interfaces:**
- Consumes: `Recall.filter()`, `Learning.lessons()`, `Learning.index()` (Tasks 1–2).
- Produces:
  - `Store.updated(path: str) -> str`: local date (`YYYY-MM-DD`) of the last git commit touching the note, cached in memory per (HEAD, path); `""` when it has no commit or git fails (never the file mtime).
  - `lessons_block(learning: Learning, budget: int = LESSON_BUDGET) -> str`: heading `[COUNCIL · lessons · learned together; they carry over to other work: keep them in mind]` then `- <title> — <when>` per lesson while it fits, then `more_line(n)` if some did not fit. `""` when none or on any error.
  - `_ordinary(store)` also excludes withdrawn paths (combine with `Recall(store).filter()`).
  - Relevant-note heads (both `relevant()` and the start `[Relevant notes]`) become `- <path> › <heading> · <YYYY-MM-DD>` (date omitted when `updated` is empty).
  - Session start (`bootstrap` and wherever `skills_index` is appended; find it with `grep -n skills_index council/*.py`): `lessons_block` goes right before the skill index; the index then gets `INDEX_BUDGET - len(lessons block)`.
  - `skills_block` lines become `- [ders] <path> — <when>` / `- [tarif] <path> — <when>` using the match result's `kind`.

- [ ] **Step 1: Tests first** (temp store with made-up notes):
  - `test_withdrawn_note_not_in_relevant`: a note in `projects/eski/` matching the query is in `relevant()` before `Recall.apply("retract","projects/eski/","Bitti.")` and absent after; `store.index.search` (plain) still finds it.
  - `test_kept_note_still_relevant`.
  - `test_lessons_block_at_start`: two lessons → bootstrap output contains the lessons heading before the skills heading; lessons are not in the skill index lines.
  - `test_relevant_head_has_date`: a hit head ends with `· ` + today's date.
  - `test_registry_broken_serves_normally`: write garbage into `geri-cekilenler.md` → `bootstrap()` and `relevant()` return their usual blocks.
  - `test_pointer_marks_kind`.
- [ ] **Step 2: Run** → failures.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** new tests and `tests/test_context*.py tests/test_skill_index.py tests/test_panel_start_plan.py tests/test_history_context.py` → PASS; full suite green. Budget tests that pin exact character counts may need their expectations moved by the lessons block; change only expectations, not budgets.
- [ ] **Step 5: Commit** `feat(context): lessons at start, closed topics withdrawn, dates on notes`.

### Task 4: Tools and agent instructions (`council/server.py`, `council/hook.py`, `council/cli.py`)

**Files:**
- Modify: `council/server.py`, `council/hook.py`, `council/cli.py`
- Test: `tests/test_recall_api.py`; update `tests/test_learn_api.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces:
  - MCP tool `council_recall(path: str, action: str, why: str = "", session_id: str = "") -> dict` → `Recall(store).apply(...)` via `run(...)`. Docstring: "Withdraw a closed topic's notes from what memory brings up unasked (`retract`, `why` required), bring them back (`restore`), or mark a note or folder permanent so nothing withdraws it (`keep`, only when the user asks) / `unkeep`. Nothing is deleted: search and read still find withdrawn notes. Withdraw when a topic is closed (the user says it is done, or the work is finished), never because a note is old."
  - `council_search` hits get `"updated"` and, when withdrawn, `"recalled_from": "<day> · <why>"`. `council_read` results get the same two fields.
  - `council_write`, `council_edit`, `council_skill` call `Recall(store).reopen_if_inside(path, "<tool name>")` after a successful write. If it returns a path, add `"reopened": <path>` to the result.
  - `council_skill` gains `kind: str = ""` and `new_lesson: bool = False`, passed through. Docstring adds: "`kind`: `recipe` (only helps when the same job comes again; the default) or `lesson` (carries over to other work: few, plain, in the user's language, tied to what happened). Before a new lesson, the server points you to a similar one to sharpen."
  - Instructions text (the module constant shown at the top of `server.py`): add after the learning paragraph: "Skills are recipes or lessons (council_skill kind). A closed topic's notes are withdrawn with council_recall, never deleted; a withdrawn topic that becomes active again is restored with council_recall restore (writing to its notes also brings it back). council_recall returns a `display` line like the learning tools." Mention `council_recall` in the sentence that lists tools returning a `display` line.
  - `council/hook.py`: add `"council_recall"` to `LEARNING`.
  - `council/cli.py`: `council check recall` prints `Recall(store).problems()`, one per line, exit 1 when any (mirror `check flags`).
- [ ] **Step 1: Tests first:**
  - `test_recall_tool_retract_restore` (call the tool functions the way `tests/test_learn_api.py` does).
  - `test_write_inside_withdrawn_reopens`: retract `projects/eski/`; `council_edit` a note there → result has `"reopened": "projects/eski/"`, registry no longer withdraws.
  - `test_feedback_does_not_reopen`: `council_skill_feedback` on a skill in a withdrawn folder leaves it withdrawn.
  - `test_search_marks_withdrawn`: hit has `recalled_from`; every hit has `updated`.
  - `test_instructions_mention_recall`: extend the word list in `tests/test_learn_api.py` with `"council_recall"`.
  - `test_check_recall_exit_code`.
  - `test_reopen_failure_does_not_fail_write`: monkeypatch `Recall.reopen_if_inside` to raise → `council_edit` still returns a sha.
- [ ] **Step 2: Run** → failures. **Step 3: Implement.** **Step 4: Run** → full suite green.
- [ ] **Step 5: Commit** `feat(server): council_recall tool; writes reopen closed topics`.

### Task 5: Panel section "Geri çekilenler" with restore

**Files:**
- Modify: `council/panel/app.py`, `council/panel/views.py`, `council/panel/text_tr.py`, `council/panel/static/panel.js`, `council/panel/static/panel.css` (only if needed)
- Test: `tests/test_panel_recall.py`; update `tests/test_panel_constants.py` / `tests/test_panel_js.py` if they pin the section list

**Interfaces:**
- Consumes: `Recall` (Task 1).
- Produces:
  - `SECTIONS` gains `"recall"`. `views.recall(data_dir, now) -> dict`: `{"withdrawn": [{"path","day","why","notes": int}], "kept": [{"path","day","why"}], "history": [str, last 10], "problems": [str]}` from a frozen store.
  - `POST <base>/api/recall/restore` with JSON `{"path": str}`: signed-in only, in `strict` (Origin required), opens a writable `Store(data_dir)`, calls `Recall(store).apply("restore", path, "panel", "")`, returns `{"ok": true}` or `{"error": ...}` (400 for an unknown path, 409 on Conflict, 500 otherwise, no exception text in the answer). Route placed before `/api/{section}`.
  - Update the module docstring of `app.py`: the panel now writes in three places: owner password, closing sessions, restoring a withdrawn topic.
  - Front end: a section titled `Geri çekilenler` with the intro line "Bu konuların notları yardımcılara kendiliğinden gelmez. Hiçbiri silinmedi." Each withdrawn topic is a row: path, day, why, "N not". The button `Geri getir` uses the panel's existing button class (Tek Kesik). On success the row disappears and the line `Geri getirildi: <path>` shows. Below it, `Kalıcı` lists kept items, or `Kalıcı işaretli not yok.` when there are none. Empty state: `Geri çekilmiş konu yok.` All copy goes in `text_tr.py`.
- [ ] **Step 1: Tests first** (follow `tests/test_panel_views.py` and `tests/test_panel_door.py` patterns):
  - `test_recall_view_lists_entries` with counts.
  - `test_restore_requires_sign_in` (401), `test_restore_requires_origin` (403 like the other strict routes), `test_restore_unknown_path_400`, `test_restore_ok_removes_line`.
  - `test_restore_then_reopen_is_noop`: restore, then `reopen_if_inside` on a note there returns None.
  - JS test if `tests/test_panel_js.py` runs node: the section renders rows and the button POSTs to `api/recall/restore`.
- [ ] **Step 2–4:** fail, implement, pass, full suite green.
- [ ] **Step 5: Commit** `feat(panel): Geri çekilenler section with restore`.

### Task 6: Docs and release notes

**Files:**
- Modify: `README.md`, `README.en.md` (tool list and one short paragraph each on recipes/lessons and withdrawal), `docs/tasarim/2026-12-20-hafiza-ve-ogrenme.md` (status line → `yapıldı (kod); veri işleri sunucudan sonra`), `council/panel/releases.json` only if it lists unreleased changes (check its format; do not bump the version).
- [ ] **Step 1:** Update the docs. **Step 2:** Full suite green, plus `python -m council.cli --help` runs. **Step 3:** Commit `docs: recipes, lessons and withdrawn topics`.

## Self-review notes

- Spec coverage: kind field, sharpen-first and soft max (Task 2); lessons at start (Task 3); dates (Tasks 3 and 4); registry, withdrawal effects, kept, never-withdrawable (Task 1); tool, reopen-on-write, instructions (Task 4); panel one-tap restore (Task 5); age retirement removed (Task 2); `council check` (Task 4). Data work and the booklet are not code; they are done after deployment by the session, per the spec.
- Date source: the date is the last git commit touching the note (`Store.updated`), cached in memory per (HEAD, path), with no index change. The file mtime is not used: it moves with a restore, a clone or an rsync.

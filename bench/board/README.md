# Board probe

Measurements taken before the board hook was written; the results are in
`docs/tasarim/2026-12-12-pano.md` under "Sonda sonuçları".

## Cost of one hook run

    python3 bench/board/hook_cost.py [--python PATH] [--hook PATH] [--runs 50]

Runs `~/.council/hook.py` 50 times with a PreToolUse event for `Read` (a tool the
hook ignores) and 50 bare `python -c pass` starts with the same interpreter, and
prints median and 95th percentile wall time of each. Use the interpreter the
hook is registered with (`--python`), since that is what an agent pays for.
`COUNCIL_WORKER=1` is set for every run, so nothing is sent to the memory.

## Host events

The other probe steps were one-off sessions, not scripts: a temporary folder with
a project-level hook file (`.claude/settings.json` for Claude Code,
`.agents/hooks.json` for Antigravity) whose command appends each raw event, with
a timestamp, to a log file; one short session on the cheapest model; the folder
deleted afterwards. The commands and what was seen are in the design document.

"""Skills and rules that describe the same work, shown side by side. Nothing here changes the memory.

Each live skill is reduced to the word stems of its title and When line, each dated rule line to the stems of
its text: the same stems the search and the repeat check of a new rule use (``learn._stems``). Two items are
alike when they share at least SIMILAR_MIN words and those are at least SIMILAR_SHARE of the shorter one's
words. Alike items are joined into groups (a group holds every item reachable through alike pairs).

The owner looks at the list once a week (the panel's Health page, ``council check similar``). At the first
session start of a week that has a group not seen the week before, the start context carries one line about
it. What was seen is kept in ``<data>/similar.json``, outside the vault.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re

from .learn import LIVE, STEM_PREFIX_MIN, Learning, _stem_hit, _stems, _words
from .store import RULES, Store, StoreError, now_local

SIMILAR_SHARE = 0.6
SIMILAR_MIN = 4
SEEN_FILE = "similar.json"
COMMON_SHOWN = 8  # words shown per group, longest first: short stems say little
_DATED = re.compile(r"^- (\d{4}-\d{2}-\d{2}(?:/\d{2})?):\s*(.*)$")
_RULE_FILE = re.compile(r"^(?:projects/[^/]+/)?rules\.md$")


def _items(store: Store) -> list[dict]:
    """Live skills and dated rule lines: kind, path, label (what a person reads) and words (stem groups)."""
    items = []
    for path, (_, fields) in sorted(Learning(store).skills().items()):
        if fields["status"] not in LIVE:
            continue
        items.append({"kind": "skill", "path": path, "label": fields["title"] or path,
                      "stems": _stems(f"{fields['title']} {fields['when']}")})
    for path in store.list():
        if not _RULE_FILE.match(path):
            continue
        try:
            text = store.read(path).text
        except StoreError:
            continue
        for line in text.splitlines():
            m = _DATED.match(line)
            if m and not m.group(2).startswith("[kapsam:"):  # a pointer to a project's rules, not a rule
                items.append({"kind": "rule", "path": path, "label": f"{m.group(1)}: {m.group(2)}",
                              "stems": _stems(m.group(2))})
    for it in items:
        it["words"] = _words(it["stems"])
    return [it for it in items if it["words"]]


def _shared(a: list[list[str]], b: list[list[str]]) -> list[str]:
    """The words of ``a`` that ``b`` also has (any form of one word counts once), by their shortest form."""
    by_key: dict[str, set[str]] = {}
    for o in b:
        by_key.setdefault(o[0][:STEM_PREFIX_MIN], set()).update(o)
    return [w[0] for w in a if (near := by_key.get(w[0][:STEM_PREFIX_MIN])) and any(_stem_hit(s, near) for s in w)]


def groups(store: Store, share: float = SIMILAR_SHARE, least: int = SIMILAR_MIN) -> list[dict]:
    """Groups of alike skills and rules, biggest first: ``members`` (kind, path, label) and ``common``, the
    words every pair that joined the group had in common."""
    items = _items(store)
    parent = list(range(len(items)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Two forms of one word share their first STEM_PREFIX_MIN letters (or are equal), so a pair that does not
    # share ``least`` such keys cannot share ``least`` words: only the rest is compared word by word.
    keys = [{w[0][:STEM_PREFIX_MIN] for w in it["words"]} for it in items]
    holders: dict[str, list[int]] = {}
    for i, ks in enumerate(keys):
        for k in ks:
            holders.setdefault(k, []).append(i)
    pairs: dict[tuple[int, int], int] = {}
    for held in holders.values():
        for x, i in enumerate(held):
            for j in held[x + 1:]:
                pairs[i, j] = pairs.get((i, j), 0) + 1
    common: dict[int, set[str]] = {}
    for (i, j), n in sorted(pairs.items()):
        if n < least:
            continue
        a, b = items[i]["words"], items[j]["words"]
        both = _shared(a, b)
        if len(both) >= least and len(both) >= share * min(len(a), len(b)):
            ri, rj = root(i), root(j)
            parent[rj] = ri
            common[ri] = common.pop(ri, set()) | common.pop(rj, set()) | set(both)
    by_root: dict[int, list[int]] = {}
    for i in range(len(items)):
        by_root.setdefault(root(i), []).append(i)
    out = []
    for r, members in by_root.items():
        if len(members) < 2:
            continue
        out.append({"members": [{k: items[i][k] for k in ("kind", "path", "label")} for i in members],
                    "common": sorted(sorted(common.get(r, set()), key=lambda w: (-len(w), w))[:COMMON_SHOWN])})
    out.sort(key=lambda g: (-len(g["members"]), g["members"][0]["path"]))
    return out


def key(group: dict) -> str:
    """What a group is known by from one week to the next: its members."""
    return "|".join(sorted(f"{m['path']}#{m['label']}" if m["kind"] == "rule" else m["path"]
                           for m in group["members"]))


def weekly_line(store: Store, today: dt.date | None = None) -> str:
    """At the first call of a week: one line when a group is there that the previous week did not have.
    Later calls that week give "". Never raises: the start context must be served."""
    try:
        today = today or now_local().date()
        week = "%d-W%02d" % today.isocalendar()[:2]
        path = store.data / SEEN_FILE
        try:
            seen = json.loads(path.read_text(encoding="utf-8"))
            seen = seen if isinstance(seen, dict) else {}
        except (OSError, ValueError):
            seen = {}
        if seen.get("week") == week:
            return ""
        found = groups(store)
        keys = [key(g) for g in found]
        new = [k for k in keys if k not in set(seen.get("groups") or [])]
        tmp = store.data / f".{SEEN_FILE}.tmp"
        tmp.write_text(json.dumps({"week": week, "groups": keys}, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)
        if not new:
            return ""
        return (f"{len(new)} new group(s) of skills or rules that look alike ({len(found)} in all): tell the user "
                "once; they can look at them side by side on the panel's Health page or with "
                "`council check similar`. Change nothing unless asked.")
    except Exception:
        logging.getLogger("council").exception("weekly similar line left out")
        return ""


def render(found: list[dict]) -> str:
    if not found:
        return "similar: none\n"
    lines = [f"similar: {len(found)} group(s) of skills or rules that look alike"]
    for n, g in enumerate(found, 1):
        lines.append(f"  {n}. common words: {', '.join(g['common'])}")
        for m in g["members"]:
            where = m["path"] if m["kind"] == "skill" else f"{m['path']}  {m['label'][:100]}"
            lines.append(f"     {m['kind']:5}  {where}")
    return "\n".join(lines) + "\n"

"""What of the memory is shown in Notion, and how its text is written there.

Reads only. ``docs`` turns the vault into pages (one per note, skill, rule and plan); ``to_notion`` puts a note's
Markdown into the dialect Notion reads; ``patches`` finds the few passages that differ between two versions, so a
changed note does not have to be written anew (blocks count against a free workspace for ever).
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
from dataclasses import dataclass, field

from .items import FOLDER, PLANS, one
from .learn import LIVE, Learning, find_secret, is_retired, is_skill
from .shorten import KEPT_DIR
from .store import RULES, SESSIONS, Store, StoreError

LISTS = ("notes", "skills", "rules", "plans")
# Session records, daily logs, raw imports, lines as they were before they were shortened.
LEFT_OUT = ("log/", "sessions/", "history/", "imported/", f"{FOLDER}/", KEPT_DIR + "/")
LEFT_OUT_NOTES = {SESSIONS, "journal.md"}
LINES_MAX, CHARS_MAX = 1500, 150_000  # of one page: under Notion's limits on a request
RULE_TITLE = 120

_RULE = re.compile(r"^- (?:(\d{4}-\d{2}-\d{2})(?:[^:\n]|:\d){0,40}: +)?(\S.*)$")
_AREA = re.compile(r"^[-*]? ?\**(?:Area|Alan)\**: *\**(.+?)\**$", re.I)


@dataclass
class Doc:
    key: str
    list: str
    title: str
    props: dict = field(default_factory=dict)  # field name -> plain value
    body: str = ""
    source: str = ""  # the note it comes from

    @property
    def sha(self) -> str:
        data = json.dumps([self.title, self.props, self.body], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(data.encode("utf-8")).hexdigest()[:16]


def _split_title(path: str, text: str) -> tuple[str, str]:
    """The note's title and the text under it."""
    lines = text.lstrip("\ufeff").strip().splitlines()
    if lines and (m := re.match(r"^# +(\S.*)$", lines[0])):
        return one(m.group(1), 200), "\n".join(lines[1:]).strip()
    return path.rsplit("/", 1)[-1].removesuffix(".md"), "\n".join(lines)


def _project(path: str) -> str:
    parts = path.split("/")
    return parts[1] if parts[0] == "projects" and len(parts) > 2 else ""


def _is_rules(path: str) -> bool:
    return path == RULES or bool(re.fullmatch(r"projects/[^/]+/rules\.md", path))


def _plain(text: str) -> str:
    out = []
    for i, piece in enumerate(re.split(r"(`[^`]*`)", text)):
        out.append(piece if i % 2 else re.sub(r"(?<!\\)([$<])", r"\\\1", piece))
    return "".join(out)


def to_notion(text: str) -> str:
    """Text outside code keeps its meaning: "$" would start a formula and "<" a tag, a heading goes no deeper than
    four, and a wiki link has no page to lead to."""
    out, fence, quiet = [], "", False
    lines = text.splitlines()
    for line in lines:
        bare = line.lstrip()
        if fence:
            out.append(line)
            if bare.startswith(fence) and not bare.strip(fence[0]).strip():
                fence = ""
            continue
        if m := re.match(r"(`{3,}|~{3,})", bare):
            fence = m.group(1)
            out.append(line)
            continue
        line = re.sub(r"^#{5,}(?= )", "####", line)
        line = re.sub(r"\[\[([^\]\n]+)\]\]", r"`\1`", line)
        line = _plain(line)
        blank = not line.strip()
        if blank and quiet:
            continue
        quiet = blank
        out.append(line.rstrip())
    if fence:
        out.append(fence)  # an open fence would swallow whatever is added later
    if len(out) > LINES_MAX or sum(len(x) + 1 for x in out) > CHARS_MAX:
        kept, size = [], 0
        for line in out[:LINES_MAX]:
            size += len(line) + 1
            if size > CHARS_MAX:
                break
            kept.append(line)
        if sum(1 for x in kept if re.match(r"\s*(`{3,}|~{3,})", x)) % 2:
            kept.append("```")
        out = [*kept, "", "…", "", "(The rest of this note is in COUNCIL.)"]
    return "\n".join(out).strip()


def docs(store: Store, lists, exclude=()) -> tuple[list[Doc], list[tuple[str, str]]]:
    """The pages of ``lists``, and (note, why) for each one held back because it looks like it carries a secret."""
    lists, held, out = set(lists), [], []
    exclude = tuple(x.casefold() for x in exclude)

    def text_of(path):
        try:
            return store.read(path).text
        except (StoreError, OSError, ValueError):
            return None

    def safe(path, text):
        if why := find_secret(text):
            held.append((path, why))
        return not why

    skills = Learning(store).skills() if "skills" in lists else {}
    for path in store.list():
        if exclude and path.casefold().startswith(exclude):
            continue
        if path.startswith(PLANS):
            if "plans" in lists and (text := text_of(path)) is not None and safe(path, text):
                title, body = _split_title(path, text)
                area = next((m.group(1) for x in body.splitlines()[:10] if (m := _AREA.match(x.strip()))), "")
                out.append(Doc(path, "plans", title, {"area": one(area, 80).replace(",", " /")}, to_notion(body), path))
        elif is_skill(path):
            if path in skills and skills[path][1]["status"] in LIVE:
                text, f = skills[path]
                out.append(Doc(path, "skills", one(f["title"], 200),
                               {"project": _project(path), "when": one(f["when"], 1000), "kind": f["kind"],
                                "tested": f["status"] == "established"}, to_notion(_split_title(path, text)[1]), path))
        elif _is_rules(path):
            if "rules" in lists and (text := text_of(path)) is not None:
                seen = set()
                for line in text.splitlines():
                    if not (m := _RULE.match(line)):
                        continue
                    day, rule = m.group(1) or "", " ".join(m.group(2).split())
                    key = f"{path}#{hashlib.sha256(f'{day} {rule}'.encode()).hexdigest()[:12]}"
                    if key in seen or not safe(path, line):
                        continue
                    seen.add(key)
                    short = rule if len(rule) <= RULE_TITLE else rule[:RULE_TITLE].rsplit(" ", 1)[0] + "…"
                    out.append(Doc(key, "rules", short, {"project": _project(path), "date": day,
                                                         "text": rule if short != rule else ""}, "", path))
        elif ("notes" in lists and not is_retired(path) and not path.startswith(LEFT_OUT)
              and path not in LEFT_OUT_NOTES and "/skills/" not in f"/{path}"):
            if (text := text_of(path)) is not None and safe(path, text):
                title, body = _split_title(path, text)
                out.append(Doc(path, "notes", title, {"project": _project(path), "path": path}, to_notion(body), path))
    return out, held


def blocks(doc: Doc) -> int:
    """About how many of a workspace's blocks the page takes."""
    return 1 + sum(1 for line in doc.body.splitlines() if line.strip())


PATCH_MAX = 60


def patches(old: str, new: str) -> list[dict] | None:
    """Search-and-replace steps from ``old`` to ``new``, each ``old_str`` found exactly once in ``old``; None when
    rewriting the page is the better way."""
    a, b = old.splitlines(), new.splitlines()
    if not a or not b:
        return None
    match = difflib.SequenceMatcher(None, a, b, autojunk=False) if len(a) * len(b) < 4_000_000 else None
    if match is None or match.ratio() < 0.5:
        return None
    spans = []  # [a1, a2, b1, b2], widened until the old text is unique, merged when they touch
    for tag, a1, a2, b1, b2 in match.get_opcodes():
        if tag == "equal":
            continue
        while True:
            piece = "\n".join(a[a1:a2])
            if piece.strip() and b2 > b1 and old.count(piece) == 1:  # a line that only goes needs a neighbour
                break
            if a1 == 0 and a2 == len(a):
                return None
            if a1 > 0:
                a1, b1 = a1 - 1, b1 - 1
            if a2 < len(a) and (a1 == 0 or not "\n".join(a[a1:a2]).strip() or old.count("\n".join(a[a1:a2])) != 1):
                a2, b2 = a2 + 1, b2 + 1
            if b1 < 0 or b2 > len(b):
                return None
        if spans and a1 <= spans[-1][1]:
            spans[-1][1], spans[-1][3] = max(a2, spans[-1][1]), max(b2, spans[-1][3])
        else:
            spans.append([a1, a2, b1, b2])
    steps = [{"old_str": "\n".join(a[a1:a2]), "new_str": "\n".join(b[b1:b2])} for a1, a2, b1, b2 in spans]
    text = old
    for s in steps:  # proof: the steps, in order, give the new text
        if text.count(s["old_str"]) != 1:
            return None
        text = text.replace(s["old_str"], s["new_str"], 1)
    return steps if steps and len(steps) <= PATCH_MAX and text == "\n".join(b) else None

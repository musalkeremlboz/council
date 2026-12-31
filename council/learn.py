"""Self-improvement: skill notes the agent writes after solving something worth repeating.

Why a module of its own: the store stays a plain note vault, while this layer knows the
skill format, refuses secrets, and keeps ``learning.json`` (ledger, later rules and feedback).
``learning.json`` is never cached: the server and the CLI are separate processes, so every
operation reads it from disk and every change is saved under the store's write lock.
"""

from __future__ import annotations

import datetime as dt
import functools
import hashlib
import json
import math
import os
import re
import shutil
import uuid
from pathlib import PurePosixPath

from .index import build_query, fold
from .store import RULES, Store, StoreError, now_local, sha_of

MAX_SKILL_CHARS = 4000
MAX_WHEN_CHARS = 200
MAX_TITLE_CHARS = 80
MAX_RULE_CHARS = 300
STATE_FILE = "learning.json"
SESSION_KEY = 16  # sessions are keyed by this many leading characters of the session id
SESSION_SHORT = 8  # and shown in notes by this many
REPEAT_SHARE = 0.6  # a new rule is a possible repeat when it shares this share of its stems with a rule...
REPEAT_MIN = 3  # ...and at least this many stems
PROMOTE_AFTER = 3  # a candidate becomes established after 'helped' feedback in this many different sessions
RETIRE_WRONG = 2  # a skill retires after this many 'wrong' feedbacks...
RETIRE_NOT_HELPED = 5  # ...or after 'not_helped' from this many different sessions and 'helped' from none
OUTCOMES = ("helped", "not_helped", "wrong", "applied")
HEAD_WEIGHT = 4.0  # a message word in a skill's title or When line counts this many times its rarity
MIN_HEAD_WORDS = 2  # a skill is offered only when this many different message words are in its title or When line...
MIN_SCORE = 6.0  # ...and its score, divided by the square root of the message's word count, reaches this
SKILL_LIMIT = 2  # skills offered for one message...
SECOND_SHARE = 0.85  # ...the second only when its score is at least this share of the first: one right skill beats two maybes
POINTER_WHEN_CHARS = 200  # a pointer line carries at most this much of the skill's When
RARITY_LIBRARY = 10  # rarity counts the library as at least this big, so scores do not depend on how many skills exist
INDEX_BUDGET = 3000  # characters of the skill index served at session start, heading and "more" line included
INDEX_LIMIT = 5  # skills listed at session start: a skill is also pointed at when a message fits it, so a long list only fills the context
STEM_PREFIX_MIN = 4  # a stem matches a longer one it prefixes only when it has this many characters
# Measured on the first two weeks of real use (2026-12-05): past MUTE_AFTER pointers in a row that nobody opened,
# no skill was opened from a later pointer, and those pointers were 9% of all; with 3 instead, seven openings went.
MUTE_AFTER = 4  # a skill pointed at this many times in a row without being opened is no longer offered with a message
SKILLS_KEPT = 1024  # skill texts whose fields and stems are remembered; a library is far smaller
KINDS = ("recipe", "lesson")  # a recipe helps when the same job comes again; a lesson carries over to other jobs
LESSON_SOFT_MAX = 20  # past this many live lessons a new one is still written, with a note to merge
LESSON_BUDGET = 900  # characters of the lessons section at session start (taken out of INDEX_BUDGET)

# ---------- paths and names ----------


def _parts(path: str) -> tuple[str, ...]:
    return PurePosixPath(path.replace("\\", "/")).parts


def _skill_dir_depth(parts: tuple[str, ...]) -> int | None:
    """Index of the 'skills' folder in a skill path, or None when the path is not under one."""
    if parts[:1] == ("skills",):
        return 0
    if len(parts) > 2 and parts[0] == "projects" and parts[2] == "skills":
        return 2
    return None


def is_skill(path: str) -> bool:
    """A live skill: skills/<name>.md or projects/<p>/skills/<name>.md (not the retired folder)."""
    parts = _parts(path)
    i = _skill_dir_depth(parts)
    return i is not None and len(parts) == i + 2 and parts[-1].endswith(".md")


def is_retired(path: str) -> bool:
    parts = _parts(path)
    i = _skill_dir_depth(parts)
    return i is not None and len(parts) == i + 3 and parts[i + 1] == "retired" and parts[-1].endswith(".md")


# Names Windows will not open as files, whatever the extension.
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def slug(text: str) -> str:
    """Safe file-name part: folded ASCII words joined by '-', so it can never climb out of a folder."""
    out = "-".join(re.findall(r"[a-z0-9]+", fold(text)))[:60].strip("-")
    if not out or out == "retired":
        raise StoreError(f"cannot make a safe name from {text!r}; use letters or digits (and not 'retired')")
    if out in _RESERVED:
        raise StoreError(f"{out!r} is a reserved file name on Windows; pick another name")
    return out


def skill_path(title: str, project: str = "", retired: bool = False) -> str:
    base = f"projects/{slug(project)}/skills" if project.strip() else "skills"
    return f"{base}/{'retired/' if retired else ''}{slug(title)}.md"


# ---------- secret check ----------

_KEYWORDS = r"password|passwd|parola|şifre|sifre|secret|token|api_key|api-key|apikey"
_SECRETS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("API token", re.compile(r"(?<![\w-])sk-[A-Za-z0-9_-]{20,}")),
    ("GitHub token", re.compile(r"(?<![\w-])gh[pousr]_[A-Za-z0-9]{20,}")),
    ("Notion token", re.compile(r"(?<![\w-])ntn_[A-Za-z0-9]{30,}")),
    ("Slack token", re.compile(r"(?<![\w-])xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("AWS key", re.compile(r"(?<![\w-])AKIA[0-9A-Z]{16}")),
    ("bearer token", re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("JWT", re.compile(r"(?<![\w-])eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}")),
    ("Google API key", re.compile(r"(?<![\w-])AIza[0-9A-Za-z_-]{35}")),
    ("password in a URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/@]+@", re.IGNORECASE)),
    # A value with no digit is prose ("token: Refreshing the page"), not a secret.
    ("password or key assignment", re.compile(rf"(?:{_KEYWORDS})[ \t]*[:=][ \t]*(?=\S*\d)\S{{6,}}", re.IGNORECASE)),
]


def find_secret(text: str) -> str | None:
    """Short label of the first secret-looking thing in ``text``, else None."""
    for label, pattern in _SECRETS:
        if pattern.search(text):
            return label
    return None


# ---------- skill note format ----------


def render_skill(title: str, when: str, steps: str, learned_from: str, pitfalls: str = "",
                 status: str = "candidate", source: str = "", revised: str = "", kind: str = "recipe",
                 critical: bool = False) -> str:
    lines = [f"# {title}", "", f"- **When:** {when}", f"- **Status:** {status}"]
    if kind == "lesson":  # recipes carry no line, so notes written before kinds existed stay byte-identical
        lines.append("- **Kind:** lesson")
    if critical:
        lines.append(CRITICAL_LINE)
    if source:
        lines.append(f"- **Source:** {source}")
    if revised:
        lines.append(f"- **Revised:** {revised}")
    lines += ["", "## Steps", steps.strip()]
    if pitfalls.strip():
        lines += ["", "## Pitfalls", pitfalls.strip()]
    lines += ["", "## Learned from", learned_from.strip(), ""]
    return "\n".join(lines)


CRITICAL_LINE = "- **Critical:** yes"  # the librarian never moves such a skill by itself; no line when it is not
_FIELD = re.compile(r"^- \*\*(When|Status|Kind|Critical|Source|Revised):\*\* ?(.*)$", re.MULTILINE)
_SECTION = re.compile(r"^## (Steps|Pitfalls|Learned from)[ \t]*$", re.MULTILINE)


def parse_skill(text: str) -> dict:
    """Read a skill note back into fields; anything missing comes back as an empty string."""
    head = re.match(r"# (.*)", text)
    out = {"title": head.group(1).strip() if head else "", "when": "", "status": "", "kind": "", "critical": "", "source": "",
           "revised": "", "steps": "", "pitfalls": "", "learned_from": ""}
    marks = list(_SECTION.finditer(text))
    first = marks[0].start() if marks else len(text)
    for m in _FIELD.finditer(text[:first]):
        out[m.group(1).lower()] = m.group(2).strip()
    out["kind"] = "lesson" if out["kind"] == "lesson" else "recipe"
    out["critical"] = out["critical"].lower() in ("yes", "evet")
    keys = {"Steps": "steps", "Pitfalls": "pitfalls", "Learned from": "learned_from"}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out[keys[m.group(1)]] = text[m.end():end].strip()
    return out


_STATUS_LINE = re.compile(r"^- \*\*Status:\*\*")


def _with_status(text: str, status: str) -> str | None:
    """``text`` with the Status line of its header (the lines before the first ``## ``) set to ``status``.

    Changed by position, never by a text match over the whole note: the steps may quote a Status
    line. None when the header has no Status line or more than one.
    """
    rows = text.split("\n")
    end = next((i for i, row in enumerate(rows) if row.startswith("## ")), len(rows))
    found = [i for i in range(end) if _STATUS_LINE.match(rows[i])]
    if len(found) != 1:
        return None
    rows[found[0]] = f"- **Status:** {status}"
    return "\n".join(rows)


def _with_critical(text: str, on: bool) -> str | None:
    """``text`` with the critical line of its header set or taken off; None when the header has no single Status line."""
    rows = text.split("\n")
    end = next((i for i, row in enumerate(rows) if row.startswith("## ")), len(rows))
    head = [row for row in rows[:end] if not row.startswith("- **Critical:**")]
    found = [i for i, row in enumerate(head) if _STATUS_LINE.match(row)]
    if len(found) != 1:
        return None
    if on:
        head.insert(found[0] + 1, CRITICAL_LINE)
    return "\n".join(head + rows[end:])


LIVE = ("candidate", "established")  # statuses a skill is offered with


INDEXABLE = re.compile(r"(projects/[a-z0-9-]+/)?skills/[a-z0-9-]+\.md")
_LEAD_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def more_line(n: int) -> str:
    """The index's closing line, for the ``n`` live skills it leaves out."""
    return f"[… {n} more not listed]\n"


def more_skills(n: int) -> str:
    """The same for the skill index, with the way to the others."""
    return f"[… {n} more: one that fits a message is named with it, council_search finds the others]\n"


def as_skill(path: str, text: str) -> dict | None:
    """Fields of a note that counts as a skill, else None: the note is then an ordinary one.

    It must sit in a live skills folder, be complete (title, When, Steps, Learned from), say
    candidate, established or retired in its Status line, and hold nothing find_secret objects
    to: a note put there by other means never reaches the skills block without a skill's checks.
    A retired one still counts, so a half-finished retirement stays out of every context.
    """
    if not is_skill(path):
        return None
    fields = _checked_fields(text)
    return dict(fields) if fields is not None else None


@functools.lru_cache(maxsize=SKILLS_KEPT)
def _checked_fields(text: str) -> dict | None:
    """The part of ``as_skill`` that depends on the text alone. Every message asks it about every skill, and the
    answer for a text never changes, so it is worked out once per text. Callers get a copy."""
    fields = parse_skill(text)
    if not all(fields[k] for k in ("title", "when", "steps", "learned_from")):
        return None
    if fields["status"] not in (*LIVE, "retired") or find_secret(text):
        return None
    return fields


def _stamp(session: str) -> str:
    day = now_local().date().isoformat()
    return f"{day}, session {session[:SESSION_SHORT]}" if session else day


_DATED = re.compile(r"^- \d{4}-\d{2}-\d{2}")
_STEM = re.compile(r'"([^"]+)"\*')


# A statement that something works often introduces a *different* request. Only trim
# a completed clause when a substantial request follows it. Explicit search stays literal.
_RESOLVED = re.compile(
    r"\b(?:sorunsuz|cozuldu|halle(?:ttim|dildi)|duzeldi|hata yok|sorun yok|bozuk bir sey yok|"
    r"sorun da cikmadi|duzgun.{0,40}calisiyor|works? (?:well|fine|perfectly)|"
    r"(?:is|looks?) (?:fine|good|resolved|fixed|sorted)|no (?:issues?|problems?)|"
    r"without (?:a miss|issues?)|(?:not|nobody\S*) [^.?!]{0,32}broken|"
    r"in (?:good|decent) shape|not looking to|happy with)\b"
)


# "Not resolved" is an open problem, and "please fix it" names its subject only in the sentence before.
_NEGATED = re.compile(r"\b(?:degil\w*|hic|not|never|hardly|barely|no longer|\w{2,}m[aeiu](?:di|mis|yor|yacak|yecek)\w*|"
                      r"\w{2,}m[ae]z(?:di|mis)?)\b|n['’]t\b")
_REFERS_BACK = re.compile(r"\b(?:bun(?:u|a|un|da|dan|lar\w*)|sun(?:u|a|un)|on(?:u|a|un)|boyle|it|its|this|that|them|these|those)\b")
_REFERS_WITHIN = 9  # words: further on, the pronoun usually stands for something the request itself names


def _still_open(clause: str, matched: str, rest: str) -> bool:
    return bool(_NEGATED.search(clause.replace(matched, " ", 1))
                or _REFERS_BACK.search(" ".join(rest.split()[:_REFERS_WITHIN])))


def current_request(query: str) -> str:
    folded = fold(query)
    start = 0
    for match in _RESOLVED.finditer(folded):
        boundary = re.search(r"[.;!](?=\s)|,?\s+(?:ama|ancak|but|instead|simdi)\s+", folded[match.end():])
        if boundary:
            after = match.end() + boundary.end()
            before = max((m.end() for m in re.finditer(r"[.;!?](?=\s)", folded[:match.start()])), default=0)
            clause = folded[before:match.end() + boundary.start()]
            if len(query[after:].split()) >= 4 and not _still_open(clause, match.group(), folded[after:]):
                start = after
    return query[start:].strip()


_GENERIC = frozenset("proje projesi project notes notlar notlari plan genel".split())


def _named(project: str, title: str, terms: set[str]) -> bool:
    """Whether a message with the words ``terms`` names this project: its folder, a word of it, or its title."""
    folder = project.split("-")
    if set(folder).issubset(terms):
        return True
    title = re.split(r"\s[-–—·|(]|:", title, maxsplit=1)[0]  # "Compass: sailing school" is known as Compass
    names = {w for w in [*folder, *re.findall(r"[a-z0-9]+", fold(title))] if len(w) >= 4} - _GENERIC
    return any(t.startswith(n) or (len(t) >= 5 and n.startswith(t)) for n in names for t in terms)


def _stems(text: str) -> set[str]:
    """The content stems search would use for ``text`` (filler words dropped)."""
    return set(_STEM.findall(build_query(text, content_only=True)))


def _stem_hit(stem: str, stems: set[str]) -> bool:
    """Whether ``stem`` equals a stem in ``stems`` or is a prefix of one (or the other way round)."""
    return any(stem == o or (min(len(stem), len(o)) >= STEM_PREFIX_MIN and (o.startswith(stem) or stem.startswith(o)))
               for o in stems)


class _Held:
    """A set of stems that answers ``_stem_hit`` by lookup instead of comparing with every stem in it."""

    def __init__(self, stems):
        self.stems = frozenset(stems)
        self.starts = frozenset(o[:n] for o in self.stems for n in range(STEM_PREFIX_MIN, len(o) + 1))

    def hit(self, stem: str) -> bool:
        return (stem in self.stems or stem in self.starts
                or any(stem[:n] in self.stems for n in range(STEM_PREFIX_MIN, len(stem))))


@functools.lru_cache(maxsize=SKILLS_KEPT)
def _skill_stems(head: str, body: str) -> tuple[_Held, _Held]:
    """The stems of a skill's title and When line, and those of the whole skill."""
    first = _stems(head)
    return _Held(first), _Held(first | _stems(body))


def _words(stems: set[str]) -> list[list[str]]:
    """``stems`` grouped into words: forms of one word ("sistem", "sistemi", "sistemim") count once."""
    words: list[list[str]] = []
    for stem in sorted(stems, key=lambda s: (len(s), s)):
        for word in words:
            if _stem_hit(stem, {word[0]}):
                word.append(stem)
                break
        else:
            words.append([stem])
    return words


def _closest_rule(text: str, lines: list[str]) -> str | None:
    """The dated rule line most like ``text`` when it is similar enough to be a possible repeat."""
    mine = _stems(text)
    best, best_common = None, 0
    for line in lines:
        common = len(mine & _stems(line.split(": ", 1)[-1]))
        if common > best_common:
            best, best_common = line, common
    if best is not None and best_common >= REPEAT_MIN and best_common >= REPEAT_SHARE * len(mine):
        return best
    return None


def _similar_procedure(when, steps, fields):
    """Both the trigger and the action must agree. A shared title alone is weak evidence."""
    for new, old in ((when, fields["when"]), (steps, fields["steps"])):
        if _normalized(new) == _normalized(old):
            continue
        a, b = _stems(new), _stems(old)
        if not a or not b:
            return False
        # Require support from both the shorter and the longer wording.
        common = min(sum(_stem_hit(x, b) for x in a), sum(_stem_hit(x, a) for x in b))
        if common < 3 or common < .8 * min(len(a), len(b)) or common < .6 * max(len(a), len(b)):
            return False
    return True


def _normalized(text):
    # Keep order, numbers and command arguments. Ignore list labels and prose punctuation.
    text = re.sub(r"(?m)^[ \t]*(?:[0-9]+[.)]|[-*•])[ \t]+", "", text)
    return " ".join(fold(text).split()).rstrip(" .!?")


def _observation_key(path, kind, when, steps):
    parts = [path.rsplit("/", 1)[0], kind, _normalized(when), _normalized(steps)]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def _defer(reason, advice):
    return {"deferred": True, "reason": reason,
            "notice": f"No skill saved. {advice} Keep one-off details in council_session."}


_RATING_WORDS = frozenset("likely possible useful critical important necessary very risk risky high "
                          "olasi muhtemel gerekli faydali kritik onemli cok riskli yuksek".split())


def _review_value(basis, evidence, assessment, when, steps):
    """Check future utility before recording even the first observation. No guesses for old clients."""
    reuse, need = assessment["reuse"], assessment["necessity"]
    if reuse not in ("", "unlikely", "possible", "likely"):
        raise StoreError("reuse must be unlikely, possible or likely")
    if need not in ("", "low", "useful", "critical"):
        raise StoreError("necessity must be low, useful or critical")
    for field in ("next_use", "benefit"):
        value = assessment[field]
        if len(value) > 300 or find_secret(value):
            raise StoreError(f"provide a short {field} without secrets (300 characters maximum)")
        assessment[field] = " ".join(value.split())
    if basis == "requested":  # the user asked for it: that is the assessment
        return None
    if not all(assessment.values()):
        return _defer("assessment_required", "Assess reuse and necessity. Give a concrete next_use and benefit.")
    if reuse == "unlikely" or need == "low":
        return _defer("low_value", "Do not save unlikely or trivial work.")
    if basis == "repeat" and reuse != "likely":
        return _defer("uncertain_reuse", "Wait for evidence of likely future use.")

    # Reject labels, repeated filler and copied fields. The agent must still judge the actual facts.
    def words(text):
        return set(re.findall(r"[^\W_]+", fold(text))) - _RATING_WORDS

    future, benefit = words(assessment["next_use"]), words(assessment["benefit"])
    existing = (words(when), words(steps))
    if (min(len(future), len(benefit)) < 3 or future == benefit
            or future in existing or benefit in existing):
        return _defer("weak_rationale", "Explain what makes another use foreseeable and what the note would prevent.")
    if basis == "costly":
        cost = words(evidence)
        if need != "critical" or len(cost) < 3 or cost in (*existing, future):
            return _defer("insufficient_cost", "Reserve costly for critical harm. Describe the concrete loss in evidence.")
    return None


def _closest_lesson(text: str, lessons: list[tuple[str, dict]]) -> str | None:
    """Path of the live lesson most like ``text`` (a title and When line) when it is similar enough to be a repeat.

    The same test as ``_closest_rule``: REPEAT_SHARE of the new stems, at least REPEAT_MIN of them, in common.
    """
    mine = _stems(text)
    best, best_common = None, 0
    for path, fields in lessons:
        common = len(mine & _stems(f"{fields['title']} {fields['when']}"))
        if common > best_common:
            best, best_common = path, common
    if best is not None and best_common >= REPEAT_MIN and best_common >= REPEAT_SHARE * len(mine):
        return best
    return None


# ---------- the learning layer ----------


# ---------- the line the user is shown ----------
# One fixed line per event, built here and nowhere else, so every agent and app shows the same thing: the agent
# ends its reply with it unchanged, or the client's hook shows it and the agent writes nothing.
MARK = "◉ COUNCIL"
DISPLAY_SUBJECT = 90  # characters of a title or rule kept in the line
DISPLAY_WORDS = {
    "en": {"skill_new": "Skill learned", "skill_edit": "Skill revised", "rule": "Rule added", "undone": "Undone",
           "candidate": "candidate", "established": "established", "retired": "retired",
           "undo": 'say "undo" to take it back', "recall_retract": "Withdrawn", "recall_restore": "Restored",
           "recall_keep": "Marked permanent", "recall_unkeep": "Permanent mark removed",
           "lesson_new": "Lesson learned", "lesson_edit": "Lesson sharpened",
           "skill_retired": "Skill moved to the depot", "skill_merged": "Skills merged",
           "skill_restored": "Skill brought back", "critical_on": "Marked critical",
           "critical_off": "Critical mark removed", "shortened": "Note shortened"},
    "tr": {"skill_new": "Beceri öğrenildi", "skill_edit": "Beceri güncellendi", "rule": "Kural eklendi",
           "undone": "Geri alındı", "candidate": "aday", "established": "yerleşik", "retired": "emekli",
           "undo": '"geri al" yazarsanız geri alınır', "recall_retract": "Geri çekildi",
           "recall_restore": "Geri getirildi", "recall_keep": "Kalıcı yapıldı",
           "recall_unkeep": "Kalıcılık kaldırıldı", "lesson_new": "Ders öğrenildi",
           "lesson_edit": "Ders keskinleştirildi", "skill_retired": "Beceri depoya kaldırıldı",
           "skill_merged": "Beceriler birleştirildi", "skill_restored": "Beceri geri getirildi",
           "critical_on": "Kritik yapıldı", "critical_off": "Kritik işareti kaldırıldı", "shortened": "Not kısaltıldı"},
}
_TURKISH_ONLY = frozenset("ığşİĞŞ")  # letters Turkish has and the languages it could be taken for do not


def display_lang(text: str) -> str:
    """Language of the line: $COUNCIL_LANG when it names one we have, else that of the words being saved."""
    forced = os.environ.get("COUNCIL_LANG", "").strip().lower()[:2]
    if forced in DISPLAY_WORDS:
        return forced
    return "tr" if _TURKISH_ONLY.intersection(text) else "en"


def display_line(kind: str, subject: str, lang: str, status: str = "") -> str:
    """The line for one event: mark, what happened, to what, its status, how to undo it."""
    words = DISPLAY_WORDS[lang]
    subject = " ".join(subject.split())
    if len(subject) > DISPLAY_SUBJECT:
        subject = subject[:DISPLAY_SUBJECT - 1].rstrip() + "…"
    parts = [MARK, words[kind], subject]
    if status in words:
        parts.append(words[status])
    # "undo" takes back what was learned or moved to the depot, not a recall or a mark
    if kind not in ("undone", "skill_restored") and not kind.startswith(("recall_", "critical_")):
        parts.append(words["undo"])
    return " · ".join(parts)


SHOW = ("show the user the line in `display`: end your reply with it, alone on the last line and exactly as it "
        "is (plain text; no panel, HTML or rewording). If a hook says the app has shown it already, write nothing.")


class Learning:
    def __init__(self, store: Store):
        self.store = store
        self.state_path = store.data / STATE_FILE

    # state: always read from disk, always saved under the store's write lock
    def _load(self) -> dict:
        try:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return state if isinstance(state, dict) else {}

    def _save(self, state: dict) -> None:
        self._keep_bad_copy()
        tmp = self.state_path.with_name(f".{STATE_FILE}.tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.state_path)

    def _keep_bad_copy(self) -> None:
        """An unreadable state file is about to be replaced: keep it as learning.json.bad so history is not lost."""
        try:
            ok = isinstance(json.loads(self.state_path.read_text(encoding="utf-8")), dict)
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            ok = False
        if not ok:
            shutil.copyfile(self.state_path, self.state_path.with_name(f"{STATE_FILE}.bad"))

    def _record(self, entry: dict, *, consumed="") -> None:
        with self.store._locked():
            state = self._load()
            ledger = state.get("ledger")
            if not isinstance(ledger, list):
                ledger = state["ledger"] = []
            ledger.append(entry)
            if consumed and isinstance(state.get("observations"), dict):
                state["observations"].pop(consumed, None)
            self._save(state)

    def propose_skill(self, *args, basis="repeat", evidence="", **kwargs):
        """Agent entry point. Serialize the similarity check and write across workers."""
        with self.store._locked(".skill.lock"):
            return self.write_skill(*args, **kwargs, basis=basis, evidence=evidence)

    def _independent(self, token, session, learned_from, task, path):
        """Count work once even when several agents describe it differently."""
        from .workshop import key

        if not session.strip():
            return False
        with self.store._locked():
            if self.store.write_guard:
                self.store.write_guard(path)
            source = key(" ".join(fold(learned_from).split()).strip(" .!?"))
            sid = key(session.strip())
            state = self._load()
            signals = state.setdefault("observations", {})
            first = signals.get(token)
            if isinstance(first, dict) and first.get("session") and first.get("source"):
                if first.get("task"):
                    # A missing job must not let a peer bypass a known assignment.
                    return bool(task and task != first["task"] and sid != first["session"])
                if not task:
                    return False
            # Seed a verifiable origin in place of legacy session-only or untracked evidence.
            # A deferred experience stays in the session card. Store only identifiers here.
            signals[token] = dict(session=sid, task=task, source=source)
            self._save(state)
            return False

    def _consider(self, path, kind, when, steps, basis, evidence, distinct):
        if basis not in ("repeat", "requested", "costly"):
            raise StoreError("basis must be repeat, requested or costly")
        if basis != "repeat" and not evidence.strip():
            raise StoreError("describe the user's request or the specific cost of another failure in evidence")
        if len(evidence) > 400 or find_secret(evidence):
            raise StoreError("provide short evidence without secrets")
        # The archive remains byte-identical. Its routing table is private learning
        # state, like feedback. Never promote an archived copy back over a merge.
        folder = path.rsplit("/", 1)[0]
        routes = self._load().get("skill_redirects")
        if isinstance(routes, dict) and path in routes and not self.store.exists(path):
            from .librarian import Librarian
            target = routes[path] and Librarian(self).gone(path)
            if target is None and basis == "requested":
                pass  # An explicit request can restore a standalone retirement.
            elif (isinstance(target, str) and (folder == "skills" or target.rsplit("/", 1)[0] in (folder, "skills"))
                  and self.live_among([target]) == [target]):
                return {"similar": target, "notice": f"Already merged. Read {target} before proposing an edit."}
            else:
                return _defer("archived", "This procedure is in the depot. Check current guidance first; if it is needed "
                              "again, bring it back with council_librarian(action=restore).")
        return self._duplicate(path, kind, when, steps, distinct)

    def _duplicate(self, path, kind, when, steps, distinct, *, editing=False):
        folder = path.rsplit("/", 1)[0]
        trigger, procedure = _normalized(when), _normalized(steps)
        for other, (_, fields) in self.skills().items():
            if editing and other == path:
                continue
            if fields["status"] not in LIVE or fields["kind"] != kind:
                continue
            if kind == "recipe" and other.rsplit("/", 1)[0] != folder:
                continue
            same = trigger == _normalized(fields["when"]) and procedure == _normalized(fields["steps"])
            if other == path or same or (not distinct and _similar_procedure(when, steps, fields)):
                return {"similar": other, "notice": f"Read {other} before saving. Improve it with expected_sha "
                        "if this experience adds something. No new skill was written."}
        return None

    def write_skill(self, name: str, when: str, steps: str, learned_from: str, pitfalls: str = "",
                    project: str = "", expected_sha: str = "", session: str = "", kind: str = "",
                    new_lesson: bool = False, *, basis: str | None = None, evidence: str = "", job: str = "",
                    reuse: str = "", necessity: str = "", next_use: str = "", benefit: str = "") -> dict:
        """Create a candidate skill, or revise one (status, source and kind stay) when ``expected_sha`` matches.

        ``kind`` is recipe or lesson; empty keeps the kind of the note being revised, recipe on creation.
        A new lesson like one that exists is not written: the answer points at that lesson instead (unless
        ``new_lesson``).
        """
        if kind not in ("", *KINDS):
            raise StoreError(f"kind must be one of {', '.join(KINDS)}")
        if "\n" in when.strip() or "\r" in when.strip():
            raise StoreError("When must be a single line")
        title, when = " ".join(name.split()), " ".join(when.split())
        if len(title) > MAX_TITLE_CHARS:
            raise StoreError(f"name is too long ({len(title)} characters); keep it to {MAX_TITLE_CHARS}")
        path = skill_path(title, project)
        if not when:
            raise StoreError("When is required: one line saying when this skill applies")
        if len(when) > MAX_WHEN_CHARS:
            raise StoreError(f"When is too long ({len(when)} characters); keep it to {MAX_WHEN_CHARS}")
        for name, value in (("steps", steps), ("learned_from", learned_from)):
            if not value.strip():
                raise StoreError(f"{name} is required")
        for name, value in (("steps", steps), ("pitfalls", pitfalls), ("learned_from", learned_from)):
            if any(line.startswith(("# ", "## ")) for line in value.splitlines()):
                raise StoreError(f"{name} has a line starting with a level 1 or 2 heading; it would break the note's "
                                 "structure (level 3 and deeper are fine)")
        if len(steps) + len(pitfalls) + len(learned_from) > MAX_SKILL_CHARS:
            raise StoreError(f"skill is too long; steps, pitfalls and learned_from together may use {MAX_SKILL_CHARS} characters")
        secret = find_secret("\n".join((title, when, steps, pitfalls, learned_from)))
        if secret:
            raise StoreError(f"refused: looks like a secret ({secret})")

        token = task = ""
        assessment = dict(reuse=reuse, necessity=necessity, next_use=next_use, benefit=benefit)
        if basis is not None and not expected_sha:
            decision = self._consider(path, kind or "recipe", when, steps, basis, evidence, kind == "lesson" and new_lesson)
            if decision:
                return decision
            if decision := _review_value(basis, evidence, assessment, when, steps):
                return decision
            if session.strip() or job:
                from .workshop import Workshop
                task = Workshop(self.store).learning_task(session, project, job)
            token = _observation_key(path, kind or "recipe", when, steps)
            if basis == "repeat" and not self._independent(token, session, learned_from, task, path):
                return _defer("first_use", "Wait for independent reuse in another session and task. Pass your job if available.")

        if basis not in (None, "requested") and not expected_sha:
            from .librarian import Librarian
            if full := Librarian(self).full(path):
                return _defer("shelf_full", f"{full} Make room first: council_librarian(action=report) names skills that "
                              "repeat each other; widen one of them with expected_sha, then merge or retire the rest.")

        promoting = False  # a recipe revised into a lesson is a new lesson as far as repeats go
        if kind == "lesson" and expected_sha and not new_lesson:
            try:
                promoting = parse_skill(self.store.read(path).text)["kind"] != "lesson"
            except (StoreError, OSError, ValueError):
                promoting = False  # a missing note fails below, as before
        if kind == "lesson" and (not expected_sha or promoting) and not new_lesson:
            if similar := _closest_lesson(f"{title} {when}", [r for r in self.lessons() if r[0] != path]):
                return {"similar": similar,
                        "notice": f"A lesson like this exists: {similar}. Sharpen it (council_read it, then "
                                  "council_skill with its name and expected_sha), or call again with "
                                  "new_lesson=true if this is really a different lesson."}
        stamp, retired_path = _stamp(session), skill_path(title, project, retired=True)
        before: str | None = None  # text an undo restores: the old version, or the retired note of a comeback
        status, source, revised, critical = "candidate", stamp, "", False
        if expected_sha:
            before = self.store.read(path).text  # missing note -> StoreError
            if basis is not None and not as_skill(path, before):
                raise StoreError("expected_sha can only revise an existing skill")
            old = parse_skill(before)
            status, source, revised = old["status"] or "candidate", old["source"] or stamp, stamp
            critical = old["critical"]
            kind = kind or old["kind"]
            if basis is not None and (kind, when, steps) != (old["kind"], old["when"], old["steps"]):
                if match := self._duplicate(path, kind, when, steps, kind == "lesson" and new_lesson, editing=True):
                    return match
        elif not kind and self.store.exists(retired_path) and not self.store.exists(path):
            try:
                kind = parse_skill(self.store.read(retired_path).text)["kind"]  # a comeback keeps its kind
            except (StoreError, OSError, ValueError):
                pass
        kind = kind or "recipe"
        text = render_skill(title, when, steps, learned_from, pitfalls, status, source, revised, kind, critical)
        # Comeback: move the retired note to its live path first, then write over it, so a note exists throughout.
        retired_path_used: str | None = None
        if expected_sha:
            note = self.store.write(path, text, expected_sha, f"skill edit: {path}")
        elif not self.store.exists(path) and self.store.exists(retired_path):
            before, retired_path_used = self.store.read(retired_path).text, retired_path
            moved = self.store.move(retired_path, path, f"skill {path} rewritten; back from retired")
            note = self.store.write(path, text, moved.sha, f"skill new: {path}")
        else:
            note = self.store.write(path, text, "", f"skill new: {path}")
        edited = bool(expected_sha)
        what = "lesson" if kind == "lesson" else "skill"
        self._record({"id": uuid.uuid4().hex[:8], "ts": now_local().isoformat(timespec="seconds"),
                      "kind": "skill_edit" if edited else "skill_new", "path": path,
                      "session": session[:SESSION_KEY], "before": before, "retired_path": retired_path_used,
                      "after": note.sha, "undone": False,
                      **({"task": task} if task else {}),
                      **({"basis": basis, "evidence": evidence} if basis and not edited else {}),
                      **({"assessment": assessment} if token and basis != "requested" else {})}, consumed=token)
        verb = "Revised" if edited else "Learned"
        display = display_line(f"{what}_{'edit' if edited else 'new'}" if what == "lesson"
                               else "skill_edit" if edited else "skill_new", title,
                               display_lang(" ".join((title, when, steps))), status)
        notice = f"{verb} {what} '{title}' ({status}) and saved it as {path}; {SHOW}"
        if kind == "lesson" and len(many := self.lessons()) > LESSON_SOFT_MAX:
            notice += f" Lessons are many ({len(many)}); consider merging."
        if basis is not None and not edited:
            from .librarian import Librarian
            if over := Librarian(self).full(path, room=0):
                notice += f" {over} Offer the user to merge or retire some (council_librarian)."
        return {"path": path, "sha": note.sha, "status": status, "display": display, "notice": notice}

    def add_rule(self, text: str, project: str = "", session: str = "") -> dict:
        """Append a dated rule line to the rules note; a rule on a subject already covered is flagged, not refused."""
        if "\n" in text.strip() or "\r" in text.strip():
            raise StoreError("a rule must be a single line")
        text = " ".join(text.split())
        if not text:
            raise StoreError("rule text is required")
        if len(text) > MAX_RULE_CHARS:
            raise StoreError(f"rule is too long ({len(text)} characters); keep it to {MAX_RULE_CHARS}")
        secret = find_secret(text)
        if secret:
            raise StoreError(f"refused: looks like a secret ({secret})")
        path = f"projects/{slug(project)}/rules.md" if project.strip() else RULES
        exists = self.store.exists(path)
        old = self.store.read(path).text if exists else f"# Rules: {' '.join(project.split())}\n\n"
        existing = [ln for ln in old.splitlines() if _DATED.match(ln)]
        repeat = _closest_rule(text, existing)

        line = f"- {now_local().date().isoformat()}: {text}"
        rows = old.split("\n")
        at = max((i for i, ln in enumerate(rows) if _DATED.match(ln)), default=None)
        if at is None:
            new = old + ("" if old.endswith("\n") else "\n") + line + "\n"
        else:
            rows.insert(at + 1, line)
            new = "\n".join(rows)
        # The sha of what we read makes a concurrent change a Conflict instead of a lost line.
        note = self.store.write(path, new, sha_of(old) if exists else "", f"rule: {path}")
        self._record({"id": uuid.uuid4().hex[:8], "ts": now_local().isoformat(timespec="seconds"), "kind": "rule",
                      "path": path, "line": line, "repeat_of": repeat, "session": session[:SESSION_KEY],
                      "undone": False})
        notice = f"Added a rule to {path}; {SHOW}"
        if repeat:
            notice += (f" It may repeat an existing rule ({repeat}); say so in their language before that line "
                       "and ask whether to keep both.")
        return {"path": path, "sha": note.sha, "display": display_line("rule", text, display_lang(text)),
                "notice": notice, "possible_repeat": repeat}

    # ---------- undo ----------

    def unlearn(self, session: str = "") -> dict:
        """Undo the latest learning not yet undone (of ``session`` when given); refuses when its note changed since."""
        key = session[:SESSION_KEY]
        ledger = self._load().get("ledger")
        entry = next((e for e in reversed(ledger if isinstance(ledger, list) else [])
                      if isinstance(e, dict) and not e.get("undone") and (not key or e.get("session") == key)), None)
        if entry is None:
            raise StoreError("nothing to undo" + (" in this session" if key else ""))
        path, kind = entry.get("path"), entry.get("kind")
        if kind == "skill_retired" and isinstance(entry.get("moved"), list):
            return self._undo_retired(entry)
        if kind == "shortened" and isinstance(path, str) and isinstance(entry.get("pairs"), list):
            from .shorten import Shortener
            out = Shortener(self.store).undo(entry)
            self._mark_undone(entry)
            return out
        if not isinstance(path, str) or kind not in ("rule", "skill_edit", "skill_new"):
            raise StoreError("the latest ledger entry is damaged or of an unknown kind; not undoing anything")

        def changed() -> StoreError:
            return StoreError(f"{path} changed since it was learned; not undoing it. Look at the note and fix it by hand")

        if kind == "rule":
            note = self.store.read(path) if self.store.exists(path) else None
            rows = note.text.split("\n") if note else []
            if rows.count(entry["line"]) != 1:
                raise changed()
            subject = entry["line"].partition(": ")[2] or entry["line"]
            lang = display_lang(subject)
            rows.remove(entry["line"])
            self.store.write(path, "\n".join(rows), note.sha, f"undo rule: {path}")
        else:
            note = self.store.read(path) if self.store.exists(path) else None
            if note is None or (entry.get("after") and note.sha != entry["after"]):
                raise changed()
            subject, lang = parse_skill(note.text)["title"] or path, display_lang(note.text)
            if kind == "skill_edit":
                self.store.write(path, entry["before"], note.sha, f"undo skill edit: {path}")
            else:
                if entry.get("retired_path"):  # a comeback: the retired note returns first, so nothing is ever lost
                    self.store.write(entry["retired_path"], entry["before"], "", f"undo comeback: {entry['retired_path']}")
                self.store.remove(path, f"undo skill new: {path}")
        self._mark_undone(entry, forget=path if kind == "skill_new" else "")
        return {"undone": kind, "path": path, "display": display_line("undone", subject, lang),
                "notice": f"Undone ({kind.replace('_', ' ')}) in {path}; {SHOW}"}

    def _mark_undone(self, entry: dict, forget: str = "") -> None:
        with self.store._locked():
            state = self._load()
            for e in state.get("ledger", []):
                if isinstance(e, dict) and e.get("id") == entry["id"]:
                    e["undone"] = True
            if forget and isinstance(state.get("skills"), dict):
                state["skills"].pop(forget, None)  # a new skill under the same name must not inherit these counters
            self._save(state)

    def _undo_retired(self, entry: dict) -> dict:
        from .librarian import Librarian
        there = [m["to"] for m in entry["moved"] if self.store.exists(m["to"])]
        if not there:
            raise StoreError("the skills moved to the depot are no longer there; not undoing it")
        back = Librarian(self).restore(there)["restored"]
        text = self.store.read(back[0]).text
        return {"undone": "skill_retired", "path": back[0], "restored": back,
                "display": display_line("undone", ", ".join(parse_skill(self.store.read(p).text)["title"] for p in back),
                                        display_lang(text)),
                "notice": f"Brought {len(back)} skill(s) back from the depot; {SHOW}"}

    # ---------- feedback, promotion and retirement ----------

    @staticmethod
    def _skill_state(state: dict, path: str) -> dict:
        skills = state.get("skills")
        if not isinstance(skills, dict):
            skills = state["skills"] = {}
        entry = skills.get(path)
        if not isinstance(entry, dict):
            entry = skills[path] = {}
        if not isinstance(entry.get("helped"), list):
            entry["helped"] = []
        if not isinstance(entry.get("not_helped"), list):
            entry["not_helped"] = []
        if not isinstance(entry.get("wrong"), int):
            entry["wrong"] = 0
        return entry

    @staticmethod
    def _verdict(entry: dict) -> str:
        """What the counters say about a skill: 'retire', 'promote' or 'keep'."""
        if entry["wrong"] >= RETIRE_WRONG or (len(entry["not_helped"]) >= RETIRE_NOT_HELPED and not entry["helped"]):
            return "retire"
        return "promote" if len(entry["helped"]) >= PROMOTE_AFTER else "keep"

    def _settle(self, path: str, verdict: str) -> dict:
        """Carry out a verdict on the note itself; returns the skill's resulting path and status.

        Called after the counters are saved and the lock released: the store takes the same
        lock for each note change, and the lock is not re-entrant. A note the verdict cannot be
        carried out on (unreadable, no single Status line in its header, a retired twin in the
        way) is left as it is: one bad note must not break feedback or the skills block.
        """
        status = ""
        try:
            note = self.store.read(path)
            status = parse_skill(note.text)["status"] or "candidate"
            if verdict == "keep" or (verdict == "promote" and status != "candidate"):
                return {"path": path, "status": status}
            new = "retired" if verdict == "retire" else "established"
            if status != new:
                text = _with_status(note.text, new)
                if text is None:
                    return {"path": path, "status": status}
                self.store.write(path, text, note.sha, f"skill {new}: {path}")
                status = new  # what the note now says, should the move below fail
            if verdict == "promote":
                return {"path": path, "status": status}
            parts = list(_parts(path))
            parts.insert(-1, "retired")
            retired = "/".join(parts)
            self.store.move(path, retired, f"skill retired: {path}")
        except (StoreError, OSError, ValueError):  # ValueError: a note that is not UTF-8
            return {"path": path, "status": status}
        with self.store._locked():  # a comeback under the same name must start with fresh counters
            state = self._load()
            if isinstance(state.get("skills"), dict) and state["skills"].pop(path, None) is not None:
                self._save(state)
        return {"path": retired, "status": "retired"}

    @staticmethod
    def _evidence_key(session: str) -> str:
        """Key a session's evidence is counted under; without a session id the day stands in for it."""
        return session[:SESSION_KEY] or f"day:{now_local().date().isoformat()}"

    def _canonical(self, path: str) -> str | None:
        """``path`` the way the store keys it (what ``council_read`` served), or None if the store refuses it
        or no file of exactly that name is there (a case-insensitive file system serves ``skills/X.md`` for
        ``skills/x.md``, but the note is only ever listed under the name it has). Every part of the path is
        compared with the directory listing: the resolved path cannot be used, since Windows rewrites it in
        the spelling on disk."""
        try:
            canonical, _ = self.store.resolve(path)
            at = self.store.vault
            for part in PurePosixPath(canonical).parts:
                if part not in os.listdir(at):
                    return None
                at = at / part
            return canonical
        except (StoreError, OSError, ValueError):
            return None

    def is_live_skill(self, path: str) -> bool:
        """Whether ``path`` is a skill that is live now; a retired one, an ordinary note, a missing path or one
        the store refuses is not. Spellings of the same path the store resolves alike count alike."""
        if not isinstance(path, str) or (path := self._canonical(path)) is None or not is_skill(path):
            return False
        try:
            fields = as_skill(path, self.store.read(path).text)
        except (StoreError, OSError, ValueError):  # refused, gone, unreadable or not UTF-8
            return False
        return fields is not None and fields["status"] in LIVE

    def live_among(self, paths: list[str]) -> list[str]:
        """The given paths that are live skills, as the store keys them, in the given order, without repeats;
        the rest are dropped, and so are recipes of a withdrawn topic (a lesson is never withdrawn)."""
        from .recall import Recall  # not at the top: recall imports this module
        shown = Recall(self.store).filter()
        out: list[str] = []
        for path in paths:
            canonical = self._canonical(path) if isinstance(path, str) else None
            if canonical is not None and canonical not in out and self.is_live_skill(canonical):
                if not shown(canonical) and not self.is_live_lesson(canonical):
                    continue
                out.append(canonical)
        return out

    def is_live_lesson(self, path: str) -> bool:
        """An ordinary note in a skills folder must not inherit the lesson exception."""
        if not is_skill(path):
            return False
        try:
            fields = as_skill(path, self.store.read(path).text)
            return bool(fields and fields["status"] in LIVE and fields["kind"] == "lesson")
        except (StoreError, OSError, ValueError):
            return False

    def feedback(self, name: str, outcome: str, session: str = "", project: str = "", job: str = "") -> dict:
        """Record whether a skill helped; may promote it to established or retire it.

        ``name`` is the skill's path as the context and the review question show it (``project`` is
        then ignored), or its title, slugged under ``project``.
        """
        if outcome not in OUTCOMES:
            raise StoreError(f"outcome must be one of {', '.join(OUTCOMES)}")
        given = name.strip().replace("\\", "/")
        path = given if is_skill(given) else skill_path(name, project)
        live = self.skills().get(path)
        if live is None or live[1]["status"] not in LIVE:
            raise StoreError(f"no live skill named {name!r} at {path}")
        key = session.strip()[:SESSION_KEY]
        from .workshop import Workshop
        with self.store._locked():
            scope = path.split("/")[1] if path.startswith("projects/") else ""
            try:
                task = Workshop(self.store).learning_task(session, scope, job) if session or job else ""
            except StoreError:
                if job:
                    raise
                task = ""  # waiting for a turn, or several tasks: the outcome counts for the session
            signal = "task:" + task if task else self._evidence_key(key)
            if self.store.write_guard:
                self.store.write_guard(path)
            state = self._load()
            entry = self._skill_state(state, path)
            birth = next((r for r in reversed(state.get("ledger", [])) if isinstance(r, dict)
                          and r.get("kind") == "skill_new" and r.get("path") == path and not r.get("undone")), {})
            # A creator can report a result, but cannot establish usefulness in a later session.
            own = outcome == "helped" and ((key and key == birth.get("session"))
                                             or (task and task == birth.get("task")))
            bucket = "creator_helped" if own else "wrong_sessions" if outcome == "wrong" else outcome
            if not isinstance(entry.get(bucket), list):
                entry[bucket] = []
            if signal in entry[bucket] or (key and any(
                    isinstance(event, dict) and event.get("path") == path and event.get("outcome") == outcome
                    and event.get("session") == key and (not birth or event.get("ts", "") >= birth.get("ts", ""))
                    for event in state.get("feedback", []))):
                return {"path": path, "status": live[1]["status"]}
            entry[bucket].append(signal)
            if outcome == "wrong":
                entry["wrong"] += 1
            events = state.get("feedback")
            if not isinstance(events, list):
                events = state["feedback"] = []
            events.append({"ts": now_local().isoformat(timespec="seconds"), "path": path,
                           "outcome": outcome, "session": key, **({"task": task} if task else {})})
            self._save(state)
            verdict = self._verdict(entry)
        if verdict == "retire" and live[1]["critical"]:
            return {"path": path, "status": live[1]["status"],
                    "notice": "This skill is marked critical, so it stays although it was reported not to work. Correct it "
                              "now with council_skill and expected_sha, or ask the user whether to give it up."}
        return self._settle(path, verdict)

    def skills(self) -> dict[str, tuple[str, dict]]:
        """Every note in a live skills folder that counts as a skill (see ``as_skill``), by path: its
        text and fields. A note that cannot be read is left out."""
        out = {}
        for path in self.store.skill_paths():
            if not is_skill(path):
                continue
            try:
                text = self.store.read_listed(path)
            except (OSError, ValueError):  # gone since listing, unreadable, or not UTF-8
                continue
            if (fields := as_skill(path, text)) is not None:
                out[path] = (text, fields)
        return out

    @staticmethod
    def _rank(f: dict) -> tuple[bool, str]:
        day = next((m.group() for v in (f["revised"], f["source"]) if (m := _LEAD_DATE.match(v))), "")
        return f["status"] == "established", day

    def lessons(self) -> list[tuple[str, dict]]:
        """Live lessons as (path, fields): established first, then the newest. Never filtered by a withdrawal."""
        rows = [(p, f) for p, (_, f) in self.skills().items() if f["kind"] == "lesson" and f["status"] in LIVE]
        rows.sort(key=lambda r: r[0])
        rows.sort(key=lambda r: self._rank(r[1])[1], reverse=True)
        rows.sort(key=lambda r: self._rank(r[1])[0], reverse=True)
        return rows

    def _project_title(self, project: str) -> str:
        path = f"projects/{project}/project.md"
        try:
            text = self.store.read(path).text if self.store.exists(path) else ""
        except (StoreError, OSError, ValueError):
            return ""
        return next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")

    def index(self, budget: int = INDEX_BUDGET, reserve: int = 0, query: str | None = None,
              limit: int = INDEX_LIMIT) -> tuple[list[str], int]:
        """Paths of at most ``limit`` live recipes to list, in order, and how many are left out (lessons have their own section;
        recipes of a withdrawn topic are neither listed nor counted).

        Those that fit ``query`` come first; then established before candidate, the later revision (else source)
        date and the path. A path is
        taken only while ``reserve`` plus the lines so far plus the "more" line still fit in ``budget``;
        a line is never cut. A path that is not a plain slug is not counted at all.
        """
        from .recall import Recall  # not at the top: recall imports this module
        shown = Recall(self.store).filter()
        rows = []
        muted = self._muted() if query is not None else set()
        terms = set(re.findall(r"[a-z0-9]+", fold(current_request(query or ""))))
        fits = {m["path"] for m in self.match(query, limit)} if terms else set()
        named: dict[str, bool] = {}
        for path, (_, f) in self.skills().items():
            if f["status"] not in LIVE or f["kind"] == "lesson" or not INDEXABLE.fullmatch(path) or not shown(path):
                continue
            if path in muted:
                continue
            project = path.split("/")[1] if path.startswith("projects/") else ""
            if terms and project:
                if project not in named:
                    named[project] = _named(project, self._project_title(project), terms)
                if not named[project] and not _named(path.rsplit("/", 1)[1].split("-")[0].removesuffix(".md"), "", terms):
                    continue
            established, day = self._rank(f)
            rows.append(((path in fits, bool(terms and project), established), day, path))
        rows.sort(key=lambda r: r[2])  # stable sorts, least important key first
        rows.sort(key=lambda r: r[1], reverse=True)
        rows.sort(key=lambda r: r[0], reverse=True)
        paths, used = [], reserve
        for i, (_, _, path) in enumerate(rows):
            line = len(f"- {path}\n")
            left = len(rows) - i - 1
            if i == limit or used + line + (len(more_skills(left)) if left else 0) > budget:
                break
            paths.append(path)
            used += line
        return paths, len(rows) - len(paths)

    def match(self, query: str, limit: int = SKILL_LIMIT) -> list[dict]:
        """Live skills worth offering for ``query``, best first.

        Every live skill is scored, not only those a vault-wide search ranks high: ordinary notes
        sharing the words must not crowd a skill out. A message word found in the title or When line
        counts HEAD_WEIGHT times its rarity, a word found only in the body counts its rarity once.
        The sum is divided by the square root of the number of words in the message, so a long
        message does not match by length alone. A skill is offered with at least MIN_HEAD_WORDS
        different words in its title or When line and a score of MIN_SCORE: the body alone, where
        any long message finds some of its words, never brings a skill up.
        """
        request = current_request(query)
        words = _words(_stems(request))
        # Trimming background must not turn a weak overlap into a strong match.
        # Count the original message and the remaining request equally for length.
        length = len(words) if request == query.strip() else (len(words) + len(_words(_stems(query)))) / 2
        if not words:
            return []
        from .recall import Recall  # not at the top: recall imports this module
        shown = Recall(self.store).filter()
        live = {p: v for p, v in self.skills().items()
                if v[1]["status"] in LIVE and (v[1]["kind"] == "lesson" or shown(p))}
        if not live:
            return []
        stems = {p: _skill_stems(f"{f['title']} {f['when']}", f"{f['steps']} {f['pitfalls']} {f['learned_from']}")
                 for p, (_, f) in live.items()}
        n = max(len(live), RARITY_LIBRARY)  # floored: a small library must not shrink every score
        rarity = []  # of each word: that of its rarest form
        for word in words:
            df = min(sum(1 for _, whole in stems.values() if whole.hit(s)) for s in word)
            rarity.append(math.log(1 + n / max(df, 1)))
        out = []
        muted = self._muted()
        for path, (text, fields) in live.items():
            if path in muted:  # pointed at again and again, never opened: the index and a search still find it
                continue
            head, whole = stems[path]
            total, in_head = 0.0, 0
            for word, rare in zip(words, rarity):
                if any(head.hit(s) for s in word):
                    total += HEAD_WEIGHT * rare
                    in_head += 1
                elif any(whole.hit(s) for s in word):
                    total += rare
            score = total / math.sqrt(length)
            if in_head >= MIN_HEAD_WORDS and score >= MIN_SCORE:
                out.append({"path": path, "title": fields["title"], "status": fields["status"],
                            "kind": fields["kind"], "text": text, "score": round(score, 3)})
        out.sort(key=lambda m: -m["score"])
        return out[:limit]

    def offer(self, query: str) -> list[dict]:
        """The skill to hand over for a message: the best match, and a second one only when it fits almost as well."""
        found = self.match(query)
        return [m for m in found if m["score"] >= SECOND_SHARE * found[0]["score"]]

    # ---------- use: pointers nobody opens, candidates nobody uses ----------

    @staticmethod
    def _unopened(entry: object) -> int:
        value = entry.get("unopened") if isinstance(entry, dict) else None
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0

    def note_pointed(self, paths: list, session: str = "") -> None:
        """Count one pointer for each of these live skills; opening a skill starts its count again."""
        live = self.live_among(paths)
        if not live:
            return
        with self.store._locked():
            state = self._load()
            for path in live:
                entry = self._skill_state(state, path)
                if session:
                    sessions = entry.setdefault("pointer_sessions", [])
                    if session[:SESSION_KEY] in sessions:
                        continue
                    sessions.append(session[:SESSION_KEY])
                entry["unopened"] = self._unopened(entry) + 1
            self._save(state)

    def note_opened(self, path: str) -> None:
        """A live skill was opened: it is offered again, and it counts as used today."""
        live = self.live_among([path])
        if not live:
            return
        with self.store._locked():
            state = self._load()
            entry = self._skill_state(state, live[0])
            entry["unopened"] = 0
            entry.pop("pointer_sessions", None)
            entry["opened"] = now_local().isoformat(timespec="seconds")
            self._save(state)

    def _muted(self) -> set[str]:
        skills = self._load().get("skills")
        if not isinstance(skills, dict):
            return set()
        return {path for path, entry in skills.items() if self._unopened(entry) >= MUTE_AFTER}

    def note_review_asked(self) -> None:
        """Count one time the agent asked the user to review what it learned."""
        with self.store._locked():
            state = self._load()
            asked = state.get("reviews")
            if not isinstance(asked, list):
                asked = state["reviews"] = []
            asked.append(now_local().isoformat(timespec="seconds"))
            self._save(state)

    def reuse(self) -> dict:
        """First 30 days of observed skills with a full window and an identifiable origin session."""
        state = self._load()
        now = now_local()
        window = dt.timedelta(days=30)
        events = {}
        for event in state.get("feedback", []):
            if isinstance(event, dict) and event.get("session"):
                events.setdefault(event.get("path"), []).append(event)
        eligible = applied = helped = 0
        for row in state.get("ledger", []):
            if not isinstance(row, dict) or row.get("kind") != "skill_new" or not row.get("session") or row.get("undone"):
                continue
            try:
                birth = dt.datetime.fromisoformat(row["ts"])
                if now - birth < window:
                    continue
            except (TypeError, ValueError, KeyError):
                continue
            eligible += 1
            seen = set()
            for event in events.get(row.get("path"), []):
                if (event["session"] == row["session"]
                        or (row.get("task") and row["task"] == event.get("task"))):
                    continue
                try:
                    if birth <= dt.datetime.fromisoformat(event["ts"]) < birth + window:
                        seen.add(event.get("outcome"))
                except (TypeError, ValueError, KeyError):
                    continue
            applied += "applied" in seen
            helped += "helped" in seen
        return {"eligible": eligible, "applied": applied, "helped": helped,
                "rate": helped / eligible if eligible else None}

    def summary(self, days: float = 7) -> dict:
        """What was learned in the last ``days``, plus how many skills are established or retired right now."""
        state = self._load()
        cutoff = now_local() - dt.timedelta(days=days)

        def recent(ts) -> bool:
            try:
                return dt.datetime.fromisoformat(ts) >= cutoff
            except (TypeError, ValueError):
                return False

        def events(key: str) -> list[dict]:
            raw = state.get(key) if isinstance(state.get(key), list) else []
            return [e for e in raw if isinstance(e, dict) and recent(e.get("ts"))]

        ledger = events("ledger")
        kinds = [e.get("kind") for e in ledger]
        reviews = state.get("reviews") if isinstance(state.get("reviews"), list) else []
        verdicts = [e.get("outcome") for e in events("feedback") if e.get("outcome") != "applied"]
        paths = self.store.list()
        # skills() skips a note that vanished or cannot be read since listing: a count must not fail usage.
        established = sum(1 for _, fields in self.skills().values() if fields["status"] == "established")
        return {
            "reviews_asked": sum(1 for ts in reviews if recent(ts)),
            "skills_new": kinds.count("skill_new"), "skills_revised": kinds.count("skill_edit"),
            "rules": kinds.count("rule"), "undone": sum(1 for e in ledger if e.get("undone")),
            "established": established, "retired": sum(1 for p in paths if is_retired(p)),
            "helped_rate": verdicts.count("helped") / len(verdicts) if verdicts else None,
            "possible_repeats": [{"line": e.get("line"), "repeat_of": e["repeat_of"]}
                                 for e in ledger if e.get("kind") == "rule" and e.get("repeat_of")],
        }

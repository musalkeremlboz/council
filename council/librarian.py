"""The librarian: keeps the skill shelves small enough for the right skill to be found.

A shelf is the skills of one project, or the general ones. The librarian limits how many live skills a shelf and
the library hold, names the ones that repeat each other, are long or nobody opens, and moves skills to the depot
(``skills/retired/``). Nothing is deleted: a moved note keeps its text and can be brought back. Where a skill went
is kept in ``skill_redirects`` of learning.json, so that its old path still leads to the text.

A skill marked critical (a line in its note) is never moved unless it is merged into another, which then carries
the mark. Lessons are shown at every session start without being opened, so disuse says nothing about them.
"""
from __future__ import annotations

import datetime as dt
import logging
import uuid

from .learn import (LIVE, SHOW, Learning, _LEAD_DATE, _parts, _with_critical, _with_status, as_skill, display_lang,
                    display_line, find_secret, is_retired, is_skill, parse_skill)
from .store import StoreError, now_local

log = logging.getLogger("council.librarian")

TOTAL_MAX = 120  # live skills in the whole library
SHELF_MAX = 40  # live skills on one shelf: the general one, or a project's
UNUSED_DAYS = 60  # a recipe nobody opened, rated or revised for this long goes to the depot
SOON_DAYS = 14  # the report names those that will go within this many days
SWEEP_MAX = 10  # skills moved in one day at most
LONG_CHARS = 3000  # steps, pitfalls and learned_from together: past this the report calls a skill long
WHY_MAX = 300
GENERAL = "general"
ACTIONS = ("report", "merge", "retire", "restore", "critical", "uncritical")


def shelf(path: str) -> str:
    parts = _parts(path)
    return parts[1] if parts[0] == "projects" else GENERAL


def depot_path(path: str) -> str:
    folder, _, name = path.rpartition("/")
    return f"{folder}/retired/{name}"


def live_path(path: str) -> str:
    """The shelf path of a depot path; a shelf path stays as it is."""
    return path.replace("/retired/", "/") if is_retired(path) else path


def _day(value: object) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


class Librarian:
    def __init__(self, learning: Learning):
        self.learning = learning
        self.store = learning.store

    # ---------- what is on the shelves ----------

    def _live(self) -> dict[str, dict]:
        return {p: f for p, (_, f) in self.learning.skills().items() if f["status"] in LIVE}

    @staticmethod
    def _counts(live) -> dict[str, int]:
        counts: dict[str, int] = {}
        for path in live:
            counts[shelf(path)] = counts.get(shelf(path), 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))

    def full(self, path: str, room: int = 1) -> str:
        """Why ``room`` more skills do not fit beside ``path``, or ""; with 0, why what is there is too much."""
        live = self._live()
        name, there = shelf(path), self._counts(live).get(shelf(path), 0)
        if there + room > SHELF_MAX:
            return f"The shelf is full: {name} {there}/{SHELF_MAX}."
        if len(live) + room > TOTAL_MAX:
            return f"The library is full: {len(live)}/{TOTAL_MAX}."
        return ""

    def gone(self, path: str) -> str | None:
        """Where the text of a skill that left its shelf is now: the skill it was merged into, or its depot copy."""
        path = path.strip().replace("\\", "/").lstrip("/")
        if not is_skill(path) or self.store.exists(path):
            return None
        routes = self.learning._load().get("skill_redirects")
        routes = routes if isinstance(routes, dict) else {}
        at, seen = path, set()
        while isinstance(routes.get(at), str) and at not in seen:
            seen.add(at)
            at = routes[at]
            if self.store.exists(at):
                return at
        depot = depot_path(at) if is_skill(at) else ""
        return depot if depot and self.store.exists(depot) else None

    # ---------- moving ----------

    def _given(self, paths, live) -> list[str]:
        """The paths as the store keys them, each a live skill whose place in the depot is free."""
        paths = [paths] if isinstance(paths, str) else paths
        out = []
        for given in paths or []:
            path = self.learning._canonical(given) if isinstance(given, str) else None
            if path not in live:
                raise StoreError(f"{given} is not a live skill; nothing was moved")
            if self.store.exists(depot_path(path)):
                raise StoreError(f"{depot_path(path)} already exists in the depot; nothing was moved")
            if path not in out:
                out.append(path)
        if not out:
            raise StoreError("name the skills in `paths`")
        return out

    def _move(self, paths: list[str], live: dict, into: str | None, why: str, session: str) -> dict[str, str]:
        """Move live skills to the depot and note where each went. The caller holds the skill lock."""
        moved = []
        for path in paths:
            done = self.learning._settle(path, "retire")["path"]
            if done != path:
                moved.append({"from": path, "to": done, "status": live[path]["status"]})
        if moved:
            with self.store._locked():
                state = self.learning._load()
                routes = state.get("skill_redirects")
                if not isinstance(routes, dict):
                    routes = state["skill_redirects"] = {}
                routes.update({m["from"]: into for m in moved})
                self.learning._save(state)
            self.learning._record({"id": uuid.uuid4().hex[:8], "ts": now_local().isoformat(timespec="seconds"),
                                   "kind": "skill_retired", "path": moved[0]["from"], "moved": moved, "into": into,
                                   "why": why, "session": session[:16], "undone": False})
        return {m["from"]: m["to"] for m in moved}

    @staticmethod
    def _why(why: str) -> str:
        why = " ".join((why or "").split())
        if len(why) > WHY_MAX or find_secret(why):
            raise StoreError(f"give a short `why` without secrets ({WHY_MAX} characters maximum)")
        return why

    @staticmethod
    def _answer(kind: str, titles: list[str], text: str, what: str, **extra) -> dict:
        display = display_line(kind, ", ".join(titles), display_lang(text))
        return {**extra, "display": display, "notice": f"{what}; {SHOW}"}

    def retire(self, paths, why: str, session: str = "") -> dict:
        """Move skills nobody needs to the depot."""
        if not (why := self._why(why)):
            raise StoreError("retire needs a reason: say why in `why`")
        with self.store._locked(".skill.lock"):
            live = self._live()
            paths = self._given(paths, live)
            if kept := [p for p in paths if live[p]["critical"]]:
                raise StoreError(f"{', '.join(kept)} is marked critical; nothing was moved. Ask the user, then take "
                                 "the mark off with action uncritical")
            moved = self._move(paths, live, None, why, session)
        return self._answer("skill_retired", [live[p]["title"] for p in moved],
                            " ".join(live[p]["title"] + live[p]["steps"] for p in moved),
                            f"Moved {len(moved)} skill(s) to the depot", moved=moved)

    def merge(self, paths, into: str, why: str = "", session: str = "") -> dict:
        """Move skills to the depot whose text ``into`` now covers; their old paths lead there."""
        why = self._why(why)
        with self.store._locked(".skill.lock"):
            live = self._live()
            target = self.learning._canonical(into) if isinstance(into, str) and into.strip() else None
            if target not in live:
                raise StoreError(f"`into` must be a live skill that already covers the others: {into!r} is not one")
            paths = self._given(paths, live)
            if target in paths:
                raise StoreError("a skill cannot be merged into itself")
            for path in paths:
                if shelf(path) not in (GENERAL, shelf(target)) and shelf(target) != GENERAL:
                    raise StoreError(f"{path} can only be merged on its own shelf or into a general skill")
            if any(live[p]["critical"] for p in paths) and not live[target]["critical"]:
                self._set_mark(target, True)
            moved = self._move(paths, live, target, why, session)
        return self._answer("skill_merged", [live[target]["title"]], live[target]["title"] + live[target]["steps"],
                            f"Merged {len(moved)} skill(s) into {target}", into=target, moved=moved)

    def restore(self, paths) -> dict:
        """Bring skills back from the depot, by their depot path or the path they had on the shelf."""
        paths = [paths] if isinstance(paths, str) else paths
        with self.store._locked(".skill.lock"):
            state = self.learning._load()
            ledger = [e for e in state.get("ledger", []) if isinstance(e, dict) and isinstance(e.get("moved"), list)]
            back = {}
            for given in paths or []:
                path = live_path(str(given).strip().replace("\\", "/").lstrip("/"))
                depot = depot_path(path)
                if not is_skill(path) or not self.store.exists(depot):
                    raise StoreError(f"{given} is not in the depot; nothing was brought back")
                if self.store.exists(path):
                    raise StoreError(f"{path} already exists on the shelf; nothing was brought back")
                status = next((m.get("status") for e in reversed(ledger) for m in e["moved"] if m.get("from") == path), "")
                note = self.store.read(depot)
                text = _with_status(note.text, status if status in LIVE else "candidate")
                if text is None or as_skill(path, text) is None:
                    raise StoreError(f"{depot} is not a complete skill note; fix it by hand first")
                back[path] = (note, text)
            if not back:
                raise StoreError("name the skills in `paths`")
            for path, (note, text) in back.items():
                self.store.write(note.path, text, note.sha, f"skill back from the depot: {path}")
                self.store.move(note.path, path, f"skill back from the depot: {path}")
            with self.store._locked():
                state = self.learning._load()
                routes = state.get("skill_redirects")
                for path in back:
                    if isinstance(routes, dict):
                        routes.pop(path, None)
                    self.learning._skill_state(state, path)["kept"] = now_local().date().isoformat()
                for e in state.get("ledger", []):  # a move that is wholly taken back is no longer there to undo
                    if isinstance(e, dict) and e.get("kind") == "skill_retired" and not e.get("undone"):
                        e["undone"] = not any(self.store.exists(m["to"]) for m in e["moved"])
                self.learning._save(state)
        fields = [parse_skill(text) for _, text in back.values()]
        over = " ".join(sorted({self.full(p, room=0) for p in back} - {""}))
        return self._answer("skill_restored", [f["title"] for f in fields], " ".join(f["title"] + f["steps"] for f in fields),
                            f"Brought back {len(back)} skill(s)" + (f" ({over} Merge some.)" if over else ""),
                            restored=list(back))

    # ---------- the critical mark ----------

    def _set_mark(self, path: str, on: bool) -> None:
        note = self.store.read(path)
        text = _with_critical(note.text, on)
        if text is None:
            raise StoreError(f"{path} has no single Status line in its header; fix it by hand first")
        if text != note.text:
            self.store.write(path, text, note.sha, f"skill {'critical' if on else 'not critical'}: {path}")

    def mark(self, paths, on: bool) -> dict:
        paths = [paths] if isinstance(paths, str) else paths
        with self.store._locked(".skill.lock"):
            live = self._live()
            found = [self.learning._canonical(p) if isinstance(p, str) else None for p in paths or []]
            if not found or any(p not in live for p in found):
                raise StoreError("name live skills in `paths`; nothing was marked")
            for path in found:
                self._set_mark(path, on)
        return self._answer("critical_on" if on else "critical_off", [live[p]["title"] for p in found],
                            " ".join(live[p]["title"] + live[p]["steps"] for p in found),
                            f"{'Marked' if on else 'Unmarked'} {len(found)} skill(s)", marked=found)

    # ---------- the daily round ----------

    @staticmethod
    def _own(state: dict) -> dict:
        own = state.get("librarian")
        if not isinstance(own, dict):
            own = state["librarian"] = {}
        return own

    def _days_left(self, live: dict, state: dict, today: dt.date) -> dict[str, int]:
        """Days until each recipe that may leave by itself does. The count starts no earlier than the
        librarian's first day: use before that was not always recorded."""
        from .recall import Recall, covers  # not at the top: recall imports learn, as this module does
        kept = Recall(self.store).entries()[1]
        since = _day(self._own(state).get("since")) or today
        skills = state.get("skills") if isinstance(state.get("skills"), dict) else {}
        used: dict[str, list] = {}
        for event in state.get("feedback", []) if isinstance(state.get("feedback"), list) else []:
            if isinstance(event, dict):
                used.setdefault(event.get("path"), []).append(_day(event.get("ts")))
        out = {}
        for path, f in live.items():
            if f["critical"] or f["kind"] == "lesson" or any(covers(k.path, path) for k in kept):
                continue
            entry = skills.get(path) if isinstance(skills.get(path), dict) else {}
            days = [since, _day(entry.get("opened")), _day(entry.get("kept")), *used.get(path, [])]
            days += [_day(m.group()) for v in (f["source"], f["revised"]) if (m := _LEAD_DATE.match(v))]
            out[path] = UNUSED_DAYS - (today - max(d for d in days if d)).days
        return out

    def sweep(self, today: dt.date | None = None) -> list[str]:
        """Once a day: move the recipes nobody used for UNUSED_DAYS to the depot, the longest unused first."""
        return self._sweep(today or now_local().date())[1]

    def _sweep(self, today: dt.date) -> tuple[bool, list[str]]:
        with self.store._locked(".skill.lock"):
            with self.store._locked():
                state = self.learning._load()
                own = self._own(state)
                if own.get("checked") == today.isoformat():
                    return False, []
                own["checked"] = today.isoformat()
                if not _day(own.get("since")):
                    own["since"] = today.isoformat()
                self.learning._save(state)
            live = self._live()
            left = self._days_left(live, state, today)
            due = [p for p in sorted(left, key=lambda p: (left[p], p))
                   if left[p] <= 0 and not self.store.exists(depot_path(p))]
            return True, list(self._move(due[:SWEEP_MAX], live, None, f"not used for {UNUSED_DAYS} days", ""))

    def notice(self, today: dt.date | None = None) -> str:
        """The first session start of a day does the round; what the user should hear about it, or "".
        Never raises: the start context must be served."""
        if self.store.readonly:
            return ""
        try:
            ran, moved = self._sweep(today or now_local().date())
            if not ran:
                return ""
            parts = []
            if moved:
                parts.append(f"The librarian moved {len(moved)} skill(s) nobody used for {UNUSED_DAYS} days to the "
                             f"depot: {', '.join(moved)}. Nothing is deleted: tell the user once, and that "
                             "council_librarian(action=restore) brings any of them back.")
            live = self._live()
            full = [f"{name} {n}/{SHELF_MAX}" for name, n in self._counts(live).items() if n >= SHELF_MAX]
            if len(live) >= TOTAL_MAX:
                full.append(f"library {len(live)}/{TOTAL_MAX}")
            names = [f.rsplit(" ", 1)[0] for f in full]
            with self.store._locked():
                state = self.learning._load()
                own = self._own(state)
                told = own.get("full") if isinstance(own.get("full"), list) else []
                if names != told:
                    own["full"] = names
                    self.learning._save(state)
            if set(names) - set(told):
                parts.append(f"Skill shelves are full ({', '.join(full)}): new skills are not saved there. Tell the user "
                             "once and offer to merge or retire some (council_librarian, action report).")
            return " ".join(parts)
        except Exception:
            log.exception("the librarian's round was left out")
            return ""

    # ---------- the report ----------

    def report(self, today: dt.date | None = None) -> dict:
        """The state of the shelves; changes nothing."""
        from .similar import groups  # not at the top: only this needs it
        today = today or now_local().date()
        live = self._live()
        left = self._days_left(live, self.learning._load(), today)
        chars = {p: sum(len(f[k]) for k in ("steps", "pitfalls", "learned_from")) for p, f in live.items()}
        repeats = [[m["path"] for m in g["members"] if m["kind"] == "skill"] for g in groups(self.store)]
        return {
            "total": len(live), "total_max": TOTAL_MAX, "shelves": self._counts(live), "shelf_max": SHELF_MAX,
            "repeats": [g for g in repeats if len(g) > 1],
            "long": [{"path": p, "chars": n} for p, n in sorted(chars.items(), key=lambda kv: (-kv[1], kv[0]))
                     if n > LONG_CHARS],
            "unused": [{"path": p, "days_left": max(n, 0)} for p, n in sorted(left.items(), key=lambda kv: (kv[1], kv[0]))
                       if n <= SOON_DAYS],
            "critical": sorted(p for p, f in live.items() if f["critical"]),
            "depot": sum(1 for p in self.store.list() if is_retired(p)),
        }

    def act(self, action: str, paths=None, into: str = "", why: str = "", session: str = "") -> dict:
        if action not in ACTIONS:
            raise StoreError(f"unknown action {action!r}; use {', '.join(ACTIONS)}")
        if action == "report":
            return self.report()
        if action == "merge":
            return self.merge(paths, into, why, session)
        if action == "retire":
            return self.retire(paths, why, session)
        if action == "restore":
            return self.restore(paths)
        return self.mark(paths, action == "critical")


def render(r: dict) -> str:
    lines = [f"skills: {r['total']}/{r['total_max']} live, {len(r['critical'])} critical, {r['depot']} in the depot"]
    lines += [f"  {name}: {n}/{r['shelf_max']}" + ("  FULL" if n >= r["shelf_max"] else "")
              for name, n in r["shelves"].items()]
    for i, group in enumerate(r["repeats"], 1):
        lines.append(f"look alike {i}:")
        lines += [f"  {p}" for p in group]
    if r["long"]:
        lines.append("long:")
        lines += [f"  {x['chars']} chars  {x['path']}" for x in r["long"]]
    if r["unused"]:
        lines.append("unused, leaving for the depot:")
        lines += [f"  in {x['days_left']} days  {x['path']}" for x in r["unused"]]
    return "\n".join(lines) + "\n"

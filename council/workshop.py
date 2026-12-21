"""Private, portable state behind the workshop. No shell commands or automatic execution on approval."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from contextlib import contextmanager

from .learn import Learning, find_secret, is_retired, is_skill
from .recall import Recall
from .store import StoreError, state_backup_status

APPS = {"claude-code": "Claude Code", "claude": "Claude", "duet": "Claude Duet",
        "codex": "Codex", "chatgpt": "ChatGPT", "gemini": "Gemini", "antigravity": "Antigravity",
        "openbot": "OpenBot", "council": "Konsey"}
PRIVATE = ("openbot", "council")
LEASE = 900


def clean(value, limit=240):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or find_secret(value):
        raise StoreError("provide a short, non-empty description without secrets")
    return " ".join(value.split())


def key(value):
    return hashlib.sha256(value.encode()).hexdigest()[:24]


class Workshop:
    def __init__(self, store):
        self.store = store
        self.path = store.data / "workshop.json"

    def load(self):
        try:
            state = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"schema": 1, "agents": {}, "jobs": {}, "decisions": {}, "journal": []}
        except (OSError, ValueError):
            raise StoreError("workshop state unreadable") from None
        if not isinstance(state, dict) or state.get("schema") != 1:
            raise StoreError("unsupported workshop format")
        return state

    @contextmanager
    def change(self):
        with self.store._locked():
            state = self.load()
            yield state
            temp = self.path.with_suffix(".tmp")
            with os.fdopen(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
                f.write(json.dumps(state, ensure_ascii=False, indent=2).encode())
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, self.path)

    @staticmethod
    def _agent(state, app, role, member):
        if app not in APPS:
            raise StoreError("unknown application")
        role = clean(role, 60).casefold()
        if app in PRIVATE:
            member = clean(member, 64)
        elif member:
            raise StoreError("member is for OpenBot agents and council members")
        uid = key(json.dumps([app, role, member]))
        agent = state["agents"].setdefault(uid, {"id": uid, "app": app, "role": role,
                "label": member or APPS[app], "separate": app in PRIVATE, "visits": 0})
        agent["visits"] += 1
        agent["at"] = time.time()
        return agent

    @staticmethod
    def persona(agent):
        return ("agent/" + agent["id"]) if agent["separate"] else ("role/" + agent["role"])

    def identify(self, app, role="assistant", member=""):
        with self.change() as state:
            agent = self._agent(state, app, role, member)
            profile = self.persona(agent)
            entries = [e for e in state["journal"] if e.get("profile") == profile]
            return {"agent": agent["id"], "profile": profile, "experience": entries[-3:]}

    def ask(self, agent, project, purpose, why):
        with self.change() as state:
            if agent not in state["agents"]:
                raise StoreError("identify the agent first")
            request = dict(agent=agent, project=clean(project, 80), purpose=clean(purpose), why=clean(why))
            for row in state["decisions"].values():
                if row["status"] in ("pending", "later") and all(row[k] == v for k, v in request.items()):
                    return dict(row)
            uid = uuid.uuid4().hex
            state["decisions"][uid] = dict(request, id=uid, status="pending", at=time.time())
            return dict(state["decisions"][uid])

    def decide(self, uid, action):
        """Only the authenticated owner's panel has this operation."""
        with self.change() as state:
            if action in ("separate", "share"):
                agent = state["agents"].get(uid)
                if not agent or agent["app"] in PRIVATE:
                    raise StoreError("cannot change that identity")
                agent["separate"] = action == "separate"
                return {"id": uid, "separate": agent["separate"]}
            decision = state["decisions"].get(uid)
            if not decision or action not in ("approved", "later", "declined") or decision["status"] not in ("pending", "later"):
                raise StoreError("decision no longer available")
            decision.update(status=action, decided=time.time())
            return dict(decision)

    def overview(self):
        state = self.load()
        now = time.time()
        agents = list(state["agents"].values())
        jobs = [j for j in state["jobs"].values() if j["expires"] > now]
        projects = {}
        rc = Recall(self.store)
        find = rc.finder()
        for path in self.store.list("projects/"):
            parts = path.split("/")
            if len(parts) < 3 or is_retired(path):
                continue
            item = projects.setdefault(parts[1], {"id": parts[1], "notes": [], "recipes": 0,
                                                "closed": bool(find(f"projects/{parts[1]}/"))})
            if is_skill(path):
                item["recipes"] += 1
            else:
                item["notes"].append(path)
        for job in [*jobs, *state["decisions"].values()]:
            project = job["project"]
            projects.setdefault(project, {"id":project, "notes":[], "recipes":0, "closed":False})
        learning = Learning(self.store)
        lessons = [p for p, _ in learning.lessons()]
        for path in lessons:
            if path.startswith("projects/"):
                projects[path.split("/")[1]]["recipes"] -= 1
        snapshot = self.store._backup_status() or {}
        return {"projects": list(projects.values()), "agents": agents,
                "jobs": [{k: j[k] for k in ("agent", "project", "area", "purpose", "expires")} for j in jobs],
                "decisions": list(state["decisions"].values()), "lessons": lessons,
                "reuse": learning.reuse(), "muted": len(learning._muted()),
                "state_backup": state_backup_status(snapshot), "vault_backup": snapshot.get("last_ok"),
                "journal": [{k:v for k,v in e.items() if k != "profile"} for e in state["journal"][-20:]]}

    def detail(self, path):
        """Only send the requested Markdown note, on an explicit owner action."""
        note = self.store.read(path)
        if note.path not in self.store.list() or find_secret(note.text):
            raise StoreError("note unavailable")
        from .check import note_links
        links = note_links(self.store)
        related = sorted(set(links.get(note.path, [])) | {p for p, refs in links.items() if note.path in refs})
        return {"path": note.path, "text": note.text, "related": related}

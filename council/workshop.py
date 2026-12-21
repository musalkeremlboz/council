"""Private, portable state behind the workshop. No shell commands or automatic execution on approval."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import unicodedata
import uuid
from contextlib import contextmanager

from .learn import LIVE, Learning, find_secret, is_retired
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
    return unicodedata.normalize("NFC", " ".join(value.split()))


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

    def identify(self, app, role="assistant", member="", session_id=""):
        with self.change() as state:
            agent = self._agent(state, app, role, member)
            if session_id:
                sessions = state.setdefault("sessions", {})
                sid = key(session_id)
                if sid in sessions and sessions[sid] != agent["id"]:
                    raise StoreError("use a different session id for a different agent")
                sessions[sid] = agent["id"]
            profile = self.persona(agent)
            entries = [e for e in state["journal"] if e.get("profile") == profile]
            return {"agent": agent["id"], "profile": profile, "experience": entries[-3:]}

    @staticmethod
    def _session(state, session_id):
        if not session_id.strip() or not (agent := state.get("sessions", {}).get(key(session_id))):
            raise StoreError("identify with council_context(app, session_id) first")
        return agent

    def experience(self, session_id, project, stance, reason, outcome, mistake=""):
        with self.change() as state:
            agent = self._session(state, session_id)
            entry = dict(agent=agent, at=time.time(), project=clean(project, 80),
                         profile=self.persona(state["agents"][agent]), stance=clean(stance),
                         reason=clean(reason), outcome=clean(outcome), mistake=clean(mistake) if mistake else "")
            entry["text"] = " · ".join(v for v in (entry["project"], entry["stance"], entry["reason"],
                                                  entry["mistake"], entry["outcome"]) if v)
            state["journal"].append(entry)
            return entry

    @staticmethod
    def _overlap(a, b):
        return a == "." or b == "." or (a + "/").startswith(b + "/") or (b + "/").startswith(a + "/")

    @staticmethod
    def _area(area):
        area = clean(area).casefold()
        if area != "." and (any(p in ("", ".", "..") for p in area.split("/")) or "\\" in area):
            raise StoreError("use a relative path or . for the whole project")
        return area

    def check_write(self, path, session_id):
        # The note lock is already held. No read/check/write race with a new claim.
        parts = unicodedata.normalize("NFC", path).casefold().split("/", 2)
        if len(parts) != 3 or parts[0] != "projects":
            return
        state = self.load()
        for j in state["jobs"].values():
            if j["project"] != parts[1] or not self._overlap(j["area"], parts[2]):
                continue
            if j["expires"] > time.time():
                if j["owner"] != key(session_id):
                    raise StoreError("another session is working here")
            elif j["owner"] == key(session_id):
                raise StoreError("review the latest changes with council_work before continuing")

    def work(self, action, session_id, project="", area=".", purpose="", job="", review="", message="", peer=""):
        with self.change() as state:
            agent = self._session(state, session_id)
            owner = key(session_id)
            jobs = state["jobs"]
            now = time.time()
            head = self.store._head()
            if action == "status":
                return {"jobs": [{k:v for k,v in j.items() if k != "owner"} for j in jobs.values()
                                 if j["owner"] == owner or j["expires"] > now],
                        "decisions": [r for r in state["decisions"].values() if r["agent"] == agent]}
            if action == "start":
                project = clean(project, 80).casefold()
                if "/" in project or "\\" in project or project in (".", ".."):
                    raise StoreError("use the project folder name")
                area = self._area(area)
                purpose = clean(purpose)
                prior = next((j for j in jobs.values() if j["project"] == project and j["owner"] == owner
                              and self._overlap(area, j["area"])), None)
                if prior:
                    if prior["area"] != area or prior["purpose"] != purpose:
                        raise StoreError("finish or cancel the previous job first")
                    job = prior["id"]
                else:
                    job = uuid.uuid4().hex
                    jobs[job] = dict(id=job, agent=agent, owner=owner, project=project, area=area,
                                     purpose=purpose, head=head, expires=0, status="new")
            j = jobs.get(job)
            if not j or j["owner"] != owner:
                raise StoreError("unknown job for this session")

            def record(text):
                state["journal"].append(dict(agent=agent, project=j["project"], at=now, job=job,
                                             text=f'{j["project"]} · {j["area"]} · {text}'))

            if action in ("finish", "cancel"):
                if action == "finish" and j["expires"] <= now:
                    raise StoreError("review the changes first, or cancel")
                record(("Tamamlandı · " if action == "finish" else "Bırakıldı · ") + clean(message or j["purpose"]))
                del jobs[job]
                return {"status": action, "job": job}
            if action in ("propose", "agree"):
                other = jobs.get(peer)
                if not other or other["owner"] == owner or other["project"] != j["project"]:
                    raise StoreError("choose a different job on this project")
                if action == "propose":
                    j["proposal"] = dict(peer=peer, message=clean(message))
                    record("Öneri · " + j["proposal"]["message"])
                else:
                    proposal = other.get("proposal", {})
                    if proposal.get("peer") != job or proposal["message"] != message:
                        raise StoreError("review the current proposal first")
                    record("Uzlaşı · " + message)
                    other.pop("proposal")
                return {"status": action, "job": job}
            if action not in ("start", "resume", "renew"):
                raise StoreError("unknown work action")
            if j["expires"] <= now:
                for other in jobs.values():
                    if (other["expires"] > now and other["project"] == j["project"]
                            and self._overlap(j["area"], other["area"])):
                        if j["status"] != "waiting":
                            record("Bekliyor · " + j["purpose"])
                        j.pop("review", None)
                        j.update(status="waiting", expires=0)
                        return dict(status="waiting", job=job, peer=other["id"], purpose=other["purpose"],
                                    until=other["expires"])
                if j["status"] != "new":
                    if action != "resume" or not review or review != head or review != j.get("review") or not message:
                        diff = self.store._git("diff", "--name-only", "-z", j["head"], head, "--",
                                               "projects/" + j["project"])
                        j.update(status="review", review=head, expires=0)
                        return dict(status="review", job=job, revision=head, purpose=j["purpose"],
                                    changed=diff.stdout.rstrip("\0").split("\0") if diff.returncode == 0 and diff.stdout
                                    else ([] if diff.returncode == 0 else None))
                    record("Yeniden değerlendirildi · " + clean(message))
                else:
                    record("Başladı · " + j["purpose"])
                j.update(status="active", head=head)
                j.pop("review", None)
            j["expires"] = now + LEASE
            return dict(status="active", job=job, expires=j["expires"])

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
        learning = Learning(self.store)
        skills = learning.skills()
        for path in self.store.list("projects/"):
            parts = path.split("/")
            if len(parts) < 3 or is_retired(path):
                continue
            item = projects.setdefault(parts[1], {"id": parts[1], "notes": [], "recipes": 0,
                                                "closed": bool(find(f"projects/{parts[1]}/"))})
            if path in skills:
                fields = skills[path][1]
                if fields["status"] in LIVE and fields["kind"] == "recipe" and not find(path):
                    item["recipes"] += 1
            else:
                item["notes"].append(path)
        for job in [*jobs, *state["decisions"].values()]:
            project = job["project"]
            projects.setdefault(project, {"id":project, "notes":[], "recipes":0, "closed":False})
        lessons = dict(learning.lessons())
        for pid, item in projects.items():
            prefix = f"projects/{pid}/"
            item["lessons"] = [p for p, fields in lessons.items() if p.startswith(prefix)
                               or re.search(r"(?<![\w/-])" + re.escape(prefix), fields["learned_from"])]
        snapshot = self.store._backup_status() or {}
        return {"projects": list(projects.values()), "agents": agents,
                "jobs": [{k: j[k] for k in ("agent", "project", "area", "purpose", "expires")} for j in jobs],
                "decisions": list(state["decisions"].values()), "lessons": list(lessons),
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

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

from . import assignments as scope
from .index import fold
from .learn import LIVE, Learning, find_secret, is_retired
from .recall import Recall
from .store import StoreError, state_backup_status

APPS = {"claude-code": "Claude Code", "claude": "Claude", "duet": "Claude Duet",
        "codex": "Codex", "chatgpt": "ChatGPT", "gemini": "Gemini", "antigravity": "Antigravity",
        "openbot": "OpenBot", "council": "Konsey"}
PRIVATE = ("openbot", "council")
LEASE = 900
REVIEW_TURN = 45
RECEIPTS = 256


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
            self._save(state)

    def _save(self, state):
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
            info = {"agent": agent["id"], "profile": profile, "experience": entries[-3:]}
            if session_id:
                pending = [self._summary(j) for j in state["jobs"].values() if j["owner"] == sid]
                info["assignments"] = [scope.describe(d) for d in scope.scopes(state, sid)
                                       if scope.valid(state, d, time.time())]
                if pending:
                    info["unfinished"] = pending
            return info

    @staticmethod
    def _session(state, session_id):
        if not session_id.strip() or not (agent := state.get("sessions", {}).get(key(session_id))):
            raise StoreError("identify with council_context(app, session_id) first")
        return agent

    def experience(self, session_id, project, stance, reason, outcome, mistake=""):
        with self.change() as state:
            agent = self._session(state, session_id)
            self._covering_job(state, key(session_id), self._project(project), ".")
            entry = dict(agent=agent, at=time.time(), project=clean(project, 80),
                         profile=self.persona(state["agents"][agent]), stance=clean(stance),
                         reason=clean(reason), outcome=clean(outcome), mistake=clean(mistake) if mistake else "")
            entry["text"] = " · ".join(v for v in (entry["project"], entry["stance"], entry["reason"],
                                                  entry["mistake"], entry["outcome"]) if v)
            state["journal"].append(entry)
            return entry

    @staticmethod
    def _overlap(a, b):
        a, b = scope.canonical(a), scope.canonical(b)
        return a == "." or b == "." or (a + "/").startswith(b + "/") or (b + "/").startswith(a + "/")

    @staticmethod
    def _project(project):
        name = scope.canonical(clean(project, 80))
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", name):
            raise StoreError("use the project folder name")
        return name

    @staticmethod
    def _area(area):
        area = clean(area)
        if area != "." and (any(not p or p.startswith(".") or p.endswith((" ", ".")) or ":" in p for p in area.split("/")) or "\\" in area):
            raise StoreError("use a relative path or . for the whole project")
        return area

    @staticmethod
    def _summary(j):
        status = j["status"]
        if status == "active" and j["expires"] <= time.time():
            status = "expired"
        return dict(job=j["id"], status=status, project=j["project"], area=j["area"],
                    purpose=j["purpose"], checkpoint=j.get("checkpoint", ""), next_action="recover")

    @staticmethod
    def _until(j):
        # Only live callers get priority. A lost connection must not strand the queue.
        return max(j["expires"], j.get("turn_until", 0))

    def _blocker(self, jobs, j, now):
        # Dict order survives the JSON round trip. A rejoining caller goes to the tail.
        earlier = True
        for other in jobs.values():
            if other is j:
                earlier = False
                continue
            if (other["project"] != j["project"] or not self._overlap(j["area"], other["area"])):
                continue
            if other["expires"] > now or (earlier and self._until(other) > now):
                return other
        return None

    def _changed(self, j, head):
        if not head or not j["head"]:
            return None
        if head == j["head"]:
            return []
        diff = self.store._git("diff", "--name-only", "--no-renames", "-z", j["head"], head, "--")
        if diff.returncode:
            return None
        prefix = "projects/" + j["project"] + "/"
        return [p for p in diff.stdout.split("\0") if unicodedata.normalize("NFC", p).casefold().startswith(prefix)]

    def still_waiting(self, job):
        # Atomic snapshot, only a hint. work() rechecks under the note lock.
        jobs = self.load()["jobs"]
        j = jobs.get(job)
        return bool(j and j["status"] == "waiting" and self._blocker(jobs, j, time.time()))

    @staticmethod
    def _task(state, project, purpose, parent_job):
        """A handoff shares the original task, never the other session's write lease."""
        if parent_job:
            parent = state["jobs"].get(parent_job) or state.get("closed", {}).get(parent_job)
            if not parent or parent.get("project") != project or parent["status"] == "cancel":
                raise StoreError("choose a current or completed parent job on this project")
            return parent.get("task", parent_job)
        # Older clients can split a single assignment across several areas without passing a parent.
        for other in state["jobs"].values():
            if (other["project"] == project and other["expires"] > time.time()
                    and fold(other["purpose"]) == fold(purpose)):
                return other.get("task", other["id"])
        return None

    def learning_task(self, session_id, project, job):
        """Resolve a proposal to the caller's job under the store lock, including after finish."""
        state = self.load()
        owner = key(session_id)
        project = clean(project, 80).casefold() if project.strip() else ""

        def matches(j):
            return j["owner"] == owner and (not project or j.get("project") == project)

        def eligible(j):
            return j["status"] == "finish" or (j["status"] == "active" and j["expires"] > time.time())

        closed = state.get("closed", {})
        if job:
            j = state["jobs"].get(job) or closed.get(job)
            if not j or not matches(j) or not eligible(j):
                raise StoreError("use your own active or completed job for this project")
            return j.get("task", job)
        current = [j for j in state["jobs"].values() if matches(j)]
        tasks = {j.get("task", j["id"]) for j in current if eligible(j)}
        if current and not tasks:
            raise StoreError("resume your job before proposing a skill, or specify a completed job")
        if not tasks:
            tasks = {j["task"] for j in closed.values() if j.get("task") and j["status"] == "finish" and matches(j)}
        if len(tasks) > 1:
            raise StoreError("multiple tasks match this session; pass your own job to council_skill")
        return next(iter(tasks), "")

    @staticmethod
    def _covering_job(state, owner, project, area):
        now = time.time()
        for j in state["jobs"].values():
            if j["project"] != project or j["owner"] != owner or not scope.covers(j["area"], area):
                continue
            if j["status"] != "active" or j["expires"] <= now:
                raise StoreError("review the latest changes with council_work before continuing")
            scope.authorize_job(state, j, now)
            return j
        raise StoreError("no active assignment covers this path, use council_work start for the assigned area")

    def check_write(self, path, session_id):
        """Called inside the store lock, including for non-note changes like flags."""
        rel = scope.canonical(path.replace(chr(92), "/").strip("/"))
        parts = rel.split("/", 2)
        if parts[0] != "projects":
            return None
        if len(parts) < 2 or not parts[1] or parts[1].endswith(".md"):
            raise StoreError("use projects/<project>/<note>.md")
        raw = path.replace(chr(92), "/").strip("/").split("/", 2)
        if raw[:2] != parts[:2]:
            raise StoreError("use the canonical projects/<slug>/ path")
        area = raw[2] if len(raw) > 2 else "."
        return self._covering_job(self.load(), key(session_id), parts[1], area)

    def record_write(self, path, session_id, sha):
        # Still under the same vault lock. A retry after a lost response can use this proof.
        if not scope.canonical(path).startswith("projects/"):
            return
        state = self.load()
        for j in state["jobs"].values():
            if (j["owner"] == key(session_id) and j["status"] == "active"
                    and path == f"projects/{j['project']}/{j['area']}"):
                j["written"] = dict(path=path, sha=sha)
                self._save(state)
                return

    def _verify(self, job, grant):
        proof = job.get("written")
        if not proof:
            raise StoreError("missing delivery: write the assigned file before finish, or cancel")
        note = self.store.read(proof["path"])
        if (note.sha != proof["sha"] or note.sha == job.get("initial_sha") or not note.text.strip()
                or note.path != f"projects/{job['project']}/{job['area']}"):
            raise StoreError("delivery changed or empty, review the current note")
        required = grant.get("required")
        if required and (note.text.count(required) != 1 or job.get("already_present")):
            raise StoreError("delivery must add the required text exactly once")
        return dict(path=note.path, sha=note.sha)

    def assign(self, session_id, job, app, member, area, purpose, required=""):
        """Generate a dedicated worker session, bound before the worker sees its instructions."""
        with self.change() as state:
            self._session(state, session_id)
            parent = state["jobs"].get(job) or state.get("closed", {}).get(job)
            if not parent or parent["owner"] != key(session_id):
                raise StoreError("use your own job to assign work")
            if member and app not in PRIVATE:
                raise StoreError("member is only for named agents")
            worker = self._agent(state, app, "assistant", member)
            sid = uuid.uuid4().hex
            row = scope.delegate(state, parent, worker["id"], key(sid), self._area(area), clean(purpose),
                                 clean(required) if required else "")
            state.setdefault("sessions", {})[key(sid)] = worker["id"]
            return dict(assignment=row["id"], session_id=sid, **scope.describe(row))

    def delivery(self, uid):
        row = self.load()["decisions"].get(uid)
        if not row or not row.get("issuer"):
            raise StoreError("unknown assignment")
        return row.get("verified")

    def bind_delivery(self, delivery, uid):
        with self.change() as state:
            links = state.setdefault("deliveries", {})
            links[delivery] = uid
            while len(links) > RECEIPTS:
                links.pop(next(iter(links)))

    def report_delivery(self, out, uid=""):
        uid = uid or self.load().get("deliveries", {}).get(out.get("delivery"))
        if not uid:
            return out
        verified = self.delivery(uid)
        if out.get("status") == "done" and not verified:
            return dict(status="unverified", agent=out["agent"], delivery=out["delivery"],
                        error="the agent replied without a verified delivery", assignment=uid)
        return dict(out, assignment=uid, verified=verified)

    def work(self, action, session_id, project="", area=".", purpose="", job="", review="", message="", peer="",
             *, wait_seconds=0, parent_job=""):
        with self.change() as state:
            agent = self._session(state, session_id)
            owner = key(session_id)
            jobs = state["jobs"]
            now = time.time()
            head = self.store._head()
            if action == "status":
                return {"jobs": [{k: (self._summary(j)["status"] if k == "status" else v)
                                  for k,v in j.items() if k not in ("owner", "checkpoint", "grant", "written")}
                                 for j in jobs.values() if j["owner"] == owner or self._until(j) > now],
                        "decisions": [r for r in state["decisions"].values() if r["agent"] == agent and r.get("owner", owner) == owner]}
            if action == "start":
                project = self._project(project)
                area = self._area(area)
                purpose = clean(purpose)
                grant = scope.select(state, owner, agent, project, area, parent_job)
                if not grant:
                    if parent_job:
                        raise StoreError("a parent job does not grant access, use a delegated session")
                    req = scope.request(state, owner, agent, project, area, purpose)
                    return dict(status="approval_required", request=req["id"], project=project, area=area,
                                error="No assignment. The owner can approve this scope in Workshop. Retry start after approval.")
                if grant.get("verified"):
                    return dict(status="finish", job=grant["job"], verified=grant["verified"])
                prior = next((j for j in jobs.values() if j["project"] == project and j["owner"] == owner
                              and self._overlap(area, j["area"])), None)
                if prior:
                    if prior["area"] != area or prior["purpose"] != purpose:
                        raise StoreError("finish or cancel the previous job first")
                    if not scope.valid(state, state["decisions"].get(prior.get("grant")), now):
                        prior.update(grant=grant["id"], expires=0)
                    job = prior["id"]
                    if parent_job and self._task(state, project, purpose, parent_job) != prior.get("task", job):
                        raise StoreError("cannot change the parent task of a running job")
                else:
                    job = uuid.uuid4().hex
                    task = grant.get("task") or self._task(state, project, purpose, parent_job) or job
                    jobs[job] = dict(id=job, agent=agent, owner=owner, project=project, area=area,
                                     purpose=purpose, head=head, expires=0, status="new", task=task, grant=grant["id"])
            j = jobs.get(job)
            if not j or j["owner"] != owner:
                receipt = state.get("closed", {}).get(job)
                if receipt and receipt["owner"] == owner and action in ("recover", receipt["status"]):
                    return dict(status=receipt["status"], job=job,
                                **({"verified": receipt["verified"]} if "verified" in receipt else {}))
                raise StoreError("unknown job for this session")

            if action != "cancel":
                grant = scope.authorize_job(state, j, now)

            def record(text):
                state["journal"].append(dict(agent=agent, project=j["project"], at=now, job=job,
                                             text=f'{j["project"]} · {j["area"]} · {text}'))

            if action in ("finish", "cancel"):
                if action == "finish" and j["expires"] <= now:
                    raise StoreError("review the changes first, or cancel")
                proof = {}
                if action == "finish" and j["area"].endswith(".md"):
                    proof["verified"] = self._verify(j, grant)
                    if grant.get("issuer"):
                        grant.update(verified=proof["verified"], job=job)
                record(("Tamamlandı · " if action == "finish" else "Bırakıldı · ") + clean(message or j["purpose"]))
                closed = state.setdefault("closed", {})
                closed[job] = dict(id=job, owner=owner, agent=agent, grant=j.get("grant"), area=j["area"],
                                   status=action, project=j["project"], task=j.get("task", job), **proof)
                while len(closed) > RECEIPTS:
                    del closed[next(iter(closed))]
                del jobs[job]
                return {"status": action, "job": job, **proof}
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
            if action not in ("start", "resume", "renew", "recover"):
                raise StoreError("unknown work action")
            recovering = action == "recover" or (action == "start" and j["status"] == "active")
            if action == "renew" and j["expires"] > now and message:
                j["checkpoint"] = clean(message)
            if j["expires"] <= now:
                if self._until(j) <= now:
                    jobs[job] = jobs.pop(job)
                    j.pop("turn_until", None)
                if other := self._blocker(jobs, j, now):
                    if j["status"] != "waiting":
                        record("Bekliyor · " + j["purpose"])
                    j.pop("review", None)
                    if wait_seconds:
                        j["turn_until"] = now + wait_seconds + 2
                    j.update(status="waiting", expires=0)
                    return dict(status="waiting", job=job, peer=other["id"], purpose=other["purpose"],
                                until=self._until(other), next_action="resume")
                if j["status"] != "new":
                    if action != "resume" or not review or review != head or review != j.get("review") or not message:
                        if j["status"] == "waiting" and (wait_seconds or self._until(j) > now):
                            j["turn_until"] = now + REVIEW_TURN
                        j.update(status="review", review=head, expires=0)
                        return dict(status="review", job=job, revision=head, purpose=j["purpose"],
                                    changed=self._changed(j, head), checkpoint=j.get("checkpoint", ""),
                                    next_action="resume", turn_until=j.get("turn_until", 0))
                    record("Yeniden değerlendirildi · " + clean(message))
                else:
                    record("Başladı · " + j["purpose"])
                if j["area"].endswith(".md") and "initial_sha" not in j:
                    path = f"projects/{j['project']}/{j['area']}"
                    initial = self.store.read(path) if self.store.exists(path) else None
                    j["initial_sha"] = initial.sha if initial else ""
                    j["already_present"] = bool(initial and grant.get("required") and grant["required"] in initial.text)
                j.update(status="active", head=head)
                j.pop("review", None)
                j.pop("turn_until", None)
            j["expires"] = min(now + LEASE, grant["until"])
            if recovering:
                return dict(status="active", job=job, expires=j["expires"], purpose=j["purpose"],
                            checkpoint=j.get("checkpoint", ""), changed=self._changed(j, head),
                            revision=head, next_action="verify_before_retry")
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

    def skill_permission(self, session, path, preview, evidence, task):
        """One owner decision for this exact request. Never run agent code on approval."""
        with self.change() as state:
            agent = self._session(state, session)
            self.check_write(path, session)
            now = time.time()
            owner = key(session)
            digest = hashlib.sha256(json.dumps([path, preview, evidence, task], sort_keys=True).encode()).hexdigest()
            for row in reversed(list(state["decisions"].values())):
                if (row.get("kind") != "skill" or row.get("owner") != owner
                        or row.get("digest") != digest or row.get("agent") != agent):
                    continue
                if row["status"] == "approved":
                    if row.get("until", 0) <= now:
                        row.update(status="expired")
                        break
                    # Consume before writing. A failed write can never leave reusable authority.
                    row.update(status="used", used=now)
                    row.pop("preview", None)
                elif row["status"] not in ("pending", "later", "declined"):
                    break
                return row["id"], row["status"]
            uid = uuid.uuid4().hex
            project = path.split("/")[1] if path.startswith("projects/") else ""
            state["decisions"][uid] = dict(id=uid, kind="skill", status="pending", at=now, agent=agent,
                owner=owner, project=project, purpose=path, why=evidence, digest=digest, preview=preview)
            return uid, "pending"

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
            if action == "revoke" and decision and decision.get("kind") == "access":
                decision.update(status="revoked", decided=time.time())
                for j in state["jobs"].values():
                    grant = state["decisions"].get(j.get("grant"), {})
                    if uid in (grant.get("id"), grant.get("issuer")):
                        j.update(expires=0, turn_until=0)
                for child in state["decisions"].values():
                    if child.get("issuer") == uid:
                        child.update(status="revoked", decided=time.time())
                return dict(decision)
            if not decision or action not in ("approved", "later", "declined") or decision["status"] not in ("pending", "later"):
                raise StoreError("decision no longer available")
            if decision.get("kind") == "skill" and action == "declined":
                decision.pop("preview", None)
            if decision.get("kind") in ("access", "skill") and action == "approved":
                decision["until"] = time.time() + scope.DURATION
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
            if not project:
                continue
            projects.setdefault(project, {"id":project, "notes":[], "recipes":0, "closed":False})
        lessons = dict(learning.lessons())
        for pid, item in projects.items():
            prefix = f"projects/{pid}/"
            item["lessons"] = [p for p, fields in lessons.items() if p.startswith(prefix)
                               or re.search(r"(?<![\w/-])" + re.escape(prefix), fields["learned_from"])]
        snapshot = self.store._backup_status() or {}
        recipes = learning.review(skills, include_others=True)
        return {"projects": list(projects.values()), "agents": agents,
                "jobs": [{k: j[k] for k in ("agent", "project", "area", "purpose", "expires")} for j in jobs],
                "decisions": list(state["decisions"].values()), "lessons": list(lessons),
                "review": [r for r in recipes if r["reason"]],
                "other_recipes": [r for r in recipes if not r["reason"]],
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

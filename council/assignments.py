"""Delegated work: one session, one exact file, a short time. Every other session may work in any project;
the jobs in ``workshop.py`` only keep two helpers from writing to the same place at once."""
from __future__ import annotations

import time
import unicodedata
import uuid

from .store import StoreError

ASSIGNED_FOR = 60 * 60


def canonical(text):
    return unicodedata.normalize("NFC", text).casefold()


def covers(area, name):
    return area == "." or area == name or (not area.endswith(".md") and name.startswith(area + "/"))


def mine(state, owner):
    """The assignments this session was made for. Any at all, even an expired one, keeps it to its own file."""
    return [a for a in state["assignments"].values() if a["owner"] == owner]


def describe(row):
    return {k: row[k] for k in ("project", "area", "task", "until", "parent_job", "required") if k in row}


def of(state, job):
    return state["assignments"].get(job.get("assignment"))


def live(state, job, now):
    """False only for delegated work whose time is up."""
    return not job.get("assignment") or bool((row := of(state, job)) and row["until"] > now)


def current(state, job, now):
    """The assignment behind a job, or an empty one for a session that works on its own account."""
    if not live(state, job, now):
        raise StoreError("this assignment has expired, report it to the lead session")
    return of(state, job) or {}


def select(state, owner, agent, project, area, parent_job):
    """A delegated worker cannot turn a mistaken project into new work. None for every other session."""
    rows = mine(state, owner)
    now = time.time()
    for row in rows:
        if row["agent"] == agent and row["until"] > now and row["project"] == project and covers(row["area"], area):
            if parent_job and parent_job != row["parent_job"]:
                raise StoreError("this assignment belongs to a different parent job")
            return row
    if rows:
        raise StoreError("outside assigned project or area, or assignment expired")
    return None


def delegate(state, parent, agent, owner, area, purpose, required):
    now = time.time()
    if parent.get("assignment"):
        raise StoreError("a delegated session cannot delegate further")
    if not area.endswith(".md") or area == ".md":
        raise StoreError("assign one exact Markdown deliverable")
    if not (parent["status"] == "finish" or (parent["status"] == "active" and parent["expires"] > now)):
        raise StoreError("use an active or completed parent job")
    uid = uuid.uuid4().hex
    row = dict(id=uid, owner=owner, agent=agent, project=parent["project"], area=area, purpose=purpose, at=now,
               task=parent.get("task", parent["id"]), parent_job=parent["id"], required=required, until=now + ASSIGNED_FOR)
    state["assignments"][uid] = row
    return row


def upgrade(state):
    """State written up to 0.5 also held the owner's permissions and questions. Only delegated files are left.
    The emptied list stays, so that going back to such a version still works."""
    if old := state.get("decisions"):
        state["decisions"] = {}
    state.pop("open", None)
    if "assignments" not in state:
        state["assignments"] = {
            uid: {k: v for k, v in d.items() if k not in ("kind", "issuer", "status", "why")}
            for uid, d in (old or {}).items() if d.get("issuer") and d.get("status") == "approved"}
        for job in [*state["jobs"].values(), *state.get("closed", {}).values()]:
            if (grant := job.pop("grant", None)) in state["assignments"]:
                job["assignment"] = grant
    return state

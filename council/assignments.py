"""Owner-approved write scopes. A job reserves a subset of a grant, never the reverse.

The owner decides once per helper and project. That decision holds in every later conversation until the owner
changes it. Only delegated work stays bound to one session, one file and a short time."""
from __future__ import annotations

import time
import unicodedata
import uuid

from .store import StoreError

DURATION = 24 * 60 * 60  # a skill approval waits this long to be used
STANDING_UNTIL = 4102444800  # 2100-01-01: a standing permission ends when the owner ends it


def canonical(text):
    return unicodedata.normalize("NFC", text).casefold()


def covers(area, name):
    return area == "." or area == name or (not area.endswith(".md") and name.startswith(area + "/"))


def valid(state, grant, now):
    if not grant or grant.get("kind") != "access" or grant["status"] != "approved" or grant["until"] <= now:
        return False
    if grant.get("issuer"):
        root = state["decisions"].get(grant["issuer"])
        return bool(root and root["status"] == "approved" and root["until"] > now)
    return True


def scopes(state, owner):
    return [d for d in state["decisions"].values() if d.get("kind") == "access" and d["owner"] == owner]


def assigned(state, owner):
    """Whether this session was made for one delegated file."""
    return any(d.get("issuer") for d in scopes(state, owner))


def held(state, owner, agent):
    """What this conversation works under: its own scopes and the owner's standing answers about its helper."""
    who = helper(state, agent)
    own = scopes(state, owner)
    if assigned(state, owner):
        return own  # a delegated worker has its assignment and nothing else
    return own + [d for d in state["decisions"].values() if d.get("kind") == "access" and not d.get("issuer")
                  and d["owner"] != owner and helper(state, d["agent"]) == who
                  and (d.get("standing") or d["status"] in ("pending", "later"))]


def helper(state, agent):
    """Who the owner decides about. A role, a new conversation or a differently written name is the same helper."""
    row = state["agents"].get(agent, {})
    return row.get("app"), canonical(row.get("label", ""))


def decisions(state, agent, project):
    """The owner's access decisions about this helper in this project, oldest first. Delegated ones are not his."""
    who = helper(state, agent)
    return [d for d in state["decisions"].values() if d.get("kind") == "access" and not d.get("issuer")
            and d["project"] == project and helper(state, d["agent"]) == who]


def ruling(state, agent, project):
    """The latest answer the owner gave, or None when there is none yet."""
    given = [d for d in decisions(state, agent, project) if d["status"] in ("approved", "declined", "revoked")]
    return max(reversed(given), key=lambda d: d.get("decided", 0), default=None)


def closed(state, agent, project):
    row = ruling(state, agent, project)
    return bool(row and row["status"] != "approved")


def describe(grant):
    names = ("project", "area", "task", "parent_job", "required") if grant.get("standing") else (
        "project", "area", "task", "until", "parent_job", "required")
    return {k: grant[k] for k in names if k in grant}


def _row(state, owner, agent, project, area, purpose):
    uid = uuid.uuid4().hex
    row = dict(kind="access", id=uid, owner=owner, agent=agent, project=project, area=area,
               purpose=purpose, at=time.time(), why="", status="pending")
    state["decisions"][uid] = row
    return row


def request(state, owner, agent, project, area, purpose):
    """One open question per helper and project, however many conversations need it."""
    for item in decisions(state, agent, project):
        if item["status"] in ("pending", "later"):
            return item
    return _row(state, owner, agent, project, area, purpose)


def approve(state, row):
    """Make the owner's yes a standing permission for the whole project."""
    now = time.time()
    for other in decisions(state, row["agent"], row["project"]):
        if other is not row and other["status"] in ("pending", "later"):
            other.update(status="expired", decided=now)  # the same question, asked by an older version
    row.update(status="approved", standing=True, area=".", until=STANDING_UNTIL, decided=now)
    return row


def revoke(state, row):
    """End this permission, the ones given for the same helper and project, and the work delegated from them."""
    now = time.time()
    same = [] if row.get("issuer") else [
        d for d in decisions(state, row["agent"], row["project"]) if d["status"] == "approved"]
    ended = {d["id"] for d in [row, *same]}
    for d in state["decisions"].values():
        if d["id"] in ended or d.get("issuer") in ended:
            d.update(status="revoked", decided=now)
    for j in state["jobs"].values():
        grant = state["decisions"].get(j.get("grant"), {})
        if grant.get("id") in ended or grant.get("issuer") in ended:
            j.update(expires=0, turn_until=0)
    return row


def select(state, owner, agent, project, area, parent_job, purpose=""):
    """A designated worker cannot turn a mistaken project into a new assignment."""
    choices = scopes(state, owner)
    delegated = [d for d in choices if d.get("issuer")]
    now = time.time()
    for row in delegated or choices:
        if row["agent"] != agent or not valid(state, row, now):
            continue
        if row["project"] == project and covers(row["area"], area):
            if row.get("issuer") and parent_job and parent_job != row["parent_job"]:
                raise StoreError("this assignment belongs to a different parent job")
            return row
    if delegated:
        raise StoreError("outside assigned project or area, or assignment expired")
    answer = ruling(state, agent, project)
    if answer and answer.get("standing") and valid(state, answer, now):
        return answer
    if state.get("open") and not closed(state, agent, project) and not parent_job:
        return approve(state, request(state, owner, agent, project, area, purpose))
    return None


def allowed(state, owner, agent, project, now):
    """Whether the helper may work in this project at all, with or without a running job."""
    return bool(state.get("open")) or any(
        d["project"] == project and valid(state, d, now) for d in held(state, owner, agent))


def _held_by(state, grant, j):
    if grant.get("standing"):
        return helper(state, grant["agent"]) == helper(state, j["agent"])
    return grant["owner"] == j["owner"] and grant["agent"] == j["agent"]


def authorize_job(state, j, now):
    grant = state["decisions"].get(j.get("grant"))
    if not (valid(state, grant, now) and _held_by(state, grant, j) and j["project"] == grant["project"] and covers(grant["area"], j["area"])):
        raise StoreError("no valid assignment for this project and area")
    return grant


def delegate(state, parent, agent, owner, area, purpose, required):
    now = time.time()
    root = authorize_job(state, parent, now)
    if root.get("issuer") or not covers(root["area"], area):
        raise StoreError("delegation requires a covering owner assignment")
    if not area.endswith(".md") or area == ".md":
        raise StoreError("assign one exact Markdown deliverable")
    if not (parent["status"] == "finish" or (parent["status"] == "active" and parent["expires"] > now)):
        raise StoreError("use an active or completed parent job")
    row = _row(state, owner, agent, parent["project"], area, purpose)
    row.update(issuer=root["id"], task=parent["task"], parent_job=parent["id"], required=required,
               status="approved", until=min(root["until"], now + 3600))
    return row

"""Owner-approved write scopes. A job reserves a subset of a grant, never the reverse."""
from __future__ import annotations

import time
import unicodedata
import uuid

from .store import StoreError

DURATION = 24 * 60 * 60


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


def describe(grant):
    return {k: grant[k] for k in ("project", "area", "task", "until", "parent_job", "required") if k in grant}


def request(state, owner, agent, project, area, purpose):
    for item in scopes(state, owner):
        if (item["project"], item["area"], item["status"]) == (project, area, "pending"):
            return item
    uid = uuid.uuid4().hex
    row = dict(kind="access", id=uid, owner=owner, agent=agent, project=project, area=area,
               purpose=purpose, at=time.time(), why="", status="pending")
    state["decisions"][uid] = row
    return row


def select(state, owner, agent, project, area, parent_job):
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
    return None


def authorize_job(state, j, now):
    grant = state["decisions"].get(j.get("grant"))
    if not (valid(state, grant, now) and grant["owner"] == j["owner"] and grant["agent"] == j["agent"]
            and j["project"] == grant["project"] and covers(grant["area"], j["area"])):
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
    row = request(state, owner, agent, parent["project"], area, purpose)
    row.update(issuer=root["id"], task=parent["task"], parent_job=parent["id"], required=required,
               status="approved", until=min(root["until"], now + 3600))
    return row

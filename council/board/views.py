"""What the page reads: the whole table, one project's page, and the mark that says nothing changed.

Everything here only reads. Neither payload carries a session, a host or anything from the vault.
"""

from __future__ import annotations

import zlib

from . import PAGE_PAPERS
from .rules import archived, shown, shown_kind
from .store import Board

_PAGE_PAPER = ("id", "title", "sentence", "layout", "proofs", "finished", "family", "agent", "try_link", "try_text")


def mark(board: Board, now: float) -> str:
    """The revision of the record plus a digest of what time alone can change.

    A paper going quiet or a project going stale writes nothing, so the revision cannot say it.
    """
    rev = board.rev()
    return _mark(board, board.open_papers(), board.projects(), now, rev)


def table(board: Board, now: float, since: str = "") -> dict:
    """Every project with who works on it now; one short answer when `since` is still the mark."""
    rev = board.rev()
    papers = board.open_papers()
    sheets = board.projects()
    current = _mark(board, papers, sheets, now, rev)
    if since == current:
        return {"mark": current, "changed": False}
    live = _live_by_project(papers, now)
    counts = board.counts()
    shown_projects, archive = [], []
    for sheet in sheets:
        slug = sheet["slug"]
        changed = board.changed(slug)
        entries = live.get(slug, [])
        if archived(changed, now) and not entries:
            archive.append({"slug": slug, "name": sheet["name"]})
            continue
        shown_projects.append({
            "slug": slug, "name": sheet["name"], "summary": sheet["summary"], "stages": sheet["stages"],
            "current": sheet["current"], "papers": counts.get(slug, 0), "changed": changed, "live": entries,
        })
    shown_projects.sort(key=_order)
    return {"mark": current, "changed": True, "now": now, "projects": shown_projects, "archive": archive}


def page(board: Board, slug: str, now: float) -> dict:
    """One project: its sheet and workers, who works on it now, and its finished papers."""
    sheet = board.project(slug)
    if sheet is None:
        return {"error": "no such project"}
    mine = [paper for paper in board.open_papers() if paper["project"] == slug]
    papers = [{key: paper[key] for key in _PAGE_PAPER} for paper in board.papers(slug, PAGE_PAPERS)]
    return {"project": {**sheet, "workers": board.workers(slug)}, "live": _live(mine, now), "papers": papers}


def _mark(board: Board, papers: list[dict], sheets: list[dict], now: float, rev: int) -> str:
    """The revision and a digest that is the same on every run and every system (no hash(): it is salted)."""
    states = [f"p {paper['id']} {shown(paper, now)}" for paper in papers]
    states += [f"a {sheet['slug']} {int(archived(board.changed(sheet['slug']), now))}" for sheet in sheets]
    digest = zlib.crc32("\n".join(sorted(states)).encode("utf-8"))
    return f"{rev}.{digest:08x}"


def _live(papers: list[dict], now: float) -> list[dict]:
    entries = []
    for paper in papers:
        state = shown(paper, now)
        if state == "dropped":
            continue
        entries.append({
            "paper": paper["id"], "family": paper["family"], "agent": paper["agent"], "kind": shown_kind(paper),
            "state": state, "topic": paper["topic"], "since": paper["started"], "touched": paper["touched"],
            "question": paper["question"], "asked": paper["asked"],
            "helpers": [one["family"] for one in paper["helpers"] if one["ended"] is None],
        })
    return entries


def _live_by_project(papers: list[dict], now: float) -> dict[str, list[dict]]:
    by_project: dict[str, list[dict]] = {}
    for paper in papers:
        by_project.setdefault(paper["project"], []).append(paper)
    return {slug: _live(group, now) for slug, group in by_project.items()}


def _order(project: dict) -> tuple:
    """Whoever waits first, the longest waiting at the top; then whoever works; then the newest change."""
    states = {entry["state"] for entry in project["live"]}
    if "waiting" in states:
        # When the question was asked, not when the paper was touched: the pause that follows a question moves that.
        asked = min(entry["asked"] for entry in project["live"] if entry["state"] == "waiting")
        return (0, asked, 0)
    return (1 if "working" in states else 2, 0, -project["changed"])

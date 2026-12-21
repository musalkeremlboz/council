"""Portable project notes and device-local working directories. Never crawl linked files."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import tempfile

from .store import StoreError


def projects(store, action, name="", folder=None):
    links = store.data / "project-links.json"
    with store._locked(".projects.lock"):
        paths = json.loads(links.read_text(encoding="utf-8")) if links.exists() else {}
        if not isinstance(paths, dict) or not all(isinstance(x, str) for x in paths.values()):
            raise StoreError("unreadable project links")
        root = store.data / "workspace"
        if action == "list":
            names = {p.split("/")[1] for p in store.list("projects/") if p.count("/") >= 2}
            return [{"project": n, "folder": paths.get(n) or (str(root/n) if (root/n).is_dir() else None)}
                    for n in sorted(names | paths.keys())]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", name) or name in {
                "con", "prn", "aux", "nul", *(f"{s}{i}" for s in ("com", "lpt") for i in range(1, 10))}:
            raise StoreError("use a lowercase slug for the project")
        note = f"projects/{name}/project.md"
        if action == "create":
            if root.is_symlink() or name in paths or store.exists(note):
                raise StoreError("project already registered or workspace is a link")
            target = root / name
            target.mkdir(mode=0o700, parents=True, exist_ok=False)
        elif action == "link" and folder:
            target = Path(folder).expanduser().resolve(strict=True)
            if not target.is_dir() or target.is_relative_to(store.vault) or store.vault.is_relative_to(target):
                raise StoreError("choose a folder outside the vault")
            if name in paths and Path(paths[name]) != target and Path(paths[name]).exists():
                raise StoreError("project already points to another folder")
        else:
            raise StoreError("project link needs an existing directory")
        if not store.exists(note):
            store.write(note, f"# {name}\n", reason="register project")
        if action == "link":
            paths[name] = str(target)
            with tempfile.NamedTemporaryFile(dir=store.data, mode="w", encoding="utf-8", delete=False) as f:
                json.dump(paths, f, ensure_ascii=False, indent=2)
            os.replace(f.name, links)
        return {"project": name, "folder": str(target), "note": note}

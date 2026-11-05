"""Find a Luz-Project's state root and delivery root, so Luz Dev writes results into the project and everything else outside it.

Output layout (one rule for every Luz skill):
* the project directory ``D:\\Codes\\NNN-项目名`` holds results only (``docs\\01-需求对接``, ``docs\\02-产品开发``, ``docs\\03-验收交付`` and the implementation);
* the state root is the Luz-Project session's ``raw\\`` (``D:\\Codes\\skill输出\\Luz-Project\\<项目目录名>\\raw``): project.json, ledgers, facts, config, Crawl records;
* ``project.json`` → ``deliver_root`` (absolute) names the project directory; a project without it is an older one whose state root is also its project root.

Given a path, the state root is: the path itself when it holds project.json (a state root, or an older project root); the path's ``raw\\`` when that holds
project.json (the Luz-Project session directory); otherwise the path is taken as the project directory and the state root is
``<Luz-Project output>\\<that directory's name>\\raw``.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

PROJECT_OUTPUT = Path(os.environ.get("LUZ_PROJECT_OUTPUT") or r"D:\Codes\skill输出\Luz-Project")
DOCS_DIRNAME = "docs"
PLAN_DOCS = "02-产品开发"  # development-stage HTML, flat, named NN-名称.html
DOC_NUMBER = re.compile(r"^(\d{2})-.+")


class ProjectError(Exception):
    """The project could not be located."""


def state_root_of(path: str | Path) -> Path:
    """The state root for a state root, a Luz-Project session directory, an older project root or a project directory."""
    folder = Path(path).expanduser()
    if (folder / "project.json").is_file():
        return folder.resolve()
    if (folder / "raw" / "project.json").is_file():
        return (folder / "raw").resolve()
    candidate = PROJECT_OUTPUT / folder.name / "raw"
    if folder.name and (candidate / "project.json").is_file():
        return candidate.resolve()
    raise ProjectError(f"找不到项目的状态根：{folder} 下没有 project.json，{candidate} 也不存在（LUZ_PROJECT_ROOT 应指向状态根，即 Luz-Project 会话的 raw 目录）")


def load_project(state_root: Path) -> dict[str, Any]:
    try:
        data = json.loads((state_root / "project.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProjectError(f"无法读取 {state_root / 'project.json'}：{exc}") from exc
    return data if isinstance(data, dict) else {}


def deliver_root_of(state_root: Path, project: dict[str, Any] | None = None) -> Path:
    """The project directory results go to: ``deliver_root``, else the state root itself (older projects keep results in their project root)."""
    project = project if project is not None else load_project(state_root)
    value = str(project.get("deliver_root") or "").strip()
    return Path(value) if value else state_root


def crawl_session_of(state_root: Path) -> Path:
    """The directory whose ``raw\\00-crawl`` holds the project's Crawl records (the Luz-Project session; an older project root itself)."""
    return state_root.parent if state_root.name == "raw" else state_root


def locate(path: str | Path) -> dict[str, Any]:
    """{stateRoot, deliverRoot, name} for a project reference."""
    state_root = state_root_of(path)
    project = load_project(state_root)
    deliver = deliver_root_of(state_root, project)
    return {"stateRoot": state_root, "deliverRoot": deliver, "name": deliver.name or state_root.parent.name, "project": project}


def project_of_file(target: str | Path) -> Path | None:
    """The state root of the Luz project a file sits in, if any (an older project root with project.json and docs, or a project directory with a Luz-Project session)."""
    for folder in Path(target).resolve().parents:
        if (folder / "project.json").is_file() and (folder / DOCS_DIRNAME).is_dir():
            return folder
        candidate = PROJECT_OUTPUT / folder.name / "raw"
        if (folder / DOCS_DIRNAME).is_dir() and (candidate / "project.json").is_file():
            return candidate.resolve()
    return None


def next_doc_number(folder: Path) -> int:
    """Next two-digit file number in a flat docs folder."""
    numbers = [int(match.group(1)) for item in folder.iterdir() if (match := DOC_NUMBER.match(item.name))] if folder.is_dir() else []
    return max(numbers, default=0) + 1

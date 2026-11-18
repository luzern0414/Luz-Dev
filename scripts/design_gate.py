"""Shared Luz-Dev gate for real Crawl evidence and Luz-Design templates."""
from __future__ import annotations

import json
import importlib.util
import os
import sys
from pathlib import Path


def _design_scripts() -> Path:
    return Path(__file__).resolve().parents[1].parent / "Luz-Design" / "scripts"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location("_luz_dev_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def library():
    return _load(_design_scripts() / "template_library.py")


def resolve_session(output: Path, session: Path | None = None) -> Path:
    if session:
        return Path(session).resolve()
    env = os.environ.get("LUZ_DEV_SESSION") or os.environ.get("LUZ_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    output = Path(output).resolve()
    for parent in (output.parent, *output.parents):
        if ((parent / "project.json").is_file() or (parent / "raw/plan.json").is_file()
                or (parent / "raw/99-delivery/MANIFEST.json").is_file()):
            return parent
    raise ValueError("正式输出必须提供 --session 或 LUZ_PROJECT_ROOT，以绑定本阶段 Crawl 记录和模板选择")


def gate(output: Path, *, stage: str, template: str, session: Path | None = None, caller: str = "luz-dev") -> dict:
    output = Path(output).resolve()
    root = resolve_session(output, session)
    crawl_gate = _load(Path(__file__).resolve().parent / "crawl_gate.py")
    crawl = crawl_gate._preflight()
    state = crawl.state_root(root)
    if state is None and (root / "raw/project.json").is_file():
        state = root / "raw"
    plan = root / "raw/plan.json"
    if state is None and plan.is_file():
        value = json.loads(plan.read_text(encoding="utf-8-sig"))
        link = value.get("project") or {}
        if link:
            reference = link.get("stateRoot") or link.get("state_root")
            if not reference or crawl.state_root(Path(reference)) is None:
                raise ValueError("Dev 会话的 project 关联无效")
            state = crawl.state_root(Path(reference))
    evidence = Path(state).resolve() if state else root
    # Final project docs use the project's selection; intermediate session
    # pages keep their template record beside their own raw evidence files.
    template_root = evidence if state and (not plan.is_file() or not output.is_relative_to(root)) else root
    errors = crawl_gate.crawl_errors(evidence, stage, caller=caller, state_root=evidence)
    if errors:
        raise ValueError("Crawl 前置检索未通过：" + "; ".join(errors))
    library().require_selected(template_root, caller, stage, output, template)
    return {"root": root, "evidence_root": evidence, "template_root": template_root,
            "stage": stage, "caller": caller, "template": template}


def record(context: dict, output: Path, *, generator: str) -> None:
    library().record_output(context["template_root"], context["caller"], context["stage"], Path(output), context["template"], generator=generator)


def require_library_template(path: Path, expected: Path) -> None:
    if Path(path).resolve() != Path(expected).resolve():
        raise ValueError("正式页面必须使用 Luz-Design 登记的真实模板，不能传入任意 --template")

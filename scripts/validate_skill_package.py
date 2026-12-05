#!/usr/bin/env python3
"""Validate the Luz Dev package, automation, experience store, and local links."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
DEV_SCHEMA_PATH = ROOT / "contracts" / "handoff.schema.json"
REQUIRED = [
    "SKILL.md",
    "scripts/config_bundle.py",
    "scripts/log_cleanup.py",
    "assets/config/config.toml",
    "assets/config/system/api.env",
    "assets/config/tools/release.env",
    "assets/config/tools/backup.env",
    "assets/deploy/config-env.sh",
    "references/configuration-entry.md",
    "tests/test_config_bundle.py",
    "tests/test_log_cleanup.py",
    "scripts/context.py",
    "references/cards.json",
    "tests/test_context.py",
    "scripts/module_specs.py",
    "references/module-specs/README.md",
    "tests/test_module_specs.py",
    "tests/test_research_tracks.py",
    "references/standard-modules.json",
    "references/dev-checklist.json",
    "references/dev-checklist.html",
    "scripts/build_checklist.py",
    "backend/25-jobs/code/jobs/runner.py",
    "backend/tests/test_app_wiring.py",
    "backend/tests/test_event_contracts.py",
    "backend/tests/test_migrations.py",
    "backend/tests/event_contracts.py",
    "backend/alembic/versions/0001_baseline.py",
    "backend/22-admin-rbac/code/admin_rbac/testing.py",
    "backend/requirements-dev.txt",
    "WORKFLOW.md",
    "agents/openai.yaml",
    "references/implementation-architecture.md",
    "references/miniprogram.md",
    "references/admin.md",
    "references/mobile-app.md",
    "references/agent-foundation.md",
    "references/quality.md",
    "references/config-logging.md",
    "references/api-bindings.md",
    "references/index.md",
    "references/engineering-rules.md",
    "references/technical-plan-lifecycle.md",
    "references/function-catalog.json",
    "references/function-catalog.html",
    "references/result-patterns.md",
    "references/api-design.md",
    "references/project-handoff.md",
    "references/document-standards.md",
    "scripts/formal_doc.py",
    "tests/test_formal_doc.py",
    "scripts/project_link.py",
    "scripts/crawl_gate.py",
    "tests/test_crawl_gate.py",
    "scripts/check_output_layout.py",
    "scripts/make_summary.py",
    "backend/00-framework/tests/test_problem_details.py",
    "backend/tests/test_fn_marker.py",
    "scripts/build_function_catalog.py",
    "tests/test_function_catalog.py",
    "contracts/HANDOFF.md",
    "contracts/IMPLEMENTATION-RECORD.md",
    "contracts/handoff.schema.json",
    "assets/project-template/IMPLEMENTATION.md",
    "assets/project-template/PLAN.md",
    "assets/project-template/QUALITY.md",
    "assets/project-template/README.md",
    "references/project-engineering.html",
    "references/project-engineering.json",
    "scripts/build_project_engineering.py",
    "references/standards.json",
    "references/standards.html",
    "references/research.md",
    "references/research-sources.json",
    "references/patterns/README.md",
    "references/design-integration.md",
    "references/operations.md",
    "references/compliance.md",
    "references/legal-documents.md",
    "scripts/design_intake.py",
    "scripts/knowledge.py",
    "tests/test_knowledge.py",
    "knowledge/README.md",
    "knowledge/sources.json",
    "knowledge/facts.json",
    "knowledge/queries.json",
    "knowledge/index.html",
    "tests/test_design_intake.py",
    "assets/deploy/docker-compose.prod.yml",
    "assets/deploy/nginx.conf",
    "assets/deploy/api.env.example",
    "assets/deploy/backup.sh",
    "assets/deploy/LAUNCH-CHECKLIST.md",
    "assets/legal/privacy-policy.md",
    "assets/legal/user-terms.md",
    "assets/legal/face-consent.md",
    "assets/legal/prepaid-card-terms.md",
    "backend/27-legal/code/legal/__init__.py",
    "references/patterns/inventory.md",
    "references/patterns/order.md",
    "references/patterns/consistency.md",
    "references/patterns/queue-concurrency.md",
    "references/patterns/scheduler.md",
    "references/patterns/alerts-hitl.md",
    "references/patterns/rules-engine.md",
    "references/patterns/workflow-engine.md",
    "references/patterns/multi-agent.md",
    "references/patterns/knowledge-base.md",
    "references/module-specs/rules.json",
    "agent/00-core/code/agent_core/safe_expr.py",
    "agent/05-knowledge/code/agent_knowledge/acl.py",
    "agent/13-workflow/code/agent_workflow/engine.py",
    "agent/13-workflow/tests/test_workflow.py",
    "agent/14-rules/code/agent_rules/config_tool.py",
    "agent/14-rules/tests/test_rules.py",
    "references/patterns/pricing.md",
    "backend/00-framework/code/luzback/statemachine.py",
    "backend/07-inventory/code/inventory/reservation.py",
    "backend/08-order/code/order/jobs.py",
    "backend/10-after-sales/code/after_sales/__init__.py",
    "backend/13-reservation/code/booking/__init__.py",
    "backend/15-recharge/code/wallet/__init__.py",
    "backend/17-campaign/code/pricing/__init__.py",
    "scripts/tech_plan.py",
    "scripts/luz_shell.py",
    "scripts/build_standards.py",
    "tests/test_tech_plan.py",
    "backend/09-wechat-pay/code/wechat_pay/apiv3.py",
    "backend/09-wechat-pay/code/tests/test_apiv3.py",
    "assets/experience/RECORD-TEMPLATE.md",
    "assets/experience/PLAYBOOK-TEMPLATE.md",
    "backend/README.md",
    "backend/SPEC.md",
    "backend/MODULES.md",
    "backend/API.md",
    "backend/SECURITY.md",
    "backend/ROUTING.md",
    "backend/MICROSERVICES.md",
    "backend/CONTRACTS.md",
    "backend/MODULE-TEMPLATE.md",
    "backend/00-framework/code/luzback/__init__.py",
    "agent/README.md",
    "agent/backend/SPEC.md",
    "agent/shared/protocol.md",
    "experience/README.md",
    "experience/INDEX.md",
    "experience/notes.json",
    "experience/reusable/README.md",
    "experience/playbooks/README.md",
    "experience/reusable/scripts/README.md",
    "scripts/validate_handoff.py",
    "scripts/create_tech_plan.py",
    "scripts/record_experience.py",
    "tests/test_skill_automation.py",
    "tests/test_validate_handoff.py",
]
REQUIRED_DIRECTORIES = [
    "experience/records",
    "experience/playbooks",
    "experience/reusable/backend",
    "experience/reusable/frontend",
    "experience/reusable/scripts",
]
EXPERIENCE_NAME = re.compile(r"^EXP-(\d{4,})-.+\.md$")
SECRET_PATTERN = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bsk-[A-Za-z0-9_-]{20,}\b"
)
# Generated pages are self-contained: the only <link> allowed is the inline SVG tab icon.
EXTERNAL_LINK = re.compile(r'<link rel=(?!"icon" href="data:image/svg\+xml,)')
INLINE_ICON = '<link rel="icon" href="data:image/svg+xml,'


def page_safety_problems(page: str) -> list[str]:
    """Forbidden dependencies or unsafe rendering in a generated page, plus a missing tab icon."""
    problems = [marker for marker in ("<script src=", ".innerHTML") if marker in page]
    if EXTERNAL_LINK.search(page):
        problems.append("<link rel= (non-icon)")
    if INLINE_ICON not in page:
        problems.append('missing <link rel="icon"> tab icon')
    return problems


STATUSES = {"candidate", "verified", "deprecated"}
TASK_MODES = {"implementation", "review", "diagnosis", "analysis", "operations"}
TECH_PLAN_SECTIONS = {
    "overview",
    "research",
    "solution",
    "architecture",
    "design",
    "routes",
    "data",
    "modules",
    "features",
    "security",
    "launch",
    "testing-delivery",
    "reusable",
}
TECH_PLAN_TOKENS = {
    "{{TOKENS_CSS}}", "{{SHELL_CSS}}", "{{TOKEN_SOURCE}}", "{{PLAN_NUMBER}}", "{{TITLE}}", "{{TASK_MODE}}",
    "{{STATUS}}", "{{SECTIONS}}", "{{FAVICON}}",
}
# Templates agents copy or render; each says at the top that it is a skeleton and points to the rule card.
SKELETON_TEMPLATES = [
    "assets/project-template/IMPLEMENTATION.md",
    "assets/project-template/PLAN.md",
    "assets/project-template/QUALITY.md",
    "assets/project-template/README.md",
    "assets/legal/face-consent.md",
    "assets/legal/prepaid-card-terms.md",
    "assets/legal/privacy-policy.md",
    "assets/legal/user-terms.md",
    "assets/deploy/LAUNCH-CHECKLIST.md",
    "assets/deploy/RUNBOOK.md",
]
# What the entry layer must keep saying, each phrase in the one file that owns it: SKILL.md holds the protocol,
# references/index.md is the only routing table, the lifecycle and the engineering rules are rule pages the cards cut.
SKILL_MAX_CHARS = 8_000
ENTRY_PHRASES = {
    "SKILL.md": (
        "执行前必须建立技术方案",
        "每次调用必须同时查阅",
        "references/project-engineering.html",
        "一个任务一个目录",
        "scripts/create_tech_plan.py",
        "scripts/record_experience.py",
        "tech_plan.py feature",
        "tech_plan.py spec",
        "tech_plan.py submit",
        "tech_plan.py approve",
        "tech_plan.py design",
        "tech_plan.py gate",
        "check_document.py",
        "knowledge/",
        "references/index.md",
        "references/technical-plan-lifecycle.md",
        "references/engineering-rules.md",
        "references/research.md",
        "references/standards.json",
        "WORKFLOW.md",
        "Luz-Crawl",
        "$luz-system",
        "$luz-design",
        "## 硬边界",
        "## 项目模式",
        "## 沉淀",
        "--scope project",
        "--codified",
    ),
    "references/index.md": (
        "references/engineering-rules.md",
        "references/technical-plan-lifecycle.md",
        "references/research.md",
        "references/function-catalog.json",
        "references/result-patterns.md",
        "references/standards.json",
        "references/patterns/",
        "references/module-specs/",
        "references/design-integration.md",
        "references/operations.md",
        "references/compliance.md",
        "references/legal-documents.md",
        "references/project-handoff.md",
        "references/document-standards.md",
        "references/agent-foundation.md",
        "knowledge/README.md",
        "experience/README.md",
    ),
    "references/technical-plan-lifecycle.md": (
        "一个任务一个目录",
        "scripts/create_tech_plan.py",
        "tech_plan.py research",
        "tech_plan.py feature",
        "tech_plan.py standard",
        "tech_plan.py spec",
        "tech_plan.py submit",
        "tech_plan.py approve",
        "tech_plan.py design",
        "tech_plan.py gate",
        "tech_plan.py revise",
        "$luz-system",
    ),
    "references/engineering-rules.md": (
        "## 工程规则",
        "## 平台默认项",
        "## 项目结构",
        "## 规范清单",
        "## 方案页面",
        "## 技能协作",
        "check_document.py",
        "templates/documents/reading/dev/shared/luz-reading.css",
    ),
}
CORE_START = b"# ---- shared rule-card core"
CORE_END = b"# ---- end of shared rule-card core"


def validate_invocation_protocol(skill_text: str, design_root: Path) -> list[str]:
    """Rule cards (scripts/context.py + references/cards.json) and the 调用协议 that makes every call start from them."""
    errors: list[str] = []
    normalized = skill_text.replace("\r\n", "\n")
    # The invocation protocol is the first section and starts from the rule card.
    sections = re.findall(r"(?m)^## (.+)$", normalized)
    if not sections or not sections[0].startswith("调用协议"):
        errors.append("SKILL.md must open with the section 调用协议 (invocation protocol) before any other section")
    protocol = normalized.split("\n## ", 2)[1] if "\n## " in normalized else ""
    for phrase in ("scripts/context.py", "tech_plan.py rule", "tech_plan.py sediment", "本次沉淀"):
        if phrase not in protocol:
            errors.append(f"SKILL.md 调用协议 must mention {phrase}")
    # Agents choose skills from the parsed frontmatter; an unquoted ": " inside the description breaks it silently.
    description = re.search(r"(?m)^description: (.+)$", normalized)
    text = description.group(1) if description else ""
    try:
        import yaml  # noqa: PLC0415

        front = yaml.safe_load(normalized.split("---", 2)[1])
        if not isinstance(front, dict) or not isinstance(front.get("description"), str):
            errors.append("SKILL.md frontmatter does not parse to a name and a description string")
    except ImportError:
        if ": " in text:
            errors.append("SKILL.md description contains ': ' which breaks YAML; use a dash instead")
    except Exception as exc:  # noqa: BLE001 - any YAML error is a broken frontmatter
        errors.append(f"SKILL.md frontmatter is not valid YAML: {exc}")
    if "context.py" not in text:
        errors.append("SKILL.md description must tell agents to start with scripts/context.py")
    if len(text) > 1024:
        errors.append(f"SKILL.md description exceeds 1024 characters ({len(text)})")

    cards_path = ROOT / "references" / "cards.json"
    try:
        json.loads(cards_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return errors + [f"invalid references/cards.json: {exc}"]
    root_text = str(ROOT / "scripts")
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    import context  # noqa: PLC0415 - sibling script

    # Every card resolves to existing rule sections, so renaming a heading cannot silently empty a card.
    errors.extend(f"rule card: {problem}" for problem in context.check_cards())
    # Rule text lives in the rule pages: a card that cut SKILL.md would print what every call has already read.
    cards = json.loads(cards_path.read_text(encoding="utf-8"))
    for kind, card in cards.get("cards", {}).items():
        if any("SKILL.md" in str(spec.get("page", "")) for spec in context.card_sections(card, cards)):
            errors.append(f"rule card {kind} cuts SKILL.md; move the section into references/ and point the card there")
    ours = (ROOT / "scripts" / "context.py").read_bytes()
    theirs_path = design_root / "scripts" / "context.py"
    if theirs_path.is_file():
        theirs = theirs_path.read_bytes()
        try:
            same = ours[ours.index(CORE_START):ours.index(CORE_END)] == theirs[theirs.index(CORE_START):theirs.index(CORE_END)]
        except ValueError:
            same = False
        if not same:
            errors.append(f"scripts/context.py shared rule-card core differs from {theirs_path}; copy it byte for byte")
    for relative in SKELETON_TEMPLATES:
        path = ROOT / relative
        if path.is_file() and not any("context.py" in line for line in path.read_text(encoding="utf-8").splitlines()[:3]):
            errors.append(f"{relative} must say at the top that it is a skeleton and point to scripts/context.py")
    return errors


def validate_configuration_bundle() -> list[str]:
    """Exercise the reusable asset assembly; native services remain a project check."""
    import config_bundle

    try:
        with tempfile.TemporaryDirectory(prefix="luz-config-package-") as temporary:
            entry = config_bundle.init_bundle(Path(temporary) / "config")
            result = config_bundle.check_bundle(entry)
            return [f"configuration bundle: {error}" for error in result["errors"]]
    except (OSError, ValueError) as exc:
        return [f"configuration bundle: {exc}"]


def parse_frontmatter(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("缺少 front matter")
    try:
        end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("front matter 未闭合") from exc
    fields: dict[str, Any] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"无法解析元数据: {line}")
        key, raw = line.split(":", 1)
        raw = raw.strip()
        try:
            fields[key.strip()] = json.loads(raw) if raw[:1] in {'"', "[", "{"} else raw
        except json.JSONDecodeError as exc:
            raise ValueError(f"无法解析字段 {key.strip()}") from exc
    return fields


def validate_tech_plan_template(path: Path) -> list[str]:
    """The template must carry every render token, and a rendered implementation draft every section."""
    errors: list[str] = []
    if not path.is_file():
        return [f"missing technical-plan template: {path}"]
    text = path.read_text(encoding="utf-8")
    if not any("context.py" in line for line in text.splitlines()[:3]):
        errors.append("technical-plan template must point to scripts/context.py in its opening comment")
    found_tokens = set(re.findall(r"\{\{[A-Z0-9_]+\}\}", text))
    for token in sorted(TECH_PLAN_TOKENS - found_tokens):
        errors.append(f"technical-plan template missing token: {token}")
    for token in sorted(found_tokens - TECH_PLAN_TOKENS):
        errors.append(f"technical-plan template has unknown token: {token}")

    root_text = str(ROOT / "scripts")
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    try:
        import tech_plan
    except ImportError as exc:
        return errors + [f"cannot import tech_plan: {exc}"]
    plan = tech_plan.new_plan_data(
        number="00", topic="校验", mode="implementation", summary="校验", project_types=["miniprogram", "backend"],
        modules=["payment"], output_root=ROOT,
    )
    rendered = tech_plan.render_plan(plan)
    for section in sorted(TECH_PLAN_SECTIONS):
        if f'id="{section}"' not in rendered:
            errors.append(f"rendered implementation plan missing section: {section}")
    if '<main class="doc">' not in rendered or "<nav" in rendered:
        errors.append("rendered plan is not a Luz Design reading page")
    errors.extend(f"rendered plan: {problem}" for problem in page_safety_problems(rendered))
    if not plan["checklist"]["rules"] or not plan["checklist"]["baselines"]:
        errors.append("implementation plan did not derive standards checklist")
    return errors


def validate_standards(template_path: Path) -> list[str]:
    errors: list[str] = []
    data_path = ROOT / "references" / "standards.json"
    html_path = ROOT / "references" / "standards.html"
    if not data_path.is_file() or not html_path.is_file() or not template_path.is_file():
        return errors
    root_text = str(ROOT / "scripts")
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    try:
        import build_standards
    except ImportError as exc:
        return [f"cannot import standards builder: {exc}"]
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid standards.json: {exc}"]
    errors.extend(f"standards.json: {error}" for error in build_standards.validate_standards(data))
    if errors:
        return errors
    expected = build_standards.render(data, template_path.read_text(encoding="utf-8"))
    if html_path.read_text(encoding="utf-8") != expected:
        errors.append("references/standards.html is stale; run scripts/build_standards.py")
    for forbidden in page_safety_problems(expected):
        errors.append(f"standards.html contains forbidden dependency or unsafe rendering: {forbidden}")
    rule_ids = {rule["id"] for rule in data["rules"]}
    for required in ("PAY-001", "PAY-005", "PAY-006", "PAY-009", "PAY-010", "RFD-002", "RFD-003", "FACE-001", "FACE-002", "AUTHZ-001", "MONEY-001"):
        if required not in rule_ids:
            errors.append(f"standards.json is missing core rule {required}")
    if SECRET_PATTERN.search(data_path.read_text(encoding="utf-8")):
        errors.append("standards.json contains possible secret material")
    return errors


def validate_module_specs() -> list[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    import module_specs  # noqa: PLC0415 - sibling script

    library = module_specs.load_library()
    if len(library) < 10:
        return [f"references/module-specs has only {len(library)} module specs"]
    return [f"module spec: {problem}" for problem in module_specs.validate_specs(library)]


def validate_knowledge() -> list[str]:
    root_text = str(ROOT / "scripts")
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    import knowledge  # noqa: PLC0415

    base = knowledge.Knowledge(ROOT / "knowledge")
    errors = [f"knowledge: {error}" for error in base.validate()]
    for name in ("sources.json", "facts.json", "queries.json"):
        path = ROOT / "knowledge" / name
        if path.is_file() and SECRET_PATTERN.search(path.read_text(encoding="utf-8")):
            errors.append(f"knowledge/{name} contains possible secret material")
    return errors


def validate_pages_with_luz_design(design_root: Path) -> list[str]:
    """Run Luz Design's document checker (read-only) on the HTML pages this package generates."""
    script = design_root / "scripts" / "check_document.py"
    if not script.is_file():
        return []
    import subprocess  # noqa: PLC0415

    errors = []
    for relative in ("references/standards.html", "references/dev-checklist.html", "references/function-catalog.html", "knowledge/index.html"):
        page = ROOT / relative
        if not page.is_file():
            continue
        result = subprocess.run([sys.executable, "-X", "utf8", str(script), str(page)], capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
        errors += [f"{relative} fails Luz Design check: {line.strip()[6:]}" for line in result.stdout.splitlines() if line.strip().startswith("ERROR")]
    return errors


def validate_research_sources() -> list[str]:
    path = ROOT / "references" / "research-sources.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid research-sources.json: {exc}"]
    errors: list[str] = []
    for mode in TASK_MODES:
        if mode not in data.get("thresholds", {}):
            errors.append(f"research-sources.json missing threshold for {mode}")
    for tier in ("official", "standard", "opensource", "community"):
        if not data.get("tiers", {}).get(tier):
            errors.append(f"research-sources.json missing tier list: {tier}")
    standards_path = ROOT / "references" / "standards.json"
    modules = set()
    if standards_path.is_file():
        modules = {item["id"] for item in json.loads(standards_path.read_text(encoding="utf-8")).get("modules", [])}
    for module_id, module in data.get("modules", {}).items():
        if modules and module_id not in modules:
            errors.append(f"research-sources.json module {module_id} is not declared in standards.json")
        if module.get("officialRequired") and not (module.get("officialUrls") or module.get("queries")):
            errors.append(f"research-sources.json module {module_id} requires official sources but has no route")
        for query in module.get("queries", []):
            if not query.get("platform") or not query.get("query"):
                errors.append(f"research-sources.json module {module_id} has an incomplete query")
        for item in module.get("officialUrls", []):
            url = item if isinstance(item, str) else item.get("url", "")
            if not str(url).startswith("https://"):
                errors.append(f"research-sources.json module {module_id} official URL must be https: {url}")
    tracks = data.get("baselineTracks", {})
    for required in ("web-security", "admin-security", "container-deploy", "backup-dr"):
        if required not in tracks:
            errors.append(f"research-sources.json baselineTracks missing {required}")
    for track_id, track in tracks.items():
        if not track.get("name") or not track.get("queries"):
            errors.append(f"research-sources.json track {track_id} needs a name and queries")
        unknown_modes = [m for m in track.get("modes", []) if m not in TASK_MODES]
        if not track.get("modes") or unknown_modes:
            errors.append(f"research-sources.json track {track_id} has invalid modes: {unknown_modes or 'none'}")
        if track_id in modules:
            errors.append(f"research-sources.json track {track_id} clashes with a module id")
        if track.get("officialRequired") and not track.get("officialUrls"):
            errors.append(f"research-sources.json track {track_id} requires official sources but lists no officialUrls")
        for query in track.get("queries", []):
            if not query.get("platform") or not query.get("query"):
                errors.append(f"research-sources.json track {track_id} has an incomplete query")
        for item in track.get("officialUrls", []):
            url = item if isinstance(item, str) else item.get("url", "")
            if not str(url).startswith("https://"):
                errors.append(f"research-sources.json track {track_id} official URL must be https: {url}")
    return errors


def validate_experience_root(experience_root: Path) -> list[str]:
    errors: list[str] = []
    for relative in (
        "records",
        "playbooks",
        "reusable",
        "reusable/backend",
        "reusable/frontend",
        "reusable/scripts",
    ):
        if not (experience_root / relative).is_dir():
            errors.append(f"missing experience directory: {relative}")
    for relative in ("README.md", "INDEX.md", "reusable/README.md"):
        if not (experience_root / relative).is_file():
            errors.append(f"missing experience file: {relative}")

    index_path = experience_root / "INDEX.md"
    index_text = index_path.read_text(encoding="utf-8") if index_path.is_file() else ""
    if "<!-- EXPERIENCE_ROWS_START -->" not in index_text or "<!-- EXPERIENCE_ROWS_END -->" not in index_text:
        errors.append("experience/INDEX.md is missing table markers")

    for record in sorted((experience_root / "records").glob("*.md")):
        if record.name == "README.md":
            continue
        name_match = EXPERIENCE_NAME.fullmatch(record.name)
        if not name_match:
            errors.append(f"invalid experience filename: {record.name}")
            continue
        text = record.read_text(encoding="utf-8")
        try:
            fields = parse_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{record.name}: {exc}")
            continue
        record_id = str(fields.get("id", ""))
        expected_id = f"EXP-{int(name_match.group(1)):04d}"
        if record_id != expected_id:
            errors.append(f"{record.name}: id {record_id!r} does not match {expected_id}")
        if record_id not in index_text:
            errors.append(f"{record.name}: ID absent from experience index")
        for field in (
            "title",
            "status",
            "created",
            "updated",
            "task_mode",
            "plan",
            "tags",
            "evidence",
            "reusable_assets",
        ):
            if field not in fields:
                errors.append(f"{record.name}: missing field {field}")
        if fields.get("status") not in STATUSES:
            errors.append(f"{record.name}: invalid status {fields.get('status')!r}")
        if fields.get("task_mode") not in TASK_MODES:
            errors.append(f"{record.name}: invalid task_mode {fields.get('task_mode')!r}")
        evidence = fields.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append(f"{record.name}: evidence must be a list")
            evidence = []
        if fields.get("status") == "verified" and not evidence:
            errors.append(f"{record_id}: verified experience requires at least one evidence item（证据）")
        if fields.get("status") == "deprecated":
            deprecation = re.search(
                r"<!-- DEPRECATION_START -->(.*?)<!-- DEPRECATION_END -->", text, re.DOTALL
            )
            if deprecation is None or "原因：" not in deprecation.group(1):
                errors.append(f"{record.name}: deprecated experience requires a reason")
        if SECRET_PATTERN.search(text):
            errors.append(f"{record.name}: possible secret material")
        reusable_assets = fields.get("reusable_assets", [])
        if not isinstance(reusable_assets, list):
            errors.append(f"{record.name}: reusable_assets must be a list")
            reusable_assets = []
        for raw_asset in reusable_assets:
            asset = Path(str(raw_asset)).expanduser()
            candidates = [asset] if asset.is_absolute() else [ROOT / asset, experience_root / asset]
            if not any(candidate.resolve().exists() for candidate in candidates):
                errors.append(f"{record.name}: reusable asset does not exist: {raw_asset}")

    for playbook in sorted((experience_root / "playbooks").glob("*.md")):
        if playbook.name == "README.md":
            continue
        text = playbook.read_text(encoding="utf-8")
        if "状态：verified" not in text:
            errors.append(f"{playbook.name}: playbook must be verified")
        if not re.search(r"来源经验：EXP-\d{4,}", text):
            errors.append(f"{playbook.name}: playbook must cite a source experience")
        if SECRET_PATTERN.search(text):
            errors.append(f"{playbook.name}: possible secret material")

    # Keyed preference / lesson / fact entries and record de-duplication (record_experience.py check).
    scripts_dir = str(Path(__file__).resolve().parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import record_experience

    try:
        store_errors, _ = record_experience.check_store(experience_root)
    except ValueError as exc:
        store_errors = [str(exc)]
    errors.extend(f"experience store: {error}" for error in store_errors)
    return errors


DESIGN_READING_ASSETS = (
    "reference/function-catalog.template.html",
    "reference/knowledge.template.html",
    "reference/standards.template.html",
    "shared/luz-reading.css",
    "tech-plan/template.html",
    "tech-plan/tokens.snapshot.json",
)
DESIGN_REFERENCES = {
    "skill": "$LUZ_DESIGN_ROOT/SKILL.md",
    "integration": "references/design-integration.md",
}
STALE_DESIGN_PATTERN = re.compile(
    r"\." r"\./Luz-" r"Design/design|ROOT\.parent\s*/\s*[\"']Luz-" r"Design"
)


def resolve_design_root(
    cli_value: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
    dev_root: Path = ROOT,
) -> Path:
    """Resolve Design using CLI, environment, then the paired sibling default."""
    environment = os.environ if environ is None else environ
    if cli_value is not None:
        candidate = Path(cli_value)
    elif environment.get("LUZ_DESIGN_ROOT"):
        candidate = Path(environment["LUZ_DESIGN_ROOT"])
    else:
        candidate = dev_root.parent / "Luz-Design"
    return candidate.expanduser().resolve()


def validate_design_target(design_root: Path, dev_schema_path: Path = DEV_SCHEMA_PATH) -> list[str]:
    """Validate the real Design target and its producer/consumer contract boundary."""
    errors: list[str] = []
    if not design_root.is_dir():
        return [f"paired Design target is not a directory: {design_root}"]

    skill_path = design_root / "SKILL.md"
    if not skill_path.is_file():
        errors.append(f"paired Design target is missing SKILL.md: {design_root}")
    else:
        skill_text = skill_path.read_text(encoding="utf-8")
        if re.search(r"(?m)^name:\s*[\"']?luz-design[\"']?\s*$", skill_text) is None:
            errors.append(f"paired Design target is not the luz-design skill: {design_root}")

    # Luz Design reorganises its internals between releases. Luz Dev depends only on a stable contract:
    # the luz-design skill and a theme file (any known location). Design sessions come from Luz System (design_intake.py).
    root_text = str(ROOT / "scripts")
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    from luz_shell import find_themes  # noqa: PLC0415

    if find_themes(design_root) is None:
        errors.append(f"paired Design target has no theme file (references/themes.json or design/shared/themes/themes.json): {design_root}")
    return errors


def validate_agent_manifest(path: Path = ROOT / "agents" / "openai.yaml") -> list[str]:
    if not path.is_file():
        return [f"missing Agent manifest: {path.relative_to(ROOT)}"]
    text = path.read_text(encoding="utf-8")
    match = re.search(r"(?m)^\s{2}default_prompt:\s*(.*?)\s*$", text)
    if match is None or not match.group(1).strip("\"'"):
        return ["agents/openai.yaml must define a non-empty default_prompt"]
    return []


def validate_reference_index(path: Path = ROOT / "references" / "index.md") -> list[str]:
    if not path.is_file():
        return [f"missing reference index: {path.relative_to(ROOT)}"]
    text = path.read_text(encoding="utf-8")
    errors = [
        f"references/index.md is missing Design mapping: {route}"
        for route in DESIGN_REFERENCES.values()
        if route not in text
    ]
    if "--design-root" not in text or "LUZ_DESIGN_ROOT" not in text:
        errors.append("references/index.md must document both Design resolver overrides")
    # The index is the only routing table: SKILL.md lists no card names, so every card must have a row here.
    cards_path = ROOT / "references" / "cards.json"
    if cards_path.is_file():
        for kind in json.loads(cards_path.read_text(encoding="utf-8")).get("cards", {}):
            if f"`{kind}`" not in text:
                errors.append(f"references/index.md has no route to the rule card {kind}")
    return errors


def validate_stale_design_references() -> list[str]:
    errors: list[str] = []
    ignored_parts = {".git", ".superpowers", "__pycache__", ".pytest_cache"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in ignored_parts for part in path.parts):
            continue
        if path == Path(__file__).resolve() or path.suffix.lower() not in {".md", ".py", ".yaml", ".yml"}:
            continue
        text = path.read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if STALE_DESIGN_PATTERN.search(line):
                errors.append(
                    f"stale Design path in {path.relative_to(ROOT)}:{line_number}; use $LUZ_DESIGN_ROOT"
                )
    return errors


def validate_function_catalog(template_path: Path) -> list[str]:
    errors: list[str] = []
    data_path = ROOT / "references" / "function-catalog.json"
    html_path = ROOT / "references" / "function-catalog.html"
    if not data_path.is_file() or not html_path.is_file() or not template_path.is_file():
        return errors

    root_text = str(ROOT)
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    try:
        from scripts.build_function_catalog import render, validate_catalog
    except ImportError as exc:
        return [f"cannot import function catalog builder: {exc}"]

    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid function-catalog.json: {exc}"]
    errors.extend(f"function-catalog.json: {error}" for error in validate_catalog(data))

    html = html_path.read_text(encoding="utf-8")
    if not errors and html != render(data, template_path.read_text(encoding="utf-8")):
        errors.append("references/function-catalog.html is stale; run scripts/build_function_catalog.py")
    for forbidden in page_safety_problems(html):
        errors.append(f"function-catalog.html contains forbidden dependency or unsafe rendering: {forbidden}")
    for control_id in ("search-input", "module-filter"):
        if f'id="{control_id}"' not in html:
            errors.append(f"function-catalog.html missing control: {control_id}")
    if '<main class="doc">' not in html or "<aside" in html or "<nav" in html:
        errors.append("function-catalog.html is not a Luz Design reading page")
    module_ids = {module.get("id") for module in data.get("modules", []) if isinstance(module, dict)}
    if "result-flow" not in module_ids:
        errors.append("function-catalog.json is missing the result-flow module")
    if "resultPolicy" not in data:
        errors.append("function-catalog.json is missing resultPolicy")
    return errors


def validate_result_patterns() -> list[str]:
    path = ROOT / "references" / "result-patterns.md"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    for phrase in (
        "## 2. 页面落点决策矩阵",
        "不得显示为成功或失败",
        "支付结果确认中",
        "请勿重复支付",
        "replace 导航",
        "total = success + failed + skipped",
        "结果页必须可刷新、可深链",
    ):
        if phrase not in text:
            errors.append(f"result-patterns.md missing required rule: {phrase}")
    if SECRET_PATTERN.search(text):
        errors.append("result-patterns.md contains possible secret material")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design-root", type=Path, help="Luz Design package; overrides LUZ_DESIGN_ROOT")
    args = parser.parse_args(argv)
    design_root = resolve_design_root(args.design_root)
    print(f"DESIGN target: {design_root}")
    errors: list[str] = []
    for relative in REQUIRED:
        if not (ROOT / relative).exists():
            errors.append(f"missing required file: {relative}")
    for relative in REQUIRED_DIRECTORIES:
        if not (ROOT / relative).is_dir():
            errors.append(f"missing required directory: {relative}")

    for forbidden in ("frontend", "MODULES-DESIGN.md", "agent/frontend"):
        if (ROOT / forbidden).exists():
            errors.append(f"development package contains obsolete design/mixed path: {forbidden}")

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    header = skill.split('---', 2)[1] if skill.startswith('---\n') else ''
    if not re.search(r'^name:\s*luz-dev\s*$', header, re.M) or not re.search(r'^description:\s*\S.+$', header, re.M):
        errors.append("SKILL.md must declare luz-dev and a nonempty trigger description in frontmatter")
    skill_chars = len(skill.replace("\r\n", "\n"))
    if skill_chars > SKILL_MAX_CHARS:
        errors.append(f"SKILL.md has {skill_chars} characters (limit {SKILL_MAX_CHARS}); keep the protocol there and move detail into references")
    for relative, phrases in ENTRY_PHRASES.items():
        path = ROOT / relative
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        for required_phrase in phrases:
            if required_phrase not in text:
                errors.append(f"{relative} missing required workflow phrase: {required_phrase}")

    errors.extend(validate_invocation_protocol(skill, design_root))
    errors.extend(validate_configuration_bundle())
    errors.extend(validate_experience_root(ROOT / "experience"))

    record_template = (ROOT / "assets" / "experience" / "RECORD-TEMPLATE.md").read_text(encoding="utf-8")
    for marker in ("<!-- EVIDENCE_START -->", "<!-- EVIDENCE_END -->", "<!-- DEPRECATION_START -->", "<!-- DEPRECATION_END -->"):
        if marker not in record_template:
            errors.append(f"experience record template missing marker: {marker}")
    if SECRET_PATTERN.search(record_template):
        errors.append("experience record template contains possible secret material")

    dev_schema = json.loads(DEV_SCHEMA_PATH.read_text(encoding="utf-8"))
    if dev_schema.get("title") != "Luz design-to-development handoff":
        errors.append("handoff schema title is unexpected")
    # The schema is owned by Luz System and mirrored here (contracts/HANDOFF.md): same content, whatever the formatting.
    system_root = Path(os.environ.get("LUZ_SYSTEM_ROOT") or ROOT.parent / "Luz-System")
    system_schema = system_root / "references" / "handoff.schema.json"
    if system_schema.is_file():
        try:
            if json.loads(system_schema.read_text(encoding="utf-8")) != dev_schema:
                errors.append(f"contracts/handoff.schema.json differs from Luz System's {system_schema}; copy Luz System's file (the producer owns it)")
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"cannot compare the handoff schema with {system_schema}: {exc}")

    errors.extend(validate_design_target(design_root, DEV_SCHEMA_PATH))
    errors.extend(validate_agent_manifest())
    errors.extend(validate_reference_index())
    reading_templates = design_root / "templates/documents/reading/dev"
    missing_templates = [name for name in DESIGN_READING_ASSETS if not (reading_templates / name).is_file()]
    if missing_templates:
        errors.extend(f"missing Design reading asset: {reading_templates / name}" for name in missing_templates)
    else:
        errors.extend(validate_tech_plan_template(reading_templates / "tech-plan/template.html"))
        errors.extend(validate_function_catalog(reading_templates / "reference/function-catalog.template.html"))
        errors.extend(validate_standards(reading_templates / "reference/standards.template.html"))
    errors.extend(validate_result_patterns())
    errors.extend(validate_research_sources())
    errors.extend(validate_knowledge())
    errors.extend(validate_module_specs())
    errors.extend(validate_pages_with_luz_design(design_root))
    errors.extend(validate_stale_design_references())

    markdown_link = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    markdown_files = sorted(
        path for path in ROOT.rglob("*.md") if ".git" not in path.parts and ".superpowers" not in path.parts
    )
    for markdown in markdown_files:
        text = markdown.read_text(encoding="utf-8")
        if SECRET_PATTERN.search(text):
            errors.append(f"possible secret material in {markdown.relative_to(ROOT)}")
        for raw_target in markdown_link.findall(text):
            target = raw_target.strip().split()[0].strip("<>")
            parsed = urlparse(target)
            if parsed.scheme in {"http", "https", "mailto"} or target.startswith("#"):
                continue
            clean = unquote(target.split("#", 1)[0])
            if clean and not (markdown.parent / clean).resolve().exists():
                errors.append(f"broken local link in {markdown.relative_to(ROOT)}: {target}")

    if errors:
        print(f"FAIL: {len(errors)} issue(s)")
        for error in errors:
            print("ERROR", error)
        return 1
    records = len(list((ROOT / "experience" / "records").glob("EXP-*.md")))
    print(
        f"PASS: Luz Dev package, automation, {records} experience record(s), "
        f"source boundary, {len(markdown_files)} Markdown files, and Design target {design_root} validated"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

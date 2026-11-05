"""七个技能的链条在文档里完整：Project 交来的数据、给 Ops 的证据、给用户的正式文档都有明确的落点，旧的“五个技能”说法不再出现。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEVEN = ("Luz-Project", "Luz-System", "Luz-Design", "Luz-Dev", "Luz-Ops", "Luz-Writing", "Luz-Crawl")


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_skill_and_readme_name_all_seven_skills_and_not_five():
    skill, readme = read("SKILL.md"), read("README.md")
    for name in SEVEN:
        assert name in skill, f"SKILL.md does not name {name}"
        assert name in readme, f"README.md does not name {name}"
    for text in (skill, readme, read("WORKFLOW.md")):
        assert not re.search(r"five Luz skills|五个技能|other four skills", text)


def test_project_handoff_names_the_data_files_and_the_ops_checks():
    text = read("references/project-handoff.md")
    for needle in ("features.json", "intake.json", "changes.json", "logic_edits", "project.py link", "evidence_checks",
                   "@pytest.mark.fn", "ops.py checklist", "NN-实现报告.html", "状态根", "deliver_root"):
        assert needle in text, needle
    # every Ops check the document names must exist in Luz-Ops' matrix when Luz-Ops is installed next to this skill
    matrix = ROOT.parent / "Luz-Ops" / "references" / "operations-matrix.json"
    if matrix.is_file():
        known = {c["id"] if isinstance(c, dict) else c for c in (json.loads(matrix.read_text(encoding="utf-8"))["checks"])}
        named = set(re.findall(r"`([a-z_]+)`", text)) & {"functional", "contract", "integration", "security", "migration", "rollback", "backup_restore",
                                                         "observability", "performance", "load_stress", "handoff", "api_contract", "queue_concurrency",
                                                         "scheduler", "alert_loop", "rules_calc", "kb_quality", "workflow_debug", "agent_eval",
                                                         "browser_automation", "miniprogram_automation"}
        assert named and named <= known, sorted(named - known)


def test_client_facing_documents_are_pdf_and_developer_pages_are_html():
    text = read("references/document-standards.md")
    for needle in ("PDF", "HTML", "不提及其他文件", "表题", "一、", "formal_doc.py", "docs/03-验收交付", "docs/02-产品开发"):
        assert needle in text, needle
    skill = read("SKILL.md")
    assert "formal PDF" in skill and "document-standards.md" in skill


def test_new_references_are_routed_and_carded():
    index = read("references/index.md")
    cards = json.loads(read("references/cards.json"))["cards"]
    for rel in ("api-design.md", "project-handoff.md", "document-standards.md"):
        assert rel in index, rel
    assert {"api-data", "project-handoff", "client-documents"} <= set(cards)
    pages = {s["page"] for card in cards.values() for s in card["sections"]}
    assert {"api-design.md", "project-handoff.md", "document-standards.md"} <= pages


def test_handoff_schema_mirror_matches_luz_system_when_present():
    theirs = ROOT.parent / "Luz-System" / "references" / "handoff.schema.json"
    if theirs.is_file():
        assert json.loads(theirs.read_text(encoding="utf-8")) == json.loads(read("contracts/handoff.schema.json"))

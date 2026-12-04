"""Project-specific overviews reflect the existing contract and stay hash-bound."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tech_plan


def existing_plan():
    return {"schema": "luz-dev-plan/2", "number": "123", "topic": "已有项目契约", "mode": "implementation",
            "modules": ["knowledge"], "projectTypes": ["backend"],
            "sections": [{"id": "data", "title": "数据", "blocks": []}, {"id": "routes", "title": "接口", "blocks": []}],
            "moduleSpecs": [{"id": "existing", "name": "现有知识库", "summary": "保留已有契约", "modules": ["knowledge"]}],
            "research": {"sources": []}}


def section_body(plan, section_id):
    section = next(section for section in plan["sections"] if section["id"] == section_id)
    return tech_plan.section_parts(plan, section)[0][2]


def test_absent_conventions_preserve_the_existing_default_overviews_and_hash():
    plan = existing_plan()
    assert "PostgreSQL" in section_body(plan, "data")
    assert "/api/v1/app" in section_body(plan, "routes")
    assert "Idempotency-Key" in section_body(plan, "routes")
    # Captured from the unmodified renderer for this exact legacy plan shape.
    assert tech_plan.content_hash(plan) == "f5d297421b265d3a087189a088463f3b7c67ed9efee14158a0c7465d62cd01ed"


def test_explicit_data_conventions_replace_inapplicable_generic_database_claims():
    plan = existing_plan()
    plan["dataConventions"] = ["RAG 项目目录使用 SQLite，稳定文档标识为 TEXT。", "版本字段保留当前 JSON 文本格式。"]
    body = section_body(plan, "data")
    assert "SQLite" in body and "TEXT" in body and "JSON" in body
    assert "PostgreSQL" not in body and "id BIGINT" not in body


def test_explicit_api_conventions_replace_inapplicable_generic_routes_and_paging():
    plan = existing_plan()
    plan["apiConventions"] = ["RAG 使用 `/v1/projects`，Atlas 使用 `/api/runs`。", "项目列表按 limit、offset 返回当前契约。"]
    body = section_body(plan, "routes")
    assert "/v1/projects" in body and "/api/runs" in body and "offset" in body
    assert "/api/v1/app" not in body and "next_cursor" not in body and "trace_id" not in body


def test_retained_reference_does_not_claim_the_deleted_body_is_still_archived(monkeypatch):
    plan = existing_plan()
    plan["research"]["sources"] = [{"id": "S1", "title": "已保留的原文结论", "url": "https://example.org/contract",
        "read": True, "retainedEvidence": {"session": "external-stage", "caller": "luz-dev", "stage": "technical-plan", "source_id": "SRC-001"}}]
    monkeypatch.setattr(tech_plan, "research_evidence_errors", lambda source: [])
    body = tech_plan.render_sources(plan)
    assert "封存结论" in body and "有正文归档" not in body
    del plan["research"]["sources"][0]["retainedEvidence"]
    assert "有正文归档" in tech_plan.render_sources(plan)


@pytest.mark.parametrize("field", ["dataConventions", "apiConventions"])
def test_conventions_are_part_of_the_approved_content_guard(field):
    plan = existing_plan()
    original_hash = tech_plan.content_hash(plan)
    plan[field] = ["当前项目已有的存储与接口约定。"]
    assert tech_plan.content_hash(plan) != original_hash
    # Simulate an approved offline fixture; no approval record is written.
    plan.update(status="approved", approval={"contentHash": tech_plan.content_hash(plan)})
    changed = deepcopy(plan)
    changed[field] = ["改变后的项目存储与接口约定。"]
    errors, _ = tech_plan.check_plan(changed, "development")
    assert any("方案在批准后被修改" in error for error in errors)


@pytest.mark.parametrize("field", ["dataConventions", "apiConventions"])
@pytest.mark.parametrize("invalid", ["SQLite", [], [23], ["TODO"]])
def test_explicit_conventions_require_completed_text_items(field, invalid):
    plan = existing_plan()
    plan[field] = invalid
    errors, _ = tech_plan.check_plan(plan, "review")
    assert any(field in error for error in errors)

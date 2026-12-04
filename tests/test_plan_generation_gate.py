"""Rendering and failed submission must not publish unresearched plan content."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tech_plan


@pytest.mark.parametrize("command", ["render", "submit"])
def test_plan_generation_without_crawl_preserves_existing_files(tmp_path, capsys, command):
    result = tech_plan.create_plan("门禁测试", "implementation", tmp_path, "")
    data = Path(result["data"])
    page = Path(result["path"])
    value = json.loads(data.read_text(encoding="utf-8"))
    value["summary"] = "Unverified business claim that must not reach the output"
    value["sections"][0]["blocks"] = [{"type": "p", "text": "UNVERIFIED_BUSINESS_CONTENT"}]
    data.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    previous = {p: p.read_bytes() for p in (page, data)}
    code = tech_plan.main(["--output-root", str(tmp_path), command, result["sequence"]])
    output = capsys.readouterr()
    assert code != 0
    assert "Crawl" in output.out + output.err
    assert {p: p.read_bytes() for p in (page, data)} == previous


def test_save_boundary_cannot_publish_without_research(tmp_path):
    result = tech_plan.create_plan("保存门禁", "implementation", tmp_path, "")
    data, page = Path(result["data"]), Path(result["path"])
    value = json.loads(data.read_text(encoding="utf-8"))
    value["sections"][0]["blocks"] = [{"type": "p", "text": "UNVERIFIED_BUSINESS_CONTENT"}]
    before = {p: p.read_bytes() for p in (page, data)}
    with pytest.raises(tech_plan.PlanError, match="Crawl"):
        tech_plan.save_plan(value, page, data)
    assert {p: p.read_bytes() for p in (page, data)} == before


def test_public_write_pages_cannot_bypass_research(tmp_path):
    result = tech_plan.create_plan("公开写入门禁", "implementation", tmp_path, "")
    data, page = Path(result["data"]), Path(result["path"])
    value = json.loads(data.read_text(encoding="utf-8"))
    value["sections"][0]["blocks"] = [{"type": "p", "text": "UNVERIFIED_BUSINESS_CONTENT"}]
    before = page.read_bytes()
    with pytest.raises(tech_plan.PlanError, match="Crawl"):
        tech_plan.write_pages(value, page, data)
    assert page.read_bytes() == before


def test_initialization_only_publishes_a_neutral_template_scaffold(tmp_path):
    result = tech_plan.create_plan("初始化", "implementation", tmp_path, "UNVERIFIED_SUMMARY", modules=["payment"])
    page = Path(result["path"]).read_text(encoding="utf-8")
    assert "UNVERIFIED_SUMMARY" not in page
    assert "回调先验签" not in page
    assert "尚未形成技术方案" in page
    assert "UNVERIFIED_SUMMARY" in Path(result["data"]).read_text(encoding="utf-8")


@pytest.mark.parametrize("mode", ["implementation", "diagnosis"])
def test_local_evidence_cannot_publish_a_new_implementation_plan(tmp_path, mode):
    sys.path.append(str(Path(__file__).resolve().parents[2] / "Luz-Crawl" / "scripts"))
    import crawl_preflight

    result = tech_plan.create_plan("本地证据", mode, tmp_path, "")
    data, page = Path(result["data"]), Path(result["path"])
    plan = json.loads(data.read_text(encoding="utf-8"))
    crawl_preflight.run(Path(result["folder"]), "luz-dev", "按现有实现复核", research="local",
                        reason="复现已批准状态错误并核对现有测试", stage="technical-plan")
    if mode == "diagnosis":
        assert tech_plan.plan_crawl_errors(plan, data) == []
        errors, _ = tech_plan.check_plan(plan)
        assert not any("尚未执行 Luz-Crawl 调研" in e or "已阅读来源" in e for e in errors)
        return
    before = {path: path.read_bytes() for path in (data, page)}
    with pytest.raises(tech_plan.PlanError, match="技术实现需要真实搜索"):
        tech_plan.save_plan(plan, page, data)
    assert {path: path.read_bytes() for path in before} == before


def test_existing_approval_keeps_its_policy_but_a_new_approval_requires_search(tmp_path):
    sys.path.append(str(Path(__file__).resolve().parents[2] / "Luz-Crawl" / "scripts"))
    import crawl_preflight

    result = tech_plan.create_plan("批准依据", "implementation", tmp_path, "")
    data = Path(result["data"])
    plan = json.loads(data.read_text(encoding="utf-8"))
    crawl_preflight.run(Path(result["folder"]), "luz-dev", "复核原方案", research="local",
                        reason="已批准的原版本", stage="technical-plan")
    plan["status"] = "approved"
    plan["approval"] = {"contentHash": tech_plan.content_hash(plan)}
    assert tech_plan.plan_crawl_errors(plan, data) == []
    plan["approval"]["requiresTechnicalSearch"] = True
    assert any("技术实现需要真实搜索" in e for e in tech_plan.plan_crawl_errors(plan, data))


def test_approval_checks_existing_output_hash_without_overwriting(tmp_path):
    sys.path.append(str(Path(__file__).resolve().parents[2] / "Luz-Crawl" / "scripts"))
    from test_crawl_preflight import complete_fixture
    result = tech_plan.create_plan("成品篡改", "implementation", tmp_path, "")
    data, page = Path(result["data"]), Path(result["path"])
    value = json.loads(data.read_text(encoding="utf-8"))
    complete_fixture(Path(result["folder"]), "luz-dev", "technical-plan")
    tech_plan.save_plan(value, page, data)
    page.write_text(page.read_text(encoding="utf-8") + "TAMPERED", encoding="utf-8")
    before = page.read_bytes()
    errors, _ = tech_plan.process_problems(value, data, "approve")
    assert any("模板" in str(error) for error in errors)
    assert page.read_bytes() == before


def test_development_requires_its_own_mode_stage(tmp_path):
    sys.path.append(str(Path(__file__).resolve().parents[2] / "Luz-Crawl" / "scripts"))
    from test_crawl_preflight import complete_fixture
    result = tech_plan.create_plan("实现独立阶段", "implementation", tmp_path, "")
    data, page = Path(result["data"]), Path(result["path"])
    value = json.loads(data.read_text(encoding="utf-8"))
    complete_fixture(Path(result["folder"]), "luz-dev", "technical-plan")
    tech_plan.save_plan(value, page, data)
    errors, _ = tech_plan.process_problems(value, data, "development")
    assert any("Crawl" in str(error) and "implementation" in str(error) for error in errors)
    complete_fixture(Path(result["folder"]), "luz-dev", "implementation")
    errors, _ = tech_plan.process_problems(value, data, "development")
    assert not any("Crawl" in str(error) for error in errors)


def test_research_setup_saves_raw_without_regenerating_the_page(tmp_path):
    result = tech_plan.create_plan("调研准备", "implementation", tmp_path, "")
    data, page = Path(result["data"]), Path(result["path"])
    value = json.loads(data.read_text(encoding="utf-8"))
    value["sections"][0]["blocks"] = [{"type": "p", "text": "UNVERIFIED_BUSINESS_CONTENT"}]
    data.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    before = page.read_bytes()
    assert tech_plan.main(["--output-root", str(tmp_path), "research", result["sequence"], "--add-query", "bing=system|offline query"]) == 0
    assert json.loads(data.read_text(encoding="utf-8"))["research"]["queries"][-1]["query"] == "offline query"
    assert page.read_bytes() == before


def test_project_render_uses_the_technical_plan_stage(tmp_path):
    sys.path.append(str(Path(__file__).resolve().parents[2] / "Luz-Crawl" / "scripts"))
    from test_crawl_preflight import complete_fixture
    state = tmp_path / "project-state"
    state.mkdir()
    (state / "project.json").write_text(json.dumps({"name": "stage fixture", "crawl": {"evidence_index": "00-crawl"}}), encoding="utf-8")
    result = tech_plan.create_plan("阶段匹配", "implementation", tmp_path / "out", "", project=state)
    complete_fixture(Path(result["folder"]), "luz-dev", "technical-plan")
    complete_fixture(state, "luz-dev", "implementation")
    args = ["--output-root", str(tmp_path / "out"), "render", result["sequence"]]
    before = {Path(p): Path(p).read_bytes() for p in (result["path"], result["data"])}
    assert tech_plan.main(args) != 0
    assert {p: p.read_bytes() for p in before} == before
    complete_fixture(state, "luz-dev", "technical-plan")
    assert tech_plan.main(args) == 0

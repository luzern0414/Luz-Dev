"""给用户、商户的正式文档：内容规矩检查、Markdown 骨架转换、协议模板自身合规；排版导出在有 Luz Design 与 WPS/Word 时才实测。"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import formal_doc  # noqa: E402
from luz_shell import resolve_design_root


def ready_formal_output(root, target):
    """Real gates with offline research; it is never a business conclusion."""
    sys.path.append(str(ROOT.parent / "Luz-Crawl/scripts"))
    sys.path.insert(0, str(resolve_design_root() / "scripts"))
    from test_crawl_preflight import complete_fixture
    from design_gate import library
    complete_fixture(root, "luz-dev", "implementation")
    library().select(root, "luz-dev", "implementation", "docx-paginated", str(target.resolve()))

GOOD = {
    "title": "示例门店小程序技术方案", "subtitle": "技术方案说明", "info": [["项目名称", "示例门店小程序"], ["版本", "V1.0"]], "toc": True,
    "sections": [
        {"key": "arch", "title": "总体技术方案", "blocks": [
            {"type": "text", "text": "系统由小程序、管理后台和后端服务组成。"},
            {"type": "sub", "text": "部署方式"},
            {"type": "bullets", "items": ["全站使用 HTTPS", "数据库每日备份"]},
            {"type": "table", "caption": "系统组成与职责", "columns": ["组成", "职责"], "rows": [["小程序", "预约与支付"], ["后端服务", "业务规则"]]}]},
        {"key": "law", "title": "个人信息保护", "blocks": [{"type": "text", "text": "按《个人信息保护法》只收集业务必需的信息。"}]},
    ],
}


def problems_of(mutate) -> list[str]:
    spec = copy.deepcopy(GOOD)
    mutate(spec)
    return formal_doc.check_spec(spec)


def test_good_spec_passes_and_law_names_are_not_file_references():
    assert formal_doc.check_spec(GOOD) == []


def test_external_reference_titles_survive_conversion_to_word_source():
    spec = copy.deepcopy(GOOD)
    citation = '[S1] 发布机构，《年度调研报告》，第 3 章，https://example.org/report。'
    spec['sections'].append({'key': 'references', 'title': '参考来源', 'blocks': [{'type': 'text', 'text': citation}]})
    assert formal_doc.check_spec(spec) == []
    assert formal_doc.to_docx_spec(spec)['sections'][-1]['blocks'][0]['p'] == citation


def test_headings_without_brackets_or_typed_numbers():
    assert any("括号" in p for p in problems_of(lambda s: s["sections"][0].update(title="部署方式（以云服务器为例）")))
    assert any("手打编号" in p for p in problems_of(lambda s: s["sections"][0].update(title="一、总体技术方案")))
    assert any("二级标题" in p for p in problems_of(lambda s: s["sections"][0]["blocks"][1].update(text="部署（云）")))


def test_every_table_has_a_caption_and_consistent_columns():
    assert any("表题" in p for p in problems_of(lambda s: s["sections"][0]["blocks"][3].update(caption="")))
    assert any("列" in p for p in problems_of(lambda s: s["sections"][0]["blocks"][3]["rows"].append(["只有一列"])))
    assert any("widths" in p for p in problems_of(lambda s: s["sections"][0]["blocks"][3].update(widths=[1])))


def test_no_cards_or_other_blocks():
    assert any("不支持" in p for p in problems_of(lambda s: s["sections"][0]["blocks"].append({"type": "cards", "items": []})))


@pytest.mark.parametrize("text", ["详见《功能清单》", "见《隐私政策》", "配套文件已提供", "另见部署手册", "按《用户服务协议》执行", "参见《需求变更台账》"])
def test_documents_do_not_point_to_other_files(text):
    assert any("不提及其他文件" in p for p in problems_of(lambda s: s["sections"][1]["blocks"][0].update(text=text)))


@pytest.mark.parametrize("text", ["【商户全称】", "待补充", "TODO", "xxx"])
def test_placeholders_block_the_build(text):
    assert any("占位" in p for p in problems_of(lambda s: s["sections"][1]["blocks"][0].update(text=text)))
    with pytest.raises(formal_doc.DocError):
        spec = copy.deepcopy(GOOD)
        spec["sections"][1]["blocks"][0]["text"] = text
        formal_doc.build(spec, ROOT / "never.pdf")


def test_markdown_skeleton_converts_with_captions_and_without_template_notes():
    md = """<!-- 模板只是骨架 -->
# 【产品名称】隐私政策

> 模板说明（发布前删除本段）：不属于正文。

版本：【版本号】　生效日期：【YYYY 年 M 月 D 日】

## 一、我们是谁

处理者：【商户全称】。

## 二、收集信息

<!-- 表题：个人信息收集一览 -->
| 功能 | 信息 |
|---|---|
| 登录 | OpenID |

1. **查阅**：随时可以。
2. 删除。

☐ 我已阅读并同意（界面勾选行不属于文档）
"""
    spec = formal_doc.from_markdown(md)
    assert spec["title"] == "【产品名称】隐私政策"
    assert spec["info"] == [["版本", "【版本号】"], ["生效日期", "【YYYY 年 M 月 D 日】"]]
    assert [s["title"] for s in spec["sections"]] == ["我们是谁", "收集信息"]
    table = spec["sections"][1]["blocks"][0]
    assert table["caption"] == "个人信息收集一览" and table["rows"] == [["登录", "OpenID"]]
    assert spec["sections"][1]["blocks"][1] == {"type": "bullets", "items": ["查阅：随时可以。", "删除。"]}
    assert "模板说明" not in str(spec) and "我已阅读" not in str(spec)


@pytest.mark.parametrize("name", ["user-terms", "privacy-policy", "face-consent", "prepaid-card-terms"])
def test_legal_templates_convert_and_only_fail_on_merchant_blanks(name):
    spec = formal_doc.from_markdown((ROOT / "assets" / "legal" / f"{name}.md").read_text(encoding="utf-8"))
    assert spec["sections"], name
    problems = formal_doc.check_spec(spec)
    # 模板自己不能违反规矩：除了待商户填写的【】外，不应有任何别的问题
    others = [p for p in problems if "占位" not in p]
    assert others == [], (name, others)
    assert any("占位" in p for p in problems), f"{name} 应保留给商户填写的【】"


def test_build_exports_pdf_when_design_and_word_are_available(tmp_path):
    try:
        formal_doc.design_modules(None)
    except formal_doc.DocError:
        pytest.skip("没有找到 Luz Design")
    target = tmp_path / "方案.pdf"
    ready_formal_output(tmp_path, target)
    try:
        docx, pdf = formal_doc.build(GOOD, target, tmp_path / "raw/formal-docs", session=tmp_path)
    except formal_doc.DocError as exc:
        if "Word" in str(exc) or "WPS" in str(exc):
            pytest.skip(f"本机没有可用的 Word 兼容软件：{exc}")
        raise
    assert pdf.is_file() and pdf.stat().st_size > 2000 and docx.is_file() and docx.parent == tmp_path / "raw/formal-docs"
    fitz = pytest.importorskip("fitz")
    text = "".join(page.get_text() for page in fitz.open(pdf))
    squeezed = text.replace(" ", "").replace(chr(10), "")
    assert "目录" in squeezed and "一、总体技术方案" in squeezed and "表1" in squeezed and "（一）部署方式" in squeezed


def test_no_document_is_written_before_the_crawl_preflight(tmp_path, capsys):
    spec = tmp_path / "spec.json"
    spec.write_text(__import__("json").dumps(GOOD, ensure_ascii=False), encoding="utf-8")
    pdf = tmp_path / "协议.pdf"
    assert formal_doc.main(["build", str(spec), str(pdf)]) == 1
    assert "Crawl" in capsys.readouterr().err
    assert not pdf.exists() and not (tmp_path / "raw").exists()
    markdown = tmp_path / "terms.md"
    markdown.write_text("# 用户协议\n", encoding="utf-8")
    assert formal_doc.main(["from-markdown", str(markdown), "--out", str(tmp_path / "out.json")]) == 1
    assert not (tmp_path / "out.json").exists()


def test_a_file_in_a_luz_project_is_checked_against_the_implementation_stage(tmp_path, monkeypatch):
    project = tmp_path / "001-示例"
    (project / "docs" / "03-验收交付").mkdir(parents=True)
    (project / "project.json").write_text("{}", encoding="utf-8")
    asked = []
    crawl_gate = formal_doc._CRAWL_GATE

    monkeypatch.setattr(crawl_gate, "crawl_errors", lambda session, stage=None, caller=None, state_root=None: asked.append((Path(session), stage, caller, Path(state_root))) or ["没有记录"])
    with pytest.raises(formal_doc.DocError):
        formal_doc.require_crawl(project / "docs" / "03-验收交付" / "隐私政策.pdf", None)
    assert asked == [(project.resolve(), "implementation", "luz-dev", project.resolve())]
    monkeypatch.setattr(crawl_gate, "crawl_errors", lambda *a, **k: [])
    formal_doc.require_crawl(project / "docs" / "03-验收交付" / "隐私政策.pdf", None)
    formal_doc.require_crawl(tmp_path / "elsewhere.pdf", tmp_path)


def test_a_file_in_a_project_with_a_luz_project_session_is_checked_against_the_state_roots_session(tmp_path, monkeypatch):
    import json

    crawl_gate = formal_doc._CRAWL_GATE
    import project_link  # type: ignore

    lp = tmp_path / "lp"  # the Luz-Project output root
    state = lp / "014-示例" / "raw"
    state.mkdir(parents=True)
    project = tmp_path / "codes" / "014-示例"
    (project / "docs" / "03-验收交付").mkdir(parents=True)
    (state / "project.json").write_text(json.dumps({"deliver_root": str(project)}), encoding="utf-8")
    monkeypatch.setattr(project_link, "PROJECT_OUTPUT", lp)
    pdf = project / "docs" / "03-验收交付" / "隐私政策.pdf"
    assert formal_doc.project_root_of(pdf) == state.resolve()
    assert formal_doc.project_root_of(tmp_path / "elsewhere" / "x.pdf") is None
    asked = []
    monkeypatch.setattr(crawl_gate, "crawl_errors", lambda session, stage=None, caller=None, state_root=None: asked.append((Path(session), stage, caller, Path(state_root))) or [])
    formal_doc.require_crawl(pdf, None)
    # raw/00-crawl of the Luz-Project session holds the records; the waiver is asked of the state root itself
    assert asked == [(lp.resolve() / "014-示例", "implementation", "luz-dev", state.resolve())]


def test_word_sources_of_a_pdf_in_a_project_stay_out_of_the_project_folder(tmp_path, monkeypatch):
    import json
    import types

    import project_link  # type: ignore

    lp = tmp_path / "lp"
    state = lp / "014-示例" / "raw"
    state.mkdir(parents=True)
    project = tmp_path / "codes" / "014-示例"
    (project / "docs" / "03-验收交付").mkdir(parents=True)
    (state / "project.json").write_text(json.dumps({"deliver_root": str(project), "stages": [{"id": "implementation", "owner": "luz-dev"}],
                                                   "crawl": {"evidence_index": "00-crawl"}}), encoding="utf-8")
    monkeypatch.setattr(project_link, "PROJECT_OUTPUT", lp)
    built = []

    def fake_build(spec, docx, *, context):
        assert context.output == docx
        built.append(docx)
        docx.write_bytes(b"docx")
        docx.with_suffix(".pdf").write_bytes(b"%PDF")

    monkeypatch.setattr(formal_doc, "design_modules", lambda root: None)
    monkeypatch.setitem(sys.modules, "check_document", types.SimpleNamespace(main=lambda argv: 0))
    monkeypatch.setitem(sys.modules, "make_docx_paginated", types.SimpleNamespace(build=fake_build))
    pdf = project / "docs" / "03-验收交付" / "隐私政策.pdf"
    ready_formal_output(state, pdf)
    docx, made = formal_doc.build(GOOD, pdf)
    assert made == pdf.resolve() and pdf.read_bytes() == b"%PDF"
    assert docx.parent == state.resolve() / "formal-docs"
    assert sorted(p.name for p in (project / "docs" / "03-验收交付").iterdir()) == ["隐私政策.pdf"]  # no raw/ or Word file in the project
    # a standalone PDF keeps its Word source in raw/ beside it
    alone = tmp_path / "session" / "方案.pdf"
    ready_formal_output(alone.parent, alone)
    docx, _ = formal_doc.build(GOOD, alone, session=alone.parent)
    assert docx.parent == (tmp_path / "session" / "raw" / "formal-docs").resolve()

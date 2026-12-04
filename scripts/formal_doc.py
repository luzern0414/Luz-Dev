"""给用户、商户或客户的正式文档：校验 → Word 排版 → 导出 PDF。

覆盖 Luz Dev 交给用户的文字文档：技术方案说明、用户协议、隐私政策、专项同意书、部署与运维说明。
版式由 Luz Design 保证（封面、目录、页眉标题、页脚页码居中、全黑白、一、（一）自动编号、表题在表上方、跨页写“续表 N”），
本脚本只负责在交给 Design 之前把内容规矩检查一遍：

    python -X utf8 scripts/formal_doc.py check  spec.json
    python -X utf8 scripts/formal_doc.py from-markdown assets/legal/privacy-policy.md --out spec.json [--session DIR]
    python -X utf8 scripts/formal_doc.py build  spec.json 隐私政策.pdf [--word-dir DIR] [--design-root PATH] [--session DIR]

写文档（from-markdown、build）之前必须先用 Luz-Crawl 取得足够的信息：文件在 Luz 项目里，查项目 implementation 阶段的前置检索；
不在项目里，用 --session 指定做过前置检索的会话目录。check 只做检查，不受此限。

spec.json（与 Luz-Project 的方案说明书同一种块）：
    {"title": "…", "subtitle": "…", "info": [["项目名称", "…"], ["版本", "V1.0"], ["日期", "2026-11-02"]], "toc": true,
     "sections": [{"key": "…", "title": "一级标题", "blocks": [
         {"type": "text", "text": "…"}, {"type": "sub", "text": "二级标题"}, {"type": "bullets", "items": ["…"]},
         {"type": "table", "caption": "表题", "columns": ["…"], "rows": [["…"]], "widths": [2, 5]}]}]}

只交付导出的 PDF；Word 源文件留在 --word-dir（默认：独立任务在 PDF 同级的 raw/formal-docs；PDF 在项目里时在项目状态根的 formal-docs），不交给用户，项目目录里不放。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import project_link  # noqa: E402
_crawl_spec = importlib.util.spec_from_file_location("_luz_dev_formal_crawl_gate", ROOT / "scripts/crawl_gate.py")
_CRAWL_GATE = importlib.util.module_from_spec(_crawl_spec)
_crawl_spec.loader.exec_module(_CRAWL_GATE)

BLOCKS = {"text", "sub", "bullets", "table", "matrix"}
# Reject deferring required content to another file, not genuine source titles.
OTHER_FILE = re.compile(r"(?:按|以)《[^》]+》(?:执行|为准)|配套文件|详见|参见|另见|见《|见附件|见下表所列文件")
PLACEHOLDER = re.compile(r"待补充|TODO|TBD|占位符|占位文字|lorem ipsum|【[^】]*】|XXX", re.I)
BRACKETS = re.compile(r"[（(）)]")
TYPED_NUMBER = re.compile(r"^\s*(?:[一二三四五六七八九十]+、|（[一二三四五六七八九十]+）|\d+[.、．]|第[一二三四五六七八九十]+[章条节])")


class DocError(Exception):
    pass


def project_root_of(target: Path) -> Path | None:
    """The state root of the Luz project a file sits in, if any: a project directory has docs/ and a Luz-Project session
    (``<Luz-Project 输出>/<项目目录名>/raw/project.json``); an older project root holds project.json and docs/ itself."""
    return project_link.project_of_file(target)


def require_crawl(target: Path, session: Path | None, *, stage: str = "implementation") -> None:
    """A document is written only after the Crawl preflight of the work it belongs to is complete: the project's
    implementation stage when the file sits in a Luz project, otherwise the Dev session given with --session."""
    crawl_errors = _CRAWL_GATE.crawl_errors

    project = project_root_of(target)
    if project is not None:
        errors = crawl_errors(project_link.crawl_session_of(project), stage, caller="luz-dev", state_root=project)
    elif session is not None:
        errors = crawl_errors(session, stage, caller="luz-dev")
    else:
        errors = ["文件不在 Luz 项目目录内，需要用 --session 指定做过 Crawl 前置检索的会话目录"]
    if errors:
        raise DocError("写文档前必须先用 Luz-Crawl 取得足够的信息（run → 读正文 → conclude → check）：\n  " + "\n  ".join(errors))


def iter_texts(spec: dict[str, Any]):
    yield "标题", str(spec.get("title", ""))
    yield "副标题", str(spec.get("subtitle", ""))
    for key, value in spec.get("info") or []:
        yield f"封面 {key}", str(value)
    for section in spec.get("sections", []):
        yield f"章 {section.get('title', '')}", str(section.get("title", ""))
        for block in section.get("blocks", []):
            kind = block.get("type")
            where = f"章 {section.get('title', '')}"
            if kind in {"text", "sub"}:
                yield where, str(block.get("text", ""))
            elif kind == "bullets":
                for item in block.get("items", []):
                    yield where, str(item)
            elif kind in {"table", "matrix"}:
                yield f"{where} 表题", str(block.get("caption", ""))
                for cell in block.get("columns", []):
                    yield f"{where} 表头", str(cell)
                for row in block.get("rows", []):
                    for cell in row:
                        yield f"{where} 表格", str(cell)


def check_spec(spec: dict[str, Any]) -> list[str]:
    """返回问题清单；空表示可以交给 Design 排版。"""
    problems: list[str] = []
    if not str(spec.get("title", "")).strip():
        problems.append("缺少文档标题 title")
    sections = spec.get("sections")
    if not isinstance(sections, list) or not sections:
        return problems + ["没有章节 sections"]
    seen: set[str] = set()
    for index, section in enumerate(sections, 1):
        title = str(section.get("title", "")).strip()
        if not title:
            problems.append(f"第 {index} 章没有标题")
            continue
        if title in seen:
            problems.append(f"章标题重复：{title}")
        seen.add(title)
        if BRACKETS.search(title):
            problems.append(f"标题不写括号说明：{title}（说明放进正文或表题）")
        if TYPED_NUMBER.match(title):
            problems.append(f"标题不手打编号（Word 自动编号 一、（一）1.）：{title}")
        blocks = section.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            problems.append(f"章没有内容：{title}")
            continue
        for block in blocks:
            kind = block.get("type")
            if kind not in BLOCKS:
                problems.append(f"{title}：不支持 {kind!r} 块（只有 {sorted(BLOCKS)}；不用卡片、指标卡、图标）")
            elif kind == "sub":
                text = str(block.get("text", ""))
                if BRACKETS.search(text):
                    problems.append(f"二级标题不写括号说明：{text}")
                if TYPED_NUMBER.match(text):
                    problems.append(f"二级标题不手打编号：{text}")
            elif kind == "bullets" and not block.get("items"):
                problems.append(f"{title}：列点没有内容")
            elif kind in {"table", "matrix"}:
                columns, rows = block.get("columns") or [], block.get("rows") or []
                if not str(block.get("caption", "")).strip():
                    problems.append(f"{title}：每张表都要有表题 caption")
                if not columns or not rows:
                    problems.append(f"{title}：表缺少表头或数据行")
                for row in rows:
                    if len(row) != len(columns):
                        problems.append(f"{title}：表《{block.get('caption', '')}》有一行 {len(row)} 列，表头 {len(columns)} 列")
                        break
                widths = block.get("widths")
                if widths and len(widths) != len(columns):
                    problems.append(f"{title}：widths 与表头列数不一致")
    for where, text in iter_texts(spec):
        hit = OTHER_FILE.search(text)
        if hit:
            problems.append(f"{where}：每份文件把自己的内容写完整，不提及其他文件（{hit.group(0)}）")
        hit = PLACEHOLDER.search(text)
        if hit:
            problems.append(f"{where}：还有待填写的占位（{hit.group(0)}），填完再构建")
    return problems


def to_docx_spec(spec: dict[str, Any]) -> dict[str, Any]:
    def blocks(section: dict[str, Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for block in section["blocks"]:
            kind = block["type"]
            if kind == "text":
                out.append({"p": block["text"]})
            elif kind == "sub":
                out.append({"sub": block["text"]})
            elif kind == "bullets":
                out.append({"items": block["items"]})
            elif kind == "table":
                table = {"header": block["columns"], "rows": block["rows"], "caption": block["caption"]}
                if block.get("widths"):
                    table["widths"] = block["widths"]
                out.append({"table": table})
            else:  # matrix
                rows = [[row[0]] + ["是" if cell in (True, "✓", "y", "是") else "—" for cell in row[1:]] for row in block["rows"]]
                out.append({"table": {"header": block["columns"], "rows": rows, "caption": block["caption"]}})
        return out

    return {"type": "proposal", "title": spec["title"], "style": "paper", "mono": True, "toc": bool(spec.get("toc", True)),
            "cover": {"subtitle": spec.get("subtitle", ""), "info": spec.get("info") or []},
            "sections": [{"heading": s["title"], "blocks": blocks(s)} for s in spec["sections"]]}


def design_modules(design_root: Path | None) -> Path:
    from luz_shell import resolve_design_root

    root = resolve_design_root(design_root)
    scripts = root / "scripts"
    if not (scripts / "make_docx_paginated.py").is_file():
        raise DocError(f"找不到 Luz Design 的 make_docx_paginated.py：{scripts}（用 --design-root 或 LUZ_DESIGN_ROOT 指定）")
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    return scripts


def build(spec: dict[str, Any], pdf: Path, word_dir: Path | None = None, design_root: Path | None = None,
          *, session: Path | None = None, stage: str = "implementation") -> tuple[Path, Path]:
    """先 Word、再由本机 WPS 文字或 Word 排版并导出 PDF；返回 (Word 源文件, PDF)。"""
    problems = check_spec(spec)
    if problems:
        raise DocError("内容未通过检查：\n  " + "\n  ".join(problems))
    pdf = Path(pdf).resolve()
    require_crawl(pdf, session, stage=stage)
    from design_gate import gate, record
    try:
        context = gate(pdf, stage=stage, template="docx-paginated", session=session or project_root_of(pdf))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise DocError(str(exc)) from exc
    design_modules(design_root)
    import check_document  # type: ignore
    import make_docx_paginated  # type: ignore
    from design_output_gate import verified_output_context

    if word_dir is None:  # Word sources are process files: in the project's state root for a PDF inside a project, else in raw/ beside the PDF
        state = project_root_of(pdf)
        word_dir = state / "formal-docs" if state is not None else pdf.parent / "raw" / "formal-docs"
    docx = (Path(word_dir) / pdf.with_suffix(".docx").name).resolve()
    try:
        verified = verified_output_context(context["evidence_root"], "luz-dev", stage, pdf, "docx-paginated",
                                           working_output=docx, template_root=context["template_root"])
        # No directories or files are created before both public API gates pass.
        docx.parent.mkdir(parents=True, exist_ok=True)
        pdf.parent.mkdir(parents=True, exist_ok=True)
        make_docx_paginated.build(to_docx_spec(spec), docx, context=verified)
    except FileNotFoundError as exc:
        raise DocError(f"找不到排版用的 Word 兼容软件（WPS 文字或 Word）：{exc}") from exc
    except Exception as exc:  # noqa: BLE001 - 排版步骤会运行外部软件
        raise DocError(f"Word 排版失败：{exc}") from exc
    if check_document.main(["--allow", "paper", "--allow", "cover", "--allow", "header", str(docx)]) != 0:
        raise DocError(f"{docx.name} 未通过 Luz Design check_document")
    made = docx.with_suffix(".pdf")
    if made != pdf:
        pdf.write_bytes(made.read_bytes())
        made.unlink()
    record(context, pdf, generator="Luz-Dev/scripts/formal_doc.py:build")
    return docx, pdf


# ------------------------------------------------------------------ Markdown 骨架 → spec
TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}")
CAPTION = re.compile(r"^<!--\s*表题[：:]\s*(.+?)\s*-->\s*$")


def plain(text: str) -> str:
    return re.sub(r"\*\*([^*]+)\*\*|`([^`]+)`", lambda m: m.group(1) or m.group(2), text).strip()


def from_markdown(source: str, info_keys: tuple[str, ...] = ("版本", "生效日期", "日期")) -> dict[str, Any]:
    """把 assets/legal 这类 Markdown 骨架转成 spec：# 标题；## 章；### 二级标题；有序/无序列表；表前用 <!-- 表题：… --> 给表题。
    模板说明（> 引用块、HTML 注释）与界面勾选行（☐）不属于文档，转换时丢弃。"""
    spec: dict[str, Any] = {"title": "", "info": [], "toc": False, "sections": []}
    section: dict[str, Any] | None = None
    caption = ""
    table: list[list[str]] = []
    items: list[str] = []
    paragraph: list[str] = []

    def target() -> list[dict[str, Any]]:
        nonlocal section
        if section is None:
            section = {"key": "intro", "title": "总则", "blocks": []}
            spec["sections"].append(section)
        return section["blocks"]

    def flush() -> None:
        nonlocal table, items, paragraph, caption
        if paragraph:
            target().append({"type": "text", "text": "".join(paragraph)})
            paragraph = []
        if items:
            target().append({"type": "bullets", "items": items})
            items = []
        if table:
            header, *rows = table
            target().append({"type": "table", "caption": caption, "columns": header, "rows": rows})
            table, caption = [], ""

    for raw in source.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        if stripped.startswith(("<!--", ">")) and not CAPTION.match(stripped):
            continue
        if CAPTION.match(stripped):
            flush()
            caption = CAPTION.match(stripped).group(1)
            continue
        if stripped.startswith("☐"):
            continue
        if stripped.startswith("# "):
            spec["title"] = plain(stripped[2:])
        elif stripped.startswith("## "):
            flush()
            title = TYPED_NUMBER.sub("", plain(stripped[3:])).strip()
            section = {"key": f"s{len(spec['sections']) + 1}", "title": title, "blocks": []}
            spec["sections"].append(section)
        elif stripped.startswith("### "):
            flush()
            target().append({"type": "sub", "text": TYPED_NUMBER.sub("", plain(stripped[4:])).strip()})
        elif TABLE_ROW.match(stripped):
            if paragraph or items:
                flush()
            if SEPARATOR.match(stripped):
                continue
            table.append([plain(cell) for cell in stripped.strip("|").split("|")])
        elif re.match(r"^(\d+[.、]|[-*])\s+", stripped):
            if paragraph or table:
                flush()
            items.append(plain(re.sub(r"^(\d+[.、]|[-*])\s+", "", stripped)))
        else:
            if items or table:
                flush()
            pairs = [p for p in re.split(r"[\s　]{2,}|　", stripped) if "：" in p]
            if section is None and pairs and all(p.split("：", 1)[0] in info_keys for p in pairs):
                spec["info"].extend([p.split("：", 1)[0], plain(p.split("：", 1)[1])] for p in pairs)
            else:
                paragraph.append(plain(stripped))
    flush()
    return spec


def load(path: Path) -> dict[str, Any]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DocError(f"无法读取 {path}：{exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="检查内容是否符合正式文档规则")
    check.add_argument("spec", type=Path)
    convert = sub.add_parser("from-markdown", help="把 Markdown 骨架转成 spec")
    convert.add_argument("markdown", type=Path)
    convert.add_argument("--out", type=Path, required=True)
    convert.add_argument("--session", type=Path, default=None, help="文件不在 Luz 项目内时，做过 Crawl 前置检索的会话目录")
    convert.add_argument("--stage", default="implementation", help="正文所属的实际业务阶段")
    make = sub.add_parser("build", help="Word 排版并导出 PDF")
    make.add_argument("spec", type=Path)
    make.add_argument("pdf", type=Path)
    make.add_argument("--word-dir", type=Path, default=None)
    make.add_argument("--design-root", type=Path, default=None)
    make.add_argument("--session", type=Path, default=None, help="文件不在 Luz 项目内时，做过 Crawl 前置检索的会话目录")
    make.add_argument("--stage", default="implementation", help="本次正式文档所属阶段（项目默认 implementation）")
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            problems = check_spec(load(args.spec))
            for problem in problems:
                print("ERROR", problem)
            print("FAIL" if problems else "PASS", args.spec)
            return 1 if problems else 0
        if args.command == "from-markdown":
            require_crawl(args.out, args.session, stage=args.stage)
            spec = from_markdown(args.markdown.read_text(encoding="utf-8"))
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"已写入 {args.out}：{len(spec['sections'])} 章；先填完【】再 check")
            return 0
        docx, pdf = build(load(args.spec), args.pdf, args.word_dir, args.design_root, session=args.session, stage=args.stage)
        print(f"Word 源文件（不交付）：{docx}\nPDF（交付）：{pdf}")
        return 0
    except (DocError, OSError, ValueError, TypeError, KeyError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

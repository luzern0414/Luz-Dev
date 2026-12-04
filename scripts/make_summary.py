"""生成汇总页 NNN-主题.html（七个技能共用，母本在 Luz-Design，其余仓库放同样的副本）。

  py -X utf8 make_summary.py spec.json <会话目录> [--stage <项目阶段>] [--check] [--project-linked]

汇总页放在会话目录根（与 raw 目录同级），文件名与目录同名。版式固定：浅色正式文档、单一字体族、Markdown 层级字阶（桌面正文 18、手机 16）、
第一行是主标题、比较用带表题的表，推理用段落。成品本身就是 HTML 的任务也遵守同一阅读版式。

spec.json：
  {"title": "主标题",
   "sections": [
     {"title": "成果", "text": "可选的一段话",
      "table": {"caption": "表 1 成果清单", "columns": ["名称", "用途", "位置"], "rows": [["…", "…", "…"]],
                "align": ["left", "left", "left"]}}]}
align 每列 left / center / right，缺省 left（长文字靠左，短值居中，金额靠右）。节内没有内容就不要写这一节。
正文/表格单元格可用 {"text": "原文标题", "href": "https://发布方/原文"}；本会话内使用 raw/... 相对链接。
每节可用 paragraphs 数组表达连续段落；无需把推理挤进表格。链接不接受脚本、凭据、绝对本地路径或上级目录。
超过八节的长文自动在首节后提供可跳转目录，桌面与窄屏均保留。
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

# Imagegen 彩色实心图标，原图与派生记录见 kit/frontend/generated-assets.json
# solid-content.webp SHA-256: 618fc056653ec49d6a8871fc0702d992761ab12efa467ef91a2c959f32bd1ff6
# 文台 from kit/assets/icon-templates/catalog.json, embedded for the portable shared renderer.
ICON = "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%2232%22%20height%3D%2232%22%20viewBox%3D%220%200%2032%2032%22%20role%3D%22img%22%3E%3Ctitle%3E%E6%96%87%E5%8F%B0%3C%2Ftitle%3E%3Cpath%20fill%3D%22%23007FD9%22%20fill-rule%3D%22evenodd%22%20d%3D%22M7%205h18a3%203%200%200%201%203%203v16a3%203%200%200%201-3%203H7a3%203%200%200%201-3-3V8a3%203%200%200%201%203-3Zm2%205v4h14v-4Zm0%207v5h5v-5Zm8%200v5h6v-5Z%22%2F%3E%3C%2Fsvg%3E"

MD_TYPE = r'''/* luz-md-type:start
   阅读型网页的 Markdown 层级（母本：Luz-Design/references/md-type.css）。其他技能的样式文件里夹着同一段，
   改这里之后运行 py -X utf8 scripts/sync_md_type.py --write 同步，不要在别处手改（不带参数运行只报告 SAME 或 DIFF）。
   规则见 file-design.html 网页文件 › 排版参数（逐级数值表）与 visual-design.html 一 › 字体与字号 › 字阶表的阅读型网页一行：手机（小于 768）与桌面（768 及以上）各一套字号，
   桌面正文 18，手机 16；每一级的字号、字重、行高、上下留白固定，页面只取这些级别，不另造样式。
   只管文字层级，不管容器宽度、颜色主题与组件：颜色取页面已有的变量，缺省用下面的回退值。 */
:root {
  --md-body: 16px;  --md-body-lh: 1.75;
  --md-h1: 28px;  --md-h2: 24px;  --md-h3: 20px;  --md-h4: 16px;  --md-h5: 14px;  --md-h6: 14px;
  --md-table: 14px;  --md-aux: 14px;  --md-code: 14px;
  --md-measure: 42em;
}
@media (min-width: 768px) {
  :root {
    --md-body: 18px;  --md-body-lh: 1.8;
    --md-h1: 36px;  --md-h2: 28px;  --md-h3: 22px;  --md-h4: 18px;  --md-h5: 16px;  --md-h6: 14px;
    --md-table: 16px;  --md-aux: 14px;  --md-code: 16px;
  }
}
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
body { font-size: var(--md-body); line-height: var(--md-body-lh); font-weight: 400; font-kerning: normal; text-rendering: optimizeLegibility; overflow-wrap: break-word; }
h1, h2, h3, h4, h5, h6 { font-family: inherit; font-style: normal; letter-spacing: 0; text-wrap: balance; }
h1 { margin: 0 0 24px; font-size: var(--md-h1); line-height: 1.25; font-weight: 700; }
h2 { margin: 56px 0 16px; padding-bottom: 12px; border-bottom: 1px solid var(--line, #d7e0e8); font-size: var(--md-h2); line-height: 1.3; font-weight: 700; }
h3 { margin: 40px 0 12px; font-size: var(--md-h3); line-height: 1.4; font-weight: 600; }
h4 { margin: 28px 0 8px; font-size: var(--md-h4); line-height: 1.5; font-weight: 600; }
h5 { margin: 24px 0 8px; font-size: var(--md-h5); line-height: 1.5; font-weight: 600; color: var(--muted, var(--ink-2, #526071)); }
h6 { margin: 20px 0 8px; font-size: var(--md-h6); line-height: 1.5; font-weight: 600; color: var(--muted, var(--ink-2, #526071)); }
p { margin: 0 0 16px; }
p, ul, ol, dl, blockquote { max-width: var(--md-measure); }
ul, ol { margin: 0 0 16px; padding-left: 1.6em; }
li { margin: 0; }
li + li { margin-top: 6px; }
li > ul, li > ol { margin: 6px 0 0; }
ul { list-style: disc; }
ul ul { list-style: circle; }
ul ul ul { list-style: square; }
li::marker { color: var(--muted, var(--ink-2, #526071)); }
dt { font-weight: 600; }
dd { margin: 2px 0 12px; padding-left: 1em; }
strong, b { font-weight: 600; }
em, i, cite, address { font-style: normal; font-weight: 600; }
blockquote { margin: 0 0 16px; padding: 4px 0 4px 16px; border-left: 4px solid var(--line, #d7e0e8); color: var(--muted, var(--ink-2, #526071)); }
blockquote > :last-child { margin-bottom: 0; }
hr { margin: 40px 0; border: 0; border-top: 1px solid var(--line, #d7e0e8); }
small, figcaption, caption, time, .aux, .src { font-size: var(--md-aux); line-height: 1.6; }
caption, figcaption { margin: 0; padding: 0 0 10px; color: var(--muted, var(--ink-2, #526071)); text-align: center; }
caption { caption-side: top; }
table { font-size: var(--md-table); line-height: 1.65; font-variant-numeric: tabular-nums; }
th { font-weight: 600; }
td > :last-child, th > :last-child { margin-bottom: 0; }
code, kbd, samp, pre { font-family: "Cascadia Mono", "Consolas", "Microsoft YaHei", monospace; font-size: var(--md-code); line-height: 1.6; }
code, kbd, samp { padding: 2px 6px; border-radius: 8px; background: var(--surface-soft, var(--surface-2, #edf3f7)); overflow-wrap: anywhere; }
pre { margin: 0 0 16px; padding: 16px 20px; overflow: auto; border: 1px solid var(--line, #d7e0e8); border-radius: 8px; background: var(--surface, #f7f9fc); }
pre code { padding: 0; border-radius: 0; background: none; font-size: inherit; }
@media print {
  :root { --md-body: 11pt; --md-body-lh: 1.7; --md-h1: 22pt; --md-h2: 17pt; --md-h3: 14pt; --md-h4: 12pt; --md-h5: 11pt; --md-h6: 10.5pt; --md-table: 10.5pt; --md-aux: 10.5pt; --md-code: 10.5pt; }
}
/* luz-md-type:end */'''

FRAME = """:root { color-scheme: light; --canvas: #f7f7f5; --paper: #ffffff; --ink: #202124; --muted: #5f6368; --line: #dadce0; --tint: #e9f2f5; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--canvas); color: var(--ink); font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", system-ui, sans-serif; }
main { width: min(960px, calc(100% - 32px)); margin: 24px auto; padding: 48px; border-radius: 8px; background: var(--paper); }
nav { margin: 32px 0; font-size: var(--md-table); } nav ul { columns: 2; column-gap: 32px; } nav li { break-inside: avoid; }
a:focus-visible, h2:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
h2[id] { scroll-margin-top: 24px; }
.table-wrap { margin: 0 0 24px; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 10px 14px; border-bottom: 1px solid var(--line); vertical-align: middle; text-align: left; }
th:first-child, td:first-child { min-width: 7em; }
th { background: var(--tint); text-align: center; }
td.center { text-align: center; } td.right { text-align: right; }
@media (max-width: 768px) { main { width: auto; margin: 0; padding: 32px 16px; border-radius: 0; } nav ul { columns: 1; } }
@media print { body { background: #fff; } main { width: auto; margin: 0; padding: 0; } nav { display: none; } tr, img { break-inside: avoid; } h2 { break-after: avoid; } }"""


def esc(value) -> str:
    return html.escape(str(value), quote=False)


def content(value) -> str:
    if not isinstance(value, dict):
        return esc(value)
    if set(value) != {"text", "href"} or not isinstance(value["text"], str) or not isinstance(value["href"], str):
        raise ValueError("链接必须只有 text 与 href 字符串")
    url = value["href"]
    decoded = unquote(url)
    parts = urlsplit(url)
    safe_chars = bool(url) and not any(ord(c) < 32 or ord(c) == 127 for c in decoded) and "\\" not in decoded
    remote = parts.scheme in {"http", "https"} and bool(parts.hostname) and not parts.username and not parts.password
    local = not parts.scheme and not parts.netloc and not decoded.startswith('/') and '..' not in decoded.split('/')
    if not safe_chars or not (remote or local):
        raise ValueError("不安全或越出会话目录的参考链接")
    return f'<a href="{html.escape(url, quote=True)}" rel="noreferrer">{esc(value["text"])}</a>'


def render(spec: dict) -> str:
    title = str(spec.get("title") or "").strip()
    if not title:
        raise ValueError("spec 缺少 title")
    parts = [f"<h1>{esc(title)}</h1>"]
    sections = spec.get("sections", [])
    long_document = len(sections) > 8
    navigation = ('<nav aria-label="本页目录"><p>本页目录</p><ul>'
                  + ''.join(f'<li><a href="#section-{index}">{esc(sec["title"])}</a></li>'
                            for index, sec in enumerate(sections, 1)) + '</ul></nav>') if long_document else ''
    for index, sec in enumerate(sections, 1):
        anchor = f' id="section-{index}" tabindex="-1"' if long_document else ''
        body = [f"<h2{anchor}>{esc(sec['title'])}</h2>"]
        if sec.get("text"):
            body.append(f"<p>{content(sec['text'])}</p>")
        paragraphs = sec.get('paragraphs', [])
        if not isinstance(paragraphs, list):
            raise ValueError('paragraphs 必须是段落数组')
        body.extend(f'<p>{content(paragraph)}</p>' for paragraph in paragraphs)
        table = sec.get("table")
        if table:
            cols = table["columns"]
            align = list(table.get("align") or []) + ["left"] * len(cols)
            if any(value not in {'left', 'center', 'right'} for value in align):
                raise ValueError('表格 align 只能使用 left/center/right')
            for row in table["rows"]:
                if len(row) != len(cols):
                    raise ValueError(f"表“{table.get('caption', sec['title'])}”有一行列数与表头不一致: {row}")
            head = "".join(f'<th scope="col">{esc(c)}</th>' for c in cols)
            rows = "".join("<tr>" + "".join(f'<td class="{align[i]}">{content(v)}</td>' for i, v in enumerate(row)) + "</tr>" for row in table["rows"])
            caption = f"<caption>{esc(table['caption'])}</caption>" if table.get("caption") else ""
            body.append(f'<div class="table-wrap"><table>{caption}<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>')
        parts.append("<section>" + "".join(body) + "</section>")
        if index == 1 and navigation:
            parts.append(navigation)
    return ('<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{esc(title)}</title>\n<link rel="icon" href="{ICON}">\n<style>\n{FRAME}\n{MD_TYPE}\n</style>\n</head>\n<body>\n<main>\n'
            + "\n".join(parts) + "\n</main>\n</body>\n</html>\n")


def _load_gate(path: Path):
    spec = importlib.util.spec_from_file_location(f"_summary_{path.parent.parent.name.replace('-', '_')}_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"无法加载 Crawl 校验器: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require_summary_preflight(session: Path, stage: str | None = None) -> dict:
    """Gate only this CLI; upstream writers keep using the pure render API.

    The repository owns the caller identity. Linked sessions use project-stage
    evidence, including the owning skill of a Luz-Project stage.
    """
    session = Path(session).resolve()
    scripts = Path(__file__).resolve().parent
    caller = scripts.parent.name.lower()
    saved_path = sys.path[:]
    try:
        sys.path.insert(0, str(scripts))
        if caller == "luz-design":
            gate = _load_gate(scripts / "crawl_gate.py")
            _, context = gate._context(session, stage=stage)
            effective = (context["stage"] if context["project"] is not None
                         else stage or os.environ.get("LUZ_CRAWL_STAGE") or "summary")
            context = gate.require_session_preflight(session, stage=effective)
            if context["session"] != session:
                raise ValueError("汇总页目标必须是完整 Design 会话根目录")
            return {**context, "template_root": session, "stage": effective}
        crawl_root = Path(os.environ.get("LUZ_CRAWL_ROOT") or scripts.parents[1] / "Luz-Crawl")
        crawl = _load_gate(crawl_root / "scripts" / "crawl_preflight.py")
        if caller not in crawl.CALLERS:
            raise ValueError(f"未知汇总页所属技能: {caller}")
        state = crawl.state_root(session)
        if state is None and (session / "raw" / "project.json").is_file():
            state = session / "raw"
        linked_stage = None
        for relative in ("raw/99-delivery/MANIFEST.json", "raw/manifest.json", "raw/plan.json"):
            manifest = session / relative
            if not manifest.is_file():
                continue
            data = crawl.read(manifest)
            if not isinstance(data, dict):
                raise ValueError(f"会话记录必须是 JSON 对象: {manifest}")
            link = data.get("project")
            if link is None:
                continue
            reference = link if isinstance(link, str) else (link.get("state_root") or link.get("stateRoot")) if isinstance(link, dict) else None
            if not reference:
                raise ValueError(f"会话缺少有效 project.state_root: {manifest}")
            state = crawl.state_root(Path(reference))
            if state is None:
                raise ValueError(f"关联项目缺少 project.json: {reference}")
            linked_stage = link.get("stage") if isinstance(link, dict) else None
            break
        if state is None and os.environ.get("LUZ_PROJECT_ROOT"):
            state = crawl.state_root(Path(os.environ["LUZ_PROJECT_ROOT"]))
            if state is None:
                raise ValueError("LUZ_PROJECT_ROOT 没有对应项目状态根")
        evidence, owner = session, caller
        if state is not None:
            evidence = Path(state).resolve()
            project = crawl.read(evidence / "project.json")
            if stage and linked_stage and stage != linked_stage:
                raise ValueError("--stage 与会话关联的项目阶段不一致")
            legacy_stage = None
            if project.get("workflow") != "commercial-v1":
                legacy_stage = {"luz-system": "architecture", "luz-dev": "technical-plan"}.get(caller)
            stage = stage or linked_stage or legacy_stage or project.get("current_stage")
            if not stage:
                raise ValueError("项目汇总页需要会话中的阶段或 --stage")
            if project.get("workflow") == "commercial-v1":
                owner = crawl.stage_evidence_caller(evidence, caller, stage)
            if caller == "luz-project":
                owner = next((item.get("owner") for item in project.get("stages", []) if item.get("id") == stage), None)
                if owner not in crawl.CALLERS:
                    raise ValueError(f"项目阶段没有有效负责技能: {stage}")
        if state is None:
            stage = stage or os.environ.get("LUZ_CRAWL_STAGE") or "summary"
        if caller in {"luz-system", "luz-dev", "luz-ops", "luz-writing"}:
            filename = "08-crawl_gate.py" if caller == "luz-writing" else "crawl_gate.py"
            errors = _load_gate(scripts / filename).crawl_errors(evidence, stage, caller=owner, state_root=state)
        elif caller == "luz-project" and state is not None:
            errors = _load_gate(scripts / "project_crawl_gate.py").crawl_errors(evidence, stage, caller=owner)
        else:
            errors = crawl.validate_preflight(evidence, owner, stage)
        if errors:
            raise ValueError("; ".join(errors))
        return {"session": session, "raw": session / "raw", "project": state and str(crawl.read(Path(state) / "project.json").get("deliver_root") or "") or None,
                "evidence_root": evidence, "template_root": session, "caller": caller, "stage": stage}
    finally:
        sys.path[:] = saved_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("session", help="会话目录，如 E:/Skill输出/<技能>/NNN-主题")
    ap.add_argument("--check", action="store_true", help="写完后检查会话目录布局")
    ap.add_argument("--project-linked", action="store_true")
    ap.add_argument("--stage", help="项目阶段；优先使用会话已关联的阶段，不能以此覆盖它")
    args = ap.parse_args(argv)
    session = Path(args.session).resolve()
    try:
        context = require_summary_preflight(session, args.stage)
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        target = session / f"{session.name}.html"
        design_scripts = Path(__file__).resolve().parents[1].parent / "Luz-Design" / "scripts"
        library = _load_gate(design_scripts / "template_library.py")
        template_root = Path(context.get("template_root") or session)
        template_stage = str(context["stage"])
        library.require_selected(template_root, context["caller"], template_stage, target, "reading-html")
        document = render(spec)
        target.write_text(document, encoding="utf-8")
        library.record_output(template_root, context["caller"], template_stage, target, "reading-html",
                              generator="Luz-Design/scripts/make_summary.py")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"ERROR 汇总页前置检查: {exc}", file=sys.stderr)
        return 1
    print(target)
    if args.check:
        import check_output_layout
        return check_output_layout.main(["session", str(session)] + (["--project-linked"] if args.project_linked else []))
    return 0


if __name__ == "__main__":
    sys.exit(main())

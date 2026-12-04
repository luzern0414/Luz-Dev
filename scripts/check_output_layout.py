"""检查 Luz 技能的输出目录是否符合统一规范（七个技能共用，母本在 Luz-Design，其余仓库放同样的副本）。

  py -X utf8 check_output_layout.py session <会话目录> [--project-linked]
  py -X utf8 check_output_layout.py project <项目目录>

session：独立会话用 NNN-主题，Luz-Project 项目会话沿用项目目录名。根目录保留 raw\\ 和同名汇总页。
         没有项目目录的任务，成品文件（PDF、XLSX 等）可放在根目录；--project-linked 表示成品在项目目录，根目录不得再放。
project：项目根目录名称由用户或仓库决定。docs 按阶段资料和工程记录检查。Luz Project 可传入项目已登记的工程调研索引。
退出码：0 通过（可有提示），1 有错误。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from pathlib import Path

SESSION_NAME = re.compile(r"^\d{3}-[^\\/:*?\"<>|]+$")
LEGACY_NAME = re.compile(r"^\d{2,3}[-_][^\\/:*?\"<>|]+$")
DELIVERABLE_EXT = {".pdf", ".xlsx", ".xls", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".md", ".zip", ".csv"}
SESSION_PROCESS_FILES = {"BRIEF.md", "MANIFEST.json", "APPROVALS.json", "spec.json"}

DOC_DIRS = {"01-需求对接": {".pdf", ".xlsx"}, "02-产品开发": {".html"}, "03-验收交付": {".pdf", ".xlsx"}}
STANDARD_DOC_LAYOUT = "standard-v1"
FIXED_DOCUMENT_NUMBERING = "fixed-v1"
LEGACY_COMMERCIAL_DOC_DIRS = {"01-原始资料": None, "02-对接资料": {".pdf", ".xlsx"}, "03-开发资料": {".html"}}
COMMERCIAL_DOC_DIRS = {
    "01-原始文件": None,
    "02-对接资料": {".pdf", ".docx", ".xlsx", ".pptx"},
    "03-开发文档": {".html", ".md", ".pdf", ".docx", ".xlsx"},
}
STANDARD_COMMERCIAL_NAMES = {"01-原始文件", "03-开发文档"}
LEGACY_COMMERCIAL_NAMES = {"01-原始资料", "03-开发资料"}
DOC_FILE = re.compile(r"^\d{2}-.+")
SEQUENCE_PREFIX = re.compile(r"^(\d{1,3})[-‐‑–—－_.．、\s]+(.+)$")
FIXED_DOCUMENT_NUMBERS = {
    "02-对接资料": {
        "需求说明": "01", "系统方案": "02", "架构图": "03", "功能需求清单": "04",
        "业务规则确认表": "05", "项目实施计划表": "06", "项目报价表": "07", "合作协议书": "08",
        "需求变更确认表": "09", "使用指南": "10", "项目验收清单": "11", "产品介绍": "12",
    },
    "03-开发文档": {
        "功能说明": "01", "技术方案": "02", "前端开发说明": "03", "后端开发说明": "04",
        "交互原型": "05", "测试方案": "06", "上线方案": "07", "运维手册": "08",
    },
}
PROJECT_FORBIDDEN_DIRS = {"raw", "reviews", "uploads", "client-docs", "00-crawl", "00-rules", "99-delivery", "backup", "backups", "_backup", "tmp", "temp"}
PROJECT_FORBIDDEN_FILES = {"project.json", "MANIFEST.json", "APPROVALS.json", "README.html", "BRIEF.md"}
PROJECT_STATE_DIRS = {("data", "client"), ("data", "stages"), ("data", "ops"), ("data", "acceptance"), ("config", "paths.json"), ("config", "documents.json"), ("config", "keys.example.json")}
PROJECT_FORBIDDEN_SUFFIX = (".tmp", ".bak", ".orig", ".pyc")
IMPLEMENTATION_RESEARCH_NOTE = Path("docs/research.md")


def _is_project_session(folder: Path) -> bool:
    try:
        manifest = json.loads((folder / "raw/project.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(manifest, dict) or not manifest.get("project_id"):
        return False
    deliver = manifest.get("deliver_root")
    return isinstance(deliver, str) and Path(deliver).is_absolute() and Path(deliver).name == folder.name


def check_session(folder: Path, project_linked: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    name = folder.name
    if not folder.is_dir():
        return [f"不是目录: {folder}"], notes
    if not SESSION_NAME.match(name) and not _is_project_session(folder):
        (notes if LEGACY_NAME.match(name) else errors).append(
            f"会话目录名应为“三位序号-主题”（如 001-需求说明书），当前是 {name}" + ("（旧格式，保留但新建会话不要用）" if LEGACY_NAME.match(name) else ""))
    summary = folder / f"{name}.html"
    if not (folder / "raw").is_dir():
        errors.append("缺少 raw\\（源文件与过程文件）")
    if not summary.is_file():
        errors.append(f"缺少与目录同名的汇总页 {name}.html（成品本身是 HTML 时它就是汇总页）")
    for item in sorted(folder.iterdir()):
        if item.name in {"raw", summary.name}:
            continue
        if item.is_dir():
            errors.append(f"根目录只能有 raw\\ 和汇总页，多出目录 {item.name}\\（过程文件放进 raw\\）")
        elif item.name in SESSION_PROCESS_FILES:
            errors.append(f"{item.name} 是过程文件，放进 raw 目录")
        elif project_linked:
            errors.append(f"成品已写入项目目录，根目录不要再放 {item.name}")
        elif item.suffix.lower() not in DELIVERABLE_EXT:
            errors.append(f"根目录多出 {item.name}（成品以外的文件放进 raw\\）")
    if summary.is_file():
        text = summary.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"<html[^>]*lang=[\"']zh-CN[\"']", text, re.I):
            notes.append("汇总页缺少 lang=\"zh-CN\"")
        first_h = re.search(r"<h([1-6])\b", text, re.I)
        if not first_h or first_h.group(1) != "1":
            errors.append("汇总页第一个标题应是主标题 h1")
        if len(re.findall(r"<h1\b", text, re.I)) > 1:
            notes.append("汇总页有多个 h1，主标题只写一个")
        if re.search(r"(?i)user-scalable\s*=\s*no|maximum-scale\s*=\s*1(\.0)?\b", text):
            errors.append("汇总页不得禁用缩放")
    return errors, notes


def is_local_research_note(note: Path) -> bool:
    try:
        docs = note.parent.parent.resolve(strict=True) / "docs"
        return (stat.S_ISREG(note.lstat().st_mode) and note.parent.resolve(strict=True) == docs)
    except (OSError, RuntimeError):
        return False


RECORDS_DIR = "docs/04-工程记录"
RECORD_GROUPS = ("开发", "测试", "发布", "运维", "变更")
MARKDOWN_EXT = {".md", ".markdown", ".mdx"}
LOG_EXT = {".log", ".jsonl", ".ndjson"}
RECORD_EXT = MARKDOWN_EXT | LOG_EXT | {".json", ".txt"}
WORKFLOW_TERMS = re.compile(
    r'(?i)\b(?:luz[-_\s]+(?:design|project|system|dev|ops|writing|crawl|frontend|component-ui|generated-assets|ui-requirements)'
    r'|skill\.md|skill[_-](?:name|id|version|used)|(?:invoked|used)\s+skills?)\b'
    r'|"skill"\s*:|Skill输出|技能调用|使用的技能|调用技能|前置检索回执'
)
IGNORED_TREES = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", "vendor",
                 "dist", "build", ".cache"}
CONTROL_DOCS = {"agents.md", "skill.md"}
GIT_PATHS = {".git", ".github", ".gitlab", ".gitignore", ".gitattributes", ".gitmodules", ".gitlab-ci.yml"}


def is_readme(name: str) -> bool:
    return name.partition(".")[0].casefold() == "readme"


def record_problem(name: str, payload: bytes) -> str | None:
    try:
        text = payload.decode("utf-8-sig")
        suffix = Path(name).suffix.lower()
        if suffix == ".json":
            text = json.dumps(json.loads(text), ensure_ascii=False)
        elif suffix in {".jsonl", ".ndjson"}:
            text = "\n".join(json.dumps(json.loads(line), ensure_ascii=False)
                             for line in text.splitlines() if line.strip())
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "记录须为可读的 UTF-8，结构化数据须符合文件格式"
    if WORKFLOW_TERMS.search(text):
        return "含有内部运行元数据。请改写为项目步骤、结果与证据"
    return None


def check_project_records(folder: Path) -> list[str]:
    errors = []
    for base, dirs, files in os.walk(folder, followlinks=False):
        current = Path(base)
        dirs[:] = sorted(d for d in dirs if d.casefold() not in IGNORED_TREES | GIT_PATHS and
                         not (current == folder and d.casefold() in {"raw", "docs"}) and
                         not (current / d).is_symlink() and
                         (current / d).resolve().is_relative_to(folder) and
                         not (current / d / "pyvenv.cfg").is_file())
        for path in (current / name for name in sorted(files)):
            suffix = path.suffix.lower()
            if suffix not in MARKDOWN_EXT | LOG_EXT:
                continue
            if is_readme(path.name) or (current == folder and path.name.casefold() in CONTROL_DOCS):
                continue
            relative = path.relative_to(folder)
            parts = relative.parts
            if suffix in MARKDOWN_EXT and parts[:2] == ("config", "prompts"):
                continue
            if suffix in LOG_EXT and parts[0] == "data" and len(parts) in {3, 4} and parts[-2] == "logs":
                continue
            if suffix in LOG_EXT and parts[0] == "log":
                continue
            errors.append(f"{relative.as_posix()} 应归入 docs/04-工程记录 的对应目录")
    records = folder / RECORDS_DIR
    if not records.exists():
        return errors
    if not records.is_dir() or records.resolve() != records:
        return errors + [f"{RECORDS_DIR} 须位于项目内"]
    for group in sorted(records.iterdir()):
        if group.name.casefold() in GIT_PATHS or (group.is_file() and is_readme(group.name)):
            continue
        if not group.is_dir() or group.name not in RECORD_GROUPS or group.resolve() != group:
            errors.append(f"{group.relative_to(folder).as_posix()} 应使用分类：{'、'.join(RECORD_GROUPS)}")
            continue
        for path in sorted(group.rglob("*")):
            if is_readme(path.name) or any(part.casefold() in GIT_PATHS for part in path.relative_to(group).parts):
                continue
            if path.is_symlink() or not path.resolve().is_relative_to(group):
                errors.append(f"{path.relative_to(folder).as_posix()} 须位于对应记录目录内")
                continue
            if path.is_file() and path.suffix.lower() in RECORD_EXT:
                if problem := record_problem(path.name, path.read_bytes()):
                    errors.append(f"{path.relative_to(folder).as_posix()}：{problem}")
    return errors


def fixed_document_stem(area: str, title: str) -> str:
    """Return the registered filename stem, or the unnumbered title for a custom document."""
    for template_title, number in FIXED_DOCUMENT_NUMBERS.get(area, {}).items():
        if title == template_title or (title.startswith(template_title) and title[len(template_title)] in "-_ （("):
            return f"{number}-{title}"
    return title


def document_name_problem(area: str, stem: str) -> str | None:
    if area not in FIXED_DOCUMENT_NUMBERS:
        return None
    match = SEQUENCE_PREFIX.fullmatch(stem)
    title = match[2] if match else stem
    expected = fixed_document_stem(area, title)
    if expected == stem:
        return None
    if expected != title:
        return f"模板《{title}》固定文件名为 {expected}，未采用的模板序号留空"
    return "非模板文件直接使用文件名，模板序号不得挪用"


def check_project(folder: Path, *, commercial: bool | None = None, standard_docs: bool | None = None,
                  fixed_numbering: bool | None = None, keep_research_note: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    if not folder.is_dir():
        return [f"不是目录: {folder}"], notes
    for item in sorted(folder.iterdir()):
        if item.name in PROJECT_FORBIDDEN_DIRS and item.is_dir():
            errors.append(f"内部过程目录放在工作区，项目记录归入 docs：{item.name}\\")
        elif item.name in PROJECT_FORBIDDEN_FILES and item.is_file():
            errors.append(f"内部状态文件放在工作区，项目台账归入 docs：{item.name}")
        elif item.is_file() and item.suffix.lower() in PROJECT_FORBIDDEN_SUFFIX:
            errors.append(f"临时或备份文件不入项目：{item.name}")
    for parent, child in PROJECT_STATE_DIRS:
        if (folder / parent / child).exists():
            errors.append(f"工具状态不放项目目录，请移到会话的 raw\\：{parent}\\{child}")
    folder = folder.resolve()
    errors.extend(check_project_records(folder))
    docs = folder / "docs"
    if docs.is_dir():
        doc_names = {item.name for item in docs.iterdir() if item.is_dir()}
        if commercial is None:
            commercial = bool(doc_names & (COMMERCIAL_DOC_DIRS.keys() | LEGACY_COMMERCIAL_DOC_DIRS.keys()))
        if standard_docs is None:
            standard_docs = bool(doc_names & STANDARD_COMMERCIAL_NAMES or not doc_names & LEGACY_COMMERCIAL_NAMES)
        if fixed_numbering is None:
            fixed_numbering = commercial and standard_docs
        folders = (COMMERCIAL_DOC_DIRS if standard_docs else LEGACY_COMMERCIAL_DOC_DIRS) if commercial else DOC_DIRS
        for item in sorted(docs.iterdir()):
            if item.name.casefold() in GIT_PATHS or (item.is_file() and is_readme(item.name)):
                continue
            if item.name == Path(RECORDS_DIR).name:
                if not item.is_dir() or item.resolve() != item:
                    errors.append(f"docs/{item.name} 须位于项目内")
                continue
            if (keep_research_note and item.name == IMPLEMENTATION_RESEARCH_NOTE.name
                    and is_local_research_note(item)):
                continue
            if item.is_file():
                errors.append(f"docs 的阶段交付和工程记录各用独立目录，多出文件 {item.name}")
            elif item.name not in folders:
                errors.append(f"docs 下使用 {'、'.join(folders)}及 04-工程记录，多出 {item.name}\\")
                continue
            else:
                allowed = folders[item.name]
                if allowed is None:  # Original material is retained with its source names, formats and directory structure.
                    continue
                for f in sorted(item.iterdir()):
                    if f.name.casefold() in GIT_PATHS or (f.is_file() and (is_readme(f.name) or f.name == ".gitkeep")):
                        continue
                    if f.is_dir():
                        errors.append(f"docs\\{item.name} 平铺，不建子目录：{f.name}\\")
                    elif f.suffix.lower() not in allowed:
                        errors.append(f"docs\\{item.name} 只放 {'、'.join(sorted(e[1:].upper() for e in allowed))}，多出 {f.name}")
                    elif fixed_numbering and item.name in FIXED_DOCUMENT_NUMBERS:
                        if problem := document_name_problem(item.name, f.stem):
                            errors.append(f"docs/{item.name}/{f.name}：{problem}")
                    elif not DOC_FILE.match(f.name):
                        errors.append(f"docs\\{item.name}\\{f.name} 应以两位序号开头，如 01-需求说明书{f.suffix}")
    else:
        notes.append("还没有 docs\\（项目还没有成果时正常）")
    return errors, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["session", "project"])
    ap.add_argument("folder")
    ap.add_argument("--project-linked", action="store_true", help="session：成品已写入项目目录，根目录不得再放成品")
    args = ap.parse_args(argv)
    folder = Path(args.folder)
    errors, notes = check_session(folder, args.project_linked) if args.kind == "session" else check_project(folder)
    for n in notes:
        print(f"  提示 {n}")
    for e in errors:
        print(f"  错误 {e}")
    print(("FAIL" if errors else "PASS") + f": {folder}（{len(errors)} 个错误，{len(notes)} 条提示）")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

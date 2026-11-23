r"""Register the Luz skills for every agent on this machine (junctions in D:\Codes\skills plus the routing block in
~/.claude/CLAUDE.md and ~/.codex/AGENTS.md), or check them.

python -X utf8 scripts/register_skills.py          # create missing junctions
python -X utf8 scripts/register_skills.py --check  # report only; exit 1 when one is missing
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SKILLS_HOME = Path(os.environ.get("LUZ_SKILLS_HOME", r"D:\Codes\skills"))
CODES = Path(r"D:\Codes")
LUZ_SKILLS = {
    "luz-project": "Luz-Project",
    "luz-system": "Luz-System",
    "luz-design": "Luz-Design",
    "luz-dev": "Luz-Dev",
    "luz-ops": "Luz-Ops",
    "luz-writing": "Luz-Writing",
    "luz-crawl": "Luz-Crawl",
}
AGENT_HOMES = (Path.home() / ".claude" / "skills", Path.home() / ".codex" / "skills")


# Global agent instructions: every agent on this machine learns which Luz skill to use and the invocation protocol.
INSTRUCTION_FILES = (Path.home() / ".claude" / "CLAUDE.md", Path.home() / ".codex" / "AGENTS.md")
BEGIN_MARK = "<!-- luz-skills:begin (managed by D:\\Codes\\Luz-Dev\\scripts\\register_skills.py; edit there) -->"
END_MARK = "<!-- luz-skills:end -->"
ROUTING_BLOCK = fr"""{BEGIN_MARK}
## Luz 技能：选对技能，按调用协议做

本机在 `D:\Codes\skills` 注册了七个 Luz 技能（luz-project、luz-system、luz-design、luz-dev、luz-ops、luz-writing、luz-crawl）。做下列工作时必须调用对应技能，并按它 SKILL.md 的“调用协议”逐步执行，不只套模板或只看命令示例。

| 工作 | 技能 | 第一步 |
|---|---|---|
| 完整项目目录、阶段路由、审批、开发矩阵与 HTML 汇总 | luz-project | `py -X utf8 D:\Codes\Luz-Project\scripts\project.py matrix`，显式 project context 后再 `project.py init` |
| 系统方案、功能清单、各端的主入口与业务流程、硬件选型 | luz-system | `py -X utf8 D:\Codes\Luz-System\scripts\context.py list` |
| App 与 Web 前端界面、海报，以及 Excel、Word、阅读网页、演示文稿、PDF 的排版 | luz-design | `py -X utf8 D:\Codes\Luz-Design\scripts\context.py list` |
| 后端、接口、数据库、智能体服务、部署实现、资质与协议机制 | luz-dev | `python -X utf8 D:\Codes\Luz-Dev\scripts\context.py list` |
| 验收测试、发布门禁、监控、备份、回滚与交付移交 | luz-ops | `python -X utf8 D:\Codes\Luz-Ops\scripts\ops.py check <项目> delivery` |
| 文章、文案、协议正文 | luz-writing | `py -X utf8 D:\Codes\Luz-Writing\scripts\06-context.py list` |
| 网页检索、采集、下载 | luz-crawl | `node D:\Codes\Luz-Crawl\scripts\luz-crawl.mjs doctor`，再 `begin "主题" --out E:\Skill输出\Luz-Crawl --new`、`experience --query`，之后每条命令带 `--out <任务目录>` |

只有显式调用 `luz-project` 或提供 `LUZ_PROJECT_ROOT` / project context 时，才启用项目矩阵。新商业项目由 System 调 Crawl 研究成熟系统，需求说明与系统方案同批确认。System 主持第二批，Dev 在共同阶段核对官方技术文档、实现、组件和降级恢复，Design 一起编制四份开发说明。确认 HTML 原型后生成四份基线资料，再开发、验收、授权发布、运行与最终验收。现有项目按原矩阵继续。单独调用其余技能时保持各自的会话、审批与检查，luz-ops 可独立检查已有项目。

每次调用都要：
1. 按技能入口先读规则卡或本阶段手册。规则卡可一次选多个任务类型，当前用户指令优先于历史偏好。
2. 按原始请求选择依据。需要阶段记录时用 `crawl_preflight.py run --caller <技能>`。新商业项目的范围与系统技术设计执行真实检索，新技术决定由 Dev 搜索目标版本原文。可本地核实的其他阶段使用 `--research local --reason <实际依据>` 后 check。搜索、指定网址、深入调研、篇数及归档按 `D:\Codes\Luz-Crawl\references\evidence-policy.md` 与同目录的 preflight.md 执行。Ops 验收浏览器界面时使用内置浏览器实点、录入并留存前后证据。
3. 用真实模板：正式文档与界面先 `python -X utf8 D:\Codes\Luz-Design\scripts\template_library.py list` 再 `select` 绑定准确产出，由对应的生成器写入，交付前核对最终哈希。新界面默认按 `D:\Codes\Luz-Design\docs\workflow\component-reuse.md` 复用成熟组件；内容依据、正文引用与成品检查按 `D:\Codes\Luz-Design\docs\workflow\document-evidence.md`。
4. 独立产出写到 `E:\Skill输出\<技能>\NNN-主题\`，`raw\` 存制作源稿与过程记录，汇总页 `NNN-主题.html` 与 `raw` 同级。项目目录存产品实现和正式交付物。README 和 Git 管理文件沿用原位置，开发、测试、发布、运维和变更记录放进项目 docs 的对应子目录。项目交付的 JSON 与日志只记录项目内容。制作源稿与审批、检索回执保存在状态根。任务产出不写进技能目录。Luz-Crawl 每项联网需求用 `begin --new`，同一需求各阶段复用任务目录。
5. 结束前沉淀经验：用技能的 `note` 命令写入或确认用户新说的偏好、规则纠正、有效或失败的做法、调研来源与范围，会话的 BRIEF 写明“采用的规则”和“本次沉淀”。只属于一个项目的要求加 `--scope project`，已写进规范页的加 `--codified`。

全流程、职责和共同硬规则见 `D:\Codes\Luz-Project\references\skill-architecture.md`；UX、DX、AX（Agent Experience）的具体指标用 `python -X utf8 D:\Codes\Luz-Project\scripts\quality_rules.py list --owner <技能> --stage <阶段>` 选取。检查通过只说明被检查的结构没坏，相关性、语义和真实结果由执行者复核。
{END_MARK}"""


def instruction_status() -> list[tuple[Path, bool]]:
    rows = []
    for file in INSTRUCTION_FILES:
        text = file.read_text(encoding="utf-8") if file.is_file() else ""
        current = text.count(BEGIN_MARK) == text.count(END_MARK) == 1 and ROUTING_BLOCK in text
        rows.append((file, current))
    return rows


def write_instructions() -> None:
    for file in INSTRUCTION_FILES:
        if not file.parent.is_dir():
            continue
        text = file.read_text(encoding="utf-8") if file.is_file() else ""
        if BEGIN_MARK in text and END_MARK in text:
            head, rest = text.split(BEGIN_MARK, 1)
            tail = rest.split(END_MARK, 1)[1]
            text = head + ROUTING_BLOCK + tail
        else:
            text = (text.rstrip() + "\n\n" if text.strip() else "") + ROUTING_BLOCK + "\n"
        file.write_text(text, encoding="utf-8")


def status() -> list[tuple[str, Path, bool]]:
    rows = []
    for name, folder in LUZ_SKILLS.items():
        target = CODES / folder
        entry = SKILLS_HOME / name
        try:
            valid = (target / "SKILL.md").is_file() and entry.resolve(strict=True) == target.resolve(strict=True)
        except (OSError, RuntimeError):
            valid = False
        rows.append((name, target, valid))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    missing = 0
    for name, target, ok in status():
        if not ok and not args.check:
            if not (target / "SKILL.md").is_file():
                print(f"{name}: 找不到 {target / 'SKILL.md'}")
                missing += 1
                continue
            link = SKILLS_HOME / name
            if link.exists() or link.is_symlink():
                print(f"{name}: {link} 已存在但不是有效的技能目录，未覆盖")
                missing += 1
                continue
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
            ok = True
        missing += not ok
        print(f"{name}: {'已注册' if ok else '未注册'} → {target}")
    for home in AGENT_HOMES:
        if home.exists() and home.resolve() != SKILLS_HOME.resolve():
            print(f"注意：{home} 指向 {home.resolve()}，不是 {SKILLS_HOME}；该处的智能体看不到这些技能")
    if not args.check:
        write_instructions()
    for file, current in instruction_status():
        print(f"全局指令 {file}: {'已写入 Luz 技能路由与调用协议' if current else '缺少或过期（运行本脚本写入）'}")
        missing += not current
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

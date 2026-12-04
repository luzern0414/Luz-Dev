#!/usr/bin/env python3
"""Build the versioned project engineering tables from their shared reading source."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import make_summary

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "references" / "project-engineering.json"
REFERENCE = ROOT / "references" / "project-engineering.html"
STAGE = "engineering-standards"
GENERATOR = "Luz-Dev/scripts/build_project_engineering.py"

TABLE_STYLE = """
.engineering-table { table-layout: fixed; overflow-wrap: anywhere; }
.engineering-table col:first-child { width: 18%; }
.engineering-table col:nth-child(2) { width: 47%; }
.engineering-table tbody th { background: transparent; font-weight: 600; text-align: left; }
.engineering-table th, .engineering-table td { min-width: 0; vertical-align: top; }
.engineering-table tbody tr:nth-child(even) { background: #f7f8f8; }
.engineering-table .cell-label { display: none; }
section > p:has(> a:only-child) { display: inline-block; margin: 0 1em .6em 0; }
@media screen and (max-width: 620px) {
  .engineering-table, .engineering-table tbody, .engineering-table tr { display: block; }
  .engineering-table caption { display: block; }
  .engineering-table colgroup { display: none; }
  .engineering-table thead {
    position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
    overflow: hidden; clip-path: inset(50%); white-space: nowrap;
  }
  .engineering-table tbody tr { padding: 6px 12px; border: 1px solid var(--line); margin-block: 10px; }
  .engineering-table tbody th, .engineering-table td { display: block; padding: 6px 0; border: 0; }
  .engineering-table tbody th { padding-block-end: 8px; border-block-end: 1px solid var(--line); }
  .engineering-table .cell-label { display: block; font-weight: 600; }
}
"""


def render_table(table: dict) -> str:
    header = "".join(f'<th scope="col" role="columnheader">{make_summary.esc(column)}</th>'
                     for column in table["columns"])
    rows = []
    for name, requirement, evidence in table["rows"]:
        cells = "".join(
            f'<td role="cell"><span class="cell-label" aria-hidden="true">{make_summary.esc(label)}</span>'
            f'{make_summary.content(value)}</td>'
            for label, value in zip(table["columns"][1:], (requirement, evidence))
        )
        rows.append(f'<tr role="row"><th scope="row" role="rowheader">{make_summary.content(name)}</th>{cells}</tr>')
    caption = make_summary.esc(table["caption"])
    return (
        f'<div class="table-wrap"><table class="engineering-table" role="table">'
        f'<caption>{caption}</caption><colgroup><col><col><col></colgroup>'
        f'<thead role="rowgroup"><tr role="row">{header}</tr></thead>'
        f'<tbody role="rowgroup">{"".join(rows)}</tbody></table></div>'
    )


def render(spec: dict) -> str:
    sections = []
    tables = []
    for section in spec["sections"]:
        table = section["table"]
        if len(table["columns"]) != 3:
            raise ValueError(f"{section['title']} 必须包含环节、开发要求与验收证据三列")
        tables.append(render_table(table))
        sections.append({key: value for key, value in section.items() if key != "table"})
    document = make_summary.render({**spec, "sections": sections})
    fragments = document.split("</section>")
    if len(fragments) != len(tables) + 1:
        raise ValueError("阅读模板章节结构有变化，请复核规范表生成位置")
    for index, table in enumerate(tables):
        fragments[index] = fragments[index].replace("</h2>", "</h2>" + table, 1)
    return "</section>".join(fragments).replace("</style>", TABLE_STYLE + "\n</style>", 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, help="已绑定本阶段调研与阅读页模板的会话")
    parser.add_argument("--check", action="store_true", help="检查输出是否与当前规范及模板一致")
    args = parser.parse_args()
    session = args.session.resolve() if args.session else None
    output = session / f"{session.name}.html" if session else REFERENCE
    try:
        content = render(json.loads(DATA.read_text(encoding="utf-8")))
        if args.check:
            if output.read_text(encoding="utf-8") != content:
                raise ValueError("规范表生成物与当前规范源不一致")
        else:
            if session:
                from design_gate import gate, record

                context = gate(output, stage=STAGE, template="reading-html", session=session)
            output.write_text(content, encoding="utf-8", newline="\n")
            if session:
                record(context, output, generator=GENERATOR)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"ERROR {error}\n")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

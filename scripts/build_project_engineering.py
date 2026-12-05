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
STAGE = "frontend-interaction-contracts"
GENERATOR = "Luz-Dev/scripts/build_project_engineering.py"

TABLE_STYLE = """
.engineering-table { table-layout: fixed; overflow-wrap: anywhere; }
.engineering-table col:first-child { width: 18%; }
.engineering-table col:nth-child(2) { width: 47%; }
.engineering-table.columns-4 col:nth-child(1) { width: 17%; }
.engineering-table.columns-4 col:nth-child(2) { width: 21%; }
.engineering-table.columns-4 col:nth-child(3) { width: 36%; }

.engineering-table tbody th { background: transparent; font-weight: 600; text-align: left; }
.engineering-table th, .engineering-table td { min-width: 0; vertical-align: top; padding-inline: 16px; }
.engineering-table tbody tr:nth-child(even) { background: #f7f8f8; }
.engineering-table .cell-label { display: none; }
.engineering-table .table-label { position: absolute; width: 1px; height: 1px; padding: 0; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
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


TAB_STYLE = """
.tab-list { display: flex; flex-wrap: wrap; gap: 8px; margin-block: 0 16px; }
.tab-list button {
  appearance: none; border: 1px solid #cad2fb; border-radius: 8px; background: #f6f7ff;
  color: #34468b; min-height: 44px; padding: 6px 14px; font: inherit; font-size: 1rem;
  font-weight: 600; white-space: normal; cursor: pointer;
}
.tab-list button[aria-selected="true"] { background: #4052bd; color: #fff; border-color: #4052bd; }
.tab-list button { position: relative; }
.tab-list button:focus-visible { outline: none; }
.tab-list button:focus-visible::before { content: ""; position: absolute; inset: 5px auto auto 7px; width: 5px; height: 5px; border-radius: 50%; border: 2px solid currentColor; }
.tab-list button[aria-selected="true"]::after {
  content: ""; display: block; width: 1.25em; margin: 2px auto 0; border-bottom: 2px solid currentColor;
}
.tab-list button::after { content: ""; display: block; height: 0; margin-top: 2px; border-bottom: 2px solid transparent; }
.topic-nav { margin-block: 20px 30px; }
.topic-nav ul { columns: 2; margin: 0; padding-inline-start: 1.5em; }
.topic-nav li { break-inside: avoid; }
main a[href] {
  color: #2a49a2; text-decoration-line: underline; text-decoration-thickness: .075em;
  text-underline-offset: .16em;
}
main a[href]:visited { color: #62418b; }
main a[href]:hover { color: #172e75; text-decoration-thickness: .13em; }
main a[href]:active { color: #482566; }
main a[href]:focus-visible { background: #e8edff; text-decoration-style: double; text-decoration-thickness: .12em; }
@media (max-width: 620px) {
  .tab-list button { flex: 1 1 auto; padding-inline: 10px; }
  .topic-nav ul { columns: 1; }
}
@media print {
  .tab-list, .topic-nav { display: none; }
  [role="tabpanel"][hidden] { display: block; content-visibility: visible; }
}
"""

TAB_SCRIPT = """
(() => {
  const navigationKeys = new Set(["ArrowLeft", "ArrowRight", "Home", "End"]);
  function activate(tab) {
    const list = tab.parentElement;
    for (const button of list.querySelectorAll('[role="tab"]')) {
      const selected = button === tab;
      const panel = document.getElementById(button.dataset.panel);
      button.setAttribute("aria-selected", String(selected));
      button.tabIndex = selected ? 0 : -1;
      if (selected) {
        panel.removeAttribute("hidden");
      } else {
        panel.setAttribute("hidden", "until-found");
      }
    }
  }

  for (const list of document.querySelectorAll('[role="tablist"]')) {
    const tabs = [...list.querySelectorAll('[role="tab"]')];
    list.addEventListener("click", (event) => {
      const tab = event.target.closest('[role="tab"]');
      if (tab) activate(tab);
    });
    list.addEventListener("keydown", (event) => {
      const index = tabs.indexOf(event.target);
      if (index < 0 || !navigationKeys.has(event.key)) return;
      event.preventDefault();
      let next = 0;
      if (event.key === "End") next = tabs.length - 1;
      if (event.key === "ArrowLeft") next = (index + tabs.length - 1) % tabs.length;
      if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
      tabs[next].focus();
    });
  }

  function reveal(element) {
    for (let panel = element.closest('[role="tabpanel"]'); panel;
         panel = panel.parentElement.closest('[role="tabpanel"]')) {
      activate(document.getElementById(panel.getAttribute("aria-labelledby")));
    }
  }
  function revealHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target) return;
    reveal(target);
    target.scrollIntoView();
  }
  document.addEventListener("beforematch", (event) => reveal(event.target));
  window.addEventListener("hashchange", revealHash);
  revealHash();
})();
"""


def render_table(table: dict, section_title: str) -> str:
    columns = table["columns"]
    if len(columns) not in {3, 4}:
        raise ValueError(f"{section_title} 必须包含三列或四列表格")
    header = "".join(f'<th scope="col" role="columnheader">{make_summary.esc(column)}</th>'
                     for column in columns)
    rows = []
    for row in table["rows"]:
        name, *values = row
        cells = "".join(
            f'<td role="cell"><span class="cell-label" aria-hidden="true">{make_summary.esc(label)}</span>'
            f'{make_summary.content(value)}</td>'
            for label, value in zip(columns[1:], values, strict=True)
        )
        rows.append(f'<tr role="row"><th scope="row" role="rowheader">{make_summary.content(name)}</th>{cells}</tr>')
    caption = make_summary.esc(table["caption"])
    caption_class = ' class="table-label"' if table["caption"] == section_title else ""
    colgroup = "<col>" * len(columns)
    classes = f"engineering-table columns-{len(columns)}"
    return (
        f'<div class="table-wrap"><table class="{classes}" role="table" data-pagination="none">'
        f'<caption{caption_class}>{caption}</caption><colgroup>{colgroup}</colgroup>'
        f'<thead role="rowgroup"><tr role="row">{header}</tr></thead>'
        f'<tbody role="rowgroup">{"".join(rows)}</tbody></table></div>'
    )


def render_sections(sections: list[dict]) -> str:
    links = []
    blocks = []
    for section in sections:
        anchor = make_summary.esc(section["id"])
        title = make_summary.esc(section["title"])
        table = section["table"]
        links.append(f'<li><a href="#{anchor}">{title}</a></li>')
        sources = "".join(f"<p>{make_summary.content(value)}</p>"
                          for value in section.get("paragraphs", []))
        blocks.append(f'<section><h2 id="{anchor}" tabindex="-1">{title}</h2>'
                      f'{render_table(table, section["title"])}{sources}</section>')
    navigation = ""
    if len(links) > 1:
        navigation = f'<nav class="topic-nav" aria-label="专题目录"><ul>{"".join(links)}</ul></nav>'
    return blocks[0] + navigation + "".join(blocks[1:])


def render_tabs(tabs: list[dict], label: str) -> str:
    buttons = []
    panels = []
    for index, tab in enumerate(tabs):
        name = make_summary.esc(tab["label"])
        key = make_summary.esc(tab["id"])
        selected = index == 0
        state = "true" if selected else "false"
        tabindex = "0" if selected else "-1"
        hidden = "" if selected else ' hidden="until-found"'
        buttons.append(f'<button role="tab" type="button" id="tab-{key}" data-panel="{key}" '
                       f'aria-selected="{state}" tabindex="{tabindex}">{name}</button>')
        body = (render_tabs(tab["tabs"], name) if "tabs" in tab
                else render_sections(tab["sections"]))
        panels.append(f'<div role="tabpanel" id="{key}" aria-labelledby="tab-{key}"{hidden}>{body}</div>')
    return (f'<div class="tab-list" role="tablist" aria-label="{make_summary.esc(label)}">'
            f'{"".join(buttons)}</div>{"".join(panels)}')


def render(spec: dict) -> str:
    page = make_summary.render({"title": spec["title"], "sections": []})
    # This tabbed reference uses the interface focus and heading rules.
    page = page.replace("font-weight: 700;", "font-weight: 600;")
    page = page.replace(
        "outline: 2px solid var(--ink); outline-offset: 2px;",
        "outline: none; background: #e9edff;",
    )
    tabs = render_tabs(spec["tabs"], "开发领域")
    fallback = ('<noscript><style>.tab-list{display:none}'
                '[role="tabpanel"][hidden]{display:block;content-visibility:visible}</style></noscript>')
    page = page.replace("</style>", TABLE_STYLE + TAB_STYLE + "\n</style>", 1)
    page = page.replace("</head>", fallback + "\n</head>", 1)
    return page.replace("</main>", tabs + "\n</main>\n<script>" + TAB_SCRIPT + "</script>", 1)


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

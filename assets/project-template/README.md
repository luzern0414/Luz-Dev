<!-- 模板只是骨架，不是规范：先运行 python -X utf8 scripts/context.py tech-plan 读完规则卡；与规则卡冲突时按规则卡写。 -->
# Project implementation template

Copy this directory's files into the session's `raw/` folder as working notes (the project's `docs/` takes only finished pages and PDFs, flat, named `NN-名称`). The project keeps `packages/contracts/design-bindings.json` from the approved Luz System session (and `HANDOFF.json` only when the session ships one), and only the applications and services it needs.

Use `IMPLEMENTATION.md` for architecture and decisions, `PLAN.md` for executable slices, and `QUALITY.md` for evidence. Keep secrets out of these files.

## 工程规范

每次使用模板前查阅 Luz-Dev 的[《前后端工程设计与实施规范》](../../references/project-engineering.html)。模板复制到会话后，从当前 Luz-Dev 安装目录打开 `references/project-engineering.html`。

在计划、实施和验收笔记中填写适用章节、做法及证据。技术方案用 `tech_plan.py rule` 登记 `references/project-engineering.html#<章节锚点>` 和本任务的实施、验收方式。

```powershell
python -X utf8 scripts/tech_plan.py rule NN --rule "references/project-engineering.html#frontend-overlay-choice" --how "只读详情支持点外部和 Esc 关闭，并验证关闭后焦点回原触发器"
```

纯后端任务可按实际范围选读接口、后台任务、分层和部署。工程规范按项目范围采用，已有技术栈与业务契约按批准内容执行。修订方案时复核受影响的章节并更新采用记录。

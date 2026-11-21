---
name: luz-dev
description: 用于实现或审阅 Luz 产品的后端、API、数据库、业务逻辑、智能体服务、前端集成、部署或上线合规，以及技术方案与诊断。实施前读取任务对应的 context.py 规则卡并完成阶段检索。System 负责功能需求，Design 负责 UI 来源与文档模板，Ops 负责验证证据。
---

# Luz-Dev

交付 Luz 产品的技术方案、后端、接口、数据、部署实现和协议同意机制。Luz-System 提供功能规则，Luz-Design 提供前端与版式交接，Luz-Writing 起草协议，Luz-Ops 复核证据，Luz-Project 管项目阶段，Luz-Crawl 负责外部依据。

## 调用协议

商业项目先取 `project.py context <项目> design --skill luz-dev`。第一次范围确认后，System 主持设计，Dev 负责技术方案、前后端契约与风险，同 Design 成套交四份开发说明。第三次原型确认并完成基线后，按 `implementation` 的输入实施，详见[商业项目](references/project-handoff.md#商业项目)。

按 [WORKFLOW.md](WORKFLOW.md) 和[技术方案步骤](references/technical-plan-lifecycle.md)执行。项目接入[技能协作](../Luz-Project/references/skill-architecture.md)，使用 `quality_rules.py list --owner luz-dev --stage <阶段>` 选取评估规则。

1. `python -X utf8 scripts/context.py list` 选卡。非项目的快速问题，可用 `context.py <类型>` 读卡后直接答。项目的实现、诊断与审阅，执行前必须建立技术方案。用 `scripts/create_tech_plan.py` 创建，一个任务一个目录，读 `raw/00-rules/` 中自动生成的卡。
2. 按[阶段依据](../Luz-Crawl/references/evidence-policy.md)和[调用方法](../Luz-Crawl/references/preflight.md)完成本阶段 `run`、`conclude`（联网时）和 `check`。正式方案的来源要求见[调研](references/research.md)。
3. 逐项确认基础与定制功能，用 `tech_plan.py feature`、`tech_plan.py standard` 或 `tech_plan.py spec` 登记。落实的规则用 `tech_plan.py rule` 记录。
4. `tech_plan.py submit` 并用 `check_document.py` 检查。独立方案由用户明确通过后用 `tech_plan.py approve` 登记，再以 `tech_plan.py design` 绑定已批准前端或登记纯后端原因。各批改动前过 `tech_plan.py gate`。范围变更先 `tech_plan.py revise`。缺功能设计交回 `$luz-system`，前端外观交回 `$luz-design`。
5. 实现、验证、交付按手册。用 `scripts/record_experience.py note` 写入或确认经验，`tech_plan.py sediment` 登记“本次沉淀”。交付前跑 `tech_plan.py check --stage delivery`。

## 硬边界

- 实现遵循已批准的功能、角色和状态。按[工程规则](references/engineering-rules.md)验证生产数据来源、交易结果、失败、重复、并发和权限。使用目标环境的实际证据登记完成。
- 保护密钥、用户资料和客户数据。外部事实以读过的可靠原文为准，缺依据标待确认。
- 正式 PDF 按[交付文件](references/document-standards.md)和[成品验收](../Luz-Design/references/document-evidence.md)生成。前端按[组件复用](../Luz-Design/references/component-reuse.md)和[界面分工](../Luz-Design/references/ui-ownership.md)交接。
- 规则卡、脚本与模块从 [references/index.md](references/index.md) 按需取用。

## 项目模式

商业项目在 `design` 参与联合设计，既有项目在 `technical-plan` 编制技术方案；两者的 `implementation` 阶段按 [Project 手册](../Luz-Project/references/runbook.md)和[交接合同](references/project-handoff.md)。方案在会话，审批与 `project.py gate` 由 Project 管，过程中的 `rules` 与 `specialist` 由本技能如实登记。

## 沉淀

按[经验库](experience/README.md)确认同键经验。项目经验用 `--scope project`，维护经验用 `--scope maintenance`，已写入规范的加 `--codified`。有来源的可复用事实进 `knowledge/`，成为工程规则的写入 `references/standards.json`。

前端实现沿用批准的组件及状态令牌，覆盖库默认外观。涉及实际产品界面时按[前端接入](references/design-integration.md)交 Ops 运行当前 Design 规则。

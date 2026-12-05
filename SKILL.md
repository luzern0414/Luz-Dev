---
name: luz-dev
description: 用于实现或审阅 Luz 产品的后端、API、数据库、业务逻辑、智能体服务、前端集成、部署或上线合规，以及技术方案与诊断。每次先读 context.py 规则卡及《前后端工程设计与实施规范》的适用章节。新增或实质变更的功能先用 Luz-Crawl 查官方文档、成熟实现与故障处理。System 负责功能需求，Design 负责 UI 来源与文档模板，Ops 负责验证证据。
---

# Luz-Dev

交付 Luz 产品的技术方案、后端、接口、数据、部署实现和协议同意机制。Luz-System 提供功能规则，Luz-Design 提供前端与版式交接，Luz-Writing 起草协议，Luz-Ops 复核证据，Luz-Project 管项目阶段，Luz-Crawl 负责外部依据。

## 调用协议

商业项目先取 `project.py context <项目> design --skill luz-dev`。第一次范围确认后，System 主持设计，Dev 负责技术方案、前后端契约与风险，同 Design 成套交四份开发说明。第三次原型确认并完成基线后，按 `implementation` 的输入实施，详见[商业项目](references/project-handoff.md#商业项目)。

按 [WORKFLOW.md](WORKFLOW.md) 和[技术方案步骤](references/technical-plan-lifecycle.md)执行。项目接入[技能协作](../Luz-Project/references/skill-architecture.md)，使用 `quality_rules.py list --owner luz-dev --stage <阶段>` 选取评估规则。

1. `python -X utf8 scripts/context.py list` 选卡。每次调用必须同时查阅[《前后端工程设计与实施规范》](references/project-engineering.html)的适用章节。非项目快速问题也先读卡和对应章节，再直接答复并说明依据。项目的实现、诊断与审阅，执行前必须建立技术方案。用 `scripts/create_tech_plan.py` 创建，一个任务一个目录，读 `raw/00-rules/` 中自动生成的卡。
2. 按[功能实现调研](references/research.md#1-什么时候必须调研)列出本阶段的技术问题。新增或改变业务逻辑、外部合同、依赖版本、数据保证与故障处理时，用 Luz-Crawl 真搜索，打开对应版本的官方原文及可用的成熟实现，核对失败与降级。只在定点恢复既定行为且当前代码、锁定合同和可复现测试能完整回答问题时，采用本地依据。商业 `design` 将技术问题加入 System 主持的同批记录；实施遇到新限制时另补当前阶段。按[阶段依据](../Luz-Crawl/references/evidence-policy.md)和[调用方法](../Luz-Crawl/references/preflight.md)完成 `run`、联网时 `conclude`、`check`。
3. 逐项确认基础与定制功能，用 `tech_plan.py feature`、`tech_plan.py standard` 或 `tech_plan.py spec` 登记。用 `tech_plan.py rule … --rule "references/project-engineering.html#<章节锚点>" --how "<本次做法和验收>"` 记录所用工程章节及落地做法。项目笔记使用 [Luz-Dev 工程模板](assets/project-template/README.md)。
4. `tech_plan.py submit` 并用 `check_document.py` 检查。独立方案由用户明确通过后用 `tech_plan.py approve` 登记，再以 `tech_plan.py design` 绑定已批准前端或登记纯后端原因。各批改动前过 `tech_plan.py gate`。范围变更先 `tech_plan.py revise`。缺功能设计交回 `$luz-system`，前端外观交回 `$luz-design`。
5. 实现、验证、交付按手册。用 `scripts/record_experience.py note` 写入或确认经验，`tech_plan.py sediment` 登记“本次沉淀”。交付前跑 `tech_plan.py check --stage delivery`。

## 硬边界

- 实现遵循已批准的功能、角色和状态。按[工程规则](references/engineering-rules.md)验证生产数据来源、交易结果、失败、重复、并发和权限。使用目标环境的实际证据登记完成。
- 保护密钥、用户资料和客户数据。外部事实以读过的可靠原文为准，缺依据标待确认。
- 正式 PDF 按[交付文件](references/document-standards.md)和[成品验收](../Luz-Design/docs/workflow/document-evidence.md)生成。前端按[组件复用](../Luz-Design/docs/workflow/component-reuse.md)和[界面分工](../Luz-Design/docs/workflow/ui-ownership.md)交接。
- 规则卡、脚本与模块从 [references/index.md](references/index.md) 按需取用。

[《技术开发规范》](references/handbooks/技术开发规范.pdf)汇总按功能调研、接口与库存事务、异常恢复、发布证据及仓储示例。

## 项目模式

商业项目在 `design` 参与联合设计，既有项目在 `technical-plan` 编制技术方案；两者的 `implementation` 阶段按 [Project 手册](../Luz-Project/references/runbook.md)和[交接合同](references/project-handoff.md)。方案在会话，审批与 `project.py gate` 由 Project 管，过程中的 `rules` 与 `specialist` 由本技能如实登记。

## 沉淀

按[经验库](experience/README.md)确认同键经验。项目经验用 `--scope project`，维护经验用 `--scope maintenance`，已写入规范的加 `--codified`。有来源的可复用事实进 `knowledge/`，成为工程规则的写入 `references/standards.json`。

前端实现沿用批准的组件及状态令牌，覆盖库默认外观。涉及实际产品界面时按[前端接入](references/design-integration.md)交 Ops 运行当前 Design 规则。

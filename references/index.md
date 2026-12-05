# Luz Dev 路由表

本技能唯一的路由表。先按 `SKILL.md` 调用协议读规则卡，再只打开任务需要的那几行。规则卡类型以 `python -X utf8 scripts/context.py list` 为准，定义在 `references/cards.json`。

## 任务路由

| 要做的事 | 规则卡 | 读什么、用什么 |
|---|---|---|
| 工程规则、平台默认项、项目结构、规范清单、方案页面、技能协作 | 每张卡都带工程规则 | `references/engineering-rules.md` |
| 技术方案：建方案、调研、提交、批准、门禁；会话目录 `Skill输出\Luz-Dev\NNN-主题\` | `tech-plan` | `references/technical-plan-lifecycle.md` + `scripts/tech_plan.py`；各阶段门禁 `WORKFLOW.md` |
| 用 Luz-Crawl 调研 | `tech-plan` | `references/research.md` + `references/research-sources.json`；知识库 `knowledge/README.md` |
| 项目模式：从 Luz-Project 状态根读客户数据（`features.json`、`intake.json`、变更台账），方案留在会话、代码进项目目录，向 Luz-Ops 交证据 | `project-handoff` | `references/project-handoff.md` |
| 给用户、商户和客户的文档：技术方案说明、协议、隐私政策、部署与运维说明，都是正式 PDF | `client-documents` | `references/document-standards.md` + `scripts/formal_doc.py` |
| 接口合同、错误格式（RFC 9457）、幂等、分页、版本与弃用；数据建模、隔离级别、在线迁移 | `api-data` | `references/api-design.md` |
| 后端、接口与数据 | `backend-module` | `backend/SPEC.md` → `backend/MODULES.md` → 选中的 `backend/NN-name/MODULE.md`；模块、接口与迁移的变更规则 `references/implementation-architecture.md`；接口索引 `backend/API.md` |
| 模块详细设计：页面输入、接口、结果页、数据写入、表与字段 | `backend-module` | `references/module-specs/README.md`（`scripts/module_specs.py`） |
| 业务逻辑模式：订单、库存与防超卖、价格、优惠券、储值、预约、售后、秒杀、定时任务、缓存、多门店、权限 | `backend-module` | `references/patterns/README.md` → 对应模块的模式；参考代码 `backend/07-inventory`、`08-order`、`10-after-sales`、`13-reservation`、`15-recharge`、`16-coupon`、`17-campaign` |
| 可复用的功能逻辑 | `backend-module` | 智能体读 `references/function-catalog.json`，人读 `references/function-catalog.html` |
| 支付、提交、异步流程的结果页 | `backend-module`、`frontend-integration` | `references/result-patterns.md`；功能目录模块 `result-flow` |
| 规范清单与功能基线 | `tech-plan` | 智能体读 `references/standards.json`，人读 `references/standards.html`；开发到运营清单 `references/dev-checklist.html` |
| 调用必读：前后端工程设计、运行发布、组件配置与验收 | 每个任务类型 | [前后端工程设计与实施规范](project-engineering.html) · [工程工作模板](../assets/project-template/README.md) |
| 微信支付、退款、对账 | `backend-module` | `backend/09-wechat-pay/MODULE.md`（规则 `PAY-*`、`RFD-*`；代码 `wechat_pay/apiv3.py`） |
| 前端接入 Luz System 设计 | `frontend-integration` | `references/design-integration.md` + `scripts/design_intake.py` |
| 小程序、后台、移动应用的实现 | `frontend-integration` | `references/miniprogram.md`、`references/admin.md`、`references/mobile-app.md` |
| 小程序模块到后端模块与接口的示例映射 | `frontend-integration` | `references/api-bindings.md`；项目自己的映射是 `packages/contracts/design-bindings.json` |
| 后端保存、后台维护的前端文字与展示设置 | `backend-module` | 模块规范 `content`（`references/module-specs/content.json`） |
| 统一配置、运行参数、日志与自动清理 | `config-logging`、`config-entry` | `references/config-logging.md`、`references/configuration-entry.md`；`scripts/config_bundle.py`、`scripts/log_cleanup.py`；模块规范 `config`；骨架 `luzback/config.py`、`luzback/logging.py` |
| 运维与上线 | `launch-compliance` | `references/operations.md` + `assets/deploy/` |
| 资质、备案、许可 | `launch-compliance` | `references/compliance.md` |
| 协议与同意记录 | `client-documents` | `references/legal-documents.md` + `assets/legal/` + `backend/27-legal` |
| 评审、排查、诊断已有系统；质量与发布 | `review-diagnose` | `references/quality.md` + `references/operations.md`（发布顺序、回滚） |
| 架构决定 | `backend-module` | `references/implementation-architecture.md` |
| 智能体服务：流水线、合同、上限、检查清单 | `agent-service`、`agent-runtime` | `references/agent-foundation.md` → `agent/README.md`（代码差距）→ `agent/backend/SPEC.md`；协议 `agent/shared/protocol.md` |
| 智能体平台：运行队列、并发、公平、模型限流 | `agent-queue` | `references/patterns/queue-concurrency.md` |
| 智能体平台：可配置计划、定时触发的身份与快照、misfire、夏令时 | `agent-scheduler` | `references/patterns/scheduler.md`；业务扫描任务 `references/patterns/jobs.md` |
| 智能体平台：风险预警、人在回路、回传载荷 | `agent-alerts` | `references/patterns/alerts-hitl.md` |
| 智能体平台：规则引擎、绩效与单据核算、规则配置工具 | `agent-rules` | `references/patterns/rules-engine.md` + 模块规范 `rules` + `agent/14-rules` |
| 智能体平台：可视工作流的 DSL、校验、执行器、版本 | `agent-workflow` | `references/patterns/workflow-engine.md` + `agent/13-workflow` |
| 智能体平台：多智能体协同后端 | `agent-multi` | `references/patterns/multi-agent.md` |
| 智能体平台：知识库后端、带权限的检索、命中测试、未命中回流 | `agent-knowledge` | `references/patterns/knowledge-base.md` + `agent/05-knowledge` |
| 这些后端规范实现的控制台合同 | 无 | Luz-System `references/platform-console-design.html`，只读；字段对口表在各模式文末 |
| 交接的接收与偏离 | 无 | `contracts/HANDOFF.md` |
| 实现证据 | 无 | `contracts/IMPLEMENTATION-RECORD.md` |
| 经验库：偏好、教训、事实与任务记录 | 无 | `experience/README.md`（`scripts/record_experience.py`） |

## 维护

| 要改的东西 | 做法 |
|---|---|
| 功能目录 | 改 `references/function-catalog.json`，再 `python -X utf8 scripts/build_function_catalog.py` |
| 规范清单 | 改 `references/standards.json`，再 `python -X utf8 scripts/build_standards.py` |
| 前后端工程设计与实施规范 | 改 `references/project-engineering.json`，运行 `python -X utf8 scripts/build_project_engineering.py`，以 `--check` 核对页面同步 |
| 开发到运营清单 | 改 `references/dev-checklist.json`，再 `python -X utf8 scripts/build_checklist.py` |
| 阅读页文字层级：桌面正文 18 px、手机 16 px、标题 1–6 级 | 生成器和包校验都用 `$LUZ_DESIGN_ROOT/templates/documents/reading/dev/` 下的正式模板、`shared/luz-reading.css` 与令牌快照。Design 用 `scripts/sync_md_type.py` 更新样式中的文字层级。样式变了之后重建 `build_standards.py`、`build_function_catalog.py`、`build_checklist.py` 与 `knowledge.py build`。规则见 Luz-Design `references/file-design.html`“网页文件 › 排版参数” |

## 配套的 Design 包

Design 包按 `--design-root`、`LUZ_DESIGN_ROOT`、默认 `../Luz-Design` 的顺序解析。Luz Design 各版之间会调整内部结构，Luz Dev 只依赖这几项稳定入口：

| 需要 | 位置 |
|---|---|
| 技能本身：视觉标准与页面排版 | `$LUZ_DESIGN_ROOT/SKILL.md` |
| 生成页面的主题令牌 | Design 包里的 `references/themes.json`，旧布局自动查找 |
| 要实现的已批准设计 | `E:\Skill输出\Luz-System` 下的 Luz System 会话目录：`NNN-项目/raw/99-delivery/MANIFEST.json` 与 `APPROVALS.json`；`99-delivery/` 在根目录的早期会话也能读 |
| 怎么接入一个会话 | `references/design-integration.md` + `scripts/design_intake.py` |

Luz-Crawl 按 `--crawl-root`、`LUZ_CRAWL_ROOT`、`../Luz-Crawl` 的顺序解析。

```powershell
python -X utf8 scripts/validate_skill_package.py --design-root "D:\Codes\Luz-Design"
$env:LUZ_DESIGN_ROOT = "D:\Codes\Luz-Design"
python -X utf8 scripts/validate_skill_package.py
```

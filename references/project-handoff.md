# 项目模式交接：从 Luz-Project 接收，向 Luz-Ops 交出证据

仅当用户调用 luz-project、给出 `LUZ_PROJECT_ROOT` 或提供项目 context 时启用；否则沿用本技能的编号会话，不创建项目目录，也不读这些数据文件。项目模式用项目自己的 HTML 与 JSON、审批和哈希门禁。

项目分两处：**项目目录**（`project.json` 的 `deliver_root`，如 `D:\Codes\014-CustomerEntry`）只放成果，**状态根**（Luz-Project 会话的 `raw\`，`LUZ_PROJECT_ROOT` 指向它）放 `project.json`、台账、事实、配置和 Crawl 前置检索记录。没有 `deliver_root` 的旧项目，成果仍写在原项目根（它也是状态根）。本技能的会话 `NNN-主题\` 仍在 `skill输出\Luz-Dev\`，`raw\` 放规则卡、调研与过程文件。

## 1. 读什么

```powershell
py -X utf8 D:\Codes\Luz-Project\scripts\project.py context <项目> technical-plan --skill luz-dev
py -X utf8 D:\Codes\Luz-Project\scripts\project.py context <项目> implementation --skill luz-dev
```

返回前序阶段产物（绝对路径与哈希）、`blockers`、`client` 段。有 `blockers` 不是执行授权；前序审批、Crawl 前置检索任一缺失都先补，不绕过。`client` 段给出三份事实文件，都在状态根的 `data/` 下，只读：

| 文件 | 内容 | Dev 怎么用 |
|---|---|---|
| `client/features.json` | `modules[]`，`features[]`：`id`（FN-001…）、`module`、`name`、`surface`、`roles[]`、`tier`（基础 / 可选）、`summary`、`rules`、`hours`、`tags[]`、`depends_on[]`、`acceptance[]` | 技术方案的功能追溯表、接口与表、权限、测试；`rules` 里的数字和边界直接成为配置与回归样例 |
| `client/intake.json` | `answers`（待决定规则的客户答案、客户提供的资料）、`logic_edits`（客户把拟定逻辑改成了什么）、`feature_choices`（基础功能是否放弃、可选功能是否选用）、`deferred` | 以客户确认后的逻辑为准：`logic_edits` 覆盖 `features.json` 的 `rules`；选用的可选功能才实现，未选的保留扩展点不实现 |
| `changes.json` | 全局变更台账：状态（待确认 → 已确认 → 已实施 / 已驳回）、类型、关联功能、影响阶段 | 开工前读 `open_changes` 与 `recent_changes`，凭旧上下文不动手 |

项目模式没有 Luz-System 会话目录，前端与后端的设计来源是已批准的阶段事实：

| 阶段事实（状态根的 `data/stages/`） | 内容 | Dev 怎么用 |
|---|---|---|
| `architecture.json` 的 `backend.stack`、`backend.services` | 技术栈与版本及理由；每个服务的技术、模块、接口、实体、定时任务、对接、可靠性 | 技术方案的起点：沿用已批准的栈与服务划分；确需不同时写明理由，并回到 System 改架构，不在方案里悄悄换 |
| `architecture.json` 的 `frontend.pages`、`frontend.tabs`、`logic.modules` | 页面 ID、路由、动作、状态、数据；模块的触发、流程、状态、权限、异常、验收 | 接口意图、权限码、状态机与异常码的来源；页面与动作编号写进绑定表（`design_intake.py bind` 只用于 standalone 的 Luz-System 会话） |
| design 阶段的 UI 交接（令牌、图标、状态、断点、动作绑定） | 视觉与交互事实 | 前端按它实现；改变用户可见的流程、权限、层级先回 System（INT-003） |

## 2. 把客户确认的逻辑写进合同、配置和测试

1. **每个在范围内的功能一行追溯**：技术方案与实现报告都有“功能 → 页面或接口 → 数据表 → 配置项 → 测试”表；功能编号只出现在内部文件和测试名里，不写进给客户的文档。登记落点：`project.py link <项目> FN-001 --dev <路径>`，`project.py trace <项目>` 报缺口。
2. **规则类功能做成可配置的规则集**：数字、时段、阶梯、比例写进 `config/runtime/*.toml` 或规则表（版本、生效区间、灰度），每条规则附回归样例（输入 → 期望结果）；规则变更不改代码（`config-logging.md`、`patterns/rules-engine.md`）。
3. **客户提供的资料**（小程序 AppID、域名、首批名单、套餐、试点企业……）进入 `config/<env>.md` 的清单与导入模板，不写死在源码；密钥、证书、密码只记“已通过安全渠道发送 / 尚未发送”和存放位置，不进 `data/`、仓库、日志与截图（SECRET-001）。
4. **平台前置条件**（备案、类目资质、支付商户号绑定）写进技术方案“上线与合规”表，负责方通常是客户，启动时间放在开发第一周（`compliance.md`）。
5. **没有的功能不实现**：`feature_choices` 里放弃的基础功能、未选的可选功能；确需保留扩展点时只留接口位置，不写业务。

## 3. 变更台账怎么影响开发

| 台账状态 | 做法 |
|---|---|
| 待确认，涉及接口、数据、业务逻辑 | 阻断所列阶段的审批；不实现该变更，记入技术方案待决事项 |
| 已确认 | 更新 OpenAPI 与错误码、迁移（expand/contract）、配置与回归样例、测试；规则类变更同步规则集版本；再重新提交技术方案或实现报告 |
| 已实施 | 实现与测试完成后才由 Project 标记；Dev 不手改 `changes.json` 与 `features.json` |
| 阶段已被重开 | 重新读 `context`，以新的批准哈希为准；旧方案作废 |

## 4. 向 Luz-Ops 交出什么

Ops 读状态根 `data/acceptance/checklist.json` 的 `evidence_checks`，只认已登记的检查与证据文件（`ops.py record` 保存 SHA-256 并与 `src/test/config/infra` 当前内容绑定）。Dev 负责让证据存在、可复跑、可追到功能；`passed` 由 Ops 按证据登记，Dev 不替它标。随时可以跑 `py -X utf8 D:\Codes\Luz-Ops\scripts\ops.py checklist <项目>`，它列出每个验收项缺哪项检查或证据（`unmapped` 表示该功能没有任何测试覆盖，补测试或经客户同意豁免，不要把 `evidence_checks` 指向无关的检查）。

| 要交出 | 做法 | 对应 Ops 检查 |
|---|---|---|
| 接口契约 | `packages/contracts/openapi.yaml`（实现真的能生成或导出同一份）、错误码表、兼容与废弃策略（`api-design.md`）；测试环境可访问的 `/openapi.json` | `contract`、`api_contract`（Schemathesis） |
| 自动化测试结果 | `pytest --junitxml=test/reports/junit.xml`；每个测试用 `@pytest.mark.fn("FN-002")` 标出验证的功能（`backend/conftest.py` 的钩子把编号写进 JUnit properties，`backend/tests/test_fn_marker.py` 验证）；失败、重复、并发、越权、依赖故障各有用例 | `functional`、`integration`、`security` |
| 功能标签对应的专项证据 | 见下表 | 各专项检查 |
| 迁移 | 从空库与上一版本升级的日志、回滚或前向修复说明 | `migration`、`rollback` |
| 备份恢复演练 | 恢复耗时与数据核对记录，写明实测 RPO、RTO（`operations.md` §5） | `backup_restore` |
| 监控与告警 | 指标、告警规则与测试告警送达记录（`operations.md` §4） | `observability` |
| 容量与压测 | k6 场景与阈值、结果摘要（`operations.md` §9） | `performance`、`load_stress` |
| 配置与秘密清单、运行手册 | `config/<env>.md`（只写存放位置）、部署与运维说明 | `handoff` |
| 实现报告 | `docs/02-产品开发/NN-实现报告.html`：追溯表、偏离、限制、负责人 | 评审依据 |

功能 `tags` 触发的专项证据（与 Luz-Project 的 `TAG_CHECKS` 一致；标签用 `references` 里的词表）：

| 标签 | Ops 检查 | Dev 准备 |
|---|---|---|
| 排队、并发 | `queue_concurrency` | 队列与限流参数、并发扣减用例（`patterns/queue-concurrency.md` 测试清单） |
| 定时任务 | `scheduler` | 触发记录唯一、misfire、重叠、夏令时用例（`patterns/scheduler.md`） |
| 风险预警 | `alert_loop` | 预警状态机与回传载荷校验用例（`patterns/alerts-hitl.md`） |
| 规则引擎、绩效核算、单据核算 | `rules_calc` | 规则集版本、整数分与舍入、复算快照回归样例（`patterns/rules-engine.md`） |
| 知识库 | `kb_quality` | 命中测试集、权限过滤用例（`patterns/knowledge-base.md`） |
| 流程编排 | `workflow_debug` | 节点级 trace、发布校验用例（`patterns/workflow-engine.md`） |

使用端对应的通用检查：小程序 `miniprogram_automation`、后台与网站 `browser_automation`、智能体 `agent_eval`、接口 `contract`；这些由 Ops 与 Design 的手册驱动，Dev 要保证页面与操作编号（`data-page-id`、`data-action-id`）保留，供自动化定位。

## 5. 独立调用与项目模式的分工

| 事项 | 独立调用 | 项目模式 |
|---|---|---|
| 方案页 | `D:\Codes\skill输出\Luz-Dev\NNN-主题\NNN-主题.html`（同时是汇总页） | `tech_plan.py new --project <状态根>`（或 `LUZ_PROJECT_ROOT`）把方案页写进项目目录的 `docs\02-产品开发\NN-名称.html`，会话根只留汇总页和 `raw\`，用 `check_output_layout.py session <会话> --project-linked` 检查；Luz-Project 的 `docs/02-产品开发/05-后端设计规范.html` 另算（给开发看，标准见 Luz-Project 的 dev-documents.md） |
| 批准与门禁 | `tech_plan.py approve` / `gate` | `project.py approve` / `gate`（哈希覆盖本阶段全部产物） |
| 前端设计来源 | Luz-System 会话 `design_intake.py` | 项目的系统架构与 UI 交接（`context` 的前序产物） |
| 给用户、商户的文档 | `NNN-主题\` 根目录的 PDF，与方案页同级 | `docs/03-验收交付/` 下 PDF；用户协议、隐私政策是 `implementation` 阶段的交付物（文件名固定为 `07-用户协议.pdf`、`08-隐私政策.pdf`），用 `formal_doc.py build` 导出后运行 `project.py artifact <项目> implementation <PDF> --kind legal-pdf` 登记；协议已发布版本留在 `legal/` |
| 实现与证据 | 用户指定的仓库 | 项目目录的 `src/`、`test/`、`infra/`、`config/`（产品配置），报告 `docs/02-产品开发/NN-实现报告.html` |
| 过程文件（规则卡、调研与证据、Word 源文件、上线检查表填写稿、备份） | `NNN-主题\raw\` | 会话 `raw\` 与状态根；项目目录不放 |

给用户和商户的文档按 `document-standards.md` 写成正式 PDF：开发评审 HTML 不放进 `docs/01-需求对接`，PDF 不放进 `docs/02-产品开发`，`docs` 下三个目录平铺、文件名以两位序号开头（`project.py check` 与 `check_output_layout.py project <项目目录>` 会拦截）。

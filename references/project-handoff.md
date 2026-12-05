# 项目模式交接：从 Luz-Project 接收，向 Luz-Ops 交出证据

仅当用户调用 luz-project、给出 `LUZ_PROJECT_ROOT` 或提供项目 context 时启用；否则沿用本技能的编号会话，不创建项目目录，也不读这些数据文件。项目模式按 project.json 记录的工作流核验当前批次和成品哈希。

项目分两处：**项目目录**（`project.json` 的 `deliver_root`，如 `D:\Codes\014-CustomerEntry`）只放成果，**状态根**（Luz-Project 会话的 `raw\`，`LUZ_PROJECT_ROOT` 指向它）放 `project.json`、台账、事实、配置和 Crawl 前置检索记录。没有 `deliver_root` 的旧项目，成果仍写在原项目根（它也是状态根）。本技能的会话 `NNN-主题\` 仍在 `Skill输出\Luz-Dev\`，`raw\` 放规则卡、调研与过程文件。

## 商业项目

状态根中的 workflow 为 commercial-v1 时，第一次范围确认给出需求说明与系统方案。先取 `project.py context <项目> design --skill luz-dev`，核对上游版本、客户原始约束与待定事项。System 主持四份说明，Dev 负责技术和后端，联同 Design 写前端的数据、接口与状态。按功能编号关联角色和数据权限、输入校验、并发与重复提交、实体变化、第三方依赖、回滚及可测试结果。已有小程序、App、ERP、WMS、智能体或运营平台沿用其版本、接口合同与本地规范，专项能力仅在项目范围内采用。

Dev 按 [功能实现调研](research.md#1-什么时候必须调研)把每个关键功能的实现问题交给 System，送进同一共享任务的 `--caller luz-system --stage design` 搜索。已有同批记录就复核技术范围，缺项用 `run --append` 补查，再由 System `conclude`、`check`。Dev 阅读技术原文和可采用实现，提交结论、官方或源码出处、目标版本、适用性和验证路径。共享记录的 coverage 指向四份说明中的准确采用位置，技术方案与后端说明引用这份已核验记录。项目阶段负责人仍是 System。

四份说明同批确认后进入原型走查，以已确认原型和四份基线文件作为 `implementation` 输入。用 Project 的 gate 与 trace 核对上游变更。实现补查的状态、接口、组件版本和故障策略按 `--caller luz-dev --stage implementation` 记录，影响已确认行为时先重开对应批次。代码、锁文件、迁移、配置、构建与测试记录交 Ops 独立复验。真实发布按授权执行，运行验证另交证据。生成器的目标路径从 context 或矩阵取得。

## 既有逐文件项目

用户只逐个审批 `docs` 里的文件，一次一个。评审页、Crawl 记录与结论、规则卡采用记录、专家自检、trace 都是**内部记录**：必须做完、通过，但不让用户审，也不向用户罗列。缺一步，生成命令、`approve`、下游阶段都会拒绝。完整路径见 [runbook.md](../../Luz-Project/references/runbook.md)，本技能负责 technical-plan 与 implementation 两个阶段：

| 步骤 | technical-plan | implementation |
|---|---|---|
| (a) 开工前 | `project.py next <项目>`；`project.py checklist <项目> technical-plan`；§1 的 `context` | 同左，阶段换 `implementation` |
| (b) 读规则卡和[工程规范](project-engineering.html) | 以 `context` 的 `rule_cards` 与 `client.skill_cards` 为准。用 `project.py step <项目> technical-plan rules --note …` 记录适用章节的锚点和做法。 | 读 `project-handoff`、`client-documents` 与本次实现涉及的工程章节。用 `project.py step <项目> implementation rules --note …` 登记章节和验收方式。 |
| (c) 产出并自检后 | 事实数据 `data/stages/technical-plan.json`（接口、库表、权限、部署回滚、追溯表）过本技能的检查，再 `project.py step <项目> technical-plan specialist --note "<产出了什么；自检结论>"` | 代码、测试、迁移与证据过本技能的检查，`project.py trace` 无缺口，再 `project.py step <项目> implementation specialist --note …` |
| (d) 给用户的文件，一次一个，按顺序 | `docs/02-产品开发/05-后端设计规范.html` | `06-实现报告.html` → `docs/03-验收交付/07-用户协议.pdf` → `08-隐私政策.pdf`（有账号或收集个人信息时） |
| (e) 内部记录放哪里 | 状态根：`data/stages/`、`data/steps.json`、`00-crawl/`、`reviews/`；本技能会话 `raw\`：规则卡、调研、过程文件；项目目录只放成果 | 同左；代码在 `src/ test/ infra/ config/` |
| (f) 动作门 | 无 | 无（真实生产发布与客户最终验收属 Luz-Ops 与 Project） |

`rules` 与 `step … specialist` 这两步命令看不到，只能由本技能的 agent 自己用 `project.py step` 记录；漏记，文件就不能出示。文件由 `project.py document` 或 `artifact` 登记（协议 PDF 用 `formal_doc.py build` 导出后 `project.py artifact <项目> implementation <PDF> --kind legal-pdf`），`project.py next` 变成 `present` 后才向用户出示**当前这一个文件**（路径、是什么、怎么看，三行以内）并停下，不自己判定“用户已批准”，不把没轮到的文件提前给用户。用户说“通过”由 Project 的 `approve --doc` 记录；提修改意见则 `project.py review add` 原话登记，改完再 `review done` 并重新出示同一文件。已批准的文件之后又要改，走变更台账，不直接改。整体预先授权（`blanket`）不是默认路径，已有的预先授权批准按“待用户复核”处理。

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
| `architecture.json` 的后端章节 | 技术栈与版本、服务划分、模块、接口和可靠性 | 技术方案沿用已批准的栈与服务。需要调整时，说明原因并回到架构阶段确认 |
| 架构阶段登记的界面合同与流程事实 | 页面 ID、路由、动作、状态、权限、业务流程。第 2 版合同同时声明主入口与业务规则引用 | 按 System 的功能与动作编号绑定接口、权限和状态。登记位置见 [项目开发文档](../../Luz-Project/references/dev-documents.md) |
| design 阶段的 UI 交接（令牌、图标、状态、断点、动作绑定） | 视觉与交互事实 | 前端按它实现；改变用户可见的流程、权限、层级先回 System（INT-003） |

技术栈与基础功能先对照 Luz-Project 的 `references/tech-baseline.md`，在状态根 `data/baseline.json` 逐项写沿用、调整、新增或不用及理由。写 `05-后端设计规范.html` 的 spec 时，接口取自控制器和运行中的 OpenAPI，库表取自迁移脚本，生成后与代码逐项核对。

## 2. 把客户确认的逻辑写进合同、配置和测试

1. **每个在范围内的功能一行追溯**：技术方案与实现报告都有“功能 → 页面或接口 → 数据表 → 配置项 → 测试”表；功能编号只出现在内部文件和测试名里，不写进给客户的文档。登记落点：`project.py link <项目> FN-001 --dev <路径>`，`project.py trace <项目>` 报缺口。
2. **规则由所属业务流程实现一次。** 按 System 合同的功能编号与规则引用绑定业务服务和验收用例。快捷入口只导航到主入口，同一规则由受权限约束的同一业务服务处理。可配置的数字、时段、阶梯和比例写入 `config/runtime/*.toml` 或规则表，并为每条规则保留回归样例。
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
| 技术决定与依赖 | 功能编号、批准版本、目标运行时、依赖锁文件或镜像摘要、改变的合同与失败条件。引用技术原文、适配路径与小样证据 | `contract`、`handoff` |
| 接口契约 | `packages/contracts/openapi.yaml`（实现真的能生成或导出同一份）、错误码表、兼容与废弃策略（`api-design.md`）；测试环境可访问的 `/openapi.json` | `contract`、`api_contract`（Schemathesis） |
| 自动化测试结果 | `pytest --junitxml=test/reports/junit.xml`；每个测试用 `@pytest.mark.fn("FN-002")` 标出验证的功能（`backend/conftest.py` 的钩子把编号写进 JUnit properties，`backend/tests/test_fn_marker.py` 验证）；失败、重复、并发、越权、依赖故障各有用例 | `functional`、`integration`、`security` |
| 功能标签对应的专项证据 | 见下表 | 各专项检查 |
| 迁移 | 从空库与上一版本升级的日志、回滚或前向修复说明 | `migration`、`rollback` |
| 备份恢复演练 | 恢复耗时与数据核对记录，写明实测 RPO、RTO（`operations.md` §5） | `backup_restore` |
| 监控与告警 | 指标、告警规则与测试告警送达记录（`operations.md` §4） | `observability` |
| 容量与压测 | k6 场景与阈值、结果摘要（`operations.md` §9） | `performance`、`load_stress` |
| 配置与秘密清单、运行手册 | `config/<env>.md`（只写存放位置）、部署与运维说明 | `handoff` |
| 实现报告 | `docs/02-产品开发/06-实现报告.html`：追溯表、偏离、限制、负责人 | 评审依据 |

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
| 方案页 | `E:\Skill输出\Luz-Dev\NNN-主题\NNN-主题.html`（同时是汇总页） | `tech_plan.py new --project <状态根>`（或 `LUZ_PROJECT_ROOT`）只记下项目，方案页留在会话根，不往项目 `docs\` 写任何文件，也不记录方案批准（`tech_plan.py approve` 在项目任务里拒绝）；`docs/02-产品开发/05-后端设计规范.html`、`06-实现报告.html` 由 `project.py document <项目> technical-plan|implementation --file <spec.json>` 生成（给开发看，spec 标准见 Luz-Project 的 dev-documents.md），用 `check_output_layout.py session <会话>` 检查会话 |
| 批准与门禁 | `tech_plan.py approve` / `gate` | `project.py approve --doc` 逐个文件（顺序强制、绑定文件哈希；用户意见走 `project.py review`）/ `gate`；内部步骤（见 §0）缺一步，文件不能出示、不能批准 |
| 前端设计来源 | Luz-System 会话 `design_intake.py` | 项目的系统架构与 UI 交接（`context` 的前序产物） |
| 给用户、商户的文档 | `NNN-主题\` 根目录的 PDF，与方案页同级 | `docs/03-验收交付/` 下 PDF；用户协议、隐私政策是 `implementation` 阶段的交付物（文件名固定为 `07-用户协议.pdf`、`08-隐私政策.pdf`），用 `formal_doc.py build` 导出后运行 `project.py artifact <项目> implementation <PDF> --kind legal-pdf` 登记；协议已发布版本留在 `legal/` |
| 实现与证据 | 用户指定的仓库 | 项目目录的 `src/`、`test/`、`infra/`、`config/`（产品配置），报告 `docs/02-产品开发/06-实现报告.html` |
| 过程文件（规则卡、调研与证据、Word 源文件、上线检查表填写稿、备份） | `NNN-主题\raw\` | 会话 `raw\` 与状态根；项目目录不放 |

给用户和商户的文档按 `document-standards.md` 写成正式 PDF：开发评审 HTML 不放进 `docs/01-需求对接`，PDF 不放进 `docs/02-产品开发`，`docs` 下三个目录平铺、文件名以两位序号开头（`project.py check` 与 `check_output_layout.py project <项目目录>` 会拦截）。

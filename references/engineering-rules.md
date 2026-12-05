# 工程总则

Luz Dev 的总规则。“工程规则”一节印在每张规则卡上，其余小节由对应的规则卡按任务带出。

## 工程规则

每次调用 Luz-Dev 都必须查阅[《前后端工程设计与实施规范》](project-engineering.html)（`references/project-engineering.html`）的适用章节。不建方案的快速问题也要说明依据章节。项目在“采用的规则”记录章节锚点、做法和验收。核对表见 `references/standards.json`。

- 生产页面只显示真实后端数据；区分已编写、已运行、已测试、已在生产验证。
- 已批准的 Luz System 体验设计是合同：保留其 ID、流程与权限；改变前先交回 Luz System。
- API 合同明确且有版本：从实现导出一份 OpenAPI 3.1，并在 CI 比对差异；错误使用 Luz 包装格式，明确要求时采用 RFC 9457 问题详情；通过响应头告知弃用；列表稳定分页并设上限（`references/api-design.md`）；前端客户端从同一 OpenAPI 生成。
- 默认鉴权，在服务端检查资源归属，校验输入、限流，日志不含秘密或个人数据。
- 金额使用整数最小货币单位并由服务端定价；库存、名额、余额、优惠券通过有条件原子更新修改，并有释放路径和台账。
- 状态变化通过 `luzback.StateMachine`；有实际后果的写入须幂等；提交后的副作用经 outbox 执行；事务中不调用外部服务。
- 长耗时任务按 JOB-003 持久化受理，验证状态回查、执行接管和结果过期。
- 支付成功只能依据已验证回调或主动查询。
- 个人数据须有明确目的与带记录的同意；人脸识别不能是唯一选项；协议须有版本，实质变更后重新取得同意。
- 生产只用 HTTPS，并具备监控、已实测恢复的备份和已演练回滚。
- 秘密保存在秘密存储或受限文件，不放源码、日志、截图或模型可见文件。
- 前端文字与展示设置（首页模块顺序、显隐、展示开关）来自后端，由管理后台维护；商户不能改的键保留在后端，不暴露在后台（模块规范 `content`，MP-006、ADMIN-005）。
- 系统、Nginx、组件、工具的非秘密参数统一由 `config/config.toml` 登记，运行参数不做后台页面；JSON 日志的留存、清理周期、限额与告警同样可配置。执行 `config_bundle.py check`、组件原生检查、清理与调度告警验证，区分静态和线上证据（`references/configuration-entry.md`）。
- 智能体平台由模型作决定、程序执行；队列、调度、风险告警、规则、工作流与知识检索遵循 `references/agent-foundation.md`。金额与分数来自确定性规则服务，不能由模型给出；工作流不能扩大权限。
- 交给用户、商户和客户的文档是内容自足且保留必要引用的正式 PDF；HTML 用于开发与研究评审（`references/document-standards.md`）。
- 完成意味着已在目标环境验证，包括失败、重复、并发、权限和依赖中断时的行为。

## 平台默认项

已有项目使用其已批准技术栈。新建 Luz 项目的默认项：

- 生产小程序：原生微信小程序；控件使用同一库的真实组件，优先 TDesign Mini Program，主题接 Luz Design 令牌。
- 生产后台：Vue 3、Vite、TypeScript、Pinia、Vue Router、Element Plus、ECharts；控件使用真实库组件，主题接令牌。
- 移动应用：Flutter；团队使用 TypeScript 时选 React Native；平台限制要求时用原生。
- 后端：FastAPI、SQLAlchemy 2、Alembic、PostgreSQL、Redis、OpenAPI。
- 智能体：LangGraph 和 Pydantic，遵循智能体基础的固定流程，包括排队与恢复 SSE、工具合同、批准、限制和评估。
- 部署：云服务器上 Docker Compose 配 Nginx，使用已备案的 HTTPS 域名（`assets/deploy/`）。

小程序与后台两项只用于用户授权的生产实现。用户明确要求严格沿用已有界面时，保留原件、只改允许的文字，不套这两项默认，细则见 Luz-Design `references/ui-ownership.md`。

## 项目结构

```text
<project>/
  apps/
    miniprogram/        # 来自已批准的 Luz System 会话
    admin/
    mobile/
  services/
    backend/
    agent/
  packages/
    contracts/          # openapi.yaml、design-bindings.json、生成的客户端
    ui-tokens/          # 来自 Luz Design
  infra/
    deploy/             # 来自 assets/deploy/
    migrations/
  config/
    config.toml         # 组件、原生来源、生效方式、日志清理的总入口
    runtime/            # base + dev/staging/prod TOML
    # 原生配置分目录：deploy/, nginx/, redis/, system/, monitoring/, tools/
    generated/          # render 派生物，不手改
    third-party-licenses.md
  legal/                # 协议源文件与已发布版本
  docs/                 # Luz-Project 项目：01-需求对接、02-产品开发、03-验收交付，各只有一层
  README.md
```

省略未使用的端。运行秘密留在仓库外；检索、规则卡、证据与工作笔记保存在会话 `raw\`。

## 规范清单

`references/standards.json` 保存规则（`MUST` / `SHOULD`、平台、模块、要求、原因、应做/不做、验证、来源）和各项目类型功能基线。每份实现或运维方案自动获得全部适用规则作为清单，以及对应项目类型的基线；领域列表在该文件中。逐条规则不印在规则卡上，按编号在该文件里查，经 `tech_plan.py check NN` 进入方案核对表。

新增或纠正规则：编辑 `references/standards.json`，外部事实附来源与核验日期；运行 `python -X utf8 scripts/build_standards.py`，再对进行中的方案运行 `tech_plan.py render NN --sync`。本技能各规范之间的矛盾列在 Luz-Project `references/baseline/CONFLICTS.md`，改规范时按它对齐。

## 方案页面

Luz Dev 生成的每个 HTML（方案页、`references/{standards,function-catalog,dev-checklist}.html`、`knowledge/index.html`）都是 Luz Design 阅读页。方案页兼作会话汇总页，使用 `lang="zh-CN"` 且不锁缩放；第一行可见内容为标题，章节直接跟随，浅色表面、一个强调色、一个字体族、Markdown 式文字层级（正文桌面 18 px、手机 16 px，标题 1–6 级；见 Luz Design `file-design.html`“网页文件 › 排版参数”），容器居中，不用侧栏、顶栏、面包屑、页脚等应用外壳。页面只放内容：结论、功能、架构、接口、数据、规则及项目如何满足、上线、测试。关键主张保留就近来源引用和文末参考；适用版本、实际限制与核对日期属于内容。检索数量、批准状态、哈希和内部路径留在 `raw/plan.json`；影响结论的未定事项明确标注，不能用排版规则隐藏。

页面先给结论，再写**系统功能：基础功能 + 定制功能**：先列该类系统必需的基础功能（登录、资料编辑、订单、优惠券、退款、用户管理等，来自标准基线，逐项标为纳入或不适用），再列项目定制功能，然后是检索、设计、架构及其它内容。修改 `raw/plan.json` 后用 `tech_plan.py render NN` 重渲染，不手改 HTML。

`tech_plan.py submit` 用 Luz Design 自身的检查器（只读使用 `$LUZ_DESIGN_ROOT/scripts/check_document.py`）检查页面，任何 ERROR 都阻断提交。通过后仍对每个可见元素执行 Luz Design 删除测试。Luz Dev 不编辑 Luz Design 或 Luz-Crawl 技能。

每次渲染从配套 Luz Design 读取：颜色令牌取主题文件 `references/themes.json` 的 `ai-agent` 主题，读不到时用 `templates/documents/reading/dev/tech-plan/tokens.snapshot.json`；页面样式是 `templates/documents/reading/dev/shared/luz-reading.css`（入口 `scripts/luz_shell.py`）。

标题在渲染时编号（2、2.1……）。超过八节的方案在正文后放浅色目录，宽屏在右侧，窄屏改为文档流中的章节链接。内容块包括 `p`、`h3`、`list`、`table`（数字密集表用 `dense`）、`callout`、`cards`、`kv`、`code`、`svg`（拒绝脚本和事件属性）、`todo`（阻断提交）。行内文字支持 `` `code` ``、`**bold**` 和 `[text](https://…)`；`[S#]` 来源标记保留为正文到文末原文的链接；只归档或声称已读不能自动称为已验证事实。

Luz Dev 使用 Luz Design 的规则卡、已登记模板、`template_library.py`、公开文档生成器及其 `verified_output_context`、主题文件与 `check_document.py`；包入口见 `references/index.md`。`formal_doc.py build(..., session=..., stage=...)` 和 CLI `--stage` 绑定真实文档阶段（默认 implementation）、准确最终 PDF 与 raw 工作 DOCX。PDF 选择 `docx-paginated`；独立任务使用 Dev 会话，项目 docs 使用项目状态根。公开生成 API 写入前重核证据与模板，交付时验证最终哈希。功能会话来自 Luz System，完整 UI 包及真实浏览器审计来自 Luz Design。

## 技能协作

| 步骤 | 技能 | 产出 | Luz Dev 如何使用 |
|---|---|---|---|
| 0 项目统筹，仅显式调用或设置 `LUZ_PROJECT_ROOT` 时 | **Luz-Project** (`D:\Codes\Luz-Project`) | 阶段路由、逐文件哈希绑定批准；状态根中的 `data/client/features.json`（FN-ID、规则、标签）、`intake.json`（客户确认的业务逻辑及少数仅客户掌握的事项）、变更台账 `data/changes.json`、`data/acceptance/checklist.json` | 作为技术方案与实现输入（`references/project-handoff.md`）：`project.py context <项目> <阶段> --skill luz-dev`、`link FN-… --dev`、`trace` |
| 1 系统设计 | **Luz-System** (`D:\Codes\Luz-System`) | 需求、模块范围、架构、功能清单、产品 UI 和交互原型、硬件清单；逐项按哈希批准，位于 `Skill输出\Luz-System\NNN-项目\` | 前端地址通过 `tech_plan.py design NN --session <会话目录>` 检查批准与 SHA-256；页面、动作、实体通过 `design_intake.py bind` 成为 API 合同 |
| 2 视觉与页面排版 | **Luz-Design** (`D:\Codes\Luz-Design`) | 主题令牌、阅读页和文档规则、`scripts/check_document.py`、正式 Word 转 PDF 生成器 `make_docx_paginated.py` | Luz Dev 的每个开发者页面（方案报告、标准、知识库）均使用其令牌并通过检查；交给用户或商户的每份文档均通过其排版（`scripts/formal_doc.py`） |
| 3 开发 | **Luz Dev**（本技能） | 方案报告、用 `backend/` 标准模块组装的后端、集成、部署、上线，以及 Luz-Ops 所需证据 | — |
| 4 验证、发布、运维 | **Luz-Ops** (`D:\Codes\Luz-Ops`) | 测试矩阵、发布与回滚证据、监控和备份证明、每个验收项到证据的映射（`evidence_checks`） | 接收 Luz Dev 的 OpenAPI、标明 FN-ID 的测试、迁移、恢复演练和监控证据（`references/project-handoff.md` §4）；Luz Dev 不替 Ops 把检查标为 `passed` |
| 上线文案 | **Luz-Writing** (`D:\Codes\Luz-Writing`) | 用户协议、隐私政策、同意及上线文字（规则卡 `academic-professional`） | `assets/legal/` 只是骨架；Luz Dev 实现版本与同意记录，并把最终文字排成正式 PDF |
| 全程 | **Luz-Crawl** (`D:\Codes\Luz-Crawl`) | 检索真实页面；按其 SKILL.md 调用协议依次 `doctor` → `begin "主题" --new`（返回目录）→ `experience --query` → 每条命令带 `--out <folder>` | 用于 `tech_plan.py research NN --run` 与 `knowledge/` |

Luz Dev 不编辑其它六个技能。用户可见的流程、页面、权限、层级变更交回 Luz-System；视觉、构图、图标、图片、动效问题交给 Luz-Design；客户范围或规则变更先记入 Luz-Project 变更台账。

七个技能通过目录联接注册在 `D:\Codes\skills`，`~/.claude/skills` 与 `~/.codex/skills` 指向这里。`python -X utf8 scripts/register_skills.py --check` 检查联接和 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md` 中的托管路由块；不带 `--check` 会创建缺失联接并改写过期的路由块，只在维护全局入口时运行。

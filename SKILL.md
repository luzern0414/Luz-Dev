---
name: luz-dev
description: Use when taking a Luz product from approved design to production — backend services, APIs, databases, business logic (orders, inventory and oversell prevention, pricing and coupons, prepaid wallets and points, bookings, after-sales, payments and refunds, scheduled jobs, caching, multi-store isolation), integrating the frontend designed by Luz System into mini-programs, admin systems or apps, deployment and operations, business qualifications and filings, software licences, user agreements and privacy consent, and launch acceptance. Also use when researching how comparable systems are built with Luz-Crawl, writing a technical plan for user approval, applying the Luz security and feature standards, or reviewing, diagnosing and operating an existing Luz system. Start every call with scripts/context.py <kind> — its rule card carries the user's preferences, lessons, the rule text, tools and checks; templates, scaffolds and the plan generator are skeletons only.
---

# Luz Dev

Luz Dev takes a Luz product from approved design to a running, compliant production system. **Luz System owns the system design and the function design of every interface** (module scope, architecture, function list, pages, entrances, tab bars, components, button actions, flows, states, prototype behaviour and on-site hardware — each approved by the user against a content hash); **Luz Design owns everything visual and the layout of every page and document** (look, composition, cards, icons, images, motion, themes, theme tokens, reading-page rules, `check_document.py`; the line between the two is Luz-Design `references/ui-ownership.md`). **Luz Dev owns everything needed to ship it**: research, technical plan, backend and business logic, integrating the approved frontend with real APIs and data, deployment and operations, qualifications and filings, licences, user agreements and consent, and launch acceptance.

The order is fixed: **research → plan report (HTML) → user approval → frontend address → build → integrate → launch → record experience.** No code, data, configuration, deployment, or external state changes before the user approves the plan and, for any project with a mini-program, admin or app, gives the frontend address.

## 调用协议（每次调用都按顺序做，不可跳过）

**先判定模式与检索。** 若提供显式 project context / `LUZ_PROJECT_ROOT`（项目状态根，即 Luz-Project 会话的 `raw\`），先按 [project-mode.md](../Luz-Project/references/project-mode.md) 读取 `project.py context <project> <stage> --skill luz-dev`；项目阶段使用项目 HTML/JSON 与审批，方案页和代码写进项目（见 Mandatory technical plan）。没有项目上下文就沿用本技能编号会话，不创建完整项目目录。

**项目模式下的后端文档。** technical-plan 阶段交给开发看的文档是 `docs/02-产品开发/05-后端设计规范.html`，标签页与检查见 [dev-documents.md](../Luz-Project/references/dev-documents.md)；接口取自控制器和运行中的 OpenAPI，库表取自迁移脚本，生成后与代码逐项核对。**技术栈与基础功能先看技术底座**（[tech-baseline.md](../Luz-Project/references/tech-baseline.md) 与 `Luz-Project/references/baseline/`，取材于本技能的 `backend/`、`references/`），项目在状态根的 `data/baseline.json` 里逐项写沿用、调整、新增或不用并给理由；本技能的规范之间互相矛盾的地方已列在 `Luz-Project/references/baseline/CONFLICTS.md`，改规范时按它对齐。

每次业务调用都按 [前置检索协议](../Luz-Crawl/references/preflight.md) 在方案/正式实现之前执行 `crawl_preflight.py run --caller luz-dev --session <本技能会话或项目根> --topic <任务>`，已有任务加 `--task <任务目录>`，项目加 `--stage <阶段>`；阅读正文后 `conclude --file <补充信息.json>`，再 `check`。补充信息写回所属方案，结论交付 HTML；短任务也保留编号会话与检索结论 HTML。仅 doctor、空结果、手填 URL 或只读经验不算检索完成；不会为每条内部脚本命令重新建立任务。

The plan generator, the asset templates (`assets/`) and the standard modules are the cheap path, and following them alone is how plans and code miss the rules. They are skeletons. What the plan, the code, the integration and the launch must contain comes from the rule pages, the standards, the user's preferences and past lessons, and the rule card puts all of that in front of you.

1. **Route.** System design, the function design of interfaces (pages, entrances, tab bars, components, button actions, flows, states) and hardware go to Luz-System; everything visual (look, composition, cards, buttons' appearance, icons, images, motion, themes, the prototype's appearance) and page or document layout to Luz-Design; agreement and launch copy to Luz-Writing; web research to Luz-Crawl (table below).
2. **Read the rule card before producing anything.** `python -X utf8 scripts/context.py list` shows the task kinds (tech-plan, backend-module, api-data, config-logging, frontend-integration, launch-compliance, client-documents, project-handoff, review-diagnose, agent-service, agent-runtime and the seven agent-platform cards). `python -X utf8 scripts/context.py <kind> [--topic 词 …]` prints the card: the user's preferences (all binding), matching lessons and facts, the rule text cut from the rule pages (`references/*.md`, `references/dev-checklist.html` and the sections of this file), the tools to use and the checks to pass. For project work the plan is created first (step 3) and saves its cards into `raw/00-rules/`; read them before researching. A call with no project — a question about this skill, a quick lookup — runs `context.py <kind>` directly and names the card it followed in the reply. Read all of the card; for anything it does not settle, read the named section in full. When two cards cut the same section, read it once. The per-rule standards stay in `references/standards.json` and reach the plan as its checklist (`tech_plan.py check NN`), not on the card.
3. **Produce with the tools the card names.** `create_tech_plan.py` / `tech_plan.py new` saves the cards for the plan's mode and project types into `raw/00-rules/` (`--card <kind>`, repeatable, chooses them; tech-plan is always included); add one later with `context.py <kind> --session <方案目录>`. Where an asset template, a scaffold default or a standard module's default differs from the card, follow the card.
4. **Record what you applied.** The card's 采用的规则 is `raw/plan.json` → `adoptedRules`: one row per rule section label or preference key and how this plan applies it — `tech_plan.py rule NN --rule "<小节标签 或 偏好 key>" --how "<本次怎么落实>"`. `tech_plan.py submit` and `check NN --stage delivery` refuse a plan with a missing or out-of-date rule card (the rule pages changed: regenerate it and re-check the plan) or an empty list. The list stays in plan data, not on the page.
5. **Pass the checks on the card.** `tech_plan.py submit` (which also runs Luz Design's `check_document.py` on the page), `gate` before every change, the project's tests, `design_intake.py check`, and the launch checklist with evidence.
6. **Sediment — mandatory, checked at submit and delivery.** Every call writes or confirms at least one note with `record_experience.py note` and lists its key in 本次沉淀 (`raw/plan.json` → `sediment`, via `tech_plan.py sediment NN --key <key>`). `submit` refuses until a listed note was written or confirmed on or after the plan's creation day; `check --stage delivery` also wants one on or after the approval day, so the build and launch leave their own note (section 每次调用后沉淀).

## How the seven Luz skills work together

| Step | Skill | Produces | Luz Dev uses it as |
|---|---|---|---|
| 0 Project (only when explicitly called or `LUZ_PROJECT_ROOT` is set) | **Luz-Project** (`D:\Codes\Luz-Project`) | Stage routing, approvals with file hashes; in the state root `data/client/features.json` (FN-IDs, rules, tags), `intake.json` (the client's confirmed business logic and the few items only the client has), the change ledger `data/changes.json`, `data/acceptance/checklist.json` | Inputs of the technical plan and the build (`references/project-handoff.md`): `project.py context <项目> <阶段> --skill luz-dev`, `link FN-… --dev`, `trace` |
| 1 System design | **Luz-System** (`D:\Codes\Luz-System`) | Requirements, module scope, architecture, function list, product UI and interactive prototype, hardware list — each hash-approved, in `skill输出\Luz-System\NNN-项目\` | The frontend address: `tech_plan.py design NN --session <会话目录>` checks approvals and SHA-256; its pages, actions and entities become the API contract (`design_intake.py bind`) |
| 2 Visual and page layout | **Luz-Design** (`D:\Codes\Luz-Design`) | Theme tokens, reading-page and document rules, `scripts/check_document.py`, the formal Word-to-PDF builder `make_docx_paginated.py` | Every Luz Dev developer page (plan report, standards, knowledge base) is rendered with its tokens and passes its checker; every document handed to a user or merchant is typeset through it (`scripts/formal_doc.py`) |
| 3 Development | **Luz Dev** (this skill) | Plan report, backend assembled from the standard modules in `backend/`, integration, deployment, launch, and the evidence Luz-Ops needs | — |
| 4 Verification, release, operations | **Luz-Ops** (`D:\Codes\Luz-Ops`) | Test matrix, release and rollback evidence, monitoring and backup proof, the mapping of every acceptance item to evidence (`evidence_checks`) | Receives Luz Dev's OpenAPI, tests that name their FN-ID, migration, restore-drill and monitoring evidence (`references/project-handoff.md` §4); Luz Dev never marks an Ops check `passed` |
| Launch copy | **Luz-Writing** (`D:\Codes\Luz-Writing`) | User agreements, privacy policies, consent and launch texts (card `academic-professional`) | `assets/legal/` are skeletons; Luz Dev implements versions and consent records and typesets the final text as a formal PDF |
| Throughout | **Luz-Crawl** (`D:\Codes\Luz-Crawl`) | Real pages for research; call order per its SKILL.md 调用协议: `doctor` → `begin "主题" --new` (gives the folder) → `experience --query` → `--out <folder>` on every command | `tech_plan.py research NN --run` and `knowledge/` |

Luz Dev never edits the other six skills. A user-visible change (flow, page, permission, hierarchy) goes back to Luz-System; a visual, composition, icon, image or motion question goes to Luz-Design; a scope or rule change from the client is first logged in Luz-Project's change ledger.

Knowledge lives in these places, each with tested or verified content:

| Kind | Where |
|---|---|
| Business-logic patterns with reference code | `references/patterns/` + `backend/` (tests: `cd backend; python -m pytest -q`) |
| Agent-platform back-end contracts: run queue and rate limits, schedules, risk alerts and human-in-the-loop, rule engine, visual workflow, multi-agent, knowledge base | `references/patterns/queue-concurrency.md`, `scheduler.md`, `alerts-hitl.md`, `rules-engine.md`, `workflow-engine.md`, `multi-agent.md`, `knowledge-base.md` + `agent/13-workflow`, `agent/14-rules`, `agent/05-knowledge` (tests: `python -m pytest -q agent`) |
| Module detailed design (features, flows, page inputs, APIs, result pages, data writes, tables and fields, states, exceptions) | `references/module-specs/` (`scripts/module_specs.py`) |
| Rules and feature baselines (verifiable) | `references/standards.json` → `references/standards.html` |
| Launch: operations, qualifications, agreements | `references/operations.md`, `references/compliance.md`, `references/legal-documents.md`, templates in `assets/deploy/` and `assets/legal/` |
| Runtime config files and logging (hot reload, log classes, fields, redaction, retention, log alerts) | `references/config-logging.md` (card `config-logging`) |
| Front-end texts and display settings kept on the backend, maintained in the admin | module spec `content` (`references/module-specs/content.json`; rules MP-006, ADMIN-005) |
| Frontend integration with Luz System | `references/design-integration.md` + `scripts/design_intake.py` |
| API contract, error format, pagination, idempotency, versioning, data modelling and migrations | `references/api-design.md` (card `backend-module`) |
| Project mode: what Luz-Project hands over and what Luz-Ops needs back | `references/project-handoff.md` (card `project-handoff`) |
| Documents handed to users, merchants and clients (technical plan statement, agreements, privacy policy, deployment notes) | `references/document-standards.md` + `scripts/formal_doc.py` (card `client-documents`) |
| Everything research found (sources, facts, searches already run) | `knowledge/` → `knowledge/index.html` (`scripts/knowledge.py`) |

## Mandatory technical plan before execution

Every invocation that works on a project — implementation, review, diagnosis, analysis, explanation, operations — has exactly one technical plan (a call with no project only follows its rule card, 调用协议 step 2). A new request gets the next number and its own session folder `NNN-主题` (three digits and a hyphen; the next number is the largest existing one plus one, counting earlier two-digit `NN-主题` sessions, which stay as they are and stay readable; commands accept `6`, `06` or `006`):

```text
D:\Codes\skill输出\Luz-Dev\
  001-健身房管理系统\
    001-健身房管理系统.html   the finished reading page for the developer and the approver (Luz Design tokens), also the session's summary page; a copy for a merchant or client is the formal PDF beside it (references/document-standards.md)
    raw\                    plan.json (canonical), 00-rules\ rule cards, 00-crawl\ Crawl preflight records, research inputs and logs, design-intake.json, BRIEF.md, legacy pages
```

**One task, one folder.** A user request produces exactly one session folder. Follow-up messages about the same request revise that plan (`tech_plan.py revise`) and re-render the same HTML; never create a second folder for it, and tell the user the single HTML path to open.

**Project plans.** For a Luz-Project project (`tech_plan.py new --project <状态根>` or `LUZ_PROJECT_ROOT`; the state root is the Luz-Project session's `raw\`, its `project.json` → `deliver_root` is the project folder, an older project without it keeps results in its project root) the plan page is written to the project's `docs\02-产品开发\NN-名称.html`, code to the project's implementation folders (`src`, `test`, `infra`, `config`), and the session root keeps only `raw\` and a summary page that lists the page's project path. The project folder holds results only: research, rule cards, evidence, `project.json`, ledgers and backups stay in `raw\` or the state root. `submit` and `check --stage delivery` run `check_output_layout.py session <会话目录>` (`--project-linked` for a project plan); `check_output_layout.py project <项目目录>` checks the project folder.

Edit `raw/plan.json`, then re-render; never hand-edit the HTML. The page opens with the conclusion, then **系统功能：基础功能 + 定制功能** — the base features every system of this type needs (login, profile editing, orders, coupons, refunds, user management… from the standards baselines, each marked included or not applicable) followed by this project's custom features — then research, design, architecture and the rest. `tech_plan.py migrate-layout` moves plans from the older flat layout.

### Lifecycle

1. **Create the draft immediately**, before reading widely or changing anything:

   ```powershell
   python -X utf8 scripts/create_tech_plan.py "健身房下单小程序技术方案" --mode implementation `
     --project-type miniprogram,admin,backend --archetype booking --modules face
   ```

   It also saves the rule cards for the mode and project types into `raw/00-rules/` (调用协议 step 2); read them before step 2. Modes: `implementation`, `review`, `diagnosis`, `analysis`, `operations`. Project types: `miniprogram`, `admin`, `mobile`, `backend`, `agent` (a mini-program or admin project also includes `backend`). `--archetype` (`mall`, `food`, `booking`, `membership-store`, `saas-admin`) adds that kind of system's modules, comparable open-source systems and system-level searches; add launch modules (`deploy`, `compliance`, `legal`, `license`, `design-integration`) when the task goes to production. Module IDs: `references/standards.json` → `modules`.

2. **Check the knowledge base, then research with Luz-Crawl — the whole system.** A new plan already contains the fresh sources and facts in `knowledge/` for its modules; research only fetches what is missing or past its review period, and every newly read source is written back. Read `references/research.md` (what must be researched per mode, the baseline security and operations tracks, thresholds, source tiers), then run `python -X utf8 scripts/tech_plan.py research NN --run --batch 15 --pause 6` in the background. Findings go into the plan's 安全与规范 and 上线、运维与合规 chapters as concrete settings with `[S#]`. If Luz-Crawl is unavailable, stop and tell the user; implementation research is skipped only with explicit user consent (`--skip "原因" --user-consent`).

3. **Read the system design and the existing code.** When the user already has a Luz-System session for this product, read its architecture and function list so the plan's modules, APIs and tables match it; for an existing system, read the repository, its conventions, tests and current behaviour. Search `record_experience.py search` and `experience/INDEX.md` for verified reusable logic. The frontend address itself is registered after approval (step 9).

4. **List the custom features** — everything the user asked for beyond the base features: `tech_plan.py feature NN --name "人脸入场" --desc "会员刷脸入场，可用会员码替代" --priority P0 --module face` (modules named here join the plan and its checklist). A plan with none records `--none "原因"`.

5. **Reuse standard modules, design only what is custom.** The backend library (`backend/`, catalog `references/standard-modules.json`, overview `backend/MODULES.md`) already holds complete, tested modules (login, admin permissions, WeChat Pay, orders, after-sales, membership, stored value, coupons, lottery, notifications, shared foundation). A new plan lists the standard modules it uses in `standardModules` and renders one table — module, what it covers, this project's values, deviations — instead of repeating their design. Set values and record deviations with `tech_plan.py standard NN --module order --set ORDER_PAY_TIMEOUT_MINUTES=10 --deviation "不支持余额支付"`; a deviation that changes behaviour is implemented through the module's 定制点 (MODULE.md §13), never by editing its rules. Only modules with no standard module (for example face, iot, access-control, booking, store, report) get a detailed chapter from `references/module-specs/` (功能说明, 业务流程, 页面与输入, 接口, 结果与页面跳转, 数据表, 状态流转, 异常与边界); adapt each and replace it with `tech_plan.py spec NN --file adapted.json`. `standard NN --sync` adds standard modules for modules added later and drops copied specs they replace (older plans). Every table a custom module writes must be defined (format: `references/module-specs/README.md`).

6. **Complete the plan** in `plan.json`. Start business modules from the pattern documents the plan lists and the reusable function logic in `references/function-catalog.json`; adapt them to what research found and state deviations. Flows that end in payment, submission or asynchronous work define their result contract from `references/result-patterns.md`. Fill the “上线、运维与合规” section: qualifications and filings, agreements, environments and deployment, launch checklist. Replace every `todo` block; mark each checklist item (`tech_plan.py mark NN PAY-005 --status planned --note "做法"`, or `n/a` with a reason); record questions only the user or merchant can answer as decisions (`tech_plan.py decide NN D1 --question … --option … --blocking`). Then `tech_plan.py render NN`.

7. **Submit for review**: `tech_plan.py submit NN`. It refuses while a section is incomplete, research is below threshold, custom features are not listed, a MUST rule is unhandled, a `[S#]` reference is missing, a rule card in `raw/00-rules/` is missing or out of date, or 采用的规则 (`tech_plan.py rule`) or 本次沉淀 (`tech_plan.py sediment`) is empty; a frontend plan without a frontend address only gets a reminder. Give the user the HTML path and the open decisions.

8. **Approve only on the user's explicit approval**: `tech_plan.py approve NN --note "用户原话"`. Never approve on the user's behalf, from silence, or from an earlier approval of a different plan. Blocking decisions must be decided first.

9. **Get the frontend address, then gate.** After approval, ask the user for the frontend address — the Luz-System session folder (`D:\Codes\skill输出\Luz-System\NNN-项目`) and, when frontend code already exists, its directories — and register it: `tech_plan.py design NN --session <会话目录> [--frontend <小程序目录> --frontend <后台目录>]`. The session must have architecture, system design and prototype approved and unchanged; without one, send the user to **$luz-system** first. A backend-only task records `--skip "原因"`. Then run `tech_plan.py gate NN` before the first change and before each later batch: it fails if the plan is not approved, was changed after approval, or (frontend projects) has no registered, approved frontend address.

10. **Revise, never drift**: `tech_plan.py revise NN --note "变化与原因"`, update, re-submit, re-approve before building the changed part.

11. **Deliver with evidence and grow the knowledge base**: mark items `done` with `--evidence`, record this build's note in 本次沉淀, pass `tech_plan.py check NN --stage delivery` (it also checks the rule cards, 采用的规则 and a note confirmed since approval), complete the launch checklist, and record every reusable conclusion from this task's research as a fact: `python -X utf8 scripts/knowledge.py fact --kind law|platform|feature|practice|pitfall --topic … --statement … --source <URL 或 KS-编号> --module …`.

Read-only modes do not need approval to run but still create the plan and record findings. `operations` needs approval. Convert an older HTML-only plan with `tech_plan.py adopt NN --mode …`. If a plan cannot be created, researched, or completed, stop and report the blocker. Build order after `gate` (vertical slices, contracts first, tests for failure, concurrency and permissions) and the gate of each stage are in `WORKFLOW.md`.

### Plan pages follow the Luz Design output rules

Every HTML Luz Dev generates (plan pages, `references/{standards,function-catalog,dev-checklist}.html`, `knowledge/index.html`) is a Luz Design reading page (a plan page is also the session summary page: `lang="zh-CN"`, zoom not locked): the first visible line is the title, sections follow directly, light surfaces, one accent colour, one font family, Markdown-style text levels (body 18 px desktop, 16 px phone, headings 1–6; Luz Design `file-design.html` “网页文件 › 排版参数”), centered container, no application shell (sidebar, top bar, breadcrumbs, footer). The page holds content only — conclusions, features, architecture, interfaces, data, rules and how this project meets them, launch, tests. Process information stays in `raw/plan.json` and the conversation, never in rule notes or content: sources and research counts, approval state and hashes, revisions, timestamps, file paths, and open decisions (ask the user there).

`tech_plan.py submit` runs Luz Design's own checker (`$LUZ_DESIGN_ROOT/scripts/check_document.py`, used read-only) on the page; any ERROR blocks submission. After it passes, still apply Luz Design's deletion test to every visible element. Luz Dev never edits the Luz Design or Luz-Crawl skills.

Colour tokens come from the paired Luz Design theme file at every render (theme `ai-agent`, bundled snapshot as fallback); the page style is `assets/shared/luz-reading.css`.

Headings are numbered when rendered (2, 2.1 …). A plan with more than eight sections gets a light contents list after the body, on the right of wide screens and hidden on narrow ones. Plan content blocks: `p`, `h3`, `list`, `table` (`dense` for number-heavy tables), `callout`, `cards`, `kv`, `code`, `svg` (scripts and event attributes are rejected), and `todo` (blocks submission). Inline text supports `` `code` ``, `**bold**` and `[text](https://…)`; `[S#]` source markers stay in the data and are not shown.

Luz Dev depends only on Luz Design's `SKILL.md`, its theme file and `scripts/check_document.py`, not on its internal layout; how the paired packages are found (`--design-root`, `LUZ_DESIGN_ROOT`, `--crawl-root` …) is in `references/index.md`. Approved design sessions come from Luz System (`D:\Codes\skill输出\Luz-System`).

## Frontend: integrating Luz System

Read `references/design-integration.md`. In short:

1. `design_intake.py inspect <会话> --require architecture,system_design,prototype` — approvals and SHA-256 must match (the session folder or its `raw\`; all Luz System layouts are read). A platform demo session (`approval_mode authorization`, signed once before generation) is for sales only and is refused; development starts from a session approved stage by stage.
2. `design_intake.py bind <会话> --out <项目>/packages/contracts/design-bindings.json` — one row per action (`A-`), entity (`D-`), integration (`I-`), page (`P-`); fill API routes together with the OpenAPI contract.
3. Build the production pages from the approved prototype: keep `data-page-id` / `data-action-id`, replace every fixture with real API data, implement every state, use design tokens.
4. `design_intake.py check <绑定表> --frontend <apps/miniprogram> --frontend <apps/admin>` — 100% action and page coverage, no prototype data or mock imports, no undesigned actions.

Changing a user-visible flow, permission rule or hierarchy goes back to Luz System first (INT-003).

## Launch: operations, qualifications, agreements

| Area | Read | Templates |
|---|---|---|
| Environments, deployment, HTTPS, monitoring, backups, rollback, mini-program release | `references/operations.md` | `assets/deploy/` (Compose, Nginx, env example, backup script, `LAUNCH-CHECKLIST.md`) |
| Qualifications, filings, platform category, payment merchant, graded protection, licences | `references/compliance.md` | `config/third-party-licenses.md` in the project |
| User terms, privacy policy, mini-program privacy guide, face consent, prepaid-card terms, consent records | `references/legal-documents.md` | texts with Luz-Writing from `assets/legal/`; backend module `backend/27-legal` |

Qualifications and filings take time and are done by the merchant: list them in the plan in the first week. Agreement texts are drafted from templates and confirmed by the merchant (lawyer review recommended); Luz Dev implements versioning, consent records, re-consent and withdrawal, and does not make legal judgements for the merchant. Facts about regulations and platform rules must come from official pages read in this task's research.

## Standards

`references/standards.json` holds the rules (`MUST` / `SHOULD`, platforms, modules, requirement, why, do / don't, verification, sources) and feature baselines per project type. Each implementation or operations plan automatically receives every applicable rule as its checklist and the baselines for its project types (the domains are listed in the file).

To add or correct a rule: edit `references/standards.json` (source + check date for external facts), run `python -X utf8 scripts/build_standards.py`, then `tech_plan.py render NN --sync` for open plans.

## Routing

Every target — research, business logic, payment, frontend per platform, backend, module catalog, result pages, operations, config and logging, qualifications, agreements, agents, architecture, quality, standards — has one row in `references/index.md` naming what to read next. Read only what the task needs.

## Engineering rules

The full, verifiable list is `references/standards.json`. The rules that shape every design:

- Production pages show real backend data only; distinguish written, run, tested, and verified-in-production.
- The approved Luz System experience is the contract: preserve its IDs, flows and permissions; go back to Luz System before changing them.
- API contracts are versioned and explicit: one OpenAPI 3.1 file exported from the implementation and diffed in CI, errors in the Luz envelope (RFC 9457 problem details on request), deprecations announced with headers, lists paginated stably with caps (`references/api-design.md`); frontend clients are generated from the same OpenAPI.
- Authenticate by default, check resource ownership on the server, validate input, rate-limit, and log without secrets or personal data.
- Money is integer minor units priced on the server; inventory, seats, balances and coupons change through conditional atomic updates with a release path and a ledger.
- State changes go through `luzback.StateMachine`; consequential writes are idempotent; side effects after a commit go through the outbox; transactions never call external services.
- Payment success comes only from a verified callback or an active query.
- Personal data needs a stated purpose and consent with records; face recognition is never the only option; agreements are versioned and re-consented after material changes.
- Production runs HTTPS only, with monitoring, backups that have been restored, and a rehearsed rollback.
- Secrets live in a secret store or restricted files, never in source, logs, screenshots or prompt-visible files.
- Front-end texts and display settings (order and visibility of home modules, display switches) come from the backend and are maintained in the admin; keys the merchant must not change stay on the backend, out of the admin (module spec `content`, MP-006, ADMIN-005).
- Runtime parameters live in validated config files the server hot-reloads, not in admin pages; logs are one-line JSON with shared fields and trace ids, free of secrets, never block a request, and are kept centrally for the legal periods (`references/config-logging.md`).
- Agent platform: the model only decides and the program runs; queues, schedules, risk alerts, rules, workflows and knowledge retrieval follow `references/agent-foundation.md` (amounts and scores come from a deterministic rule service, never the model; workflows cannot widen permissions).
- Documents handed to users, merchants and clients are formal PDFs written complete in themselves, without reference to other files; HTML pages are for developers (`references/document-standards.md`).
- Done means verified in the target environment, including failure, repeat, concurrency, permission and dependency-outage behavior.

## Platform defaults

Use the project's approved stack when one exists. For greenfield Luz work:

- Mini-program: native WeChat Mini Program; controls are real components of one library (TDesign Mini Program preferred), themed with Luz Design tokens.
- Admin: Vue 3, Vite, TypeScript, Pinia, Vue Router, Element Plus, ECharts; controls are real library components, themed with tokens.
- Mobile app: Flutter; React Native when the team works in TypeScript; native when platform constraints require it.
- Backend: FastAPI, SQLAlchemy 2, Alembic, PostgreSQL, Redis, OpenAPI.
- Agent: LangGraph and Pydantic on the agent foundation's fixed pipeline — SSE with queueing and resume, tool contracts, approval, limits and evaluation.
- Deployment: Docker Compose behind Nginx on a cloud server with an ICP-filed HTTPS domain (`assets/deploy/`).

## Project structure

```text
<project>/
  apps/
    miniprogram/        # from the approved Luz System session
    admin/
    mobile/
  services/
    backend/
    agent/
  packages/
    contracts/          # openapi.yaml, design-bindings.json, generated clients
    ui-tokens/          # from Luz Design
  infra/
    deploy/             # from assets/deploy/
    migrations/
  config/
    runtime/            # base.toml + dev/staging/prod.toml, hot-reloaded runtime parameters (config-logging.md §2)
    <env>.md            # per-environment list: items, purpose, how to obtain and verify; secrets only by location
    third-party-licenses.md
  legal/                # agreement sources and published versions
  docs/                 # Luz-Project projects: 01-需求对接, 02-产品开发 (NN-名称.html), 03-验收交付, flat
  README.md
```

Omit unused targets. Keep runtime secrets outside the repository; research, rule cards, evidence and working notes stay in the session `raw\`.


## Skill registration

The seven Luz skills (luz-project, luz-system, luz-design, luz-dev, luz-ops, luz-writing, luz-crawl) are junctions in `D:\Codes\skills`, which `~/.claude/skills` and `~/.codex/skills` point to. Luz Dev reads their files and runs their scripts but never edits them. `python -X utf8 scripts/register_skills.py --check` reports the junctions and the routing block in `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`; without `--check` it creates missing junctions and rewrites an outdated block.

## Knowledge base

`knowledge/` keeps everything research found so the next project starts from it instead of searching again:

| File | Holds |
|---|---|
| `knowledge/sources.json` | every page read: normalized URL, title, tier, kind (法律法规 / 平台文档 / 开源实现 / 功能做法 / 工程实践 / 踩坑记录), modules, check date, a one-line summary in our own words |
| `knowledge/facts.json` | conclusions distilled from sources, each citing them, with modules and the rules that use it |
| `knowledge/queries.json` | searches already run and their outcome |
| `knowledge/index.html` | searchable page (`knowledge.py build`) |

Review periods: laws 365 days, platform documents 90, open-source 180, practice 365; stale entries are re-read by the next research run (`knowledge.py stale`). Search before planning: `knowledge.py search 退款`, `knowledge.py for-modules payment refund`. Only public information belongs here. A fact that becomes a general rule is promoted into `references/standards.json` and lists that rule in `usedBy`.

## Experience and continuous learning

Search `experience/INDEX.md` and `knowledge/` before designing. Use verified records and assets when their applicability and tests match; treat candidates as observations.

Knowledge flows one way: **experience record (evidence) → verified → standard rule, pattern, or catalog entry.** A general lesson (platform limit, security requirement, failure mode, launch blocker) becomes a rule in `references/standards.json` with its source and check date; reusable module logic becomes a pattern with tested code and a catalog entry (`python -X utf8 scripts/build_function_catalog.py`).

Every call leaves a note (section 每次调用后沉淀, the mandatory part). A task that produced a reusable method, a failure analysis or evidence worth keeping also gets a full record:

```powershell
python -X utf8 scripts/record_experience.py record --key payment-callback-idempotency --title "支付回调幂等处理" --task-mode implementation --plan "D:\Codes\skill输出\Luz-Dev\006-健身房下单小程序\006-健身房下单小程序.html" --summary "使用持久化事件标识过滤重复回调。" --tag payment --tag idempotency
python -X utf8 scripts/record_experience.py promote EXP-0001 --evidence "test:test_payment_callback_replay"
```

Records begin as `candidate`; promote only with tests, production evidence, or explicit user confirmation; `deprecate` with a reason and replacement. Never promote credentials, merchant data, volatile prices, or unverified code.

Every record has a topic `key`; recording a key that an active record already uses **updates that record in place** (merged evidence and tags, the old summary kept once as `previous`, status back to `candidate` unless verified) instead of adding a second EXP number. At most 120 active records; above that the least valuable candidates are deprecated automatically.

## 每次调用后沉淀

Mandatory for every call, including reviews, diagnoses and blocked tasks: **every call writes or confirms at least one note and lists its key in the plan's 本次沉淀**, and the plan gates check it. One store, `experience/notes.json`, with the same shape and commands in Luz-System, Luz-Design, Luz-Dev and Luz-Writing:

- **Start:** `python -X utf8 scripts/record_experience.py search <关键词> [--kind preference|lesson|fact]` and apply what matches (the rule cards already list every preference and the matching lessons).
- **Before finishing:** `python -X utf8 scripts/record_experience.py note --kind preference|lesson|fact --key <主题> --text "<一句话原则>" [--why "<依据>"]`, then `python -X utf8 scripts/tech_plan.py sediment NN --key <主题>` (本次沉淀, `raw/plan.json` → `sediment`). What to record, at least one per call:
  - preference — what the user newly stated or corrected;
  - lesson — a rule correction, a pitfall, a problem a check did not catch and the right way;
  - fact — an approach that worked (pattern, module parameter, deployment or platform setting), research sources and scope (which sites or documents were useful or useless, the search terms), parameters that mattered;
  - an existing note used again — write the same key again to confirm it (`uses` +1) instead of adding a duplicate; a conflicting one is rewritten under its key and the old text is kept as `previous`.

  The general principle, not task trivia. `submit` refuses a plan whose 本次沉淀 is empty, names a key not in `notes.json`, or names one last confirmed before the plan's creation day; `check NN --stage delivery` also needs one confirmed on or after the approval day — the research-and-plan call and the build-and-launch call each leave their own note.
- **Fields:** `key`, `kind`, `text`, `why` (optional), `uses`, `first_seen`, `last_confirmed` (YYYY-MM-DD), `previous` (`{text, replaced_at}`, only after a replacement).
- **Replace, never pile up:** the same key replaces the text (one `previous` kept, `uses` +1); the same statement under another key confirms that note. Caps: preference 60, lesson 120, fact 120; over a cap the fewest uses, then the oldest confirmation, go first. `list [--kind]` shows notes; `prune` enforces caps and lists notes unconfirmed for 180 days; `check` fails on duplicate keys or statements, missing fields, overflow and private data.
- **Public repository:** no phone numbers, emails, WeChat IDs, user-home paths, credentials, personal or client names; `note` refuses them.
- **Tests and rehearsals only:** `LUZ_EXPERIENCE_STORE=<path to a notes.json>` points `note`, `list`, `search`, `prune`, the rule cards and the 本次沉淀 gates at that file for the whole process and leaves the skill's own notes and catalog untouched; the gates print a reminder while it is set. Real deliveries never set it, because the skill learns only from its own store. A program calling the skill for clients writes generic notes only, searches first, confirms an existing key rather than adding one, and never records client context.

Here also: `search` without `--kind` (or with `--kind record`) also returns matching EXP records; a rule correction also goes into `references/standards.json`; sourced research conclusions go to `knowledge/` (`knowledge.py fact`) and long task write-ups with evidence to `record`; `prune` also deprecates active records above 120; `validate_skill_package.py` runs `check`.

## Validation

```powershell
python -X utf8 -m pytest tests -q
python -X utf8 scripts/context.py check
python -X utf8 scripts/module_specs.py check
python -X utf8 scripts/knowledge.py check
python -X utf8 scripts/build_standards.py
python -X utf8 scripts/build_function_catalog.py
python -X utf8 scripts/validate_skill_package.py
cd backend; python -m pytest -q
python -m pytest -q ../agent
```

Use the project's own test commands as primary evidence. External services are tested with isolated accounts and sandbox or small real transactions.


## Project mode handoff

When `LUZ_PROJECT_ROOT` or an explicit `luz-project` context is present, follow `references/project-handoff.md` (card `project-handoff`): receive the approved architecture, UI handoff and client data through `project.py context <项目> <阶段> --skill luz-dev`, write results to the project folder (`deliver_root`: pages in `docs/02-产品开发/`, code in `src/`, `test/`, `infra/`, `config/`), keep everything else in `raw\`, register through `luz-project`, and hand the OpenAPI contract, FN-ID tests and restore evidence to Luz-Ops (it registers `passed`, Luz Dev never does). Without project context, keep the one-plan-per-call standalone workflow.

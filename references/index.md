# Luz Dev reference index

Start with `SKILL.md` (调用协议 and Lifecycle), then open only the references the task needs. This is the one routing table of the skill.

## Paired Design package

The Design package is resolved by `--design-root`, then `LUZ_DESIGN_ROOT`, then the default `../Luz-Design`. Luz Dev depends only on a stable contract, because Luz Design reorganises its internals between releases:

| Need | Where |
|---|---|
| The skill itself (visual standards and page layout) | `$LUZ_DESIGN_ROOT/SKILL.md` |
| Theme tokens for generated pages | `references/themes.json` inside the Design package (older layouts are found automatically) |
| Approved designs to implement | Luz System session folders in `D:\Codes\skill输出\Luz-System` (`NNN-项目/raw/99-delivery/MANIFEST.json` and `APPROVALS.json`; earlier sessions with `99-delivery/` at the root are read too) |
| How to consume a session | `references/design-integration.md` + `scripts/design_intake.py` |

## Dev routes

| Need | Read next |
|---|---|
| Every call starts here: the rule card for the task kind (preferences, lessons, rule text, tools, checks) | `python -X utf8 scripts/context.py list` → `context.py <kind>`; cards defined in `references/cards.json` |
| Technical plan lifecycle (create, research, submit, approve, gate); output folders `skill输出\Luz-Dev\NNN-主题\` (`raw\` plus the plan page) | `SKILL.md` → `scripts/tech_plan.py` |
| Project mode: client data from Luz-Project's state root in (`features.json`, `intake.json`, change ledger), plan page and code into the project folder, evidence for Luz-Ops out | `references/project-handoff.md` (card `project-handoff`) |
| Documents handed to users, merchants and clients: technical plan statement, agreements, privacy policy, deployment and operations notes (formal PDF) | `references/document-standards.md` + `scripts/formal_doc.py` (card `client-documents`) |
| API contract, errors (RFC 9457), idempotency, pagination, versioning and deprecation; data modelling, isolation levels, online migrations | `references/api-design.md` (card `backend-module`) |
| Research with Luz-Crawl | `references/research.md` + `references/research-sources.json` |
| Module detailed design: page inputs, APIs, result pages, data writes, tables and fields per module | `references/module-specs/README.md` |
| Business-logic patterns (orders, inventory and oversell, pricing, coupons, wallets, bookings, after-sales, flash sales, jobs, cache, multi-store, access control) | `references/patterns/README.md` → the module's pattern; reference code `backend/07-inventory`, `08-order`, `10-after-sales`, `13-reservation`, `15-recharge`, `16-coupon`, `17-campaign` |
| Security and feature standards | Agents: `references/standards.json`; humans: `references/standards.html` |
| WeChat Pay, refund, reconciliation | `backend/09-wechat-pay/MODULE.md` (rules `PAY-*`, `RFD-*`; code `wechat_pay/apiv3.py`) |
| Frontend from Luz System | `references/design-integration.md` + `scripts/design_intake.py` |
| Operations and launch | `references/operations.md` + `assets/deploy/` |
| Runtime config files and logging | `references/config-logging.md`; module spec `config`; skeleton `luzback/config.py`, `luzback/logging.py` |
| Front-end texts and display settings maintained in the admin | module spec `content` (`references/module-specs/content.json`) |
| Qualifications, filings, licences | `references/compliance.md` |
| Agreements and consent | `references/legal-documents.md` + `assets/legal/` + `backend/27-legal` |
| Mini-program implementation | `references/miniprogram.md` |
| Admin implementation | `references/admin.md` |
| Mobile app implementation | `references/mobile-app.md` |
| Backend, API, or data | `backend/SPEC.md` → `backend/MODULES.md` → selected `backend/NN-name/MODULE.md`; module, API and migration change rules in `references/implementation-architecture.md`; catalog `backend/API.md` |
| Module logic or reusable function design | Agents: `references/function-catalog.json`; humans: `references/function-catalog.html` |
| Completed-flow result pages | `references/result-patterns.md`; catalog module `result-flow` |
| Catalog maintenance | Canonical JSON -> `scripts/build_function_catalog.py` -> generated HTML |
| Standards maintenance | Canonical JSON -> `scripts/build_standards.py` -> generated HTML |
| Reading-page text hierarchy (body 18 px desktop, 16 px phone, heading levels 1-6) | `assets/shared/luz-reading.css`; its `luz-md-type` block is a copy of Luz-Design `references/md-type.css`, never edited here: run `py -X utf8 D:\Codes\Luz-Design\scripts\sync_md_type.py --only Luz-Dev --write`, then rebuild `build_standards.py`, `build_function_catalog.py`, `build_checklist.py` and `knowledge.py build`. Rule: Luz-Design `references/file-design.html` "网页文件 › 排版参数" |
| Intelligent agent service (canonical spec: pipeline, contracts, limits, checklist) | `references/agent-foundation.md` → `agent/README.md` (code gaps) → `agent/backend/SPEC.md`; protocol `agent/shared/protocol.md` |
| Agent platform: run queue, concurrency, fairness, model rate limits | `references/patterns/queue-concurrency.md` (card `agent-queue`) |
| Agent platform: configurable schedules, scheduled agent runs (identity, snapshot), misfire, DST | `references/patterns/scheduler.md` (card `agent-scheduler`); business scan jobs `references/patterns/jobs.md` |
| Agent platform: risk alerts, human-in-the-loop, resume payload | `references/patterns/alerts-hitl.md` (card `agent-alerts`) |
| Agent platform: rule engine, performance and bill calculation, rule-config tools | `references/patterns/rules-engine.md` + module spec `rules` + `agent/14-rules` (card `agent-rules`) |
| Agent platform: visual workflow (Coze / Dify style) DSL, validation, executor, versions | `references/patterns/workflow-engine.md` + `agent/13-workflow` (card `agent-workflow`) |
| Agent platform: multi-agent collaboration back end | `references/patterns/multi-agent.md` (card `agent-multi`) |
| Agent platform: knowledge base back end, permission-aware retrieval, hit test, miss feedback | `references/patterns/knowledge-base.md` + `agent/05-knowledge` (card `agent-knowledge`) |
| Console contract these back-end specs implement | Luz-System `references/platform-console-design.html` (read-only; field mapping tables at the end of each pattern) |
| Example map from mini-program modules to backend modules and APIs | `references/api-bindings.md`; the project's own map is `packages/contracts/design-bindings.json` |
| Architecture decisions | `references/implementation-architecture.md` |
| Quality and release | `references/quality.md` + `references/operations.md` (release order, rollback) |
| Handoff intake and deviations | `contracts/HANDOFF.md` |
| Implementation evidence | `contracts/IMPLEMENTATION-RECORD.md` |

## Resolver overrides

Luz-Crawl is resolved by `--crawl-root`, then `LUZ_CRAWL_ROOT`, then `../Luz-Crawl`.

```powershell
python -X utf8 scripts/validate_skill_package.py --design-root "D:\Codes\Luz-Design"
$env:LUZ_DESIGN_ROOT = "D:\Codes\Luz-Design"
python -X utf8 scripts/validate_skill_package.py
```

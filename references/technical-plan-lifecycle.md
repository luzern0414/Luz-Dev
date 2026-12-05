# 技术方案生命周期

阶段检索与依据见 [evidence-policy.md](../../Luz-Crawl/references/evidence-policy.md)。

## 会话与方案

每次涉及项目的调用（实现、审阅、诊断、分析、解释、运维）只有一份技术方案。非项目查询读规则卡和[《前后端工程设计与实施规范》](project-engineering.html)的适用章节后直接答复。

```text
E:\Skill输出\Luz-Dev\
  001-健身房管理系统\
    001-健身房管理系统.html   给开发和审批人看的方案页，同时是会话汇总页；给商户或客户的版本是同级的正式 PDF（document-standards.md）
    raw\                    plan.json（唯一数据源）、00-rules\ 规则卡、00-crawl\ 前置检索记录、调研输入与日志、design-intake.json、BRIEF.md、旧版页面
```

- **一个任务一个目录。** 新请求取下一个三位序号建 `NNN-主题`：已有最大序号加一，旧的两位序号 `NN-主题` 计入并照常可读，命令里写 `6`、`06`、`006` 都能找到。同一请求的后续消息用 `tech_plan.py revise` 改原方案并重渲染同一个 HTML，不建第二个目录；只告诉用户这一个 HTML 路径。
- **数据在先。** 只改 `raw/plan.json`，再 `tech_plan.py render NN`，不手改 HTML；页面内容与版式见 `engineering-rules.md` 的“方案页面”。`tech_plan.py migrate-layout` 迁移旧的平铺方案。
- **项目方案。** Luz-Project 项目用 `tech_plan.py new --project <状态根>` 或 `LUZ_PROJECT_ROOT`，状态根是 Luz-Project 会话的 `raw\`。方案只是留在本技能会话里的工作方案，不往项目 `docs\` 写文件；`tech_plan.py approve` 在项目任务里拒绝，用户在 Luz-Project 逐个批准 `docs\` 文件，开发门禁以 `project.py gate <项目> implementation` 为准；代码进项目的 `src`、`test`、`infra`、`config`。分工与命令见 [project-handoff.md](project-handoff.md)。
- **目录检查。** `submit` 与 `check --stage delivery` 运行 `check_output_layout.py session <会话目录>`；项目目录用 `check_output_layout.py project <项目目录>` 检查。

## 步骤

1. **建方案。** 发布任何方案内容之前先建会话：

   ```powershell
   python -X utf8 scripts/create_tech_plan.py "健身房下单小程序技术方案" --mode implementation `
     --project-type miniprogram,admin,backend --archetype booking --modules face
   ```

   它把该模式和项目类型对应的规则卡存进 `raw/00-rules/`：`--card <kind>` 可重复指定，tech-plan 总会写入，之后用 `context.py <kind> --session <方案目录>` 补卡。读完全部规则卡再做第 2 步。模式：`implementation`、`review`、`diagnosis`、`analysis`、`operations`。项目类型：`miniprogram`、`admin`、`mobile`、`backend`、`agent`，小程序或后台项目自带 `backend`。`--archetype`（`mall`、`food`、`booking`、`membership-store`、`saas-admin`）加入该类系统的模块、同类开源系统和系统级检索；要上线的任务加上线模块 `deploy`、`compliance`、`legal`、`license`、`design-integration`。模块 ID 见 `references/standards.json` → `modules`。

   `new` 与 `adopt` 只生成真实 `dev-technical-plan` 模板的中性调研骨架；默认章节、规则清单和用户传入的摘要只在 raw 数据里准备，不当作已调研方案发布。正式的 `write_pages`、`save_plan`、`render` 都校验 technical-plan 阶段的 Crawl 记录和准确模板，并登记最终输出哈希；批准、开发和交付检查在改写前复核现存页面。

   查阅 `engineeringReference` 后按[工程工作模板](../assets/project-template/README.md)登记，新建、转入及修订均适用。

2. **按功能提出技术问题并核验本阶段依据。** 读 `references/research.md`，带上目标版本、备选实现和失败点。新的实施方案在 `technical-plan` 真实搜索，商业项目在 System 主持的 `design` 记录中补齐技术问题、原文和采用位置。同一次需求使用同一个 Crawl 任务目录。按共享合同完成 `run → 读正文 → conclude → check`。可直接登记同阶段已读原文，确有模块缺口时再用 `tech_plan.py research NN --run --topics <模块或主题> --task <同一任务目录>` 补查，结论带 `[S#]` 写进对应章节。知识库提供检索线索。开发和交付还核对独立方案的任务模式阶段或项目的 `implementation`。仅落实已确认的技术决定时，记下方案版本和实际代码、合同测试或当前构建结果作为本地依据。实施发现新平台限制、组件行为或失败方式时查证，再更新受影响部分。初始化和内部知识维护不递归启动检索。

3. **读系统设计和现有代码。** 用户已有该产品的 Luz-System 会话时，读它的架构和功能清单，让方案的模块、接口、表与它一致；已有系统则读仓库、约定、测试和当前行为。用 `record_experience.py search` 和 `experience/INDEX.md` 找已验证的可复用逻辑。前端地址在批准后登记，见第 9 步。

4. **列定制功能。** 基础功能之外用户要的每一项：`tech_plan.py feature NN --name "人脸入场" --desc "会员刷脸入场，可用会员码替代" --priority P0 --module face`，这里写到的模块会加入方案和核对表。没有定制功能记 `--none "原因"`。

5. **复用标准模块，只设计定制部分。** 后端库（`backend/`，目录 `references/standard-modules.json`，总览 `backend/MODULES.md`）已有完整且带测试的模块：登录、后台权限、微信支付、订单、售后、会员、储值、优惠券、抽奖、通知、共享基础。方案在 `standardModules` 列出采用的标准模块，渲染成一张表（模块、覆盖范围、本项目取值、差异），不重复它们的设计。取值和差异用 `tech_plan.py standard NN --module order --set ORDER_PAY_TIMEOUT_MINUTES=10 --deviation "不支持余额支付"` 记录；改变行为的差异走模块的定制点（MODULE.md §13），不改它的规则。只有没有标准模块的模块（如 face、iot、access-control、booking、store、report）才从 `references/module-specs/` 取详细设计章节（功能说明、业务流程、页面与输入、接口、结果与页面跳转、数据表、状态流转、异常与边界），改成本项目的内容后用 `tech_plan.py spec NN --file adapted.json` 替换。`standard NN --sync` 为后来加入的模块补标准模块，并去掉被它取代的旧复制设计。定制模块写入的每张表都要定义，格式见 `references/module-specs/README.md`。每项决定写明来源与边界。

6. **写全方案。** 在 `plan.json` 里完成：业务模块从方案列出的模式文档和 `references/function-catalog.json` 的可复用功能逻辑起步，按调研结论调整并写明差异；以支付、提交或异步处理收尾的流程，按 `references/result-patterns.md` 定结果合同；填“上线、运维与合规”章节（资质与备案、协议、环境与部署、上线清单）；替换每个 `todo` 块；逐条处理核对表，`tech_plan.py mark NN PAY-005 --status planned --note "做法"`，不适用写 `n/a` 和原因；只有用户或商户能回答的问题记为待决，`tech_plan.py decide NN D1 --question … --option … --blocking`。然后 `tech_plan.py render NN`。

7. **提交审核。** `tech_plan.py submit NN`。以下任一情况会被拒绝：章节不完整、调研不达标、没列定制功能、有未处理的 MUST 规则、缺 `[S#]` 来源、`raw/00-rules/` 的规则卡缺失或过期（规则页变了就重新生成并复查方案）、“采用的规则”（`tech_plan.py rule`）或“本次沉淀”（`tech_plan.py sediment`）为空。前端方案没有前端地址只给提醒。把 HTML 路径和待决问题交给用户。

8. **只在用户明确批准后记录批准。** `tech_plan.py approve NN --note "用户原话"`；项目模式用 `project.py approve --doc`，见 project-handoff.md。不代用户批准，沉默不是批准，另一份方案的批准不算数。阻断性待决问题先决定。

9. **拿到前端地址，再过门禁。** 批准后向用户要前端地址：Luz-System 会话目录（`E:\Skill输出\Luz-System\NNN-项目`），已有前端代码时加它的目录；登记 `tech_plan.py design NN --session <会话目录> [--frontend <小程序目录> --frontend <后台目录>]`。会话的架构、系统设计和原型都要已批准且未变；没有就请用户先用 **$luz-system**。纯后端任务记 `--skip "原因"`。第一处改动前和之后每一批改动前运行 `tech_plan.py gate NN`：方案未批准、批准后被改、或前端项目没有已登记且已批准的前端地址时不通过。

10. **只修订，不漂移。** `tech_plan.py revise NN --note "变化与原因"`，更新、重新提交、重新批准后再做变化的部分。

11. **带证据交付，并充实知识库。** 条目用 `--evidence` 标 `done`，把本次实现的经验登记到“本次沉淀”，通过 `tech_plan.py check NN --stage delivery`（它还检查规则卡、采用的规则和批准后确认的经验），完成上线清单，把本次调研得到的每条可复用结论记成事实：`python -X utf8 scripts/knowledge.py fact --kind law|platform|feature|practice|pitfall --topic … --statement … --source <URL 或 KS-编号> --module …`。

只读模式（review、diagnosis、analysis）不需要批准就能查，但仍要建方案并记录发现；`operations` 需要批准。旧的纯 HTML 方案用 `tech_plan.py adopt NN --mode …` 转换。方案建不了、调研不了或补不全时，停下并报告阻塞。`gate` 之后的构建顺序和各阶段门禁见 `WORKFLOW.md`。

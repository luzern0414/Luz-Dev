# Luz Dev 工作流

从已批准的设计到上线，每个阶段的产出和门禁：什么必须为真，评审者能检查什么证据。本文件是阶段门禁的唯一正文；调用顺序见 `SKILL.md` 调用协议，方案的命令与步骤见 `references/technical-plan-lifecycle.md`，项目模式的差异见 `references/project-handoff.md`。

## 0. 规则卡、检索、方案与批准

### 0a. 规则卡与经验

每次调用都要读规则卡及[《前后端工程设计与实施规范》](references/project-engineering.html)的适用章节，快速查询也适用。项目任务先建编号方案（`scripts/create_tech_plan.py` 或 `tech_plan.py new`），检索前读 `raw/00-rules/` 的卡和相应规范。方案骨架、素材模板和标准模块按卡和规范填写。用 `tech_plan.py rule` 在“采用的规则”登记所用规范章节的锚点、实施做法和验收方式。本次经验用 `tech_plan.py sediment` 记录。

**门禁**　`tech_plan.py submit` 与 `check --stage delivery` 核对当前规则卡、“采用的规则”和“本次沉淀”。新建及修订方案在提交、批准、开发和交付时都须有可定位的工程规范采用记录。规则卡过期时用 `context.py <kind> --session <方案目录>` 重新生成并复查。

### 0b. 检索

做法见 `references/technical-plan-lifecycle.md` 第 2、3 步和 `references/research.md`。项目模式下带阶段名的检查（如 `formal_doc.py` 的协议 PDF）经 `crawl_gate.py` 询问 Luz-Project 的 `crawl_expiry_waived`，只对已完成的阶段免去七天时效这一项。

**门禁：** 开始新实施方案或修订技术决定前，本阶段的有效记录必须有实际搜索。商业项目用 System 主持的 `design` 同批记录。按 [research.md](references/research.md) 逐项核对关键功能的官方版本、实现与故障分支，定点修复按已有合同、源码和回归证明。每个 `officialRequired` 模块有官方来源，方案外部事实带 `[S#]`。公开的 `write_pages`、`save_plan` 校验本阶段依据和准确的 `dev-technical-plan` 模板，生成的页面登记最终哈希。开发和交付还检查任务模式自身阶段的证据，项目开发检查 implementation 阶段证据。既有已确认的决定沿原记录，发现新风险或限制时补当前阶段。

### 0c. 方案

写法见生命周期第 4–6 步。每条适用的 MUST 规则标 `planned` 并写做法，或标 `n/a` 并写原因；每项必备的基础功能都在范围内；只有用户能回答的问题记为待决，阻断性的标出来。没有已批准设计的用户界面先交 `$luz-system`，方案不设计界面。

**门禁：** `tech_plan.py submit NN` 通过：无 `todo` 块和占位文字、调研达标、定制功能已列、无未处理的 MUST 规则、无悬空的来源引用、`raw/00-rules/` 的规则卡是当前版本、“采用的规则”已填、“本次沉淀”里有方案创建后写入或确认的经验。方案状态变为待审核。需要商户办理的资质与备案此时交给商户，因为耗时长。

### 0d. 用户批准

把方案页和待决问题交给用户。只在用户明确批准这份方案后记录，并引用原话：`tech_plan.py approve NN --note "…"`；阻断性待决问题先用 `tech_plan.py decide` 定下来。然后向用户要前端地址并登记：`tech_plan.py design NN --session <Luz-System 会话> [--frontend <目录>]`，纯后端任务记 `--skip "原因"`；提交前没有前端地址只给提醒。

**门禁：** 任何代码、数据、配置、部署或外部状态改动之前，以及之后每一批改动之前，`tech_plan.py gate NN` 通过。方案未批准、批准后内容变了、或前端方案没有已登记且已批准的前端地址时不通过。

**产出：** 已批准的 `NNN-主题/NNN-主题.html`、`raw/plan.json`、Luz-Crawl 证据、更新后的 `knowledge/` 和待决清单。项目方案同样留在会话里，不记方案批准：评审文件的路径和确认批次见本项目的上下文。

## 1. 架构与风险

沿用已确认并兼容的技术栈。按功能编号记录模块、数据归属、信任边界、外部依赖、依赖锁定文件、功能开关、迁移与降级。组件或 SDK 的变更要能指回目标版本的文档、可运行的试验、采用理由与替换条件。用 [前后端工程设计与实施规范](references/project-engineering.html) 查状态转换、界面性能、服务端分层、运行发布和组件配置，在每个功能下登记采用的规则、技术取值、目标组件版本与对应的异常验收。

**产出：** 写进方案的架构决定与风险；`assets/project-template/IMPLEMENTATION.md` 是会话 `raw/` 里工作笔记的骨架。

**门禁：** 每条核心流程都对应到组件、合同、数据负责方和测试策略。每种需要处理的失败写清发现方式、用户可见结果、补偿或人工去向及恢复后的对账条件。

## 2. 合同先行

并行实现之前，先定义或更新 OpenAPI、事件 schema、设计与平台 ID、错误码、权限码和功能开关。

模块设计按模块 ID 与功能 ID 从功能目录选条目，改成本项目的内容，不照抄路由和状态词。新确认的通用行为加进 `references/function-catalog.json`（唯一数据源），运行 `python -X utf8 scripts/build_function_catalog.py`，再检查生成的 `references/function-catalog.html`；它是通过 `check_document.py` 的 Luz Design 阅读页。

凡以支付、表单提交、状态变更、批量处理或异步处理收尾的流程，前端动工前先定结果合同：服务端状态与是否终态、结果页路由、表单未变时的行为、轮询与恢复动作、历史记录语义、脱敏后的展示数据。判定矩阵用 `references/result-patterns.md`。适用 JOB-003 时，同一合同包含任务受理、状态查询、执行恢复、结果读取、权限与保留期限。HTTP 应答、SDK 回调和客户端跳转都不是最终业务结果。

**产出：** `packages/contracts/` 与接口合同的变更。

**门禁：** 调用方与提供方能按同一份 schema 生成或校验；没有接口是照着未成文的响应实现的。

## 3. 纵向切片

把一个端到端结果贯穿所需的各层：

1. 数据与不变量
2. 业务行为
3. API 或本地应用服务
4. 界面状态与交互
5. 适用时的遥测与审计
6. 测试与视觉核对

**门禁：** 正常路径、非法输入、越权访问、重复请求、依赖故障和恢复都跑过。

## 4. 前端接入

前端体验来自已批准的 Luz System 会话，做法见 `references/design-integration.md`。

- `design_intake.py inspect --require architecture,system_design,prototype` 通过：批准与哈希一致。
- `design_intake.py bind` 生成 `packages/contracts/design-bindings.json`；每个动作绑定到一条 OpenAPI 路由、一次跳转、一个本地交互或一项平台能力；每个实体和集成都有对应。
- 从原型做生产页面，保留 `data-page-id`、`data-action-id`，每份夹具数据换成真实接口数据。
- 用令牌，不写死视觉数值。
- 先搭外壳、导航、认证和带权限的路由。
- 先做可复用组件，再重复标记。
- 实现每个适用的页面状态，保留深链或恢复后的状态。
- 结果页：替换历史里的已提交路由，按服务端状态重建，无效表单保持可编辑，处理中和失败的结果给出安全的恢复动作。
- 在真实设备尺寸、缩放、键盘、长内容和减少动态效果下核对。

**门禁：** `design_intake.py check <绑定表> --frontend …` 通过：覆盖 100%、无原型数据、无未设计的动作；上线页面与原型验收截图对照，没有未记录的偏离；没有页面缺少接口状态的行为。

## 5. 服务实现

按 `backend/SPEC.md` 的后端规则和选中的模块合同实现。事务边界与幂等写明。迁移从空库跑通。

**门禁：** 并发、重复投递、非法状态转换、鉴权、超时和回滚都有测试。

## 6. 智能体

遵循 `references/agent-foundation.md`，它 §17 的检查清单就是门禁证据。只注册已实现、在白名单里的工具。校验输入与输出，高影响动作要确认，循环和预算设上限，事实性结论给出来源，降级行为可预期。

智能体平台能力（运行队列与公平调度、计划与定时运行、风险预警、规则引擎与核算、可视工作流、多智能体、知识库）另读对应规则卡 `agent-queue`、`agent-scheduler`、`agent-alerts`、`agent-rules`、`agent-workflow`、`agent-multi`、`agent-knowledge`；`references/patterns/*.md` 里的测试清单是门禁证据，开发清单的 `platform` 阶段（PLT-01–PLT-09）列出它们。

**门禁：** 没有未确认就执行的高影响动作；重复确认不会重复写入；评测集记录通过率与回归；定时或事件触发的运行带 `run_as` 和权限快照，没有批准不执行 `write_high`；带金额的工具结果来自规则服务，不来自模型。

## 7. 集成验证

按目标运行适用的单元、合同、集成、端到端、无障碍、性能和安全检查。设计声称支持的依赖故障都要实际演练。

**门禁：** 要求的检查通过；失败项有负责人，并写明对发布的影响。

## 8. 发布准备与交接

按 `references/operations.md` 准备环境、发布脚本、迁移、监控、恢复与回滚，在预发验证并完成上线清单的开发项。资质与备案参考 `references/compliance.md`，协议机制参考 `references/legal-documents.md`。把生产发布所需的脚本、配置、证据和风险移交 Luz-Ops。

**产出：** 发布说明、健康检查、监控、`config/` 与 README，以及对应到设计 ID 的实现记录。核对表条目带证据标 `done`，本次实现的经验在“本次沉淀”里，`tech_plan.py check NN --stage delivery` 通过：规则卡是当前版本、“采用的规则”已填、有批准日当天或之后确认的经验。

**生产授权。** 项目模式在发布阶段依 [Luz-Ops 的生产发布动作门](../Luz-Ops/references/release-gates.md#生产发布动作门) 核对证据与 Luz-Project 的授权。独立任务在用户明确授权后执行指定的生产发布动作。生产环境的健康检查和业务验证在获准发布后按发布计划取证。

## 9. 经验记录与晋升

每次调用无论结果如何，都写入或确认至少一条经验并列进“本次沉淀”，规则见 `SKILL.md` 的“沉淀”。产生可复用做法、失败分析或值得保留的证据的任务，另写一条经验记录（`record_experience.py record`）：关联技术方案，记下决定和失败的尝试，列出可观察的证据，标出可复用的候选。

评审与分析记发现、方法、局限和证据；实现记变更的合同、测试、迁移结果、恢复行为和发布约束。

可复用的结论连同来源记进 `knowledge/`，给以后的检索提供线索；之后的每个业务阶段仍做自己的检索，内部知识维护不算另一个业务阶段。加进 `references/standards.json` 的通用规则保留来源和核对日期；重建规范页不等于项目有了当前证据。

**产出：** “本次沉淀”里的经验；需要时的 `experience/records/EXP-NNNN-主题.md`（同一 `key` 已有记录就原地更新）和更新后的 `experience/INDEX.md`；`knowledge/` 的新事实；新增或纠正的规范规则；不含敏感信息的可复用候选。

**门禁：** 候选经验不当默认规则用。晋升要有测试、生产证据或用户明确确认。可复用代码有来源、依赖、测试、用法示例、安全边界和局限。弃用的记录写明原因和替代。

## 变更回路

批准后范围变了：`tech_plan.py revise NN --note "…"`，更新方案，重新提交，批准后再做变化的部分。代码不偏离已批准的方案。

设计变更以新批准的 Luz-System 会话到达：重新 `design_intake.py inspect` 和 `bind`，列出受影响的动作、接口和数据，修订方案，再实现并测试。实现中发现平台限制时，把确切的限制和选项交回 Luz-System，再改用户体验。

任务改变已有行为时，重新检索以往经验，写新方案或追加修订，并用原主题 `key` 记录经验，让旧记录原地更新；确实是新主题才用新 key，被别的主题取代的旧记录用 `deprecate --superseded-by` 弃用。

## 项目模式

商业项目按[商业项目交接](references/project-handoff.md#商业项目)完成联合设计、原型与基线。下列技术阶段名沿用既有逐文件项目。已批准的 System 与 Design 产物和客户数据（状态根里的 `data/client/features.json`、已确认的 `intake.json`、变更台账）是技术方案的前提。流程、命令、文件顺序和内部步骤见 `references/project-handoff.md`；这里只列两个阶段的门禁。独立调用不创建项目目录，也不改项目已有的门禁。

**门禁（technical-plan）：** 每个在范围内的 FN-ID 都出现在追溯表里（页面或接口、表、配置、测试）；合同与规则集写的是客户改过的逻辑；没有未关闭的变更涉及本方案；`project.py gate` 通过。

**门禁（implementation）：** 用户批准技术方案文件后，按纵向切片实现，每个页面与动作 ID 绑定到接口或领域操作，每个功能 `project.py link FN-… --dev`，记录测试与偏离。把证据交给 `luz-ops`：OpenAPI 与错误码表、测试名带 FN-ID 的 JUnit 结果、迁移、恢复演练与监控证据、实现报告。Ops 把它们对应到验收清单；Luz Dev 不把任何检查登记为 `passed`。

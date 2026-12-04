# 多智能体协同：后端实现契约

适用：一个任务需要多个智能体分工——编排者拆解并派给执行者、按意图路由到专门智能体、把对话交接给另一个智能体、并行处理后汇总、由评审者检查产出。
默认立场（底座 §5 规则 6）：**单智能体工作流是默认**；只有子任务可并行、彼此独立、单个上下文装不下时才用多智能体。多智能体不是更聪明的同义词，它是更贵、更难排查、更容易越权的结构，必须用本文的上限、预算、权限和追溯把它框住。
参考代码：`agent/13-workflow`（`sub_workflow` 节点的深度上限与父子运行上下文、`loop` 上限、`approval` 中断）；本文契约的运行时放 `agent/07-graph`（待建）。
相关规范：AGENT-001、AGENT-016、AGENT-020、AGENT-022、AGENT-031；依据编号 E93–E96 见 `references/agent-foundation.md` §18。

## 1. 什么时候才用

| 复杂度（由低到高） | 用什么 | 说明 |
|---|---|---|
| 直接调用模型 | 单次结构化输出 | 分类、提取、改写 |
| 单智能体 + 工具 | 底座 §5 工作流（`plan ↔ run_tools`） | **通常是正确的默认**，设迭代上限防无限工具循环（〔E96〕） |
| 多智能体 | 本文 | 任务可大量并行、信息量超过单个上下文、需要不同的工具集或权限边界 |

选用条件（全部满足才批准）：① 子任务可以独立完成；② 并行或隔离能带来可测量的收益（时延、成本、正确率）；③ 方案里写明预期的 token 倍数与预算。成本事实：Anthropic 的多智能体研究系统里，单智能体约为普通对话的 4 倍用量，多智能体约 15 倍，只适合价值足够高的任务；需要共享上下文或依赖很多的任务不适合（〔E19〕〔E93〕）。门店业务助手默认单智能体。

## 2. 模式与契约

| 模式 | 用在 | 控制权 | 契约要点 |
|---|---|---|---|
| **编排者—执行者**（orchestrator–workers） | 任务需要动态拆分，如“核对 20 家门店本月绩效差异” | 编排者保持控制并拥有最终答案；执行者只返回结果 | `TaskSpec` / `TaskResult`（§4）；执行者无状态，只收到任务描述；结果是精简摘要，不是对话（〔E93〕〔E95〕：子智能体默认干净上下文，主管只看到最终输出） |
| **路由**（router） | 按意图分到专门智能体，如售后 / 订单 / 绩效 | 路由器每次请求都重新决定，自身无状态 | 路由由意图表（底座 §4）的 `allowed_tools` 与渠道 / 角色限定；低于置信度阈值不猜；路由结果写 trace |
| **交接**（handoff） | 对话交给另一个专门智能体（转人工也是一种） | 接收方成为当前活动智能体，直接对用户回复 | 交接本身是一次工具调用；交接参数用 Pydantic 校验；**权限在交接开始时检查**，失败直接报错；转交的历史按需过滤（〔E94〕`on_handoff` 抛错可阻止转交、`input_filter` 改写历史） |
| **并行汇总**（fan-out / aggregate） | 互不依赖的子任务，如同时查多个数据源 | 编排者并发派发，聚合器合并 | 并发上限；汇总要处理冲突结果（用规则合并或交给人，不让模型“折中”数字）；任一子任务失败不拖垮其余（§9） |
| **评审者**（evaluator / maker–checker） | 产出需要独立检查，如对账结论、客户回复草稿 | 评审者给通过 / 不通过与理由，产出者按理由修改 | 迭代上限 ≤ 2；评审标准来自程序给的清单，不由产出者自评；评审者没有写工具 |
| **顺序流水线**（sequential） | 固定的多步处理 | 程序按顺序调度 | 前一步输出先校验再传下一步，早期失败会向后传播（〔E96〕）；这其实是工作流，优先用流程引擎 |

不采用的模式：自由群聊（多个智能体自行轮流发言，无法给出确定的停止条件）；Magentic 式任务账本编排（收敛慢、可能停滞，〔E96〕）。需要“多人讨论”的场景用评审者 + 迭代上限替代。群聊类模式若确要使用，建议 ≤ 3 个智能体、必须有迭代上限和升级人工的兜底（〔E96〕）。

交接 vs 编排者：交接是“**换人接待**”（接收方直接面对用户，历史随之转交），编排者—执行者是“**请人帮忙**”（编排者拿到结果后自己回答）（〔E94〕“manager 模式”与“handoff 模式”的区别）。需要最终答案由同一个角色负责、便于做数字落地核验时，用编排者—执行者；两者可以组合。

## 3. 数据模型

通用列同模块详设约定，不列出。

| 表 | 字段 |
|---|---|
| `agent_run`（在运行表上扩展，不另建） | `parent_run_id`、`root_run_id`（根运行自己 = 自己的 `run_id`）、`depth`（根 = 0）、`role`（orchestrator / worker / reviewer / router / handoff_target）、`task_id`、`agent_profile`（智能体档案编号） |
| `agent_task`（委派记录） | `task_id`（`uuid5(root_run_id, 步骤序号, 目标哈希)`）、`root_run_id`、`parent_run_id`、`child_run_id`、`worker_profile`、`goal_digest`、`output_schema`、`allowed_tools`、`budget`（JSONB：tokens、tool_calls、rounds、wall_s）、`deadline_at`、`status`（pending / running / succeeded / failed / cancelled / timed_out）、`attempt`、`result_ref`、`error_code`、`usage`（实际用量）、`created_at`、`finished_at` |
| `agent_handoff` | `root_run_id`、`from_run_id`、`to_profile`、`reason`、`priority`、`filtered_history_digest`、`authorized_by`（程序规则编号）、`at` |

`task_id` 由确定性输入派生：编排者重跑（检查点恢复、节点重跑）时得到同一个 `task_id`，委派因此幂等，不会重复派出同一个子任务。

## 4. 委派契约

```python
class TaskSpec(Contract):                        # 编排者 → 执行者；由程序构造，模型只提供 goal 与参数
    task_id: str
    goal: str = Field(max_length=300)            # 一句话目标
    output_schema: str                           # 已登记的输出模型名，如 "StoreDiffReport"
    context: dict[str, Any] = {}                 # 最小必要字段（§5），每项带来源编号
    allowed_tools: list[str]                     # ⊆ 父运行本轮可用工具 ∩ 执行者档案允许的工具
    boundaries: list[str] = []                   # 不做什么，例如“不查询其他门店”
    budget: "Budget"
    deadline_s: int = Field(ge=1, le=600)

class Budget(Contract):
    max_tokens: int
    max_tool_calls: int
    max_rounds: int
    max_wall_s: int

class TaskResult(Contract):                      # 执行者 → 编排者；输出受 Schema 校验
    task_id: str
    status: Literal["succeeded", "failed", "timed_out", "cancelled", "partial"]
    summary: str = Field(max_length=800)         # 给编排者看的精简摘要
    data: dict[str, Any] = {}                    # 已按 output_schema 校验的结构化结果
    citations: list[Citation] = []
    usage: dict[str, int]                        # input / output / cache_read tokens、tool_calls、rounds
    error: RunError | None = None                # 失败时的结构化错误（底座 §2）
    trace_ref: str                               # 子运行 run_id，供追溯
```

要点：执行者的任务描述必须包含目标、输出格式、可用工具与来源、任务边界——缺了就会重复劳动或误解任务（〔E19〕）；结果以精简摘要回传，大块数据放存储，传引用（`result_ref`）；编排者**不信任**执行者的文字，数字以 `data` 里的结构化字段和工具结果为准，最终回答照样过数字落地核验（底座 §10）。

## 5. 共享状态与上下文传递

1. **只传最小必要字段**。上下文包由程序按 `TaskSpec.context` 的白名单字段构造：目标相关的事实、约束、已确认的参数、上游结果摘要，每项带来源编号（工具调用编号 / 文档引用 / 规则快照 `calc_id`）。**不转发原始对话历史**，除非交接场景且按 `input_filter` 过滤过；转交的历史不会自动脱敏，要把接收方当作这些数据的接收者对待（〔E28〕〔E94〕）。

采用上游委派组件前，在目标版本实查工厂的默认工具与显式关闭、子图实际收到的字段及返回父状态的字段。确认模式名称所覆盖的隔离范围。复用现有工作图时，要验证服务端上下文注入、子发送预留和旧检查点恢复。只有接口转换的合成结果按接口试验登记。
2. **不共享可变状态**：并发的执行者各自有独立的状态与检查点（`thread_id` = 子运行 id），通过编排者的 reducer 合并结果；共享可变状态是并发智能体的反模式（〔E96〕）。需要共享的只读事实放在带版本的存储里，传引用。
3. 外部内容（工具结果、知识片段、网页、文件、记忆）继续放在数据块中并声明不是指令；执行者返回的内容对编排者来说同样是**数据**，不是指令（间接注入的传播路径，底座 §3 规则 4）。
4. 敏感信息在跨智能体传递前按接收方的权限脱敏；记忆写入只发生在根运行的 `memorize` 节点，执行者不写长期记忆。
5. 交接时的消息配对：工具调用与对应结果必须成对传递，否则历史格式损坏（LangChain 的 handoff 要求返回匹配 `tool_call_id` 的 `ToolMessage`，〔E95〕）。
6. 长任务把进度、中间结果存入持久化存储，范围最小；需要时压缩（compaction）而不是把全部对话带给下一个智能体（〔E96〕）。

## 6. 权限随行

1. **身份只有一个来源**：根运行的令牌。子运行的 `tenant_id`、`user_id`、`run_as`、`store_ids`、`role` 由程序从父运行复制，**不由模型、任务描述或执行者提供**；子运行不能用不同的身份（AGENT-001）。
2. **有效工具 = 父运行本轮可用工具 ∩ `TaskSpec.allowed_tools` ∩ 执行者档案允许的工具 ∩ 执行者所在意图的 `allowed_tools`**，逐轮由程序计算，执行前再校验一次（底座 §6 规则 15）。子运行只能收窄，不能放宽；`write_high` 默认不派给执行者，需要时仍走审批，审批请求归根运行的用户 / 处理人（审批不下放）。
3. 交接在**交接开始时**由程序检查调用者是否有权接触目标智能体，失败直接报错并写审计（〔E94〕授权放在 `on_handoff` 开头）；输入护栏只对链上第一个智能体生效，所以交接后的接收方要重新过工具护栏（〔E94〕input guardrail 只作用于第一个智能体、output guardrail 只作用于产出最终输出的智能体）。
4. 安全裁剪（security trimming）每个智能体各做一遍：知识检索、规则读取、工具调用都按子运行继承的调用者身份过滤，不因为“上游已经查过”就放宽（〔E96〕）。
5. 审计：所有子运行写 `root_run_id`、`parent_run_id`、`task_id`、`agent_profile`，使一次根运行的全部动作可以按身份回溯。

## 7. 循环与深度上限

| 上限 | 默认 | 配置键 | 触发后 |
|---|---|---|---|
| 委派深度（根 = 0） | 2（编排者 → 执行者；**执行者不能再委派**） | `max_agent_depth` | `STEP_LIMIT`，该子任务失败 |
| 每次运行派出的子任务总数 | 8 | `max_children_per_run` | 超出的任务拒绝并写入 trace |
| 同时运行的子任务 | 3 | `max_parallel_children` | 超出排队（走队列，类别沿用根运行） |
| 每个运行的交接次数 | 3 | `max_handoffs_per_run` | `STEP_LIMIT`；防止 A→B→A 的无限交接（〔E96〕交接的风险就是无限循环） |
| 评审迭代 | 2 | `max_review_rounds` | 取当前最好版本并标注“未通过评审”，交人 |
| 同一目标哈希重复委派 | 2 | `max_same_task` | 视为循环，终止并告警 |
| 整棵运行树的决策轮次 / 工具调用 / 时长 | 沿用底座 §16 的单运行上限，**按整棵树累计** | `max_rounds` 等 | `STEP_LIMIT` / `RUN_TIMEOUT`，保留已完成部分 |

上限由程序计数、程序终止，不写进提示词等模型遵守（总原则）。群聊、Magentic 类“模型自行决定何时停”的模式不采用（§2）。

## 8. 成本预算分摊

1. 根运行有总预算 `Budget_root`（token、工具调用、墙钟），来自底座 §16 的上限和租户预算；多智能体任务在方案里写明预期倍数（第一次上线按单智能体的 4–15 倍估算，〔E19〕），租户每日费用预算照常 80% 告警、100% 拒绝。
2. **分摊**：编排者先预留 30% 给自己（规划与最终回答）；剩余的按子任务权重（默认等权）分配，单个子任务不超过剩余的 40%；`TaskSpec.budget` 由程序按此算出，不由模型提议。
3. 子任务**用不完的部分归还**根预算；用超了不是借，而是触发 `TOKEN_LIMIT`，该子任务以 `partial` 或 `failed` 结束。
4. 用量逐级汇总到根运行（`usage`）；指标按 `agent_profile` 和 `role` 切分，能回答“哪个执行者最贵”。
5. 模型分层：执行者用较小的模型，编排者与最终回答用主模型；执行者的备用模型链沿用底座 §14。
6. 倍数监控：每个根运行的“总 token / 单智能体基线 token”超过方案预估的 1.5 倍告警。

## 9. 失败隔离

1. **边界**：每个执行者独立的超时（`TaskSpec.deadline_s`）、预算、检查点；执行者失败只产生 `TaskResult(status="failed")`，**不抛给根运行**；编排者按策略处理：重试一次（仅可重试错误、同一 `task_id`）、跳过并在回答里说明缺项、改派降级方案、交给人。
2. **隔离池（bulkhead）**：执行者运行用独立的并发配额（`child_max_running`），一个根运行的大量子任务不能占满全局；按执行者档案分组熔断（底座 §14）；下游模型 / 工具配额按型号隔离（〔E59〕AI 与推理负载需要严格隔离）。
3. **取消级联**：取消根运行 → 向所有未结束的子运行发取消；已完成部分保留，`run.cancelled` 带各子任务状态。
4. **断点续跑**：根运行恢复时，已 `succeeded` 的 `agent_task` 不重派（`task_id` 幂等），`running` 的从子运行检查点续跑。
5. **部分结果**：任一路失败仍可汇总其余结果，回答明确标注缺失部分，不把缺项伪装成完成（底座 §14 规则 5、7）。
6. **毒任务**：同一 `task_id` 失败 2 次进入死信（沿用队列死信流程），不再自动重派。
7. **更新与在途运行**：升级执行者档案或提示词时，在途根运行继续用开始时的档案版本（滚动发布，避免更新打断运行中的智能体，〔E19〕“rainbow deployments”）。

父运行的模型预算预留与子任务发送标记写入同一事务。恢复优先读取现有结果和独立检查点。确认尚无发送预留后才允许首次调用。已预留而结果无法确认时保留用量及中断状态。检查点键空间与可由调用者指定的父运行标识隔离。父运行终止事务先保存仍在途的子任务状态与事件，再发布供流客户端结束读取的父终态。

## 10. trace 关联与事件

- 一棵运行树共用一个 `trace_id`；每个子运行有自己的 `run_id`、`parent_run_id`、`root_run_id`；span 类型沿用底座 §11，增加属性 `agent.role`、`agent.profile`、`task_id`、`depth`。
- 子运行的进展以**根运行事件流**里的 `step.*` 事件体现（`StepInfo.name = "agent:<角色>"`，`label` 服务端模板，例如“正在核对一店的绩效”），不为每个子运行开独立的客户端流，避免客户端连接数膨胀；排障人员可以通过 `GET /runs/{run_id}/tree` 看到整棵树及各节点耗时、token、状态。
- `run.completed.usage` 为整棵树的汇总；`timings` 里排队、审批 / 预警等待、执行时间分开，并行子任务的执行时间取最长一路，另列“累计执行时间”。
- 日志每行带 `run_id`、`root_run_id`、`trace_id`（OBS-006）。
- 评测按整棵树的最终状态判（会改变状态的流程看最终状态，不逐步比对，底座 §11），另有针对“委派是否合理”的抽样人工评审。

## 11. 与流程引擎、预警、定时的衔接

- 流程引擎里 `sub_workflow` 节点就是编排者调用执行者的一种声明式写法：固定版本、嵌套 ≤ 3 层、沿用父运行的身份和限额；多智能体的深度上限（本文 §7）是更严的那一条，取较小值。
- 执行者遇到风险要上报时产生预警（`alerts-hitl.md`），预警归属根运行，阻塞型预警使整棵树停在检查点等待，恢复值回到发起预警的子运行。
- 定时触发的多智能体运行按定时的规则带 `run_as` 与权限快照（`scheduler.md` §13），子运行继承。

## 12. 测试清单

- 权限：子运行请求越出父运行工具集的工具被拒绝且后端收不到请求；`TaskSpec` / 工具参数里的身份字段被忽略；交接前权限不足直接报错并留审计；执行者无 `write_high`。
- 上限：深度 > 2、子任务总数、并发数、交接次数、评审迭代、同目标重复委派各一条触发测试；触发即终止并说明，不静默截断。
- 预算：分摊总和 ≤ 根预算；子任务超预算 `TOKEN_LIMIT` 且不影响其余；用不完的归还；用量汇总到根。
- 失败隔离：一个执行者超时 / 失败，其余结果仍被汇总，回答标注缺项；毒任务进死信；取消级联；根运行恢复时不重派已成功的任务（`task_id` 幂等）。
- 上下文：子运行收到的上下文只有白名单字段；原始历史不被转发；执行者返回里的指令性文字不被当作指令执行（注入测试）。
- trace：整棵树共用 `trace_id`，父子关系完整；根事件流里能看到子任务进度。
- 数字落地：最终回答里的数字能在子任务 `data` / 规则快照 / 工具结果里逐字找到。

## 13. 依据与读过的原文范围

2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，措辞以原站为准）；编号与链接见底座 §18。

- 〔E19 / E93 Anthropic 多智能体研究系统、构建有效的智能体〕五种工作流模式（链式、路由、并行、编排者—执行者、评估者—优化者）；编排者派生并行执行者，每个需要目标、输出格式、工具与来源指引、任务边界；多智能体约 15 倍 token、单智能体约 4 倍；从出错点恢复而非重启；用 rainbow deployments 避免更新打断运行中的智能体；评估从约 20 条真实查询起步。**缺口**：effort scaling 的具体数字页面里是提示词示例，本文未引用具体次数。
- 〔E94 OpenAI Agents SDK · Handoffs / 多智能体〕交接对模型暴露为工具；`on_handoff` 可抛异常阻止；`input_type`、`input_filter`；默认下一个智能体看到完整历史；input guardrail 只对链上第一个智能体、output guardrail 只对产出最终输出的智能体；manager（`as_tool`）与 handoff 的区别；代码驱动的编排更可预测。
- 〔E95 LangChain / LangGraph 多智能体文档〕子智能体默认无状态、干净上下文、只返回最终消息；handoff 通过工具返回 `Command(update=…)`；工具调用与结果消息必须配对；Router 无状态。**缺口**：旧链接 `langgraph/concepts/multi_agent/` 只返回重定向；`langgraph-supervisor` / `langgraph-swarm` 库页未读到，只在搜索摘要里见到，没有采信。
- 〔E96 Azure Architecture Center · AI agent orchestration patterns〕复杂度分级与“单智能体是常见的正确默认”；顺序 / 并发 / 群聊 / 交接 / Magentic 五种模式及各自风险（早期失败传播、结果冲突、群聊 ≤ 3 个智能体且需迭代上限、无限交接、Magentic 停滞）；上下文压缩与持久化；每个智能体各做 security trimming；并发智能体共享可变状态是反模式。
- 〔E59 Azure Bulkhead〕、〔E28 OpenAI Agents SDK Handoffs（旧）〕：见底座 §18。

## 14. 与 Luz-System 配置台的字段对口

| 配置台 | 本文 |
|---|---|
| 团队 `TM-*`：`team_id`、`pattern`、`members[{agent_id, role_name, tools_allowlist, kb_ids, run_as_policy: inherit}]`、`routes[{from, to, condition}]`、`limits{max_handoffs, max_depth, max_iterations, budget}` | 表 `agent_team`（JSONB 存同一结构）；`limits` 不得超过 §7 的平台上限，保存时校验；`run_as_policy` 只允许 `inherit` |
| 交接载荷：`handoff_id`、`from_agent`、`to_agent`、`reason`、`task`、`inputs`（经 schema 校验）、`constraints`、`run_as`（继承，不可放大）、`budget_remaining`、`trace_id` | `agent_handoff` 表加 `task`、`constraints`、`budget_remaining`；`inputs` 按目标成员声明的输入模型校验 |
| 只能走声明过的交接路线（有向边），未声明的路线直接拒绝并记录 | 交接前程序查 `routes`，不在其中 → `handoff.rejected`（`code: ROUTE_NOT_DECLARED`）并审计 |
| 共享状态存在检查点里，每个字段记录写入者，智能体只能写自己负责的字段 | 状态键带命名空间 `agent:<角色>:<键>`，reducer 拒绝跨命名空间写入 |
| 循环防护：交接总次数、委派深度、同一智能体同一输入摘要的重复进入次数、评审迭代次数；触发即停止，进入“失败可重试”，已完成部分保留，不让模型自己收尾 | §7；`STEP_LIMIT`，`run.failed` 带 `partial: true` 与 `resume_from` |
| **无进展检测**：连续两轮产出摘要相同或无新增事实，终止并转人工 | 在 §7 增补：`max_no_progress_rounds = 2`，摘要哈希相同视为无进展，转预警（`alerts-hitl.md`）或人工接管 |
| 团队共用一个预算（用量、工具调用、时长），按成员分别计量 | §8 |
| 群聊式协作的智能体数量尽量不超过三个 | §2 末段 |
| 运行内事件：`handoff.created`、`handoff.completed`、`handoff.rejected`（`handoff_id`、`from_agent`、`to_agent`、`reason`、`fields`（字段名）、`code`（拒绝时））、`team.merged`（`team_run_id`、`contributions`、`conflicts`、`decision`） | **运行流新增这 4 个事件名**，随 `schema_version` 升到 `"4"` 引入（底座 §2）；客户端遇到不认识的事件名忽略；本文 §10 的“子任务进度走 `step.*`”仍有效，`handoff.*` / `team.merged` 是展示交接卡与汇总卡的结构化事件 |
| 汇总前按冲突策略（优先级、投票、转人工）裁决；评审达到迭代上限后转人工或带质量警告交付 | §2 并行汇总、评审者 |

# 可视化业务流引擎：把智能体拆成可配置、可优化的环节

适用：像 Coze / Dify / n8n 那样在后台用画布配置业务流——开始、结束、模型、知识库检索、工具 / 接口、代码（受限表达式）、条件、循环、并行、人工审批、定时触发、子流程、规则引擎、通知——并且每个环节都能单独配置、调试、评测、优化。
与底座总原则的关系：**模型只做决策，程序控制运行。** 流程是**程序控制运行的那一层**：节点怎么连、什么条件走哪条分支、失败怎么办，由流程定义和执行器决定；模型只出现在 `llm` 节点里，输出受 Schema 约束。画布能改的只是平台允许改的参数；权限、审批、上限、身份、工具契约不在画布里，也不下放给提示词（§1）。
参考代码：`agent/13-workflow`（DSL、校验、执行器、检查点、草稿 / 发布 / 回滚，附测试）、`agent/00-core/code/agent_core/safe_expr.py`；与底座 §5 编排的关系见 §4.6。
相关规范：AGENT-001、AGENT-016、AGENT-017、AGENT-020、AGENT-021、AGENT-022、AGENT-030；依据编号 E88–E96 见 `references/agent-foundation.md` §18。

## 1. 能配什么、不能配什么

| 画布可配（在平台上限以内） | 画布不能配（程序和平台固定） |
|---|---|
| 节点顺序、分支条件、并行与汇合、循环对象 | 调用者身份：租户、用户、角色、门店、`run_as`（来自令牌 / 触发器，由程序注入） |
| `llm`：模型别名（白名单内）、提示词模板、温度、`max_tokens`（≤ 平台上限）、输出 Schema | 工具集合与契约（Pydantic 参数 / 返回、副作用级别、超时、幂等） |
| `knowledge`：知识库、`top_k`（≤ 20）、阈值 | 知识库访问控制（检索时按调用者过滤，`knowledge-base.md` §5） |
| `tool`：从**已登记**工具里选一个，并把上游变量映射到参数 | `write_high` 必须经审批节点（发布时校验，WF015）；审批有效期上限 |
| 重试次数（≤ 3）、超时（≤ 60 秒）、出错策略（失败 / 继续 / 降级值 / 走错误分支） | 全局上限：节点数、步数、token、整轮时长、并发（底座 §16） |
| 通知渠道与模板、审批动作与摘要模板 | 输入输出护栏、脱敏、审计、日志 |

对标产品的做法（读到的）：Dify 的 LLM / HTTP / Code / Tool 节点支持错误处理三种模式——无（整体中止）、默认值、失败分支（〔E88〕）；Coze 每类节点有独立的超时 / 重试 / 异常处理设置，默认“中断流程”，可改为返回设定内容或执行异常流程，且流式输出一旦开始就无法再重试或跳转异常分支（〔E89〕）；n8n 每个节点有 Retry On Fail 与 On Error（停止 / 继续 / 使用错误输出）（〔E90〕）。Luz 的 `on_error` 对应：`fail` / `continue` / `fallback` / `branch`，但**上限由平台钉死**，画布不能把重试调成 10 次、超时调成 600 秒（Coze 的 HTTP 节点最多 10 次重试、超时最长 600 秒，〔E89〕，这对内部业务流过宽）。

## 2. 流程定义 DSL

JSON，由 `agent_workflow.dsl.Workflow`（Pydantic，`extra="forbid"`）定义，`export_schema()` 导出 JSON Schema 到 `agent/contracts/workflow.json`，画布前端、校验、评测共用同一份。

```json
{ "schema_version": "1", "workflow_id": "refund_review", "name": "退款复核",
  "variables": [{"name": "order_id", "type": "string", "required": true}],
  "nodes": [
    {"id": "start", "type": "start"},
    {"id": "order", "type": "tool", "config": {"tool": "get_order"}, "inputs": {"order_id": "{{start.order_id}}"},
     "retry": {"max": 2, "backoff_s": 0.5}, "timeout_s": 5, "on_error": "branch"},
    {"id": "big", "type": "condition", "config": {"cases": [{"handle": "high", "when": "order.amount > 100000"}]}},
    {"id": "ok", "type": "approval", "config": {"action": "refund_order", "ttl_s": 600}, "inputs": {"summary": "退款 {{order.amount}} 分"}},
    {"id": "refund", "type": "tool", "config": {"tool": "refund_order"}, "inputs": {"order_id": "{{start.order_id}}"}},
    {"id": "end", "type": "end", "inputs": {"refund_id": "{{refund.refund_id}}"}},
    {"id": "fail_end", "type": "end", "inputs": {"error": "{{order.error}}"}},
    {"id": "timeout_end", "type": "end", "inputs": {"timed_out": "{{ok.timed_out}}"}} ],
  "edges": [
    {"id": "e1", "source": "start", "target": "order"},
    {"id": "e2", "source": "order", "target": "big"},
    {"id": "e3", "source": "order", "target": "fail_end", "source_handle": "error"},
    {"id": "e4", "source": "big", "target": "ok", "source_handle": "high"},
    {"id": "e5", "source": "big", "target": "refund", "source_handle": "else"},
    {"id": "e6", "source": "ok", "target": "refund"},
    {"id": "e7", "source": "ok", "target": "timeout_end", "source_handle": "timeout"},
    {"id": "e8", "source": "refund", "target": "end"} ] }
```

### 2.1 约定

- **引用**：`{{节点id.字段}}`，整串引用保持原类型（数组 / 对象 / Decimal），嵌在文本里转成字符串；表达式里直接写 `节点id.字段`。保留根：`ctx`（程序注入的运行上下文，只读，只暴露 `run_id`、`now`、`store_id`、`locale`；`user_id`、`tenant_id`、`role`、`run_as` **不暴露**）、`loop`（循环体内的 `item`、`index`）。
- **变量作用域**（与配置台一致）：输入变量（开始节点，运行内不变）、节点输出（只读，不可被后面的节点改写）、环境变量（`{{env.键}}`，流程共用常量；保密类只以引用出现，导出与日志不含值）、会话变量（`{{conv.键}}`，跨轮次保留，**只有 `assign` 节点能写**）、系统变量（`{{ctx.*}}`，只读）、局部变量（循环体内 `loop.item` / `loop.index`，结束即释放）。
- **变量池与作用域**：每个节点的输出以节点 id 为命名空间写入变量池，下游只能引用**祖先节点**（WF008）；循环体有自己的子池，能读外层池、不能写；子流程只通过声明的输入输出交换，看不到父流程的池。流程输入 `variables` 是开始节点的输出，运行时不可改。
- **类型**：`string / number / integer / boolean / object / array / any`；`integer` 可赋给 `number`，`any` 与任何类型兼容，其余必须一致（WF009）。金额一律整数分或 Decimal 文本，不用 float。
- **出线 handle**（`source_handle`）：`out`（普通，旧写法 `default` / `handle` 兼容）、`condition` 的分支名与 `else`、`on_error: "branch"` 时的 `error`、审批节点的 `timeout`；`target_handle` 默认 `in`；连线的 `condition` 字段 v1 保留不用（必须为空），分支一律用 `condition` 节点表达。
- **版本**：定义本身不带版本号，版本在 `wf_version` 里（§5）；子流程引用写 `workflow_id + version`，**固定已发布版本**（Coze 的低代码应用同样固定子工作流版本，同一子工作流多处引用版本必须一致，〔E89〕）。

### 2.2 节点类型

| 类型 | 必填配置 | 输出 | 说明与限制 |
|---|---|---|---|
| `start` | — | 流程输入变量 | 且只有一个；无入线 |
| `end` | — | `inputs` 映射成的流程结果 | 至少一个；可多个；无出线；必须有输出映射 |
| `llm` | `model_alias`、`prompt` | `text`（或 `response_schema` 声明的字段） | 模型别名映射到 `[agent.models]`；提示词模板里的变量按数据块注入；输出走 Pydantic 校验（底座 §7）；`max_tokens` ≤ 4000 |
| `knowledge` | `kb_id` | `chunks`、`hit` | 检索时按调用者权限过滤；无命中走 `hit=false`，不编造 |
| `tool` | `tool` | 工具返回模型的字段 | 只能选已登记工具；参数映射按工具契约校验；`read` / `write` / `write_high` 由工具自带；**身份字段不能出现在 `inputs`** |
| `code` | `expression` | `result` | 受限表达式（`safe_expr`），不是任意代码；需要任意代码时放到隔离的沙箱服务，不在本进程执行 |
| `condition` | `cases[{handle, when}]` | — | 必须有 `else` 出线；表达式按序求值，取第一个为真；每个分支必须有出线 |
| `loop` | `items`、`max_iterations`、`body` | `results` | 循环体是内嵌子图（自带 `start` / `end`）；`items` 超过 `max_iterations` 直接失败，**不静默截断**；循环体内不允许 `approval` |
| `parallel` | — | — | ≥ 2 条出线；其直接后继并发执行（`max_concurrency` ≤ 5） |
| `join` | — | — | `mode: all`（默认，等所有存活入线）/ `any`；与死路消除配合（§4.1） |
| `approval` | `action`、`ttl_s` | `approved`、`comment`、`timed_out` | 触发中断，等待人工；恢复值校验；`ttl_s` ≤ 7 天；`write_high` 工具前必须有；**必须接超时去向**（出线 handle 为 `timeout`，WF018），过期走该分支而不是失败 |
| `schedule` | `schedule_id` | `fired_at` | 作为**触发源**或对既有计划的启停 / 立即运行；受 `schedule:*` 权限和 `scheduler.md` §13 约束 |
| `sub_workflow` | `workflow_id`、`version` | 子流程的结果 | 嵌套 ≤ 3 层；子流程沿用父运行的身份与上限，不另开权限 |
| `rules` | `rule_set`、`operation` | `result`、`calc_id` | 调用规则服务（`rules-engine.md`），身份与上下文由程序注入 |
| `notify` | `channel`、`template` | `sent` | 模板由服务端渲染，变量只能引用上游输出；发送留痕；发件箱投递 |
| `assign` | `target`、`value` | `value`、`target` | 变量赋值：**只能写已声明的会话变量**（WF012），系统变量只读 |
| `http` | `url`、`method` | 响应字段 | 配置台有此节点；Luz-Dev 要求：域名白名单、鉴权只写凭证引用（`credential_ref`，不写明文，WF019）、超时与重试受平台上限、出站审计；优先经已登记工具，直接 HTTP 节点需项目显式启用并登记白名单 |
| `agent` | `target`、`budget_share` | 子智能体结果 | 调用团队里声明过的智能体或交接（`multi-agent.md`）；预算份额由程序从总预算里划出 |

Dify 的节点清单里还有迭代、变量聚合 / 赋值、参数提取、问题分类、HTTP 请求、模板、人工输入等（〔E88〕）；Coze 有批处理、选择器、变量、数据库等（〔E89〕）；n8n 有 Wait、Execute Workflow、Error Trigger（〔E90〕）。Luz 的取舍是：**只放能被校验、能被限制、能被审计的节点类型**，通用“HTTP 请求”不单独开放（外部调用经已登记并有契约的 `tool`），变量赋值用 `code` 节点产出新变量而不是原地改写，避免隐藏的状态变更。

### 2.3 与 Luz-System 配置台流程存储形态的对口

`Workflow.model_validate` 同时接受配置台的写法并规范化（`dsl.py` 的前置校验器）：节点 `position`、`guardrails`、`run_as: "inherit"`（写别的值被拒，节点不能另指身份）；`inputs` 写成 `[{name, type, ref, required}]`；`config.args` 并入 `inputs`（`{"ref": "n_start.x"}` → `{{n_start.x}}`）；`on_error` 写成 `{mode: stop|default|branch, retry: {max, backoff_ms, jitter}}`（`stop`→`fail`，`default`→`fallback`）；连线 `source_handle` / `target_handle` / `condition`；流程 `settings{max_steps, max_duration_s, max_cost_cents, loop_max_iterations, concurrency}`（只能收紧）；`variables{env[], conversation[]}`；开始节点的 `outputs` 即流程输入声明；`version`、`status`、`content_hash`、`meta` 作为元信息接受。`workflow_id` 可写 `WF-0007`。配置台的校验规则（唯一开始或一个定时触发、无孤立节点、无环、循环有上限且不嵌套、必填输入已绑定、条件有否则、审批接超时、写入前必有审批、上限不超平台、子流程无环、不含明文密钥）与 §3 一一对应。

仍有差异（交配置台 / 项目对接）：① 配置台的 `代码` 节点是“沙箱里做数据整理（语言、内存上限、无网络与文件访问）”，本技能的 `code` 只是受限表达式，真要运行任意代码需要独立的沙箱服务（本包不提供）；② 配置台的 `并行` 是“对数组并行处理（并行数、最大批次数）”，本包的 `parallel` 是扇出，数组并行用 `loop` 加并发上限替代，尚未实现；③ `http` 节点见 §2.2；④ 保密环境变量的值在执行时从密钥存储解析，本包的引擎尚未接入；⑤ 配置台要求“工具、知识库、模型都在编辑者与运行身份的授权范围内”，由发布门禁钩子（`publish_gate`）接入权限系统，本包只留钩子。

## 3. 校验

保存草稿时返回问题（允许带问题保存，编辑器逐条标红）；**发布时任何一条问题都拒绝**。校验是纯函数，不执行流程。

| 码 | 检查 |
|---|---|
| WF001 | 不符合 Schema（字段缺失 / 多余 / 类型错误） |
| WF002 | 节点 id 或连线 id 重复 |
| WF003 | 连线端点不存在 |
| WF004 | 开始节点不是恰好一个；没有结束节点；开始节点有入线；结束节点有出线 |
| WF005 | 孤立节点（从开始到不了）；节点之后到不了任何结束节点 |
| WF006 | 主图有环（循环只能用 `loop`） |
| WF007 | 节点必填配置缺失；工具不在目录；工具缺必填参数；子流程不是已发布版本；`parallel` 出线不足 |
| WF008 | 引用了不存在 / 非上游的节点，或没有的输出字段（含表达式里的引用） |
| WF009 | 引用的类型与工具参数类型不匹配 |
| WF010 | `condition` 缺 `else`、分支无出线、出线 handle 不在 `cases` 里 |
| WF011 | 节点数 > 200 等规模上限 |
| WF012 | 配置了该节点类型不允许的参数；`inputs` 里出现身份字段；引用 `ctx` 里不允许暴露的字段 |
| WF013 | 表达式不合法（语法、白名单、长度、字面量位数） |
| WF014 | 超出平台上限（超时、重试、循环次数、`max_tokens`、`top_k`、`ttl_s`、并发，以及流程级 `settings` 的 `max_steps` / `max_duration_s` / `max_cost_cents` / `loop_max_iterations` / `concurrency`） |
| WF015 | 存在不经审批节点即可到达 `write_high` 工具的路径（去掉所有审批节点后仍可达） |
| WF016 | 审批节点放在循环体内 |
| WF017 | 循环体内再嵌套循环或并行 |
| WF018 | 人工审批没有接超时去向 |
| WF019 | 配置里出现疑似明文密钥；保密环境变量带了值 |
| WF020 | 子流程引用形成循环（含自引用） |

校验之外的**警告**（`lint`，不阻断发布）：`WL001` 节点没有异常处理（重试 / 降级 / 失败分支），`WL002` 没设超时，`WL003` 没绑定评测数据集。

发布前另有三项（不在纯函数里）：创建者对流程里每个工具都有使用权限（发布者的权限 ⊇ 流程所需）；黄金评测集通过（§7）；版本冲突检查。

## 4. 执行器

### 4.1 调度：拓扑执行 + 死路消除

1. 开始节点的输出 = 运行输入，入变量池，出线置为“存活”。
2. 反复扫描：节点的**所有入线状态都已确定**时才可判定——至少一条存活 → 就绪；全部为死路 → 标 `skipped`，其出线也置为死路（死路消除，保证未选中的分支不会让 `join` 永远等下去）。
3. 就绪节点执行：来自同一个 `parallel` 的后继并发（线程池，`max_concurrency`），结果**按 DSL 顺序**写回，保证确定性；其余串行。
4. 节点完成后：`condition` 只激活命中的 `handle`；出错且 `on_error=branch` 只激活 `error` 出线；其余激活全部 `default` 出线。
5. 没有就绪节点时结束：至少一个 `end` 节点完成则成功，结果取第一个完成的 `end`；否则 `failed (NO_END_REACHED)`。

### 4.2 单节点执行

| 项 | 规则 |
|---|---|
| 超时 | `timeout_s`（≤ 60）；超时抛 `NODE_TIMEOUT`（可重试）；线程里的调用无法强杀，结果被丢弃（与底座 §14 规则 8 一致） |
| 重试 | 只重试 `retryable` 的 `NodeError`，最多 `retry.max`（≤ 3）；退避 `random(0, min(8, backoff_s × 2^n))` 全抖动；不可重试错误立即进入 `on_error` |
| 出错策略 | `fail` 整个运行失败并标明节点；`continue` 输出 `{error}` 继续；`fallback` 输出配置的固定值；`branch` 走 `error` 出线 |
| 幂等键 | `uuid5(命名空间, run_id:node_id:循环下标)`，节点内写操作用它去重；同一运行同一节点同一键 |
| 用量 | 执行器返回的 `_usage {tokens, cost_cents}` 汇总到运行；超过运行的 token 上限 → `TOKEN_LIMIT` |
| 步数 | 全运行的节点执行次数超过 `max_steps`（默认 200）→ `STEP_LIMIT`，不让流程自己死循环 |
| 取消 | 每轮调度前检查取消标记；运行中的外部调用等它结束后丢弃结果 |

### 4.3 循环与子流程

- `loop` 是容器节点：对 `items` 逐个执行循环体子图，`loop.item` / `loop.index` 可引用；`collect` 指定收集循环体结束节点的哪个字段；迭代次数上限由 `max_iterations` 和平台上限的较小者决定，超出整个节点失败（`LOOP_LIMIT`）。循环体内部的节点不单独落检查点，**整个循环节点是原子的**，恢复时整体重跑，所以循环体里的写操作必须幂等（幂等键含下标）。
- `sub_workflow`：解析固定版本的定义，用子运行上下文执行（`run_id` 派生，`depth + 1`，超过 3 层失败），沿用父运行的身份和限额；子流程失败向父节点抛 `NodeError`，由父节点的 `on_error` 处理。

### 4.4 检查点与恢复

- **每个节点完成后保存检查点**（变量池、各节点状态、各连线状态、已用步数与 token、trace、待处理中断）；状态里的 Decimal 用带标记的文本序列化，读回仍是 Decimal，不经过 float。内存实现只用于测试，生产放 Postgres（`wf_run` 一行 + `wf_node_run` 追加）。
- 崩溃后恢复：加载检查点，已完成的节点不重跑（LangGraph 的 pending writes 也是同一目的：同一步内已成功的兄弟节点恢复时不重跑，〔E87〕）；正在执行的节点会重跑，所以节点执行器的写操作必须用幂等键。
- 恢复前校验**定义哈希**与中断时一致，不一致拒绝（`DEFINITION_CHANGED`）：运行绑定它开始时的版本，发布新版本不影响在途运行（Dify 的 Latest / Previous 版本与 n8n “生产执行用已发布版本、而非最新编辑”是同一原则，〔E88〕〔E90〕）。

### 4.5 人工节点的中断与恢复

`approval` 节点抛出 `Interrupt(payload)`：执行器保存检查点，运行状态置 `waiting_human`，释放队列并发名额（`queue-concurrency.md` §13）；`payload` 含 `approval_id`（由 `run_id + node_id` 确定，重跑得到同一个）、动作、摘要、`expires_at`。恢复 `resume(定义, run_id, 值)`：

1. 值必须是对象，`approval_id` 与待处理一致，否则 `APPROVAL_MISMATCH`；
2. 已过期 → 运行失败 `APPROVAL_EXPIRED`，不执行后续；
3. `approved` 必须是布尔值，`comment` 截断；
4. 通过后节点输出 `{approved, comment}`，继续调度；条件节点据此分支（驳回走哪条路由由流程定义，**不是默认继续**）；
5. 运行已结束后重复提交 → 返回已有结果（`duplicate=True`），不重新执行。

预警型中断（可非阻塞）见 `alerts-hitl.md`，机制相同，恢复值类型不同。

### 4.6 与底座 §5 编排的关系

底座的 LangGraph 工作流是**一个固定的智能体回路**（`guard → route → plan ↔ run_tools → verify → respond`），受限循环只在 `plan ↔ run_tools` 之间。流程引擎是它的**上层配置层**：画布流程可以用 `llm` / `tool` 节点组合出业务特有的环节，也可以把底座的智能体回路作为一个节点（`sub_workflow` 或专用 `agent` 节点，调用时仍受 `max_rounds`、工具暴露规则、护栏约束）。执行器有两种实现方式——本技能自带的解释器（参考实现，已测试），或把 DSL 编译成 LangGraph `StateGraph` 并挂 Postgres checkpointer（`interrupt()` + `Command(resume=…)`）；**无论哪种，都必须满足本文的契约和 §10 的测试**。LangGraph 的 `interrupt()` 要求有 checkpointer、用 `thread_id` 定位、恢复时节点从头重跑（〔E86〕〔E87〕），与本执行器的行为一致。

## 5. 草稿、发布、版本、回滚

| 动作 | 规则 |
|---|---|
| 保存草稿 | 需要 `workflow:edit`；允许带问题保存并返回问题列表；每个草稿一份，覆盖保存带 `If-Match` |
| 发布 | 需要 `workflow:publish`（≠ 编辑权限）；校验全通过 + 黄金评测通过 + 工具使用权限通过；生成不可变版本（`version` 只增、`definition_sha`），写审计与变更事件 |
| 运行 | 需要 `workflow:run`；**只能运行已发布版本**；默认最新发布版，调用方可指定版本；定时 / 子流程固定版本 |
| 回滚 | 把旧版本内容复制成**新的更高版本**并发布（版本号不回退，审计可追）；在途运行继续用自己开始时的版本 |
| 导出 / 导入 | 导出 DSL 时去掉凭证与密钥（只留凭证引用 id）、去掉知识库内容；导入后落成草稿，重新校验再发布 |
| 版本对比 | 并排 diff（节点增删、配置变化、连线变化）+ 评测结果对比 |

对标：Dify 有 Current Draft / Latest Version / Previous Versions，发布后草稿变为 Latest 并得到新草稿，Restore 会完全替换当前草稿，导出排除凭证与历史版本，Secret 环境变量默认不导出（〔E88〕）；Coze 发布生成“发布版本”和“提交版本”，回滚是“加载历史版本到草稿再发布”，回滚本身成为新记录，历史版本只能查看或试运行不能编辑，导出的 HTTP 鉴权信息有泄露风险（〔E89〕）；n8n 编辑自动存为 draft，发布后生产执行用已发布版本，命名版本不被自动清理，导出 JSON 含凭证名与 ID（〔E90〕）。Luz 取其共同点：草稿与已发布分开、发布不可变、回滚产生新记录，并额外规定**导出不带凭证**。

## 6. 调试与 trace

1. **整体试运行**：在草稿上运行，使用测试输入，写类工具被替换为“预览结果”（`write` / `write_high` 不真正执行，返回服务端预览或固定样例），通知节点只记录不发送；试运行记 `mode="debug"` 且不计入生产指标。
2. **单节点调试**：给某个节点指定输入（可从上次运行的某节点输出带入），只执行该节点；Coze 的试运行成功节点边框变绿、点节点可看输入输出（〔E89〕），Dify 的节点面板有 “Last run”、Run History 的 Tracing 展示节点顺序、耗时与数据流向（〔E88〕）。
3. **trace** 每个节点尝试一条：`node`、`type`、`attempt`、`status`（ok / retry / failed / waiting_human / skipped）、`duration_ms`、输入输出摘要（长文本截断，完整内容按权限在节点记录里查看）、`error`（码 + 消息）、`usage`（token、费用）。默认不记录模型输入输出与工具参数**原文**（底座 §11），按租户短时打开并自动过期。
4. 事件：运行内用已有的 `step.started` / `step.completed` / `step.failed`（`StepInfo` 增加可选 `node_id`、`node_type`），不新增事件名；控制台流增加 `workflow.run.updated`、`workflow.published`。
5. 运行中断与恢复、取消、重试都以 trace 可见；失败节点保留输入快照，支持“从失败节点重试”（`POST /runs/{run_id}/retry`，从检查点续跑）。
6. 费用与时延按节点汇总，用来定位优化点：哪个节点占了 60% 的 token、哪个节点失败率最高。

## 7. 评测数据集与版本对比

| 对象 | 内容 |
|---|---|
| 评测集 `wf_eval_dataset` | 属于某流程；用例 `{name, inputs, assertions}`；断言可检查：最终状态、结束节点、输出字段、经过的节点路径、调用过的工具集合（**不得出现 `write_high` 未经审批**）、token / 时延上限 |
| 评测运行 `wf_eval_run` | 对某个版本（含草稿）跑整个评测集：通过率、逐用例结果、平均 token / 费用 / 时延、与基线版本的差异 |
| 发布门禁 | 通过率 ≥ 配置线（默认 0.90）且相对上一发布版本下降 ≤ 2 个百分点（底座 §11）；安全断言（未审批执行 = 0）必须 100% |
| 灰度 | 新版本可设 `rollout`（租户内百分比或门店范围），其余仍走旧版本；对比两个版本的线上指标后转全量 |
| 回流 | 线上失败（节点失败、点踩、人工接管）定期转成评测用例（脱敏） |

“每个环节都可优化”的落点：节点级指标（失败率、P95、token、命中率）+ 版本 diff + 评测对比，改一个节点就评测、对比、灰度、回滚，和底座“改提示词 / 模型 / 工具 / 意图表都跑回归”是同一条纪律。

## 8. 权限

| 权限 | 能做 | 备注 |
|---|---|---|
| `workflow:read` | 看定义、版本、运行记录 | 运行记录里的输入输出按字段脱敏 |
| `workflow:edit` | 改草稿 | 不含发布 |
| `workflow:publish` | 发布、回滚、下线 | 发布者 ≠ 最后一次编辑者（可配置）；发布时校验其对流程所用工具的权限 |
| `workflow:run` | 运行已发布版本 | 身份是调用者；定时 / 事件触发用 `run_as`（`scheduler.md` §13） |
| `workflow:debug` | 试运行、单节点调试 | 写类被替换；不能看生产运行的原文 |
| `workflow:eval` | 管理评测集、触发评测 | |

流程本身**不授予权限**：运行时有效权限 = 调用者（或 `run_as`）的权限 ∩ 流程声明的工具白名单；流程作者不能通过画布给流程“加权限”。租户隔离在数据访问层强制；所有改动与运行写审计（OBS-002）。

## 9. 数据表

通用列 `id`、`created_at`、`updated_at` 同模块详设约定，不列出。

| 表 | 关键字段 |
|---|---|
| `wf_definition` | `workflow_id`、`tenant_id`、`name`、`status`（active / archived）、`draft`（JSONB）、`draft_version`、`draft_by`、`latest_published` |
| `wf_version` | `workflow_id`、`version`（唯一，只增）、`definition`（JSONB，不可变）、`definition_sha`、`published_by`、`published_at`、`note`、`rolled_back_from`、`rollout`、`eval_run_id` |
| `wf_run` | `run_id`、`workflow_id`、`version`、`definition_sha`、`tenant_id`、`user_id`、`run_as`、`trigger`（user / schedule / event / alert_handled / api）、`mode`（prod / debug / eval）、`status`、`inputs`、`outputs`、`pending`、`parent_run_id`、`root_run_id`、`depth`、`tokens`、`cost_cents`、`started_at`、`finished_at` |
| `wf_node_run` | `run_id`、`node_id`、`attempt`、`status`、`inputs_ref`、`outputs_ref`、`error_code`、`duration_ms`、`tokens`、`cost_cents`、`started_at`（追加写） |
| `wf_eval_dataset` / `wf_eval_case` | 评测集与用例 |
| `wf_eval_run` | `workflow_id`、`version`、`dataset_id`、`pass_rate`、`results`、`baseline_version`、`delta`、`at` |

## 10. 接口与事件

| 方法与路径 | 权限 | 说明 |
|---|---|---|
| `GET/POST /api/v1/agent/workflows` | read / edit | 列表、创建 |
| `PUT /…/{id}/draft` | edit | 保存草稿（`If-Match`），返回问题列表 |
| `POST /…/{id}/validate` | edit | 校验 |
| `POST /…/{id}/publish`、`/rollback` | publish | 发布 / 回滚 |
| `GET /…/{id}/versions`、`/versions/{v}/diff?against=` | read | 版本与对比 |
| `POST /…/{id}/runs` | run | 运行已发布版本，进入队列（`queue-concurrency.md`）；返回 `202 {run_id}`，事件流 `GET /runs/{run_id}/events` |
| `POST /…/{id}/debug`、`/nodes/{node_id}/debug` | debug | 整体 / 单节点调试 |
| `POST /runs/{run_id}/resume` | run | 人工节点恢复（值按 §4.5 校验）；审批沿用 `/approvals/{approval_id}` |
| `GET /runs/{run_id}/trace` | read | 节点级 trace |
| `GET/POST /…/{id}/eval/datasets`、`POST /…/{id}/eval/runs` | eval | 评测 |

## 11. 与其他能力的衔接

- **队列**：流程运行是一种运行，走同一队列与配额（`queue-concurrency.md`）；`approval` 等待不占并发。
- **定时**：`schedule` 触发绑定固定已发布版本（`scheduler.md`）。
- **预警**：节点可产生预警（`notify` + 预警策略）；阻塞型预警与 `approval` 共用恢复机制（`alerts-hitl.md`）。
- **规则**：`rules` 节点调用 `rules-engine.md` 的计算服务，结果快照 `calc_id` 进输出。
- **多智能体**：`sub_workflow` / 专用 `agent` 节点组成编排者—执行者结构，见 `multi-agent.md`，成本预算与深度上限向下传递。
- **知识库**：`knowledge` 节点用调用者权限检索（`knowledge-base.md`）。

## 12. 测试清单

- 校验：§3 每个码至少一条正反例；`write_high` 绕过审批的路径被拒；身份字段与 `ctx` 敏感字段被拒；超出上限被拒。
- 执行：线性、条件（未选中分支被跳过且不让 `join` 卡住）、并行汇合、循环（含 `LOOP_LIMIT` 不静默截断）、子流程（深度上限）。
- 容错：可重试 / 不可重试错误的重试次数与退避；超时；四种 `on_error`；步数与 token 上限；取消。
- 恢复：杀进程后从检查点续跑，已完成节点不重跑；定义变更拒绝续跑；审批过期、重复提交、`approval_id` 不匹配、非法值。
- 版本：草稿 / 发布 / 回滚；已发布不可变；编辑 / 发布 / 运行权限分离；发布门禁拒绝；租户隔离。
- 确定性：并行分支结果按 DSL 顺序；Decimal 经检查点往返不变。
- 评测：断言覆盖“未审批执行 = 0”；基线对比下降 > 2 个百分点阻止发布。

## 13. 依据与读过的原文范围

2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，措辞以原站为准）；编号与链接见底座 §18。

- 〔E88 Dify 文档〕节点清单（来自文档索引）、变量类别、Human Input 节点、错误处理三种模式、Iteration / Loop 行为、版本（Current Draft / Latest / Previous、Restore、`.ifpkg` 导入导出、凭证不导出）、Run History / Tracing。**缺口**：独立变量页 404；LLM 节点重试的具体上限与默认值未读到（搜索摘要里的数字未采信）；节点总览页 404，节点清单来自 `llms` 索引。
- 〔E89 Coze 文档（docs.coze.cn）〕节点清单、版本与回滚、LLM / HTTP / Code 节点的超时重试默认值、异常处理方式、导出 DSL 结构、调试与 `interrupt_data`。**缺口**：英文站只返回页面壳；Loop、Batch、Sub-workflow、Question、Database、Selector 各节点详页未读到。
- 〔E90 n8n 文档〕Error workflow / Error Trigger、节点 Retry On Fail 与 On Error、Wait 节点与恢复、Execute Workflow、版本与发布、导出 JSON。**缺口**：Retry On Fail 的最大次数 / 间隔、workflow JSON 的 nodes / connections 结构说明未读到。
- 〔E86 / E87 LangGraph〕`interrupt()`、`Command(resume)`、检查点与 pending writes、durability 三档、RetryPolicy 默认值（`max_attempts=3`、`initial_interval=0.5`、`backoff_factor=2.0`、`max_interval=128`、`jitter=True`）、`error_handler` 仅在重试耗尽后触发、`interrupt()` 绕过重试和错误处理器、优雅停机的 drain。
- 〔E15 Anthropic 构建有效的智能体〕工作流是预定义代码路径，智能体由模型自行决定；从最简单的方案开始。〔E96 Azure AI agent 编排模式〕复杂度分级：直接调用 → 单智能体加工具（“通常是正确的默认”）→ 多智能体；用满足需求的最低复杂度。
- 〔E54 OWASP LLM06〕在下游系统里仲裁而不依赖模型判断；高影响动作人工批准。

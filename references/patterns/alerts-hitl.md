# 风险预警与人在回路：前端处理后回传智能体

适用：智能体运行、定时任务、规则引擎或外部事件发现风险后，**在后台前端展示给人处理，处理结果再回传智能体**（确认、驳回、补充信息、转人工、指定后续动作）。例如：绩效核算发现某店数据异常、对账差异超阈值、客户投诉升级、库存与流水不一致。
与底座审批的关系：同一套机制——检查点 + `interrupt()` + `Command(resume=…)`——但语义不同（§1）。审批规则见底座 §10；本文不改审批，只补预警。
参考代码：`agent/07-graph`（待建，审批中断同处）、`agent/13-workflow`（人工节点 `approval` 的中断恢复已有测试）、`backend/20-notification`（通知）。
相关规范：AGENT-001、AGENT-017、AGENT-022、AGENT-024、AGENT-027、OBS-003、OBS-008；依据编号 E86–E92 见 `references/agent-foundation.md` §18。

## 1. 预警与审批：同一机制，不同语义

| | 审批（底座 §10） | 预警（本文） |
|---|---|---|
| 何时产生 | 智能体要执行 `write_high` 工具之前 | 任何环节发现需要人关注的风险：规则命中、数据异常、模型/工具反复失败、定时任务发现差异 |
| 是否阻塞运行 | **总是阻塞**，没有结果不执行 | **可选**：`blocking=true` 时运行停在检查点等待；`false` 时运行照常继续或结束 |
| 谁处理 | 发起运行的用户本人 | 按预警策略路由的人 / 角色 / 门店范围，可以不是发起人 |
| 决定的种类 | 同意 / 拒绝 | `confirm`（确认）、`reject`（驳回）、`modify`（修改参数，须符合预警声明的 `decision_schema` 且在 `allowed_adjustments` 范围内）、`transfer`（转交，对象须有处理权限） |
| 有效期 | 600 秒 | 按严重程度与 SLA（分钟到天），可升级、可静默 |
| 过期后 | 取消，不执行 | 阻塞型：走“超时分支”（默认：运行以说明结束，不继续有风险的动作）；非阻塞：记录过期 |
| 恢复入口 | `POST /runs/{run_id}/approvals/{approval_id}` | `POST /alerts/{alert_id}/decisions`（§7） |
| 恢复机制 | `Command(resume=ApprovalDecision)` 同一 `thread_id` | 阻塞型：`Command(resume=AlertResume)` 同一 `thread_id`；非阻塞型：处理结果作为**新运行的输入**（`trigger=alert_handled`），不是续跑 |
| 重复提交 | `409 APPROVAL_MISMATCH`/幂等 | 幂等键 + 版本号（§7） |

共同规则（照搬底座）：恢复必须用同一个 `thread_id`；恢复时节点从头重跑，中断前的代码会再执行，所以创建预警的写操作放在**单独的、幂等的节点**里，`interrupt()` 所在节点之前不做写；不要用 `try/except` 包住 `interrupt()`；一个节点只调用一次 `interrupt()`；恢复值用 Pydantic 校验（〔E86〕〔E32〕）。**审批仍然是写高风险操作的唯一放行路径**——预警处理人选择了“继续”也不等于批准某个 `write_high` 调用，到了那一步仍要走审批。

## 2. 数据模型

通用列 `id`、`created_at`、`updated_at` 同模块详设约定，不列出。

### 2.1 表 `agent_alert`

| 字段 | 类型 | 说明 |
|---|---|---|
| `alert_id` | VARCHAR(40) | 配置台编号 `AL-0001` 形式（策略 `ALP-`） |
| `tenant_id` | VARCHAR(64) | 强制租户条件 |
| `source_type` / `source_ref` | VARCHAR(16) / VARCHAR(80) | `rule` / `run` / `schedule` / `external`，以及规则编码、运行编号等 |
| `subject_type` / `subject_id` | VARCHAR(24) / VARCHAR(64) | 预警对象（门店、员工、订单…），去重用 |
| `severity` | VARCHAR(8) | `info` / `warn` / `high` / `critical` |
| `title` | VARCHAR(80) | 服务端模板生成，不含个人敏感信息 |
| `facts` | JSONB | 服务端事实（金额以分、数量、对比值），**不是模型文本**；字段级脱敏后展示 |
| `dedup_key` | VARCHAR(64) | 去重键（§4） |
| `count` | INTEGER | 合并的次数 |
| `blocking` | BOOLEAN | 是否阻塞所属运行 |
| `run_id` / `thread_id` / `checkpoint_ref` | VARCHAR | 阻塞型：恢复所需；非阻塞型：仅溯源 |
| `allowed_decisions` | JSONB | `[{decision, label, requires_note}]`，服务端生成，前端按它渲染按钮和表单 |
| `decision_schema` / `allowed_adjustments` | JSONB | `modify` 的参数 Schema 与允许调整的范围（来自后续运行 / 工具的输入模型，服务端校验） |
| `handler_scope` | JSONB | 可处理的角色 / 门店 / 用户范围，来自预警策略，**不由模型决定** |
| `status` | VARCHAR(10) | `open` / `acked` / `handled` / `escalated` / `expired` |
| `escalation_level` / `next_escalate_at` | SMALLINT / TIMESTAMPTZ | 当前升级层级与下次升级时间 |
| `silenced_until` | TIMESTAMPTZ | 静默到何时 |
| `expire_at` | TIMESTAMPTZ | 超过即 `expired` |
| `acked_by` / `acked_at` / `handled_by` / `handled_at` | VARCHAR / TIMESTAMPTZ | 确认与处理 |
| `decision` / `decision_params` / `decision_note` / `result` | VARCHAR / JSONB / VARCHAR(500) / VARCHAR(12) | 处理结果（已校验）；`result`：approved / rejected / modified / transferred |
| `resolution_request_id` | VARCHAR(40) | 处理请求的幂等键（请求体 `request_id`），唯一 |
| `follow_up_run_id` / `reopened_from` | VARCHAR | 触发的后续运行；重新打开时指向旧预警 |
| `first_seen_at` / `last_seen_at` | TIMESTAMPTZ | 首次与最近一次出现 |
| `version` | INTEGER | 乐观并发版本，每次状态或内容变化 +1 |

索引：`(tenant_id, status, severity, last_seen_at)`；`(tenant_id, dedup_key)` 上的**部分唯一索引** `WHERE status IN ('open','acked','escalated')`（同一去重键同时只有一条活动预警）；`(run_id)`；`(next_escalate_at) WHERE status IN ('open','escalated')`。

### 2.2 其他表

| 表 | 用途 | 关键字段 |
|---|---|---|
| `agent_alert_event` | 只追加的历史 | `alert_id`、`event`（raised / merged / notified / acked / escalated / silenced / handled / expired / resumed / follow_up_started）、`actor`、`detail`（JSONB）、`at` |
| `agent_alert_policy` | 预警策略（可在后台配置） | `policy_id`、`tenant_id`、`match`（来源 / 规则 / 严重度）、`blocking_default`、`allowed_decisions` 模板、`handler_scope`、`escalation`（层级数组，§5）、`ttl_s`、`renotify_s`、`channels`、`on_resolve`（后续运行的目标与 `run_as`）、`version` |
| `agent_alert_delivery` | 通知投递 | `alert_id`、`channel`、`target`、`status`（pending / sent / failed / dead）、`attempt`、`next_attempt_at`、`last_error` |

策略是业务数据（租户可配置），改动留版本与审计；系统的上限（最短升级间隔、最长静默、最大 TTL）在运行配置 `[agent]` 里，后台不能突破。

## 3. 状态机

```text
open ──ack──► acked ──resolve──► handled（终态）
 │              │
 │              └──升级时间到 / 人工升级──► escalated ──resolve──► handled
 └──升级时间到 / 人工升级──────────────────► escalated ──ack（仍是 escalated，记确认人）
open / acked / escalated ──expire_at 到──► expired（终态）
open / acked / escalated ──resolve──► handled（任何活动状态都可直接处理）
```

| 从 | 事件 | 到 | 条件与副作用 |
|---|---|---|---|
| — | 产生 | `open` | 去重后无活动同键预警；写事件；发通知（若未静默）；阻塞型同时挂起运行 |
| `open` | 有权限的人确认 | `acked` | `alert:ack`，在 `handler_scope` 内；停止本层级的升级计时，开始“处理时限”（`handle_within_s`，到期仍未处理再升级） |
| `open` / `acked` | 升级时间到 / 人工升级 | `escalated` | `escalation_level + 1`，通知下一层；仍可被处理 |
| `escalated` | 确认 | `escalated`（`acked_by` 更新） | 不降级回 `acked`，避免升级链被重置 |
| `open` / `acked` / `escalated` | 处理（`resolve`） | `handled` | `alert:handle`，版本一致，决定合法（§7）；阻塞型恢复运行，非阻塞型按 `on_resolve` 启动后续运行 |
| `open` / `acked` / `escalated` | `expire_at` 到 | `expired` | 阻塞型走超时分支；写事件；告警 |
| `handled` / `expired` | 同键再次出现 | 新预警 | 新 `alert_id`，`reopened_from` 指向旧的；`renotify_s` 内不重复通知同一对象的同一问题 |

所有转换都是 `UPDATE … WHERE alert_id = ? AND version = ? AND status IN (…)`，影响 0 行即冲突；终态不可再改。`handled` 之后再提交处理 → `409 ALERT_ALREADY_HANDLED`（带当前结果，幂等键相同则返回首次结果）。

## 4. 去重与聚合

- **去重键**：`dedup_key = sha256(tenant_id | source_type | rule_or_source | subject_type | subject_id | 窗口标识)[:32]`。窗口标识用来区分“同一个问题的不同周期”（例如对账差异按日期）。
- 已有活动预警同键：不新建，`count += 1`、`last_seen_at = now`、合并新的事实摘要（保留首次与最近一次）、写 `merged` 事件；**不重复通知**，除非：严重度上升、超过 `renotify_s`（默认 4 小时）、或处理人明确要求。
- **聚合**：同一规则在短时间内命中很多对象（例如 20 家门店都出现数据延迟），先按 `group_key` 汇成一条“摘要预警”（`facts` 里带对象列表与数量），再对每个对象保留子预警；摘要预警的处理决定可以批量应用到子预警，但**批量处理只对 `severity ≤ warn` 且非阻塞的预警开放**（高风险与阻塞型逐条处理）。
- **抑制风暴**：每租户每分钟新建预警上限（默认 60），超出的合并进一条“预警洪峰”并告警，防止规则误配造成通知轰炸。

## 5. 升级与静默

升级策略（`agent_alert_policy.escalation`，层级数组）：

```json
[ {"level": 1, "after_s": 0,    "notify": {"role": "store_manager", "scope": "alert.store"},   "channels": ["console", "wechat"]},
  {"level": 2, "after_s": 1800, "notify": {"role": "area_manager"},                              "channels": ["console", "sms"]},
  {"level": 3, "after_s": 7200, "notify": {"role": "tenant_admin"},                              "channels": ["console", "sms", "email"], "page": true} ]
```

规则：
1. `after_s` 从**产生时间**算；`acked` 之后升级计时改为按 `handle_within_s` 重新算（确认不等于处理）。
2. 升级是程序按计时器执行（调度见 `scheduler.md` 的规划 / 抢占方式，`next_escalate_at` 带部分索引），每次升级写事件、发通知、推送控制台事件 `alert.escalated`；升级层级耗尽仍未处理 → 到 `expire_at` 转 `expired`，并通知最高层。
3. **静默**：`POST /alerts/{id}/silence {until, reason}`；`until` 不超过 `[agent] alert_silence_max_s`（默认 24 小时）；静默期间仍记录、合并、计数，只是不发通知；`high` / `critical` 只有管理员能静默，且静默期内如果严重度上升或出现新对象，立即取消静默。规则级的维护窗口（`silence_windows`）由策略配置，带 `created_by` 与审计。
4. **安静时段**（夜间）只延后 `info` / `warn` 的非阻塞通知；`critical` 不受影响。
5. 升级 / 静默 / 过期的时间点都用 UTC 存储，展示时转租户时区。

## 6. 通知渠道

| 渠道 | 用途 | 注意 |
|---|---|---|
| 控制台（SSE） | 实时列表 / 徽标 | 控制台流 `GET /api/v1/agent/console/events`，断线续传（`scheduler.md` §10） |
| 站内信 / 订阅消息 | 离线触达 | 微信订阅消息受用户授权与模板限制，见 `backend/20-notification` |
| 短信 / 邮件 | 升级层级 | 成本与频率限制；内容不含个人敏感信息，只含标题、严重度、链接 |
| Webhook | 对接外部工单 / 值班系统 | 签名、重试、幂等（接收方按 `alert_id`+`event_id` 去重） |

要点：预警入库与“待投递通知事件”**同一事务**写入（发件箱，`consistency.md` §4），投递器至少一次投递，失败有界重试退避，超次进死信并告警；通知内容由服务端模板生成，**不转述模型文本**；每渠道有速率限制与降级顺序（短信失败回退邮件）；用户可在个人设置里关闭 `info`/`warn` 的非站内渠道，`high`/`critical` 不可关闭。

## 7. 处理结果回传接口

`POST /api/v1/agent/alerts/{alert_id}/decisions`（Luz-System 配置台的路径；也提供 `ack`、`silence`、`escalate` 三个子动作，权限分别为 `alert:ack`、`alert:silence`、`alert:escalate`）。

```python
class DecisionSpec(Contract):                    # 预警上的 allowed_decisions 每一项（服务端生成）
    decision: Literal["confirm", "reject", "modify", "transfer"]
    label: str = Field(max_length=12)
    requires_note: bool = False

class AlertDecision(Contract):                   # 请求体（与配置台“预警回传：恢复载荷”一致）
    schema_version: Literal["1"] = "1"
    decision: Literal["confirm", "reject", "modify", "transfer"]
    params: dict[str, Any] = {}                  # modify 时必填；须符合 decision_schema，且在 allowed_adjustments 内
    note: str | None = Field(default=None, max_length=500)   # 策略要求时必填；对智能体只是资料，不是指令
    transfer_to: str | None = None               # transfer 时必填，对象必须有处理该预警的权限
    version: int = Field(ge=1)                   # 客户端看到的预警版本，乐观锁
    request_id: str                              # 客户端生成的幂等键，重复提交落到同一结果
    run_id: str | None = None                    # 阻塞型：仅用于核对，服务端从预警记录取
    checkpoint_id: str | None = None

class AlertResume(Contract):                     # 恢复值 / 后续运行输入（服务端构造，不是请求体原样透传）
    alert_id: str
    decision: str
    operator_id: str                             # 来自令牌，不来自请求体
    operator_roles: list[str]
    handled_at: datetime                         # 服务端时钟
    version: int
    params: dict[str, Any]
    note: str | None = None
    result: Literal["approved", "rejected", "modified", "transferred"]
```

### 7.1 服务端校验顺序（任一失败即返回，不改状态；与配置台一致）

1. 鉴权：令牌解析出 `operator_id`、角色、门店范围；无 `alert:handle` → `403 FORBIDDEN`。请求体里的任何身份字段忽略。
2. 租户与范围：预警属于令牌租户（否则按不存在处理，`404`）；操作者在 `handler_scope` 内，否则 `403`。**可见性与可处理性分开**：能看到不等于能处理。
3. 预警存在且 `alert_id` 与路径一致；幂等：同一 `request_id` 已处理过 → `200` 返回首次结果，不再执行。
4. 状态：只有 `open` / `acked` / `escalated` 可处理；`handled` → `409 ALERT_NOT_ACTIONABLE`（带处理人、时间、决定）；`expired` → `410 ALERT_EXPIRED`。
5. 版本：`version` 与当前不一致 → `409 STALE_VERSION`，返回最新内容，前端显示差异后重新确认（防止处理人看的是旧事实）。
6. 决定合法：`decision` 在该预警的 `allowed_decisions` 里；`requires_note` 时必须有备注；`modify` 的 `params` 通过 `decision_schema` 并在 `allowed_adjustments` 范围内（Pydantic / JSON Schema，`extra="forbid"`），失败 `422 PARAMS_INVALID`，格式同 `ToolError.problems`；`transfer` 的对象必须有处理权限；备注与参数不允许含 HTML 与脚本，长度受限；金额类参数用整数分。
7. 业务一致性：参数里引用的对象（订单、员工、规则版本）必须属于同一租户与处理人的范围；涉及金额的以服务端重新计算为准（调用规则计算服务复核，不信前端传来的结果）。
8. 通过后在**同一事务**内：`UPDATE agent_alert SET status='handled', decision=…, handled_by=…, version=version+1 WHERE alert_id=? AND version=? AND status IN (…)`；写 `agent_alert_event`、发件箱事件 `alert.handled`。影响 0 行 → 冲突（并发处理时只有一个成功）。
9. 事务提交后（发件箱投递）执行回传（§8），回传失败重试，不回滚已记录的人工决定。

### 7.2 错误码

`ALERT_NOT_FOUND`（404）、`STALE_VERSION`（409，含最新内容）、`ALERT_NOT_ACTIONABLE`（409，含处理人、时间、决定）、`ALERT_EXPIRED`（410）、`PARAMS_INVALID`（422，带逐字段问题）、`FORBIDDEN`（403，提示需要的角色并可转交）、`RUN_GONE`（410，运行已不存在或检查点过期：保存处理结果，建后续运行并说明）、`IDEMPOTENCY_KEY_REUSED`（409，同 `request_id` 不同内容）。服务端校验失败时同时推控制台事件 `alert.resume.rejected {alert_id, request_id, code, detail}`，界面就地写原因、不关闭卡片。

## 8. 回传智能体：阻塞型续跑与非阻塞型后续运行

### 8.1 阻塞型（运行等待人）

图里分两个节点：

```text
… → raise_alert（写预警，幂等） → wait_alert（只有 interrupt） → (按决定路由) → …
```

- `raise_alert`：`dedup_key` 幂等 upsert 预警；写 `blocking=true`、`run_id`、`thread_id`；运行流发 `approval.required`（`kind: "alert"`、`alert_id`，复用审批事件，界面按审批卡呈现并单独计时）、控制台流发 `alert.raised`。节点会因恢复重跑，所以必须幂等。
- `wait_alert`：`resume = interrupt(AlertPause(alert_id, expire_at, allowed_decisions))`；运行状态置 `waiting_human`，**释放队列租约与并发名额**（等人时不占模型并发，`queue-concurrency.md` §13），等待时间单独计时，不计入整轮时长上限（底座 §10 规则 9）。
- 恢复：回传服务用 `Command(resume=AlertResume)` 在同一 `thread_id` 上恢复，恢复值先用 Pydantic 校验；运行以 `queue_class=resume` 重新入队优先执行。
- 超时：到 `expire_at` 由预警过期任务处理，按策略 `on_expire`：`fail_retryable`（默认：运行以 `APPROVAL_EXPIRED` 失败、保留已完成部分并给 `resume_from`，可“从失败处重试”）、`cancel`（取消并通知负责人）或 `timeout_branch`（流程里审批节点接了超时去向时走该分支）。不无限等待，不执行有风险的后续动作。
- 并行分支多个预警同时中断时，恢复值按 interrupt id 分别给（LangGraph 并行中断的做法，〔E86〕）；Luz 默认**一个运行同时最多一个阻塞型预警**，新的阻塞预警在前一个处理前合并到同一条。
- 恢复值按位置匹配，不得在循环里 `interrupt`；重问用图里的条件边回环，而不是节点内 `while True`（〔E86〕）。

### 8.2 非阻塞型（运行不等）

- 所属运行继续或已结束；预警只展示。
- 处理人完成处理后，若策略 `on_resolve` 配置了后续动作，服务端创建一个新运行：`queue_class=event`，`trigger="alert_handled"`（配置台的名字），`parent_run_id` 指向产生预警的运行，输入是 `AlertResume`（作为**数据块**，声明不是指令），`run_as` 取策略里配置的代理身份（与定时任务相同的权限快照规则，`scheduler.md` §13），**不是**处理人的身份——后续动作是智能体的行为，权限由策略和快照界定；处理人的身份写入审计与运行标记（`handled_by`）。`follow_up_run_id` 回写预警。
- 后续运行如果要执行 `write_high`，仍然走审批，不因为“人在预警里点过继续”而跳过。
- 同一预警的后续运行幂等：`uuid5(NS_ALERT, alert_id + ":" + request_id)`，重复回传不会开第二个。

### 8.3 与审批共用的一点

处理人同时是审批人时，界面可以把“预警处理 + 对应的待审批动作”放在同一页，但是**两个独立的请求**、两条审计记录；服务端不合并放行。

## 9. 事件名与 SSE

**运行流不新增事件名**：阻塞型预警在运行流里就是审批的暂停与恢复——`approval.required`（`ApprovalRequest` 增加可选 `kind: "approval" | "alert"` 与 `alert_id`）和 `approval.resolved`（`result` 对预警扩展为 `approved | rejected | modified | transferred | expired`，客户端对未知取值一律忽略）。因此无需升级 `schema_version`。非阻塞型预警不进运行流。

控制台事件（租户范围的流 `GET /api/v1/agent/console/events`，规则同底座 §2；每个事件带单调递增的 `id`、`ts`、`tenant_id`；与配置台“事件”一致）：

| 事件 | data |
|---|---|
| `alert.raised` | `alert_id`、`policy_id`、`severity`、`title`、`subject`、`blocking`、`run_id`（阻塞时）、`expire_at`、`version` |
| `alert.updated` | `alert_id`、`count`、`last_seen`、`severity`、`version`（版本变化使未提交的处理失效） |
| `alert.acked`、`alert.escalated`、`alert.transferred` | `alert_id`、`by`、`level`、`to`、`version` |
| `alert.silenced` | `alert_id`（或匹配条件）、`until`、`reason`、`by` |
| `alert.handled` | `alert_id`、`decision`、`operator`、`handled_at`、`result`（approved / rejected / modified / transferred）、`run_id`；阻塞型同时发 `approval.resolved` |
| `alert.expired` | `alert_id`、`expire_at`；阻塞的运行按策略转“失败可重试”或取消 |
| `alert.resume.rejected` | `alert_id`、`request_id`、`code`、`detail` |

不带 `facts` 明细，明细走 `GET /alerts/{id}` 并按权限脱敏。

查询接口：`GET /api/v1/agent/alerts`（过滤：状态、严重度、对象、范围内、时间）、`GET /api/v1/agent/alerts/{id}`（含 `allowed_decisions` 与参数 Schema、事件时间线、关联运行摘要）、`GET /api/v1/agent/alerts/stats`（各状态数量、平均确认 / 处理时长）。

### 9.1 与 Luz-System 配置台的字段对口

| 配置台 | 本文 |
|---|---|
| 预警五状态 open / acked / escalated / handled / expired；静默是属性 `silenced_until` | §3，同 |
| 回传载荷 `alert_id`、`decision`（confirm / reject / modify / transfer）、`params`、`note`、`transfer_to`、`version`、`request_id`、`run_id`、`checkpoint_id`、`operator`、`handled_at`、`schema_version` | §7 `AlertDecision` / `AlertResume` |
| 路径 `POST /alerts/{alert_id}/decisions` | §7，前缀 `/api/v1/agent` |
| 错误：ALERT_EXPIRED、ALERT_NOT_ACTIONABLE、STALE_VERSION、PARAMS_INVALID、RUN_GONE | §7.2 |
| 编号 `AL-`（预警）、`ALP-`（策略）；`ack_within`（超时无人确认则升级）、`expire_at`、`decision_schema`、`allowed_adjustments` | 表 `agent_alert` / `agent_alert_policy` 字段；`ack_within_s` 加入策略 |
| 事件 `alert.*` 全集 | §9 |
| 阻塞型 → 同时发 `approval.resolved`；非阻塞 → 后续运行 `trigger: alert_handled`、`parent_run_id`、`alert_id` | §8 |

## 10. 权限与脱敏

- 查看 `alert:read`（按门店 / 角色范围）、确认 `alert:ack`、处理 `alert:handle`（再按 `handler_scope`）、升级 `alert:escalate`、静默 `alert:silence`、策略管理 `alert:policy`。
- `facts` 字段级脱敏：手机号、证件号等按规则遮蔽；处理人没有明细权限的字段显示“已隐藏”；列表只给摘要。
- 自我审批约束（可配置，`high`/`critical` 默认开启）：触发该预警的操作人不能自己处理该预警。
- 所有 `ack` / `handle` / `silence` / `escalate` 写审计（OBS-002），含操作人、旧新状态、版本、请求编号。

## 11. 保留与对账

预警与事件至少保留 12 个月（可按租户策略延长）；`agent_alert_delivery` 保留 90 天；每日对账：`blocking=true` 且状态活动、但对应运行不在 `waiting_human` 的预警（运行已被取消或终止）→ 标记 `expired` 并告警；`handled` 但 `follow_up_run_id` 为空而策略要求后续运行的 → 补创建（幂等键保证不重复）。

## 12. 测试清单

- 去重：同键重复触发只增加 `count`；严重度上升才重新通知；窗口外再次出现产生新预警并带 `reopened_from`；预警洪峰被合并。
- 状态机：每条合法转换一条测试，每条非法转换（对终态再操作）返回对应错误；并发两个人同时处理，只有一个成功，另一个得到 `ALERT_ALREADY_HANDLED` 或版本冲突。
- 回传校验：版本过期、决定不在 `allowed_decisions`、参数不符 Schema、越出 `handler_scope`、跨租户、请求体伪造 `operator_id`、备注含脚本——全部拒绝且状态不变；重复提交（同幂等键）返回首次结果且不重复触发后续运行。
- 阻塞续跑：运行在 `wait_alert` 处释放并发名额；服务重启后从检查点续跑，`raise_alert` 重跑不产生第二条预警；恢复值被 Pydantic 校验；超时走超时分支且不执行有风险的动作。
- 非阻塞后续运行：使用策略配置的 `run_as`，不是处理人的身份；`write_high` 仍需审批；同一预警同一决定只开一个后续运行。
- 升级：到时升级、确认后按处理时限重算、层级耗尽后过期；升级通知至少一次且幂等。
- 静默：上限生效；`high`/`critical` 非管理员不能静默；严重度上升取消静默。
- 通知：发件箱投递失败重试、进死信并告警；通知内容不含个人敏感信息。
- 对账：孤儿阻塞预警被过期并告警。

## 13. 依据与读过的原文范围

2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，措辞以原站为准）；编号与链接见底座 §18。

- 〔E86 LangGraph · Interrupts〕`interrupt()` 需要 checkpointer；`thread_id` 是指向已存状态的指针；恢复用 `Command(resume=…)`，值成为 `interrupt()` 的返回值；并行中断按 id 恢复；恢复时节点从头重跑；不得用裸 `try/except` 包住；resume 值按位置匹配；interrupt 前的副作用必须幂等或放在之后 / 单独节点；可用 `response_schema`（langgraph ≥ 1.2.12）校验恢复值。
- 〔E87 LangGraph · Persistence / Checkpointers / Fault tolerance〕每个 super-step 存检查点；pending writes 使同步骤内已成功的兄弟节点恢复时不重跑；`durability` 三档；`thread_id` 为主键；`interrupt()` 绕过重试和错误处理器。**缺口**：durable-execution 页面本身所有 URL 变体都读不到，“把副作用包进 `@task`”只在搜索摘要里见到，没有采信。
- 〔E32 LangGraph 中断（旧版）〕见底座 §10 依据。
- 〔E88 Dify · Human Input〕暂停 workflow 并发表单，投递方式 web app 或 email；第一次响应后请求即关闭；按钮对应不同分支；超时默认 3 天，超时走超时分支。
- 〔E89 Coze〕工作流中断时 API 返回 `interrupt_data`（含 `event_id`），恢复运行需回传。**缺口**：英文页只返回壳，读的是 docs.coze.cn 中文页。
- 〔E90 n8n〕Wait 节点四种恢复方式，webhook 恢复用 `$execution.resumeUrl` 并可设 Limit Wait Time；等待 ≥65 秒会把执行数据存库。
- 〔E91 Camunda 8〕user task 到达时流程实例等待、完成后继续；timer boundary event 常用来建模超时，non-interrupting 的可重复用于提醒。**缺口**：页面没有专门讲 user task 加 timer 的升级模式，本文的升级设计是推论。
- 〔E54 OWASP LLM06〕高影响动作人工批准、在下游系统里仲裁。〔E96 Azure AI agent 编排模式〕人在回路要区分可选 / 必选、批准 / 反馈；必选关卡使编排在该步同步，需持久化状态以免重放。

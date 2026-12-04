# 智能体运行队列与高并发

适用：智能体运行（run）的接入排队、优先级与公平调度、模型 API 限流、批量与定时运行错峰、worker 扩缩与停机。底座 §2 规定了三级并发上限、`run.queued`、429 与 `Retry-After`；本文把它们展开成可实现的契约（表、键、状态机、伪代码）和选型对照。
参考代码：`agent/01-app`（接入与队列，待建；差距 G02）、`agent/08-resilience`（重试、熔断、预算）、`agent/11-observability`（指标）；本文伪代码即第一版实现的验收依据。
相关规范：AGENT-004、AGENT-016、AGENT-024、AGENT-025、RESIL-001、RESIL-002、OBS-003、ABUSE-001；依据编号 E55–E70 见 `references/agent-foundation.md` §18。

## 1. 目标与不变量

| # | 不变量 | 怎么保证 |
|---|---|---|
| 1 | 接受快、执行慢：`POST /runs` 只校验、幂等登记、入队，1 秒内返回 202 | 入口不调模型；拒绝路径只查计数器，不做重活 |
| 2 | 队列有界：深度、年龄、预计等待三个上限，超出立刻 429 | `queue_max`、`queue_max_wait_s`、`queue_timeout_s`（底座 §16） |
| 3 | 任何一个租户、用户、会话都占不满全部容量 | 全局 / 租户 / 用户 / 会话四级并发配额 + 公平调度 |
| 4 | 先做已经开始的工作：审批与预警恢复、会话内后续消息优先于新开始的批量工作 | 优先级类别 + 老化（§2、§4） |
| 5 | 排队中的运行可取消、可过期、不会在用户放弃后还占用模型 | 原子取消、`deadline_at`、领取时再检查（§8） |
| 6 | 至少一次投递，执行幂等：worker 崩溃后别的 worker 接手，不重复写 | 租约 + 心跳 + 幂等键（§5、§13） |
| 7 | 拒绝比处理便宜；过载信号向上游传递，不吞掉 | 入口顺序由便宜到贵检查；模型 429 回到队列而不是无限重试（§7、§9） |

扩容不是第一反应：生产速度长期大于消费速度时先在入口限流，无界扩容只会把压力推给模型和后端（底座 §2 规则 12，〔E06〕〔E57〕）。

## 2. 队列类别与车道

对齐 Luz-System《智能体平台配置台设计规范》：**优先级车道**（加急 `urgent` / 普通 `normal` / 批量 `batch`）决定出队顺序和席位；**成本车道**（快 `fast` / 慢 `slow`）按意图预估成本分 worker 池，慢任务不挡快任务。两者是两件事，字段分开：`lane`（优先级车道）与 `cost_lane`。

| 来源类别 `queue_class` | 谁产生 | 优先级车道 `lane` | 最长排队 | 说明 |
|---|---|---|---|---|
| `resume` | 审批、预警处理后的恢复；会话内“当前回复完成后处理”的下一条 | urgent（自动进入，不需要权限） | 120 秒（`queue_timeout_s`） | 已开始的工作优先，用户正在等 |
| `interactive` | 用户发消息 | normal | 120 秒 | 聊天主流量；发起人可降为 batch，升 urgent 需要权限并占租户加急席位 |
| `event` | 预警回传产生的后续运行、外部事件触发 | normal | 300 秒 | 可延后几分钟，但不能无限等 |
| `scheduled` | 定时任务触发的运行（`scheduler.md`） | batch（默认） | 按任务配置（默认等于 `misfire_grace_s`） | 过了最晚开始时间按 misfire 策略处理，不再排队 |
| `batch` | 批量导入、重算、评测、知识库重建 | batch | 24 小时 | 只用空闲和保留席位；错峰释放（§11） |

规则：
1. **按优先级车道出队，同一车道内再按租户加权轮转**（§4）。多消费者池：高优先级独立资源，一类拥堵不拖垮另一类（〔E55〕）。配置台改的是各车道的权重、保留席位和份额上限（初始建议 `urgent` 4 : `normal` 2 : `batch` 1），不是请求里的字段。
2. **席位**：`batch` 有保留席位（至少 1 个并发，防饿死）；`urgent` 占用的并发不超过租户加急席位占比（`share_cap`，初始 25%），防止“加急”被滥用成普通。
3. **老化**：排队超过车道老化时间的运行升一级——`batch→normal` 默认 600 秒，`normal→urgent` 默认 300 秒（配置键 `aging_s`）；每次升级写 `queue.priority_changed` 事件（`by: "aging"`）并重算位置。单个池内严格优先会让低优先级一直等（〔E55〕建议动态提升老消息的优先级；RabbitMQ 的 quorum 队列严格优先会无限期延迟低优先级，〔E67〕）。
4. **成本车道**：`cost_lane` 由意图表登记的预估成本决定（只读短任务 → fast；长任务、多工具 → slow），用历史中位数校正，**不由模型决定**；两个池独立 worker，慢车道的并发上限 ≤ 全局 `max_running` 的 `slow_lane_share`（默认 0.3）。
5. 优先级与成本车道都是内部属性，**不由请求体决定**：`queue_class` 与 `lane` 由接入层按触发来源设置，请求里写的优先级一律忽略；用户可发起的只有“降为批量”和（有权限时）“升为加急”（§8 的改优先级接口）。
6. 优先级队列的前提是“同类工作彼此独立”；强顺序依赖的工作（同一会话的消息）靠会话内串行（每会话 1 个并发）保证，不靠优先级（〔E55〕不适合跨优先级有顺序依赖的任务）。
7. **降级——批量延后**：队列深度超过软上限（`shed_start_ratio`，默认 70%）时暂停 `batch` 车道出队；设了 `defer_ok` 的计划任务顺延到低峰窗口，触发记录标 `skipped(peak_deferred)`；恢复后按计划的 misfire 策略处理；`urgent` 与 `normal` 照常。降级的开启与恢复都写事件和审计。

## 3. 多级并发配额与准入

### 3.1 配额表

| 层级 | 并发（running） | 排队（queued） | 速率 | 默认 | 配置键 / 位置 |
|---|---|---|---|---|---|
| 全局（每实例） | `max_running` | `queue_max` | — | 32 / 200 | `[agent]`，重启生效（连接池） |
| 租户 | `tenant_max_running` | `tenant_queue_max` | `tenant_runs_per_min` | 8 / 80 / 300 | 默认上限在 `[agent]`；单租户覆盖在表 `agent_quota_policy`（配置台对象 `QP-*`，不超过全局值） |
| 用户 | `user_max_running` | — | `user_runs_per_min`、`user_daily_runs` | 2 / — / 20、200 | 租户管理员在配置台设，不超过租户值 |
| 会话 | 1（固定） | `conversation_pending_max` | — | 1 / 3 | 固定值 |
| 模型（供应商 × 型号 × 密钥） | 受 RPM / TPM 令牌桶约束（§9） | — | `model_rpm`、`model_tpm_in`、`model_tpm_out` | 取供应商控制台的组织级限额，留 20% 余量 | `[agent.models.<别名>]` |
| 批量 | `batch_max_running` | `batch_max_queued` | — | 4 / 5000 | `[agent]`（`lanes.batch.reserved_slots` 是其中的保留席位） |

下级之和可以超过上级（超配），但任何时刻都不得突破上级上限；拒绝响应写明被哪一级拒绝（`scope`），界面据此写对话。键名与配置台一致：`user_max_running`、`user_runs_per_min`、`user_daily_runs`、`tenant_daily_budget_cents` 来自底座运行配置，`tenant_max_running`、`tenant_queue_max`、`lanes`、`aging_s` 是租户级新增键，由配置台保存、不超过配置文件里的全局值。

“全局”按实例配置，多实例部署时全局准入看**共享计数器**（Redis 或数据库），不是各实例各数各的；模型配额按供应商账号共享，不按实例拆。租户 / 用户覆盖值是业务数据（跟套餐走），放表里由平台管理员维护；系统默认和上限放运行配置文件（`config-logging.md` §2），后台不改默认值。

### 3.2 入口准入顺序（由便宜到贵）

`POST /conversations/{cid}/runs` 依次检查，任一失败立即返回，不入队、不登记幂等（校验失败的请求不保存结果，〔E09〕）：

1. 令牌 → 身份（`UNAUTHORIZED`）；请求体校验（`VALIDATION_FAILED`，422）。
2. 幂等：`(tenant_id, user_id, conversation_id, client_message_id)` 已有 → 返回同一 `run_id`。
3. 每日预算：用户每日运行数、租户每日费用（`BUDGET_EXCEEDED`，429，无 `Retry-After`，次日恢复）。
4. 速率：用户 / 租户每分钟运行数（`RATE_LIMITED`，429 + `Retry-After`）。
5. 会话待发送：`conversation_pending_max`（`QUEUE_FULL`，429，`scope: conversation`）。
6. 租户 / 用户排队长度、全局队列长度（`QUEUE_FULL`，429 + `Retry-After`）。
7. 预计等待 > `queue_max_wait_s`（`QUEUE_FULL`，429 + `Retry-After`）。
8. 通过：写 `agent_run_queue`（状态 `queued`）、递增各级 queued 计数、返回 `202`（或 `status: running` 若可立即领取）。

“让拒绝比处理便宜”：1–7 只读令牌解析结果与计数器（Redis `INCR`/`GET`），不查业务库、不解析大请求体；压测要单独压拒绝路径（〔E57〕）。

### 3.3 计数器与对账

热路径用 Redis 计数器：`aq:run:{scope}:{id}`（running）、`aq:que:{scope}:{id}`（queued），`scope ∈ global|tenant|user|conv`。计数以数据库为准：每分钟一次对账任务按 `agent_run_queue` 实际行数重算计数器，偏差 > 1 记告警并以数据库修正（计数器会因崩溃漏减）。Redis 不可用时降级为数据库计数（慢但正确），并把全局上限收紧到 50%。

## 4. 公平调度

目标：一个吵闹的租户不能拖慢其他租户；同一租户内用户之间也轮转（〔E60〕按租户 / 工作负载执行配额，超配额用 429 而不是 503，让可用性指标反映真实原因）。

调度单位是**租户分片的子队列**：同一类别内，每个租户一个子队列，租户内按用户轮转，最后 FIFO。

```python
def pick_next(cost_lane, now):                  # 每个空闲 worker 槽位调用一次
    for lane in ("urgent", "normal", "batch"):  # 先看优先级车道；batch 另有保留席位，urgent 受 share_cap 约束
        if lane == "batch" and above_soft_limit() and not reserved_slot_free():
            continue                                            # 批量延后（§2 规则 7）
        cls = classes_in(lane)
        tenants = [t for t in active_tenants(lane, cost_lane)
                   if running(t) < tenant_max_running(t)         # 租户配额未满
                   and not model_bucket_blocked(t, cls)]
        while tenants:
            t = weighted_deficit_round_robin(tenants)            # 见下
            run = pop_oldest_eligible(t, lane, now)               # 内部按用户轮转，跳过 user_max_running 已满的用户、
                                                                 # 同会话已有运行的消息、not_before > now 的运行
            if run is None:
                tenants.remove(t); continue
            if run.deadline_at <= now:                           # 用户早已放弃：过期，不执行
                mark_expired(run); continue
            return lease(run)
    return None
```

加权轮转（deficit round robin 的最小实现）：每个租户有 `weight`（默认 1，套餐可调）和 `deficit`；每轮给每个活跃租户加 `quantum × weight`，领取一次扣 1，`deficit < 1` 的跳过；这样权重 2 的租户每轮领取机会是权重 1 的两倍，且不会被饿死。**单进程的实现用内存堆；多进程用数据库领取（§5.2）时，用“租户最近领取时间”排序近似轮转**：先取 `last_served_at` 最早的合格租户，再取它最早的合格运行。

必须测试的性质：
- 租户 A 提交 1000 条、租户 B 提交 10 条，B 的第一条等待时间不随 A 的积压增长；
- 权重 2:1 时，长期领取比例接近 2:1；
- `urgent` 在任何积压下都先于 `normal`；`batch` 的保留席位始终有一个；慢任务不挡快任务；
- 过期的运行不会被领取。

## 5. 数据模型与状态机

### 5.1 表 `agent_run_queue`

通用列 `id`、`created_at`、`updated_at` 同模块详设约定，不列出。

| 字段 | 类型 | 说明 |
|---|---|---|
| `run_id` | VARCHAR(40) | 主键之外的唯一业务键，`run_` 前缀 |
| `tenant_id` / `user_id` / `conversation_id` | VARCHAR(64) | 来自令牌与会话，不来自请求体 |
| `run_as` | VARCHAR(64) | 定时 / 事件触发时的代理身份（scheduler.md §7）；用户发起时为空 |
| `queue_class` | VARCHAR(16) | resume / interactive / event / scheduled / batch（来源类别） |
| `lane` | VARCHAR(8) | 优先级车道：urgent / normal / batch |
| `cost_lane` | VARCHAR(8) | 成本车道：fast / slow |
| `priority` | SMALLINT | 车道序号（urgent 0、normal 1、batch 2），老化时改变 `lane` 与它 |
| `lane_changed_by` | VARCHAR(16) | aging / owner / admin / 空 |
| `weight_key` | VARCHAR(64) | 公平调度的分片键，默认 `tenant_id` |
| `status` | VARCHAR(16) | 见 5.3 |
| `enqueued_at` / `not_before` / `deadline_at` | TIMESTAMPTZ | 入队、最早可执行、最晚开始（超过即过期） |
| `lease_owner` / `lease_until` | VARCHAR(64) / TIMESTAMPTZ | 领取者与租约到期 |
| `attempts` / `max_attempts` | SMALLINT | 领取次数（含租约过期重领）与上限（默认 3） |
| `est_tokens_in` / `est_tokens_out` | INTEGER | 入队时估算，用于模型 TPM 预留 |
| `dedup_key` | VARCHAR(128) | 合并 / 去重键（§10），无则空 |
| `payload_ref` | VARCHAR(128) | 请求体存放位置，队列行不放大文本 |
| `replay_of` | VARCHAR(40) | 由死信重放产生时指向原 `run_id` |
| `last_error` | VARCHAR(200) | 最近一次失败的错误码与摘要，不含原文 |

索引：`(cost_lane, status, not_before, priority, enqueued_at)` 用于领取；`(tenant_id, status)`；`(conversation_id, status)`；唯一 `(run_id)`；部分索引 `WHERE status IN ('queued','leased','running')` 给对账用。

### 5.2 领取（Postgres，行级锁跳过）

```sql
-- eligible 是应用层先算出的“未超租户 / 用户并发”的 tenant_id 列表
WITH picked AS (
  SELECT run_id FROM agent_run_queue
   WHERE status = 'queued' AND cost_lane = :cost_lane AND not_before <= now()
     AND tenant_id = ANY(:eligible_tenants)
   ORDER BY priority, enqueued_at              -- 老化由清理任务按 aging_s 升级 lane / priority，领取只看当前值
   FOR UPDATE SKIP LOCKED LIMIT 1)
UPDATE agent_run_queue q
   SET status = 'leased', lease_owner = :worker, lease_until = now() + make_interval(secs => :lease_s), attempts = attempts + 1
  FROM picked WHERE q.run_id = picked.run_id
RETURNING q.*;
```

`FOR UPDATE SKIP LOCKED` 让多个 worker 同时领取而不互相等待；PostgreSQL 文档说明它会给出“不一致的视图”，不适合通用查询，但正适合多消费者访问队列式表（〔E81〕）。带 `ORDER BY` 的加锁语句在 READ COMMITTED 下行序可能因并发更新而与预期不符（〔E81〕），公平性只要求近似，正确性（不重复领取）不受影响。领取之后在**事务外**调模型；事务里不调外部接口（`consistency.md` §2）。

会话准入和事件追加用两条独立数据库连接验收。先锁会话行再查活动运行，先锁运行行再分配事件序号。SQLite 可在业务读取前进入 `BEGIN IMMEDIATE`。测试让第一条连接停在提交前，用第二条连接争用同一资源。核对会话仅创建一次、序号连续，并向终态事件写入处注入错误，验证状态、事件与助手消息共同回滚。

使用外部消息代理时，在同一事务写入业务状态和待派发记录。提交后发送稳定作业 ID，消费者据此读取数据库状态及权限。发送成功和回执写入之间也可能中断，待派发记录支持重投，执行阶段用数据库锁或可撤销的领取凭据保护。验收分别注入发送失败、回执丢失后的重复送达和 worker 执行中退出，核对同一业务 ID、事件回放和写操作账本。结果未知的写入进入人工核对。 [事务 outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) · [PostgreSQL 咨询锁](https://www.postgresql.org/docs/17/functions-admin.html#FUNCTIONS-ADVISORY-LOCKS)

部署联验可实际停止隔离消息代理，在离线期间提交业务任务并替换 API 进程。恢复原队列持久卷后，核对待派发记录、运行编号、已发布事件前缀和同一次业务动作。分别记录派发尝试、消息接收和工具实际调用次数。

### 5.3 状态机

```text
queued ──lease──► leased ──start──► running ──► succeeded
   │                 │                  ├────► failed          （不可重试错误 / 重试用尽且不进死信）
   │                 │                  ├────► cancelled
   │                 └─租约过期─► queued（attempts 已 +1；attempts ≥ max_attempts → dead）
   ├─cancel──► cancelled
   ├─deadline_at 到─► expired（事件 run.failed QUEUE_TIMEOUT）
   └─running 中 worker 崩溃：租约过期 → queued 或 dead（从检查点续跑，已完成步骤不重做）
failed(可重试, 例如 MODEL_UNAVAILABLE) ──退避──► queued（not_before 推后，attempts 不清零）
dead（死信）──人工重放──► 新 run_id 的 queued（replay_of = 原 run_id）
```

状态只经条件更新改变（`WHERE status = 旧状态`，影响 0 行即放弃），同 `luzback.StateMachine` 的规则。每次转换写 `agent_run_events`（事件日志，供 SSE 续传）和指标。

### 5.4 Redis 键（热路径）

| 键 | 类型 | 用途 | 过期 |
|---|---|---|---|
| `aq:run:{scope}:{id}` / `aq:que:{scope}:{id}` | 计数 | 各级 running / queued | 无；每分钟对账 |
| `aq:rate:{scope}:{id}:{yyyymmddhhmm}` | 计数 | 每分钟运行数 | 120 秒 |
| `aq:eta:{cost_lane}:{lane}` | Hash（`svc_median_ms`、`samples`、`free_slots`） | 预计等待计算 | 无 |
| `tb:{provider}:{model}:{rpm\|tpm_in\|tpm_out}` | Hash（`tokens`、`ts`、`blocked_until`） | 模型令牌桶（§9） | 无 |
| `aq:dedup:{hash}` | 字符串（`run_id`） | 请求合并（§10） | 合并窗口 |
| `aq:hb:{worker}` | 字符串 | worker 心跳 | 30 秒 |

## 6. 预计等待时间

给用户的是“预计 X 秒后开始”，不是承诺；目标是误差不让用户觉得被骗，且用于准入判断。算法与 Luz-System 配置台一致：**预计等待 = 本车道排在前面的可出队运行数 ÷ 本车道有效并发 × 同类运行执行时长的中位数**。

```python
def eta_seconds(run):
    ahead = count_ahead(run)                    # 同成本车道内会先被调度的运行数（高优先级车道、更老的、公平调度排在前的）；排队与审批等待不计入
    stats = service_stats(run.intent, run.agent) # 同一智能体、同一意图最近完成的运行：中位数执行时长 + 样本数
    if stats.samples < 20:
        return None                              # 样本少于 20 次：只显示“第 N 位”，不编造秒数
    effective = max(1, lane_capacity(run.cost_lane) - reserved_for_other_lanes(run))
    return round_to_5s(ahead / effective * stats.median_s)
```

规则：
1. `ahead` 按公平调度后的顺序估算，不是简单的队列位置；宁可略高，不要略低。
2. `run.queued` 的 `position` / `eta_s` 在位置变化时更新，**最多每秒一次**（底座 §2），位置不变时每 5 秒刷新一次预计值；`eta_s` 取整到 5 秒（配置台的显示规则），数字不跳动；`eta_s` 为 `null` 表示样本不足。界面实际等待超过预计的 2 倍时改显示“比预计久”。
3. 准入判断用同一函数：`eta_s > queue_max_wait_s`（默认 60）即 429；`eta_s` 为 `null`（样本不足）时只按队列长度判断。
4. 上线后监控估算误差：预计与实际等待之差的中位数持续偏大时，重新校准“同类运行”的取样范围。
5. **Retry-After**：`max(1, ceil(eta_s − queue_max_wait_s))` 再乘随机 0.8–1.2（抖动，避免被拒的客户端同时回来）；全局过载 / 熔断时取熔断剩余时间。值是整数秒（MDN `Retry-After`，〔E10〕）。
6. 超过最长排队（`queue_timeout_s`）转 `run.failed`（`QUEUE_TIMEOUT`）。

## 7. 背压：429、503 与主动卸载

| 情形 | 状态码与错误码 | 头 | 谁的责任 | 界面 |
|---|---|---|---|---|
| 租户 / 用户 / 会话配额、速率超限 | 429 `RATE_LIMITED` / `QUEUE_FULL` | `Retry-After` | 调用方超配额 | “预计 X 秒后可用” |
| 每日次数 / 费用用完 | 429 `BUDGET_EXCEEDED` | 无 | 调用方 | 次日再试或联系管理员 |
| 全局队列满、预计等待超限 | 429 `QUEUE_FULL` | `Retry-After` | 系统容量 | 同上 |
| 模型熔断打开 / 全部模型不可用 | 503 `MODEL_UNAVAILABLE` | `Retry-After`（熔断剩余） | 依赖 | 预计恢复时间 |
| 助手停用 | 503 `DISABLED` | — | 运维开关 | 维护提示 |

429 响应体（与配置台一致）：`{code, scope, reason, retry_after_s, estimated_wait_s}`，其中 `scope ∈ global | tenant | user | conversation`（被哪一级拒绝），`reason ∈ QUEUE_FULL | RATE_LIMITED | BUDGET_EXCEEDED`（与底座错误码一致），`estimated_wait_s` 可为空。界面据此自动按 `Retry-After` 用同一个 `client_message_id` 重试（最多 3 次，期间显示预计等待，不报失败），`BUDGET_EXCEEDED` 不自动重试。

要点：
1. 用 429 表示“你超了配额”，503 表示“服务现在处理不了”，并带 `Retry-After`；返回里说明超的是哪一项（用户级、租户级、全局），让调用方能有目的地重试（〔E57〕〔E60〕）。
2. **主动卸载**：队列深度超过 `queue_max` 的 70% 起，按线性概率拒绝新运行，**先拒 `batch`，再拒 `normal`，最后才动 `urgent`**，到 100% 全拒；以 p99 等待时间对照目标作触发更稳；不要等到完全满了才拒绝，那时延迟已经崩了（〔E57〕主动卸载，〔E61〕入口节流随队列深度缩放）。
3. **不吞掉下游的过载信号**：模型 429 / 529 不在 worker 里静默重试到天荒地老，而是回到队列（§9.3），并让准入的 ETA 反映出来，调用方才会慢下来（〔E57〕Retry Storm 反模式，〔E58〕重试要与限流协调）。
4. 重试只在一层：客户端对 429 按 `Retry-After` 重试（有上限、带抖动）；服务端对已接受的运行不在多层重复重试（〔E62〕多层重试会按层数相乘）。
5. 不用缓存代替限流：缓存降低平均负载，不界定峰值（〔E57〕）。

## 8. 取消、过期与死信

**取消**（`POST /runs/{run_id}/cancel`）：
- `queued`：`UPDATE … SET status='cancelled' WHERE run_id=? AND status='queued'`，影响 1 行即成功；递减各级 queued 计数；推送 `run.cancelled`（`completed_steps: 0`）。
- `leased` 但尚未开始：同上先转 `queued` 再取消（租约持有者开始前会复查状态）。
- `running`：设取消标记；引擎每个节点前检查（`workflow-engine.md` §6）；不能取消的外部调用等它结束后丢弃结果（底座 §14 规则 8）。
- 已终态：返回 200 与现状，幂等。
- 发起人可取消自己的排队中运行；管理员可取消任意排队中的运行，**必填原因**并通知发起人（权限 `agent:queue:cancel`）。

**改优先级**：`PATCH /api/v1/agent/runs/{run_id}/priority {lane, request_id}`。发起人可把 `normal` 降为 `batch`；升 `urgent` 需要权限 `agent:queue:expedite` 并占租户加急席位，席位满时拒绝并写原因；管理员调整写审计。改动后重算位置并推 `run.queued` 更新、控制台推 `queue.priority_changed`；同一 `request_id` 的重复改动只生效一次。

**过期**：`deadline_at = enqueued_at + queue_timeout_s`（调度 / 批量类按各自窗口）。清理任务每 10 秒把过期的 `queued` 转 `expired` 并推 `run.failed`（`QUEUE_TIMEOUT`）；领取时也检查（§4 伪代码），两道保险。用户已放弃的工作不应继续占用容量（〔E61〕）。

**死信**：满足任一条进入 `dead` 并写 `agent_run_dead`：`attempts ≥ max_attempts`；同一错误码（不可重试类）连续 2 次；检查点损坏。
| 字段 | 说明 |
|---|---|
| `run_id` / `tenant_id` | 原运行 |
| `reason` | attempts_exhausted / poison / checkpoint_corrupt |
| `error_code` / `last_error` | 最后一次错误 |
| `payload_ref` / `checkpoint_ref` | 重放所需 |
| `dead_at` / `replayed_by` / `replayed_at` / `replay_run_id` | 重放记录 |

- **死信 > 0 即告警**（底座 §11；Amazon 对死信队列里出现任何消息都告警，因为意味着有缺陷，〔E61〕）。
- **重放**：`POST /api/v1/agent/admin/dead-runs/{run_id}/replay`（权限 `agent:replay`，与查看权限分开）→ 新 `run_id`，`replay_of` 指向原运行；**只读步骤重做；写入只在带幂等键时重做，已成功的写入跳过；高风险写入重新走审批**；同一条死信重复重放只生效一次（幂等键 `dead_id + request_id`）；重放失败再入死信后可再次重放，累计最多 3 次。重放用的是**原运行的身份快照**（租户、用户、`run_as`、权限快照），不是操作人的；每次重放写审计。
- **死信页操作**：查看、重放、丢弃（必填原因）、批量重放（限速，SQS 的重驱动同样要限速，〔E70〕）；死信有保留期，到期清理；死信数量上升本身是一条预警；进入死信时推 `queue.dead_lettered {run_id, request_id, reason, has_writes}`。死信原因含：重试用尽、排队超时、毒消息。
- 重放前先修好原因；同一原因重放仍失败的，不再回到死信，转人工处理。

## 9. 模型 API 限流（RPM / TPM 令牌桶）

### 9.1 供应商口径（读过的事实）

- Anthropic：按令牌桶算法限流，容量持续补充而不是固定时间窗重置；60 RPM 可能被实施为每秒 1 个，短突发即可触发 429；度量 RPM、输入 TPM（ITPM）、输出 TPM（OTPM），其中只有未缓存的输入计入 ITPM（缓存读取多数模型不计）；429 带 `retry-after`（秒），并非每个 429 都带；响应头 `anthropic-ratelimit-*-remaining/reset` 给出余量（〔E05〕〔E63〕）。
- 花费上限触发的 429（错误码 `enforced_spend_limit_reached`）不带 `retry-after`，重试到次月 1 日 UTC 都会失败，必须按错误码区分，不能当瞬时限流重试（〔E63〕）。
- OpenAI：以 RPM、TPM 等度量，先到的限制触发；失败的请求也计入每分钟限额；用量按 `max_tokens` 与估算 token 数的较大者计，所以 `max_tokens` 设得贴近预期输出可减少浪费；有 `Retry-After` 时作最小等待再加随机抖动（〔E64〕）。两家口径不同，**桶的预留量按供应商适配**，不要共用一个公式。
- 限额是组织 / 项目级，不是每用户的；随模型不同（〔E63〕〔E64〕）。所以 Luz 的用户、租户配额必须在自己这一层做，不能指望供应商的 429 来公平。

### 9.2 桶设计

每个 `(provider, model, api_key_alias)` 三个桶：`rpm`（单位：请求）、`tpm_in`、`tpm_out`（单位：token）。容量 = 每分钟限额 × `burst_seconds`/60（默认突发 10 秒），补充速率 = 限额/60 每秒；限额取供应商控制台值的 80%（余量给其他进程与估算误差）。

```lua
-- KEYS[1]=桶键  ARGV: now_ms, rate_per_ms, capacity, cost
local b = redis.call('HMGET', KEYS[1], 'tokens', 'ts', 'blocked_until')
local tokens = tonumber(b[1]) or tonumber(ARGV[3]); local ts = tonumber(b[2]) or tonumber(ARGV[1])
if b[3] and tonumber(b[3]) > tonumber(ARGV[1]) then return {0, tonumber(b[3]) - tonumber(ARGV[1])} end   -- 被 429 暂停
tokens = math.min(tonumber(ARGV[3]), tokens + (tonumber(ARGV[1]) - ts) * tonumber(ARGV[2]))
if tokens >= tonumber(ARGV[4]) then
  redis.call('HSET', KEYS[1], 'tokens', tokens - tonumber(ARGV[4]), 'ts', ARGV[1]); return {1, 0}
end
local wait = math.ceil((tonumber(ARGV[4]) - tokens) / tonumber(ARGV[2]))   -- 还需等多少毫秒
redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', ARGV[1]); return {0, wait}
```

调用前：`reserve(rpm, 1)`、`reserve(tpm_in, 输入估算)`、`reserve(tpm_out, min(max_tokens, 预期输出))`；任一失败 → 返回等待毫秒。调用后：按实际用量**退还**多预留的、补扣少预留的（供应商口径不同则按各自规则）。

### 9.3 遇到 429 / 529 时

1. 有 `retry-after`：把相应桶 `blocked_until = now + retry-after`（所有 worker 共享，立即停止对该型号的新调用），**本步骤回到队列**（运行状态 `queued`，`not_before = blocked_until + 抖动`，`reason: model_rate_limit`），不占用 worker 槽位睡眠。
2. 无 `retry-after` 的 429、529 / 过载：按底座 §14 退避重试（最多 3 次，全抖动），累计失败进熔断；回退链切备用模型。
3. 花费上限类 429：不重试，熔断该密钥、告警、运行以 `MODEL_UNAVAILABLE` 失败（底座 §7 规则 7）。
4. 用响应头里的余量校准桶：`remaining` 低于桶内记录的 50% 时把桶内令牌下调到 `remaining`（只下调，不上调）。

### 9.4 与并发的关系

全局 `max_running` 的初值取 `模型 RPM 限额 × 单次运行平均模型耗时(秒) ÷ 60` 的向下取整并留余量，再按压测调整；单个运行常含多次模型调用，所以用**模型调用并发**（信号量，按型号）而不是只用运行并发约束（〔E57〕：限额要对准最先饱和的维度；模型型号 / 部署的配额与并发应当隔离，〔E59〕）。不同租户可以绑定不同密钥别名来做硬隔离。

## 10. 请求合并与缓存

| 手段 | 条件 | 做法 | 风险与限制 |
|---|---|---|---|
| 合并（single-flight） | 只读意图、无用户私有数据依赖、同一租户 | `dedup_key = hash(tenant, 归一化问题, 工具集版本, 权限签名)`；窗口 5 秒内相同键的运行共享一次执行，结果各自按会话写回 | 权限签名必须进键；有写工具、记忆读取、`run_as` 不同的一律不合并 |
| 知识检索缓存 | 同租户同权限同问题 | 10 分钟（底座 §9），键含权限签名；文档变更清缓存 | 缓存键漏了权限就是越权（见 `knowledge-base.md` §5） |
| 嵌入批量合并 | 入库与评测 | 同批次合并成一次嵌入请求 | 注意单次最大输入与 TPM |
| 提示缓存 | 固定前缀 | 底座 §12 | 只省钱和时延，不界定峰值，不能当作限流 |

## 11. 批量任务错峰

1. 批量走 `batch` 优先级车道，`not_before` 设错峰窗口（默认 02:00–06:00 业务时区），窗口外只入队不执行。
2. **受控速率释放**：批量车道按固定速率出队（如每 200 毫秒 1 个），不要攒一批再一起放，突发会撞限流（〔E58〕速率限制：小批高频比大批低频更平稳；多个独立进程共享被限流服务时划分容量分区并租约竞争，我们用令牌桶计数代替）。
3. 周期性任务给启动时间加**抖动**：同一任务每个租户用固定偏移（`hash(tenant) % 窗口`），不要全部整点触发；固定偏移而不是每次重新随机，便于复现排障（〔E62〕）。
4. 每租户 `batch_max_running` 与 `batch_max_queued`；超出的批量提交直接拒绝并说明，不无限入队。
5. 供应商提供批处理接口的（如 Anthropic 的 Batches API 有单独限额，〔E63〕），非实时的大批量优先走它，不占在线额度。
6. 批量进度走 `GET /api/v1/agent/admin/batches/{id}`，不占 SSE 运行流。

## 12. 队列技术选型

| 方案 | 优先级 | 延迟 / 重试 | 确认与重投 | 死信 | 公平（按租户） | 运维 | 本文读到的要点 |
|---|---|---|---|---|---|---|---|
| **Postgres 队列表**（`SKIP LOCKED`） | 自己排序，可老化 | `not_before` 字段 | 租约 + 条件更新 | 状态 `dead` | 自己实现（§4） | 最低，已有数据库 | 〔E81〕多消费者访问队列表的锁争用可用 `SKIP LOCKED` 避免 |
| **Redis Streams** | 无（按 ID 顺序）；多条 stream 自拆 | 自己实现 | 消费者组、PEL、`XACK`、`XAUTOCLAIM`；投递计数 | 计数超限后搬到另一个 stream，自己实现 | 自己实现 | 低；要持久化与监控 | 〔E68〕保证“一次或多次”处理，不是恰好一次 |
| **BullMQ**（Redis） | 1–2,097,151，数字小优先；同优先级 FIFO | `attempts` + fixed/exponential 退避，可带 jitter；延迟任务；Job Scheduler | stalled 检测，`maxStalledCount` 默认 1 | failed 集合，自行处理 | 限流器 `limiter` 是队列级、所有 worker 共用；按组限流的 `groupKey` 在 3.0 已移除 | 低（Node 生态） | 〔E65〕被限流的任务停在 waiting；`worker.close()` 等待进行中任务 |
| **Celery**（Redis / RabbitMQ） | RabbitMQ 原生；Redis 为模拟，“不会一样好” | `countdown`/`eta`、重试 | 默认早确认；`acks_late` 后崩溃会重投，任务须幂等 | 无内置，靠 broker | 无；预取会破坏优先级与公平，长任务设 `prefetch_multiplier=1` | 中（Python 生态） | 〔E66〕warm shutdown 等当前任务；KILL 会丢运行中的任务（除非 `acks_late`） |
| **RabbitMQ** | 经典队列 `x-max-priority`（1–255，建议 2–4 档）；quorum 队列自 4.3 严格优先 0–31 | TTL + 死信、quorum 队列延迟重试 | 手动 ack + `basic.qos` 预取；断连自动重入队 | DLX；quorum `delivery-limit` 默认 20 | 无内置，自己拆队列 | 中高（要运维集群） | 〔E67〕优先级只在消息积压时有意义；严格优先可无限期延迟低优先级 |
| **Kafka** | 读过的两页未出现按消息优先级的机制 | 靠重投到重试 topic | offset 提交；默认至少一次 | 自己建死信 topic | 分区 = 并行度；经典消费者组内一个分区同时只有一个消费者 | 高 | 〔E69〕适合事件流与回放，不适合“每条运行独立优先级和租约” |
| **SQS** | 无（FIFO 队列有消息组顺序） | 延迟队列、可见性超时 | 可见性超时默认 30 秒，到期重投；需心跳续约 | DLQ + `maxReceiveCount`，支持重驱动 | 无；FIFO 的大消息组可能饿死其他组 | 低（托管） | 〔E70〕标准队列至少一次，可见性超时内也可能重复 |

怎么选：
1. **默认 Postgres 队列表 + Redis 计数器 / 令牌桶**：智能体运行是秒级到分钟级的长任务，入队速率远低于数据库队列表的承载；我们需要的是优先级老化、租户公平、取消、ETA、审计，这些都得自己写，放在数据库里可以和运行记录、检查点一起事务化、对账。这一条是 Luz 的工程判断，**上线前以压测为准**。
2. worker 数量与跨服务生产者增多、数据库领取成为瓶颈（领取 SQL 的 P95 > 50 毫秒，或队列表行锁竞争告警）时，换 **Redis Streams** 或 **RabbitMQ** 做投递，公平与配额逻辑仍在应用层；RabbitMQ 的优先级只作为同车道内的辅助，不能替代租户公平。
3. Node 技术栈已经在用 Redis：**BullMQ** 够用，但要自己补租户公平（每租户一个队列或分片键）、取消和 ETA。
4. Python 技术栈已有 Celery：只用于批量车道；交互车道的低延迟与取消不依赖 Celery 的预取模型。
5. **Kafka** 用于事件流（审计、指标、知识库入库事件、回流），不做运行排队。

## 13. Worker 扩缩与优雅停机

- **扩缩信号**用队列深度与最老年龄（按车道），不用 CPU：`fast` 车道最老年龄 > 10 秒持续 1 分钟扩一个，空闲 5 分钟缩一个；设**上限**，达到上限后靠入口限流，不再扩（〔E55〕按队列长度调整消费者池；〔E06〕有界扩容）。模型配额是硬上限：worker 再多也受 §9 的桶约束。
- **租约与心跳**：领取时 `lease_until = now + lease_s`（默认 60）；执行中每 `lease_s/3` 续约一次；worker 崩溃后租约过期，清理任务把运行转回 `queued`（`attempts` 已计）或 `dead`，从检查点续跑（〔E56〕可见性/锁超时重投需要幂等；〔E70〕长任务要心跳）。续约失败的 worker 必须立即停止写入（别的 worker 可能已接手）。
- **优雅停机**（收到 SIGTERM）：① 停止领取；② 对运行中的运行等待最多 `shutdown_grace_s`（默认 90，需小于编排平台的终止宽限期）；③ 到时对未完成的运行保存检查点、把状态改回 `queued` 并释放租约，**不增加 `attempts`**（这是计划内中断，不是失败）；④ 刷新指标与日志后退出。BullMQ `worker.close()`、Celery warm shutdown 是同一思路（〔E65〕〔E66〕）；硬杀（KILL）只能靠租约过期恢复。
- **等待状态与检查点的写入顺序**：应用存储先保存等待输入及恢复数据时，停机保留已保存的等待状态，恢复校验优先读取该状态。故障注入点放在等待状态写入之后、图检查点提交之前。重启后验证同一个运行仍需有效补充输入，且一次输入只产生一条消息和一条恢复事件。
- **滚动发布**：新旧 worker 并存时，运行绑定它开始时的流程版本与 `schema_version`；有中断中的线程时只新增节点、不改名不删除（底座 §5 规则 8）；先放新 worker 领取新入队的运行，再让旧 worker 排空。
- **水平扩展的前提**：worker 无状态，会话级状态在检查点与数据库；同会话串行靠“每会话 1 个并发”计数，不靠亲和性。

## 14. 监控指标与告警

| 指标 | 切分 | 阈值（默认，按压测调整） | 动作 |
|---|---|---|---|
| 队列深度 | 车道 × 类别 × 租户 Top N | `fast` > 50% `queue_max` 预警；> 70% 开始主动卸载；100% 全拒 | 告警；排查是否单租户占满 |
| 最老排队年龄 | 车道 × 类别 | 排队等待 P95 > 30 秒告警（底座 §11）；> `queue_timeout_s` 的 50% 预警 | 扩容（有界）或限流 |
| 拒绝率 | 按原因：rate / budget / queue_full / eta / model | 5 分钟内 queue_full > 1% 告警 | 看是容量还是单租户滥用 |
| 租户占用份额 | 租户 | 单租户长期占 running > 60% | 调权重 / 配额 |
| 租约过期次数 | worker | 5 分钟 > 3 | 查 worker 稳定性与心跳 |
| 死信数 | 原因 | > 0 即告警 | 修因后重放 |
| 令牌桶等待 | 型号 × 桶 | P95 > 5 秒 | 提额度或降并发 |
| 供应商 429 比例 | 型号 | > 2% 持续 5 分钟 | 检查桶参数与其他进程占用 |
| ETA 误差 | 车道 | P90 误差超过预计的 50% | 调估算窗口 |
| 对账偏差 | 计数器 vs 数据库 | > 1 | 修正并查泄漏路径 |

事件进入控制台流（`scheduler.md` §10）：`queue.stats`（每 5 秒，租户内可见的汇总，不含他租户数据）、`queue.priority_changed`、`queue.dead_lettered`；配额与车道策略变更发 `config.published`（`object_type: queue_policy`）。

## 15. 接口与事件契约

| 接口 | 说明 |
|---|---|
| `POST /api/v1/agent/conversations/{cid}/runs` | 底座 §2；响应与 `run.queued` 见下 |
| `POST /api/v1/agent/runs/{run_id}/cancel` | §8 |
| `PATCH /api/v1/agent/runs/{run_id}/priority` | §8 改优先级 |
| `GET /api/v1/agent/admin/queue/stats` | 权限 `agent:queue:read`：按车道、租户（本租户）的深度、等待 P50 / P95 / P99、拒绝率（按 `scope`）、最老积压、并发占用、死信数、预计偏差 |
| `GET/PUT /api/v1/agent/admin/queue/policies/{qp_id}` | 权限 `agent:queue:write`：租户 / 用户配额与车道权重，写审计，不超过 `[agent]` 全局上限；保存发 `config.published` |
| `GET /api/v1/agent/admin/dead-runs`、`POST …/{run_id}/replay`、`POST …/{run_id}/discard` | §8 |

`run.queued` 的 `data`（沿用底座 `Queued`，扩展字段；客户端忽略不认识的字段与取值，未知 `reason` 按 `capacity` 处理）：

```python
class Queued(Contract):
    position: int = Field(ge=1)
    eta_s: int | None = Field(default=None, ge=0)      # None = 同类样本不足 20 次，只显示位置
    reason: Literal["capacity", "conversation_busy", "tenant_limit", "lane_deferred", "model_rate_limit"]
    lane: Literal["urgent", "normal", "batch"] | None = None
    cost_lane: Literal["fast", "slow"] | None = None
```

### 15.1 与 Luz-System 配置台的字段对口

| 配置台 | 本文 |
|---|---|
| `queue_policy`（`QP-0003`）：`tenant_max_running`、`tenant_queue_max`、`user_max_running`、`user_runs_per_min`、`user_daily_runs`、`tenant_daily_budget_cents`、`lanes{urgent,normal,batch:{weight,reserved_slots,share_cap}}`、`aging_s{batch_to_normal,normal_to_urgent}` | 表 `agent_quota_policy`（JSONB 存同一结构），保存时校验“不超过全局值” |
| `run.queued.reason`：capacity、conversation_busy、tenant_limit、lane_deferred | 同；另有 Luz-Dev 增补 `model_rate_limit` |
| 事件 `queue.priority_changed`、`queue.dead_lettered` | §8、§14 |
| 429 体：`scope`、`reason`、`retry_after_s`、`estimated_wait_s` | §7 |
| 全局上限在配置台只读、改在配置文件 | §3.1：`[agent]` 热加载，连接池类重启生效 |

运行时参数写在 `[agent]` 表：`tenant_max_running`、`tenant_queue_max`、`tenant_runs_per_min`、`slow_lane_share`、`lanes`、`aging_s`、`lease_s`、`shutdown_grace_s`、`batch_max_running`、`batch_max_queued`、`model_burst_s`、`shed_start_ratio`；改动同步底座 §16 与 `agent/00-core/code/agent_core/config.py`。

## 16. 测试清单

- 并发：超过全局 / 租户 / 用户上限的请求入队并收到位置与 ETA；同会话不会并行；队列满返回 429 + `Retry-After`，值带抖动且为整数秒。
- 公平：1000:10 积压下小租户首条等待不随大租户增长；权重 2:1 长期比例接近 2:1；`urgent`（恢复）总先于 `normal`；慢车道不挤快车道；过期运行不被领取。
- 老化：低优先级等待超过老化步长后优先级提升，最终被执行。
- 取消：`queued` 原子取消且计数回退；`running` 在下个节点停止；重复取消幂等。
- 租约：杀死 worker 进程，运行被接手并从检查点续跑，已完成的写操作不重做（幂等键）。
- 死信：attempts 用尽进 `dead`，告警触发；重放生成新 `run_id`、沿用原身份快照、最多 3 次。
- 令牌桶：并发 worker 不超发；429 带 `retry-after` 时桶暂停且运行回队列而不是睡眠占槽；花费上限类 429 不重试。
- 优雅停机：SIGTERM 后不再领取，进行中的运行在宽限期内完成或回到 `queued` 且 `attempts` 不变。
- 计数器对账：人为制造漂移，对账任务能修正并告警。
- 拒绝路径压测：拒绝每秒处理量显著高于正常路径，且不拖慢已接受的运行。

## 17. 依据与读过的原文范围

本节所有来源均在 2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，引文措辞以原站为准）；编号与链接见底座 §18。没读到的写在“缺口”。

- 〔E55 Azure Priority Queue〕单队列 / 多队列、单消费者池与多消费者池；单池会让低优先级持续被延迟；动态提升老消息优先级；死信；与 Queue-Based Load Leveling 组合；跨优先级有强顺序依赖时不适合。
- 〔E56 Azure Competing Consumers〕每条消息至少投递一次；顺序不保证，消费要幂等；毒消息进死信；消息系统本身可能成为瓶颈，需要分区。
- 〔E57 Azure Throttling〕限流是控制回路；按真正先饱和的维度设限；令牌桶 / 漏桶 / 固定窗口 / 滑动窗口的取舍；提前卸载；返回 429（超配额）或 503（暂时无法处理）并带 `Retry-After`；不吞下游过载信号；拒绝要比处理便宜；限制可运行时调整；不要用缓存代替限流；多节点计数的取舍。
- 〔E58 Azure Rate Limiting〕按受限服务的速率出队、小批高频；重试要与限流协调；多进程共享受限服务时划分容量并用租约竞争。
- 〔E59 Azure Bulkhead〕按消费者 / 租户 / 依赖隔离资源池；AI 与推理负载因部署级配额和并发限制需要严格隔离；不要在应用里重造平台已有的限流与隔离。
- 〔E60 AWS Builders' Library · Fairness in multi-tenant systems〕按租户 / 工作负载执行配额（并发上限与速率上限）；超配额用 429；load shedding 是廉价地拒绝工作；令牌桶允许突发到桶容量；分布式限流的几种做法。未读到：文中没有 shuffle sharding。
- 〔E61 AWS Builders' Library · Avoiding insurmountable queue backlogs〕监控消息年龄而非生产者延迟；近似 LIFO 的旁路积压；用 TTL 丢弃过期消息；溢出队列近似优先级；背压随队列深度缩放；死信出现任何消息都告警；长任务要心跳。
- 〔E62 AWS Builders' Library · Timeouts, retries, and backoff with jitter〕超时按可接受的误超时率取下游分位延迟；带上限的指数退避；多层重试相乘（五层各三次可放大 243 倍）；只在栈的一处重试；有副作用的接口须幂等才能重试；周期任务用每主机固定偏移。**缺口**：该页没有给出全抖动公式，补读的 AWS 架构博客里公式是图片、未能核实；Luz 的 `random(0, min(cap, base×2^n))` 是工程取值（底座 §14），不是引自该页。
- 〔E05/E63 Anthropic Rate limits〕令牌桶；RPM / ITPM / OTPM；缓存读取不计 ITPM；`retry-after`；花费上限类 429；响应头 `anthropic-ratelimit-*`；Batches API 单独限额。
- 〔E64 OpenAI Rate limits〕RPM / TPM；`Retry-After` 作最小等待加抖动；失败请求仍计限额；用量按 `max_tokens` 与估算较大者计。**缺口**：抽取偏浅，没看到具体响应体与各档位数值。
- 〔E65 BullMQ〕优先级范围与同级 FIFO；队列级 `limiter`；`attempts` 与退避、jitter；stalled 与 `maxStalledCount`；`worker.close()`；Job Scheduler。**缺口**：URL 由站点结构推断；未读到 lock duration、SIGTERM 处理。
- 〔E66 Celery〕预取与 `acks_late`；Redis 优先级为模拟；warm / cold / soft shutdown。**缺口**：未读到公平调度（`-O fair`）内容。
- 〔E67 RabbitMQ〕经典与 quorum 队列优先级；DLX；delivery-limit；手动 ack 与预取。**缺口**：未读到 `consumer_timeout` 默认值；URL 推断。
- 〔E68 Redis Streams〕消费者组、PEL、`XPENDING`、`XCLAIM` / `XAUTOCLAIM`、投递计数与“搬到另一个 stream 实现死信”。已读部分未出现优先级机制。
- 〔E69 Kafka〕分区内有序；经典消费者组内一个分区同时只被一个消费者消费；默认至少一次。**缺口**：官方文档主页只是重定向壳，读的是 `/44/` 下的设计页；未读到“不支持按消息优先级”的明文，只能说读过的页面里没有这个机制。
- 〔E70 AWS SQS 开发者指南〕可见性超时默认 30 秒、需心跳；`maxReceiveCount` 与 DLQ；重驱动任务与限速。
- 〔E81 PostgreSQL〕`FOR UPDATE SKIP LOCKED` 的语义、用途与排序并发注意。
- 〔E09 Stripe 幂等请求〕〔E10 MDN Retry-After〕〔E06 Azure 队列削峰〕：见底座 §2 依据。

# 定时任务调度：可配置计划、分布式触发与智能体定时运行

适用：后台可配置的计划（按表达式、按间隔、一次性），尤其是**定时触发智能体运行**（日报、巡检、对账提醒、周期性规则复核）；以及多实例部署下不重复、不漏跑的触发。
与 `jobs.md` 的分工：`jobs.md` 是业务扫描类任务（超时关单、查单、过期释放），写在代码里、单条隔离、幂等；本文是**租户可配置的计划**——有表、有接口、有身份、有运行记录——两者共用本文 §4 的抢占方式和 §6–§9 的 misfire / 重叠 / 幂等规则。
参考代码：`backend/25-jobs`、`backend/00-framework/code/luzback/scheduler.py`；智能体侧运行入口 `agent/01-app`（待建）。
相关规范：JOB-001、JOB-002、AGENT-001、AGENT-016、AGENT-022、AGENT-024、AGENT-026、OBS-006；依据编号 E71–E85 见 `references/agent-foundation.md` §18。

## 1. 要解决的问题与不变量

| # | 不变量 | 怎么保证 |
|---|---|---|
| 1 | 一个计划时间点最多触发一次运行，节点宕机、重复调度、人工重试都不会多跑 | 触发记录以 `(schedule_id, scheduled_at)` 唯一；运行幂等键由它派生（§8） |
| 2 | 不漏：服务停机、升级、高峰排队导致错过时，按配置的策略处理，并留下记录 | misfire / catch-up 策略（§6）；错过也写触发记录 |
| 3 | 上一次没跑完时下一次怎么办，是配置，不是碰运气 | 重叠策略（§7） |
| 4 | 夏令时和时区不造成多跑、少跑的意外 | 存 UTC，按业务时区算墙钟，处理不存在与重复的时刻（§5） |
| 5 | 定时触发的智能体运行有明确身份、租户上下文和权限上限，且不超过创建者授权 | `run_as` + 权限快照 ∩ 当前权限（§13） |
| 6 | 计划可以动态增删改查，改动有版本、有审计，对后续触发生效 | 乐观并发 + 审计表（§12） |
| 7 | 触发本身有界：定时洪峰不压垮队列和模型 | 进入 `scheduled` 队列类别、错峰抖动、每计划预算（`queue-concurrency.md` §2、§11） |

## 2. 数据模型

通用列 `id`、`created_at`、`updated_at` 同模块详设约定，不列出。

### 2.1 表 `agent_schedule`（计划）

| 字段 | 类型 | 说明 |
|---|---|---|
| `schedule_id` | VARCHAR(40) | 业务主键，配置台编号 `SCH-0012` 形式 |
| `tenant_id` | VARCHAR(64) | 来自令牌；所有查询强制带租户条件 |
| `name` | VARCHAR(60) | 展示名，租户内唯一 |
| `kind` | VARCHAR(12) | `cron` / `interval` / `once` |
| `cron` / `interval_s` / `run_at` | VARCHAR(64) / INTEGER / TIMESTAMPTZ | 三选一，与 `kind` 对应；`cron` 是 5 段表达式（日与星期同时填写时，Dify 的定时触发按“满足任一即触发”处理，配置台要在预览里提示这个风险） |
| `tz` | VARCHAR(40) | IANA 时区名，如 `Asia/Shanghai`；`cron` 按这个时区的墙钟算 |
| `start_at` / `end_at` | TIMESTAMPTZ | 生效区间，空 = 不限 |
| `misfire` | VARCHAR(12) | `skip` / `fire_once` / `catch_up` |
| `misfire_grace_s` | INTEGER | 迟到多久以内仍按正常触发，默认 300 |
| `catchup_window_s` / `max_catchup_runs` | INTEGER | 补跑窗口与最多补几次，默认 3600 / 3 |
| `overlap` | VARCHAR(16) | `skip` / `buffer_one` / `cancel_other` / `allow`，默认 `skip` |
| `max_parallel` | SMALLINT | `allow` 时的上限，默认 1（≤ 3） |
| `retry` | JSONB | `{max_attempts (≤ 3), backoff: "exponential_jitter"}`，触发失败的重试 |
| `timeout_s` | INTEGER | 单次运行最长执行时间，默认 600，受 `[agent] scheduled_run_timeout_max_s` 约束 |
| `pause_on_failure` | SMALLINT | 连续失败几次自动暂停，默认 3 |
| `target` | JSONB | `{type: agent_intent\|workflow, id, version_policy: pinned, version}`；**定时绑定固定已发布版本**（涉及金额的引用默认固定） |
| `input_template` | JSONB | 运行输入模板，字段受目标声明的输入模型校验；可含 `{{fire.scheduled_at}}` 等程序变量，不含身份字段 |
| `run_as` | JSONB | `{principal, roles, store_ids}`：代理身份（服务账号或用户），范围随服务身份固定，**必填**（§13） |
| `permission_snapshot` | JSONB | 创建 / 批准时由程序写入的权限与工具白名单快照 |
| `allowed_tools` | JSONB | 本计划允许的工具（≤ 目标意图允许的工具），默认只读 |
| `budget_runs_per_day` / `budget_tokens_per_run` | INTEGER | 每日最多触发次数与每次 token 上限 |
| `state` | VARCHAR(12) | `active` / `paused` / `expired`；暂停原因 `pause_reason`：`manual` / `failure` / `target_invalid`（run_as 失效、目标工作流下线、权限被收回） |
| `jitter_s` / `defer_ok` / `depends_on` | INTEGER / BOOLEAN / JSONB | 抖动秒数（默认 60，0 = 关）、队列高峰时允许顺延、依赖的上游计划（上游成功后才触发） |
| `notify` | JSONB | `{channels, recipients, escalate_after_failures}`，失败通知与升级 |
| `next_scheduled_at` | TIMESTAMPTZ | 规划器已生成的最近一个计划时间（UTC） |
| `version` | INTEGER | 乐观并发版本，每次修改 +1 |
| `created_by` / `updated_by` / `approved_by` | VARCHAR(64) | 谁创建、修改、批准（含 `write` 类工具的计划必须有批准人） |

索引：`(tenant_id, state, next_scheduled_at)`；唯一 `(tenant_id, name)`。

### 2.2 表 `agent_schedule_fire`（触发记录 = 运行记录）

| 字段 | 类型 | 说明 |
|---|---|---|
| `fire_id` | VARCHAR(80) | `schedule_id:scheduled_at(UTC, 秒精度)`，**也是幂等键的来源**；手动触发为 `schedule_id:manual:<uuid>` |
| `schedule_id` / `tenant_id` | VARCHAR | 冗余租户，便于分区与隔离 |
| `trigger` | VARCHAR(12) | `schedule` / `manual` / `replay` / `catchup` / `dependency` |
| `scheduled_at` | TIMESTAMPTZ | 计划时间点（UTC），**唯一** `(schedule_id, scheduled_at)` |
| `status` | VARCHAR(12) | 见 §3 |
| `claimed_by` / `claimed_at` / `lease_until` | VARCHAR / TIMESTAMPTZ | 抢占信息 |
| `claim_version` | INTEGER | 每次抢占 +1，下游用它做 fencing（§4.3） |
| `attempt` | SMALLINT | 触发尝试次数 |
| `run_id` | VARCHAR(40) | 创建出的智能体运行，未创建为空 |
| `run_as` / `tenant_ctx` | VARCHAR / JSONB | 触发当时实际使用的身份与租户上下文快照 |
| `effective_permissions` | JSONB | 触发当时计算出的有效权限（快照 ∩ 当前，§13） |
| `skipped_reason` | VARCHAR(40) | `overlap` / `paused` / `expired` / `peak_deferred`（与配置台一致），Luz-Dev 增补 `budget` / `target_invalid` / `window_closed` |
| `error_code` / `error` | VARCHAR | 失败原因，不含入参原文 |
| `started_at` / `finished_at` / `duration_ms` | TIMESTAMPTZ / INTEGER | 运行起止 |
| `lag_ms` | INTEGER | 实际触发相对计划时间的延迟，监控用 |

### 2.3 表 `agent_schedule_audit`（只追加）

`schedule_id`、`tenant_id`、`actor`、`action`（create / update / pause / resume / delete / run_now / approve / auto_pause）、`before`、`after`（JSONB，差异字段）、`version`、`at`、`request_id`。

## 3. 状态机

触发记录：

```text
planned ──claim──► claimed ──enqueue──► enqueued ──run started──► running ──► succeeded
   │                  │ 租约过期 → planned（attempt+1）          │              ├► failed（可重试 → retrying → planned）
   │                  └─ 策略判定 ─► skipped（overlap / paused / expired / peak_deferred / budget / target_invalid）
   └─ 超出 misfire_grace 且策略 skip ─► misfired                 └► timed_out / cancelled
```

计划：`active ⇄ paused`（原因 `manual` / `failure` / `target_invalid`）；`active → expired`（过 `end_at` 或 `once` 已触发）。`target_invalid`（`run_as` 失效、目标工作流被下线、权限被收回）和 `failure` 暂停同时产生预警，只能由有权限的人修复后恢复，不自动恢复。

## 4. 分布式触发：规划器 + 抢占

多实例下防重复有三条路，选第一条为默认：

| 方案 | 做法 | 正确性来自 | 适用 |
|---|---|---|---|
| **A 触发行唯一 + 数据库抢占（默认）** | 规划器提前生成 `agent_schedule_fire`（唯一约束），触发器用 `FOR UPDATE SKIP LOCKED` / 条件更新抢占 | 数据库唯一约束与条件更新 | 多实例对等，无需选主 |
| B 数据库锁行 | 调度器每轮锁一条“调度器锁”行，持锁者扫描并触发 | 数据库行锁 | 实例少、触发量小 |
| C 选主 + 租约 | 竞争分布式互斥（租约 / 锁），领导者独占触发 | 租约有效期内的互斥 | 已有可靠的协调服务；仍需 fencing |

### 4.1 默认方案：规划器

```python
def plan(now):                                         # 每 30 秒一轮，任何实例都可跑；重复跑无害
    for sch in due_for_planning(horizon_s=120):        # state=active 且 next_scheduled_at < now+horizon
        with tx():
            sch = lock_row(sch.schedule_id)            # SELECT … FOR UPDATE，串行化同一计划的规划
            while sch.next_scheduled_at < now + HORIZON and within_window(sch):
                insert_fire_if_absent(sch, sch.next_scheduled_at)          # ON CONFLICT (schedule_id, scheduled_at) DO NOTHING
                sch.next_scheduled_at = compute_next(sch, after=sch.next_scheduled_at)   # §5，严格递增
```

触发器（每 1–5 秒一轮，多实例并行）：

```sql
-- 抢占一条到点的触发记录：行锁跳过，租约到期自动可被别人重抢
UPDATE agent_schedule_fire f
   SET status='claimed', claimed_by=:me, claimed_at=now(), lease_until=now()+make_interval(secs=>:lease_s),
       claim_version = claim_version + 1, attempt = attempt + 1
 WHERE f.fire_id = (SELECT fire_id FROM agent_schedule_fire
                     WHERE status IN ('planned','retrying') AND scheduled_at <= now()
                        OR (status='claimed' AND lease_until < now())
                     ORDER BY scheduled_at FOR UPDATE SKIP LOCKED LIMIT 1)
RETURNING f.*;
```

抢到之后：**先判策略再触发**（§6 misfire、§7 重叠、§13 身份与预算），通过则创建运行并写 `run_id`，把状态推进到 `enqueued`。创建运行用派生的幂等键（§8），即使“抢占—创建”之间崩溃、别的实例重抢，也只会得到同一个运行。

### 4.2 为什么不把正确性押在 Redis 锁上

- Kleppmann 区分：锁用来**提高效率**（避免重复劳动）时，单个 Redis 锁够用；锁用来**保证正确性**（防止数据损坏）时，不应只靠 Redlock 这类租约锁——持有者在停顿（GC、网络）后租约已过期却仍会写入，写前检查过期时间解决不了（〔E83〕）。Redis 官方页自己也提示要实现 fencing token，并说明主从异步复制下主节点崩溃会违反互斥、过期用的是墙钟（〔E82〕）。
- Luz 的做法：锁（如果用）只当优化；**正确性由唯一约束 + 条件更新 + 幂等键承担**。
- PostgreSQL 的 advisory lock：会话级锁持有到显式释放或会话结束，**回滚后仍持有**；事务级锁在事务结束时自动释放；在带 `LIMIT` 的查询里直接调用加锁函数可能多取到锁，需把 `LIMIT` 放进子查询（〔E81〕）。连接池环境下优先用事务级锁。

### 4.3 Fencing

触发记录的 `claim_version` 是单调递增的围栏令牌：运行创建、状态更新都带 `WHERE claim_version = :mine`。租约过期后被别人重抢的旧持有者，更新会影响 0 行，必须立刻放弃（〔E83〕fencing token 的做法）。

### 4.4 监督者

另有一个轻量的**监督者**每 30 秒扫描：`claimed` 但租约过期、`enqueued`/`running` 但超过 `timeout_s` 而无终态的触发记录，回收为 `planned`（重试）或标 `timed_out`；只请求恢复，由触发器与引擎执行（调度器 / 代理 / 监督者三角色，〔E71〕）。监督者自己多实例时靠同样的条件更新互不冲突；也可用选主减少重复扫描（〔E84〕），但选主不是正确性前提。监督者运行频率要权衡检测延迟与对状态表的负载（〔E71〕）。

## 5. 计划时间、时区与夏令时

1. **全部存 UTC**（`scheduled_at`、`next_scheduled_at`），计划保存 IANA 时区名；`cron` 表达式在该时区的墙钟上求值（Airflow：数据库内部存 UTC，cron 调度遵守夏令时，〔E75〕；Kubernetes CronJob 的 `.spec.timeZone` 用 tz 数据库名，〔E80〕）。
2. 求下一次：从**上一个 `scheduled_at`（UTC）之后**，找下一个满足表达式的墙钟时刻，再转 UTC；结果必须严格大于上一个 `scheduled_at`。
3. **不存在的时刻**（春季跳过的一小时，如 02:30）：Luz 取值——顺延到该时刻之后的第一个有效时刻（Python `zoneinfo` 对 `fold=0` 的不存在时刻采用转换前的偏移，PEP 495 定义了 gap / fold，〔E85〕），记 `skipped_reason` 不适用，正常触发一次。
4. **重复的时刻**（秋季重复的一小时）：取第一次出现（`fold=0`），只触发一次；因为第 2 条要求 `scheduled_at` 严格递增，第二次出现不会再匹配。
5. 业界做法并不一致：APScheduler 的 cron 触发器按墙钟计算，夏令时切换处可能多跑或少跑，文档称“这不是缺陷”，建议用 UTC 或避开切换时刻（〔E79〕）；Airflow 对不存在 / 有歧义的时刻要求始终使用带时区的 datetime，否则 pendulum 抛异常（〔E75〕）。Luz 的取值是明确的上面两条，并用测试固定下来。
6. Windows 部署需要 `tzdata` 包（`zoneinfo` 没有系统数据库时回退到它，两者都没有会抛 `ZoneInfoNotFoundError`，〔E85〕）；`requirements.txt` 声明。
7. `interval` 类按 UTC 秒间隔，不受夏令时影响；`once` 保存带时区的绝对时刻。
8. 预览接口 `POST /schedules/preview` 返回未来 N 次触发的本地时间与 UTC 时间，并标注“落在夏令时切换日”。

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

def local_to_utc(naive_local: datetime, tz: ZoneInfo) -> datetime:
    aware = naive_local.replace(tzinfo=tz, fold=0)            # 重复时刻取第一次；不存在的时刻 fold=0 落在转换之后
    return aware.astimezone(timezone.utc)
```

## 6. misfire 与补跑

“错过”指到了计划时间却没有被触发：实例停机、升级、数据库不可用、队列拥塞。处理由计划的 `misfire` 决定，且**每个被错过的计划点都有触发记录**。

| 策略 | 行为 | 适用 |
|---|---|---|
| `skip` | 迟到超过 `misfire_grace_s` 的计划点标 `misfired`，不运行，从当前时间继续下一个 | 状态类巡检、只关心“现在”的提醒 |
| `fire_once`（默认） | 把窗口内所有被错过的点合并为**一次**立即运行（`trigger=catchup`），其余标 `misfired` | 日报、周期性复核 |
| `catch_up` | 窗口内逐个补跑，最多 `max_catchup_runs` 次，按时间顺序串行，仍受重叠策略与预算限制 | 必须逐期产出的任务（日结、按日对账提醒） |

- 窗口 `catchup_window_s`（默认 1 小时）之外的错过一律 `misfired`，不补；人工需要补更早的，用“手动触发 / 指定区间补跑”（不受窗口限制，权限 `schedule:backfill`，逐个记 `trigger=manual`）。
- `misfire_grace_s`（默认 300）以内的迟到按正常触发，不算错过。
- 暂停期间的计划点：恢复时按同一策略处理，不是全部补上。

依据（各家默认与可调项，读到的）：Quartz 持久化 trigger 错过触发时间即 misfire，启动时扫描并按各自的 misfire instruction 处理，`misfireThreshold` 默认 60000 毫秒，Cron trigger 有 `DO_NOTHING`（不立即触发，等下一个调度点）与 `FIRE_ONCE_NOW` 两种（〔E73〕）；XXL-JOB 调度过期策略有“忽略”与“立即执行一次”（〔E78〕）；APScheduler 每个错过的执行时间与 `misfire_grace_time` 比较，`coalesce` 把多次错过合并成一次（〔E79〕）；Temporal 的 Catchup Window 默认一年（最小 10 秒），手动触发和 Backfill 不受限（〔E74〕）；Airflow `catchup` 默认 False，为 True 时每个未跑过的区间都生成运行（〔E75〕）；Kubernetes CronJob 的 `startingDeadlineSeconds` 超过期限就跳过，错过超过 100 次不再启动，并提示设置期限或检查时钟偏差（〔E80〕）。Luz 的取值比 Temporal 的一年窗口保守得多：智能体运行有成本且可能产生外部效果，宁可丢一次提醒也不要一次补跑几百次。

## 7. 重叠策略

上一次触发还没结束，下一个计划点到了：

| 策略 | 行为 | 说明 |
|---|---|---|
| `skip`（默认） | 新触发标 `skipped`（`overlap_skip`），不运行 | 对应 Temporal 默认的 Skip、XXL-JOB 的“丢弃后续调度”、Kubernetes `Forbid` |
| `buffer_one` | 最多缓冲一个，前一个结束后立即运行 | Temporal BufferOne；缓冲位被占用时再来的标 `skipped` |
| `cancel_other` | 取消正在运行的，再启动新的（等取消完成） | 数据以最新为准的任务；取消走协作取消（底座 §14 规则 8） |
| `allow` | 允许并发，最多 `max_parallel` | 仅当每次运行互不依赖；超限按 `skip` |

不提供 Temporal 的 `TerminateOther` 直接终止：强杀智能体运行会留下未提交的写（底座要求取消时回滚未提交写）。XXL-JOB 的“覆盖之前调度”会终止运行中的任务并清空队列（〔E78〕）、Celery beat 的 timedelta/cron 调度在上一个未完成时下一个可能重叠（〔E76〕），这些都要在对接时看清默认值。“运行中”的判定以触发记录状态（`enqueued`/`running`）为准，不以进程内变量为准。

## 8. 幂等键

- `fire_id = schedule_id + ":" + scheduled_at(UTC)`；唯一约束 `(schedule_id, scheduled_at)` 保证同一点只有一条触发记录（Temporal 也把 Action 的时间戳追加到 Workflow ID，〔E74〕；Kubernetes 说明 CronJob 是“约一次”创建 Job，偶尔两个或零个，所以 Job 应当幂等，并在 v1.32 起用注解记录原定时间，〔E80〕）。
- 运行的幂等键：`uuid5(NS_SCHED, fire_id)`，作为 `agent_run_queue.dedup_key` 与创建运行接口的 `client_message_id` 等价物；创建运行 `INSERT … ON CONFLICT (dedup_key) DO NOTHING RETURNING run_id`，冲突则读取已有 `run_id`。
- 重试沿用同一个 `fire_id` 与幂等键（`attempt` 递增，`attempt` 递增 只表示第几次尝试，不新建记录）。
- 运行内部的写工具幂等键仍按底座 §6 规则 8 由 `run_id` 派生，所以“同一计划点 → 同一运行 → 同一批写幂等键”。
- 手动触发 `manual` 每次一个新 `fire_id`（含随机段），不与计划点冲突。

## 9. 失败重试、退避、超时与取消

| 项 | 规则 |
|---|---|
| 触发失败（创建运行失败、队列拒绝 `QUEUE_FULL`） | 最多 `retry_max`（≤ 3）次；`not_before = now + random(0, min(8×base, base×2^n))`（全抖动）；`Retry-After` 优先；仍受 `misfire_grace_s` 与 `catchup_window_s` 约束，超出则 `misfired` |
| 运行失败 | 由运行自身的重试 / 降级处理；触发层**不**再叠加重试，避免多层相乘（〔E62〕；〔E71〕提醒调度器应拥有端到端的重试预算，其他层减少或关闭） |
| 连续失败 | `pause_on_failure`（默认 3）次连续失败后计划转 `paused`，推 `schedule.paused` 事件与预警（Temporal 的 pause-on-failure：失败或超时会自动暂停，取消或终止不会，〔E74〕） |
| 超时 | 运行超过 `timeout_s` → 取消并标 `timed_out`；不让一次失控的运行拖住后续计划点 |
| 取消 | 删除 / 暂停计划时可选 `cancel_running`；取消走队列的取消流程（`queue-concurrency.md` §8） |
| 不可重试 | 身份失效、权限不足、目标下线、输入校验失败：直接 `failed` / `skipped`，不重试 |

## 10. 控制台事件与监控

控制台流 `GET /api/v1/agent/console/events`（租户范围的 SSE，规则同底座 §2：`id` 递增、`Last-Event-ID` 续传、15 秒心跳、终止语义不适用）事件：

| 事件 | data（与配置台一致；控制台事件另带单调递增的 `id`、`ts`、`tenant_id`） |
|---|---|
| `schedule.fired` | `schedule_id`、`fire_id`、`scheduled_at`、`actual_at`、`trigger`（schedule / manual / replay / catchup / dependency）、`run_id` |
| `schedule.misfired` | `schedule_id`、`scheduled_at`、`policy_applied` |
| `schedule.skipped` | `schedule_id`、`scheduled_at`、`reason`（overlap / paused / expired / peak_deferred；Luz-Dev 增补 budget / target_invalid） |
| `schedule.paused`、`schedule.resumed` | `schedule_id`、`reason`（manual / failure / target_invalid）、`by`；`failure` 与 `target_invalid` 同时产生预警 |
| `schedule.updated` | `schedule_id`、`version`、`actor`、`changed`（Luz-Dev 增补） |

计划任务和预警策略保存即生效（暂停与恢复立即生效），并发 `config.published`（`object_type: schedule`）；配置台里计划任务的编辑页要显示未来 5 次触发（本地时间并标注 UTC）和风险提示（整点集中、夏令时、月末、日与星期同时填写），数据由 `POST /schedules/preview` 提供。

指标与告警：触发延迟 `lag_ms` P95 > 30 秒告警；`misfired` 次数 > 0 记录、连续 3 个计划点 misfire 告警；`skipped(overlap)` 比例持续高说明运行时长超过周期；`claimed` 租约过期次数；计划被自动暂停即告警；每日触发次数达到 `budget_runs_per_day` 的 80%。

## 11. 与队列的关系

触发器创建的运行进入 `scheduled` 来源类别与批量车道（`queue-concurrency.md` §2）：① 受租户 / 批量并发配额约束；② 有 `start_deadline_s`（默认等于 `misfire_grace_s`），队列里等过头的按 §6 misfire 处理而不是继续排；③ 同一时刻大量租户的“整点”计划会撞车，规划器给每个计划一个**固定的、由 `hash(schedule_id)` 派生的抖动偏移**（默认 0–60 秒，可在计划里关闭），既错开又可复现（〔E62〕周期任务用固定偏移）。

## 12. 动态增删改查接口

| 方法与路径 | 权限 | 说明 |
|---|---|---|
| `GET /api/v1/agent/schedules` | `schedule:read` | 本租户计划列表，可按 `state`、目标过滤 |
| `POST /api/v1/agent/schedules` | `schedule:write` | 创建；校验 §12.1；`run_as` 与权限快照由服务端写入，不接受请求体里的快照 |
| `GET /…/{schedule_id}` | `schedule:read` | 详情，含 `version` |
| `PATCH /…/{schedule_id}` | `schedule:write` | 请求头 `If-Match: <version>`，不匹配 `409 VERSION_CONFLICT`；改动对**之后规划**的计划点生效，已生成的 `planned` 触发记录按新版本重算（未被抢占的作废重建） |
| `POST /…/{schedule_id}/pause`、`resume` | `schedule:write` | 暂停 / 恢复；恢复时检查 `run_as` 仍有效 |
| `DELETE /…/{schedule_id}` | `schedule:write` | 软删除（`state=expired`，保留触发记录与审计）；可选取消运行中的 |
| `POST /…/{schedule_id}/run-now` | `schedule:run_now` | 手动触发一次，`trigger=manual`，仍走身份、权限、预算校验 |
| `POST /…/{schedule_id}/backfill` | `schedule:backfill` | 指定区间补跑，逐个计划点生成 `manual` 触发记录，受 `max_catchup_runs` 之外的单独上限（默认 31）约束 |
| `GET /…/{schedule_id}/fires` | `schedule:read` | 触发记录分页，含状态、`run_id`、耗时、跳过原因 |
| `POST /api/v1/agent/schedules/preview` | `schedule:read` | 预览未来 N 次触发（§5.8），不落库 |

### 12.1 保存校验

表达式合法且最小间隔 ≥ 60 秒（防误配成每秒）；时区在 IANA 列表内；`target_ref` 指向**已发布**的工作流版本或已启用的意图；`input_template` 通过目标输入模型校验且不含身份字段；`allowed_tools` ⊆ 目标允许的工具且不含 `write_high` 之外未经批准的写工具；含 `write` / `write_high` 工具的计划需要 `approved_by`（第二个人批准）；`budget_*` 不超过租户上限；同租户活动计划数不超过上限（默认 200）。所有配置只能在平台上限以内调整，权限、审批、上限不在计划里放开（总原则）。

## 13. 定时触发智能体运行：身份、租户上下文、权限快照

定时触发**没有用户在线**，用户令牌也早已过期，所以必须有明确的代理身份，不能“沿用创建者的会话”。

1. **`run_as` 必填**：指向一个用户或服务账号；创建计划的人必须有权把这个身份用于该目标（不能借用比自己权限更高的身份：`created_by` 的权限 ⊇ 计划请求的权限，由程序比较）。
2. **权限快照**：创建（或批准）时程序把 `run_as` 的角色、门店范围、`allowed_tools`、数据范围写入 `permission_snapshot`，**不由请求体或模型提供**。
3. **触发时的有效权限 = 快照 ∩ `run_as` 当前权限**：账号被降权、门店被移除、角色被收回，下一次触发立即少一份能力；`run_as` 被停用 / 删除 → 计划转 `paused(target_invalid)`，触发记录 `skipped(target_invalid)`，推 `schedule.paused` 并产生预警。快照只能收窄，不能放宽（最小权限，〔E54〕以用户本人身份与权限执行）。
4. **租户上下文**由程序按计划的 `tenant_id` 注入运行的 `config["configurable"]`（`tenant_id`、`user_id=run_as`、`store_ids`、`role`、`channel="scheduler"`），模型输出与 `input_template` 里出现的身份字段一律忽略（底座 §2 规则 1）。
5. **运行标记**：运行记录写 `trigger = "schedule"`、`schedule_id`、`fire_id`、`created_by`、`run_as`；日志与 trace 带这些字段，审计能回答“谁配置的、以谁的身份、哪次触发、做了什么”。
6. **默认只读**：计划的工具集默认只有 `read`。`write` 低风险工具需要计划批准人确认；`write_high` 在定时运行里**不自动执行**——没有人在线审批，所以走预警与人在回路：运行在审批点产生 `blocking` 预警并等待处理（`alerts-hitl.md`），过期则取消，不因为“是定时的”就放宽审批（总原则：权限、审批、上限不下放给提示词或配置）。
7. **预算**：`budget_runs_per_day`、`budget_tokens_per_run`、整轮时长；触发前检查，超出 `skipped(budget)`。
8. **输入防注入**：模板变量只含程序生成的字段（计划时间、租户配置的静态参数）；来自外部系统的数据在运行里一律作为数据块处理（底座 §3 规则 4）。
9. 一个计划**不能触发另一个计划**，工作流里的 `schedule` 节点只用于“启用 / 暂停 / 立即运行”已有计划且受 `schedule:*` 权限与深度上限约束，避免计划之间互相放大。

## 14. 调度方案选型

| 方案 | 去重 / 集群 | misfire | 重叠 | 时区 / 夏令时 | 动态 CRUD | 读到的要点 |
|---|---|---|---|---|---|---|
| **Luz 自建（本文）** | 触发行唯一 + 数据库抢占 | 三种策略 | 四种策略 | 存 UTC，按时区算，gap / fold 固定取值 | 有接口与审计 | 与队列、身份、检查点同库，适合租户可配置的智能体触发 |
| Quartz（JVM） | JDBC JobStore 集群，第一个锁住 trigger 的节点触发；时钟需同步 | 指令可选，默认 smart policy，`misfireThreshold` 默认 60s | `@DisallowConcurrentExecution` 按 JobDetail | — | 有 API | 〔E73〕 |
| APScheduler（Python） | job store 不得被多个调度器共享 | `misfire_grace_time`、`coalesce` | `max_instances` 默认 1 | 墙钟计算，夏令时可能多 / 少跑 | 有 API | 〔E79〕 |
| XXL-JOB | 数据库锁，一次调度只触发一次执行；集群时钟一致 | 忽略 / 立即执行一次 | 单机串行 / 丢弃后续 / 覆盖之前 | — | 管理台 | 〔E78〕 |
| Temporal Schedules | 服务端调度 | Catchup Window（默认一年，最小 10 秒） | 6 种 overlap policy | 日历表达式默认 UTC，可指定时区 | SDK 管理 | 〔E74〕；适合长流程与可靠恢复 |
| Airflow | 多调度器靠元数据库行锁，无需 Raft / ZooKeeper | `catchup` 默认 False | `max_active_runs` | 内部 UTC，cron 遵守夏令时 | DAG 文件 | 〔E75〕；偏批处理数据管道 |
| Celery beat | **同一时间只能有一个 beat**，否则任务重复 | 未读到停机补跑说明 | 可能重叠 | UTC 默认，可设时区 | 需自建动态存储 | 〔E76〕 |
| BullMQ Job Scheduler | `upsertJobScheduler` 同 id 更新不重复 | 未读到停机说明 | 上一个开始处理才生成下一个，繁忙时频率可能低于设定 | cron 的 `tz` | 有 API | 〔E77〕 |
| Kubernetes CronJob | 约一次，偶尔两个或零个 | `startingDeadlineSeconds`，错过 > 100 次不启动 | `concurrencyPolicy` Allow / Forbid / Replace | `.spec.timeZone`（v1.27 稳定） | 声明式 | 〔E80〕；适合容器批处理，不适合租户动态配置 |

怎么选：租户要在后台自行配置“每天几点让智能体做什么”，并要带身份、权限快照、审计、和排队联动 → **自建（本文）**，数据库是单一事实来源；已经在用 Temporal 且任务是长时、多步、需要强恢复的流程 → 让 Temporal Schedule 触发工作流，仍把 `run_as`/权限快照/审计放进触发参数；JVM 栈用 Quartz 集群或 XXL-JOB；纯运维类固定任务（备份、清理）用 Kubernetes CronJob，任务内部幂等。Celery beat 只在能保证**单实例**时用。

## 15. 测试清单

- 同一计划点并发抢占：N 个实例同时抢，只创建一个运行；抢占后崩溃，租约过期后别的实例接手，运行数仍为 1（幂等键）。
- 旧持有者在租约过期后写入被 `claim_version` 拒绝。
- misfire：停机 2 小时再启动，三种策略各自的触发次数与 `misfired` 记录；窗口之外不补；手动 backfill 不受窗口限制。
- 重叠：四种策略各一条；`skip` 的跳过有记录和原因。
- 夏令时：春季不存在的时刻顺延触发一次；秋季重复的一小时只触发一次；`interval` 不受影响；`Asia/Shanghai` 无夏令时。
- 重试：`QUEUE_FULL` 带 `Retry-After` 时按它退避；不可重试错误不重试；连续失败达到阈值自动暂停并告警。
- 身份：`run_as` 被停用后下一次触发 `skipped(target_invalid)` 且计划 `paused(target_invalid)`；降权后有效权限收窄；请求体里带 `permission_snapshot` 被忽略；`write_high` 在定时运行里产生阻塞预警而不是执行。
- 并发修改：`If-Match` 不匹配返回 409；修改后未被抢占的 `planned` 记录被重建；删除不丢触发记录与审计。
- 预算：达到每日上限后 `skipped(budget)`。
- 租户隔离：他租户的计划与触发记录不可读、不可触发。

## 16. 依据与读过的原文范围

2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，措辞以原站为准）；编号与链接见底座 §18。

- 〔E71 Azure Scheduler Agent Supervisor〕调度器 / 代理 / 监督者；状态存储里的 complete-by 时间；步骤要幂等；监督者防无限重试；重试放大（调度器拥有端到端重试预算）；提交任务的双写问题（可用发件箱或稳定标识）；入口需要准入控制。
- 〔E72 Azure Saga〕补偿事务不一定成功；可重试事务要幂等；用于定时运行涉及多系统写时的补偿思路。
- 〔E73 Quartz 2.3.0〕misfire 定义、`misfireThreshold`、Cron / Simple trigger 的 misfire 指令、JDBC JobStore 集群。**缺口**：`clusterCheckinInterval` 的定义、smart policy 的精确说明（页面只指向 Javadoc）。
- 〔E74 Temporal Schedules〕overlap policy 六种、Catchup Window、pause-on-failure、Backfill、时区默认 UTC、Workflow ID 追加时间戳。**缺口**：BufferAll 的缓冲大小、DST 说明。
- 〔E75 Airflow〕`catchup` 默认值、data interval、`max_active_runs`、时区与夏令时、多调度器行锁。**缺口**：`dagrun_timeout`。
- 〔E76 Celery beat〕默认 UTC、只能有一个 beat、可能重叠。**缺口**：夏令时、停机后的补跑。
- 〔E77 BullMQ Job Schedulers〕`upsertJobScheduler`、不能自定义 job id、上一个开始处理才生成下一个。**缺口**：停机与错过迭代、幂等保证。
- 〔E78 XXL-JOB 官方文档〕调度过期策略、阻塞处理策略、路由策略、数据库锁。**缺口**：官网首页无这些内容，读的是仓库 `doc/XXL-JOB官方文档.md`。
- 〔E79 APScheduler 3.x〕`misfire_grace_time`、`coalesce`、`max_instances`、job store 不得共享、夏令时多跑少跑的说明。**缺口**：jitter、gap / fold 的具体规则。
- 〔E80 Kubernetes CronJob〕`concurrencyPolicy`、`startingDeadlineSeconds`、错过 100 次、`timeZone`、约一次创建 Job。
- 〔E81 PostgreSQL〕`SKIP LOCKED`、advisory lock 的会话 / 事务语义与 `LIMIT` 陷阱。**缺口**：`pg_try_advisory_lock` 函数细节。
- 〔E82 Redis 分布式锁〕单实例加锁与释放、主从异步复制违反互斥、需实现 fencing token。原 `use/patterns` 路径 404，读的是 `clients/patterns` 路径。
- 〔E83 Kleppmann · How to do distributed locking〕效率锁 vs 正确性锁；租约过期后写入问题；fencing token。
- 〔E84 Azure Leader Election〕选主的做法与注意事项；互斥服务是外部依赖和单点；选举非确定性。
- 〔E85 Python zoneinfo 与 PEP 495〕`fold`、gap / missing、`timedelta` 运算后 `fold=0`、`tzdata`。**缺口**：zoneinfo 文档本身没有说明不存在时刻的处理，本文的顺延取值是 Luz 的设计，不是引自文档。
- 〔E54 OWASP LLM06〕以用户本人身份与权限执行、高影响动作人工批准（见底座 §18）。

## 17. 与 Luz-System 配置台的字段对口

| 配置台（计划任务契约 `SCH-*`） | 本文 |
|---|---|
| `target{type, id, version_policy: pinned, version}` | `target`；定时默认固定已发布版本 |
| `run_as{principal, roles, store_ids}`（服务身份，权限不超过创建者，范围随服务身份固定，不继承任何人的会话令牌） | `run_as` + `permission_snapshot`（§13） |
| `cron`（5 段）、`tz`、`start_at`、`end_at` | 同；`tz` 为 IANA 时区名 |
| `misfire`（skip / fire_once / catch_up）、`catchup_window_s`、`overlap`（skip …）、`max_parallel` | 同；Luz-Dev 增补 `misfire_grace_s`、`max_catchup_runs` |
| `timeout_s`、`retry{max_attempts, backoff: exponential_jitter}`、`pause_on_failure`、`jitter_s`、`defer_ok`、`depends_on`、`notify`、`input_template` | 同（§2.1、§9、§11） |
| 状态 active / paused（manual、failure、target_invalid）/ expired | §3 |
| 触发 `trigger`：schedule、manual、replay、catchup、dependency | `agent_schedule_fire.trigger` |
| 跳过原因 overlap、paused、expired、peak_deferred | `skipped_reason`，另增 budget、target_invalid |
| 默认进批量车道；高风险写入审批走预警；支付、退款执行、改价、改权限不做成计划任务的动作 | `queue-concurrency.md` §2、§13 第 6 条；§12.1 保存校验拒绝这类动作 |

`depends_on`：上游计划某次触发成功（`succeeded`）后才生成本计划对应的触发记录，`trigger=dependency`；上游失败或被跳过则本次 `skipped(paused)` 并写原因，不空转重试。

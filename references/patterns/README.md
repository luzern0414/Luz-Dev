# 业务逻辑模式库

Luz Dev 后端开发的业务逻辑参考。每篇写清：方案对比与默认选择、数据模型、状态机、并发与幂等、失败与补偿、测试清单，以及对应的参考代码与规范编号。写技术方案时，先按方案的模块读对应篇目，再用 Luz-Crawl 调研项目特有的部分（`references/research.md`）。

| 篇目 | 解决的问题 | 参考代码 | 测试 |
|---|---|---|---|
| [inventory.md](inventory.md) | 库存模型、扣减时机、防超卖、预占 / 确认 / 释放、流水对账 | `07-inventory` | 13 |
| [order.md](order.md) | 下单流程、价格快照、状态机、超时关单、订单号 | `08-order` | 12 |
| [consistency.md](consistency.md) | 幂等、事务边界、发件箱、Saga / TCC 对比、补偿与对账 | `00-framework` | 框架测试 |
| [pricing.md](pricing.md) | 满减 / 折扣 / 券叠加互斥、分摊、部分退款金额 | `17-campaign/pricing` | 9 |
| [coupon.md](coupon.md) | 券发放、领取、锁定、核销、回退、过期 | `16-coupon` | 10 |
| [accounts.md](accounts.md) | 储值本金 / 赠送、余额流水、积分、退卡 | `15-recharge/wallet` | 5 |
| [reservation.md](reservation.md) | 课程 / 教练 / 场地名额、候补、取消截止、签到、爽约 | `13-reservation/booking` | 7 |
| [after-sales.md](after-sales.md) | 仅退款 / 退货退款、额度控制、防超退 | `10-after-sales` | 5 |
| [seckill.md](seckill.md) | 秒杀、热点库存、分层削峰、Redis 预扣 | — | 压测清单 |
| [jobs.md](jobs.md) | 定时 / 延迟任务、单实例、幂等、分批 | `08-order/jobs.py` | 5 |
| [cache.md](cache.md) | 缓存读写模式、穿透 / 击穿 / 雪崩 | — | 清单 |
| [catalog-cart.md](catalog-cart.md) | SPU / SKU、改价、上下架、购物车合并与失效 | — | 清单 |
| [purchase-rules.md](purchase-rules.md) | 起售、单笔上限、周期限购（件数 / 次数）、只能买一次、共享限额、门店范围、一人多号、新客专享、退款退回名额、超出部分按原价 | `08-order/purchase.py` | 18 |
| [multi-store.md](multi-store.md) | 多门店 / 多租户数据隔离 | `22-admin-rbac` | 清单 |
| [access-control.md](access-control.md) | 无人值守场馆的入场判定、在场管理、设备指令与回执 | — | 清单 |
| [queue-concurrency.md](queue-concurrency.md) | 智能体运行队列：优先级车道、四级配额、租户公平调度、背压与 429、预计等待、取消 / 过期 / 死信、模型 RPM / TPM 令牌桶、批量错峰、队列选型、扩缩与优雅停机 | `agent/01-app`（待建） | 清单（含伪代码验收） |
| [scheduler.md](scheduler.md) | 可配置计划与智能体定时触发：分布式抢占与围栏、misfire、重叠、幂等、夏令时、动态增删改查、`run_as` 与权限快照、调度方案选型 | `agent/01-app`（待建）、`backend/25-jobs` | 清单 |
| [alerts-hitl.md](alerts-hitl.md) | 风险预警与人在回路：状态机、去重、升级静默、通知、处理结果回传校验、阻塞与非阻塞续跑、事件名 | `agent/13-workflow`（中断恢复） | 清单 |
| [rules-engine.md](rules-engine.md) | 规则引擎与配置驱动计算（绩效、单据、提成、折扣、评分卡）：版本与灰度、表达式安全执行、整数分与舍入、快照与复算、智能体配置读取 / 计算 / 复核工具、引擎选型 | `agent/14-rules`、`agent/00-core/safe_expr.py` | 18 项 |
| [workflow-engine.md](workflow-engine.md) | 可视化业务流引擎：流程 DSL、发布前校验、执行器、检查点与人工中断、草稿 / 发布 / 回滚、调试与评测、权限分离 | `agent/13-workflow` | 31 项 |
| [multi-agent.md](multi-agent.md) | 多智能体协同后端：五种模式、委派契约、最小上下文、权限随行、上限、预算分摊、失败隔离 | `agent/13-workflow`（子流程深度） | 清单 |
| [knowledge-base.md](knowledge-base.md) | 知识库后端：入库流水线、增量与下线、检索时权限过滤、混合检索与重排、命中测试与评测、引用核对、未命中回流 | `agent/05-knowledge` | 9 项 |

支付、退款、对账见 `backend/09-wechat-pay/MODULE.md`；结果页见 `references/result-patterns.md`；运行配置与日志见 `references/config-logging.md`；智能体见 `references/agent-foundation.md`；安全与合规规则见 `references/standards.json`。

后七篇（queue-concurrency 至 knowledge-base）是智能体平台化能力的后端实现契约，对应 Luz-System 的《智能体平台配置台设计规范》，规则卡 `agent-queue`、`agent-scheduler`、`agent-alerts`、`agent-rules`、`agent-workflow`、`agent-multi`、`agent-knowledge`（`python -X utf8 scripts/context.py <kind>`）。它们的“依据”只写读过原文能支撑的结论，没读到的写在各篇末尾的缺口里。

## 共同原则

1. 数据库裁决并发：条件更新与唯一约束，不先读后写，不用应用内锁。
2. 状态字段只通过 `luzback.StateMachine.advance` 改变。
3. 每个写操作都幂等；资金与数量类变化写只追加的流水，并能对账。
4. 事务里不调外部接口；事务外的副作用走发件箱。
5. 每个“已提交但后续失败”的路径都有补偿，每天对账兜底。
6. 金额用分；部分退款按分摊后的行实付。

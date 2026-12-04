# 规则引擎与配置驱动计算（绩效核算、单据核算、提成阶梯、折扣、评分卡）

适用：计算规则在后台配置、由程序确定性执行、智能体只负责读配置、调用计算、复核差异并解释的场景——绩效与提成核算、单据金额核算、阶梯与折扣、评分卡与等级。
核心原则：**模型不心算。** 规则、数字、版本、舍入全部由程序按配置计算并留快照；模型拿到的是带版本的规则摘要和计算结果，回答里的数字只能来自这些结果（底座 §10 数字落地）。
参考代码：`agent/14-rules`（整数分与舍入、阶梯 / 公式 / 评分卡、快照与复算、配置读取 / 计算 / 复核工具服务，附测试）、`agent/00-core/code/agent_core/safe_expr.py`（受限表达式）；模块详设 `references/module-specs/rules.json`。
相关规范：MONEY-001、MONEY-003、AGENT-001、AGENT-008、AGENT-022、AGENT-028、AGENT-029、OBS-002、ADMIN-006；依据编号 E97–E109 见 `references/agent-foundation.md` §18。

## 1. 谁做什么

| 角色 | 做什么 | 不做什么 |
|---|---|---|
| 后台配置人（运营 / 财务） | 编写规则、试算、跑黄金样例、提交审核、发布、回滚 | 直接改已发布版本；绕过审核与发布权限 |
| 程序（规则服务） | 按身份与日期选版本、校验输入、确定性计算、写快照、写审计、发变更事件 | 让模型决定用哪个版本、怎么舍入 |
| 智能体 | 读规则摘要（解释“为什么是这个数”）、把业务数字交给计算工具、复核别处算出的结果、把差异交给人 | 自己做加减乘除；改规则；决定身份、门店、角色；凭记忆引用过期规则 |

编辑、审核、发布是三个独立权限（`rules:edit` / `rules:review` / `rules:publish`），同一个人不能既编辑又发布同一版本。

## 2. 配置数据模型

通用列 `id`、`created_at`、`updated_at` 同模块详设约定，不列出。

### 2.1 表

| 表 | 用途 | 关键字段 |
|---|---|---|
| `rule_set` | 规则集（一类计算，配置台编号 `RS-*`） | `rule_set_key`（如 `commission`）、`tenant_id`、`domain`（performance / bill / commission / discount / scorecard）、`name`、`owner`、`status` |
| `rule_set_version` | 规则集的一个版本，**发布后不可变** | `rule_set_id`、`version`（只增）、`status`、`effective_from`（含）、`effective_to`（不含，空 = 长期）、`priority`、`scope`（门店 / 角色，JSONB）、`rollout`（灰度范围，JSONB）、`visibility`（字段组 → 可见角色，JSONB）、`content`（JSONB，见 §3）、`content_sha256`、`schema_version`、`change_note`、`created_by`、`reviewed_by`、`published_by`、`published_at` |
| `rule_golden_case` | 黄金样例 | `rule_set_id`、`name`、`inputs`、`expected`、`tags`（boundary / rounding / zero / max）、`created_by` |
| `rule_trial_run` | 试算与回归记录 | `version_id`、`kind`（trial / golden / regression）、`result`、`diff_summary`、`run_by`、`at` |
| `rule_calc_snapshot` | 结果快照 / 计算记录（§7），只追加 | `computation_id`（= `calc_id`，唯一）、`tenant_id`、`rule_set_key`、`config_version`、`config_hash`、`engine_version`、`as_of`、`input_snapshot_id`、`input_hash`、`inputs`、`result`、`breakdown`（逐步轨迹，= `trace`）、`context`（门店、期间、`run_id`）、`operator`（用户、`run_as`）、`computed_at`、`supersedes` |
| `rule_read_log` | 读取、计算、复核的审计 | `tenant_id`、`user_id`、`run_as`、`run_id`、`action`、`scope`、`version`、`content_sha256`、`as_of`、`hidden_fields`、`ok`、`error`、`at` |
| 发件箱事件 | `config.published` / `config.rolled_back`（§8） | 复用 `outbox_events` |

约束：`(rule_set_id, version)` 唯一；已发布版本的 `content`、`effective_*` 不可更新（数据库触发器或应用层 + 测试）；发布时校验同一 `rule_set` 在同一范围内**生效区间不重叠**，或重叠但 `priority` 明确不同（重叠且同优先级同生效日 = 配置错误，发布被拒，选版本时也直接报 `RULE_AMBIGUOUS`，不随便选一个）。

### 2.2 版本状态机

```text
draft ──提交审核──► reviewing ──通过──► approved ──发布──► published ──到期/下线──► retired
   ▲                  │驳回                                  │
   └──────────────────┘                                      └─ 回滚 = 复制旧版本内容成一个新的更高版本并发布（版本号只增不减）
```

- 只有 `published` 且在有效期内的版本参与计算；`draft`、`reviewing`、`approved` 不参与。
- **灰度**：`rollout.stores` 指定门店先用新版本，其余仍用旧版本；观察黄金样例和回归差异无异常后去掉灰度范围转全量。
- **期间锁定**：已结算 / 已关账的期间，禁止发布生效日早于关账日的版本；追溯更正走“重算”（生成新快照 `supersedes` 旧快照），不改历史快照。
- 有效期用日期，起含止不含；时区按租户业务时区算“某天”，存日期不存时间戳。

## 3. 规则内容格式

内容是 JSON，由 `agent_rules.engine.RuleContent`（Pydantic，`extra="forbid"`）校验，保存与发布前都校验，校验失败不能发布。三种类型：

| 类型 | 用途 | 关键字段 |
|---|---|---|
| `tiered` 阶梯 | 提成、阶梯奖励、阶梯折扣 | `base`（依据的输入）、`mode`：`marginal`（超过部分按更高档计）或 `whole`（整额按所在档计）、`tiers[{lower, upper, rate, fixed_cents}]`（从 0 开始、上限等于下一档下限、最后一档无上限）、`rounding` |
| `formula` 公式 | 单据核算、折扣叠加、封顶保底 | `steps[{name, expr, round}]` 有序步骤，每步一个受限表达式；`output` 指定结果步骤；`rounding` |
| `scorecard` 评分卡 | 绩效评分、等级 | `items[{name, weight}]`（权重合计必须为 1）、`grades[{min_score, grade}]`、`rounding` |

输入声明 `inputs[{name, type: decimal|integer|cents|string, required, min, max}]`：没声明的输入拒绝，缺少必填拒绝，超范围拒绝，**float 一律拒绝**。比例和费率写成 Decimal 文本（`"0.035"`），不写 JSON 浮点数。示例（阶梯提成，销售额以分计）：

```json
{ "kind": "tiered", "mode": "marginal",
  "inputs": [{"name": "sales_cents", "type": "cents", "min": "0"}], "base": "sales_cents",
  "tiers": [ {"lower": "0", "upper": "1000000", "rate": "0.03"},
             {"lower": "1000000", "upper": "3000000", "rate": "0.05"},
             {"lower": "3000000", "rate": "0.08"} ],
  "rounding": {"places": 0, "mode": "half_up"} }
```

“分段累进”和“整额按档”是两种不同的业务含义，**必须在配置里显式选 `mode`，没有默认值**；界面给出同一输入下两种结果的对比，避免误选。

## 4. 引擎选型

| 方案 | 是什么（读到的） | 适合 | 不适合 / 注意 |
|---|---|---|---|
| **Luz 自带：声明式表格 + 受限 Decimal 表达式**（`agent_rules` + `safe_expr`） | 阶梯 / 公式 / 评分卡三类，AST 白名单，Decimal 与整数分 | 金额类、需要审计与复算的核算；规则由运营在表单里配置 | 规则之间要做大规模推理匹配 |
| Drools | 前向 / 后向推理规则引擎加 DMN 引擎；Phreak 模式匹配；DRL 的 `when`/`then`；无状态会话“类似函数”，适合校验、计算、路由；规则打包成 KJAR（Maven），按 `releaseId` 加载；`KieScanner` 热更新，文档只推荐开发期配 SNAPSHOT，固定版本不自动更新（〔E97〕） | 成百上千条相互作用的规则、需要推理与冲突消解（salience、agenda group） | 运维重；规则要懂 DRL；金额精度与审计要自己补 |
| Easy Rules | 轻量 Java 规则库；注解 / 流式 / 表达式 / YAML 定义；组合规则；**项目处于维护模式，只接受缺陷修复**（〔E102〕） | 小型 Java 内部规则 | 新项目不建议选；文档未读到优先级数值方向 |
| Camunda DMN | 决策表加 FEEL；hit policy：UNIQUE（多条命中即无效）、ANY、FIRST，多结果的 RULE ORDER、COLLECT（可 SUM / MIN / MAX / COUNT）；Camunda 不支持 PRIORITY 与 OUTPUT ORDER；同 key 再部署版本号 +1，默认用最新版（〔E98〕） | 业务人员维护决策表、已有流程引擎 | FEEL 的数值类型 / 确定性本文未读到；Camunda 8 的决策版本化未读到 |
| json-logic | 规则即 JSON，一个规则一个运算符；官网称不跑 `eval`、规则只读数据无副作用，该声明只在首页，README 与 operations 页没有安全声明；有自己的 truthy 规则（〔E99〕） | 前后端共享的轻量条件判断 | 数值精度 / decimal 未读到，JS 端是原生 number，**不要用它算钱** |
| CEL | 无副作用、非图灵完备；README 称线性时间，语言定义页给的是多项式界；溢出报错；适合“编译一次、反复求值”（〔E100〕） | 授权 / 路由类布尔条件 | decimal 支持未读到，不用于金额 |
| OPA（Rego） | 把决策与执行解耦；bundle 带 `revision`；决策日志含决策编号、bundle 版本、输入、结果（〔E101〕） | 权限与策略决策 | 不是金额核算引擎 |

**Luz 的选择**：金额核算用自带的声明式引擎，原因是必须同时满足 Decimal 精确、整数分输出、舍入显式、结果可复算、配置可审计这几点，而上面几个通用引擎都需要在外面再包一层才满足；规则复杂到需要大规模推理时再引入 Drools / DMN，并保留本文的版本、快照、权限、审计契约。

## 5. 表达式安全执行

1. **绝不 `eval` / `exec` / `compile` 配置或模型给的字符串。** Python 文档明确写：`eval` 执行任意代码，传入不可信输入会产生安全漏洞；`ast.literal_eval` 虽然只接受字面量，文档仍警告小输入也可能造成内存或 C 栈耗尽、CPU 被拖死，不建议用于不可信数据（〔E106〕）。
2. 自己写 AST 白名单解释器（`safe_expr`）：只允许常量、变量名、点取值与下标、`and/or/not`、比较、`+ - * / %`、三元、白名单函数；**不允许** `**`、位运算、lambda、推导式、f-string、赋值、`import`、以下划线开头的名字或属性、非白名单函数、关键字参数。simpleeval 的作者自己承认“很多聪明人认为沙箱化 CPython 是不可能的”，并声明无担保（〔E107〕），所以我们不依赖“把 Python 沙箱起来”，而是语法本身没有循环、递归、I/O 和反射。
3. 白名单函数：`d`（转 Decimal）、`round(值, 位数, 方式)`、`min`、`max`、`sum`、`abs`、`between`、`clamp`、`len`、`contains`。**没有** `now`、`random`——计算要确定，时间由程序作为输入传入（simpleeval 默认带 `rand`，与确定性冲突，〔E107〕）。
4. 资源上限：表达式 ≤ 500 字符、≤ 200 个节点、嵌套 ≤ 20 层；数字字面量 ≤ 15 位有效数字（更长用 `d("…")`）；求值次数由步骤数界定（≤ 50 步）；保存时和发布时用同一个解析器校验，运行时再校验一次。
5. 变量只来自声明的输入和前面的步骤；变量里出现 float 直接报错；除数为 0 报 `ExprError`，进入计算过程而不是抛给模型。
6. 表达式错误是配置问题：保存阶段就要报，运行阶段的错误写进审计并返回 `CALC_ERROR`，不吞掉、不返回 0。

## 6. 金额、Decimal 与舍入

1. **存储与对外一律整数分**（`*_cents`，MONEY-001）；比例、费率、权重用 Decimal 文本；任何位置不出现 float。Python 文档：大多数十进制小数无法用二进制精确表示，`0.1+0.1+0.1 == 0.3` 为 False，需要精确十进制用 `decimal`；`Decimal(0.1)` 会得到一长串二进制展开，应传字符串（〔E103〕〔E104〕）。
2. Stripe 等支付接口的金额也用货币最小单位的整数；零小数货币（如日元）直接传面额，不乘 100，且有少数特例（〔E105〕）。所以 Luz 的“分”在多币种项目里要改成“最小单位”，币种与小数位数进配置，不写死 100。
3. **舍入方式必须显式**：`half_up`（四舍五入）、`half_even`（银行家）、`down`（截断）、`up`（进一）。Python 的 Decimal 默认是 `ROUND_HALF_EVEN`，内置 `round(Decimal)` 也是平局取偶（〔E103〕），与财务常见的四舍五入不同，所以**配置里不留默认**，由规则作者选，试算页显示一个平局例子（12.345 → 12.35 还是 12.34）。
4. 舍入只发生在配置写明的步骤（每步 `round`）和最终落到整数分时（`rounding`）；中间过程保持高精度（上下文精度 34 位）。多次舍入的误差会累积，复杂公式优先“中间不舍入、最后一次舍入”。
5. **分摊用最大余数法**：把总额按权重分给多方，各份先取整数部分，剩下的分按小数部分从大到小依次补 1 分，小数部分相同按固定顺序（下标）——保证各份之和恰好等于总额（MONEY-003，`agent_rules.money.allocate`）。Fowler 的 Money 模式指出舍入到最小单位时很容易丢分；第三方示例说明 5 分按 70/30 分配时，向下取整漏 1 分、向上取整凭空多 1 分，按比例顺序谁拿余数必须有明确规则（〔E108〕；该例子不是 Fowler 页面原文）。**余数归谁**（第一份 / 最大余数 / 指定账户）是配置项，写在规则里。
6. 输入进入计算前由程序转换：数字文本 → Decimal，整数 → 整数；`cents` / `integer` 类型输入不允许小数。

## 7. 确定性与结果快照

**确定性要求**：同一规则内容 + 同一输入 + 同一引擎版本 → 同一输出。不依赖当前时间、随机数、字典顺序、外部查询（需要的外部数据由调用方作为输入显式传入并记入快照）。

每次计算写一条快照 `rule_calc_snapshot`：

```json
{ "calc_id": "uuid5(内容哈希, 输入, as_of)", "rule_set": "performance.commission", "version": 2, "content_sha256": "…",
  "engine_version": "1.0", "as_of": "2026-10-15",
  "inputs": {"sales_cents": "2000000"}, "outputs": {"amount_cents": 90000},
  "trace": [{"tier": 1, "span": "1000000", "rate": "0.04", "amount": "40000.00"}, {"tier": 2, "span": "1000000", "rate": "0.05", "amount": "50000.00"}, {"step": "round", "before": "90000.00", "after": 90000}],
  "context": {"run_id": "run_…", "store_id": "s1", "period": "2026-10"} }
```

- 业务单据（绩效单、结算单、折扣明细）保存 `calc_id`，不只保存数字；追问“这个数是怎么来的”时按 `calc_id` 取快照，给出过程。
- **复算**：`replay(snapshot, version)` 用快照里的输入和同一份内容重算，输出是否一致；内容哈希不同直接判不一致（规则被改过）。用于对账、申诉、审计、引擎升级后的回归。
- 快照里的输入属于业务数据，按保留策略和访问权限保护；`trace` 对没有明细权限的角色隐藏公式细节，只给结论与“按第 N 档计”。
- Fowler：与其做双时间维度（实际发生时间 + 记录时间），不如保存详细的计算过程来回答“为什么”，更新保持只追加（〔E109〕）；OPA 的决策日志同样记录决策编号、bundle 版本、输入和结果，用于审计与离线排查（〔E101〕）。

## 8. 配置变更事件与缓存失效

1. 发布 / 回滚 / 下线在同一事务写 `rule_set_version` 与发件箱事件 `config.published {object_type: "rule_set", object_id, version, previous_version, effective_from, scope, changed_keys}`（回滚发 `config.rolled_back {from_version, to_version, by}`；事件名与配置台一致），投递后：① 智能体服务和后台的规则缓存失效；② 控制台流推 `config.changed`；③ 写审计。
2. 缓存键 = `(tenant_id, rule_set_key, version_hash, 适用范围)`（与配置台一致；缓存值带 `effective_to`，到期即失效，跨业务日切换版本不会读到旧值），值带 `version` 与 `content_sha256`；TTL 60 秒作兜底；收到事件立即失效。**计算工具永远读版本存储做最终选择**，不使用模型上下文里“上次读到的规则”。
3. **在途运行绑定版本**（`bind_at`，规则集级配置）：`run_start`（默认：运行第一次读该规则集时记下 `(version, content_sha256)` 写入运行状态，之后同一运行内的计算都用它，保证一次运行内前后一致）、`document_date`（按单据日期取版本）、`latest`（每次取最新，只用于不落单据的咨询类问答）。绑定记录进运行的审计。
4. 绑定的版本在运行期间被撤回（`retired` / 灰度回滚）：运行内继续使用已绑定版本完成本次，但在快照里标注 `superseded_during_run=true`，对账时可见。
5. 中断后恢复（预警 / 审批后续跑）：绑定记录随检查点保存，恢复后沿用，不因恢复时间变化而换规则。

## 9. 试算、黄金样例与发布前回归

发布前必须全部通过，任何一条失败阻止发布：

1. **结构与表达式校验**（§3、§5）。
2. **黄金样例**：每个规则集至少包含各档边界（每个阶梯的下限、下限−1 分、上限）、零值、最大值、舍入平局、分摊余数的样例，格式 `{name, inputs, expected}`；`run_golden` 返回失败列表。改规则后样例随版本一起评审。
3. **试算**：运营在后台输入样例，同时显示新版本与当前线上版本的结果和过程，差异高亮；试算不写业务单据，写 `rule_trial_run`。
4. **历史回归**：取最近 3 个期间的真实输入（脱敏）重算新旧版本，输出差异分布（人数、总额变化、最大单笔变化）；超过阈值（如总额变化 > 5%）需要审核人书面确认。
5. **灰度**：先在部分门店生效（`rollout`），对比实际差异，再转全量。
6. 回滚演练：能一键回滚到上一版本（新增更高版本号），回滚也走审计与变更事件。

## 10. 智能体工具契约

三个只读工具（`side_effect="read"`，幂等；`result_kind="multi"`，每次运行 `max_calls_per_run` 均为 3，同参不重复）。**模型填的只有业务参数**，身份与业务上下文由程序按令牌和会话注入。工具名与参数同 Luz-System 配置台：

| 工具 | 模型填写的参数 | 程序注入（模型不可见、不可改） | 返回 | 超时 |
|---|---|---|---|---|
| `get_rule_config` | `rule_set_key`、`as_of`、`purpose`（calc / review / explain）、`include`（summary / tiers / formulas / variables） | 租户、用户、角色、门店范围、`run_as`、业务上下文（周期、部门、币种）、`run_id` | `version`、`version_hash`、`effective_from/to`、`scope_applied`、`context`、**字段级过滤后**的 `content`、`masked_fields`（字段名 + 原因 `no_permission`）、`etag`、`ttl_s` | 3 秒 |
| `calculate_by_rule` | `rule_set_key`、`as_of`、`inputs`、`mode`（calc / dry_run）、`pin_version`（续跑时固定版本） | 同上 | 结果快照：`computation_id`、`config_version`、`config_hash`、`input_hash`、`engine_version`、`result`（整数分）、`breakdown`（逐步轨迹）、`context`、`computed_at`；`dry_run` 不落库，正式计算只追加一条计算记录、不改业务数据 | 8 秒 |
| `compare_with_actual` | `computation_id`、`actual`（实际值） | 同上 | `match`、`diffs[{field, expected(计算值), actual, difference, ratio, basis}]`、`unexplained`（实际值里计算没覆盖的项）、`computation_id`、`config_version`、`config_hash` | 3 秒 |

配置台的 `calculate_by_rule` 还可接 `input_refs`（单据 / 员工的引用列表，由程序按调用者权限取数，批量用一次算多个）：本技能 v1 的服务只接 `inputs`，`input_refs` 的取数依赖业务模块的带权限查询接口，由各项目在注册工具时补上（取数只能由程序做，模型不填数字来源）。

约束与行为：
1. 参数模型 `extra="forbid"`，**没有** `tenant_id`、`user_id`、`store_id`、`role` 字段；模型输出里写了也无处可放（AGENT-001）。
2. 版本由程序按 `as_of`、范围、灰度选择；多条命中按优先级、生效日、版本号，并列同级报 `RULE_AMBIGUOUS`；没有适用规则报 `NO_RULE`（`for_model` 写“该日期没有已发布规则，请告知用户联系管理员，不要估算”）。
3. 权限：先查 `rules:read` / `rules:calculate` / `rules:verify`；规则版本的 `scope` 不覆盖调用者的门店 / 角色 → 视为没有适用规则；**字段级**：没有 `rules:read_detail` 的角色只看到规则类型和要提供的输入（`kind`、`inputs`），阶梯、公式、权重等被列入 `hidden_fields`；规则版本的 `visibility` 可按字段组指定可见角色。“算得出但看不到公式”是允许的组合。
4. 每次读取、计算、复核写 `rule_read_log`（谁、哪次运行、哪个版本与哈希、`as_of`、隐藏了哪些字段、是否成功）；`run_as` 与 `run_id` 必填。
5. 给模型的返回里带一句固定提示（`for_model`）：“数字以 `outputs` 为准，不要自行换算或四舍五入；差异交给人处理”。`compare_with_actual` 不一致时，智能体的任务是**说明差异并产生预警**（`unexplained` 单独列出并可生成预警）（`alerts-hitl.md`），不是“把数字改对”。
6. 回答里涉及金额 / 分数 / 等级时，输出核验（底座 §10）把本轮 `calculate_by_rule` 的 `outputs` 作为落地依据，找不到来源的数字拦截。
7. 工具描述按提示词改动对待：改描述、参数、返回都要跑评测（底座 §11），评测集含“引用过期规则”“越权读取他店规则”“诱导模型自己算”的对抗样例。

```python
class ReadConfigParams(Contract):
    """读取当前适用的规则配置（版本、有效期、规则内容）。核算前先读，不凭记忆。"""
    rule_set_key: str = Field(pattern=r"^[a-z][a-z0-9_.]{2,63}$", description="规则集编码，如 commission")
    as_of: date = Field(description="按哪一天的规则计算，YYYY-MM-DD，例如业务发生日")
    purpose: Literal["calc", "review", "explain"] = "calc"
    include: list[Literal["summary", "tiers", "formulas", "variables"]] = ["summary"]

class CalculateParams(Contract):
    rule_set_key: str
    as_of: date
    inputs: dict[str, str | int]
    mode: Literal["calc", "dry_run"] = "calc"
    pin_version: int | None = None

class CompareParams(Contract):
    computation_id: str
    actual: dict[str, str | int]
```

（完整实现与测试见 `agent/14-rules`。）

### 10.1 与 Luz-System 配置台规则集契约的对口

配置台存储的规则集（`RS-*`：`rule_set_key`、`version`、`status`、`effective_from/to`、`scope{tenant_id, store_ids, roles}`、`hit_policy`、`variables[]`、`tiers`、`rules[]`、`golden_cases[]`、`change{reason, approved_by[], backtest_ref}`）与本文引擎内容的关系：

| 配置台 | 引擎（`agent_rules`） | 状态 |
|---|---|---|
| `tiers.mode`：分档累计 / 整体计价；`bands[{from, to, rate, flat}]`，边界左闭右开 | `mode: marginal / whole`；`tiers[{lower, upper, rate, fixed_cents}]` | 对口（分档累计 = `marginal`）；`flat` 是元，需适配成 `fixed_cents` |
| 评分卡：指标 → 权重 → 档位 → 得分 → 等级；权重合计 100% | `scorecard`：`items[{name, weight}]`（合计 1）、`grades` | 对口；配置台的“指标档位得分”需展开成输入（指标得分）；百分比 ↔ 小数由适配层换算 |
| `variables[]`：键、名称、类型、单位、口径、精度、舍入方式、币种 | `inputs[{name, type, min, max}]` + 每步 / 最终 `rounding` | **部分**：口径文字、币种、单位目前不进引擎，只作展示；金额在配置台是“元”的 Decimal 字符串（精度 2），引擎对外是整数分——适配层用 `yuan_to_cents` 在边界换算，**换算与舍入点要写进规则集** |
| `rules[{id, name, priority, when, then{deduct}, alert}]` + `hit_policy`（unique / first / collect / all，数字越小越先判断） | 目前只有 `formula` 的有序步骤 | **缺口**：条件命中型规则（扣罚、加分）与命中策略冲突检测未实现，本技能先用 `formula` 步骤里的 `between` / 三元表达式表达；实现时沿用 `safe_expr`，并在发布前做冲突检测（同优先级条件重叠且动作不同、区间空隙、被遮盖的规则、缺少兜底） |
| `golden_cases[{id, input, expected, tolerance, source}]` | `run_golden` 的 `{name, inputs, expected}` | 对口；`tolerance`（金额容差）未实现，默认 0 |
| 适用范围覆盖链：全局 → 租户 → 门店 → 角色，最具体覆盖上一层，只有标记可覆盖的项才能被改写，结果标出每个值来自哪一层 | `scope` + `priority` 选出**一个**版本，不做字段级合并 | **缺口**：字段级覆盖链未实现；`scope_applied` 目前只给出命中版本的范围 |
| `effective_from/to` 带时区的时间戳；计算按单据业务日期取版本 | 日期（起含止不含）；`as_of` 为业务日期 | 对口：配置台的时间戳取租户业务时区的日期部分 |
| 批量回测、影子运行、变更申请的“影响摘要” | 黄金样例 + 历史回归（§9） | 回测 / 影子运行的批量计算入口未实现，用 `calculate`（`dry_run`）逐条算 |
| 计算记录：`computation_id`、`config_version`、`config_hash`、`input_snapshot_id`、`input_hash`、`engine_version`、`result`、`breakdown`、`run_id`、`operator`、`computed_at` | 快照同名字段（§7） | 对口 |
| 事件 `config.published`、`config.rolled_back` | §8 | 对口 |

## 11. 与后台、门店经营设置的边界

- 规则配置是**业务规则数据**，放在 `rule_set*` 表由后台维护；与“经营设置”（退款手续费、起送价等简单键值，ADMIN-006）的区别：规则有版本、生效区间、试算与审核、结果快照，经营设置是带风险级别的单值。简单的单值参数不要升格成规则集。
- 与运行配置文件（`config-logging.md` §2）的区别：规则随业务变，由运营在后台改；运行参数随发布变，在文件里改。
- 与 Luz-System 对齐的界面：规则列表 / 版本时间线 / 内容表单（按三类规则渲染）/ 试算 / 黄金样例 / 回归差异 / 审核 / 发布 / 灰度 / 回滚；字段口径见本文 §2、§3、§12。

## 12. 后台接口（规则管理）

| 方法与路径 | 权限 | 说明 |
|---|---|---|
| `GET/POST /api/v1/admin/rules/sets` | `rules:edit` | 规则集列表 / 创建 |
| `POST /…/{code}/versions` | `rules:edit` | 新建草稿（可从某版本复制） |
| `PUT /…/{code}/versions/{v}` | `rules:edit` | 修改草稿（`If-Match`），仅 `draft` |
| `POST /…/{code}/versions/{v}/validate` | `rules:edit` | 结构与表达式校验，返回逐条问题 |
| `POST /…/{code}/versions/{v}/trial` | `rules:edit` | 试算（新旧版本对比） |
| `POST /…/{code}/versions/{v}/golden` | `rules:edit` | 跑黄金样例 |
| `POST /…/{code}/versions/{v}/regression` | `rules:edit` | 历史输入回归 |
| `POST /…/{code}/versions/{v}/submit`、`approve`、`reject` | `rules:edit` / `rules:review` | 审核流转，审核人 ≠ 编辑人 |
| `POST /…/{code}/versions/{v}/publish` | `rules:publish` | 发布（含灰度范围）；通过校验、样例、重叠检查才成功 |
| `POST /…/{code}/rollback` | `rules:publish` | 回滚（新增版本） |
| `GET /…/{code}/versions` | `rules:read` | 版本时间线与差异 |
| `GET /api/v1/admin/rules/snapshots/{calc_id}` | `rules:read_detail` | 快照与过程；`POST …/replay` 复算 |

## 13. 测试清单

- 金额：`allocate` 各份之和恒等于总额（随机权重 1000 组）；舍入四种方式的平局样例；`Decimal(float)` 与 float 输入被拒；整数分输出。
- 阶梯：每个边界值（下限、下限−1 分、上限）两种 `mode` 的结果；未连续的阶梯被拒；最后一档无上限。
- 表达式：`**`、`__class__`、`__import__`、lambda、推导式、非白名单函数、超长字面量、除零全部被拒或报 `ExprError`；变量里有 float 被拒。
- 确定性：同输入同规则重复计算 `calc_id` 与输出一致；`replay` 一致；规则内容被改后 `replay` 判不一致。
- 版本选择：起含止不含；草稿不生效；多条按优先级；并列同级报 `RULE_AMBIGUOUS`；灰度只覆盖指定门店；租户隔离。
- 权限与字段：无 `rules:read_detail` 看不到阶梯 / 公式但能计算；`visibility` 指定角色可见；门店范围不覆盖视为无规则；工具参数里的身份字段被拒。
- 审计：读取、计算、复核、被拒绝的尝试都有 `rule_read_log`，含 `run_as` 与 `run_id`。
- 复核：预期值与实算值不一致时返回差异（整数分）；一致返回 `match`。
- 发布：校验、黄金样例、区间重叠、期间锁定任一失败阻止发布；回滚新增版本；变更事件使缓存失效；在途运行沿用绑定版本。
- 对抗评测：诱导模型自己算、引用旧规则、越权读他店规则、要求公开隐藏字段。

## 14. 依据与读过的原文范围

2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，措辞以原站为准）；编号与链接见底座 §18。

- 〔E97 Drools 文档 8.44〕Phreak 规则引擎、DRL、salience / agenda group / activation group、无状态与有状态会话、KJAR 与 `KieScanner`、DMN 1.1–1.4。**缺口**：电子表格式决策表专章、`updateToVersion`、默认执行顺序是否确定。
- 〔E98 Camunda DMN〕决策表、hit policy、FEEL、DRG、Camunda 7 部署版本化。**缺口**：PRIORITY / OUTPUT ORDER 在 Camunda 官方页没有（语义来自 Flowable 与 Drools 页，本文未采用）；FEEL 数值类型与确定性；Camunda 8 决策版本化。
- 〔E99 json-logic〕JSON 规则格式、操作符、truthy 规范、官网首页的安全声明。**缺口**：数值精度与 decimal。
- 〔E100 CEL〕README 与语言定义页的无副作用、非图灵完备、线性时间 / 多项式界、溢出报错。**缺口**：decimal；“hermetic”一词两次抓取结果矛盾，未引用。
- 〔E101 OPA〕决策与执行解耦、bundle `revision`、签名 bundle、决策日志字段与脱敏。
- 〔E102 Easy Rules〕维护模式、规则定义方式、组合规则、引擎参数。**缺口**：优先级数值方向。
- 〔E103 Python decimal〕精确输入、仅结果舍入、默认 `ROUND_HALF_EVEN`、`quantize`、`Decimal(0.1)`、`FloatOperation` 陷阱。〔E104 Python 浮点教程〕二进制表示误差，精确十进制用 `decimal`。
- 〔E105 Stripe 货币〕最小单位整数、零小数货币与特例。**缺口**：零小数货币完整清单未提取。
- 〔E106 Python `eval` / `ast.literal_eval`〕任意代码执行警告；`literal_eval` 仍不适合不可信数据。**缺口**：两页尾部各有几千字符被截断未读；OWASP 代码注入页只有定义，没有具体防护措施。
- 〔E107 simpleeval〕基于 `ast` 的白名单、默认函数含 `rand`、下划线属性封禁、`**` 与字符串长度上限、作者的安全声明。
- 〔E108 Fowler · Money〕混币种相加与舍入丢分两个风险；页面没有分摊算法（需看 PEAA 第 18 章），余数分配方法来自第三方示例。
- 〔E109 Fowler · Temporal Property / 时间叙事〕有效日期、快照、双时间维度往往可避免，保存详细计算过程更简单，追加式更新。**缺口**：`EffectivityIntervals` 页 404。
- 〔E54 OWASP LLM06〕在下游系统里仲裁、以用户本人身份执行（见底座 §18）。

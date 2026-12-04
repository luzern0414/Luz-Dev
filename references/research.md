# 调研：用 Luz-Crawl 取得真实资料

先用 Luz-Crawl 核实实施问题。技术方案的外部事实来自本阶段实际打开的原文。把影响实现的结论写入方案的“调研结论与来源”章节及对应的功能决定。`scripts/tech_plan.py research` 为详细模块研究准备路线并导入可核验的正文。

调研按四个方向覆盖实际在范围内的系统与功能。

| 层 | 内容 | 来源 |
|---|---|---|
| 同类系统 | 同类产品的开源实现（模块划分、数据模型、状态机）、整体架构文章 | `systemArchetypes`：mall、food、booking、membership-store、saas-admin 的检索与参考仓库 |
| 业务模块 | 每个模块的设计做法：订单状态机、防超卖、库存预占、优惠叠加、储值、预约名额、售后、定时任务、缓存、幂等与最终一致… | `modules.<id>.queries`，并先读 `references/patterns/` 中对应篇目 |
| 外部平台与法规 | SDK、依赖支持版本、授权、平台数据与接口限制、发布和合规 | `modules.<id>.officialUrls`，补上当前锁定版本的官方原文 |
| 必查主题 | Web 与接口安全、后台登录与会话、HTTPS 与服务器加固、容器化部署与发布回滚、云服务器与网络、监控告警、备份恢复、密钥与依赖、数据保护与等级保护 | `baselineTracks`：按任务类型自动加入，与方案选了哪些模块无关 |

## 1. 什么时候必须调研

下列决定在写实施方案或代码前，按 [Crawl 证据合同](../../Luz-Crawl/references/evidence-policy.md) 使用 `search` 或 `deep`。已知网址可和查询一起提交，技术问题需要有真实查询路线。

| 触发情况 | 查到什么才可决定 |
|---|---|
| 新增功能，或改变业务状态、权限、数据保证、异步与失败行为 | 查同类实现的入口、服务端校验、状态变化和结果证据。核对目标 API、数据库约束、事务和恢复语义。 |
| 接入平台、部署产品或引入、升级组件 | 查锁定版本的官方 API、兼容和弃用说明。成熟实现要核对源码位置、发布版本、许可、安装条件、维护和退出成本。 |
| 实现或联调发现未知限制 | 把可复现症状、版本、接口和期望作为下一轮问题。验证超时、限流、不可用、重复或乱序后决定重试、降级、补偿或人工处理。 |

局部修复既定行为时，只有当前源码、锁定合同及可复现测试共同覆盖问题，且接口、授权、依赖及失败语义无新决定，才在现有诊断或已批准方案的实施阶段按 `--research local --reason` 登记具体证据。批准方案完全沿用时，将方案版本、代码和实测记录作为实施依据。明确联网要求、时间敏感事实和未解释的外部限制按当前任务实际核验。

### 功能实现依据

在方案原有追溯表或工作记录中，每个关键 FN-ID 记一行选择及验证。用 Crawl 的 `coverage` 指到实际采用位置。批准的业务规则、发布方事实与本项目技术决定各自写明出处。

| 问题 | 应有的记录 | 放到哪里 |
|---|---|---|
| 目标 API、SDK、平台能否工作 | 锁文件或镜像版本、原文小节、条件、限制、实际请求或最小试验结果 | 接口映射、环境配置和联调测试 |
| 复用本地或第三方实现 | 候选的版本或提交、源码入口、许可、所支持的状态和能力、采用或淘汰理由及适配范围 | 技术选型、依赖锁定、替换方案 |
| 状态与数据何时生效 | 允许的转换、数据库约束、并发事件顺序、幂等范围、事务及审计 | 状态表、迁移、事件合同及并发或重放测试 |
| 出错时用户怎么办 | 观测到的失败、超时预算、可重试错误、同键补查、降级范围、人工接手、恢复后对账 | 错误与结果契约、运行手册和故障演练 |

**仓储入库示例。** 从“并发收货时如何限制超收、收货区的实物量何时变为可分配、ERP 回传超时能否重送”出题。对照 [ERPNext 收货文档](https://docs.frappe.io/erpnext/purchase-receipt) 和 [同类版本的收货源码](https://github.com/frappe/erpnext/blob/v15.0.0/erpnext/stock/doctype/purchase_receipt/purchase_receipt.py)，再按目标数据库版本核对 [事务隔离](https://www.postgresql.org/docs/18/transaction-iso.html)。对照本项目规则选定收货与上架的写入时点，以同一单行测试部分到货、并发扣减、重放和外部回执。在外部系统支持的范围内验证 [事务发件箱和消费去重](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)，并写出待对账状态。

### 正式方案的来源要求

以下是 `tech_plan.py` 按模式检查的方案来源要求，与阶段记录分别验证。

| 任务类型 | 方案来源的附加门槛（`references/research-sources.json` → `thresholds`） |
|---|---|
| implementation | 已阅读 6 个，其中官方或法规 2 个、同类系统开源实现 1 个；`officialRequired` 模块各至少 1 个官方来源；没有来源的模块给出警告 |
| operations | 已阅读 3 个，官方 1 个 |
| analysis | 已阅读 4 个，官方 1 个 |
| diagnosis | 已有行为的定点诊断按本地依据。需联网时仍满足 Crawl 阶段要求，模块官方来源适用时仍核对 |
| review | 无附加门槛 |

`officialRequired` 的模块（登录、支付、退款、对账、人脸、上传与内容安全、订阅消息、隐私、储值、定位、部署、资质、协议，以 `research-sources.json` 为准）没有官方来源时方案不能提交审核。

### 必查主题（baselineTracks）

任何要上线的系统都绕不开安全与运维，所以这部分不靠模块选择触发，而是按任务类型固定加入：

| 主题 | id | 适用任务 | 必须有官方或标准来源 | 方案里要落成的内容 |
|---|---|---|---|---|
| Web 与接口安全 | `web-security` | implementation、operations、analysis、review | 是（OWASP Top 10、API Security Top 10、REST / CSRF / SSRF / 上传） | 每类风险的防护做法：参数校验、越权检查、防重放、限流、上传白名单 |
| 后台登录、会话与操作安全 | `admin-security` | 同上 | 是（OWASP Authentication / Session / Password / MFA） | 密码哈希算法与参数、登录失败锁定阈值、会话时长、二次验证、敏感操作审计 |
| HTTPS 与 Web 服务器加固 | `http-hardening` | implementation、operations、analysis | 是（TLSRef Server-Side TLS 指南、OWASP HTTP Headers / TLS、nginx、Let's Encrypt） | TLS 版本与套件、HSTS、CSP 等响应头、证书续期、nginx 限流 |
| 容器化部署、CI/CD 与发布回滚 | `container-deploy` | 同上 | 是（Docker 安全与构建、OWASP Docker / CI/CD） | 镜像构建、非 root 运行、流水线密钥、发布与回滚步骤、零停机迁移 |
| 云服务器与网络安全 | `host-security` | 同上 | 否 | SSH 与安全组、系统更新、WAF / DDoS、源站隐藏 |
| 监控、日志与告警 | `observability` | 同上 | 否 | 指标、告警规则与阈值、结构化日志与脱敏、链路追踪 |
| 备份、恢复与容灾 | `backup-dr` | 同上 | 是（PostgreSQL 归档与 PITR、Redis 持久化） | 备份频率、保留期、RPO / RTO、恢复演练 |
| 密钥管理与依赖安全 | `secrets-supply-chain` | implementation、operations、analysis、review | 是（OWASP Secrets / Dependency） | 密钥存放与轮换、依赖漏洞扫描、提交前泄露检查 |
| 接口契约与数据建模 | `api-data` | implementation、analysis、review | 是（OpenAPI、RFC 9457、Idempotency-Key 草案、PostgreSQL 隔离与迁移） | 契约格式与版本、错误与幂等、分页、金额与时间类型、隔离级别与并发测试、在线迁移做法（`api-design.md`） |
| 数据安全、个人信息保护与等级保护 | `data-protection` | implementation、operations、analysis | 否（法规条款仍以官方原文为准） | 敏感字段加密与脱敏、等保定级、个人信息安全措施 |

- 检索与直读链接由 `research --build / --run` 自动生成，来源打上主题 id，像模块一样计入覆盖。
- 每个适用主题至少一个已读来源，标“是”的主题至少一个官方或标准来源，否则 `submit` 拒绝。
- 结论写成具体配置值并标 `[S#]`，进入“安全与规范”“上线、运维与合规”两章；不要只写“做好安全”。
- 技能维护等不涉及上线系统的方案用 `research NN --no-tracks` 关闭。

## 2. 命令

先执行阶段检索。独立实施方案用 `luz-dev/technical-plan`，商业联合设计用 `luz-system/design`，实施阶段的新问题用 `luz-dev/implementation`。同项目从状态根获取共享 Crawl 目录。已有本阶段联网记录时，沿用原主题与模式并用 `--append` 补缺口。

```powershell
python -X utf8 D:/Codes/Luz-Crawl/scripts/crawl_preflight.py run --caller luz-dev --session "<会话>" --stage technical-plan --research search --topic "仓库收货过账与接口回传" --query "PostgreSQL 库存 条件更新 并发 收货" --query "ERPNext purchase receipt stock ledger partial receipt" --url "https://www.postgresql.org/docs/18/transaction-iso.html" --compact
```

逐篇读正文后按共享合同生成复盘、补充信息、`conclude` 和 `check`。用下面的命令将确认的正文登记到方案，或按模块查仍缺的细节。

```powershell
# 1) 创建方案时写明项目类型、系统原型与额外模块；调研路由、模式阅读清单和核对表都由它们决定
python -X utf8 scripts/tech_plan.py new "健身房下单小程序技术方案" --mode implementation `
  --project-type miniprogram,admin,backend --archetype booking --modules face

# 2) 补充本项目特有的官方页面或检索（可选）
python -X utf8 scripts/tech_plan.py research 06 --add-link "face|https://cloud.tencent.com/document/product/867" `
  --add-query "bing=face|健身房 人脸门禁 本地比对 方案"

# 3) 只生成 Luz-Crawl 输入文件，先检查
python -X utf8 scripts/tech_plan.py research 06 --build

# 4) 执行：先直读官方原文，再分批检索；每批完成即导入方案（耗时较长，放到后台运行）
python -X utf8 scripts/tech_plan.py research 06 --run --task "<本阶段前置检索的任务目录>" --read 2 --pause 6

# 4b) 因站点冷却失败的检索会记录下来；稍后再次 --run 只补跑失败的部分
python -X utf8 scripts/tech_plan.py research 06 --run --only queries --pause 10

# 5) 导入已有合集、手动登记来源、补模块标签
python -X utf8 scripts/tech_plan.py research 06 --ingest "E:\Skill输出\Luz-Crawl\012-主题\raw\<合集目录>"
python -X utf8 scripts/tech_plan.py research 06 --source-url "https://www.postgresql.org/docs/18/transaction-iso.html" --source-evidence "<本阶段已核验的页面归档>" --source-module api-data
python -X utf8 scripts/tech_plan.py research 06 --tag S7=payment,refund
```

`--run` 在 `raw/` 下写 `research-links.txt`、`research-plan.json` 与 `research-run.log`。项目优先复用 `project.json` 的 `crawl.task_root`。其他会话用 `--task` 绑定前置检索的任务目录，续搜沿用 `research.crawlFolder`。已读页面与有效知识条目可减少补充合集的重复抓取。阶段实际搜索和结论继续由前置检索记录核对。没有待查问题时复用本阶段的已读归档。

```powershell
# 只补某些模块或必查主题（tracks 表示全部必查主题）
python -X utf8 scripts/tech_plan.py research 06 --run --topics tracks --pause 5
python -X utf8 scripts/tech_plan.py research 06 --run --only queries --topics host-security,data-protection
```

需要登录或验证的站点按 Luz-Crawl 的读取顺序处理（先静默、再最小化的可见浏览器、最后才请用户登录，结果为 `awaiting_user` 时用 `continue` 续接）；用户不登录时这些检索记为未读，不影响其他站点。

## 3. 来源分级

| 级别 | 例子 | 用法 |
|---|---|---|
| 官方 `official` | pay.weixin.qq.com、developers.weixin.qq.com、云厂商文档、框架官方文档 | 接口、参数、状态、限制以它为准 |
| 法规 / 标准 `standard` | gov.cn、cac.gov.cn、npc.gov.cn、OWASP、RFC | 合规与安全要求以它为准，写明条款号 |
| 开源 `opensource` | GitHub、Gitee | 参考实现与常见坑；不能直接当生产代码 |
| 社区 `community` | CSDN、博客园、掘金、知乎 | 只作经验参考；与官方冲突时以官方为准 |

只有打开原文并确认正文的来源才计为“已阅读”；搜索结果列表、站点外壳、404、需要登录而未完成的页面只算候选。

## 4. 写进方案

- 调研章节先写结论，再列来源。每条结论用 `[S#]` 引用来源编号，渲染后可点击跳到来源表。
- 写明核对日期：外部平台规则会变，例如“2026-10-26 核对：prepay_id 有效期 2 小时 [S3]”。
- 官方与社区说法不一致时写出差异，采用官方说法。
- 查不到可靠依据的数字（价格、费率、阈值）不写，或标“待用户确认”放进待决问题。
- 调研中发现的新通用规则，先补到 `references/standards.json`（带来源与核对日期），再在方案核对表中引用。

## 5. 先查知识库

`knowledge/` 的文件、类型、复核周期和命令见 `knowledge/README.md`；它只提供线索，不代替本阶段检索。

| 时机 | 自动发生的事 |
|---|---|
| `tech_plan.py new` | 方案模块在复核周期内的知识库来源加入方案（标记“知识库”），相关事实列在调研章节 |
| `research --build / --run` | 补充合集可复用未过期原文及近期成功查询；当前阶段的结论仍必须来自本阶段核验的记录 |
| 每次导入合集后 | 新读到的来源与检索记录写回知识库，并重建 `knowledge/index.html` |
| 任务收尾 | 人工提炼事实：`knowledge.py fact …`（必须引用知识库中的来源） |

## 6. 用 Luz-Crawl 调研的做法

节流、冷却、登录与验证的处理以 Luz-Crawl 的 SKILL.md 为准（按站点自适应节流，限流即停，不换入口规避）。本技能这边的做法：

| 做法 | 原因 |
|---|---|
| 官方文档优先用 `officialUrls` 直读；微信支付文档有 `.md` 纯文本版本与 `llms.txt` 索引 | 请求更少、正文更完整，检索只用于发现清单里没有的页面 |
| 检索按站点轮转、分批并暂停（`--batch`、`--pause`）；被冷却的检索记入 `retryQueries`，下次 `--run` 只补跑这些；成功的记入 `doneQueries` 不再重复 | 同站与同引擎连续请求会触发冷却 |
| 微信开放文档部分旧地址已迁移：从官方页面的导航或索引重新找地址，更新 `officialUrls` | 旧地址显示 unavailable |
| 其他会话同时在用 Luz-Crawl 时，调研期间不并行跑多个大合集；失败的页面下一轮补读 | 节流预算按站点共享 |

调研不可用（扩展未连接、站点全部受限）时，记录具体阻塞并补充可核验来源。不得起草缺少依据的业务结论；旧 `--skip` / `--user-consent` 参数已禁用，历史 `research.skip` 记录也不能豁免来源与覆盖检查。

# 接口契约与数据建模

接口与数据库是交接给前端、Luz-Ops 和后来维护者的契约。本篇写契约怎么定、错误与幂等怎么返回、分页和版本怎么做、数据怎么建模和迁移；框架里已落地的实现是 `backend/00-framework`（`luzback.errors`、`luzback.idempotency`、`luzback.listing`、`luzback.app`），共用约定与接口索引见 `backend/API.md`，硬规则见 `backend/SPEC.md` §6。相关规范：API-001、API-002、INPUT-003、ORDER-002、ABUSE-001、DATA-001、DATA-002、DATA-005、DATA-006、AUTHZ-004。

## 1. 契约文件

| 项 | 做法 |
|---|---|
| 格式与版本 | OpenAPI 3.1.x（`packages/contracts/openapi.yaml`）。3.1 的 Schema 与 JSON Schema 2020-12 完全兼容，新增顶层 `webhooks`（支付、渠道回调写在这里）。OpenAPI 已发布 3.2.x（最新 3.2.1，2026-09-10；新增 QUERY 方法、SSE / JSON Lines 流式媒体类型等），但规范写明次版本可能有不兼容变化，生成器、校验器和 Schemathesis 都确认支持之前不升 |
| 单一来源 | 契约由实现导出（FastAPI 导出 `/openapi.json`）并提交；CI 对比导出与提交的文件，不一致即失败；前端客户端、Luz-Ops 的契约测试（Schemathesis）都读同一份 |
| 内容 | 每个操作有稳定的 `operationId`，写明鉴权、权限码、幂等要求、成功与全部错误状态的响应 schema；设计里的操作编号（`A-…`）和页面编号写进 `x-` 扩展或绑定表，不写进给客户的文档 |
| 变更 | 先改契约再改代码；只加字段不升版本，删字段、改语义升大版本（`/api/v2/`）；共用约定与变更顺序见 `backend/API.md` |

## 2. 错误：信封与问题详情

| 场景 | 返回 |
|---|---|
| 小程序、后台（默认） | `{"code": 4091, "message": "库存不足", "data": {...}}`，HTTP 状态表达大类，业务含义看 `code`（`backend/SPEC.md` §4） |
| 开放接口与愿按标准处理错误的客户端 | 请求头 `Accept: application/problem+json` 时返回 RFC 9457 问题详情，状态码与信封一致 |

RFC 9457（2023-07，取代 RFC 7807）的成员：`type`（URI，缺省 `about:blank`，不要求可解析，客户端不得自动解引用）、`title`（问题类型的简短说明）、`status`（只是参考，但必须与 HTTP 状态码一致）、`detail`（本次出现的说明）、`instance`（本次出现的标识）；可加扩展成员，客户端必须忽略不认识的扩展。Luz 的写法（`luzback.app.problem_body`）：`type` = `urn:luz:problem:<reason 或错误码名>`，`instance` = `urn:luz:request:<X-Request-Id>`，扩展成员 `code`、`retryable`、`trace_id`，参数错误另有 `errors[{pointer, detail}]`（JSON Pointer，对应 RFC 的 422 示例）。两种形态都不返回堆栈、SQL、内部地址、密钥和第三方原始报错（INPUT-003）。

## 3. 幂等

产生副作用的写接口必须带 `Idempotency-Key`（`luzback.idempotency.run_idempotent`）。语义对照 IETF 草案 `draft-ietf-httpapi-idempotency-key-header`（目前是 -08，仍是草案不是 RFC；值是 Structured Field 的字符串，针对 POST、PATCH）：

| 情况 | 处理 | Luz 错误码 |
|---|---|---|
| 同一个键、同样的请求，第一次已成功 | 返回第一次的结果，不重新执行 | 原结果 |
| 同一个键，第一次失败（事务已回滚，幂等记录与业务写一起回滚） | 重试按新请求重新执行；Stripe 则会把 500 也当作第一次结果保存，两者不同，契约里写明 | — |
| 同一个键，第一次还在处理 | 409 | 4092 |
| 同一个键，请求体不同 | 422，换新键重新提交 | 4093 |
| 必须带键而没带 | 400 | 4001 |

键由客户端生成（推荐 UUID，服务端接受 8–128 位 `[A-Za-z0-9-_:.]`），一次用户意图一个键，重试沿用；服务端按“操作者 + 用例 + 键”保存，请求体指纹用 sha256，记录与业务写入同一事务，保留 24 小时由定时任务清理，处理中超过 60 秒的记录视为僵尸可被接管（`backend/SPEC.md` §6 第 5 条），保留期限写进接口文档。Stripe 的做法可对照：键最长 255 字符、至少保留 24 小时后才清理、参数不一致报错。回调类请求按渠道事件或业务单号幂等，不用这个头。

## 4. 分页、排序与筛选

| 类型 | 规则 |
|---|---|
| 游标分页（小程序列表） | `cursor` 不透明且 URL 安全，不让客户端解析；`next_cursor` 为空表示到头；`limit` 有上限；排序键必须带唯一键兜底（`ORDER BY created_at DESC, id DESC`），游标记录最后一行的排序值 |
| 页码分页（后台） | `page_size` 有上限（100）；排序同样带唯一键；数据在翻页中变化会漂移或重复，导出与对账用游标或固定的时间区间，不用页码 |
| 筛选与排序 | 字段白名单，未知参数返回 4001（`luzback.listing.ListSpec`）；不让客户端传任意排序表达式 |

深翻页用 offset 会随页数变慢并在数据变化时重复或漏行，大表列表走游标（键集）分页；键集分页不能跳到任意页，需要“跳页”的后台界面保留页码分页并限制最大页数。

## 5. 版本、弃用与限流头

| 项 | 做法 |
|---|---|
| 版本号 | 大版本在路径里（`/api/v1/`）；稳定版只有大版本（`v1`），不出现 `v1.1`；向后兼容的新增不升版本 |
| 弃用 | 弃用的接口返回 `Deprecation` 头（RFC 9745，Structured Field 日期，如 `@1688169599`）和 `Sunset` 头（RFC 8594，HTTP 日期，不得早于弃用时间），并用 `Link: <文档地址>; rel="deprecation"` 指向说明；旧版保留不少于 6 个月，并通知调用方 |
| 限流 | 429 与 `Retry-After`（秒数或 HTTP 日期，RFC 6585、RFC 9110）；`RateLimit` 系列头仍是 IETF 草案（`draft-ietf-httpapi-ratelimit-headers-11`，有效期到 2026-11-24），不作为契约依赖 |
| 其他 | 不支持的方法返回 405、不支持的媒体类型返回 415；令牌、密钥、口令不放 URL（会进访问日志） |

## 6. 数据建模

| 项 | 做法 |
|---|---|
| 金额 | 整数最小单位（分）存 `BIGINT`；PostgreSQL 文档把 `numeric` 列为存金额的精确类型，`real` 与 `double precision` 不精确，`money` 类型不用；需要小数运算的计算在应用里用 `Decimal` 并显式舍入（MONEY-001） |
| 时间 | `timestamptz`，内部存 UTC；不用不带时区的 `timestamp` 存时间点；业务日界线按门店时区计算（DATA-004） |
| 唯一与软删除 | 软删除用部分唯一索引 `UNIQUE (…) WHERE deleted_at IS NULL`，查询条件要含同样的谓词才用得上该索引；关键约束落在数据库（DATA-001） |
| 索引 | 复合索引把等值条件列放前、范围条件列放后；最左列的约束决定索引是否好用；只为真实查询建索引，每个索引都拖慢写入 |
| 审计 | 业务审计写应用层追加表（谁、何时、做了什么、前后值摘要，OBS-002）；数据库审计扩展（如 pgAudit）不是事务性的，也不能可靠审计超级用户，只做补充；审计与安全日志分开存放并防篡改 |
| 版本 | PostgreSQL 每个大版本支持 5 年，14 版 2026-11-12 起不再支持，新项目用仍在支持的版本（部署默认 PostgreSQL 16 以上）；MySQL 以 8.4 手册为准 |

### 6.1 事务、隔离与锁

| 项 | PostgreSQL | MySQL 8 InnoDB |
|---|---|---|
| 默认隔离级别 | Read Committed | Repeatable Read |
| 条件更新（库存、名额、余额：`UPDATE … SET n = n - 1 WHERE n >= 1`） | 并发更新会等待，随后对新版本行重新判断 WHERE，所以守卫在默认级别下就正确（ORDER-003） | 同样靠 WHERE 守卫与 `rowcount` 判断；范围扫描加 next-key 锁（记录加间隙），唯一索引等值命中只锁记录 |
| 提高隔离级别 | Repeatable Read 与 Serializable 会报序列化失败，**整个事务**要重试；用到就要有重试代码和上限 | 同 |
| `SELECT … FOR UPDATE` | 多个对象按固定顺序加锁避免死锁；`SKIP LOCKED` 看到的是不一致视图，只用于队列取任务，不用于一般业务 | 支持 `NOWAIT`、`SKIP LOCKED`，同样只用于队列 |

默认在 Read Committed 下用条件更新、唯一约束和版本号解决并发，只有确实需要时才提高隔离级别并加重试；锁等待要有超时。

### 6.2 迁移（对应 DATA-002、DATA-006）

| 操作 | 做法 |
|---|---|
| 新增带默认值的列 | PostgreSQL 11 起常量默认值不重写整表；易变默认值（如 `random()`）会重写整表，分批回填 |
| 加约束 | 先 `ADD CONSTRAINT … NOT VALID`（不扫表、可立即提交），再 `VALIDATE CONSTRAINT`（只取较弱的锁）；`SET NOT NULL` 前先有已验证的 `CHECK (col IS NOT NULL)` 可跳过全表扫描；外键 `ADD FOREIGN KEY` 取 `SHARE ROW EXCLUSIVE` 锁 |
| 在线建索引 | `CREATE INDEX CONCURRENTLY`：不挡写入，但不能在事务块里执行、要扫两遍表，失败会留下 INVALID 索引，删除后重试；迁移工具里把它单独成一步 |
| 锁 | 很多 `ALTER TABLE` 取 `ACCESS EXCLUSIVE` 锁，期间任何读写都被挡住，且默认无限等待；迁移会话里先设 `lock_timeout`（例如 2 秒；官方不建议写进 `postgresql.conf`，会影响所有会话），超时就退出并稍后重试 |
| 发布顺序 | expand → 部署兼容新旧的代码 → 回填 → contract；破坏性迁移单独一个版本（`operations.md` §3） |

### 6.3 多门店与多租户隔离

隔离条件由数据访问层统一注入（AUTHZ-004），不靠每个接口自己写。客户端传来的门店、租户编号只是选择器，必须与已验证的身份核对（OWASP 多租户速查表）。PostgreSQL 行级安全（RLS）可作第二道防线：没有策略时默认拒绝，表属主默认绕过（需 `FORCE ROW LEVEL SECURITY`），超级用户与带 `BYPASSRLS` 的角色总是绕过，所以应用账号不用这些角色；策略只看当前行，子查询策略在 Read Committed 下有竞态泄露风险；租户上下文用事务内的 `SET LOCAL` 设置，不用带特权的连接；缓存键含租户（或门店）编号。

## 依据

| 来源 | 给出的结论 | 用在 |
|---|---|---|
| [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) | 问题详情的媒体类型与五个成员、`type` 缺省与不解引用、`status` 与 HTTP 状态一致、扩展成员、不暴露实现细节 | §2 |
| [OpenAPI 规范站](https://spec.openapis.org/oas/)、[3.1 发布说明](https://www.openapis.org/blog/2021/02/18/openapi-specification-3-1-released)、[3.2.0 说明](https://spec.openapis.org/oas/v3.2.0.html) | 最新版本号；3.1 与 JSON Schema 2020-12 兼容、新增 webhooks；次版本可能不兼容 | §1 |
| [Idempotency-Key 草案](https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header)、[Stripe 幂等请求](https://docs.stripe.com/api/idempotent_requests) | 键唯一、不得与不同载荷复用（422）、处理中重复（409）、缺键（400）、过期策略要公布；Stripe 保存首次结果、255 字符、24 小时 | §3 |
| [Google AIP-158](https://google.aip.dev/158)、[Stripe 分页](https://docs.stripe.com/api/pagination)、[Use The Index, Luke](https://use-the-index-luke.com/no-offset) | 页令牌不透明、空令牌表示结束；游标分页；offset 漂移 | §4 |
| [RFC 9745](https://www.rfc-editor.org/rfc/rfc9745.html)、[RFC 8594](https://www.rfc-editor.org/rfc/rfc8594.html)、[RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)、[RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html)、[RateLimit 头草案](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/)、[Google AIP-185](https://google.aip.dev/185)、[OWASP REST 安全速查表](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) | 弃用与下线头、429 与 Retry-After、RateLimit 仍是草案、路径大版本、405/415 与 URL 不放秘密 | §5 |
| PostgreSQL 文档：[事务隔离](https://www.postgresql.org/docs/current/transaction-iso.html)、[显式锁](https://www.postgresql.org/docs/current/explicit-locking.html)、[SELECT](https://www.postgresql.org/docs/current/sql-select.html)、[数值类型](https://www.postgresql.org/docs/current/datatype-numeric.html)、[日期时间](https://www.postgresql.org/docs/current/datatype-datetime.html)、[Don't Do This](https://wiki.postgresql.org/wiki/Don't_Do_This)、[多列索引](https://www.postgresql.org/docs/current/indexes-multicolumn.html)、[部分索引](https://www.postgresql.org/docs/current/indexes-partial.html)、[CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html)、[ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html)、[客户端配置（lock_timeout）](https://www.postgresql.org/docs/current/runtime-config-client.html)、[行级安全](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)、[版本支持](https://www.postgresql.org/support/versioning/) | 默认隔离与序列化失败重试、WHERE 重新判断、SKIP LOCKED、加锁顺序、金额与时间类型、索引列序与部分索引、在线建索引与迁移锁、RLS 行为、版本支持期 | §6 |
| MySQL 8.4 手册：[隔离级别](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)、[InnoDB 锁](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking.html)、[锁定读](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html) | 默认 Repeatable Read、next-key 锁、NOWAIT 与 SKIP LOCKED | §6.1 |
| [pgAudit](https://github.com/pgaudit/pgaudit)、[OWASP 日志速查表](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)、[OWASP 多租户速查表](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html) | 数据库审计的局限、防篡改、租户编号只是选择器与缓存键含租户 | §6 |

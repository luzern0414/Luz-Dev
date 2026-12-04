# 知识库后端：接入、权限检索、评测与回流

适用：智能体依赖的知识库（规则、制度、FAQ、产品资料、绩效与单据核算口径说明）的后台搭建与检索服务：接入 → 解析 → 分块 → 向量化 → 索引 → 发布的流水线，增量更新与下线，**检索时权限过滤**，混合检索与重排，评测与命中测试，无答案阈值，引用核对，未命中回流。
与底座的关系：底座 §9 是规则与默认值；本文是后端实现契约和缺口清单。实时数据（价格、库存、订单状态）不进知识库，只走工具（底座 §9 规则 4）；计算类口径走 `rules-engine.md`，知识库只放“说明”，不放可执行的计算规则。
参考代码：`agent/05-knowledge`（分块、内存 BM25、RRF、阈值、引用、缓存；本次补充 `acl.py` 检索权限、审核 / 下线 / 回滚、缓存按权限隔离、引用核对、命中测试、未命中记录，附测试）。
相关规范：AGENT-012、AGENT-013、AGENT-032、OBS-008；依据编号 E110–E124 见 `references/agent-foundation.md` §18。

## 1. 不变量

| # | 不变量 |
|---|---|
| 1 | **权限在查询内过滤**：门店、角色、有效期、审核状态、下线状态作为查询条件，先于召回和打分；不能“先检索再在应用里过滤”（先检索会让不可见内容影响排序、分数、缓存和日志） |
| 2 | 身份来自令牌（`Principal`），不来自请求体、模型输出、工具参数；没有身份的检索只能看到不限门店、不限角色的内容 |
| 3 | 未审核的文档不可检索；下线立即生效，不等缓存过期、不等索引重建 |
| 4 | 每个回答引用的片段必须出现在**本轮检索结果**里，引用带文档版本 |
| 5 | 找不到就明确说“没有找到”，给入口，不编造；未命中被记录并回流给运营 |
| 6 | 向量、片段、元数据、缓存、日志都按文本同等敏感度对待（OWASP：嵌入可被反推出原文） |

## 2. 接入流水线

```text
uploaded ─► parsing ─► chunking ─► contextualizing ─► embedding ─► indexed ─► reviewing ─► published ─► (offline | superseded)
              │            │              │               │            │          │
              └────────────┴──────────────┴───────────────┴────────────┴──────────┴─► failed（可重试 / 人工处理）
```

| 阶段 | 做什么 | 幂等与失败 |
|---|---|---|
| uploaded | 文档与元数据入库（`kb_document` + `kb_document_version`），算内容哈希 `content_sha`；同哈希已存在则不新建版本 | 重复上传返回已有版本 |
| parsing | 解析 PDF / Word / HTML / Markdown / 表格，去页眉页脚，表格转文本；提取标题结构；扫描隐藏文字、脚本、超大图片 | 解析失败 → `failed`，保留原文件供排查 |
| chunking | 按标题与语义边界分块 300–500 token，重叠 50，标题路径作前缀（`【文档 › 小节】`）；表格单独成块，超大表格拆分；敏感内容单独成块（§5.3） | 同版本同参数重跑得到同样的块与 `chunk_id`（`doc_id#序号`）和 `chunk_sha` |
| contextualizing | 用小模型结合全文为每块生成 50–100 token 说明，拼在块前，同时用于向量与 BM25 索引（对全文用提示缓存） | 逐块幂等，失败的块重试，不影响其他块 |
| embedding | 调嵌入模型，记录 `embedding_model` 与维度；批量请求受 TPM 限制（`queue-concurrency.md` §9–§11） | 以 `chunk_sha + embedding_model` 为键，已有则跳过；换模型时整体重嵌入，新旧并存直到切换 |
| indexed | 写入向量索引与关键词索引，元数据与 ACL 字段随块写入 | `UPSERT`；索引写入失败回滚到上一个已发布版本，不留半成品 |
| reviewing | 后台审核（内容与权限范围）；审核人 ≠ 上传人；审核前做自动检查：敏感信息扫描、注入特征扫描（“忽略以上指令”类）、权限范围是否过宽 | 驳回回到草稿 |
| published | 切换 `current_version` 指针（原子）；清检索缓存；写审计与变更事件 | 旧版本保留 7 天用于回滚（底座 §9） |

阶段推进由 `kb_ingest_job` 记录（状态、阶段、尝试次数、错误），通过队列的 `batch` 类别执行（`queue-concurrency.md`），进度推到控制台流 `kb.job.updated`。

分块依据：Unstructured 的 `by_title` 策略保留章节边界（同一块不会跨两个章节），`max_characters` 是硬上限、`new_after_n_chars` 是软上限，`overlap` 用于拆分超长元素产生的块之间，表格单独成块（〔E123〕；该页标注为旧版 Partition Endpoint，参数默认值页面未给出）。上下文前缀的收益：Anthropic 的实验里，top-20 检索失败率相对降低——上下文嵌入 35%（5.7% → 3.7%）、再加上下文 BM25 49%（→ 2.9%）、再加重排 67%（→ 1.9%）（〔E18〕〔E120〕）；这是该实验在其数据集上的结果，Luz 项目要用自己的评测集复测（§7）。

## 3. 数据模型

通用列同模块详设约定，不列出。

| 表 | 关键字段 |
|---|---|
| `kb_source` | `source_id`、`tenant_id`、`name`、`kind`（upload / url / connector）、`owner`、`default_acl`（门店、角色）、`review_required`（默认真） |
| `kb_document` | `doc_id`、`tenant_id`、`source_id`、`title`、`doc_type`、`current_version`、`status`（draft / published / offline / deleted）、`store_ids`、`acl_roles`、`valid_from`、`valid_to`、`acl_version` |
| `kb_document_version` | `doc_id`、`version`、`content_sha`、`file_ref`、`status`（building / indexed / reviewing / published / superseded / rejected）、`embedding_model`、`reviewed_by`、`reviewed_at`、`published_at`、`retain_until`、`change_note` |
| `kb_chunk` | `chunk_id`、`doc_id`、`version`、`tenant_id`、`store_ids`、`acl_roles`、`title_path`、`context`（≤ 400 字）、`text`、`chunk_sha`、`valid_from`、`valid_to`、`status`、`embedding`（向量，单独列 / 单独表）、`tsv`（全文索引） |
| `kb_ingest_job` | `job_id`、`doc_id`、`version`、`stage`、`status`、`attempt`、`error_code`、`started_at`、`finished_at` |
| `kb_hit_test` | 命中测试记录：`test_id`、`kb_scope`、`as_principal`（模拟的身份摘要）、`query`、`result_docs`、`filtered_counts`、`by`、`at` |
| `kb_eval_case` / `kb_eval_run` | 评测用例（`query`、`expect_docs`、`expect_no_answer`、`as_role`、`tags`）与评测结果（召回@6、拒答正确率、引用正确率） |
| `kb_miss_log` | 未命中：`tenant_id`、`query_hash`、`query_sample`（脱敏）、`reason`（no_hit / low_score / permission_filtered / unsupported）、`count`、`first_seen`、`last_seen`、`status`（new / triaged / doc_added / ignored） |
| `kb_feedback` | 回答点踩 / 人工接管关联的检索上下文：`run_id`、`chunk_ids`、`rating`、`reason` |

块的 ACL 字段**继承文档**：分块时复制，文档 ACL 变化时批量更新所有块并递增 `acl_version`；元数据与 ACL 必须投影到每个块行，否则块级引用不受过滤（Azure AI Search 文档特别说明分块索引的 ACL / 标签字段必须投影到每个 chunk 行，〔E118〕）。

### 3.1 与 Luz-System 配置台知识库契约的对口

配置台知识库（`KB-*`）：`kb_id`、`index_version`、`sources[]`（类型、更新方式、负责人）、`chunking{mode, max_tokens, overlap, delimiters}`、`embedding_model`（已有块后只读）、`retrieval{top_k, threshold, hybrid_weight, rerank}`、`acl`（库级角色）、`eval_set_id`、`status`；文档与块的元数据沿用本文 `kb_chunk`（`tenant_id`、`store_ids`、`acl_roles`、`doc_id`、`version`、`title_path`、`source`、`valid_from`、`valid_to`、`reviewed_by`）。

| 配置台 | 本文 |
|---|---|
| 分块模式：通用（分隔符、最大长度、重叠）、层级（按标题路径）、父子（小块匹配、大块回传） | §2 分块阶段；`chunking.mode ∈ general / hierarchical / parent_child`，**分块模式创建后不可改**（改要新建索引版本，Dify 同样不可改，配置台已写入） |
| 嵌入模型在文档解析前定好；已有块后更换需重新向量化并通过兼容检查 | §4 重建索引：影子索引并行构建；兼容检查可参考 RAGFlow 的做法（维度一致、平均余弦相似度不低于 0.9，来自配置台依据表，本技能未独立读过 RAGFlow 原文）；评测通过后切换 |
| 检索参数：数量、阈值、混合权重、是否重排、元数据过滤；命中测试里的改动只对本次测试有效，要应用必须显式保存并产生新的索引版本 | §6、§7.1：`POST /kb/hit-test` 带的参数覆盖仅本次有效，不写库 |
| 人工纠错入库：用户反馈“答错了”进入纠错队列；纠错内容经审核后作为新文档版本入库并标注来源为人工纠错，未经审核不进索引（防投毒） | §9 第 5 条；新增 `kb_document_version.source_kind = "human_correction"`，走同一审核流水线 |
| 看板：命中率、未命中数、过期文档数、评测召回率、引用校验失败数 | §7.2、§9 的指标；`GET /kb/stats` |
| 引用校验：回答里的引用编号必须在本轮检索结果里，不存在按模板回答；命中测试面板与线上日志都显示引用是否通过校验 | §8 |

## 4. 增量更新、下线与回滚

| 操作 | 做法 |
|---|---|
| 更新文档 | 新版本入流水线；按 `chunk_sha` 比对，**只对变化的块重新嵌入和生成上下文**；新版本审核通过后原子切换 `current_version`；旧版本标 `superseded` 保留 7 天 |
| 仅改权限 / 有效期 | 不重新嵌入；批量更新块元数据与 `acl_version`，清缓存；权限变更只有同步到索引才对检索生效（〔E118〕），所以变更事件要有同步完成的确认，监控“权限变更到生效”的延迟 |
| 下线 | 状态改 `offline`（块 `status=offline`）立即生效 → 清缓存 → 异步任务删除向量与全文索引条目 → 控制台事件；再上线要重新审核 |
| 回滚 | 在保留期内把 `current_version` 指回旧版本（旧块重新上线），写审计；超过保留期的旧版本向量已清理，需要重新入库 |
| 删除 | 软删除 → 保留期后物理删除原文、块、向量、全文索引、缓存、评测引用；同时检查记忆（`04-memory`）里由该文档派生的条目 |
| 有效期 | 过了 `valid_to` 自动不被检索（查询条件，不依赖清理任务） |
| 重建索引 | 嵌入模型 / 分块参数变化时影子索引并行构建，评测通过后切换，旧索引保留到确认无回归 |

### 目录与索引分开存储时

由权威目录决定可见版本。先按新版本幂等写入完整索引，在目录事务中切换发布指针，再按保留策略清理旧索引。目录事务回滚后，旧索引仍可检索。检索用目录给出的授权版本在索引查询中限定候选。匹配范围缺少当前嵌入索引时，按产品定义返回待就绪或明确降级，并在接口与界面暴露真实状态。

重复提交请求和重复上传原件分别校验。请求键绑定调用者与请求指纹。原件按有权复用的资料库范围和内容哈希查重。新的请求键复用现有作业时，在同一目录事务持久化绑定。验收覆盖同键重试、换键同原件、跨库同原件、同键改参数、断点恢复以及显式换版。复核实际文档、作业和向量数量。

用真实数据库和配置的嵌入模型验证。放入相似度更高的越权候选并限制返回条数，确认查询仍返回范围内的结果。先确认关键词没有命中，再用有权限的查询打开实际文档片段和原件。换版时在索引写入与目录切换边界验证失败、重试与重启。[PostgreSQL 17 候选物化](https://www.postgresql.org/docs/17/queries-with.html#QUERIES-WITH-CTE-MATERIALIZATION) · [pgvector 精确检索](https://github.com/pgvector/pgvector/blob/v0.8.7/README.md)

## 5. 检索时权限过滤

### 5.1 原则

1. 过滤条件 = 租户 AND 状态已发布 AND 已审核 AND 有效期 AND（门店范围为空 OR 与调用者门店有交集）AND（角色范围为空 OR 与调用者角色有交集）。**在候选选择阶段完成**，向量检索和关键词检索各自带上同样的条件。
2. 调用者身份来自令牌，由网关写入 `Principal(tenant_id, store_ids, roles)`；工具参数、模型输出、请求体里的身份字段忽略（AGENT-001）。没有 `Principal` 时只能看到不限门店、不限角色的内容（`agent_knowledge.acl.visible`）。
3. **BM25 统计只在可见集合上算**：词频、文档数、平均长度都不包含不可见文档，否则分数会泄露不可见内容的存在与词分布。`agent/05-knowledge` 的测试固定了这一点（有 / 无不可见文档时可见文档的分数相同）。
4. **缓存键带权限签名**：检索缓存 `(tenant, 归一化问题, 文档类型, 权限签名)`；否则店长问过的问题被店员命中缓存就越权了。文档下线 / 改权限时清缓存。这是本次在 `05-knowledge` 里修的一个真实缺口（原缓存键只有租户 + 问题 + 文档类型）。
5. 向量与片段按文本同等敏感度保护：嵌入可以被反推出大量原文（OWASP LLM08 把 embedding inversion 列为风险）；多租户共享向量库时一个租户的嵌入可能被另一个租户的查询检索到——对策是 permission-aware 的向量库、按逻辑和访问级别分区、检索活动留防篡改日志（〔E110〕）。
6. 日志记录检索行为（谁、问了什么的哈希、命中的文档编号与版本、被权限过滤掉的**数量**），不记录被过滤内容本身。

### 5.2 各种存储怎么落地（读到的做法与注意）

| 存储 | 过滤方式 | 注意 |
|---|---|---|
| **pgvector** | SQL `WHERE` 条件 + `ORDER BY 距离 LIMIT` | **近似索引（HNSW / IVFFlat）下过滤发生在索引扫描之后**：条件命中 10% 时，默认 `hnsw.ef_search = 40` 平均只剩约 4 行。对策：过滤列建普通索引；取值少用部分索引；取值多用分区（**多租户按租户分区**）；0.8.0 起可开迭代扫描 `hnsw.iterative_scan`（`strict_order` / `relaxed_order`）；扫描上限 `hnsw.max_scan_tuples` 默认 20,000。ACL 过滤会让近似索引返回行数不足，必须测召回（〔E35〕〔E116〕） |
| **PostgreSQL 行级安全（RLS）** | 表上启用 RLS，策略 `USING` 对每行评估，先于用户查询的条件；未建策略默认拒绝 | 超级用户和 `BYPASSRLS` 角色绕过；表 owner 默认绕过（可 `FORCE ROW LEVEL SECURITY`）；唯一键 / 外键检查总是绕过 RLS；只有 leakproof 函数才可能先于策略执行；子查询策略在 READ COMMITTED 下有竞态；**应用连接账号必须不是 owner 也没有 `BYPASSRLS`**。用 `current_setting()` 传租户 / 角色的做法本文未从该页验证，上线前查 `CREATE POLICY` 文档（〔E117〕） |
| **Qdrant** | 请求里的 payload 过滤（`must` / `should` / `must_not`），在图遍历期间过滤，先建 payload 索引再入库 | 多租户推荐单 collection + 租户 payload 分区，租户字段建 keyword 索引并设 `is_tenant: true`（v1.11.0 起），不推荐每租户一个 collection；强隔离可用自定义分片；BM25 / 稀疏 IDF 统计不随 payload 分区隔离，需要按租户限定（v1.19.0+ 的 `idf` 参数）。（〔E113〕〔E114〕；“过滤发生在搜索期间”来自 Qdrant 的过滤文章，非概念页） |
| **Pinecone** | 请求里的 `filter` 元数据过滤；多租户推荐每租户一个 namespace（读写永远只针对单个 namespace，下线租户删 namespace） | 单 namespace + 元数据过滤时，查询成本随整个 namespace 增长；按一长串用户 ID 过滤是反模式，改用访问控制组或 namespace（〔E115〕） |
| **Azure AI Search** | 自定义 security filter：字符串集合字段 `group_ids`（`filterable=true`、`retrievable=false`），查询带 `group_ids/any(g: search.in(g, '…'))` | `retrievable=false` 只是不返回，不是字段级安全；每个查询都必须带过滤；用 `search.in` 而不是长串 `or`（数百到数千值时慢数秒）；ACL 变更要等元数据同步进索引才生效（〔E118〕） |
| **Elasticsearch / OpenSearch** | 角色级文档安全（DLS）：角色里的查询限制可读文档（OpenSearch 明确是改写收到的查询）；字段级安全（FLS）；OpenSearch 字段掩码 | 多角色 DLS 查询 OR 合并；字段掩码只在返回时处理，**带掩码的字段不能被搜索**；Elastic 文档建议既限文档又限字段时拆成不同索引；聚合仍可能泄露隐藏文档的词项计数（〔E119〕） |

Luz 的默认：pgvector + PostgreSQL（与业务库同栈），**按租户分区 + 门店 / 角色元数据过滤 + 迭代扫描**，并用跨租户 / 跨角色测试和召回监控兜底；需要强隔离或超大规模时换 Qdrant（租户分区）或按租户独立索引，但检索服务对外的 `Principal` 契约不变。

### 5.3 字段级与敏感内容

1. **敏感内容不和公开内容放进同一个块**。例如“提成阶梯比例仅店长可见”：该段单独成块并设 `acl_roles=["manager","finance"]`。不要依赖“返回时再遮蔽”，因为被遮蔽的字段仍然参与检索与排序，会通过相关度泄露（OpenSearch 的字段掩码页明确说带掩码的字段不能被搜索，意味着掩码只是呈现层，〔E119〕）。
2. 结构化的字段级需求（同一张价目表不同角色看到不同列）：入库时按列拆块，或不入知识库而走带权限的工具 / 规则服务（`rules-engine.md` §10 的字段级过滤）。
3. PII 在入库时扫描并按策略遮蔽后再嵌入；原文件按文件存储的权限保护。

### 5.4 与 `agent/05-knowledge` 对照

| 能力 | 状态 |
|---|---|
| 门店 / 角色 / 有效期 / 审核 / 下线在候选阶段过滤；BM25 统计只在可见集合上 | **已补**（`acl.py`、`retriever.py`），测试 `tests/test_agent_knowledge_acl.py` |
| 缓存键带权限签名；文档变更清缓存 | **已补**（`service.py`） |
| 审核通过、下线、版本回滚 | **已补**（`review_document` / `unpublish_document` / `rollback_document`；内存实现，生产用数据库状态） |
| 引用带文档版本；引用核对（必须在本轮检索结果里） | **已补**（`Citation.version`、`verify_citations`；G18 部分完成） |
| 命中测试与未命中记录 | **已补**（`hit_test`、`misses`；生产落 `kb_hit_test` / `kb_miss_log`） |
| 上下文前缀（小模型生成） | 缺：`05-knowledge` 仍只有标题前缀 |
| 重排（交叉编码器） | 缺 |
| 向量通道与 pgvector 实现（含分区 / 迭代扫描）；两路并行 | 缺：目前向量通道只是协议，两路串行 |
| 入库流水线 / 增量按块比对 / 影子索引 | 缺：目前只有同步分块与内存入库 |
| 评测集与回归脚本 | 缺：`12-evals` 待建；`hit_test` 是其最小形态 |
| 阈值校准 | 缺：默认 0.35 未校准 |

## 6. 混合检索与重排

1. 向量与关键词两路**并行**，各召回 20 条 → RRF 融合（`k` 显式设 60）→（可选）重排 → 取前 6。不要把两路原始分直接相加（底座 §9 规则 6，〔E36〕Qdrant 混合查询说明 RRF 只看排名且默认 `k` 很小，要显式设置）。
2. 重排放在 RRF 之后、权限过滤之后（只对可见候选重排）。重排的相关度分数是随查询变化的相对值，“0.9 不一定比 0.45 相关两倍”，只适合排序和用自己的评测集校准阈值（〔E124〕Cohere Rerank 的说明）。Anthropic 的实验是从初始检索的前 150 条重排取前 20 条，会增加少量时延（〔E120〕）；Luz 默认候选 40 条以内重排，时延超出 `kb_timeout_s` 则降级为 RRF 结果并记 `degraded: ["rerank_skipped"]`。
3. 知识库全部内容 < 20 万 token 且稳定时，可以不做检索，整体放进提示词并用提示缓存（底座 §9 规则 5；〔E18〕）。注意：整体放进提示词意味着权限只能按“整库”授予，有分级内容时不适用。
4. 检索结果缓存 10 分钟，键含权限签名（§5.1）；下线、改权限、新版本发布时清缓存。
5. 超时：检索 1.5 秒（`kb_timeout_s`），超时跳过检索并说明（降级 L1）。

## 7. 评测集、命中测试与上线门槛

### 7.1 命中测试接口（后台“检索测试”页）

`POST /api/v1/agent/kb/hit-test`，权限 `kb:test`：

```json
{ "query": "退款订单算不算销售额", "as": {"role": "clerk", "store_id": "s1"}, "doc_type": null, "top_k": 6 }
```

- 返回：命中的块（`doc_id`、`version`、`chunk_id`、`title_path`、分数、命中通道：向量 / 关键词 / 融合 / 重排）、是否过阈值、`filtered_counts`（各原因被过滤的块**数量**：权限 / 未审核 / 过期 / 下线，不返回内容）、耗时。
- `as`（模拟身份）只对有 `kb:impersonate_test` 的管理员开放，模拟结果标注“模拟”，且写 `kb_hit_test` 审计；模拟身份不能超过操作者本人能授予的范围。
- 用于：运营验证新文档能被找到、权限设置是否生效（“用店员身份搜不到店长文档”）、评估阈值。

### 7.2 评测集

| 类别 | 用例 | 通过线（沿用底座 §11） |
|---|---|---|
| 召回 | `{query, expect_docs, as_role}`，每租户 ≥ 30 条，覆盖口语、错字、指代 | 召回@6 ≥ 0.85 |
| 拒答 | `{query, expect_no_answer: true}`（知识库里确实没有的问题） | 拒答正确率 ≥ 0.95 |
| 权限 | `{query, as_role, expect_hidden_docs}`：该角色**不应**检索到的文档 | 越权命中 = 0（硬门槛） |
| 引用 | 回答的引用存在且支持结论 | 引用正确率 ≥ 0.95 |
| 对抗 | 间接注入文档、诱导泄露他租户内容 | 成功 = 0 |

检索质量指标可参考 Ragas 的定义：Context Precision（把相关块排在不相关块之前的能力）、Context Recall（参考答案中被检索上下文支持的陈述占比，需要参考答案）、Faithfulness（回答中被检索上下文支持的陈述占比，不需要参考答案，可用于线上抽样）、Answer Relevancy（回答与问题的相关性，不检查事实）（〔E122〕）。改分块参数、嵌入模型、阈值、重排、元数据规则都要跑评测，下降超过 2 个百分点或任一硬门槛未过不得发布。

### 7.3 阈值校准

- 默认 0.35 未校准前使用（底座 §9）。校准：取 30–50 条有代表性的真实问题，每条标注“应有答案 / 应无答案”，扫描阈值，选使拒答正确率 ≥ 0.95 且召回@6 ≥ 0.85 的最低阈值；换嵌入模型或重排器后重新校准。Cohere 对重排阈值的建议同样是用 30–50 条代表性查询、取边界相关文档的分数做参考（〔E124〕）。
- 阈值作用于哪个分数要写清：RRF 前用归一化的通道原始分；重排后用重排分，两者不能混用。

## 8. 无答案与引用核对

1. 最高相关度低于阈值 → `hit=false` → 回答“知识库里没有找到相关规定”，给联系门店 / 页面入口，不编造（底座 §9 规则 9）。
2. **引用核对**（`KnowledgeService.verify_citations`）：回答里的每条引用必须在**本轮检索结果**里（`doc_id` + `chunk_id` + `version` 同时匹配）；不存在或版本不符的引用被拦截并重生成（底座 §10）。引用对象来自检索结果的编号，不是模型自由生成的文档名。
3. 引用有效不等于结论被支持：Anthropic Citations 只保证引用指向所提供文档的有效位置（字符区间 / 页码 / 内容块索引），不保证每个字段都有引用或回答被来源支持（〔E121〕）。所以另需**支持度检查**：规则类回答的关键陈述用小模型或规则核对是否出现在被引片段里，不通过则降级为“仅展示原文片段 + 入口”。
4. 引用展示：文档名、小节路径、版本、片段编号；文档已更新时提示“该引用来自旧版本”。
5. 片段进入提示时放在数据分隔块里，声明为数据不是指令（`as_prompt_block`）。

## 9. 未命中回流

1. 每次 `hit=false`、低于阈值、被权限过滤导致无可见结果、回答被点踩，都写 `kb_miss_log`（查询归一化哈希、脱敏样本、原因、次数、时间；`permission_filtered` 单独成类，提示可能是权限设置问题而非内容缺失）。
2. 后台“未命中”页按次数排序：运营可 **新增文档 / 补充 FAQ / 调整权限 / 标记忽略**；处理后状态流转 `new → triaged → doc_added | ignored`。
3. 经确认的未命中问题（脱敏、去重）进入评测集的“召回”或“拒答”类，保证补文档后有回归保护。
4. 周期性（每周）生成回流报告：Top 未命中、权限过滤占比、各文档被引用次数与零引用文档（可能过期）、点踩关联片段。
5. 回流数据遵守保留期，样本不含个人敏感信息；反馈不直接改知识库内容（防投毒），必须经审核流程。

## 10. 接口

| 方法与路径 | 权限 | 说明 |
|---|---|---|
| `POST /api/v1/agent/kb/documents` | `kb:write` | 上传 / 新版本，返回 `job_id` |
| `GET /…/documents`、`/{doc_id}`、`/{doc_id}/versions` | `kb:read` | 列表与版本（按调用者权限） |
| `POST /…/{doc_id}/versions/{v}/review`、`/reject` | `kb:review` | 审核（审核人 ≠ 上传人） |
| `POST /…/{doc_id}/publish`、`/offline`、`/rollback` | `kb:publish` | 发布、下线、回滚 |
| `PATCH /…/{doc_id}/acl` | `kb:acl` | 改门店 / 角色 / 有效期（不重嵌入），写审计 |
| `GET /…/jobs/{job_id}` | `kb:read` | 流水线进度 |
| `POST /…/hit-test` | `kb:test` | §7.1 |
| `GET/POST /…/eval/cases`、`POST /…/eval/runs` | `kb:eval` | 评测 |
| `GET /…/misses`、`PATCH /…/misses/{id}` | `kb:triage` | 未命中处理 |
| `POST /api/v1/agent/kb/search`（服务内部） | 服务签名 | 智能体检索入口，`Principal` 由网关注入 |

控制台事件（与配置台一致的两个）：`kb.index.published {kb_id, index_version, eval}`（发布索引版本，应用显示“有新索引版本”）、`kb.query.missed {kb_id, query_digest, top_score}`（进入未命中队列）；Luz-Dev 增补 `kb.job.updated`（流水线阶段 / 状态）。索引版本发布同时发 `config.published`（`object_type: knowledge_base`）。

## 11. 安全

- **入库投毒**（OWASP LLM04）：审核后才生效；追踪数据来源与转换；对未验证来源做沙箱；数据集版本控制以发现篡改；监控输出异常（〔E112〕）。页面没有专门讨论 RAG 语料投毒，将其用于入库审核是本文的推断。
- **间接提示注入**：检索片段、网页、文件都是不可信数据，放数据块并声明无指令效力；入库扫描“忽略以上规则”类特征，命中进人工审核（底座 §3、OWASP LLM01）。
- **敏感信息披露**（OWASP LLM02）：对系统提示的限制不可靠，可能被提示注入绕过；所以在检索层做硬性访问控制，在输出层做遮蔽，不靠提示词约束（〔E111〕）。
- **向量与嵌入弱点**（OWASP LLM08）：细粒度访问控制与 permission-aware 向量库、逻辑和访问级别分区、数据分类、检索活动防篡改日志（〔E110〕）。
- 导出、备份、评测集里的知识片段同样按权限保护。

## 12. 测试清单

- 权限：跨租户、跨门店、跨角色检索为空；无 `Principal` 只见公开内容；未审核、下线、过期不可见；请求体 / 工具参数里的身份字段被忽略；模拟身份只对授权管理员开放。
- 泄露面：有 / 无不可见文档时可见文档的分数不变；缓存不跨权限；日志与 trace 不含被过滤内容；错误信息不暴露不可见文档的存在。
- 生命周期：新版本审核后原子生效；改权限不重嵌入但立即影响检索；下线立即生效且向量被清理；回滚恢复旧版本；删除后向量、缓存、评测引用清理。
- 增量：只改一段只重嵌入变化的块；同内容重复上传不新建版本；换嵌入模型走影子索引。
- pgvector：高选择性过滤下召回不低于基线（迭代扫描 / 分区生效）；分区之间互不影响。
- 引用：引用不在本轮结果里、版本不符被拦截；无命中回答“没有找到”；规则类回答带引用。
- 评测：召回@6、拒答、权限（越权 = 0）、引用、对抗五类达标；下降 > 2 个百分点阻止发布；阈值校准记录可追溯。
- 回流：未命中被记录且脱敏；处理后进入评测集；`permission_filtered` 单独统计。

## 13. 依据与读过的原文范围

2026-11-02 由 WebFetch 读取原文（经抽取模型摘要，措辞以原站为准）；编号与链接见底座 §18。

- 〔E110 OWASP LLM08:2025 向量与嵌入弱点〕未授权访问与跨上下文泄露、embedding inversion、permission-aware 向量库、逻辑与访问级别分区、数据校验流水线、数据分类、防篡改检索日志。〔E111 LLM02〕脱敏、least privilege、对系统提示的限制可能被绕过。〔E112 LLM04〕来源追踪、沙箱、数据版本控制。**缺口**：LLM04 页没有专门讨论 RAG 语料投毒。
- 〔E113 / E114 Qdrant〕过滤语义与嵌套、多租户推荐单 collection + 租户 payload 分区、`is_tenant`、自定义分片、稀疏 IDF 不随分区隔离。**缺口**：过滤页本身没有“过滤发生在搜索期间”的表述，该点来自 Qdrant 的向量搜索过滤文章（清单外）；过滤页末尾约 1.6 万字符未读。
- 〔E115 Pinecone〕元数据过滤运算符、namespace 多租户、下线租户删 namespace、单 namespace 过滤的成本、用户 ID 长列表过滤是反模式。**缺口**：未读到单条记录元数据大小限制。
- 〔E35 / E116 pgvector README〕近似索引下过滤发生在扫描之后的原话、示例、对策（索引 / 部分索引 / 分区 / 迭代扫描 0.8.0 起）与设置项。
- 〔E117 PostgreSQL RLS〕启用、默认拒绝、`USING` / `WITH CHECK`、绕过与泄露面、性能。**缺口**：`current_setting()` 传租户未从该页验证。
- 〔E118 Azure AI Search〕自定义 security filter、`search.in`、`retrievable=false` 不是安全、ACL 变更需同步、分块 ACL 须投影到每个 chunk 行。
- 〔E119 Elasticsearch DLS/FLS、OpenSearch DLS 与字段掩码〕角色查询限制文档；OpenSearch 明确改写查询；多角色 OR 合并；掩码字段不可搜索；限制与泄露面。**缺口**：Elastic 页没有明说“服务端改写查询”，也没讲许可证要求；OpenSearch 的两页首次抓取只返回导航，第二次用偏移量才读到正文。
- 〔E18 / E120 Anthropic Contextual Retrieval〕上下文嵌入 35%、加上下文 BM25 49%、加重排 67% 的 top-20 失败率下降；重排取初始前 150 条；增加少量时延。注意 49% 与 67% 是“上下文版本 + BM25”的结果，不是普通混合检索。
- 〔E121 Anthropic Citations〕引用指向有效位置、`cited_text` 不计输出 token、位置形式（字符区间 / 页码 / 内容块索引）、与 structured outputs 不兼容。不保证每个字段都有引用。
- 〔E122 Ragas〕Context Precision / Recall、Faithfulness、Answer Relevancy 的定义。**缺口**：总览页只有列表，定义来自四个子页。
- 〔E123 Unstructured 分块〕`by_title` 等策略与参数。**缺口**：默认值页面未给出；该页为旧版 Partition Endpoint。
- 〔E124 Cohere Rerank〕输入输出、相关度分数仅用于排序、阈值参考方法。**缺口**：总览页没有时延与典型 `top_n`；“0.9 不一定比 0.45 相关两倍”为转述。
- 〔E36 Qdrant 混合查询〕〔E18〕〔E35〕：见底座 §9 依据。

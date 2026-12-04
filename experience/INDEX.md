# Luz Dev Experience Index

按主题、标签和状态检索经验。候选经验不能作为默认工程规则。

## Verified Playbooks

| ID | Playbook | 来源经验 | 状态 |
|---|---|---|---|
| PB-0001 | [Plan-first Luz task delivery](playbooks/PB-0001-plan-first-delivery.md) | EXP-0001 | verified |
| PB-0002 | [Maintain editable function catalog](playbooks/PB-0002-function-catalog-maintenance.md) | EXP-0002 | verified |
| PB-0003 | [业务闭环结果页实施](playbooks/PB-0003-outcome-result-pages.md) | EXP-0003 | verified |


<!-- EXPERIENCE_ROWS_START -->
| ID | 主题 | 任务类型 | 状态 | 标签 | 证据数 | 更新时间 |
|---|---|---|---|---|---|---|
| EXP-0001 | [Luz Dev 技术方案门禁与经验闭环](records/EXP-0001-Luz-Dev-技术方案门禁与经验闭环.md) | implementation | verified | experience, luz-dev, technical-plan | 5 | 2026-10-26T11:49:31+08:00 |
| EXP-0002 | [功能逻辑目录与可视化编辑模板](records/EXP-0002-功能逻辑目录与可视化编辑模板.md) | implementation | verified | function-catalog, luz-design, offline-html, reusable-logic | 5 | 2026-10-26T12:10:56+08:00 |
| EXP-0003 | [业务闭环结果页与恢复路径](records/EXP-0003-业务闭环结果页与恢复路径.md) | implementation | verified | async-job, form, luz-design, payment, recovery, result-flow | 7 | 2026-10-26T13:06:19+08:00 |
| EXP-0005 | [方案数据化与审批哈希门禁](records/EXP-0005-方案数据化与审批哈希门禁.md) | implementation | candidate | approval-gate, luz-design, technical-plan | 2 | 2026-10-26T15:58:55+08:00 |
| EXP-0006 | [Luz-Crawl 调研节流与官方原文直读](records/EXP-0006-Luz-Crawl-调研节流与官方原文直读.md) | implementation | candidate | luz-crawl, research, wechat-pay | 2 | 2026-10-26T15:58:55+08:00 |
| EXP-0007 | [微信支付 APIv3 回调验签、签名探测与解密](records/EXP-0007-微信支付-APIv3-回调验签、签名探测与解密.md) | implementation | candidate | callback, payment, security, wechat-pay | 2 | 2026-10-26T15:58:56+08:00 |
| EXP-0008 | [业务逻辑模式库与可复用参考实现](records/EXP-0008-业务逻辑模式库与可复用参考实现.md) | implementation | candidate | after-sales, concurrency, inventory, order, patterns | 2 | 2026-10-26T16:28:07+08:00 |
| EXP-0009 | [全系统调研：系统原型、分批轮转与冷却重试](records/EXP-0009-全系统调研：系统原型、分批轮转与冷却重试.md) | implementation | candidate | archetype, luz-crawl, research | 1 | 2026-10-26T16:28:07+08:00 |
| EXP-0010 | [调研知识库：来源、事实、检索记录与复核周期](records/EXP-0010-调研知识库：来源、事实、检索记录与复核周期.md) | implementation | candidate | knowledge, luz-crawl, research | 2 | 2026-10-26T16:52:19+08:00 |
| EXP-0011 | [接入 Luz Design：按哈希核验批准并检查前端覆盖](records/EXP-0011-接入-Luz-Design：按哈希核验批准并检查前端覆盖.md) | implementation | candidate | frontend, integration, luz-design | 1 | 2026-10-26T16:52:19+08:00 |
| EXP-0012 | [项目文件夹输出与基础 + 定制功能清单](records/EXP-0012-项目文件夹输出与基础-+-定制功能清单.md) | implementation | candidate | features, output-layout, technical-plan | 1 | 2026-10-26T16:52:19+08:00 |
| EXP-0013 | [按 Luz Design 输出规范生成阅读页，并由其检查脚本把关](records/EXP-0013-按-Luz-Design-输出规范生成阅读页，并由其检查脚本把关.md) | implementation | candidate | luz-design, output-rules, technical-plan | 2 | 2026-10-26T17:09:53+08:00 |
<!-- EXPERIENCE_ROWS_END -->

## 偏好、教训与有效信息

由 `record_experience.py note` 按 key 写入：同一 key 再写会替换原条目，不追加。

<!-- NOTES_START -->
| 类型 | key | 内容 | 使用次数 | 最近确认 |
|---|---|---|---|---|
| 偏好 | admin-version-info | 后台显示版本信息：侧栏底部写前后端版本，点开看上线日期、运行环境与更新说明；测试环境顶栏加标识；发现新版本提示刷新但不丢草稿；版本元素类名带 version，检查器按产品内容处理 | 1 | 2026-10-29 |
| 偏好 | agent-model-decides-program-runs | 智能体开发：模型只做决策，程序控制运行；死循环最简单直接限制执行轮次，超过直接报错；工具分级：单一结果工具执行后不再传它的工具定义、权限禁止再调，多种结果工具写清边界；工具参数错误不只回错误信息，要回当前参数、错误原因和怎么改 | 1 | 2026-10-29 |
| 偏好 | agent-must-use-sse | 智能体必须用 SSE 推送回复、阶段与步骤进度、各段耗时、排队位置、审批请求和错误，不轮询、不整段返回；必须有排队等待（并发上限、排队位置与预计时间、队列满 429 加 Retry-After）、防重复提交（client_message_id 幂等）和防失败（只对瞬时错误退避重试、熔断降级、断线续传、断点续跑、保留部分结果、可取消、运行上限），只认终止事件为结束 | 1 | 2026-10-29 |
| 偏好 | atlas-answer-correctness-before-latency | Atlas 问答故障整治优先验证答案正确、工具使用和必要澄清，按同一批真实问法核对网页与小智，之后再比较耗时。 | 1 | 2026-11-24 |
| 偏好 | atlas-demokit-direct-release | Atlas 最终构建按用户授权直接交付到现有 DemoKit 入口，候选预发、回滚准备和线上资源回读随每次交付完成。 | 2 | 2026-11-22 |
| 偏好 | atlas-direct-answer-separate-sources | Agent Atlas 回答正文、复制与小智播报直接给结论；原文依据和可点击来源单独放在中栏。保留简洁、严谨、幽默风格与后台记忆权限和来源核验。 | 2 | 2026-11-27 |
| 偏好 | atlas-kb-auto-route-source-content | Agent Atlas 的 RAG 项目自动解析由内容决定去向。表格和字段记录入数据库，正文和识别文字入向量库，混合原件生成两份同源文档，跨库用原件重新解析。 | 1 | 2026-11-25 |
| 偏好 | atlas-kb-local-review-first | Atlas 知识库优先本地 SQLite 和向量检索，按工作包隔离并先人工审核发布。对话模型可独立配置。 | 2 | 2026-11-27 |
| 偏好 | atlas-order-concise-replies | Agent Atlas点餐回复每次只用一句话，不显示订单编号，保留必要报价信息并简短跟进下一步。 | 1 | 2026-11-26 |
| 偏好 | base-then-custom-features | 方案页在结论之后先列这类系统的基础功能（逐项标注包含或不适用），再列本项目的定制功能，然后才是调研、设计和架构。 | 1 | 2026-10-28 |
| 偏好 | business-settings-in-admin | 商户日常调整的经营规则（退款手续费、储值扣减顺序、退券策略、补卡费、起送价、配送费）放后台“经营设置”：业务模块用 luzback.business 登记类型、范围、默认、能否按门店、风险；值存 business_settings；高风险键改前重新验证并写原因与审计；业务读到的值写进单据。运行参数才放配置文件 | 1 | 2026-10-30 |
| 偏好 | dealer-real-environment-only | D:\Codes\RPA：用户要求一切按照真实环境测试，不使用模拟环境；以真实账号、真实帖子评论和实际模型服务验证，隔离测试或延迟基准不得作为真实验收和提速依据。 | 1 | 2026-12-03 |
| 偏好 | demokit-ports-single-source-server-loopback | 同一族服务的端口要固定、统一并预留连续端口段：只在 config.toml 的端口表手写一次，Nginx 上游命名块与 Compose 变量由它生成，location 与内部转发只引用上游名；端口登记表写明服务、协议、绑定地址、健康检查、负责方与 ss -lnt 校验；所有端口都在服务器的 127.0.0.1（仅服务器内部可达），开发机端口单独登记；文字里不用“本机”一词。 | 1 | 2026-11-09 |
| 偏好 | docs-concise | 项目使用说明只保留功能、作用和操作方法；作者、来源和重复背景留在许可或过程记录中。 | 1 | 2026-10-31 |
| 偏好 | frontend-copy-from-backend | 小程序与 App 的文字提示和展示配置尽量由后端下发：每处文字一个文案键，后端存当前文案，安装包只带默认兜底；后台“文案与展示”页按页面实时维护、保存即生效；有些项存后端但不在后台展示（admin_visible 为否），开发经种子维护；实现在 23-app-settings（content.json、MP-006、ADMIN-005） | 1 | 2026-10-29 |
| 偏好 | one-task-one-folder | 一个需求只建一个会话目录（Skill输出/Luz-Dev/NNN-主题/，三位序号；根目录只有方案页 NNN-主题.html 和存放源文件与过程文件的 raw/）；后续修改用 revise 修订同一方案，只告诉用户一个要打开的 HTML。 | 3 | 2026-11-11 |
| 偏好 | photo-upload-no-size-limit | 照片与相册原图上传不限大小、不提示过大，前端不压缩：服务端处理成功后生成高质量原档与清晰度优先的副本（先缩尺寸、后降质量、去元数据），再删除原始上传；有对象存储时预签名直传、服务端异步处理，没有对象存储时上传入口单独放宽到防滥用上限；能换文件的合同与文档才限制大小并在选择前写明；上传参数由服务端下发 | 3 | 2026-10-29 |
| 偏好 | plain-steps-no-timeline | 给小白看的实施简报：用生活里的话解释术语，只写具体执行步骤（谁做、做什么、做到什么算完），不要时间安排；风险和费用留短。 | 1 | 2026-11-05 |
| 偏好 | plan-approved-before-build | 任何代码、数据、配置或部署改动之前，技术方案必须得到用户明确批准；批准绑定方案内容哈希，内容变化后要重新提交、重新批准。 | 1 | 2026-10-28 |
| 偏好 | preserve-live-store-data | 已有系统增加门店时只增加授权表和新店记录，不迁移、复制或重算原门店资产与设备绑定；发布前后用摘要核对。 | 3 | 2026-11-11 |
| 偏好 | process-info-off-page | 页面只放内容；来源与调研统计、审批状态与哈希、修订记录、时间戳、文件路径留在 raw/plan.json 和对话里，待决问题在对话里直接问用户。 | 1 | 2026-10-28 |
| 偏好 | project-local-connection-knowledge | 用户要求保存连接配置和操作经验时，将可复用配置模板、启动与状态检查入口、经验记录保存在当前项目；凭据和原始设备存储数据仅放忽略文件。 | 1 | 2026-11-05 |
| 偏好 | purchase-rules | 购买规则跟着商品或活动走、后台维护：起售、单笔上限、周期件数与次数限购、共享键、门店范围、手机号维度、新客专享、退款退回、超出部分按原价（over_limit=regular_price 拆成活动价行与原价行，原价行不计名额）；订单模块同事务条件自增计数（order_purchase_quotas）（patterns/purchase-rules.md，ORDER-011/012、MKT-006） | 2 | 2026-10-30 |
| 偏好 | reading-page-check-document | 方案页、规范页和知识库页按 Luz Design 阅读页规则生成：标题在首行、无应用外壳、文字层级取 md-type 块（桌面正文 18、手机 16，一到六级标题），并通过 Luz Design 的 check_document.py，有 ERROR 不能提交 | 2 | 2026-11-04 |
| 偏好 | real-backend-data-only | 生产页面只显示真实后端数据；原型里的模拟数据、DEMO 数据和 mock 引用必须全部换成接口数据。 | 1 | 2026-10-28 |
| 偏好 | remote-config-hot-update | 运行参数（上传上限、超时、轮询间隔、限流、功能开关、最低可用版本、智能体上限、日志级别）写在代码仓库的配置文件（config/runtime/*.toml）里由服务端热加载，不在后台展示、不做配置中心页面；改文件走评审，回滚是还原提交；经营内容（营业时间、起送价、公告）仍在后台 | 2 | 2026-10-29 |
| 偏好 | rpa-online-key-code-local | RPA 的集中管理只管理 API 配置，客户端保留手动 URL、模型和 Key，并支持在线兑换加密配置码；先本地部署，后台可更新和停用配置码。 | 1 | 2026-12-01 |
| 偏好 | rpa-original-comment-order-and-same-style | RPA 工作台按原评论的发表时间列出意向，语气试写和自动生成共用同一套场景与自有回复范例选择规则。 | 1 | 2026-11-30 |
| 偏好 | unified-config-log-lifecycle | 所有系统、Nginx、组件与工具的可调参数统一在 config 入口维护；日志自动清理的周期、期限、目录、限额与告警也要可配置，跨消费者共享值不能重复维护。 | 1 | 2026-11-06 |
| 偏好 | voice-model-api-only | 语音模型选型中，用户明确指定直接调用 API 时，应优先评估托管服务，不继续推荐下载权重、本机 GPU 推理或自行搭建模型服务。 | 1 | 2026-11-05 |
| 教训 | 002gym-douyin-confirm-and-issue | 002Gym 抖音确认时先占凭证，再调用平台核销；确认回执落账后才按现有周期起止及次卡规则发卡，保持原结算路径与零支付。 | 1 | 2026-11-26 |
| 教训 | 010erp-admin-config-real-business-entry | 010ERP 管理后台的配置生效必须从原报销提交入口核验，用同条件的新旧单据分别回读审批版本、实际办理人和业务回执。 | 1 | 2026-12-04 |
| 教训 | 010erp-agent-event-receipt-memory | 010ERP 智能体接入先核对原业务入口与主体账套，任务状态保留源单和版本，经验只从可核验的人工纠正或已回读的业务结果进入候选。 | 1 | 2026-12-04 |
| 教训 | 010erp-finance-demo-password-provision | 010ERP 的演示登录在显式合成账套中配置，校验应用环境及账套授权，凭据经标准输入和现有散列服务处理。 | 1 | 2026-11-24 |
| 教训 | 010erp-finance-stage-design-contract | 010ERP 开发说明以真实路由、锁定依赖和领域事务为准，按功能号追踪界面、API 与验收。外部接收需读取目标回执，并保持可回查的业务来源。 | 1 | 2026-12-03 |
| 教训 | 010erp-finance-upload-lifespan | 010ERP 的财务平台与旧应用可同时挂载时，统一平台持有独立上传实例，旧入口上传资源按活动运行实例计数关闭。 | 1 | 2026-11-24 |
| 教训 | admin-short-password-risk-acceptance-pattern | 用户明确选择给管理员账号放宽密码长度时，不改销售账号规则：管理员账号放独立表，只能经服务器命令行创建（HTTP 不提供，防提权），默认仍按 15 位、必须显式开关才允许短密码并在表里记策略例外与审计；风险与补偿控制（失败锁定、来源限速、通用提示、同耗时比对、访问码备用）写进方案的风险接受记录，并建议尽快改长；测试一律随机生成临时密码，真实密码不进任何文件 | 1 | 2026-11-10 |
| 教训 | agent-atlas-active-run-budget | Agent Atlas 将五层预算的最小值和限制来源写入运行快照，活动计时跨主动等待续接，模型请求前预留预算，超限事件和终态同事务写入。 | 1 | 2026-11-22 |
| 教训 | agent-atlas-deepagents-compatibility | Agent Atlas 以目标发行锁安装 Deep Agents，工作区组件只接收经过鉴权的有界内容，归一化坐标映射回原文。依赖变更同时复核发布清单、旧运行与实际业务回执。 | 3 | 2026-11-23 |
| 教训 | agent-atlas-interaction-frame-and-upload-trace | Agent Atlas 测试菜单跳动时，先让已加载的目录请求变慢并逐帧记录停靠位置。大文件经过代理和鉴权时用同一请求的状态与字节数定位，复现后只修复影响到的路由。 | 1 | 2026-11-23 |
| 教训 | agent-atlas-mcp-close-deadlines | Atlas 有状态 MCP HTTP 的操作时限应在 SDK 会话退出前结束，关闭发送单独限时并屏蔽已取消的 SDK 任务组。复核客户端原状态与服务端一次实际关闭。 | 2 | 2026-11-23 |
| 教训 | agent-atlas-readonly-memory-replay | Agent Atlas 验收只读记忆时应同时观察记忆召回、冻结工具准入与 SQLite 变更；终态事件回放的删除状态查询单独计数。 | 1 | 2026-11-23 |
| 教训 | agent-atlas-request-local-history | Atlas 接入摘要组件时，只传当前允许的可追溯原始用户行，临时归档和 SDK 更新仅在单请求存在，投影与来源额度和出处同行处理。 | 1 | 2026-11-23 |
| 教训 | agent-atlas-subagent-component-fit | Atlas 评估上游委派前先实查默认工具、实际字段、父状态回写和并发。确认已有业务账本能注入服务端上下文并按原子任务继续。 | 1 | 2026-11-23 |
| 教训 | agent-evaluation-answer-and-fallback | 问数验收同时核对工具规格、独立复算和最终文字；每个隔离运行正确收尾，模型复核失败时从已验证的数值与范围生成备用摘要。 | 1 | 2026-11-18 |
| 教训 | agent-optional-modules-local-audit | 可选服务的初始化、对外状态、工具暴露和执行边界共用能力状态。关闭外部追踪时核对 API、网关和执行器，并以受控接收端和同一运行事件回读同时验证。 | 1 | 2026-11-22 |
| 教训 | agent-ordered-tool-receipts-and-admission | 将明确有序的工具步骤绑定到运行，使用稳定操作和实际回执约束完成。共享执行许可在账本开始和扣额之前取得，失效与超时都释放。外部写入效果未知时保留原标识并等待核对。 | 1 | 2026-11-23 |
| 教训 | agent-protocol-doc-version-and-stage-evidence | 官方智能体文档只支持其实际协议和版本：独立阶段保留各自采集记录与正文范围；取消是协作式，关闭连接、唯一终态和迟到结果拒绝由宿主落实；当前文档的新API与兼容网关能力必须在本机版本和授权运行环境验证。 | 1 | 2026-11-13 |
| 教训 | agent-reuse-contract-boundary | 复用第三方异步工具时，把严格输入、权限、取消、输出上限、账本与恢复版本留在宿主；处理器执行后的任何写入异常均保守记为结果未知。 | 2 | 2026-11-10 |
| 教训 | agent-run-config-freeze-live-revoke | 智能体按初始能力快照运行，读取和执行前用当前权限收窄。记忆关闭需要同时停止召回、注入、自动提炼和工具，实际发生的读取才记录召回事件。 | 1 | 2026-11-22 |
| 教训 | agent-supplement-idempotency | 执行中的补充消息复用同一 Job，request_id 幂等且只扣一次额度，重规划保留来源和证据。 | 2 | 2026-10-30 |
| 教训 | agent-template-revision-portability | Agent 模板历史按权限读取明确修订，运行使用自身快照。导出按便携字段过滤历史记录，导入前按目标工作区重新授权与绑定。 | 1 | 2026-11-22 |
| 教训 | agent-waiting-checkpoint-recovery | 应用先保存等待输入时，停机保留持久等待和恢复数据。测试在图检查点落盘前停止，重启核对补充输入和恢复事件各一次。 | 2 | 2026-11-23 |
| 教训 | aggregate-status-preserves-missing-source | 经营聚合同时传递数值、来源状态、期间和项目覆盖；缺源、成功零行、全NULL与完整真实零分别处理，部分已知金额可以显示但标明覆盖。前后期比较先核对项目集合、权限、口径和单位。成功零行SQL仍从cursor.description保留列元数据。 | 1 | 2026-11-10 |
| 教训 | answer-finalizers-share-scope-contract | 多个智能体收尾入口须共用当前范围证据，在模型返回后重新核对范围；总数按完整数值和精确小数匹配，校验改变时升级完整回答缓存合同。 | 1 | 2026-11-11 |
| 教训 | approved-scope-review-ledger | 完整范围审阅应逐项覆盖最新批准的需求与全部选定补充，分别记录页面和后端的可执行行为、验证证据及目标部署事实；不能用局部 smoke 或旧交付报告缩窄范围。 | 1 | 2026-11-12 |
| 教训 | async-auth-commit-revalidation | 异步口令校验或哈希完成后，提交必须再次核对当前凭据版本、账号启用状态和会话有效性；账号与凭据创建应在同一短事务内提交，不能把异步等待跨在数据库事务里。 | 1 | 2026-11-14 |
| 教训 | atlas-answer-switch-frame-regression | Agent Atlas 回答切换回归用不同标题的合成结果，逐帧检查流式表格、活动数据栏和历史回答，并在测试对照中主动露出副本核对探针能判重。 | 1 | 2026-11-22 |
| 教训 | atlas-approval-expiry-and-reconciliation | Agent Atlas 的过期与审批决定共用运行锁。外部响应丢失时保留原调用，人工核对另记证据。工作区资料入库绑定已选文件修订和目标库，以同一事务保存目录操作和回执。 | 1 | 2026-11-23 |
| 教训 | atlas-approval-send-boundary | Agent Atlas 在实际发送前重验当前授权、范围、参数、版本和有效期。事务证实未写入时按确定失败处理。已发送但无法确认结果时保留原操作标识并暂停。 | 1 | 2026-11-23 |
| 教训 | atlas-atomic-file-operation-receipt | Agent Atlas 生成文件用同一数据库事务提交元数据、产物事件和操作回执。上层工具结果未落库时，替换 worker 按原操作编号复用回执。 | 1 | 2026-11-23 |
| 教训 | atlas-bounded-answer-repair | Agent Atlas 的连续问答可能把历史细节带入当前未采用的证据。拒答前可在同一运行预算内重写一次并重新核验，保留权限修订检查；验证应覆盖真实连续会话，而不只验证新会话。 | 1 | 2026-11-26 |
| 教训 | atlas-business-memory-evidence | Agent Atlas 的菜单问答应向意图提供有权限的相关记忆，金额推导进入工具规划；用户预算、已核验算式和本轮时钟回执分别参与证据核对。普通问答直接表达业务事实，来源问题保留真实说明。 | 1 | 2026-11-26 |
| 教训 | atlas-cancel-late-receipt-and-send-phase | Agent Atlas 取消时以已验证回执和实际发送边界定状态。取消请求中断也应释放线程，已确认结果晚到沿原操作入账，MCP 发送前预算耗尽按预算结算。 | 1 | 2026-11-23 |
| 教训 | atlas-celery-publish-bounded | Agent Atlas 的数据库发件箱负责恢复派发。Celery 5.7 的 retry=False 依旧可能重试 Kombu 的初次连接，需同时设定 Redis 读写超时和 broker_transport_options.max_retries=0。 | 1 | 2026-11-22 |
| 教训 | atlas-chat-document-turn-scope | Atlas 的对话附件随本轮消息独立解析，运行只公开文件名和大小，运行配置保留实际选中模型。 | 1 | 2026-11-22 |
| 教训 | atlas-check-memory-numeric-evidence | Agent Atlas 的记忆候选在落库前核对用户原句的数值、正负号及单位，同一轮重复候选只发一次通知。 | 2 | 2026-11-21 |
| 教训 | atlas-cited-page-attribution | Atlas 校验 PDF 答复时，从当前引用的结构化 page 核对明确的页码归属，保留金额、年龄和时限的独立取证。 | 1 | 2026-11-30 |
| 教训 | atlas-context-occupancy-from-wire | Agent Atlas 从适配器最终输入得到各来源占用，事件只保存数字及分类。重试拥有独立调用跨度，供应商实际用量独立回报。 | 1 | 2026-11-23 |
| 教训 | atlas-context-quotas-replay | Agent Atlas 按实际模型请求核算知识和记忆配额，计入派生历史。终态回放裁剪诊断字段并保留事件游标，维护清理在事务内复核目标与计划摘要。 | 1 | 2026-11-23 |
| 教训 | atlas-current-run-image-storage | Agent Atlas 对话图片先校验实际格式和尺寸，重新编码后使用工作区、工作包与运行隔离键。仅给已选图片模型的本轮回答发送，SQLite 离线迁移核对实际对象摘要。 | 1 | 2026-11-23 |
| 教训 | atlas-dealradar-mcp-job-receipts | Agent Atlas 接入 DealRadar 获客时，源服务按账号和稳定请求编号幂等受理，按原任务阶段事件与来源凭证回读。Atlas MCP 客户端使用有界标量合同，编号字符规则由源服务校验。 | 1 | 2026-11-23 |
| 教训 | atlas-demo-memory-intent-context | Agent Atlas 的门店演示数据需同步保存到账号记忆与经营工具，普通问法的意图识别先读取已授权的相关记忆，并核验快照日期、套餐金额和实际回答。 | 1 | 2026-11-26 |
| 教训 | atlas-desk-structured-summary-isolated | Agent Atlas 前台登记用真实模型提炼可办理的内容和限制，服务端校验本轮原文、数字与数量单位，再写入摘要。重复轮次直接读取已有工单，房号未定前先询问。 | 1 | 2026-11-24 |
| 教训 | atlas-direct-memory-opt-out-before-context | Agent Atlas 明确的本轮记忆关闭请求在运行配置冻结前处理，模型的历史投影沿用同一收窄范围。冻结启用记忆的旧检查点需另起运行，知识库权限独立核对。 | 1 | 2026-11-23 |
| 教训 | atlas-durable-rule-source-sentence | Agent Atlas 自动提炼长期记忆时，用直接关联的原文分句核对默认动作和例外，按分句范围剔除一次性事项，独立规则各自保存。 | 2 | 2026-11-22 |
| 教训 | atlas-echoear-qwen-vad | Agent Atlas 的 EchoEar 由云端 Qwen Realtime 判定句尾并提交。设备提前停止只补一段静音。原厂自动模式在当前轮提交后发一次 TTS 准备信号让设备退出聆听，随后再下发真实音频，空转写、取消和失败及时释放。Atlas 继续处理资料及记忆。 | 2 | 2026-11-24 |
| 教训 | atlas-file-dedup-scope | Agent Atlas 分别验证请求键幂等和同库原件去重。复用作业时持久化新键与请求指纹，并用跨库同文件、重启和分段上传核对独立授权及文档作业向量计数。 | 1 | 2026-11-23 |
| 教训 | atlas-front-desk-origin-room-reply | Agent Atlas 小智客房工单以明确语音房号优先，缺房号时读取设备绑定；无绑定或房号不确定时在语音端补问。前台用工单原语音轮次展示回复，按设备与租约回执重试。 | 1 | 2026-11-24 |
| 教训 | atlas-frontend-lock-security-reresolve | Atlas 前端升级后以新目录 npm ci 重新校验依赖链，定点覆盖旧间接依赖时确认锁树和安装树均已消除重复版本。逐字节比较双入口制品再选回归范围。 | 1 | 2026-12-03 |
| 教训 | atlas-knowledge-catalog-outbox-gaps | Agent Atlas 的知识目录和 PostgreSQL 待派发记录分属两个数据库。使用已提交的目录任务 ID 和代次恢复派发间隙，以数据库会话锁保护运行中的索引任务，并在目录完成后重复对账。 | 1 | 2026-11-23 |
| 教训 | atlas-knowledge-reply-style-and-focus | Atlas 第二家园按账号工作区保存简洁、严谨、幽默，当前明确风格只覆盖本轮。知识答复结合相关且有效的个人记忆，政策结论核对当轮原文。首步长答在预算内精简一次并重新核验，模型失败或预算不足沿用原有校验路径。模板导出导入保留风格。 | 2 | 2026-11-27 |
| 教训 | atlas-knowledge-title-revision | Agent Atlas 的文档改名共用元数据版本，同事务更新显示标题及已有关键词索引，并用原件字节与片段引用核对。 | 1 | 2026-11-24 |
| 教训 | atlas-latency-diagnosis-scoped-spans | Atlas 回答延迟按同一上线版本的模型跨度与首次正文事件拆分；合并意图和规划、裁剪阶段上下文优先于缩减记忆能力，计算仍保持模型独立结果与工具同式比对，兼容网关的思考开关须逐阶段实测。 Agent Atlas 简单计算按本次用户要求先显示标记草稿，再核验替换；预览不是最终助手消息，取消、终态和来源变化必须清除，语音使用最终答案。 | 2 | 2026-11-26 |
| 教训 | atlas-layout-pdf-page-and-faq | Agent Atlas 的原生 PDF 按实际几何恢复分栏与比较表，图片文字带原页，FAQ 保留原表及每条题答的源行。 | 1 | 2026-11-24 |
| 教训 | atlas-lazy-skill-version-live-revocation | Agent Atlas 的 Skill 发布绑定审核摘要与版本，运行按需读取冻结版本，并在发送模型请求和提交派生答复时复核撤销。 | 1 | 2026-11-23 |
| 教训 | atlas-mcp-typed-schema-revocation | Agent Atlas 管理目录用规范序列化比较 MCP 工具契约。JSON Schema 的布尔常量与数字常量变化均撤销旧授权。远程发现完成后再用目录修订确认写入，旧刷新结果不会覆盖管理员改动。 | 1 | 2026-11-23 |
| 教训 | atlas-memory-literal-boundary-owner-review | Agent Atlas 对可识别的比较条件保留数值、操作符及单位，在无法验证规则等价与修订关系时保留待确认候选，并由本人选择原记录及版本。 | 1 | 2026-11-22 |
| 教训 | atlas-memory-off-event-store | Agent Atlas 事件回放按本轮冻结记忆设置处理。停用时保留归档标识并遮蔽正文，启用和旧运行仅核对游标窗口引用的记忆，保留实际删除记录。 | 1 | 2026-11-23 |
| 教训 | atlas-memory-regional-threshold-compare | Agent Atlas 可逐条读出的独立地区金额审批，先核对地区、单据、币种、比较条件和责任岗位，再决定是否需要模型。 | 1 | 2026-11-22 |
| 教训 | atlas-memory-revision-original-id | Agent Atlas 提炼只读取当前用户文字。修订验收核对候选绑定原规则和确认后更新原 ID。 | 2 | 2026-11-21 |
| 教训 | atlas-memory-verbatim-after-evidence | Agent Atlas 的个人记忆问答明确请求逐字引用时，从通过校验的当前规则补齐原文，提交前复核记忆开关与规则版本。 | 1 | 2026-11-22 |
| 教训 | atlas-memory-verified-pair-index | Agent Atlas 遇到等价判断的附带字段无效时，只用已按当前账号索引的严格整数定位候选，经证据校验和独立双向比较后再复用。 | 1 | 2026-11-22 |
| 教训 | atlas-model-reservation-settlement | Agent Atlas 在模型发送前持久化预留，协议有效回执替换预留，断流或缺回执继续占用原预算。数字用量只在结构化运行统计和配置路径通过脱敏。 | 1 | 2026-11-23 |
| 教训 | atlas-native-verified-calculator-replay | Agent Atlas 的原生 Chat 规划只采用单个已授权提议。将本轮核验通过的计算器回执配对续送，拒绝同算式的重复提议，计算不一致则沿原操作重算。 | 1 | 2026-11-23 |
| 教训 | atlas-opsplatform-redis-period-snapshots | Agent Atlas 从 OpsPlatform 导入同一项目的已结束日分区，保留缺失、明确零值、来源修订和数据截止日期，再以同日交集计算入口相关比率。 | 1 | 2026-11-26 |
| 教训 | atlas-original-group-publication | Atlas/RAG的同一混合原件更新须在同一发布事务同步全部内容产物并退役消失角色；历史原件可回读，启用的向量片段与全部远端内容投影分别计数。 | 1 | 2026-12-02 |
| 教训 | atlas-pgvector-compose-offline-embedding | Agent Atlas 的 pgvector Compose 在数据库健康后安装扩展，用已核验权重补齐共享模型卷，检查真实原件与向量物理行。模型切换应分开保留索引并按授权范围判断完整性。检索回执新增向量标识时同步更新 ToolBroker 严格结果模型，分别走关键词和混合入口。 | 4 | 2026-11-23 |
| 教训 | atlas-pgvector-pgdg-wsl1-fixture | Agent Atlas 的 WSL1 向量实验中，PGDG 官方 PostgreSQL 17.12 与 pgvector 0.8.7 依赖包已解包，systemd 的账户锁令 dpkg 配置失败。核对仓库签名、两个包哈希及上游二进制内容后，专用 postgres 账号直接以 initdb、pg_ctl 建立仅回环的 SCRAM 测试集群，并用普通账号实测扩展。 | 1 | 2026-11-23 |
| 教训 | atlas-phone-navigation-pane | Atlas 的手机导航与业务内容共用页头下的一个显示区域。打开导航时隐藏已挂载的业务区，关闭后恢复草稿，并在手机和并列导航断点分别回归。 | 1 | 2026-11-23 |
| 教训 | atlas-policy-faq-vector-release | Agent Atlas 的政策 FAQ 应一问一块，记录监管范围、核对日期与原文位置。先在隔离项目核对真实向量和混合召回，再按同一版本激活，旧资料全文和历史引用继续可回读。 | 2 | 2026-11-26 |
| 教训 | atlas-private-llama-prompt-cache-cap | Agent Atlas 的本地推理容器复用固定模型时，需要把额外提示缓存纳入内存预算并实测多回合峰值。 | 1 | 2026-11-22 |
| 教训 | atlas-project-dataset-retrieval-scope | Atlas 对话和数据库页面复用项目授权的只读视图，并在关键词和向量召回前应用文档启停。 | 1 | 2026-11-22 |
| 教训 | atlas-queue-atomic-admission | Agent Atlas 的运行与知识导入容量按各自持久状态在写事务中检查。取消运行提交时同步结束待投递记录。 | 1 | 2026-11-23 |
| 教训 | atlas-rag-profile-recheck-per-boundary | Agent Atlas 回答排查按意图、检索、核验、提交分段。同一证据没有跨新的读取或模型边界时可合并重复检查，最终提交仍复核项目和发布版本。 | 1 | 2026-11-25 |
| 教训 | atlas-rag-project-directory-time-budget | Atlas 项目列表超时按当前 MCP 链路测量，菜单合并进行中的读取，运行准入保持新读。 | 1 | 2026-12-02 |
| 教训 | atlas-rag-win32-artifact-filesystem | Atlas RAG 在 Windows 深目录下的生成产物使用扩展绝对路径，保持数据库的相对索引和 SQLite 解析器 URI。用长根上传、事务提交和重启回读验证。 | 1 | 2026-12-03 |
| 教训 | atlas-recent-conversation-title-projection | Atlas 的最近对话摘要复用首次问题的任务词和现有意图输出，历史已知前缀只读兼容，异步更新先核对首次运行和人工改名。 | 1 | 2026-11-24 |
| 教训 | atlas-release-smoke-intent-vs-calculator | Agent Atlas 核验计算器快捷与计划路径时，用显式算式验证独立模型阶段仅发送算式和序号，工具准入、精确数值、重算操作号和模型与工具预算均须在同一运行中可回读。 | 2 | 2026-11-23 |
| 教训 | atlas-reply-order-stable-during-history-sync | Agent Atlas 的答复按执行编号和同次执行中的应答顺序绑定视图，持久化接续时保留数据结果归属和打开的明细。 | 1 | 2026-11-22 |
| 教训 | atlas-responses-instructions-compatibility | Agent Atlas 的当前网关以独立 instructions 和字符串 input 请求运行 Responses。结构化结果从默认文本流的完整终止事件取得，然后校验原 JSON 结构。 | 2 | 2026-11-21 |
| 教训 | atlas-route-http-one-record | Agent Atlas 独立 API 与嵌套网关每请求仅留一条诊断。使用框架路由模板和服务端请求编号，验证流式完成与拒绝，实际路径、请求来源细节和正文留在运行证据边界内。 | 1 | 2026-11-23 |
| 教训 | atlas-selected-citation-boundary | Agent Atlas：按项目业务主题分类须同时核对Markdown连续顺序与原文页码。来源短键映射留在服务端；区间内部值可推导，端点歧义须同时约束主答案与原文回退。最终59题保留110秒超时失败及46.450秒p95，单题重试不替换原批次。浏览器unit参数正确不代表定位正确，必须观察真实原件页。 | 7 | 2026-11-26 |
| 教训 | atlas-sidebar-single-navigation | Agent Atlas 响应式侧栏复用一个导航区域，由栅格改变位置和占用空间，折叠时同步可访问状态并恢复焦点。 | 1 | 2026-11-22 |
| 教训 | atlas-source-workflow-persistence | Agent Atlas 的来源工具保留源项目的状态和执行步骤，按工作区和逐工具授权绑定。源项目接单与任务完成使用不同回执，写入审批绑定原参数和稳定操作编号。 | 1 | 2026-11-23 |
| 教训 | atlas-sqlite-migration-keeps-checkpoint-writes | Agent Atlas 离线迁移在 SQLite 副本恢复日志，使用 LangGraph 固定版本写入图快照，同时保存原始待处理写入的任务索引。业务和检查点在同一个 PostgreSQL 事务提交，迁移保留正在等待输入的运行和未知结果的旧操作。 | 1 | 2026-11-22 |
| 教训 | atlas-streamed-latency-attribution | Agent Atlas 排查流式回答延迟时，分别记录提供方首发与响应耗时、应用消费时间、业务事务和独立检查点，逐段持久化会计入现有 model.completed。 | 1 | 2026-11-23 |
| 教训 | atlas-subagent-reservation-replay | Agent Atlas 子任务的父预算预留与发送标记同事务提交。恢复先读独立检查点与已有结果，未发送才允许首次调用。终止先写在途子任务事件，随后写父终态供 SSE 结束。 | 1 | 2026-11-23 |
| 教训 | atlas-ui-release-scope-hashes | Atlas 界面变更的候选包逐文件与在用版比对，非前端文件的哈希相同后再在隔离容器读取 HTML、CSS 和主脚本校对哈希。 | 2 | 2026-11-21 |
| 教训 | atlas-vector-inference-outside-catalog-lock | Agent Atlas 对后台文件入库只在向量计算阶段释放目录锁，提交时重读任务租约、资料库审核方式及当前片段容量。 | 1 | 2026-11-22 |
| 教训 | atlas-verified-voice-single-passage | Agent Atlas 的语音资料问答先读本轮真实耗时。只有一个完整且范围相符的原文候选时直接进入逐字核验。条件冲突、截断或多个候选仍走选择流程，授权及版本核对一直保留。 | 1 | 2026-11-24 |
| 教训 | atlas-verify-effective-model-gateway | Agent Atlas 的 DemoKit 模型切换以线上生效 Compose、只读凭据挂载和工作区的默认模型为依据。用隔离合成运行核对模型、工具、用量和 SSE，并绑定旧镜像及同版生效配置回退。 | 1 | 2026-11-23 |
| 教训 | atlas-visual-layout-contract | Agent Atlas 按实际模板重做样式时，先绑定模板并保存旧构建，同尺寸核对三栏位置、入口、返回焦点和最终产物。 | 1 | 2026-11-22 |
| 教训 | atlas-voice-arithmetic | Agent Atlas 小智把完整且无歧义的口述四则算式规范成十进制表达式，送现有模型与计算器双重核验。对话仍显示原始转写。含其他任务或歧义的句子保留通用规划。 | 1 | 2026-11-24 |
| 教训 | atlas-voice-grounding-preserve-scope | Agent Atlas 的语音来源答复区分明确许可、明确禁止与未覆盖，引用按原文和标题范围校对，仅使用适用范围相同的同文规则补齐来源。 | 2 | 2026-11-22 |
| 教训 | atlas-voice-local-project-source-scope | Agent Atlas 小智按已验证工作区调用外部 RAG MCP。持久化一个项目 ID，查询与引用均按该项目和实时 RAG 授权核验。 | 2 | 2026-11-25 |
| 教训 | atlas-voice-proof-reuse | Agent Atlas 相同语音会话的重复单段知识库查询可短时复用已核验依据。每轮重新检索、核对配置权限与资料修订，引用按原文复核；仅归并查询指令后的转写停顿。 | 1 | 2026-11-24 |
| 教训 | atlas-web-entry-cache-validators | Atlas 缓存策略按入口 HTML 和普通资产分别实现。同大小同修改时间的可复现部署需要独立验证更新后的入口。 | 1 | 2026-12-03 |
| 教训 | atlas-weknora-fixed-acceptance | Atlas 固定问答验收使用与桥接库共用的隔离 WeKnora 客户端，保留真实选库、版本、原文和未命中断言。 | 1 | 2026-11-30 |
| 教训 | atlas-weknora-retirement-20261129 | Agent Atlas 与 RAG 统一 WeKnora 时，检索前传授权 knowledge_ids，返回后复核原文哈希；迁移逐条回读后删除旧索引，完整答案正确率与召回率分开报告。 | 1 | 2026-11-29 |
| 教训 | atlas-windows-scoped-environment | Agent Atlas 用本机启动配置把解释器、依赖、浏览器、模型和缓存绑定到专属盘符，保留现有项目访问路径。静态工作台和 API 可由同一进程提供原有两端口。 | 1 | 2026-11-23 |
| 教训 | atlas-xiaozhi-app-heartbeat-owner | Agent Atlas 的 EchoEar 由设备启动流程管理 Wi-Fi，开机及配网期间忽略对话点按。验收分别核对固件应用消息空闲时钟、云端 WebSocket 和上游会话。绑定在新轮次切换并隔离旧会话。 | 2 | 2026-11-24 |
| 教训 | atlas-xiaozhi-deepseek-proxy-json-budget | Agent Atlas 小智的兼容 DeepSeek 代理可能预算耗尽仍报 stop。只对已验证的 Flash 语音来源两阶段应用 thinking disabled 与 reasoning_effort none，保留 512/768 上限和逐字核验，并允许从现有证据中跨来源选段。 | 2 | 2026-11-23 |
| 教训 | atlas-xiaozhi-live-knowledge-inventory | Atlas 的小智先识别目录问答，按当前设备、工作区和账号的权限实时读取库名或已发布且启用的文档名。正文问题继续按实际检索与原文核验回答。 | 1 | 2026-11-24 |
| 教训 | atlas-xiaozhi-lookup-progress | Agent Atlas 小智从已获执行许可的只读查询启动事件触发播报，并在同一次工具调用中通过可选 SSE 发送进度。 | 1 | 2026-11-24 |
| 教训 | atlas-xiaozhi-source-preferences | Agent Atlas 小智的来源偏好按配对工作区独立持久化。知识库和语音 MCP 每轮都取当前授权交集，空交集保持关闭，旧失效选择可保留或移除。MCP 复用宿主管理的只读工具和发送前校验。语音 SSE 只投影已完成运行引用过且版本仍可见的资料片段。 | 2 | 2026-11-24 |
| 教训 | atlas-xiaozhi-voice-history-and-control-frames | Atlas 小智语音日志直接留存每轮已净化正文、已观测步骤与实际耗时。清除时更换会话代次，保留来源偏好和设备授权。 | 1 | 2026-11-24 |
| 教训 | atlas-xiaozhi-voice-mcp-20261120 | Atlas 与小智使用同机 MCP 工具和独立的文本事件流，工具与语音供应商分别验收。 直连设备通过绑定账号查最新个人偏好，目录与实际发送分别校验，和对话工具权限一致。 | 2 | 2026-11-23 |
| 教训 | audit-tests-ui-state-and-runtime-dependency | 审查已有系统时，从用户完整操作反查状态、权限、重复提交与并发，而后核对标准发布包是否含全部运行时依赖；正常测试通过不代表异常分支正确，隔离故障注入不代表生产故障已发生。 | 1 | 2026-11-15 |
| 教训 | auth-link-validity-separate | 认证恢复、链接生命周期、目标状态和依赖故障分别判定；每次请求复核实际目标与权限。登录过期只触发恢复，不改变有效链接。 | 3 | 2026-11-14 |
| 教训 | backend-interlock-input-expiry-before-refresh | 后台互锁须在接收新事实或ACK前先检查旧证据过期与命令截止，避免定时器停顿后新消息掩盖断流；最终通行提交后才触发权限对账。 | 1 | 2026-11-09 |
| 教训 | background-script-absolute-output-path | 后台脚本先进入技能目录再用相对路径重定向输出，结果文件会写进技能目录；输出路径一律写绝对路径到临时目录，发现误写立即移走。 | 1 | 2026-11-10 |
| 教训 | bash-heredoc-collapses-double-backslash | 在这个环境里，用 bash heredoc 写含反斜杠的 Python 或 JS 代码时双反斜杠会被还原成单个，正则与续行会被破坏；含反斜杠的脚本用 Write 工具落盘，或用 chr(92) 构造，再执行 | 1 | 2026-11-10 |
| 教训 | bk7238-wsl1-pinned-build | BK7238现有AI应用可用WSL1运行锁定Linux工具链；采用固定commit的codeload归档时记录其新哈希与原归档差异，并独立核对内嵌编译器哈希。BSP锁定清单的可刷状态不能代替应用审计。 | 1 | 2026-11-12 |
| 教训 | bounded-queue-retention-and-retry-test | 完整队列快照应按年龄和数量裁剪，保留最新快照及独立单调版本；退避测试必须实际跨过截止时刻并观察再次派发与保留项完成，不能接受空调用间隔列表。 | 1 | 2026-11-15 |
| 教训 | business-aov-orders-period-evidence | 客单价采用同对象同期间的总销售额除以总订单数，不平均各店客单价；缺失订单与零分母保留不可计算，业务字段和来源权限由原已审公式链核验。 | 1 | 2026-11-13 |
| 教训 | business-field-projection-lineage | 业务列语义以唯一字段字典和真实 SQL 绑定为准；相关字段只按实际 FROM/JOIN 的 selected_sources 查最近绑定，未引用 CTE 声明不得遮蔽外层；COUNT 独立语义、未知投影不借 dataset 恢复语义，隐藏传播及派生 reader 只读已核验可见字段。 | 3 | 2026-11-11 |
| 教训 | cache-provenance-structure-boundary | 缓存结构门禁须覆盖digest和最终业务校验可达的同一证据树；sections、calculation_evidence、comparison_evidence共用容器/项/result/proof校验及深度16、节点128预算，嵌套ID先验类型；非法结构miss，真实权限、范围、口径变化保留错误，不重算摘要或补造来源。 | 2 | 2026-11-14 |
| 教训 | campaign-visibility-separate-from-eligibility | 排查活动不显示时分别核验宣传可见、业务起止、当前门店、奖品库存、本人资格与入口路由；后台保存成功不等于会员端应显示，日期以服务端时钟为准。 | 2 | 2026-11-04 |
| 教训 | card-size-limits-split-cards | 规则卡校验实际章节、工程不变量与约 35 KB 上限，不设 8 KB 字数下限；SKILL 标题翻译时同步 cards.json 引用和测试。入口说明可使用中文，不能由校验器强制英语 Use when。 | 2 | 2026-11-08 |
| 教训 | chart-revision-precision-choices | 实时证据与最终结果共用呈现模型，按运行和证据身份保存键选择；精确值与绘图坐标分离，原图点单位冲突保留全量原值并明确单位，不借预览换算；图表库切换系列时明确标记颜色和分类band比例尺，并用真实画布检验，选项禁用按原生属性核验。 | 2 | 2026-11-11 |
| 教训 | check-document-digest-words | 方案页、规范页、模块详设与知识库页会被 check_document 拦下“哈希”“SHA-256”“sha256”这类来源元数据词：页面文字写“内容摘要”，口令类写“口令摘要”或“密码比对”；只给代理读的 md 参考文档不经检查可保留 | 2 | 2026-10-29 |
| 教训 | clarification-period-and-metric-admission | 追问补充必须保留用户完整期间；指标识别复用既有注册表，解释与无需查询数据的明确意图保持优先，并从签发到实际入队验证。 | 1 | 2026-11-14 |
| 教训 | cli-secret-stdin-only-no-argv-no-env | 命令行工具接收密码只读标准输入：拒绝命令行参数与环境变量里的密码、拒绝从终端读（避免回显）、输出只含登录名与布尔值；运维文档示范 read -rs 读入变量、printf 管道送入、用后 unset，并用测试证明密码不在输出、审计、日志和数据库文件里 | 1 | 2026-11-10 |
| 教训 | cli-stdin-secret-read-async-not-sync | 容器里的命令行工具读密码时不要同步读 fd 0：经 docker exec -i 或 ssh 交来的非阻塞管道会在数据未到时抛 EAGAIN，表现为同一命令时好时坏，与输入内容无关；应按异步流读取原始文本。用同一条命令重复几十次并改变写入延迟来定位，而不是凭输入内容猜原因。 | 1 | 2026-11-10 |
| 教训 | compose-sqlite-additive-release | SQLite新增表功能上线前，在生产一致性备份副本上验证新版本、重复迁移、旧版本读取和再次升级；发布后逐表摘要及公网资源哈希与测试版一致。升级使用生产持久卷，不上传开发数据库；故障优先兼容旧镜像回滚。适用范围为已实测的新增独立表，收缩迁移需重新评估。 | 1 | 2026-11-10 |
| 教训 | config-consumer-cleanup-failure-contract | 统一配置要改值验证实际消费者，不能只验证登记和生成物；自动清理需在删除前验证状态，并在最后一次文件操作后检查超时，失败不推进成功时间。 | 1 | 2026-11-06 |
| 教训 | config-source-live-contract-audit | 源码包的配置保护应按授权差异检查；既有字节和字段保持不变时，仅允许合同规定的有界默认段新增。部署保留的线上配置须用独立实时哈希与旧配置默认消费证据核验，不能与本地源码基线混同。 | 1 | 2026-11-15 |
| 教训 | contract-agent-multi-fact-grain | 合同经营问数先分别按共同实体和时间粒度汇总各事实再合并；外键检查不能证明业务归属、结账完整或模型回答准确，固定批次与来源覆盖须随结果解释。 | 1 | 2026-11-17 |
| 教训 | contract-fee-known-reconciliation | 固定批次问数按来源原始费用类型筛选；按指标核对来源、归属及返回遗漏的已知小计，空值、真实零和业务完整性分别说明。 | 1 | 2026-11-18 |
| 教训 | crawl-bg-script-use-absolute-output-paths | 同一需求并行跑 Luz-Crawl 的 technical-plan 与 analysis 两个阶段时，同阶段 run/append 要串行（有互斥锁），不同阶段可并行；每个阶段单独输出文件，用完成标记文件串联后续追加检索；输出一律写绝对路径，避免相对路径落进技能目录。 | 3 | 2026-11-10 |
| 教训 | crawl-final-conclusion-retention | Luz-Crawl的5MB只约束最终结论，采集不设此限；清理前校验结论、共享阶段和活动操作，清理后验证精简结论回执。自动发现阶段须核对caller与stage对应的正式文件名，不能把带task_root的复盘等伴随文件当成阶段记录。 | 2 | 2026-11-29 |
| 教训 | crawl-frame-ref-routing | Luz-Crawl 3.7.0：跨域与嵌套 iframe 按当前 tab 的 CDP child session 路由；按 URL 猜 frame 或把所有鼠标事件发主 frame 会误操作。引用绑定文档和节点，失效明确拒绝；上传未知结果不重传；后台输入在手势内启用并恢复 focus emulation。真实隔离 Edge 和故障测试验证。 | 1 | 2026-11-29 |
| 教训 | crawl-research-quality-memory | Crawl研究循环把语义规划交给当前智能体，程序控制预算、正文哈希与摘录校验、反馈幂等和经验落盘；可读与相关分开，直接网址仅在候选池存在发现关系时归功于查询。 | 1 | 2026-11-29 |
| 教训 | credentials-side-table-for-rollback-safety | 给已有系统补账号体系时，把密码摘要、登录名、锁定计数放进独立的凭据侧表，不要给原账号表加列：旧版本镜像里位置式的 INSERT 在加列后会失败，回滚到旧镜像后写操作会坏；侧表让旧镜像对迁移后的库仍可读写。 | 1 | 2026-11-09 |
| 教训 | current-session-concurrency-scope | 用户明确限制当前会话并发时，准备、审阅与实施均沿同一执行流推进，不启用子代理；限制只适用于原话指定的会话范围，不提升为全局偏好。 | 1 | 2026-11-10 |
| 教训 | database-dictionary-value-evidence | 数据库字段字典须完整保留物理结构与原始注释，经营价值区分指标维度、关联时间过滤、技术审计、敏感受限与待确认；同名字段不自动同义，旧关联覆盖不能写成当前实测。 | 4 | 2026-11-11 |
| 教训 | datacleaning-e-runtime | DataCleaning 在 E 盘使用项目专属的 uv 环境、依赖缓存、模型目录及临时目录。 | 1 | 2026-11-24 |
| 教训 | deadline-before-transport-test-contract | 异步调用的截止时间可能在客户端初始化或观测登记时耗尽；超时测试应核验逻辑调用、错误、证据与恢复顺序，允许尚未到达传输层的合法路径，不能用增加生产预算来修测试。 | 1 | 2026-11-11 |
| 教训 | dealer-author-document | Dealer 读取作者主页时按原帖编号、署名与当前文档核实归属，普通原帖直链须有独立的卡内署名。 | 1 | 2026-12-03 |
| 教训 | dealer-author-query-choice | Dealer 选择来源作者可以参考作品中的具体事项，入库必须重新核实每一篇是否符合完整查询，不能把来源推荐当作检索命中。 | 1 | 2026-12-03 |
| 教训 | dealer-blank-browser-self-profile | Dealer：新WebContents必须先完成文档加载再读取存储；小红书selfinfo可能只有公开账号与资料而无内部ID，不能把公开账号当内部ID。 | 1 | 2026-12-01 |
| 教训 | dealer-campaign-read-before-intent | Dealer 主题评论应先逐帖核实并保存，再释放后台窗口并串行识别本轮评论。 | 1 | 2026-12-03 |
| 教训 | dealer-comment-dom-window | Dealer 读取保留旧行的评论列表时，受限的单批读取应跟随视口；仅凭同一文档中已保存的连续原生编号才能加快滚动，主评论不得借用子回复正文。 | 1 | 2026-12-03 |
| 教训 | dealer-comment-identity-page-index | Dealer 的评论身份索引应在单篇读取期间复用。保留少量未补齐编号的旧评论做长列表回放，同时核对正常翻页耗时、编号补齐、重读去重和重开数据库。 | 1 | 2026-12-03 |
| 教训 | dealer-comment-identity-transition | Dealer 评论测试应保留同一作者在不同父评论下的同文回复，核对平台后来补出编号时的库存、批次引用和新增数，用独立原帖复查跨帖编号与停止后的计数。搜索后自动读评与独立主题入口都应隔离单篇原帖跳转，保留已核实评论和有效缓存，并在账号验证或切换时停止该账号。新增数与本批评论引用在同一检查点写盘，零已核实原帖与评论的读取错误记录为失败。 | 3 | 2026-12-03 |
| 教训 | dealer-cover-caption-confirm | Dealer 核对抖音封面时允许播放器增加数字集数，只在完整标题一致且作品链接重复观测一致时入库。 | 1 | 2026-12-02 |
| 教训 | dealer-custom-plan-scope | Dealer 新建无 AI 主题同时验收名称留空和明确命名，比较真实提交词、候选、原帖编号及人工相关性。场所与动作分词还要核实动作所属对象。 | 2 | 2026-12-03 |
| 教训 | dealer-douyin-empty-sync | Dealer 抖音同步按当前本人资料、公开作品列表完整标记、指标样本数分别判断。完整且总数为零时，界面横线表示没有可汇总作品读数。 | 1 | 2026-12-01 |
| 教训 | dealer-douyin-linked-card-caption | Dealer 读取抖音综合结果的直链和封面应采用同一卡片的独立正文证据，整卡合集指标与作者署名不可作为关键词证据。 | 1 | 2026-12-03 |
| 教训 | dealer-form-remount | Dealer 查普通搜索时复核控件归属、焦点、回显、结果页与实际入库，已登录或回显成功不能代表搜索已成功。 | 1 | 2026-12-02 |
| 教训 | dealer-incremental-intent-progress | Dealer 逐页捕获评论后可串行提交意向分析，同时推进隔离账号的读取。进度取实际观察到的帖子、评论及去重客户，停止后等分析退出再结束。 | 1 | 2026-12-01 |
| 教训 | dealer-meter-reservation-and-usage | Dealer 中央账号网关分开记录请求预留额度与上游 usage，缓存和推理子项不另加，未知结果保留预留直至核销。 | 1 | 2026-12-01 |
| 教训 | dealer-native-link-response | Dealer 先在账号分区内激活标签并发起加载，定位评论绑定该标签，操作者可在平台返回前看到目标。 | 1 | 2026-12-01 |
| 教训 | dealer-operation-timestamps | 操作起止在采集逻辑中成对记录，页面按同一时钟绘制。重复上报、刷新、取消以及明细窗口裁剪均不应改写真实计时。 | 1 | 2026-12-02 |
| 教训 | dealer-ordinary-search-frame-proof | Dealer 普通搜索需要区分稳定回首页、页面短暂回首页后自行恢复、回首页出现验证三种情况，按当前关键词主文档事件、实际表单提交、访问提示及重开库对照。 | 2 | 2026-12-03 |
| 教训 | dealer-original-ready | Dealer 仅在指定原帖的当前主文档连续核实账号、作品和作者正文时提前读取，遇验证立即停止；未就绪则保留普通读取。 | 1 | 2026-12-02 |
| 教训 | dealer-pinned-rules-and-official-editor | Dealer 直接使用固定版本的 RiveScript 与发布工作台代码。输入文字按原文保存，界面在空白的官方抖音稿件字段填入后回读。既有内容、身份不符或平台提示限制时停止该操作。 | 1 | 2026-12-01 |
| 教训 | dealer-place-procedure-evidence | Dealer 检索保留完整地点名称，流程的改写需紧邻原查询的操作，旧版统计仅在受该改动影响的查询上失效。 | 1 | 2026-12-03 |
| 教训 | dealer-post-comment-concurrency | Dealer读取帖子即进入评论工作池，评论增量即进入识别队列；独立帖子可以并行，同帖写入保持顺序，并在所有读者退出后关闭任务所属窗口。 | 1 | 2026-12-03 |
| 教训 | dealer-private-publish-confirm | 正式发布验证绑定登录账号、可见范围、新帖子与本人主评论编号，遇到未知回执只回查。 | 1 | 2026-12-01 |
| 教训 | dealer-progress-counters | Dealer 共用采集组件区分未读取、未知和已知零值，各主题复用同一计数口径。 | 1 | 2026-12-02 |
| 教训 | dealer-read-separate-analysis | Dealer 获取帖子与评论使用确定性读取；独立测试断开模型仍能完成读取，意向分析可以单独运行。 | 1 | 2026-12-01 |
| 教训 | dealer-reader-stale-before-navigation | D:\Codes\RPA：复用独立评论读取窗口时先导航目标原帖再核验，避免旧文档身份失败在导航前阻断后续队列。页面变化诊断只记录阶段和布尔状态，不记录凭据。修复必须在原有真实账号和真实帖子复验。 | 1 | 2026-12-03 |
| 教训 | dealer-ready-search-first-page-handoff | Dealer 首屏无相关但候选区可滚动时及时交接续读。触及可见底部时，从实际观察起短时复核延迟加载和验证，核对下一屏入库和视频分栏。结果区短时空白仅在同页复核，已落盘后持续不可读记为部分完成。真实安全验证持久暂停，人工完成后核验当前可见官方本人主页及已绑定账号。冷却按保存的截止时间判断，恢复不启动停用的任务。 | 6 | 2026-12-03 |
| 教训 | dealer-real-concurrency-evidence | D:\Codes\RPA：真实并发验收应同时核对任务时序、实际模型响应来源、已销毁的BrowserWindow/WebContents和数据去重；活动计数归零不等于资源已释放，部分原帖成功不等于整批通过。 | 1 | 2026-12-03 |
| 教训 | dealer-search-checkpoint-and-live-progress | Dealer 普通搜索每次写入或更新已核实帖子时同步保存，只有候选进度变化时即时发送精简事件并周期保存检查点。 | 1 | 2026-12-03 |
| 教训 | dealer-search-events-and-suggestions | Dealer 的搜索进度从真实提交、候选和原帖入库处发出。窄屏普通搜索框接受关键词后等待页面自己的同词笔记建议，并在点击前复核页面与账号。 | 1 | 2026-12-02 |
| 教训 | dealer-search-feedback-limit-and-evidence | Dealer 按主题和平台使用已核实的原帖与意向计数选词，确认非零视口、同一账号、当前关键词、结果区和原帖相关性。小红书普通搜索以明确的笔记控件或规范结果目标为准。评论与意向同批并各自校对原文，导航失败、真实空结果和偏题分别记录。评论直接入库滚动返回的原帖快照，加载和展开期间重置空闲轮次。 | 9 | 2026-12-02 |
| 教训 | dealer-search-foreground-work | Dealer 抖音综合结果打开同地址播放器时，用唯一前景作品编号与同篇标题一起确认。 | 1 | 2026-12-02 |
| 教训 | dealer-search-navigation-evidence | Dealer 必须区分搜索按钮被点击、主文档已请求本词结果、随后回到首页和根本未导航，最终网址单独不能证明发生回跳。 | 1 | 2026-12-03 |
| 教训 | dealer-search-partner-roles | Dealer 对带职责的合伙人查询，应核对职责与同一身份直接关联，并保留联合创始人这类更明确的身份限定。 | 1 | 2026-12-03 |
| 教训 | dealer-search-result-evidence | Dealer 搜索按平台与关键词记候选、命中和证据状态，封面核实失败与平台结果页故障分开处理。 | 1 | 2026-12-02 |
| 教训 | dealer-search-single-window-and-clause-scope | Dealer 跨平台搜索从账号核验到真实搜索入口逐步回读，并记录窗口创建及验证、取消后的回收。长目标提取核对问法前写明的故障对象，匹配同时覆盖同一事项的口语续句和明确切换对象的反例；规则变更只淘汰受影响查询的旧排名证据。 | 2 | 2026-12-03 |
| 教训 | dealer-search-window-continuation | Dealer 普通搜索需在同一已核实结果区逐批保存并续读，计数跨屏去重，未知标题可以由同作品后续正文补足。 | 1 | 2026-12-03 |
| 教训 | dealer-shared-query-contract | Dealer 所有主题共用查询与证据规则。先冻结可归属的分歧样本，再用跨行业正反例验证问句、复合标签和署名边界；历史效果按规则版本隔离。 | 2 | 2026-12-02 |
| 教训 | dealer-shared-search-module-ui | Dealer 增加共享检索模块时，从桌面工作台实际进入主题并提交一次关键词，同时核对服务端模块和对渲染器开放的相关静态模块，按同一真实入口回读作品与批次。 | 1 | 2026-12-03 |
| 教训 | dealer-stable-state-bursts | Dealer 突发保存核对最后已确认快照、磁盘失败传播及恢复。进度事件和保存事件分流时用状态版本确保旧数据会回读完整状态，断线后丢弃旧进度响应。 | 2 | 2026-12-03 |
| 教训 | dealer-tag-context-same-work | Dealer 只能用同一原帖可核实的正文和完整标签共同证明相关；明确行业、产品或操作要求时，排除跨行业标签及标签两侧的无关短句。 | 1 | 2026-12-03 |
| 教训 | dealer-template-seed-search-boundary | Dealer 新增模板时，每个查询核对自然改写和相近误收反例，并验证两平台默认检索先保留主查询，历史命中只用于验证选词。 | 1 | 2026-12-03 |
| 教训 | dealer-xhs-byline-and-body | Dealer 核对同一份可见原帖的作品编号、署名与正文，再读取署名作者主页的公开笔记卡。 | 1 | 2026-12-02 |
| 教训 | dealer-xhs-result-page-scope | Dealer 在同一关键词、文档和实际结果区域核实笔记和空状态，读取期间切页或出现验证时重新判断。 | 1 | 2026-12-03 |
| 教训 | delimited-document-physical-locator | Agent Atlas 的 CSV 或 TSV 引用须打开原文件行。按阅读器读取的物理范围保留带引号跨行字段、空行与表头，用实际原件和检索回执核对。 | 1 | 2026-11-23 |
| 教训 | demokit-customer-demo-made | DemoKit 客户表支持 Demo 制作二值，读取旧制作状态、数量和演示记录。原始业务字段仅在明确改选时更新，同客户仍显示最新版本。 | 1 | 2026-11-26 |
| 教训 | demokit-customer-history-production-readback | DemoKit 客户跟进小补丁以当前线上镜像为基础只叠加已核对的文件，跑现库副本、原版本接续和正式站读回。 如果工作区有并行界面修改，从生产入口生成仅含本次版本引用的壳，再验收实际交付组合。 | 2 | 2026-11-27 |
| 教训 | demokit-customer-optional-phone | DemoKit 选填手机号沿用客户日报版本快照，旧客户端省略保留，明确空值清除，保留历史部分日期与制作记录。 | 1 | 2026-11-23 |
| 教训 | demokit-default-demos-and-qa-access | DemoKit 为启用账号默认提供演示浏览和 Atlas 问答。用单独的工作区权限区分旧版问答、知识资料和分享管理，依据真实登录身份隔离会话。 | 1 | 2026-11-27 |
| 教训 | demokit-explicit-customer-focus | DemoKit 客户路由精确回到搜索框或表格客户按钮时，撤销通用页面的延迟焦点回退。 | 1 | 2026-11-27 |
| 教训 | demokit-followup-new-snapshot | DemoKit 客户原行改动用现有 revise 接口追加完整快照，日期范围先按保存时间筛选，再按客户取周期最新。 | 1 | 2026-11-26 |
| 教训 | demokit-historical-followup-categories | DemoKit 新增业务分类时保留历史表源值，展示层只给无法拆分的旧计数分配一次。 | 1 | 2026-11-26 |
| 教训 | demokit-initial-team-credentials-and-history | DemoKit 的新销售与技术默认凭证应使用既有散列和首登改密路径，销售统计从日报版本汇总，旧工作表用于历史回读。 | 1 | 2026-11-23 |
| 教训 | demokit-isolated-derived-activity | DemoKit 隔离销售的客户和报告限制要覆盖详情、派生统计、知识原文、共享复用及代看会话。超级管理员可以管理登录元数据。 | 2 | 2026-11-23 |
| 教训 | demokit-isolated-overload-and-read-path | DemoKit 通过素材独立 FIFO 与模型、知识库分开熔断保护主流程。优化统计读取时按角色保留鉴权并用报表投影减少读计算，持续和突发延迟各自判读。 | 1 | 2026-11-23 |
| 教训 | demokit-m4a-picker-compatibility | DemoKit 录音导入显式声明 .m4a 后缀，对已知模糊的 M4A 媒体类型沿用已有的 audio/mp4 上传，并保留服务端类型、大小和权限校验。 | 1 | 2026-11-24 |
| 教训 | demokit-marketing-source-and-summary | D:\Codes\014-DemoKit 营销累计展示保留原始行供权限和版本控制编辑使用，只汇总现有接口返回的最新日报与周表；保存后重新读回累计。 | 1 | 2026-12-02 |
| 教训 | demokit-monthly-report-shared | DemoKit月报汇总向所有已激活账号开放专用读取权限，个人保存继续校验归属与版本；月份文本回退使用独立响应式输入，避免异步重渲染覆盖。 | 1 | 2026-11-29 |
| 教训 | demokit-named-workbook-increment | DemoKit 姓名表补充指定日报日时，对上次来源、当前来源和线上记录做三方比较，仅追加变化字段并携带线上补充信息，营销累计值按差额补入日报。 | 1 | 2026-11-27 |
| 教训 | demokit-nginx-separate-media-core | DemoKit 素材请求通过 Nginx 使用独立速率与连接预算，公开内容版本资源按回源响应授权缓存。 | 1 | 2026-11-26 |
| 教训 | demokit-patch-live-history-proof | DemoKit 补丁以当前在运镜像叠加已审核的文件，保留原配置并用实际运行模块回读历史。 | 1 | 2026-11-26 |
| 教训 | demokit-period-export-identity | DemoKit 日报导出要同时核对会话、页面和筛选是否仍有效。汇总、客户工作表与 Excel 共用人员、起止日和业务线，导出包含未填报人员。 | 1 | 2026-11-29 |
| 教训 | demokit-portal-verified-return | DemoKit同域产品统一登录同时核验查询及浏览器锚点回跳，并分别测试页面、接口和会话撤销。 | 1 | 2026-11-24 |
| 教训 | demokit-reset-both-credential-stores | DemoKit 超级管理员重置跨两张凭证表，技术账号还需清理初始设置，回归核对目标会话与操作者会话。 | 1 | 2026-12-02 |
| 教训 | demokit-reset-password-replay | DemoKit 重置密码把目标凭证、旧会话撤销、审计和同一次点击的回执放入同一事务。 | 1 | 2026-12-02 |
| 教训 | demokit-shared-read-object-write | DemoKit 的团队互看通过专用读取路径授权；修改资料仍逐项检查目标负责人、业务范围和资料版本。 | 1 | 2026-11-23 |
| 教训 | demokit-sqlite-rehearsal-tempfs | DemoKit 用只读根容器隔离演练生产 SQLite 副本时，按线上容器挂载独立 /tmp。对新旧镜像做同条件测试，保留真正的 SQLite 错误。 | 1 | 2026-11-23 |
| 教训 | demokit-static-startup-performance | DemoKit 要按真实可见控件的可用时刻区分首次打开和普通刷新。版本化资源校验内容哈希后缓存，旧地址用条件请求，图表和导出按用途延后。 | 1 | 2026-11-26 |
| 教训 | demokit-table-batch-retry-version | DemoKit 整表编辑为每个客户追加副本，仅变更行写入；批次保存记录自有版本进度，失败重试不重复成功项，外部版本冲突保留输入。 | 1 | 2026-11-26 |
| 教训 | demokit-use-evidenced-customer-fields | DemoKit 整理销售跟进文字时按客户、条线及业务日期或周次锁定原记录，分别追加日报和周表版本，避免影响后续更新。 | 1 | 2026-11-26 |
| 教训 | demokit-visible-history-lookup-row | DemoKit 仅根据当前账号与条线可读的其他版本显示客户历史入口，沿用现有历史读取接口。 | 1 | 2026-11-26 |
| 教训 | demokit-weekly-legacy-choice-data | DemoKit 周记录改用选择和复选框后，编辑与幂等回放允许同工作表现存的旧值，保留历史数量，销售汇总基于授权的当前日或周快照。 | 1 | 2026-11-23 |
| 教训 | demokit-weekly-people-authorized-rows | DemoKit 全部人员复用个人工作表和业务条线授权，销售当天取最新提交的日报，周和月取已有周记录快照，旧日期保留源精度。 | 1 | 2026-11-23 |
| 教训 | demokit-weekly-range-read-version-scope | DemoKit 跨周查询复用单周查看权限与最新修订，只按归档周筛选。通过保留删除后的空版本、旧归档和未来周的独立用例核对权限与范围。 | 1 | 2026-11-23 |
| 教训 | demokit-weekly-workbook-import | DemoKit 周记录导入按原表业务区和周次映射，工作簿未给到年月日时保留原有日期精度，避免覆盖现有版本。 | 1 | 2026-11-23 |
| 教训 | demokit-workbench-scoped-snapshots | DemoKit 工作台在现有权限过滤后聚合客户和项目。日报按账号与日期保留最新版本，月度跟进按上海自然月内客户 ID 去重，当前台账与留存的历史跟进分开统计。 | 1 | 2026-11-23 |
| 教训 | demokit-workbook-technical-activation | DemoKit 的技术工作表登录与开发者凭据分离，初始凭据只进入首次设置页，并检查回退镜像可读升级后的数据。 | 1 | 2026-11-23 |
| 教训 | demokit-xiaohongshu-share-markdown | DemoKit 小红书素材解析按原分享文案保留带签名的查询参数，覆盖复制文案的 Markdown 转义，同时独立记录来源平台拒绝。 | 1 | 2026-11-26 |
| 教训 | deploy-untestable-on-dev-needs-server-dry-run | 开发机没有 Nginx 和 Docker 时，部署脚本和 Nginx 配置只能写不能验证：上线前必须在服务器上做无副作用的演练（隔离目录 nginx -t、只读自检、影子站点），并且每个写操作都要可回滚；本次演练在不影响线上的前提下拦下了 5 类缺陷（命令行引号传参、docker inspect 字段、主机白名单下的内部探针、升级时端口预检、Nginx 命名 location 的 proxy_pass 带路径与重复指令）。 | 3 | 2026-11-11 |
| 教训 | derived-column-lineage-answer-cache-version | 受控范围包装后的派生列须沿唯一来源恢复字段与单位；查询缓存重建元数据不能替代完整回答缓存的格式版本失效。 | 1 | 2026-11-11 |
| 教训 | device-cloud-entry-before-model-selection | 语音设备选型先核对固件自带的官方云服务、使用条件及当前连接目标，再比较第三方模型 API；设备免费使用权限不等同于通用模型 API 额度。 | 2 | 2026-11-05 |
| 教训 | device-configuration-versus-runtime-cursors | 营业中设备配置保持检查应覆盖身份、类型、归属、能力和绑定，运行序号单独留痕解释；不能把正常事件游标递增当作配置漂移或回写旧值。 | 1 | 2026-11-06 |
| 教训 | device-registration-is-not-online | 新增设备登记成功不等于设备已连接；跨电脑硬件必须以服务端收到真实新心跳和持续更新时间确认在线。 | 1 | 2026-11-06 |
| 教训 | docs-insert-match-newline-style-and-whole-note | 往多份说明文档批量插入记录时，先按每个文件实际换行风格写入，重复运行的去重守卫要整条比对，不能只比前缀；Git Bash 的 grep 统计回车字符不可靠，换行统计用脚本读取字节。 | 1 | 2026-11-09 |
| 教训 | door-contact-freshness-versus-physical-validity | 门磁页面的信号正常只能证明报文新鲜且door与电平一致；持续高电平仍须对照实体门位和开关转换，不能用通信在线替代传感器接线、安装或物理正确性验收。 | 1 | 2026-11-14 |
| 教训 | durable-outbox-during-real-broker-restart | Agent Atlas 在实际停启隔离 Redis 的窗口提交任务并替换 API，按 PostgreSQL 作业、运行和唯一工具回执核对恢复。 | 1 | 2026-11-23 |
| 教训 | durable-proof-fixture-and-deadline-observation | 测试夹具应保留持久运行与真实来源writer；缓存撤权先证明有效入库和命中，启动屏障与产品deadline分别观察，重试逻辑时钟只注入目标模块并验证非空循环、真实派发和完成。 | 1 | 2026-11-15 |
| 教训 | durable-run-outbox-execution-ownership | 使用外部消息代理时，业务状态与待发记录同事务提交。用稳定作业 ID 重投，由数据库持有执行权，按同一业务记录核对派发失败、重复送达和执行中断。 | 1 | 2026-11-22 |
| 教训 | e2e-block-real-host-not-route-stub | 浏览器端到端测试里，Playwright 的路由拦截拦不住服务端重定向之后的目标请求，会真的访问到外站（本次一度加载了线上 gym 站的资源）；测试里凡会跳到真实外站的路径，要用浏览器启动参数 --host-resolver-rules="MAP 域名 ~NOTFOUND" 让该域名不可解析，并把测试库里的跳转目标改成本地替身再断言 | 1 | 2026-11-10 |
| 教训 | echoear-round-lvgl-safe-layout | Agent Atlas 的 EchoEar 圆屏应同时验证实体可视区、实际字库、文字层叠和滚动中的完整基线。告警与字幕使用独立区域，长文逐行移动，底层常用字库从固件只读段访问。 | 2 | 2026-11-24 |
| 教训 | entry-probe-gap-versus-reconnect | 入场断连复核应分别统计MQTT新连接、启动周期变化和心跳过期区间；关联离线须比较最后接受上报加在线门限至下一条上报的区间，不能把整个上报间隔或计数归零直接等同于掉电。 | 1 | 2026-11-14 |
| 教训 | esp32-boot-integrity-before-network | ESP32串口出现Checksum failed与No bootable app partitions时，先定位应用镜像、分区与写入完整性，程序尚未进入Wi-Fi/MQTT；不能通过改网络参数或补证书解释或修复启动失败。 | 1 | 2026-11-06 |
| 教训 | esp32-probe-slot-state | ESP32多门探测保留固定位置与真实板身份分开：复用原ID/MAC/凭据，空位无MAC/心跳/读数，绑定时逐板独立口令；Vue循环key用稳定slot，避免首次持久化换ID丢失一次性口令。 | 1 | 2026-11-09 |
| 教训 | execution-proof-finalization | 业务来源须在真实查询、预计算和派生执行边界记录，并绑定数值、期间、单位、公式及保留的输入；所有正常、缓存和回退链在发布前后复核身份、权限、口径与证明，之后只保存必要确认条件和唯一终态，不能由模型source或SQL alias补造来源。 | 1 | 2026-11-14 |
| 教训 | explanation-result-routing | 解释主题与实际请求分开后，动作须拥有本请求的业务目标，不能借文件主题中的指标给来源动作；期间比较仅继承非文件、非来源说明中的已解释指标，前后顺序保持；按口径取数的修饰语不取消真实查询，统计口径中的动作词仍是名词修饰；保留解释主题、来源补充、顺序与no-data，并以真实admission依赖计数和持久原文验证。 | 10 | 2026-11-14 |
| 教训 | explicit-business-day-window | 业务日期解释先识别完整日级与明确区间，再识别月份；今天和今日采用当天区间，用户区间的含尾日转查询不含尾日，近期既有窗口另保留；用实际prepared/执行取数与输出窗口验证，并验证日期别名在真实完成时替换旧confirmed period，不能只凭追问槽位认定期间正确。 | 1 | 2026-11-14 |
| 教训 | final-evidence-identity-checks | 恢复动作每轮初始化摘要并明确跳过重复执行；验收必须把期间、指标、对象与实际执行证明绑定最终选中输出，不能从比较输入、未选或替代证据递归寻找满足条件。 | 1 | 2026-11-15 |
| 教训 | fisheye-relay-capability-read-first | 评估鱼眼远程门控时，将硬件继电器、远程协议、软件适配和实体接线分开核实；声明DeviceIO不代表继电器可控，先只读服务能力与端口列表。DeviceIO继电器消息复用设备服务类型，SOAP action须分别按WSDL确认；未授权不得调用动作或修改GPIO默认电平。 | 1 | 2026-11-06 |
| 教训 | frontend-identity-epoch-after-await | 跨账号界面要把账号、身份代次和组件生命周期绑定到请求；只清空列表或仅对读取请求作保护，仍可能被迟到保存、上传和本地迁移回调恢复旧资料。 | 1 | 2026-11-14 |
| 教训 | gateway-thinking-verified-by-usage | 经过兼容网关调用模型时，配置中的thinking或reasoning关闭请求不能证明推理实际关闭；必须核对响应模型标识、usage及reasoning tokens，并据真实行为设定工具轮次、完成预算和超时。 | 1 | 2026-11-09 |
| 教训 | generation-snapshot-real-wire-policy | 模型参数快照和协议请求复用同一发送策略，记录固定阶段值和预算裁剪。兼容旧语义时保留旧修订，实际参数变化时用旧运行恢复和新请求验证。 | 2 | 2026-11-23 |
| 教训 | gym-copy-marketing-from-original-quota | 002Gym 从原店复制活动到独立库时，按奖项原设名额和后台参与限额恢复初值，重新绑定台账中的新店卡项，并把新店活动说明与实际日期及份数核对。 | 1 | 2026-11-25 |
| 教训 | gym-draw-eligibility-vs-extra-attempt | 抽奖活动补发必须分离资格授权和额外次数；补发仍按原活动规则与自然人关联核验，基础次数先用，超过基础上限时才在同一事务消费一次性 grant。 | 2 | 2026-11-30 |
| 教训 | gym-independent-store-legacy-miniprogram | 002Gym 已发布的小程序若已读取公开动态目录并按门店号发送请求，可增设独立数据库实例并通过同域路由接入，保留每个实例的独立认证和媒体路径。 | 1 | 2026-11-24 |
| 教训 | gym-manual-face-pulse-business-session | 002Gym 的传统人脸机独立人工开门与会员会话分开，已知 B 门开启及设备指令未决时保留阻断。人工放行与旧刷脸授权重叠时保留鱼眼识别证据，避免扣到错误会员。 | 1 | 2026-11-24 |
| 教训 | gym-root-hzxz-login | 002Gym 主站可按已登记账号进入独立门店认证，使用同源专用会话和固定工作台路径，保持两个实例的 JWT 隔离。 | 1 | 2026-11-24 |
| 教训 | gym-store-state-with-incomplete-profile | 002Gym 门店资料可暂空。营业及小程序展示开关只更新状态字段，完整资料校验用于资料保存。 | 1 | 2026-11-27 |
| 教训 | hardware-serial-firmware-identity | 判断远程硬件是否已更新时，先核对串口固件标识、设备MAC和预期运行日志；Wi-Fi OK只证明网络接入，旧固件的TLS或MQTT报错要与新HTTPS心跳程序分开判断。 | 1 | 2026-11-06 |
| 教训 | hardware-transient-change-independent-restore | 用户授权短暂硬件动作并要求立即恢复时，先保存原配置、核对设备身份与现场状态，建立独立恢复进程，再执行单次最小变量切换并在finally恢复；恢复后用新连接回读原配置与规则。配置回读变化不等于物理触点或门锁动作已证实。 | 1 | 2026-11-06 |
| 教训 | hardwaredog-voice-backend-startup-prerequisites | HardwareDog 语音远控按项目统一启停脚本启动；Docker 运行时检查先于配置渲染，缺少 MEM0_API_KEY 或 LLM_API_KEY 会跳过 Python 后端，因此不能把部分服务已启动当作远控可用。 | 1 | 2026-11-30 |
| 教训 | iot-telemetry-output-admission-evidence | 门磁输入、输出回读、协议回执与业务通行分别取证；MQTT发布成功只代表Broker收到，不能当作门已开、门已闭合或权益已扣次。 | 1 | 2026-11-13 |
| 教训 | isolated-effective-runtime-binding | 隔离诊断保留生产配置时，先实读并绑定远端原件 SHA 与 Settings 生效开关，不能用本地样例值作为断言；在模型和业务查询前退出应记录为准备失败，不能据此认定业务根因。 | 1 | 2026-11-15 |
| 教训 | jev-http-redirect-budget | 按实际 HTTP 发送计费或计预算时，不能只统计 SDK request 调用；原生传输若自动跟随 307/308 会多发请求，应拒绝重定向或逐跳预留预算，并用真实本地 HTTP 服务验证。 | 1 | 2026-11-11 |
| 教训 | knowledge-published-version-index-boundary | 目录与索引分开存储时，先完成新版本索引，再切换权威发布指针。验证候选预过滤时放入更相似的越权样本，并在真实模型下核对缺索引状态与原件定位。 | 1 | 2026-11-23 |
| 教训 | knowledge-refusal-check-actual-run | 对同一句依据不足提示，沿同一条运行分别核对知识范围、检索命中、草稿核验和终态发布。 | 1 | 2026-12-01 |
| 教训 | knowledge-sources-no-archive-rebuild | 新建技术方案时自动载入的知识库来源没有正文归档，check 会逐条报“缺少正文归档”；用本阶段前置检索的归档重建 research.sources 并绑定读取证据，旧条目只作检索线索，research.knowledgeFacts 置空避免渲染引用无效来源。 | 1 | 2026-11-11 |
| 教训 | live-device-card-age-from-server | 设备卡片的实时显示由服务端给出读数年龄，页面在读取时刻之上按秒累加，超过在线期限就本地降为离线，不用管理员电脑时间比较设备时间；每类设备单独读取，避免一个慢接口让所有卡片停住。 | 1 | 2026-11-09 |
| 教训 | live-knowledge-backend-status | 核对在用的知识库架构时，用目标实例的知识库状态接口确认引擎和向量库，数据存储分工结合源码及部署记录。 | 1 | 2026-12-01 |
| 教训 | logo-header-spec-vs-hard-rule | 页头品牌标识：规范页要求图形图标加系统名，Design 硬规则禁止应用与网页顶部出现产品名；按硬规则做：页签图标加页头图形标志同图案、可点击、带中文可访问名称，名称不写出；要加名称属例外，须用户明确确认。三维渐变插画不能当标志，缩小后认不出。 | 1 | 2026-11-10 |
| 教训 | model-capability-admission-and-wire | 模型发现、适配路径、每轮硬要求和真实调用观测分别记录。按有效路径做准入，以实际结构化、流式和用量回执验证。续接读冻结要求；不满足时核对模型请求为零。 | 1 | 2026-11-23 |
| 教训 | model-config-credential-match-without-disclosure | 核对用户指定模型凭据时，只在程序内比较接口和密钥，并核对运行容器与真实模型响应；日志只留匹配布尔值、模型名和接口域名。 | 1 | 2026-11-08 |
| 教训 | model-gateway-recovery-with-evidence | 模型网关故障应分别实测首页、模型列表与最小推理请求；有明确归属的官方配置时先从生产容器验证，再备份切换。数据保留提示只由实际持久化结果决定，累计已读表结构不能被单次工具输入上限误裁剪。 | 1 | 2026-11-10 |
| 教训 | motion-tool-dhcp-identity | 语音动作工具未注入时先核对设备身份配置与实际连接源地址，不能把模型的无身体回答当成模型能力限制。 | 1 | 2026-11-18 |
| 教训 | mqtt-device-certificate-versus-topic-access | MQTT客户端证书须按设备独立签发并验证受信CA、公私钥匹配和公网CONNACK；连接认证成功、主题权限通过及业务后台收到真实状态是三项不同证据，不能互相替代。 | 1 | 2026-11-06 |
| 教训 | mqtt-single-file-bind-reload | Mosquitto ACL或密码文件为单文件bind mount时原地写入并fsync保留inode，再SIGHUP；先同镜像隔离演练授权、撤回和重应用，保留旧权限。 | 2 | 2026-11-06 |
| 教训 | multi-topic-business-report | 经营总览应由Agent将一句问题拆成多个受控主题并串行执行，按真实粒度确定性汇总；局部缺失独立说明，不能因单项缺成本或历史状态拒绝整句。 | 1 | 2026-11-08 |
| 教训 | nginx-quote-regex-with-brace-or-semicolon | Nginx 配置里含 { } ; 的正则（量词 {24}、字符类 [^;]）必须整体加引号，否则分词在这些字符处结束、nginx -t 失败；开发机没有 Nginx 时，写静态测试按 Nginx 的分词规则扫描 location、map、proxy_redirect 里的正则，并检查 map 项必须是“键 值”两个词，同时验证正则本身可编译 | 1 | 2026-11-10 |
| 教训 | node-cli-read-stdin-async-not-readfilesync-fd0 | Node 命令行工具读标准输入用流的异步接口（for await 读 process.stdin），不要用 fs.readFileSync(0)：当标准输入是非阻塞管道（docker exec -i 就是）时它会在数据还没到时抛 EAGAIN，表现为同一条命令时好时坏、像是和输入内容有关；读失败的错误信息要带系统错误码；把输入当原始文本，只去掉末尾一个换行，不做任何解析；测试用分块、延迟、多字节字符被切开的输入，并覆盖 true、null、1e5abcde、带引号、以花括号开头等看起来像特殊值的文本 | 1 | 2026-11-10 |
| 教训 | openapi-contract-test-both-directions | 接口合同测试做双向：代码里每个路由字面量都要在文档里，文档里每个路径都要在代码里；再用真实角色逐个请求，核对状态码属于已文档化的集合、错误体符合信封，并要求每个写操作文档写明幂等键与 401。只比对文档自身格式抓不到路由漂移。 | 1 | 2026-11-09 |
| 教训 | opsplatform-confirmed-scope-followups | OpsPlatform 短追问在提交时锁定已完成运行的同会话同授权同分析范围条件。资料不足时直接澄清并保留已有会话标题。 | 1 | 2026-11-22 |
| 教训 | opsplatform-source-mcp-protected-receipts | OpsPlatform 问数 MCP 以源项目授权身份提交原生运行，并取回同次源运行的终态与持久化步骤。Atlas 根据源回执展示执行过程，模型输入仅允许问句和缩小源查询口径的条件。 | 1 | 2026-11-23 |
| 教训 | persist-tristate-knowledge-scope | 知识范围须逐层保留省略、空或显式清单。重放、历史和派生提示同样复核当前授权。显式范围在异步加载与深链接期间应关闭失败路径。 | 2 | 2026-11-20 |
| 教训 | plan-first-slower-cold-measured | 问数智能体改成先出整份取数计划前，先用真实模型实测规划调用耗时：一次写出多条 SQL 的规划调用要 60 到 100 秒以上，冷问题没有变快；稳妥的提速来自缓存命中与快车道，计划要边流式边执行，规划调用单独设超时并回退到原循环，上线开关默认关。 | 1 | 2026-11-09 |
| 教训 | plan-spec-sync-readd | spec --file 会按方案模块重新同步库内详设，替换自定义详设后要再逐个 spec --remove 不适用的库内详设并确认 moduleSpecs | 2 | 2026-10-29 |
| 教训 | playbook-expectations-vs-baseline | 上线剧本里的验收期望值（如哪些公网路径应为失效页）要用已验证的基线脚本核对，不凭记忆写。 | 1 | 2026-11-10 |
| 教训 | prepared-observer-real-projection-contract | 预制结果观察器按实际业务投影后的准确指标标签、单位和数值匹配最终选定主卡，并保留投影前合法总量兼容；正控制真实串联采集聚合、业务投影、结果证明和主卡写入，排除输入、替代、伪装指标及失效证明。 | 1 | 2026-11-15 |
| 教训 | public-workbench-browser-identity | 用户明确要求免登录时，入口取消Basic认证，并在受信任代理后签发独立且可校验的浏览器身份，避免所有访客继承同一个管理员的会话。 | 1 | 2026-11-09 |
| 教训 | publish-auto-replacement-atomically | 自动与人工发布共用发布事务，切换新旧版本、全文和向量索引以及任务终态同事务落库。失败测试应从旧版搜索和原件读回两端验证，再重试到完成。 | 1 | 2026-11-20 |
| 教训 | query-purpose-is-not-period-evidence | 查询目的和记录维护时间不能证明经营统计期完整；智能体证据必须保留SQL投影、分组、过滤及计数单位，并逐项检查任务覆盖。 | 1 | 2026-11-10 |
| 教训 | query-result-cache-display-identity | 显示元数据可以独立于源库变化；完整回答缓存应按影响展示的字典身份和格式版本决定失效。该键是实现选择，需验证旧缓存miss、精确原值与未知语义回退，不能冒称文档直接规定或已完成生产验收。 | 1 | 2026-11-11 |
| 教训 | qwen-realtime-search-feedback-pacing | Qwen实时语音业务工具与原生搜索分会话；搜索次数可能只表示触发意图，必须有完整响应和非空来源，且不保证逐句真实性。搜索前用同音色缓存提示并保持一次说话状态，音频按单调时钟绝对帧时刻发送，取消保留代际检查。 | 2 | 2026-11-10 |
| 教训 | rag-atlas-project-evidence | RAG 项目通过 Atlas 网关核验工作区身份，按明确项目调用只读 MCP，提交回答前用活动版本重新核对来源，防止历史版本和其他项目串入。 | 1 | 2026-11-24 |
| 教训 | rag-cloud-locked-cpu-model-cache | RAG Linux 运行镜像按现有锁打包解析、OCR、语音和向量依赖，模型准备一次性执行并校验固定权重，工作台与按需 MCP 只读模型目录。 | 1 | 2026-11-24 |
| 教训 | rag-exact-identifier-hybrid-regression | RAG 与 Agent Atlas 共用检索。精确编号回归同时核对完整编号、相近编号、标题限定、当前发布版本、项目范围，以及同一个查询的向量降级和恢复。 | 1 | 2026-11-25 |
| 教训 | rag-immutable-doc-history-and-markdown | RAG 文档换名更新沿用稳定文档 ID，事务内校验基础版本，历史原件和清洗产物可独立回读。 | 1 | 2026-11-24 |
| 教训 | rag-kb-win-stdio-numpy-preload | RAG 工作台的 Windows stdio MCP 应在开启协议管道前加载 NumPy，并用首次 BGE 混合查询验收。 | 1 | 2026-11-24 |
| 教训 | rag-original-version-group-and-vector-count | RAG 同一原件的内容角色产物在目录事务中一起换版，缺失角色停止生效，目录侧独立保存跨版本组身份；向量计数只统计启用向量检索的当前片段，内容投影登记与历史版本不能计入。 | 1 | 2026-12-02 |
| 教训 | rag-single-publication-and-scoped-recall | RAG 服务版在 PostgreSQL 保存发布指针和权限，关键词与向量查询使用同一版本范围，索引刷新后再激活并复核引用。 | 1 | 2026-11-24 |
| 教训 | readmodel-window-scope-and-completeness | 读模型完整性须同时检查预期窗口、内容、缺失字段和项目覆盖；对账发布须以依赖版本原子确认，每次基础写入都使对账失效；纯缓存派生修复需有界且不回源。Redis往返减少与真实时延分别测量。 | 3 | 2026-11-11 |
| 教训 | realtime-latency-hardware-evidence | 语音性能必须按连接、端点检测、转录、工具、首音频与播放间隔分段实测；文字回环的快速提示不能替代语音及实机验收。搜索不得阻塞唯一接收循环，自动聆听不能把静音计为单次发言时长，逐事件同步日志也可能拖慢音频。 | 1 | 2026-11-10 |
| 教训 | redis-outage-recovery-bounded-readiness | Redis故障演练应关闭测试客户端无界重试，以有界就绪观察确认恢复；缓存故障受控回源，控制实例故障仍禁止访问源库。 | 1 | 2026-11-11 |
| 教训 | release-cache-prefix-order | 缓存前缀随访问策略文件哈希变化时，配置补丁一写入旧进程就用新前缀，补丁与容器替换必须连续完成，中间不开驾驶舱、不预热。 | 1 | 2026-11-10 |
| 教训 | release-package-gateway-contract | 包含宿主网关配置的发布必须把所需 NGINX 标准文件显式列入制品合同，逐个验证存在及字节一致；配置和模板也纳入秘密扫描，不能只验证应用镜像。 | 2 | 2026-11-15 |
| 教训 | reviewed-field-fixture-source | 带业务字段别名的集成夹具应提供审核过的来源元数据，避免把未知别名当成有效字段验证。 | 1 | 2026-11-11 |
| 教训 | rpa-classify-before-style-preference | RPA 项目先让模型独立判断原评论的主要意图及适合的备选，再使用账号语气偏好；用带有相反偏好的倾诉、售后和拒绝回复留言做发布包试写。 | 1 | 2026-11-30 |
| 教训 | rpa-comment-analysis-checkpoints | RPA 公开评论长 ID 保留在本地，模型使用短行号。只提交原文证据已核验的行，缺行可从指纹断点继续。 | 1 | 2026-11-29 |
| 教训 | rpa-creator-edit-schedule | RPA 已排期笔记保存正文时保留原定执行时间，取消或改期交给独立的排期操作。以持久化回读和到时单次执行验证。 | 1 | 2026-11-30 |
| 教训 | rpa-customer-history-source-versions | RPA 客户防重须保留退役来源和旧回复的待核实标记；历史计划范围不能由复用的线索 ID 推断，身份冲突只展示准确锚点的旧记录且不继承旧状态。 | 1 | 2026-11-30 |
| 教训 | rpa-key-clear-inflight | RPA 清除或切换密钥后，旧异步兑换响应必须核对配置对象是否仍有效，不能恢复已清除的凭据缓存。 | 1 | 2026-12-01 |
| 教训 | rpa-ledger-event-key-workbook | RPA 客户行按可信平台身份，需求按来源，跟进按操作事件区分。原生工作簿中的平台编号使用字符串单元格，回读三表核对关联。 | 1 | 2026-11-30 |
| 教训 | rpa-nsis-directory-attribute-comparison | Luz 采集工作台的 NSIS 安装器用数值比较判断 GetFileAttributes 目录掩码，构建后用实际中文路径、目录重叠和两个启动入口核对。 | 1 | 2026-12-01 |
| 教训 | rpa-owned-note-reconciliation | RPA 图文发布在提交前保存账号、草稿和旧笔记 ID，提交后从本人笔记管理按新增 ID、标题和时间核实。 | 1 | 2026-11-30 |
| 教训 | rpa-owner-reply-frequency | Dealer 评论与私信统一按核实的平台账号登记发送尝试，未知结果计数，北京时间换日后仍保留最后一次回复间隔。 | 1 | 2026-12-01 |
| 教训 | rpa-reply-category-compat-and-operation-links | 在 D:\Codes\RPA 升级回复类别时用归一化兼容旧枚举，并从回复草稿记录原帖 URL、目标用户 ID、评论 ID 与发送时间。 | 1 | 2026-11-30 |
| 教训 | rpa-search-mode-dom-empty-diagnosis | RPA获客搜索排查先核对单平台和双平台实际使用的引擎；页面已有结果但posts为空时检查作品链接提取，零结果与页面未识别须区分。离线夹具通过不能证明真实页面可采集。 | 1 | 2026-12-01 |
| 教训 | rpa-single-worker-verified-reply | RPA项目采用单操作队列，发送前持久化sending；未知发送保留unknown并禁止重发，回查须同时匹配新ID、父评论、账号和文案。 | 1 | 2026-11-29 |
| 教训 | rpa-windows-setup-data-folder-preservation | Luz 采集工作台安装器发布前要分别确认程序目标目录和数据目标目录互不包含。安装选项在 Electron ready 前交给原有存储检查，保留 D/E 盘约束和现有数据入口。 | 1 | 2026-11-30 |
| 教训 | run-admission-two-connections | 会话准入和事件分配在两条独立连接上做故障窗口验收，先取得数据库锁，再读活动运行或下一个序号。 | 1 | 2026-11-22 |
| 教训 | run-budget-cap-active-clock | 运行上限逐字段继承更严值并冻结来源。等待输入不消耗活动时限，恢复沿用已用量。验收在真实 HTTP 接收端核对请求次数和超时取消，再验证原子终态与游标回读。 | 1 | 2026-11-22 |
| 教训 | run-model-profile-recovery | 多模型运行保存脱敏配置版本和实际来源层，同一运行恢复前先核对原绑定，兼容性检查在补充消息和恢复事件之前。 | 1 | 2026-11-22 |
| 教训 | saved-questions-current-scope | 会话与常用问法分开持久化；模板只保存文字和参数，每次执行都重新检查身份与数据范围，名称编辑不能覆盖草稿，元数据搜索不访问业务源库。 | 1 | 2026-11-08 |
| 教训 | saved-view-single-snapshot | 保存经营视图只保存经校验的主题、稳定项目编号和实际图形设置；看板、明细和导出使用同一筛选快照，重开时按当前服务端授权读取缓存。修改名称不能重置筛选，不可用的已存项目不能静默改成全部。 | 1 | 2026-11-08 |
| 教训 | scope-count-phrase-binding | 范围总数只在城市名称与当前完整授权范围、账期和映射一致时认可；登记总数不能证明未返回项目的金额缺失或为零，派生数量须有独立证据。 | 1 | 2026-11-11 |
| 教训 | sealed-external-stage-source-binding | 调用方的外部阶段记录须通过唯一的原会话、调用者、阶段与记录映射到封存结论，分别绑定原记录和结论摘要，并保留原生核验与原来源摘录校验。 | 1 | 2026-12-02 |
| 教训 | sensor-signal-separate-freshness | 设备在线与门位信号分别保鲜；只用明确door字段判断开关，seq区分同秒变化并拒绝重放，离线或信号过期展示未知同时保留最后读数。 | 1 | 2026-11-06 |
| 教训 | snapshot-consumer-metadata-contract | 查询与驾驶舱只接受完整缓存元数据；状态摘要使用显式的较小合同，残缺数据按未命中回到原有查询保护，不伪装为业务错误。 | 1 | 2026-11-11 |
| 教训 | source-catalog-versus-agent-queryability | 评审问数数据底座时，把已登记源字段、实际接入覆盖、可执行口径分开核对；每个指标按运行时的实际粒度、期间和权限查询，并用结构化结果区分未接入、部分覆盖、空集和确证的零。 | 1 | 2026-11-20 |
| 教训 | source-gate-full-count-refused-use-windows | 受保护源库的闸门按估算扫描行数（EXPLAIN rows）拒绝全历史计数；估算可远大于实际（实测 88,704 估算对 5,071 实际），所以大表先按时间窗口计数，窗口按估算而不是实际切分；表里没有项目号索引时按主键游标分块。 | 1 | 2026-11-11 |
| 教训 | source-gated-long-window-needs-preaggregation | 数据源有执行时限、扫描上限、请求间隔和失败冷却时，近三个月以上的聚合问答不能现算：由后台分批预聚合到不淘汰、持久化的读模型实例，问答只读缓存，读模型与闸门锁分实例以免写满阻断闸门；增量刷新按数据老化分层（当前周常刷、近几周每天、更早每周或每月对账），更正窗口按实测更新滞后定，没有更新时间的表只能周期性重算；对账通过前标未对账 | 1 | 2026-11-10 |
| 教训 | sql-statement-error-not-source-outage | Agent只读查询应将可修正的SQL语句或数据类型错误与连接故障、过载分开处理，前者返回受控错误供模型改写，后者终止并保留已得证据，避免一次坏SQL熔断整个数据源或陷入重复取数。 | 1 | 2026-11-09 |
| 教训 | sqlite-metadata-blob-projection | SQLite 元数据查询必须显式投影并以实际取回的 BLOB 字节数验证；列表响应小不代表内存开销小，资源回归应同时记录合成数据规模、真实 HTTP 延迟、RSS 与并发边界。 | 1 | 2026-11-14 |
| 教训 | sse-cursor-presentation-lifetime | SSE 已消费游标的生命周期必须与对应会话的展示状态一致；手动重连可续传，离开会话清空展示后再返回则必须重放或同时恢复完整展示状态。 | 1 | 2026-11-11 |
| 教训 | static-subpath-on-shared-nginx-vhost | 在承载多个站点的共享 Nginx 上给已有域名加静态子路径：新 location 只用 alias、index、expires 不写 add_header，站点级安全响应头才继续继承；配置补丁由服务器按原文加片段生成并断言是纯插入，因为配置含代理令牌，本机不能拼新文件；事务带全局锁、原哈希校验、备份、nginx -t、重载和带域名的本机健康检查，失败自动恢复；重载后的健康检查必须重试几秒，新旧 worker 交接的瞬间会由旧配置返回 404，首次实测恰因此触发自动恢复，重试后通过；页面资源路径不以斜杠开头才能放在子路径下，并必须把无斜杠地址 301 到带斜杠地址；上线后把改前公网基线与改后逐项对比，内容指纹变化要用 Last-Modified 核对是否为他人同时发布。 | 2 | 2026-11-09 |
| 教训 | stopped-history-window-handoff | 停止回答的冻结覆盖账目与待交接状态分开保存；同会话同运行的授权终态确认后，历史窗口淘汰不能使已交接项再次成为恢复气泡。 | 1 | 2026-11-15 |
| 教训 | strict-audit-and-failure-xml | 精确配置审计同时核对键、数值类型与真实消费者；失败JUnit先处理XML合法字符，再转义，原始错误在JSON/log完整保留。 | 1 | 2026-11-15 |
| 教训 | strict-stream-response-lifecycle | 真实SSE首片段须在provider response尚未关闭的model_attempt区间内观测；严格协议错误不进入动作JSON纠正，只有瞬时HTTP或网络错误有界重试，已发布草稿重试递增revision并replace，旧脚本夹具要使用真实受控SSE。 | 1 | 2026-11-14 |
| 教训 | task-init-must-be-terminal-safe | 持久队列与缓存快路径的终态处理必须覆盖等待和初始化，等待后重新核验权限、语义身份、时效和取消；组合开关回归须涵盖事件版本合并。 | 1 | 2026-11-10 |
| 教训 | tech-plan-sources-need-capture-archives | 方案里从知识库继承的来源和 research --run 导入的合集，多数通不过正文归档校验；需要引用的官方原文用 luz-crawl capture 逐页采集后按归档目录登记，没有有效归档的继承来源改为未读，不计入已读。 | 2 | 2026-11-11 |
| 教训 | telemetry-contract-runtime-alert-chain | 检查日志与告警完整性时，逐项核对规范、事件登记、业务调用、采集存储、告警规则、通知路由与演练证据；JSON格式和测试通过不代表链路齐全，满队列还要用慢写入端验证业务线程不会同步阻塞。 | 1 | 2026-11-06 |
| 教训 | test-cache-explicit-cli-path | 测试缓存路径必须使用已安装工具实际支持的参数；仅设置未被项目配置消费的环境变量不证明缓存位置。区分运行结果缓存与转换模块缓存，用真实CLI解析和产物回读核验。 | 1 | 2026-11-15 |
| 教训 | test-clock-pin-fixed-scenarios | 测试用固定日期的场景（卡在 T0 购买）时，服务里没传时间参数的路径会读真实时钟：卡到期后用例变红，甚至因别的原因（卡已过期）而误通过。给整份测试加自动固定时钟的夹具，事件载荷与调用都带明确的时间，并断言失败的具体原因而不只是失败。 | 2 | 2026-11-06 |
| 教训 | test-time-source-deterministic | 测试里凡依赖真实流逝的时间（sleep、按运行年龄算的预算、随机抖动的下限、线程启动延迟、读取真实时钟的第二处代码），机器忙时会轮流偶发失败，单独跑能过、整套才红是典型症状：把时间来源换成可控的假时钟并固定随机数，按授予的预算或放行时刻断言确定值，不要靠放宽断言或加长 sleep；改完用 30 次重复加并行 CPU 占用（进程数超过核数）验证，并 grep 同一时钟的所有读取点。 | 1 | 2026-11-10 |
| 教训 | visible-citations-survive-render | 技术方案正文和表格的 [S#] 必须链接到准确书目，来源 ID 唯一；未读或无归档候选不能作为结论。渲染时保留事实引用、版本与限制，内部审批日志另存。正式 PDF 可引用外部报告，不用内部文件转指省略必要内容。 | 1 | 2026-11-08 |
| 教训 | voice-agent-cancellation-finalizer | 取消语音工具时清理任务登记必须先于可取消的连接关闭等待，避免已结束任务永久阻塞下一轮；参数错误和查询超时限制在当前轮。 | 1 | 2026-11-10 |
| 教训 | voice-agent-turn-isolation | 实时语音代理必须验证本轮语义、时钟和工具权限；同会话音频预填充造成旧问题污染时，将当前转录和有界上下文交给初始配置明确的独立回答会话。 | 2 | 2026-11-10 |
| 教训 | voice-service-before-probe | 恢复语音助手时先核对原来可用的完整链路与运行状态；仅做硬件握手的诊断服务不能替代对话后台。共用端口的服务切换须保留恢复入口，并验证识别、模型和音频输出。 | 1 | 2026-11-05 |
| 教训 | vue-array-props-bare-boolean-is-empty-string | Vue 用数组声明 props 时，模板里写裸布尔属性（<x managed>）传入的是空字符串，判断为假；对象声明 {type:Boolean} 才会转成 true，否则写 :managed="true"。给共享组件加开关后，必须在页面里实测开关真的生效 | 1 | 2026-11-10 |
| 教训 | weekly-report-totals-and-safe-export | 把整周报表接入既有客户跟进系统时，应单独保存逐类版本，明确整周总量覆盖规则；验证重复提交、旧版本冲突、权限隔离与导出原列映射，未提交分类留空。 | 1 | 2026-11-10 |
| 教训 | weknora-mm2h-faq-retrieval-citation-local | WeKnora第二家园本机试用：FAQ当前版本仅向量检索。313开发题中最小查询改写优于广泛改写和question_only索引；保留地区、年龄、阶段和币种，不把答案数值塞入查询。冻结新保留集后区分检索覆盖与实际引用支持度。 | 2 | 2026-11-29 |
| 教训 | wifi-versus-backend-reachability | Wi-Fi已连、服务端已登记、板内地址已更新和真实新心跳必须分别取证；另一台电脑报告写入后，先查服务端新心跳与接入日志，没有上报时收集板端安全串口输出再定位，不把写入完成当作连通。 | 2 | 2026-11-05 |
| 教训 | windows-bash-runner-positive-selection | Windows 脚本验收应显式选择真实 POSIX Bash，完整执行语法检查、干跑与缺少输入的拒绝测试；WSL 启动器不接受 Windows 路径时先做解释器单变量对照。 | 1 | 2026-11-15 |
| 教训 | windows-runtime-clean-dependencies | Windows干净环境须显式安装默认预览、测试和运行时区依赖，并确认实际Bash入口；全局环境通过不能替代按交付说明复现。 | 1 | 2026-11-11 |
| 教训 | workflow-chinese-single-html | 复用现有Vite工程时，单文件除入口脚本和CSS还要内嵌iframe、字体和商品图。中文示例按原项目词表转换，保护业务ID、选项键、金额与税率。 | 1 | 2026-11-28 |
| 教训 | workflow-entry-approval-atomic | Luz-Workflow 新单据办理复用同一原子账套事务；审批版本、关联库存快照、重复流水和持久化失败必须在提交前验证，回读同一记录并保留意见。 | 2 | 2026-11-27 |
| 教训 | workflow-source-preservation-audit | Luz-Workflow 原版核查要区分仓库 Git 清洁、换行归一后的内容一致和完整运行系统未改；宿主别名、空权限指令、演示数据及全局样式覆盖单独列出，遵守只读排查。 | 1 | 2026-11-28 |
| 教训 | workflow-upstream-environment-contract | Luz-Workflow 整页复用要同时接入原页面依赖的全局插件、字典、路由参数和子表接口；不改动上游业务源码，用适配层补齐并实测。 | 1 | 2026-11-28 |
| 教训 | xiaozhi-await-tool-cue | Agent Atlas 小智将首声与最终结果分别优化。独立问候直走实时语音模型，工具链并行播报简短确认，结果经过工具或资料核验后才播报。 | 1 | 2026-11-24 |
| 教训 | xiaozhi-qwen-realtime-cold-start | 在 D:\Codes\012XiaoZhi，Qwen Realtime 冷启动可能超过后台启动器的 90 秒门槛；超时后先检查进程、端口和 server.json 再重试，语音回环通过也不代表硬件已连接。 | 1 | 2026-11-30 |
| 教训 | xiaozhi-source-zip-secret-exclusion | 在 D:\Codes\012-HardwareDog 打包 XiaoZhi 语音后台时，按用户的体积上限限定到 main/xiaozhi-server 源码模块；先排除含非空密钥的配置，再扫描 ZIP 路径和凭据格式，保留源工作树不变。 | 2 | 2026-11-30 |
| 有效信息 | admission-test-shared-assertions | 连续扩充admission输入矩阵时共用窄执行/断言helper，保留每组名称和参数矩阵，以真实提交、依赖调用计数和持久问题验证合同。 | 1 | 2026-11-14 |
| 有效信息 | agent-foundation-pipeline | 智能体服务按 references/agent-foundation.md 的固定流水线实现：接入（SSE、排队、幂等）→ 输入护栏（先于主模型）→ 意图路由（规则→语义路由→小模型，置信度 0.75/0.5，低于阈值追问不猜）→ LangGraph 工作流 → 工具契约（Pydantic 参数与返回、副作用级别、超时、幂等键、错误三分类）→ 结构化输出（校验失败重试 1 次后降级）→ 记忆（检查点 + Store，可看可删）→ 知识库（上下文前缀、向量+BM25+RRF、权限预过滤、引用）→ 输出护栏与审批 → 追踪与评测回归；超时与上限统一见底座 §16 | 1 | 2026-10-29 |
| 有效信息 | browser-in-docker-handover | 容器内需人工验证的浏览器：Xvfb + 有界面 Chromium + x11vnc + noVNC，经应用自身登录的同源 WebSocket 代理暴露，shm 至少 1–2GB，--init，非 root + seccomp；WebRTC（n.eko）延迟低但需 UDP | 1 | 2026-10-28 |
| 有效信息 | chart-update-bench-sync-vs-complete | 比较图表库增量更新要同时测同步耗时和到完成时间：G2 与 Ant Design Plots 的渲染在异步任务里，同步耗时约 0.1 毫秒看不出代价；默认动画使到完成约 380 毫秒，关动画后 6 张图约 100 毫秒、20 张约 270-290 毫秒；ECharts setOption 同步约 1.2 毫秒每图。开发机合成数据、非线上，只比较量级。 | 1 | 2026-11-10 |
| 有效信息 | config-logging-standard | 配置文件与日志规范在 references/config-logging.md（卡 config-logging，规则 OPS-005、CONF-001~003、OBS-001~008）：网络与安全日志集中留存不少于 6 个月（网络安全法 2025 修正第二十三条）、个人信息处理记录 3 年、交易信息 3 年 | 1 | 2026-10-29 |
| 有效信息 | contract-as-merchant-key-for-agent-analytics | Agent 问数的商户主身份使用稳定 contract_key；铺位和门店只作为位置与历史映射对象，所有事实表先声明粒度再关联。 | 1 | 2026-11-16 |
| 有效信息 | crawl-arxiv-html-not-pdf-quote-check | 采集论文用 arxiv.org/html/编号 或 ar5iv 全文页：/pdf/ 与部分 abs 页取不到可核对正文，Medium、知乎、头条登录壳、政府与券商 PDF 同样取不到。写逐字摘录表时按来源网址子串加引文在归档正文中校验，同站点镜像统一发布方名称并排除镜像计数。 | 1 | 2026-11-10 |
| 有效信息 | finance-platform-release-validation | 发布验收要把健康检查、持久 SQLite 卷、独立迁移、秘密注入和登录后的业务链路放进同一份可复跑证据，构建通过不等于上线验证。 | 1 | 2026-11-12 |
| 有效信息 | fixed-city-scope-five-layer-enforcement | 把固定城市范围做成授权策略的一部分并在五层独立检查：授权策略、源库语句、镜像写入、Agent 查询、回答收尾；范围摘要进入缓存键前缀，范围变化使旧缓存整体失效；只靠前端过滤或提示词不可靠，并用注入测试证明。 | 1 | 2026-11-11 |
| 有效信息 | gateway-random-path-auth-request-upstream-name | 随机路径分享网关：用 Nginx auth_request 子请求询问应用，返回上游名与改写路径，再用 proxy_pass http://$变量 按名字引用已声明的 upstream 组转发（含 unix 套接字组）；授权结果在内容阶段求值，location 与内部转发不写端口数字，新增演示只改演示库。X-Accel-Redirect 官方文档未说明方法与请求体保留，不选。所有无效情形用同一页面与同一状态码防枚举。 | 1 | 2026-11-09 |
| 有效信息 | gateway-signed-ticket-for-self-rendered-pages | Nginx auth_request 网关授权后，由本服务自己渲染的页面（落地页、跳转、补斜杠）用服务端签名的 30 秒短时票据经授权响应头带出、再由 Nginx 原样下发给本服务；网关密钥只给授权子请求与失效页，不转发给任何上游，客户端自带的票据头被覆盖。票据的签发与校验已测，Nginx 的实际下发要在服务器上验证。 | 1 | 2026-11-09 |
| 有效信息 | gpu-inventory-20261105 | 本机有 NVIDIA GTX 1630 4GiB，但项目 .venv 是 torch 2.2.2+cpu、CUDA 不可用；云服务器 leyun-server 为 8 vCPU/30GiB，PCI 只有 Cirrus Logic 虚拟 VGA，无 nvidia-smi、ROCm 或 /dev/nvidia。 | 1 | 2026-11-05 |
| 有效信息 | gpu-realtime-api-boundary | 实时语音 API 桥接只转发设备音频和云端事件，不需要本机或云服务器 GPU；评估时必须分别核验硬件 GPU、当前推理后端和云 API 权限。 | 1 | 2026-11-05 |
| 有效信息 | gym-wechat-order-export | 002Gym经营订单的微信对账主键为已验签支付写入的Sale.payment_id，商户号取Sale.out_trade_no。按日期对账使用paid_at，组合付款只取微信部分的订单金额。 | 1 | 2026-12-02 |
| 有效信息 | hardware-reuse-evaluation-layers | 评估硬件仓库复用价值时，按固件运行时、后端服务、管理端、辅助服务和型号脚本分层，并把板级身份与编译产物列为不可直接跨型号复用项。 | 1 | 2026-11-16 |
| 有效信息 | highlight-false-positive-per-series | 重点或异常规则的误报要按序列而不是按点统计：纯噪声 60 点时 MAD>3.5 单点误报约 0.2% 但至少标出一点的序列约 9%；偏态数据不取对数几乎全部报警；周内周期不去季节性会把周末全标出；候选一多再叠加。上线前用历史数据影子运行校准阈值，并设业务实质性门槛和条数上限。合成模拟，非线上。 | 1 | 2026-11-10 |
| 有效信息 | luz-crawl-agent-browser-045-assessment | Luz-Crawl 浏览器能力评估：agent-browser v0.45.0 已采用原生 Rust，支持元素引用、跨域 iframe、拖拽与上传；宜经可选动作执行适配器整合，其 CDP 接口不能直接连接现有扩展桥。该结论来自官方正文与固定提交源码，尚未进行集成或性能实测。 | 1 | 2026-11-29 |
| 有效信息 | mirror-blobs-engine-loaded-readonly-sql | 小规模业务库镜像到持久化 Redis 时用分区压缩块加元数据水位线，api 启动装载到进程内只读 SQL 引擎，守卫与范围重写保留；金额用定点小数，比例由程序计算；引擎选型需先通过轮子、许可证与离线锁定门禁并保留回落方案。 | 1 | 2026-11-11 |
| 有效信息 | money-by-deterministic-rule-service | 绩效、提成、折扣、单据金额由规则服务用整数分与 Decimal、显式舍入、AST 白名单表达式确定性计算并留可复算快照；模型只取数、解释、复核，工具参数里不放身份字段。 | 1 | 2026-11-02 |
| 有效信息 | multistore-native-copy-verification | 验收本机多店小程序时，使用仅API地址不同的运行文件副本和独立无外呼库，明确指定原工程基础库版本；真实原生选择回调后检查实际重启页面栈和两店资产。自动化桥在销毁节点时可能丢响应，先调度真实处理函数返回桥，再等原生新页状态；不使用setData伪造业务结果。 | 1 | 2026-11-04 |
| 有效信息 | new-domain-check-authoritative-ns | 新域名上线前先直接查权威 NS 的 A/AAAA，并用随机子域名排除泛解析；返回 NXDOMAIN 时需用户在 DNS 控制台添加 A 记录，期间远程预检 domain_dns/domain_https 失败属预期，不应反复申请证书。 | 1 | 2026-11-05 |
| 有效信息 | node-nginx-stand-in-for-browser-e2e | 开发机没有 Nginx 时，用几十行 Node 按生产规则（auth_request 子请求、命名上游、失效页命名位置）写一个替身，让浏览器端到端走完整路径（外部地址、落地页、失效页、静态与代理上游、跳转），比只测应用接口更能发现联调缺口（本次发现：失效页多了标题、停用的演示在落地页被直接省略）；替身只证明 014 一侧的行为，不能代替服务器上的 nginx -t 与公网验证 | 1 | 2026-11-10 |
| 有效信息 | node24-argon2-builtin-password-hash | Node 自 v24.7.0 内置 crypto.argon2()；OWASP 密码存储首选 Argon2id（最低 19 MiB、迭代 2、并行 1），scrypt 仅在前者不可用时使用，所以 Node 24 项目的密码摘要直接用内置 Argon2id，不引入依赖。 | 1 | 2026-11-09 |
| 有效信息 | project-mode-handoff-dev-ops | 项目模式下 Dev 读项目状态根 data/client 的 features.json（FN 编号、规则、标签）、intake.json（客户确认或改写的逻辑与客户提供的资料）和 changes.json，用 project.py link/trace 登记落点；测试用 @pytest.mark.fn 标功能（backend/conftest.py 钩子写进 JUnit properties）；向 Luz-Ops 交 OpenAPI、JUnit、迁移与恢复演练、监控证据，passed 由 Ops 登记。 | 2 | 2026-11-05 |
| 有效信息 | project-state-root-and-deliver-root | 项目状态根是 Luz-Project 会话的 raw 目录（LUZ_PROJECT_ROOT 指向它），放 project.json、台账、事实与 Crawl 前置检索记录；project.json 的 deliver_root 是项目目录，成果写到它的 docs 与实现目录；没有 deliver_root 的旧项目成果仍写项目根；给一个路径找状态根，先看该路径下有无 project.json，否则按项目目录名到 Luz-Project 输出根找。 | 1 | 2026-11-05 |
| 有效信息 | purple-dog-ota-wlan-address | 紫狗配网时必须填写当前电脑WLAN可达地址；本机当前为192.168.16.61，OTA请求验证返回WebSocket ws://192.168.16.61:8000/xiaozhi/v1/，Panabit路由地址10.10.10.181不能给设备使用。 | 1 | 2026-11-18 |
| 有效信息 | qa-agent-latency-causes-honest-progress | 优化问数智能体前先按证据拆出结构性原因：模型轮次、数据源保护闸门并发与间隔、缓存键是否规范化、缓存容量与淘汰策略、事件传输方式；进度条百分比用阶段权重加计划步骤权重并保持单调，不按时间估算；没有基线实测前不承诺性能数字。 | 1 | 2026-11-09 |
| 有效信息 | readonly-connection-diagnosis | 接入问数智能体前，先用 Bearer 鉴权的模型列表与最小聊天探针确认 API，再用 MySQL TCP、登录、SHOW GRANTS 和 information_schema 盘点；全程只读并按 schema/table/column 记录可见范围。 | 1 | 2026-11-06 |
| 有效信息 | reasoning-model-intent-max-tokens | 用推理型模型做意图判定时 max_tokens 要给隐藏推理留余量，300 会被截断导致输出不合格 | 1 | 2026-10-29 |
| 有效信息 | research-fetch-tips-wechat-gov | 读微信官方文档：developers.weixin.qq.com 的小程序页面直接抓取只返回导航，在地址后加 .md 才取到正文（pay.weixin.qq.com 的 /doc/v3/merchant/<编号>.md 同样可取）；npc.gov.cn 抓取报 SSL 错误，法律原文改读 cac.gov.cn、gov.cn、samr.gov.cn；标准状态以 std.samr.gov.cn 与 openstd.samr.gov.cn 的状态字段为准；WebFetch 经小模型摘要，数字、日期、规则落地前回原页核对。 | 1 | 2026-11-02 |
| 有效信息 | retail-metrics-no-universal-threshold | 商业综合体租售比有（租金+物管费）/销售额、仅租金/销售额、英文占用成本率含公摊三种口径；合理区间随品类与阶段而变，国内可得区间多为单一专栏、国外为投资机构转述 ICSC，机构报告与协会标准正文多为表单或 PDF 难取。做指标字典先声明口径，阈值进后台经营设置由用户确认。 | 1 | 2026-11-10 |
| 有效信息 | rfc9457-problem-json-negotiated | 框架里错误默认是 {code, message, data} 信封；请求头 Accept: application/problem+json 时返回 RFC 9457 问题详情（type 用不必解析的 URN，status 与 HTTP 状态一致，扩展成员 code、retryable、trace_id、errors[pointer, detail]），两种形态错误码与状态一致，且都不泄露内部信息。 | 1 | 2026-11-02 |
| 有效信息 | rpa-json-output-identity-and-retry | RPA 分类任务应在 DeepSeek JSON 模式之外验证非空结果、输入行唯一归属、白名单和完整覆盖，未确认行保留待分类并可单独重试。 | 2 | 2026-11-30 |
| 有效信息 | rpa-web-collection-isolated-extension | 本项目网页采集在专用持久分区加载隔离扩展；搜索条目只记候选，正文、回执和人工验证续办分别核验。 | 1 | 2026-11-30 |
| 有效信息 | sag2-native-index-separate-jev | zleap-sag2 0.4.0 可使用原生 DataEngine 离线索引文本，但完整检索需要独立 JEV 决策服务；无配置应明确不可检索，不复用聊天模型密钥，也不把 BM25 候选称为完整 SAG2 结果。 | 1 | 2026-11-11 |
| 有效信息 | secret-files-owner-uid-no-group-rights | 宿主上容器用户的 GID 与某宿主组（且 Nginx 用户在该组）重号时，秘密文件不能用组权限授权：属主设为容器 UID、文件 0400、目录 0500、任何文件都不给组权限；上线检查写出回读命令（stat、find -perm /077、以 Nginx 用户 test -r、容器内 id、getent group）并留输出 | 1 | 2026-11-10 |
| 有效信息 | semantic-layer-evidence-vendor-vs-independent | 调研数据问答的语义层时把准确率证据分三档并标明强度：厂商自测（dbt、Snowflake、AtScale）、同行评议小样本（合成数据）、公开基准（BIRD、Spider 2.0 被审计出过半标注错误）；没有独立评测就写“未知”不外推。表很少时整表放入上下文、人工声明连接路径、先聚合后连接、生成后按声明校验。 | 1 | 2026-11-10 |
| 有效信息 | small-clinic-whatsapp-approval-friction | 小诊所开通 WhatsApp 的卡点是资料对不对得上而不是技术：注册证书、网站、招牌的名称写法要一致，号码要能收验证码，新账户每 24 小时只能主动联系 250 人，模板审核最长约 24 小时；Meta 企业验证和显示名称的官方原文页抓不到正文时，只能引第三方并写明。 | 1 | 2026-11-05 |
| 有效信息 | social-crawler-search-boundaries | 公开社媒检索应保留原词、拆成有限短语变体、从首轮标签只补搜一轮，并把详情失败、评论覆盖和停止原因作为证据输出。 | 1 | 2026-10-31 |
| 有效信息 | social-progress-status | 本地桥接状态适合展示真实采集阶段和停止原因，状态更新失败不影响采集结果。 | 1 | 2026-11-01 |
| 有效信息 | sqlite-nullable-column-for-new-account-kind | 给已有会话表增加“指向新账号表”的可空列（ALTER TABLE ADD COLUMN），管理员账号会话仍用原有角色值且原 CHECK 不变，旧版本镜像按旧列名插入与读取不受影响；升级测试把库退回旧形状（DROP INDEX、DROP COLUMN、DROP TABLE、删迁移记录）再打开，断言已有会话保留、旧语句仍能执行 | 1 | 2026-11-10 |
| 有效信息 | static-site-prelaunch-verify-before-dns | DNS 未生效时用 Playwright 的 --host-resolver-rules=MAP 域名 IP 配合 Basic Auth 凭据，或 curl/urllib 加 Host 头直连服务器，对线上做完整验证；发布前扫描相对资源要排除 JS 模板字符串（含 ${}）和 %23 页内锚点，否则会误报。 | 1 | 2026-11-05 |
| 有效信息 | subagent-research-digest-with-gaps | 大批量官方文档调研可并行交给子代理，要求只报读到的事实、逐页列出读不到或没写明的缺口；WebFetch 经小模型抽取，数值和引文落地前回原页核对，专题文档末尾如实写缺口。 | 2 | 2026-11-02 |
| 有效信息 | uptime-sample-registered-hardware-only | 在线率只对已登记真实硬件采样（有设备标识且非模拟）；待安装占位不采样，否则会显示成0%在线；在线口径复用卡片自身的在线判定，只看连接不看开合。 | 1 | 2026-11-09 |
| 有效信息 | visual-research-sources-and-route | 数据分析界面视觉调研：Carbon、GitLab Pajamas、Atlassian 的数据可视化颜色页与 NN/g、W3C 理解文档能用网址直读取得正文；公开营销首页的产品图延迟加载，整页截图常是空白，取图改用设计系统页与文档页；dataviz 校验器可检验分类色，现有图表六色未通过。 | 1 | 2026-11-10 |
| 有效信息 | whatsapp-booking-boundaries | 用 WhatsApp 做预约：Meta 平台条款声明平台不受 HIPAA 约束且不保证满足医疗行业保密要求，商业消息政策不许在法规禁止时收发健康信息和索要证件号、卡号；原生聊天内支付文档只覆盖印度和巴西，其他地区用网址按钮跳转支付服务商；预约表单用 Flows，提醒用实用型模板，AI 只做意图识别与问答，写操作由程序执行。 | 1 | 2026-11-04 |
| 有效信息 | whatsapp-provider-types | Meta 把 WhatsApp 服务商分为解决方案合作伙伴（有额度，替客户付 Meta 的费并向客户开账单）、技术代理（客户接入后自己绑付款方式付 Meta）和技术合作伙伴；账号和号码仍归客户，服务商只拿授权。比较服务商时先问它属于哪一类、消息费是否加价、表单能否使用、号码能否带走。 | 1 | 2026-11-05 |
<!-- NOTES_END -->

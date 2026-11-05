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
| 偏好 | base-then-custom-features | 方案页在结论之后先列这类系统的基础功能（逐项标注包含或不适用），再列本项目的定制功能，然后才是调研、设计和架构。 | 1 | 2026-10-28 |
| 偏好 | business-settings-in-admin | 商户日常调整的经营规则（退款手续费、储值扣减顺序、退券策略、补卡费、起送价、配送费）放后台“经营设置”：业务模块用 luzback.business 登记类型、范围、默认、能否按门店、风险；值存 business_settings；高风险键改前重新验证并写原因与审计；业务读到的值写进单据。运行参数才放配置文件 | 1 | 2026-10-30 |
| 偏好 | client-docs-pdf-self-contained | 交给用户、商户或客户的技术方案说明、用户协议、隐私政策、部署与运维说明是正式文档 PDF（封面、目录、一、（一）自动编号、标题无括号说明、每表有表题、全文黑白），每份写完整、不提及其他文件；HTML 只给开发看，项目模式 HTML 在 docs/02、PDF 在 docs/03；由 scripts/formal_doc.py 检查并经 Luz Design 排版导出。 | 1 | 2026-11-02 |
| 偏好 | configured-draw-outcomes-only | 抽奖转盘与通用提示严格按后台实际配置的奖项显示；未配置未中奖项时不自动补格或提示，真实抽奖结果仍如实呈现。 | 1 | 2026-11-04 |
| 偏好 | docs-concise | 项目使用说明只保留功能、作用和操作方法；作者、来源和重复背景留在许可或过程记录中。 | 1 | 2026-10-31 |
| 偏好 | draw-time-readable | 抽奖页日期与倒计时要清楚易读：用户反馈看不清时提高时间字号与字重，倒计时突出为大号数字，窄屏允许日期换行。 | 1 | 2026-11-04 |
| 偏好 | frontend-copy-from-backend | 小程序与 App 的文字提示和展示配置尽量由后端下发：每处文字一个文案键，后端存当前文案，安装包只带默认兜底；后台“文案与展示”页按页面实时维护、保存即生效；有些项存后端但不在后台展示（admin_visible 为否），开发经种子维护；实现在 23-app-settings（content.json、MP-006、ADMIN-005） | 1 | 2026-10-29 |
| 偏好 | home-draws-compact-unified | 首页抽奖卡只保留短摘要，全部抽奖共用开业活动样式和按活动ID打开的同一详情路径，完整规则放详情。 | 1 | 2026-11-04 |
| 偏好 | homepage-all-public-draws | 首页统一展示当前门店所有当前有效且可见的抽奖；业务期和展示期均须有效，未开始、已结束（含结束保留）、停用或后台隐藏的活动不显示。游客可浏览，沿用已有参与流程。 | 2 | 2026-11-04 |
| 偏好 | html-tab-icon-required | 每个生成的 HTML 页面都必须有贴合主题的标签页图标，不能空白：模板放 {{FAVICON}}，生成器调用 luz_shell.favicon_for_tokens(kind, tokens) 输出内联 SVG（主题主色线稿 + 浅色圆角底；技术方案=文档、规范=盾牌、知识库=书本、功能目录=宫格），新增页面类型时同步新增图标。 | 1 | 2026-10-28 |
| 偏好 | no-blue-focus-box | 文本框（输入、选择、文本域、可输入的组件库字段）获得焦点或被点击时严格禁止出现蓝色或主色选中框、外发光、粗描边与浏览器默认轮廓：聚焦只把 1 像素边加深到次要文字色；点击任何控件都不出现焦点框，键盘 Tab 到达才出现 2 像素中性轮廓；移动端关点按高亮；渲染后用 audit_rendered.py 的聚焦框检查与 check_document.py 的静态检查挡住 | 1 | 2026-11-04 |
| 偏好 | one-task-one-folder | 一个需求只建一个会话目录（skill输出/Luz-Dev/NNN-主题/，三位序号；根目录只有方案页 NNN-主题.html 和存放源文件与过程文件的 raw/）；后续修改用 revise 修订同一方案，只告诉用户一个要打开的 HTML。 | 2 | 2026-11-05 |
| 偏好 | output-layout-session-and-project | 产出写 skill输出/Luz-Dev/NNN-主题/：raw/ 存源文件与过程文件，与 raw 同级是汇总页（技术方案页即汇总页）；项目任务的方案页写进项目 docs/02-产品开发/NN-名称.html、代码写进项目实现目录，项目目录只放成果、不放任何过程文件；序号取现有最大号加一，旧的两位序号会话保留原样仍可读取。 | 1 | 2026-11-05 |
| 偏好 | photo-upload-no-size-limit | 照片与相册原图上传不限大小、不提示过大，前端不压缩：服务端处理成功后生成高质量原档与清晰度优先的副本（先缩尺寸、后降质量、去元数据），再删除原始上传；有对象存储时预签名直传、服务端异步处理，没有对象存储时上传入口单独放宽到防滥用上限；能换文件的合同与文档才限制大小并在选择前写明；上传参数由服务端下发 | 3 | 2026-10-29 |
| 偏好 | plan-approved-before-build | 任何代码、数据、配置或部署改动之前，技术方案必须得到用户明确批准；批准绑定方案内容哈希，内容变化后要重新提交、重新批准。 | 1 | 2026-10-28 |
| 偏好 | preserve-live-store-data | 已有系统增加门店时只增加授权表和新店记录，不迁移、复制或重算原门店资产与设备绑定；发布前后用摘要核对。 | 1 | 2026-11-04 |
| 偏好 | process-info-off-page | 页面只放内容；来源与调研统计、审批状态与哈希、修订记录、时间戳、文件路径留在 raw/plan.json 和对话里，待决问题在对话里直接问用户。 | 1 | 2026-10-28 |
| 偏好 | purchase-rules | 购买规则跟着商品或活动走、后台维护：起售、单笔上限、周期件数与次数限购、共享键、门店范围、手机号维度、新客专享、退款退回、超出部分按原价（over_limit=regular_price 拆成活动价行与原价行，原价行不计名额）；订单模块同事务条件自增计数（order_purchase_quotas）（patterns/purchase-rules.md，ORDER-011/012、MKT-006） | 2 | 2026-10-30 |
| 偏好 | reading-page-check-document | 方案页、规范页和知识库页按 Luz Design 阅读页规则生成：标题在首行、无应用外壳、文字层级取 md-type 块（桌面正文 18、手机 16，一到六级标题），并通过 Luz Design 的 check_document.py，有 ERROR 不能提交 | 2 | 2026-11-04 |
| 偏好 | reading-page-md-hierarchy | 阅读型网页（方案页、规范页、知识库页、文章页）的文字层级做成 Markdown 渲染的样子：桌面正文 18、手机 16；一级标题 36/28，二级 28/24 且标题下一道细线，三级 22/20，四级 18/16，表格 16/14，辅助 14；样式母本是 Luz-Design 的 references/md-type.css，css 里夹在 luz-md-type 两行注释之间，用 sync_md_type.py 同步，生成页要重新生成 | 1 | 2026-11-04 |
| 偏好 | real-backend-data-only | 生产页面只显示真实后端数据；原型里的模拟数据、DEMO 数据和 mock 引用必须全部换成接口数据。 | 1 | 2026-10-28 |
| 偏好 | remote-config-hot-update | 运行参数（上传上限、超时、轮询间隔、限流、功能开关、最低可用版本、智能体上限、日志级别）写在代码仓库的配置文件（config/runtime/*.toml）里由服务端热加载，不在后台展示、不做配置中心页面；改文件走评审，回滚是还原提交；经营内容（营业时间、起送价、公告）仍在后台 | 2 | 2026-10-29 |
| 教训 | agent-supplement-idempotency | 执行中的补充消息复用同一 Job，request_id 幂等且只扣一次额度，重规划保留来源和证据。 | 2 | 2026-10-30 |
| 教训 | audit-by-requirements-parallel | 按历次需求做全面审查时，先把用户原话整理成编号清单，再按模块分给只读审查代理逐条找证据；整改按文件归属分给不同代理并行，后端口径与测试由主会话统一，最后整体回归 | 1 | 2026-10-29 |
| 教训 | backend-spec-follows-ui-contract-names | 后端规范与界面规范并行编写时，先读对方成稿再对齐事件名、字段名、错误码和路径，以界面契约的名字为准，差异和缺口显式列成对口表而不是各写各的。 | 1 | 2026-11-02 |
| 教训 | campaign-description-and-gate-must-match | 活动文案不等于参与资格：核验时同时读取线上资格开关与服务端参与入口，区分仅付款、实际入场使用和每人次数，发现文案与约束不一致时明确报告。 | 1 | 2026-11-04 |
| 教训 | campaign-visibility-separate-from-eligibility | 排查活动不显示时分别核验宣传可见、业务起止、当前门店、奖品库存、本人资格与入口路由；后台保存成功不等于会员端应显示，日期以服务端时钟为准。 | 2 | 2026-11-04 |
| 教训 | card-size-limits-split-cards | 规则卡的规则文本要在 8–35 KB 之间、SKILL.md 不超过 40000 字符：新增大篇幅参考页时拆成新卡（接口与数据建模、给用户的正式文档各一张）并把默认选卡逻辑与测试一起改，不把所有内容塞进已有卡；cards.json 用单行 section 格式，改完跑 context.py check 与 tests。 | 1 | 2026-11-02 |
| 教训 | check-document-digest-words | 方案页、规范页、模块详设与知识库页会被 check_document 拦下“哈希”“SHA-256”“sha256”这类来源元数据词：页面文字写“内容摘要”，口令类写“口令摘要”或“密码比对”；只给代理读的 md 参考文档不经检查可保留 | 2 | 2026-10-29 |
| 教训 | cloud-interlock-local-veto | 评估云端统一控制本地门控设备时，先确认本地设备在识别通过后是否自己动作；云端无法否决的路径必须由本地硬件互锁兜底，云端只做策略与确认，并用门磁等反馈闭环；上线运营中的系统先做只读影子上报，不要先登记成会改变放行行为的设备类型。 | 1 | 2026-11-03 |
| 教训 | delivery-mark-only-evidenced | 核对表只把有测试或实测证据的条目标为完成，运维类（恢复演练、HTTPS、回滚、日志、限流）未做就保持计划中并在交付时列为缺口 | 1 | 2026-10-28 |
| 教训 | design-revision-plan-revision | 已批准的设计会话改版（新增页面、动作或事件名）后，先对照绑定表与后端接口列出缺口，写成方案修订：新接口逐个对应动作编号、数据变更、前端改版做法与测试，再请用户批准；不要沿用上一版批准直接开发 | 1 | 2026-10-29 |
| 教训 | development-upload-runtime-hashes | 小程序开发版重新上传前后核对实际运行文件摘要，保留官方平台回执；只有版本号变化时复用已完成的功能验证，不重复部署后端。 | 1 | 2026-11-04 |
| 教训 | draw-reclaim-current-person-and-terminal-state | 历史未入场补核与未来付费资格分别定义；处置锁内按同号关联和可信入场当前读，保留中奖事实；自动发奖迟到失败不能覆盖已收回终态，统计与有效库存同源。 | 1 | 2026-11-04 |
| 教训 | element-plus-popper-scoped-style | Element Plus 下拉、弹层内容挂在 body 下，Vue scoped 样式不生效：弹层内自定义样式放进非 scoped 样式块并加专属类名 | 1 | 2026-10-29 |
| 教训 | existing-system-auth-review | 给已有系统补账号体系时，先建 review 方案对照 AUTH/AUTHZ/ADMIN 规则：用户名不存在也做同耗时比对、注册按来源限流防刷额度、附件等上传物核对归属、锁定提示剩余时间 | 1 | 2026-10-28 |
| 教训 | flow-config-only-narrows | 后台可配置的流程、计划、预警策略只能收窄不能放宽：身份、审批门、上限由程序强制，并在发布时校验；write_high 必经审批用“去掉审批节点后仍可达”做静态检查。 | 1 | 2026-11-02 |
| 教训 | formal-doc-figures-driver | Luz-Design 的 Word 生成器没有图片块：在自己的驱动里替换 make_docx.build，每次生成 Word 后把占位段落换成居中图片和图题，版面排版轮次才看得到图；图宽不超过版心，图中文字不小于 10.5 磅，黑白，框内文字用短句避免溢出。 | 1 | 2026-11-04 |
| 教训 | frontend-public-api-native-verification | 前端上传、新接口部署与真实原生节点显示分别取证；截图超时独立记录，不冒称手机视觉验收。 | 1 | 2026-11-04 |
| 教训 | generalize-draw-eligibility-and-results | 将专属活动页通用化时必须按活动ID读取完整规则和本人资格，不沿用开业购卡假设；覆盖多次参与、积分确认、未中奖动画落点及成功后活动隐藏的结果保留。 | 1 | 2026-11-04 |
| 教训 | hide-mechanism-from-members | 会员可见的通行记录与提示不要暴露门禁判定方式（鱼眼人数、单人、门斗、门锁反馈等）；已上线的旧客户端无法立刻更新时，在后端会员视图置空这些字段，同时保留客户端判断结果所需的字段，旧版随后端发布即生效 | 1 | 2026-10-29 |
| 教训 | in-process-concurrency-single-instance | 智能体平台的执行位、并发计数与熔断器状态放在进程内时只适用于单实例部署；多实例需要把这些状态移到数据库或缓存 | 1 | 2026-10-29 |
| 教训 | llm-batch-size-real-run | 把多次模型调用合成一批时，批大小要用真实链路定：结构化输出每条带多个字段时，一批 40 条会超出输出上限且单批耗时两分钟以上，20 条稳定；超长时把该批对半拆开重试，不丢数据 | 1 | 2026-10-29 |
| 教训 | luzcrawl-current-binding | 集成LuzCrawl时应核对运行时版本、扩展实际加载目录与已连接浏览器；自动选择不能沿用离线配置，站点目录优先读取data/catalog.json并兼容旧路径。 | 1 | 2026-10-31 |
| 教训 | more-sources-need-read-priority | 获客类系统扩充数据源后，结果数受阅读原文名额限制而非检索；同一公告应优先读官方平台原文，聚合站转载正文常删减、核验率低 | 1 | 2026-10-29 |
| 教训 | multistore-context-revision | 切换门店应绑定账号、门店和递增代次，读文件等本地异步也必须在发请求前复核；往返切换不能让旧结果重新有效。 | 1 | 2026-11-04 |
| 教训 | online-preservation-business-drift | 发布前后逐行摘要变化必须先按字段与审计时间解释真实在途业务；FLOAT恢复精度差须用原在线摘要排除误报，不覆盖线上事实或悄悄重建基线。 | 1 | 2026-11-04 |
| 教训 | optimize-from-data-evidence | 给已有系统列优化方向前，先查数据库各字段的填充率、评分与状态分布、最近几次任务的分阶段调用次数与用时，再按证据排优先级写进方案输入，不凭印象列清单 | 1 | 2026-10-29 |
| 教训 | permission-aware-cache-key | 按权限过滤的结果（知识检索、规则配置读取）做缓存时，缓存键必须带权限签名，否则高权限用户的结果会被低权限用户命中；文档下线或改权限要清缓存。 | 1 | 2026-11-02 |
| 教训 | plan-spec-sync-readd | spec --file 会按方案模块重新同步库内详设，替换自定义详设后要再逐个 spec --remove 不适用的库内详设并确认 moduleSpecs | 2 | 2026-10-29 |
| 教训 | preflight-crawl-before-dev | 技术方案与开发入口必须先绑定可核验 Crawl 正文、manifest 和哈希；来源缺失或证据漂移时阻断，不以路径字符串代替阅读证据。 | 1 | 2026-11-02 |
| 教训 | prod-data-cleanup-transaction | 删除生产数据：先可恢复备份，只读清点全部外键引用与流水和余额一致性，按明确ID清单写单事务脚本，每步ROW_COUNT与清点数比对、不一致时用必然报错的子查询让会话中断回滚，先以ROLLBACK演练再COMMIT，事后核对余额与流水一致、无悬空引用 | 1 | 2026-10-30 |
| 教训 | revise-before-fix-in-e2e | 真实链路验证中发现的缺陷也要先修订方案并经用户确认，再改代码和推送；不要先推送再补修订 | 1 | 2026-10-29 |
| 教训 | scheduler-correctness-not-from-locks | 多实例调度的正确性靠触发记录唯一约束、条件更新、幂等键和围栏令牌，分布式锁只当效率优化；租约过期后旧持有者仍可能写入。 | 1 | 2026-11-02 |
| 教训 | spec-contradictions-to-align | Luz-Dev 自己的规范之间有互相矛盾处，已列在 Luz-Project 的 references/baseline/CONFLICTS.md：HSTS 年限、网关与应用限流数值、Redis 用途与 CACHE-002、MySQL 备份迁移并发无做法、导出阈值与格式、文档上传上限、模块说明与 module-specs 的路径表名状态不一致等；改 Luz-Dev 规范时以已实现的 MODULE.md 为准并逐项对齐。 | 1 | 2026-11-03 |
| 教训 | standards-rule-id-format | standards.json 的规则编号必须是 前缀-三位数字（如 AGENT-002），build_standards.py 用 ^[A-Z]+-\d{3}$ 校验；AGENT-SSE-001 这类分段编号会被拒，主题写进标题而不是编号 | 1 | 2026-10-29 |
| 教训 | store-close-all-entrances | 门店停业不能只拦新建订单：已建待付单的调起支付（外呼前后各复核一次营业状态）、已授权未通过的入场会话、抽奖都要拦；已调起并付款的回调照常成交，物理退出不拦 | 1 | 2026-10-29 |
| 教训 | test-clock-pin-fixed-scenarios | 测试用固定日期的场景（卡在 T0 购买）时，服务里没传时间参数的路径会读真实时钟：卡到期后用例变红，甚至因别的原因（卡已过期）而误通过。给整份测试加自动固定时钟的夹具，事件载荷与调用都带明确的时间，并断言失败的具体原因而不只是失败。 | 1 | 2026-11-02 |
| 教训 | tls-guidance-moved-to-tlsref | Mozilla SSL 配置生成器已迁到 TLSRef，Server-Side TLS 指南 6.0 的 Intermediate 不再有 DHE 套件与 DH 参数；Let's Encrypt 默认有效期 2027-02-10 起 64 天、2028-02-16 起 45 天：续期按 ARI 或寿命约 2/3 处，证书到期告警阈值要低于续期点。 | 1 | 2026-11-02 |
| 教训 | two-page-brief-fit | 做 2 页简报时不要封面和目录；不超过 8 行的表整表不拆页，会把前一页留半页空白，所以先把表格每格压到两三行、表格放在章节靠前位置，再把篇幅压到约 2 页，并逐页渲染核对。 | 1 | 2026-11-04 |
| 有效信息 | agent-foundation-pipeline | 智能体服务按 references/agent-foundation.md 的固定流水线实现：接入（SSE、排队、幂等）→ 输入护栏（先于主模型）→ 意图路由（规则→语义路由→小模型，置信度 0.75/0.5，低于阈值追问不猜）→ LangGraph 工作流 → 工具契约（Pydantic 参数与返回、副作用级别、超时、幂等键、错误三分类）→ 结构化输出（校验失败重试 1 次后降级）→ 记忆（检查点 + Store，可看可删）→ 知识库（上下文前缀、向量+BM25+RRF、权限预过滤、引用）→ 输出护栏与审批 → 追踪与评测回归；超时与上限统一见底座 §16 | 1 | 2026-10-29 |
| 有效信息 | browser-in-docker-handover | 容器内需人工验证的浏览器：Xvfb + 有界面 Chromium + x11vnc + noVNC，经应用自身登录的同源 WebSocket 代理暴露，shm 至少 1–2GB，--init，非 root + seccomp；WebRTC（n.eko）延迟低但需 UDP | 1 | 2026-10-28 |
| 有效信息 | config-logging-standard | 配置文件与日志规范在 references/config-logging.md（卡 config-logging，规则 OPS-005、CONF-001~003、OBS-001~008）：网络与安全日志集中留存不少于 6 个月（网络安全法 2025 修正第二十三条）、个人信息处理记录 3 年、交易信息 3 年 | 1 | 2026-10-29 |
| 有效信息 | money-by-deterministic-rule-service | 绩效、提成、折扣、单据金额由规则服务用整数分与 Decimal、显式舍入、AST 白名单表达式确定性计算并留可复算快照；模型只取数、解释、复核，工具参数里不放身份字段。 | 1 | 2026-11-02 |
| 有效信息 | multistore-native-copy-verification | 验收本机多店小程序时，使用仅API地址不同的运行文件副本和独立无外呼库，明确指定原工程基础库版本；真实原生选择回调后检查实际重启页面栈和两店资产。自动化桥在销毁节点时可能丢响应，先调度真实处理函数返回桥，再等原生新页状态；不使用setData伪造业务结果。 | 1 | 2026-11-04 |
| 有效信息 | project-mode-handoff-dev-ops | 项目模式下 Dev 读项目状态根 data/client 的 features.json（FN 编号、规则、标签）、intake.json（客户确认或改写的逻辑与客户提供的资料）和 changes.json，用 project.py link/trace 登记落点；测试用 @pytest.mark.fn 标功能（backend/conftest.py 钩子写进 JUnit properties）；向 Luz-Ops 交 OpenAPI、JUnit、迁移与恢复演练、监控证据，passed 由 Ops 登记。 | 2 | 2026-11-05 |
| 有效信息 | project-state-root-and-deliver-root | 项目状态根是 Luz-Project 会话的 raw 目录（LUZ_PROJECT_ROOT 指向它），放 project.json、台账、事实与 Crawl 前置检索记录；project.json 的 deliver_root 是项目目录，成果写到它的 docs 与实现目录；没有 deliver_root 的旧项目成果仍写项目根；给一个路径找状态根，先看该路径下有无 project.json，否则按项目目录名到 Luz-Project 输出根找。 | 1 | 2026-11-05 |
| 有效信息 | reasoning-model-intent-max-tokens | 用推理型模型做意图判定时 max_tokens 要给隐藏推理留余量，300 会被截断导致输出不合格 | 1 | 2026-10-29 |
| 有效信息 | research-fetch-tips-wechat-gov | 读微信官方文档：developers.weixin.qq.com 的小程序页面直接抓取只返回导航，在地址后加 .md 才取到正文（pay.weixin.qq.com 的 /doc/v3/merchant/<编号>.md 同样可取）；npc.gov.cn 抓取报 SSL 错误，法律原文改读 cac.gov.cn、gov.cn、samr.gov.cn；标准状态以 std.samr.gov.cn 与 openstd.samr.gov.cn 的状态字段为准；WebFetch 经小模型摘要，数字、日期、规则落地前回原页核对。 | 1 | 2026-11-02 |
| 有效信息 | rfc9457-problem-json-negotiated | 框架里错误默认是 {code, message, data} 信封；请求头 Accept: application/problem+json 时返回 RFC 9457 问题详情（type 用不必解析的 URN，status 与 HTTP 状态一致，扩展成员 code、retryable、trace_id、errors[pointer, detail]），两种形态错误码与状态一致，且都不泄露内部信息。 | 1 | 2026-11-02 |
| 有效信息 | social-crawler-search-boundaries | 公开社媒检索应保留原词、拆成有限短语变体、从首轮标签只补搜一轮，并把详情失败、评论覆盖和停止原因作为证据输出。 | 1 | 2026-10-31 |
| 有效信息 | social-progress-status | 本地桥接状态适合展示真实采集阶段和停止原因，状态更新失败不影响采集结果。 | 1 | 2026-11-01 |
| 有效信息 | subagent-research-digest-with-gaps | 大批量官方文档调研可并行交给子代理，要求只报读到的事实、逐页列出读不到或没写明的缺口；WebFetch 经小模型抽取，数值和引文落地前回原页核对，专题文档末尾如实写缺口。 | 2 | 2026-11-02 |
| 有效信息 | whatsapp-booking-boundaries | 用 WhatsApp 做预约：Meta 平台条款声明平台不受 HIPAA 约束且不保证满足医疗行业保密要求，商业消息政策不许在法规禁止时收发健康信息和索要证件号、卡号；原生聊天内支付文档只覆盖印度和巴西，其他地区用网址按钮跳转支付服务商；预约表单用 Flows，提醒用实用型模板，AI 只做意图识别与问答，写操作由程序执行。 | 1 | 2026-11-04 |
<!-- NOTES_END -->

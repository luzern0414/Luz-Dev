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
| 偏好 | 017-general-agent-contract-20261113 | 项目D:/Codes/017-OpsPlatform本轮要求：深圳北站权限和已审业务公式保留；真实SSE首增量、客户端立即停止及后台取消，按会话持久FIFO与同键同载荷幂等；记忆真实读取且按owner/session/权限隔离，通用只读工具与业务证据链分开，停止/失败保留并暂停本会话待发送项；不重复审已通过SQL，不覆盖source-baseline。 | 1 | 2026-11-13 |
| 偏好 | admin-version-info | 后台显示版本信息：侧栏底部写前后端版本，点开看上线日期、运行环境与更新说明；测试环境顶栏加标识；发现新版本提示刷新但不丢草稿；版本元素类名带 version，检查器按产品内容处理 | 1 | 2026-10-29 |
| 偏好 | agent-final-review-repair-handoff | 完整审阅的必要修复由唯一实现者统一处理，保留原失败及before；修复者只运行受影响组合和helper控制，封存被测源码与完整差异后停写，独立复审和最终全量、发布由主执行者完成。 | 2 | 2026-11-15 |
| 偏好 | agent-model-decides-program-runs | 智能体开发：模型只做决策，程序控制运行；死循环最简单直接限制执行轮次，超过直接报错；工具分级：单一结果工具执行后不再传它的工具定义、权限禁止再调，多种结果工具写清边界；工具参数错误不只回错误信息，要回当前参数、错误原因和怎么改 | 1 | 2026-10-29 |
| 偏好 | agent-must-use-sse | 智能体必须用 SSE 推送回复、阶段与步骤进度、各段耗时、排队位置、审批请求和错误，不轮询、不整段返回；必须有排队等待（并发上限、排队位置与预计时间、队列满 429 加 Retry-After）、防重复提交（client_message_id 幂等）和防失败（只对瞬时错误退避重试、熔断降级、断线续传、断点续跑、保留部分结果、可取消、运行上限），只认终止事件为结束 | 1 | 2026-10-29 |
| 偏好 | base-then-custom-features | 方案页在结论之后先列这类系统的基础功能（逐项标注包含或不适用），再列本项目的定制功能，然后才是调研、设计和架构。 | 1 | 2026-10-28 |
| 偏好 | business-settings-in-admin | 商户日常调整的经营规则（退款手续费、储值扣减顺序、退券策略、补卡费、起送价、配送费）放后台“经营设置”：业务模块用 luzback.business 登记类型、范围、默认、能否按门店、风险；值存 business_settings；高风险键改前重新验证并写原因与审计；业务读到的值写进单据。运行参数才放配置文件 | 1 | 2026-10-30 |
| 偏好 | cage-iwan-independent-host-egress | Cage 接入 iWAN 项目需明确区分 Cage 的专用出口与宿主机普通上网出口；用户关注独立连接、与宿主机网络不同。三项都经隧道的出口一致测试不能当作宿主机隔离验证，宿主机默认路由未变也不能代表其他目标路由未受影响。 | 1 | 2026-11-16 |
| 偏好 | cage-iwan-native-connection-scope | Cage 接入 iWAN 项目的目标是在 Cage 内填写服务器、端口、用户名、密码并由 Cage 管理连接；不用 Verge、Computer Use，不把手工桥接脚本当作最终交互。用户已授权读取指定本地配置并进行真实连接联调；联调通过不等于原生四字段功能已经实现。 | 2 | 2026-11-16 |
| 偏好 | chinese-first-readable-content | 说明、报告和界面文案尽量使用中文；代码、字段、命令、路径、固定协议值、必要专名及核对用原文保留原样。必要缩写首次解释中文含义，不无故中英文夹杂。 | 1 | 2026-11-07 |
| 偏好 | client-docs-pdf-self-contained | 交给用户、商户或客户的技术方案说明、用户协议、隐私政策、部署与运维说明是正式文档 PDF（封面、目录、一、（一）自动编号、标题无括号说明、每表有表题、全文黑白），每份写完整、不提及其他文件；HTML 只给开发看，项目模式 HTML 在 docs/02、PDF 在 docs/03；由 scripts/formal_doc.py 检查并经 Luz Design 排版导出。 | 1 | 2026-11-02 |
| 偏好 | configured-draw-outcomes-only | 抽奖转盘与通用提示严格按后台实际配置的奖项显示；未配置未中奖项时不自动补格或提示，真实抽奖结果仍如实呈现。 | 1 | 2026-11-04 |
| 偏好 | demokit-daily-one-customer-enter | DemoKit日报每次只提交一个客户，日期在三个业务Tab上方；老客户资料紧凑只读，新客户标签输入同行，手机首屏至少五个字段；Enter逐字段前进、末项保存，制作数量直接手填，输入框空白无建议提示。 | 1 | 2026-11-18 |
| 偏好 | demokit-developer-manager-scope | DemoKit开发者拥有最高全权限；开发者给不同管理员分配模块、销售账号及可同时限制的业务线；销售只读写本人数据，布局与登录续租不得提升授权。 | 1 | 2026-11-18 |
| 偏好 | demokit-link-lifecycle-only | DemoKit只有链接超过设定期限，或者下架撤销，才能失效；未登录、登录过期、临时票据和服务错误必须使用各自的恢复提示。 | 1 | 2026-11-13 |
| 偏好 | demokit-login-and-demo-release | DemoKit 主地址先验登录，公开演示由条目签发独立永久链接。演示发布以 README 的清单、目标检查、登记和访客验收步骤为准。 | 1 | 2026-11-18 |
| 偏好 | demokit-permanent-catalog-share | DemoKit 演示地址永久有效，可直接分享。换链与下架由演示库操作，访问不归到销售账号。 | 2 | 2026-11-18 |
| 偏好 | demokit-ports-single-source-server-loopback | 同一族服务的端口要固定、统一并预留连续端口段：只在 config.toml 的端口表手写一次，Nginx 上游命名块与 Compose 变量由它生成，location 与内部转发只引用上游名；端口登记表写明服务、协议、绑定地址、健康检查、负责方与 ss -lnt 校验；所有端口都在服务器的 127.0.0.1（仅服务器内部可达），开发机端口单独登记；文字里不用“本机”一词。 | 1 | 2026-11-09 |
| 偏好 | demokit-public-share-no-login | 对外生成的演示分享链接必须让接收者在未登录状态直接访问。内部演示入口和对外分享入口应清晰区分，并核验进入产品后继续保留公开分享路径。 | 1 | 2026-11-15 |
| 偏好 | demokit-responsive-layout-preview | DemoKit需按窗口大小自动切换桌面与手机布局，并在桌面我的页面提供切换为移动端及恢复自动布局；切换和刷新保留调试选择、身份、权限、日期、业务标签和草稿。 | 1 | 2026-11-18 |
| 偏好 | demokit-wms-prefilled-demo-login | DemoKit 中 ModernWMS 与易软通 OpenWMS 保留原登录页，预填各自演示账号和密码，供访客点击登录后查询样例。 | 2 | 2026-11-18 |
| 偏好 | direct-production-release-confirmation | 002Gym 用户明确要求确认后直接上线；若当前版本已在线，先做公网只读核验并避免重复部署。 | 1 | 2026-11-18 |
| 偏好 | docs-concise | 项目使用说明只保留功能、作用和操作方法；作者、来源和重复背景留在许可或过程记录中。 | 1 | 2026-10-31 |
| 偏好 | draw-time-readable | 抽奖页日期与倒计时要清楚易读：用户反馈看不清时提高时间字号与字重，倒计时突出为大号数字，窄屏允许日期换行。 | 1 | 2026-11-04 |
| 偏好 | empty-result-cache-five-minutes | 缓存空结果：只有查询成功且明确返回零行才缓存，有效期 5 分钟（独立于非空结果的有效期、不得延长、无陈旧期）；查询失败、超时、被闸门拒绝、数据源错误一律不缓存，也不写失败标记；由独立开关控制，关闭时与之前一致；冷问题提速若要换模型或加调用，先让用户决定，默认只靠缓存与预热 | 1 | 2026-11-09 |
| 偏好 | frontend-copy-from-backend | 小程序与 App 的文字提示和展示配置尽量由后端下发：每处文字一个文案键，后端存当前文案，安装包只带默认兜底；后台“文案与展示”页按页面实时维护、保存即生效；有些项存后端但不在后台展示（admin_visible 为否），开发经种子维护；实现在 23-app-settings（content.json、MP-006、ADMIN-005） | 1 | 2026-10-29 |
| 偏好 | gym-entry-two-per-first-window | 次卡和周期卡按同一人同店首次成功入场起算30分钟，最多成功入场2次；第二次不延长，满30分钟后下一次成功入场重开窗口，次卡每次仍扣1次。 | 1 | 2026-11-13 |
| 偏好 | gym-probe-card-no-inline-edit | Gym后台门禁页探测卡不提供页内编辑设备名或MAC的入口，用户明确要求删除；安装资料由后端接口与运维流程维护。 | 1 | 2026-11-09 |
| 偏好 | gym-viewer-is-readonly-backoffice | 002Gym 的访客账号指后台只读访客：只登录后台、只看被授权门店、手机号脱敏、所有写操作不可用；小程序不提供访客。 | 2 | 2026-11-11 |
| 偏好 | hardware-console-readonly-direct-touch | 用户展示的语音智控台仅供查看，未经明确要求不得保存其配置；当前硬件交互优先改项目自有适配层，点屏幕后直接对话。 | 1 | 2026-11-05 |
| 偏好 | hardwaredog-single-concurrency | 紫狗硬件续接会话仅允许一个并发；由主代理串行操作，停止子代理，硬件脚本运行期间只等待该脚本终态。 | 1 | 2026-11-16 |
| 偏好 | home-draws-compact-unified | 首页抽奖卡只保留短摘要，全部抽奖共用开业活动样式和按活动ID打开的同一详情路径，完整规则放详情。 | 1 | 2026-11-04 |
| 偏好 | homepage-all-public-draws | 首页统一展示当前门店所有当前有效且可见的抽奖；业务期和展示期均须有效，未开始、已结束（含结束保留）、停用或后台隐藏的活动不显示。游客可浏览，沿用已有参与流程。 | 2 | 2026-11-04 |
| 偏好 | html-tab-icon-required | 每个生成的 HTML 页面都有贴合主题的实心页签图标，不留空白：主色圆角底加白色图形，不规定颜色；新增页面类型时同步新增图标 | 2 | 2026-11-11 |
| 偏好 | invalid-link-friendly-page-and-unified-catalog | 分享链接与旧入口失效时统一显示友好中文页“链接已失效，请联系销售”，不出现状态码数字，同页同状态码；演示库是唯一事实来源，对外地址、目标类型与目标配置只在后台维护，新增演示不改 Nginx；已上线的生产系统不改动，只做 302 跳转并如实写明限时只约束链接本身。 | 1 | 2026-11-09 |
| 偏好 | luz-research-according-to-request | 普通代码修改、直观问题和给定材料可用本地依据，明确搜网或外部信息缺口时才联网。生成器需要阶段记录时使用本地预检和检查。 | 1 | 2026-11-18 |
| 偏好 | mes-demokit-full-twin-share | 018-MES 发布目标是本地 5188 的完整孪生页，必须保留左侧模块栏，更新 DemoKit 原总装车间孪生驾驶舱条目并在前端显示、支持分享。 | 1 | 2026-11-11 |
| 偏好 | no-blue-focus-box | 文本框（输入、选择、文本域、可输入的组件库字段）获得焦点或被点击时严格禁止出现蓝色或主色选中框、外发光、粗描边与浏览器默认轮廓：聚焦只把 1 像素边加深到次要文字色；点击任何控件都不出现焦点框，键盘 Tab 到达才出现 2 像素中性轮廓；移动端关点按高亮；渲染后用 audit_rendered.py 的聚焦框检查与 check_document.py 的静态检查挡住 | 1 | 2026-11-04 |
| 偏好 | one-task-one-folder | 一个需求只建一个会话目录（Skill输出/Luz-Dev/NNN-主题/，三位序号；根目录只有方案页 NNN-主题.html 和存放源文件与过程文件的 raw/）；后续修改用 revise 修订同一方案，只告诉用户一个要打开的 HTML。 | 3 | 2026-11-11 |
| 偏好 | ops017-demokit-stable-links | 017 经 014 DemoKit 原地更新时保留原内部入口和外部分享地址；沿用持久化目录与秘密，刷新原地址读取新 HTML，旧页面所需哈希资源保留。 | 1 | 2026-11-11 |
| 偏好 | ops017-single-concurrency-contract-redis | 此项目由一个执行者串行完成数据重映射与Agent优化，不启动子Agent、不并发任务；免费DBeaver Community查看同批次SQLite关系镜像。 | 1 | 2026-11-17 |
| 偏好 | opsplatform-task3-review-repair-boundary | OpsPlatform完整Task3修复2保存每批固定源码与真实RED/GREEN；只运行规定四文件及两项业务完成覆盖，完整日期枚举的5参数项留Root最终全后端，普通确认/自由补充仍运行。沉淀后冻结四文件并停止编辑，交Root生成diff和原审阅者复审；保留draft门禁及原授权，不派代理或发布。 | 2 | 2026-11-14 |
| 偏好 | output-layout-session-and-project | 产出写 Skill输出/Luz-Dev/NNN-主题/：raw/ 存源文件与过程文件，与 raw 同级是汇总页（技术方案页即汇总页）；项目任务的方案页写进项目 docs/02-产品开发/NN-名称.html、代码写进项目实现目录，项目目录只放成果、不放任何过程文件；序号取现有最大号加一，旧的两位序号会话保留原样仍可读取。 | 2 | 2026-11-11 |
| 偏好 | photo-upload-no-size-limit | 照片与相册原图上传不限大小、不提示过大，前端不压缩：服务端处理成功后生成高质量原档与清晰度优先的副本（先缩尺寸、后降质量、去元数据），再删除原始上传；有对象存储时预签名直传、服务端异步处理，没有对象存储时上传入口单独放宽到防滥用上限；能换文件的合同与文档才限制大小并在选择前写明；上传参数由服务端下发 | 3 | 2026-10-29 |
| 偏好 | physical-motion-tool-fallback | 实体动作请求有 motion 工具就必须调用；没有工具时说明动作接口暂不可用，不说自己没有身体或设备。 | 1 | 2026-11-18 |
| 偏好 | plain-steps-no-timeline | 给小白看的实施简报：用生活里的话解释术语，只写具体执行步骤（谁做、做什么、做到什么算完），不要时间安排；风险和费用留短。 | 1 | 2026-11-05 |
| 偏好 | plan-approved-before-build | 任何代码、数据、配置或部署改动之前，技术方案必须得到用户明确批准；批准绑定方案内容哈希，内容变化后要重新提交、重新批准。 | 1 | 2026-10-28 |
| 偏好 | preserve-live-store-data | 已有系统增加门店时只增加授权表和新店记录，不迁移、复制或重算原门店资产与设备绑定；发布前后用摘要核对。 | 3 | 2026-11-11 |
| 偏好 | process-info-off-page | 页面只放内容；来源与调研统计、审批状态与哈希、修订记录、时间戳、文件路径留在 raw/plan.json 和对话里，待决问题在对话里直接问用户。 | 1 | 2026-10-28 |
| 偏好 | project-local-connection-knowledge | 用户要求保存连接配置和操作经验时，将可复用配置模板、启动与状态检查入口、经验记录保存在当前项目；凭据和原始设备存储数据仅放忽略文件。 | 1 | 2026-11-05 |
| 偏好 | purchase-rules | 购买规则跟着商品或活动走、后台维护：起售、单笔上限、周期件数与次数限购、共享键、门店范围、手机号维度、新客专享、退款退回、超出部分按原价（over_limit=regular_price 拆成活动价行与原价行，原价行不计名额）；订单模块同事务条件自增计数（order_purchase_quotas）（patterns/purchase-rules.md，ORDER-011/012、MKT-006） | 2 | 2026-10-30 |
| 偏好 | purple-dog-chat-preserve-factory | 本次机器狗只新增远程AI语音聊天，保留原配遥控运动及动作配套原声；不重刷运动板、语音协处理器或外置音库，主控所需的原声协作代码仍保留。 | 1 | 2026-11-13 |
| 偏好 | reading-page-check-document | 方案页、规范页和知识库页按 Luz Design 阅读页规则生成：标题在首行、无应用外壳、文字层级取 md-type 块（桌面正文 18、手机 16，一到六级标题），并通过 Luz Design 的 check_document.py，有 ERROR 不能提交 | 2 | 2026-11-04 |
| 偏好 | reading-page-md-hierarchy | 阅读型网页（方案页、规范页、知识库页、文章页）的文字层级做成 Markdown 渲染的样子：桌面正文 18、手机 16；一级标题 36/28，二级 28/24 且标题下一道细线，三级 22/20，四级 18/16，表格 16/14，辅助 14；样式母本是 Luz-Design 的 references/md-type.css，css 里夹在 luz-md-type 两行注释之间，用 sync_md_type.py 同步，生成页要重新生成 | 1 | 2026-11-04 |
| 偏好 | real-backend-data-only | 生产页面只显示真实后端数据；原型里的模拟数据、DEMO 数据和 mock 引用必须全部换成接口数据。 | 1 | 2026-10-28 |
| 偏好 | remote-config-hot-update | 运行参数（上传上限、超时、轮询间隔、限流、功能开关、最低可用版本、智能体上限、日志级别）写在代码仓库的配置文件（config/runtime/*.toml）里由服务端热加载，不在后台展示、不做配置中心页面；改文件走评审，回滚是还原提交；经营内容（营业时间、起送价、公告）仍在后台 | 2 | 2026-10-29 |
| 偏好 | reuse-gym-ab-door-cards | Gym新接门磁沿用现有AB一二道门的卡片、图标和状态展示；连接在线与门磁开合分别判断，未采集显示状态未知，不补造门位或门锁控制。 | 1 | 2026-11-05 |
| 偏好 | speech-captions-follow-audio-three-lines | 设备字幕最多三行，新增内容移走最早行；数字和单位整体安排在同一行，数字仍逐字出现；标点不在行首，字幕推进跟随实际语音，避免固定打字速度快于播报。 | 2 | 2026-11-05 |
| 偏好 | speech-captions-left-per-character | 语音设备字幕最终偏好为居中：先按完整文字预排每行，预留最终行宽与后续行高，再逐个字符填入，最多三行；数字单位预先同一行，推进跟随实际语音。此要求替代此前左对齐。 | 2 | 2026-11-05 |
| 偏好 | stage-research-template-evidence | 每个独立业务阶段和项目阶段先实际调用 Luz-Crawl：至少5组不同查询、10篇去重正文、3个独立主体，其中至少3篇官方/标准/一手原文；文档与UI实际使用Design模板。读完正文，逐字引用、定位与覆盖核验后才写作设计开发；关键缺口阻塞，禁止凭模型记忆编造。 | 1 | 2026-11-06 |
| 偏好 | ui-decisions-follow-function | 界面只需清楚展现已确认功能，由模型根据任务、成熟组件和统一规范决定主题、组件与图标；取消全局双主题、至少六种组件和按钮一律配图标等配额。按实际功能、操作和整体一致性验收，保留必要语义与恢复。 | 1 | 2026-11-07 |
| 偏好 | unified-config-log-lifecycle | 所有系统、Nginx、组件与工具的可调参数统一在 config 入口维护；日志自动清理的周期、期限、目录、限额与告警也要可配置，跨消费者共享值不能重复维护。 | 1 | 2026-11-06 |
| 偏好 | voice-model-api-only | 语音模型选型中，用户明确指定直接调用 API 时，应优先评估托管服务，不继续推荐下载权重、本机 GPU 推理或自行搭建模型服务。 | 1 | 2026-11-05 |
| 教训 | admin-short-password-risk-acceptance-pattern | 用户明确选择给管理员账号放宽密码长度时，不改销售账号规则：管理员账号放独立表，只能经服务器命令行创建（HTTP 不提供，防提权），默认仍按 15 位、必须显式开关才允许短密码并在表里记策略例外与审计；风险与补偿控制（失败锁定、来源限速、通用提示、同耗时比对、访问码备用）写进方案的风险接受记录，并建议尽快改长；测试一律随机生成临时密码，真实密码不进任何文件 | 1 | 2026-11-10 |
| 教训 | agent-evaluation-answer-and-fallback | 问数验收同时核对工具规格、独立复算和最终文字；每个隔离运行正确收尾，模型复核失败时从已验证的数值与范围生成备用摘要。 | 1 | 2026-11-18 |
| 教训 | agent-protocol-doc-version-and-stage-evidence | 官方智能体文档只支持其实际协议和版本：独立阶段保留各自采集记录与正文范围；取消是协作式，关闭连接、唯一终态和迟到结果拒绝由宿主落实；当前文档的新API与兼容网关能力必须在本机版本和授权运行环境验证。 | 1 | 2026-11-13 |
| 教训 | agent-reuse-contract-boundary | 复用第三方异步工具时，把严格输入、权限、取消、输出上限、账本与恢复版本留在宿主；处理器执行后的任何写入异常均保守记为结果未知。 | 2 | 2026-11-10 |
| 教训 | agent-supplement-idempotency | 执行中的补充消息复用同一 Job，request_id 幂等且只扣一次额度，重规划保留来源和证据。 | 2 | 2026-10-30 |
| 教训 | aggregate-status-preserves-missing-source | 经营聚合同时传递数值、来源状态、期间和项目覆盖；缺源、成功零行、全NULL与完整真实零分别处理，部分已知金额可以显示但标明覆盖。前后期比较先核对项目集合、权限、口径和单位。成功零行SQL仍从cursor.description保留列元数据。 | 1 | 2026-11-10 |
| 教训 | answer-finalizers-share-scope-contract | 多个智能体收尾入口须共用当前范围证据，在模型返回后重新核对范围；总数按完整数值和精确小数匹配，校验改变时升级完整回答缓存合同。 | 1 | 2026-11-11 |
| 教训 | approved-scope-review-ledger | 完整范围审阅应逐项覆盖最新批准的需求与全部选定补充，分别记录页面和后端的可执行行为、验证证据及目标部署事实；不能用局部 smoke 或旧交付报告缩窄范围。 | 1 | 2026-11-12 |
| 教训 | async-auth-commit-revalidation | 异步口令校验或哈希完成后，提交必须再次核对当前凭据版本、账号启用状态和会话有效性；账号与凭据创建应在同一短事务内提交，不能把异步等待跨在数据库事务里。 | 1 | 2026-11-14 |
| 教训 | audit-tests-ui-state-and-runtime-dependency | 审查已有系统时，从用户完整操作反查状态、权限、重复提交与并发，而后核对标准发布包是否含全部运行时依赖；正常测试通过不代表异常分支正确，隔离故障注入不代表生产故障已发生。 | 1 | 2026-11-15 |
| 教训 | auth-link-validity-separate | 认证恢复、链接生命周期、目标状态和依赖故障分别判定；每次请求复核实际目标与权限。登录过期只触发恢复，不改变有效链接。 | 3 | 2026-11-14 |
| 教训 | backend-interlock-input-expiry-before-refresh | 后台互锁须在接收新事实或ACK前先检查旧证据过期与命令截止，避免定时器停顿后新消息掩盖断流；最终通行提交后才触发权限对账。 | 1 | 2026-11-09 |
| 教训 | background-script-absolute-output-path | 后台脚本先进入技能目录再用相对路径重定向输出，结果文件会写进技能目录；输出路径一律写绝对路径到临时目录，发现误写立即移走。 | 1 | 2026-11-10 |
| 教训 | bash-heredoc-collapses-double-backslash | 在这个环境里，用 bash heredoc 写含反斜杠的 Python 或 JS 代码时双反斜杠会被还原成单个，正则与续行会被破坏；含反斜杠的脚本用 Write 工具落盘，或用 chr(92) 构造，再执行 | 1 | 2026-11-10 |
| 教训 | bk7238-wsl1-pinned-build | BK7238现有AI应用可用WSL1运行锁定Linux工具链；采用固定commit的codeload归档时记录其新哈希与原归档差异，并独立核对内嵌编译器哈希。BSP锁定清单的可刷状态不能代替应用审计。 | 1 | 2026-11-12 |
| 教训 | bounded-queue-retention-and-retry-test | 完整队列快照应按年龄和数量裁剪，保留最新快照及独立单调版本；退避测试必须实际跨过截止时刻并观察再次派发与保留项完成，不能接受空调用间隔列表。 | 1 | 2026-11-15 |
| 教训 | business-aov-orders-period-evidence | 客单价采用同对象同期间的总销售额除以总订单数，不平均各店客单价；缺失订单与零分母保留不可计算，业务字段和来源权限由原已审公式链核验。 | 1 | 2026-11-13 |
| 教训 | business-entry-research-gate | 业务 CLI（含汇总页）必须在写入正式内容前核验同需求、对应技能与项目阶段的正文归档、采用结论和报告；纯排版 API 由已通过门禁的上游负责，不递归检索；诊断只写过程目录并明确标记，不能冒充正式交付。 | 1 | 2026-11-06 |
| 教训 | business-field-projection-lineage | 业务列语义以唯一字段字典和真实 SQL 绑定为准；相关字段只按实际 FROM/JOIN 的 selected_sources 查最近绑定，未引用 CTE 声明不得遮蔽外层；COUNT 独立语义、未知投影不借 dataset 恢复语义，隐藏传播及派生 reader 只读已核验可见字段。 | 3 | 2026-11-11 |
| 教训 | cache-provenance-structure-boundary | 缓存结构门禁须覆盖digest和最终业务校验可达的同一证据树；sections、calculation_evidence、comparison_evidence共用容器/项/result/proof校验及深度16、节点128预算，嵌套ID先验类型；非法结构miss，真实权限、范围、口径变化保留错误，不重算摘要或补造来源。 | 2 | 2026-11-14 |
| 教训 | campaign-visibility-separate-from-eligibility | 排查活动不显示时分别核验宣传可见、业务起止、当前门店、奖品库存、本人资格与入口路由；后台保存成功不等于会员端应显示，日期以服务端时钟为准。 | 2 | 2026-11-04 |
| 教训 | card-size-limits-split-cards | 规则卡校验实际章节、工程不变量与约 35 KB 上限，不设 8 KB 字数下限；SKILL 标题翻译时同步 cards.json 引用和测试。入口说明可使用中文，不能由校验器强制英语 Use when。 | 2 | 2026-11-08 |
| 教训 | chart-revision-precision-choices | 实时证据与最终结果共用呈现模型，按运行和证据身份保存键选择；精确值与绘图坐标分离，原图点单位冲突保留全量原值并明确单位，不借预览换算；图表库切换系列时明确标记颜色和分类band比例尺，并用真实画布检验，选项禁用按原生属性核验。 | 2 | 2026-11-11 |
| 教训 | check-document-digest-words | 方案页、规范页、模块详设与知识库页会被 check_document 拦下“哈希”“SHA-256”“sha256”这类来源元数据词：页面文字写“内容摘要”，口令类写“口令摘要”或“密码比对”；只给代理读的 md 参考文档不经检查可保留 | 2 | 2026-10-29 |
| 教训 | clarification-admission-and-cited-evidence | 追问消费与运行、消息和入口额度须由同一事务守卫；异步依赖返回后先核对幂等重放，公开外送查询只取当前公开问题，数字须逐引用摘录核对，检索时间不能证明发布日期。 | 1 | 2026-11-14 |
| 教训 | clarification-period-and-metric-admission | 追问补充必须保留用户完整期间；指标识别复用既有注册表，解释与无需查询数据的明确意图保持优先，并从签发到实际入队验证。 | 1 | 2026-11-14 |
| 教训 | cli-secret-stdin-only-no-argv-no-env | 命令行工具接收密码只读标准输入：拒绝命令行参数与环境变量里的密码、拒绝从终端读（避免回显）、输出只含登录名与布尔值；运维文档示范 read -rs 读入变量、printf 管道送入、用后 unset，并用测试证明密码不在输出、审计、日志和数据库文件里 | 1 | 2026-11-10 |
| 教训 | cli-stdin-secret-read-async-not-sync | 容器里的命令行工具读密码时不要同步读 fd 0：经 docker exec -i 或 ssh 交来的非阻塞管道会在数据未到时抛 EAGAIN，表现为同一命令时好时坏，与输入内容无关；应按异步流读取原始文本。用同一条命令重复几十次并改变写入延迟来定位，而不是凭输入内容猜原因。 | 1 | 2026-11-10 |
| 教训 | commercial-engineering-handoff | Dev 在联合设计阶段确定接口、权限和错误处理，在原型确认和基线完成后才进入项目实现。 | 1 | 2026-11-21 |
| 教训 | compose-sqlite-additive-release | SQLite新增表功能上线前，在生产一致性备份副本上验证新版本、重复迁移、旧版本读取和再次升级；发布后逐表摘要及公网资源哈希与测试版一致。升级使用生产持久卷，不上传开发数据库；故障优先兼容旧镜像回滚。适用范围为已实测的新增独立表，收缩迁移需重新评估。 | 1 | 2026-11-10 |
| 教训 | config-consumer-cleanup-failure-contract | 统一配置要改值验证实际消费者，不能只验证登记和生成物；自动清理需在删除前验证状态，并在最后一次文件操作后检查超时，失败不推进成功时间。 | 1 | 2026-11-06 |
| 教训 | config-source-live-contract-audit | 源码包的配置保护应按授权差异检查；既有字节和字段保持不变时，仅允许合同规定的有界默认段新增。部署保留的线上配置须用独立实时哈希与旧配置默认消费证据核验，不能与本地源码基线混同。 | 1 | 2026-11-15 |
| 教训 | contract-agent-multi-fact-grain | 合同经营问数先分别按共同实体和时间粒度汇总各事实再合并；外键检查不能证明业务归属、结账完整或模型回答准确，固定批次与来源覆盖须随结果解释。 | 1 | 2026-11-17 |
| 教训 | contract-fee-known-reconciliation | 固定批次问数按来源原始费用类型筛选；按指标核对来源、归属及返回遗漏的已知小计，空值、真实零和业务完整性分别说明。 | 1 | 2026-11-18 |
| 教训 | crawl-bg-script-use-absolute-output-paths | 同一需求并行跑 Luz-Crawl 的 technical-plan 与 analysis 两个阶段时，同阶段 run/append 要串行（有互斥锁），不同阶段可并行；每个阶段单独输出文件，用完成标记文件串联后续追加检索；输出一律写绝对路径，避免相对路径落进技能目录。 | 3 | 2026-11-10 |
| 教训 | credentials-side-table-for-rollback-safety | 给已有系统补账号体系时，把密码摘要、登录名、锁定计数放进独立的凭据侧表，不要给原账号表加列：旧版本镜像里位置式的 INSERT 在加列后会失败，回滚到旧镜像后写操作会坏；侧表让旧镜像对迁移后的库仍可读写。 | 1 | 2026-11-09 |
| 教训 | current-session-concurrency-scope | 用户明确限制当前会话并发时，准备、审阅与实施均沿同一执行流推进，不启用子代理；限制只适用于原话指定的会话范围，不提升为全局偏好。 | 1 | 2026-11-10 |
| 教训 | database-dictionary-value-evidence | 数据库字段字典须完整保留物理结构与原始注释，经营价值区分指标维度、关联时间过滤、技术审计、敏感受限与待确认；同名字段不自动同义，旧关联覆盖不能写成当前实测。 | 4 | 2026-11-11 |
| 教训 | deadline-before-transport-test-contract | 异步调用的截止时间可能在客户端初始化或观测登记时耗尽；超时测试应核验逻辑调用、错误、证据与恢复顺序，允许尚未到达传输层的合法路径，不能用增加生产预算来修测试。 | 1 | 2026-11-11 |
| 教训 | demokit-final-source-evidence | DemoKit最终交付按运行源码哈希绑定浏览器证据和可编辑包；兼容旧组件清理方法缺失，业务与会话回归通过后再封存。 | 1 | 2026-11-17 |
| 教训 | demokit-retire-admin-code-account-backed-session | DemoKit 退役管理员访问码时，用已核验可登录的管理账号承接操作工具，统一在身份解析层拒绝没有管理账号归属的旧会话，并兼容旧镜像挂载配置中的退役字段。 | 1 | 2026-11-18 |
| 教训 | demokit-trial-legacy-rbac-boundary | DemoKit 试用自动登录上线前，以同版本真实路由核验传给低权限账号的看板、申请、导入和智能体数据，给专用试用角色设置服务端默认拒绝。 | 1 | 2026-11-18 |
| 教训 | demokit-wms-trial-session-verification | DemoKit 的仓储演示只使用独立的只读试用账号。同一标签页只尝试一次自动登录，退出后可用预填表单重新进入。 | 1 | 2026-11-18 |
| 教训 | deploy-untestable-on-dev-needs-server-dry-run | 开发机没有 Nginx 和 Docker 时，部署脚本和 Nginx 配置只能写不能验证：上线前必须在服务器上做无副作用的演练（隔离目录 nginx -t、只读自检、影子站点），并且每个写操作都要可回滚；本次演练在不影响线上的前提下拦下了 5 类缺陷（命令行引号传参、docker inspect 字段、主机白名单下的内部探针、升级时端口预检、Nginx 命名 location 的 proxy_pass 带路径与重复指令）。 | 3 | 2026-11-11 |
| 教训 | derived-column-lineage-answer-cache-version | 受控范围包装后的派生列须沿唯一来源恢复字段与单位；查询缓存重建元数据不能替代完整回答缓存的格式版本失效。 | 1 | 2026-11-11 |
| 教训 | device-cloud-entry-before-model-selection | 语音设备选型先核对固件自带的官方云服务、使用条件及当前连接目标，再比较第三方模型 API；设备免费使用权限不等同于通用模型 API 额度。 | 2 | 2026-11-05 |
| 教训 | device-configuration-versus-runtime-cursors | 营业中设备配置保持检查应覆盖身份、类型、归属、能力和绑定，运行序号单独留痕解释；不能把正常事件游标递增当作配置漂移或回写旧值。 | 1 | 2026-11-06 |
| 教训 | device-registration-is-not-online | 新增设备登记成功不等于设备已连接；跨电脑硬件必须以服务端收到真实新心跳和持续更新时间确认在线。 | 1 | 2026-11-06 |
| 教训 | device-wiring-purpose-latest-chat | 回答既有设备接线询问时，先按最新聊天确认本次是刷写还是日志采集；采用该设备已确认的接点，后续测试的留线或拆线方式按最新实体反馈确定，旧版接线说明不代表当前接线状态。 | 1 | 2026-11-18 |
| 教训 | docs-insert-match-newline-style-and-whole-note | 往多份说明文档批量插入记录时，先按每个文件实际换行风格写入，重复运行的去重守卫要整条比对，不能只比前缀；Git Bash 的 grep 统计回车字符不可靠，换行统计用脚本读取字节。 | 1 | 2026-11-09 |
| 教训 | door-contact-freshness-versus-physical-validity | 门磁页面的信号正常只能证明报文新鲜且door与电平一致；持续高电平仍须对照实体门位和开关转换，不能用通信在线替代传感器接线、安装或物理正确性验收。 | 1 | 2026-11-14 |
| 教训 | durable-proof-fixture-and-deadline-observation | 测试夹具应保留持久运行与真实来源writer；缓存撤权先证明有效入库和命中，启动屏障与产品deadline分别观察，重试逻辑时钟只注入目标模块并验证非空循环、真实派发和完成。 | 1 | 2026-11-15 |
| 教训 | e2e-block-real-host-not-route-stub | 浏览器端到端测试里，Playwright 的路由拦截拦不住服务端重定向之后的目标请求，会真的访问到外站（本次一度加载了线上 gym 站的资源）；测试里凡会跳到真实外站的路径，要用浏览器启动参数 --host-resolver-rules="MAP 域名 ~NOTFOUND" 让该域名不可解析，并把测试库里的跳转目标改成本地替身再断言 | 1 | 2026-11-10 |
| 教训 | entry-probe-gap-versus-reconnect | 入场断连复核应分别统计MQTT新连接、启动周期变化和心跳过期区间；关联离线须比较最后接受上报加在线门限至下一条上报的区间，不能把整个上报间隔或计数归零直接等同于掉电。 | 1 | 2026-11-14 |
| 教训 | esp32-boot-integrity-before-network | ESP32串口出现Checksum failed与No bootable app partitions时，先定位应用镜像、分区与写入完整性，程序尚未进入Wi-Fi/MQTT；不能通过改网络参数或补证书解释或修复启动失败。 | 1 | 2026-11-06 |
| 教训 | esp32-probe-slot-state | ESP32多门探测保留固定位置与真实板身份分开：复用原ID/MAC/凭据，空位无MAC/心跳/读数，绑定时逐板独立口令；Vue循环key用稳定slot，避免首次持久化换ID丢失一次性口令。 | 1 | 2026-11-09 |
| 教训 | estimate-policy-human-quote | 预算、人日、报价默认不写：技术方案说明、协议和部署说明里不出现项目预算、人日、报价，只有用户或客户明确要求并有项目 estimate 开关与人工报价单才写；协议与模板里的金额类【】由商户人工填写，agent 不得自拟或按示例值代填，缺数字就停下来问；第三方平台官方费用来自调研原文并写明出处 | 1 | 2026-11-05 |
| 教训 | exact-production-entry-rule-release | 业务规则发布应先验证冻结生产源码与运行模块一致，再只叠加直接相关文件；跨账号配额在统一规则入口解析，避免扫码和本人摘要漏算同人历史。 | 1 | 2026-11-18 |
| 教训 | execution-proof-finalization | 业务来源须在真实查询、预计算和派生执行边界记录，并绑定数值、期间、单位、公式及保留的输入；所有正常、缓存和回退链在发布前后复核身份、权限、口径与证明，之后只保存必要确认条件和唯一终态，不能由模型source或SQL alias补造来源。 | 1 | 2026-11-14 |
| 教训 | explanation-result-routing | 解释主题与实际请求分开后，动作须拥有本请求的业务目标，不能借文件主题中的指标给来源动作；期间比较仅继承非文件、非来源说明中的已解释指标，前后顺序保持；按口径取数的修饰语不取消真实查询，统计口径中的动作词仍是名词修饰；保留解释主题、来源补充、顺序与no-data，并以真实admission依赖计数和持久原文验证。 | 10 | 2026-11-14 |
| 教训 | explicit-business-day-window | 业务日期解释先识别完整日级与明确区间，再识别月份；今天和今日采用当天区间，用户区间的含尾日转查询不含尾日，近期既有窗口另保留；用实际prepared/执行取数与输出窗口验证，并验证日期别名在真实完成时替换旧confirmed period，不能只凭追问槽位认定期间正确。 | 1 | 2026-11-14 |
| 教训 | final-evidence-identity-checks | 恢复动作每轮初始化摘要并明确跳过重复执行；验收必须把期间、指标、对象与实际执行证明绑定最终选中输出，不能从比较输入、未选或替代证据递归寻找满足条件。 | 1 | 2026-11-15 |
| 教训 | finance-platform-approved-scope-continuation | 010ERP续建以用户已选定的六模块45项为验收范围；旧测试通过不能替代真实需求闭环。身份授权、工作台隔离、all审批、流程落库与五工具执行均以隔离库负向测试和真实DemoKit个人入口验收。 | 1 | 2026-11-12 |
| 教训 | finance-platform-entrypoint-exported-secrets | 容器入口从 secret 文件读取模型变量后必须显式 export 给 Uvicorn 子进程；仅设置 shell 变量会让健康接口显示未配置，发布后要用健康检查和真实模型 smoke 验证边界传播。 | 1 | 2026-11-12 |
| 教训 | first-admin-entry-needs-a-path | 首次上线前用受控的初始化流程建立第一个管理员，记录授权对象和初次登录步骤，并以部署演练验证。 | 2 | 2026-11-18 |
| 教训 | fisheye-relay-capability-read-first | 评估鱼眼远程门控时，将硬件继电器、远程协议、软件适配和实体接线分开核实；声明DeviceIO不代表继电器可控，先只读服务能力与端口列表。DeviceIO继电器消息复用设备服务类型，SOAP action须分别按WSDL确认；未授权不得调用动作或修改GPIO默认电平。 | 1 | 2026-11-06 |
| 教训 | fixtures-share-the-clock | 限期业务的测试数据和入口要使用同一个测试时钟，避免测试日期变化后误判已过期。 | 1 | 2026-11-18 |
| 教训 | frontend-identity-epoch-after-await | 跨账号界面要把账号、身份代次和组件生命周期绑定到请求；只清空列表或仅对读取请求作保护，仍可能被迟到保存、上传和本地迁移回调恢复旧资料。 | 1 | 2026-11-14 |
| 教训 | gateway-thinking-verified-by-usage | 经过兼容网关调用模型时，配置中的thinking或reasoning关闭请求不能证明推理实际关闭；必须核对响应模型标识、usage及reasoning tokens，并据真实行为设定工具轮次、完成预算和超时。 | 1 | 2026-11-09 |
| 教训 | gym-manual-pulse-independent-reset | 远程单次继电器操作必须区分设备自计时、服务器恢复原配置与实体接点反馈；未证实现场独立限时复位时按钮保持禁用，先持久恢复意图，未知不重发。 | 1 | 2026-11-10 |
| 教训 | handoff-single-rule-and-release | 按界面合同的功能编号和规则引用绑定所属业务服务，并交接发布脚本和预发证据。项目生产动作以已核验的授权为准。 | 1 | 2026-11-18 |
| 教训 | hardware-serial-firmware-identity | 判断远程硬件是否已更新时，先核对串口固件标识、设备MAC和预期运行日志；Wi-Fi OK只证明网络接入，旧固件的TLS或MQTT报错要与新HTTPS心跳程序分开判断。 | 1 | 2026-11-06 |
| 教训 | hardware-transient-change-independent-restore | 用户授权短暂硬件动作并要求立即恢复时，先保存原配置、核对设备身份与现场状态，建立独立恢复进程，再执行单次最小变量切换并在finally恢复；恢复后用新连接回读原配置与规则。配置回读变化不等于物理触点或门锁动作已证实。 | 1 | 2026-11-06 |
| 教训 | iot-telemetry-output-admission-evidence | 门磁输入、输出回读、协议回执与业务通行分别取证；MQTT发布成功只代表Broker收到，不能当作门已开、门已闭合或权益已扣次。 | 1 | 2026-11-13 |
| 教训 | isolated-effective-runtime-binding | 隔离诊断保留生产配置时，先实读并绑定远端原件 SHA 与 Settings 生效开关，不能用本地样例值作为断言；在模型和业务查询前退出应记录为准备失败，不能据此认定业务根因。 | 1 | 2026-11-15 |
| 教训 | jev-http-redirect-budget | 按实际 HTTP 发送计费或计预算时，不能只统计 SDK request 调用；原生传输若自动跟随 307/308 会多发请求，应拒绝重定向或逐跳预留预算，并用真实本地 HTTP 服务验证。 | 1 | 2026-11-11 |
| 教训 | knowledge-sources-no-archive-rebuild | 新建技术方案时自动载入的知识库来源没有正文归档，check 会逐条报“缺少正文归档”；用本阶段前置检索的归档重建 research.sources 并绑定读取证据，旧条目只作检索线索，research.knowledgeFacts 置空避免渲染引用无效来源。 | 1 | 2026-11-11 |
| 教训 | live-device-card-age-from-server | 设备卡片的实时显示由服务端给出读数年龄，页面在读取时刻之上按秒累加，超过在线期限就本地降为离线，不用管理员电脑时间比较设备时间；每类设备单独读取，避免一个慢接口让所有卡片停住。 | 1 | 2026-11-09 |
| 教训 | logo-header-spec-vs-hard-rule | 页头品牌标识：规范页要求图形图标加系统名，Design 硬规则禁止应用与网页顶部出现产品名；按硬规则做：页签图标加页头图形标志同图案、可点击、带中文可访问名称，名称不写出；要加名称属例外，须用户明确确认。三维渐变插画不能当标志，缩小后认不出。 | 1 | 2026-11-10 |
| 教训 | mes-cockpit-entry-cache | 018-MES 的演示入口不能用打包文件的固定 mtime 作为版本依据：旧版和新版首页都为 1970 年时，If-Modified-Since 可错误返回 304；MES 首页使用 no-store、关闭 ETag 与时间校验并移除 Last-Modified，内容哈希资源继续按原策略处理。 | 1 | 2026-11-11 |
| 教训 | model-config-credential-match-without-disclosure | 核对用户指定模型凭据时，只在程序内比较接口和密钥，并核对运行容器与真实模型响应；日志只留匹配布尔值、模型名和接口域名。 | 1 | 2026-11-08 |
| 教训 | model-gateway-recovery-with-evidence | 模型网关故障应分别实测首页、模型列表与最小推理请求；有明确归属的官方配置时先从生产容器验证，再备份切换。数据保留提示只由实际持久化结果决定，累计已读表结构不能被单次工具输入上限误裁剪。 | 1 | 2026-11-10 |
| 教训 | modernwms-readonly-sqlite-linux-release | ModernWMS 发布只读 SQLite 时核对 DELETE 日志模式、磁盘旁文件及非 root 读取制品的权限。 | 1 | 2026-11-18 |
| 教训 | motion-completion-frame | 动作完成回执必须按真实帧格式解析；允许保留扩展字节但不赋予额外语义，超时或未知状态不能当成完成。 | 1 | 2026-11-18 |
| 教训 | motion-tool-dhcp-identity | 语音动作工具未注入时先核对设备身份配置与实际连接源地址，不能把模型的无身体回答当成模型能力限制。 | 1 | 2026-11-18 |
| 教训 | mqtt-device-certificate-versus-topic-access | MQTT客户端证书须按设备独立签发并验证受信CA、公私钥匹配和公网CONNACK；连接认证成功、主题权限通过及业务后台收到真实状态是三项不同证据，不能互相替代。 | 1 | 2026-11-06 |
| 教训 | mqtt-single-file-bind-reload | Mosquitto ACL或密码文件为单文件bind mount时原地写入并fsync保留inode，再SIGHUP；先同镜像隔离演练授权、撤回和重应用，保留旧权限。 | 2 | 2026-11-06 |
| 教训 | multi-topic-business-report | 经营总览应由Agent将一句问题拆成多个受控主题并串行执行，按真实粒度确定性汇总；局部缺失独立说明，不能因单项缺成本或历史状态拒绝整句。 | 1 | 2026-11-08 |
| 教训 | nginx-quote-regex-with-brace-or-semicolon | Nginx 配置里含 { } ; 的正则（量词 {24}、字符类 [^;]）必须整体加引号，否则分词在这些字符处结束、nginx -t 失败；开发机没有 Nginx 时，写静态测试按 Nginx 的分词规则扫描 location、map、proxy_redirect 里的正则，并检查 map 项必须是“键 值”两个词，同时验证正则本身可编译 | 1 | 2026-11-10 |
| 教训 | node-cli-read-stdin-async-not-readfilesync-fd0 | Node 命令行工具读标准输入用流的异步接口（for await 读 process.stdin），不要用 fs.readFileSync(0)：当标准输入是非阻塞管道（docker exec -i 就是）时它会在数据还没到时抛 EAGAIN，表现为同一条命令时好时坏、像是和输入内容有关；读失败的错误信息要带系统错误码；把输入当原始文本，只去掉末尾一个换行，不做任何解析；测试用分块、延迟、多字节字符被切开的输入，并覆盖 true、null、1e5abcde、带引号、以花括号开头等看起来像特殊值的文本 | 1 | 2026-11-10 |
| 教训 | open-wms-local-rabbitmq-bind | OpenWMS 的队列初始化要求主题交换机已存在。首次失败如果已建队列，补建交换机时也补上该队列的路由绑定。 | 1 | 2026-11-18 |
| 教训 | openapi-contract-test-both-directions | 接口合同测试做双向：代码里每个路由字面量都要在文档里，文档里每个路径都要在代码里；再用真实角色逐个请求，核对状态码属于已文档化的集合、错误体符合信封，并要求每个写操作文档写明幂等键与 401。只比对文档自身格式抓不到路由漂移。 | 1 | 2026-11-09 |
| 教训 | openwms-linux-seed-bcrypt-line-endings | 易软通 OpenWMS 的 Windows 构建产物在 Linux 导入前要规范 BCrypt 文本换行，并核对入库值长度为 60 字节。 | 1 | 2026-11-18 |
| 教训 | ops017-agent-state-cache-evidence-isolation | 智能体恢复和缓存必须绑定生成时的权限、日期及语义摘要，知识热更新不能把旧回答写入新键；未经验证文本不发布，数字集合验证仍需实体与期间的真实样本复核。 | 1 | 2026-11-10 |
| 教训 | opsplatform-cancel-retry-session-isolation | 后台取消重试按会话与运行保存，成功取消只清除对应项；其它会话停止或切换不能覆盖未确认取消。 | 1 | 2026-11-14 |
| 教训 | opsplatform-startup-routing-metadata | 项目D:/Codes/017-OpsPlatform：主入口一次run.started保留旧meta与v5条件capabilities，cache_hint是提示；新增run.routed更新继承条件后的路径，v2缓存仍提示，实际完成cache在run.completed；前端接routed不能重置startedAt，进度事件只包围真实动作。 | 1 | 2026-11-14 |
| 教训 | opsplatform-terminal-refresh-retain-answer | 终态后先保留已展示回答，只有读取到对应持久终态消息才释放流式副本；历史读取失败必须提供恢复入口。 | 1 | 2026-11-14 |
| 教训 | persist-tristate-knowledge-scope | 知识范围须逐层保留省略、空或显式清单。重放、历史和派生提示同样复核当前授权。显式范围在异步加载与深链接期间应关闭失败路径。 | 2 | 2026-11-20 |
| 教训 | plan-first-slower-cold-measured | 问数智能体改成先出整份取数计划前，先用真实模型实测规划调用耗时：一次写出多条 SQL 的规划调用要 60 到 100 秒以上，冷问题没有变快；稳妥的提速来自缓存命中与快车道，计划要边流式边执行，规划调用单独设超时并回退到原循环，上线开关默认关。 | 1 | 2026-11-09 |
| 教训 | plan-spec-sync-readd | spec --file 会按方案模块重新同步库内详设，替换自定义详设后要再逐个 spec --remove 不适用的库内详设并确认 moduleSpecs | 2 | 2026-10-29 |
| 教训 | platform-runtime-evidence-boundary | 平台底座交付要分开记录镜像构建、容器健康、接口 smoke test、浏览器操作和未验收的生产边界，DemoKit slot 验收不能代替生产上线证明。 | 1 | 2026-11-12 |
| 教训 | playbook-expectations-vs-baseline | 上线剧本里的验收期望值（如哪些公网路径应为失效页）要用已验证的基线脚本核对，不凭记忆写。 | 1 | 2026-11-10 |
| 教训 | prepared-observer-real-projection-contract | 预制结果观察器按实际业务投影后的准确指标标签、单位和数值匹配最终选定主卡，并保留投影前合法总量兼容；正控制真实串联采集聚合、业务投影、结果证明和主卡写入，排除输入、替代、伪装指标及失效证明。 | 1 | 2026-11-15 |
| 教训 | project-gates-via-readonly-api | 项目模式下，检索记录的七天期限还算不算只向 Luz-Project 的只读接口问（approval_docs.crawl_expiry_waived，sys.path.append 引入）；接口读不到或出错按不豁免处理，本技能不自带判定；docs 里的文件由 Luz-Project 的 project.py document 生成，tech_plan.py 在项目任务里不写 docs、不记录方案批准（用户在 Luz-Project 逐个审批）。 | 1 | 2026-11-05 |
| 教训 | project-mode-file-by-file | 项目模式下用户只逐个审批 docs 里的文件，一次一个，不自己判定用户已批准；规则卡、Crawl、自检、trace、评审页等内部步骤一步不省，只是不让用户审、也不向用户罗列；rules 与 specialist 两步由本技能的 agent 用 project.py step 自己记录。 | 1 | 2026-11-05 |
| 教训 | public-workbench-browser-identity | 用户明确要求免登录时，入口取消Basic认证，并在受信任代理后签发独立且可校验的浏览器身份，避免所有访客继承同一个管理员的会话。 | 1 | 2026-11-09 |
| 教训 | publish-auto-replacement-atomically | 自动与人工发布共用发布事务，切换新旧版本、全文和向量索引以及任务终态同事务落库。失败测试应从旧版搜索和原件读回两端验证，再重试到完成。 | 1 | 2026-11-20 |
| 教训 | purple-dog-audio-fault-before-timeout | 紫狗无线动作排查保留首次失败及配套音效失败阶段，并核对真实动作完成回执。原装遥控器能动作也可能没有主控串口通知。 | 1 | 2026-11-18 |
| 教训 | purple-dog-diagnostic-field-boot-check | 紫色机器狗只读诊断版的联网验证需保留固件明确返回的 audio_fault=none，使没有故障的新版状态能与旧版缺少该字段区别。 | 1 | 2026-11-18 |
| 教训 | purple-dog-wireless-motion-completion-evidence | 紫狗接线期间从既有 Wi-Fi 接口读取动作状态和控制轨迹。待实机线束移除后，在同一采集窗口覆盖动作受理、动作结束和下一指令，收不到完成回执时保留互斥。 | 1 | 2026-11-18 |
| 教训 | query-purpose-is-not-period-evidence | 查询目的和记录维护时间不能证明经营统计期完整；智能体证据必须保留SQL投影、分组、过滤及计数单位，并逐项检查任务覆盖。 | 1 | 2026-11-10 |
| 教训 | query-result-cache-display-identity | 显示元数据可以独立于源库变化；完整回答缓存应按影响展示的字典身份和格式版本决定失效。该键是实现选择，需验证旧缓存miss、精确原值与未知语义回退，不能冒称文档直接规定或已完成生产验收。 | 1 | 2026-11-11 |
| 教训 | qwen-realtime-search-feedback-pacing | Qwen实时语音业务工具与原生搜索分会话；搜索次数可能只表示触发意图，必须有完整响应和非空来源，且不保证逐句真实性。搜索前用同音色缓存提示并保持一次说话状态，音频按单调时钟绝对帧时刻发送，取消保留代际检查。 | 2 | 2026-11-10 |
| 教训 | readmodel-window-scope-and-completeness | 读模型完整性须同时检查预期窗口、内容、缺失字段和项目覆盖；对账发布须以依赖版本原子确认，每次基础写入都使对账失效；纯缓存派生修复需有界且不回源。Redis往返减少与真实时延分别测量。 | 3 | 2026-11-11 |
| 教训 | realtime-latency-hardware-evidence | 语音性能必须按连接、端点检测、转录、工具、首音频与播放间隔分段实测；文字回环的快速提示不能替代语音及实机验收。搜索不得阻塞唯一接收循环，自动聆听不能把静音计为单次发言时长，逐事件同步日志也可能拖慢音频。 | 1 | 2026-11-10 |
| 教训 | redis-outage-recovery-bounded-readiness | Redis故障演练应关闭测试客户端无界重试，以有界就绪观察确认恢复；缓存故障受控回源，控制实例故障仍禁止访问源库。 | 1 | 2026-11-11 |
| 教训 | release-cache-prefix-order | 缓存前缀随访问策略文件哈希变化时，配置补丁一写入旧进程就用新前缀，补丁与容器替换必须连续完成，中间不开驾驶舱、不预热。 | 1 | 2026-11-10 |
| 教训 | release-package-gateway-contract | 包含宿主网关配置的发布必须把所需 NGINX 标准文件显式列入制品合同，逐个验证存在及字节一致；配置和模板也纳入秘密扫描，不能只验证应用镜像。 | 2 | 2026-11-15 |
| 教训 | request-fingerprint-format | 同一类幂等写请求共用框架的请求指纹。合并算法前用既有序列化结果验证旧记录仍能比较。 | 1 | 2026-11-18 |
| 教训 | reviewed-field-fixture-source | 带业务字段别名的集成夹具应提供审核过的来源元数据，避免把未知别名当成有效字段验证。 | 1 | 2026-11-11 |
| 教训 | rule-page-h1-vs-card-section | 规则页的一级标题不能与 cards.json 要切的小节同名，否则切片会把整页切进规则卡；新建或改名规则页后用 context.py check 和卡片字节数核对 | 1 | 2026-11-11 |
| 教训 | runtime-entry-rule-before-diagnosis | 排查重复入场须先核验生产运行规则，再关联首次最终入场、撤权回执、设备拒绝与恢复授权；开发分支已有的新规则不代表已发布。 | 1 | 2026-11-18 |
| 教训 | saved-questions-current-scope | 会话与常用问法分开持久化；模板只保存文字和参数，每次执行都重新检查身份与数据范围，名称编辑不能覆盖草稿，元数据搜索不访问业务源库。 | 1 | 2026-11-08 |
| 教训 | saved-view-single-snapshot | 保存经营视图只保存经校验的主题、稳定项目编号和实际图形设置；看板、明细和导出使用同一筛选快照，重开时按当前服务端授权读取缓存。修改名称不能重置筛选，不可用的已存项目不能静默改成全部。 | 1 | 2026-11-08 |
| 教训 | scope-count-phrase-binding | 范围总数只在城市名称与当前完整授权范围、账期和映射一致时认可；登记总数不能证明未返回项目的金额缺失或为零，派生数量须有独立证据。 | 1 | 2026-11-11 |
| 教训 | sensor-signal-separate-freshness | 设备在线与门位信号分别保鲜；只用明确door字段判断开关，seq区分同秒变化并拒绝重放，离线或信号过期展示未知同时保留最后读数。 | 1 | 2026-11-06 |
| 教训 | snapshot-consumer-metadata-contract | 查询与驾驶舱只接受完整缓存元数据；状态摘要使用显式的较小合同，残缺数据按未命中回到原有查询保护，不伪装为业务错误。 | 1 | 2026-11-11 |
| 教训 | source-catalog-versus-agent-queryability | 评审问数数据底座时，把已登记源字段、实际接入覆盖、可执行口径分开核对；每个指标按运行时的实际粒度、期间和权限查询，并用结构化结果区分未接入、部分覆盖、空集和确证的零。 | 1 | 2026-11-20 |
| 教训 | source-gate-full-count-refused-use-windows | 受保护源库的闸门按估算扫描行数（EXPLAIN rows）拒绝全历史计数；估算可远大于实际（实测 88,704 估算对 5,071 实际），所以大表先按时间窗口计数，窗口按估算而不是实际切分；表里没有项目号索引时按主键游标分块。 | 1 | 2026-11-11 |
| 教训 | source-gated-long-window-needs-preaggregation | 数据源有执行时限、扫描上限、请求间隔和失败冷却时，近三个月以上的聚合问答不能现算：由后台分批预聚合到不淘汰、持久化的读模型实例，问答只读缓存，读模型与闸门锁分实例以免写满阻断闸门；增量刷新按数据老化分层（当前周常刷、近几周每天、更早每周或每月对账），更正窗口按实测更新滞后定，没有更新时间的表只能周期性重算；对账通过前标未对账 | 1 | 2026-11-10 |
| 教训 | speech-demo-empty-fields-and-progressive-caption | 语音演示的模型结构化空字符串和null应视为未提供并继续补问；逐句显示不等于用户期望的流式字幕，应验证逐字补入与最多三行滚动，工具成功不替代实体确认。 | 1 | 2026-11-05 |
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
| 教训 | theme-defaults-real-state-handoff | 产品前端显式覆盖成熟组件的默认与状态令牌，提交实际构建及交互路径给 Ops 核验。 | 1 | 2026-11-21 |
| 教训 | ux-dx-ax-measured-rules-20261107 | DX与Agent Experience按共享具体规则验证构建、输入输出、授权、结果、重试和恢复；MCP按实际版本保留MUST/SHOULD边界，注解不能替代权限控制。 适用当前七技能协作；具体数值、例外与证据见Luz-Project/references/quality-rules.md及quality-rules.json。 | 2 | 2026-11-07 |
| 教训 | validate-design-reading-source | 维护 Dev 阅读页时，生成器、包校验和测试共用 Luz Design 的正式模板、文字层级样式和令牌快照。功能目录经验记录以可筛选阅读页为准。 | 1 | 2026-11-18 |
| 教训 | vendor-caption-space-reservation | EchoEar厂家2.0.3.3固件的原生居中文字控件忽略U+3000的占位宽度；普通ASCII空格已由实体截图证明可预留宽度，约为汉字四分之一。按最终整行宽度和后续行高补位，再逐字替换；协议断言不替代实体字体像素与语音同步验收。 | 1 | 2026-11-05 |
| 教训 | visible-citations-survive-render | 技术方案正文和表格的 [S#] 必须链接到准确书目，来源 ID 唯一；未读或无归档候选不能作为结论。渲染时保留事实引用、版本与限制，内部审批日志另存。正式 PDF 可引用外部报告，不用内部文件转指省略必要内容。 | 1 | 2026-11-08 |
| 教训 | voice-agent-cancellation-finalizer | 取消语音工具时清理任务登记必须先于可取消的连接关闭等待，避免已结束任务永久阻塞下一轮；参数错误和查询超时限制在当前轮。 | 1 | 2026-11-10 |
| 教训 | voice-agent-turn-isolation | 实时语音代理必须验证本轮语义、时钟和工具权限；同会话音频预填充造成旧问题污染时，将当前转录和有界上下文交给初始配置明确的独立回答会话。 | 2 | 2026-11-10 |
| 教训 | voice-service-before-probe | 恢复语音助手时先核对原来可用的完整链路与运行状态；仅做硬件握手的诊断服务不能替代对话后台。共用端口的服务切换须保留恢复入口，并验证识别、模型和音频输出。 | 1 | 2026-11-05 |
| 教训 | vue-array-props-bare-boolean-is-empty-string | Vue 用数组声明 props 时，模板里写裸布尔属性（<x managed>）传入的是空字符串，判断为假；对象声明 {type:Boolean} 才会转成 true，否则写 :managed="true"。给共享组件加开关后，必须在页面里实测开关真的生效 | 1 | 2026-11-10 |
| 教训 | weekly-report-totals-and-safe-export | 把整周报表接入既有客户跟进系统时，应单独保存逐类版本，明确整周总量覆盖规则；验证重复提交、旧版本冲突、权限隔离与导出原列映射，未提交分类留空。 | 1 | 2026-11-10 |
| 教训 | wifi-versus-backend-reachability | Wi-Fi已连、服务端已登记、板内地址已更新和真实新心跳必须分别取证；另一台电脑报告写入后，先查服务端新心跳与接入日志，没有上报时收集板端安全串口输出再定位，不把写入完成当作连通。 | 2 | 2026-11-05 |
| 教训 | windows-bash-runner-positive-selection | Windows 脚本验收应显式选择真实 POSIX Bash，完整执行语法检查、干跑与缺少输入的拒绝测试；WSL 启动器不接受 Windows 路径时先做解释器单变量对照。 | 1 | 2026-11-15 |
| 教训 | windows-runtime-clean-dependencies | Windows干净环境须显式安装默认预览、测试和运行时区依赖，并确认实际Bash入口；全局环境通过不能替代按交付说明复现。 | 1 | 2026-11-11 |
| 教训 | wms-local-mysql-ssd-runtime | OpenWMS：本地演示首次导入数据库时，先核对存储盘和数据目录。慢盘上的逐表建表拖慢启动时，给演示项目使用单独的本机实例与账号，并通过真实登录接口验证。 | 1 | 2026-11-18 |
| 有效信息 | admission-test-shared-assertions | 连续扩充admission输入矩阵时共用窄执行/断言helper，保留每组名称和参数矩阵，以真实提交、依赖调用计数和持久问题验证合同。 | 1 | 2026-11-14 |
| 有效信息 | agent-foundation-pipeline | 智能体服务按 references/agent-foundation.md 的固定流水线实现：接入（SSE、排队、幂等）→ 输入护栏（先于主模型）→ 意图路由（规则→语义路由→小模型，置信度 0.75/0.5，低于阈值追问不猜）→ LangGraph 工作流 → 工具契约（Pydantic 参数与返回、副作用级别、超时、幂等键、错误三分类）→ 结构化输出（校验失败重试 1 次后降级）→ 记忆（检查点 + Store，可看可删）→ 知识库（上下文前缀、向量+BM25+RRF、权限预过滤、引用）→ 输出护栏与审批 → 追踪与评测回归；超时与上限统一见底座 §16 | 1 | 2026-10-29 |
| 有效信息 | bk7238-runtime-uart2-passive-zero-byte | ART-3f4733e57f2f 的 UART2 日志速率由构建固定为 921600；COM7 在 115200（30秒、60秒）与 921600（30秒、90秒）四次只读冷启动窗口均为 0 字节，不能把刷写读回当成实体启动证据。 | 1 | 2026-11-18 |
| 有效信息 | browser-in-docker-handover | 容器内需人工验证的浏览器：Xvfb + 有界面 Chromium + x11vnc + noVNC，经应用自身登录的同源 WebSocket 代理暴露，shm 至少 1–2GB，--init，非 root + seccomp；WebRTC（n.eko）延迟低但需 UDP | 1 | 2026-10-28 |
| 有效信息 | chart-update-bench-sync-vs-complete | 比较图表库增量更新要同时测同步耗时和到完成时间：G2 与 Ant Design Plots 的渲染在异步任务里，同步耗时约 0.1 毫秒看不出代价；默认动画使到完成约 380 毫秒，关动画后 6 张图约 100 毫秒、20 张约 270-290 毫秒；ECharts setOption 同步约 1.2 毫秒每图。开发机合成数据、非线上，只比较量级。 | 1 | 2026-11-10 |
| 有效信息 | config-logging-standard | 配置文件与日志规范在 references/config-logging.md（卡 config-logging，规则 OPS-005、CONF-001~003、OBS-001~008）：网络与安全日志集中留存不少于 6 个月（网络安全法 2025 修正第二十三条）、个人信息处理记录 3 年、交易信息 3 年 | 1 | 2026-10-29 |
| 有效信息 | contract-as-merchant-key-for-agent-analytics | Agent 问数的商户主身份使用稳定 contract_key；铺位和门店只作为位置与历史映射对象，所有事实表先声明粒度再关联。 | 1 | 2026-11-16 |
| 有效信息 | crawl-arxiv-html-not-pdf-quote-check | 采集论文用 arxiv.org/html/编号 或 ar5iv 全文页：/pdf/ 与部分 abs 页取不到可核对正文，Medium、知乎、头条登录壳、政府与券商 PDF 同样取不到。写逐字摘录表时按来源网址子串加引文在归档正文中校验，同站点镜像统一发布方名称并排除镜像计数。 | 1 | 2026-11-10 |
| 有效信息 | demokit-hardware-public-proxy-boundary | DemoKit 公网演示应只暴露受保护的反向代理入口；硬件 WebSocket 与前台 HTTP 共用网关，但设备身份、短期票据和消息权限在应用层单独校验。 | 2 | 2026-11-12 |
| 有效信息 | finance-platform-release-validation | 发布验收要把健康检查、持久 SQLite 卷、独立迁移、秘密注入和登录后的业务链路放进同一份可复跑证据，构建通过不等于上线验证。 | 1 | 2026-11-12 |
| 有效信息 | fixed-city-scope-five-layer-enforcement | 把固定城市范围做成授权策略的一部分并在五层独立检查：授权策略、源库语句、镜像写入、Agent 查询、回答收尾；范围摘要进入缓存键前缀，范围变化使旧缓存整体失效；只靠前端过滤或提示词不可靠，并用注入测试证明。 | 1 | 2026-11-11 |
| 有效信息 | gateway-random-path-auth-request-upstream-name | 随机路径分享网关：用 Nginx auth_request 子请求询问应用，返回上游名与改写路径，再用 proxy_pass http://$变量 按名字引用已声明的 upstream 组转发（含 unix 套接字组）；授权结果在内容阶段求值，location 与内部转发不写端口数字，新增演示只改演示库。X-Accel-Redirect 官方文档未说明方法与请求体保留，不选。所有无效情形用同一页面与同一状态码防枚举。 | 1 | 2026-11-09 |
| 有效信息 | gateway-signed-ticket-for-self-rendered-pages | Nginx auth_request 网关授权后，由本服务自己渲染的页面（落地页、跳转、补斜杠）用服务端签名的 30 秒短时票据经授权响应头带出、再由 Nginx 原样下发给本服务；网关密钥只给授权子请求与失效页，不转发给任何上游，客户端自带的票据头被覆盖。票据的签发与校验已测，Nginx 的实际下发要在服务器上验证。 | 1 | 2026-11-09 |
| 有效信息 | gpu-inventory-20261105 | 本机有 NVIDIA GTX 1630 4GiB，但项目 .venv 是 torch 2.2.2+cpu、CUDA 不可用；云服务器 leyun-server 为 8 vCPU/30GiB，PCI 只有 Cirrus Logic 虚拟 VGA，无 nvidia-smi、ROCm 或 /dev/nvidia。 | 1 | 2026-11-05 |
| 有效信息 | gpu-realtime-api-boundary | 实时语音 API 桥接只转发设备音频和云端事件，不需要本机或云服务器 GPU；评估时必须分别核验硬件 GPU、当前推理后端和云 API 权限。 | 1 | 2026-11-05 |
| 有效信息 | hardware-reuse-evaluation-layers | 评估硬件仓库复用价值时，按固件运行时、后端服务、管理端、辅助服务和型号脚本分层，并把板级身份与编译产物列为不可直接跨型号复用项。 | 1 | 2026-11-16 |
| 有效信息 | highlight-false-positive-per-series | 重点或异常规则的误报要按序列而不是按点统计：纯噪声 60 点时 MAD>3.5 单点误报约 0.2% 但至少标出一点的序列约 9%；偏态数据不取对数几乎全部报警；周内周期不去季节性会把周末全标出；候选一多再叠加。上线前用历史数据影子运行校准阈值，并设业务实质性门槛和条数上限。合成模拟，非线上。 | 1 | 2026-11-10 |
| 有效信息 | mirror-blobs-engine-loaded-readonly-sql | 小规模业务库镜像到持久化 Redis 时用分区压缩块加元数据水位线，api 启动装载到进程内只读 SQL 引擎，守卫与范围重写保留；金额用定点小数，比例由程序计算；引擎选型需先通过轮子、许可证与离线锁定门禁并保留回落方案。 | 1 | 2026-11-11 |
| 有效信息 | money-by-deterministic-rule-service | 绩效、提成、折扣、单据金额由规则服务用整数分与 Decimal、显式舍入、AST 白名单表达式确定性计算并留可复算快照；模型只取数、解释、复核，工具参数里不放身份字段。 | 1 | 2026-11-02 |
| 有效信息 | multistore-native-copy-verification | 验收本机多店小程序时，使用仅API地址不同的运行文件副本和独立无外呼库，明确指定原工程基础库版本；真实原生选择回调后检查实际重启页面栈和两店资产。自动化桥在销毁节点时可能丢响应，先调度真实处理函数返回桥，再等原生新页状态；不使用setData伪造业务结果。 | 1 | 2026-11-04 |
| 有效信息 | new-domain-check-authoritative-ns | 新域名上线前先直接查权威 NS 的 A/AAAA，并用随机子域名排除泛解析；返回 NXDOMAIN 时需用户在 DNS 控制台添加 A 记录，期间远程预检 domain_dns/domain_https 失败属预期，不应反复申请证书。 | 1 | 2026-11-05 |
| 有效信息 | node-nginx-stand-in-for-browser-e2e | 开发机没有 Nginx 时，用几十行 Node 按生产规则（auth_request 子请求、命名上游、失效页命名位置）写一个替身，让浏览器端到端走完整路径（外部地址、落地页、失效页、静态与代理上游、跳转），比只测应用接口更能发现联调缺口（本次发现：失效页多了标题、停用的演示在落地页被直接省略）；替身只证明 014 一侧的行为，不能代替服务器上的 nginx -t 与公网验证 | 1 | 2026-11-10 |
| 有效信息 | node24-argon2-builtin-password-hash | Node 自 v24.7.0 内置 crypto.argon2()；OWASP 密码存储首选 Argon2id（最低 19 MiB、迭代 2、并行 1），scrypt 仅在前者不可用时使用，所以 Node 24 项目的密码摘要直接用内置 Argon2id，不引入依赖。 | 1 | 2026-11-09 |
| 有效信息 | opsplatform-policy-entry | 在 017-OpsPlatform 中把用户提供的租赁政策 Excel 复制为前端 policy 静态页与原表下载，并从智能问数入口用相对路径打开，能兼容 014-DemoKit 的随机前缀链接。 | 1 | 2026-11-11 |
| 有效信息 | project-mode-handoff-dev-ops | 项目模式下 Dev 读项目状态根 data/client 的 features.json（FN 编号、规则、标签）、intake.json（客户确认或改写的逻辑与客户提供的资料）和 changes.json，用 project.py link/trace 登记落点；测试用 @pytest.mark.fn 标功能（backend/conftest.py 钩子写进 JUnit properties）；向 Luz-Ops 交 OpenAPI、JUnit、迁移与恢复演练、监控证据，passed 由 Ops 登记。 | 2 | 2026-11-05 |
| 有效信息 | project-state-root-and-deliver-root | 项目状态根是 Luz-Project 会话的 raw 目录（LUZ_PROJECT_ROOT 指向它），放 project.json、台账、事实与 Crawl 前置检索记录；project.json 的 deliver_root 是项目目录，成果写到它的 docs 与实现目录；没有 deliver_root 的旧项目成果仍写项目根；给一个路径找状态根，先看该路径下有无 project.json，否则按项目目录名到 Luz-Project 输出根找。 | 1 | 2026-11-05 |
| 有效信息 | purple-dog-coldboot-audio | 紫色机器狗 ART-3f4733e57f2f 冷启动实测：stage340到stage341完成开机提示音任务并收到语音版本/音量回执；随后PAIR_STATUS进入state=2 reason=11，表示配网热点/门户路径在线但已保存网络的OTA验证失败。 | 1 | 2026-11-18 |
| 有效信息 | purple-dog-ota-wlan-address | 紫狗配网时必须填写当前电脑WLAN可达地址；本机当前为192.168.16.61，OTA请求验证返回WebSocket ws://192.168.16.61:8000/xiaozhi/v1/，Panabit路由地址10.10.10.181不能给设备使用。 | 1 | 2026-11-18 |
| 有效信息 | qa-agent-latency-causes-honest-progress | 优化问数智能体前先按证据拆出结构性原因：模型轮次、数据源保护闸门并发与间隔、缓存键是否规范化、缓存容量与淘汰策略、事件传输方式；进度条百分比用阶段权重加计划步骤权重并保持单调，不按时间估算；没有基线实测前不承诺性能数字。 | 1 | 2026-11-09 |
| 有效信息 | readonly-connection-diagnosis | 接入问数智能体前，先用 Bearer 鉴权的模型列表与最小聊天探针确认 API，再用 MySQL TCP、登录、SHOW GRANTS 和 information_schema 盘点；全程只读并按 schema/table/column 记录可见范围。 | 1 | 2026-11-06 |
| 有效信息 | reasoning-model-intent-max-tokens | 用推理型模型做意图判定时 max_tokens 要给隐藏推理留余量，300 会被截断导致输出不合格 | 1 | 2026-10-29 |
| 有效信息 | research-fetch-tips-wechat-gov | 读微信官方文档：developers.weixin.qq.com 的小程序页面直接抓取只返回导航，在地址后加 .md 才取到正文（pay.weixin.qq.com 的 /doc/v3/merchant/<编号>.md 同样可取）；npc.gov.cn 抓取报 SSL 错误，法律原文改读 cac.gov.cn、gov.cn、samr.gov.cn；标准状态以 std.samr.gov.cn 与 openstd.samr.gov.cn 的状态字段为准；WebFetch 经小模型摘要，数字、日期、规则落地前回原页核对。 | 1 | 2026-11-02 |
| 有效信息 | retail-metrics-no-universal-threshold | 商业综合体租售比有（租金+物管费）/销售额、仅租金/销售额、英文占用成本率含公摊三种口径；合理区间随品类与阶段而变，国内可得区间多为单一专栏、国外为投资机构转述 ICSC，机构报告与协会标准正文多为表单或 PDF 难取。做指标字典先声明口径，阈值进后台经营设置由用户确认。 | 1 | 2026-11-10 |
| 有效信息 | rfc9457-problem-json-negotiated | 框架里错误默认是 {code, message, data} 信封；请求头 Accept: application/problem+json 时返回 RFC 9457 问题详情（type 用不必解析的 URN，status 与 HTTP 状态一致，扩展成员 code、retryable、trace_id、errors[pointer, detail]），两种形态错误码与状态一致，且都不泄露内部信息。 | 1 | 2026-11-02 |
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

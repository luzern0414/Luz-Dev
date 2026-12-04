# 接入 Luz System 前端设计

分工：**Luz System 负责系统设计与界面的功能**（模块范围、架构、功能清单、页面、入口、标签栏、组件、按钮动作、流程与状态、原型的行为和硬件，均经用户按哈希批准）；**Luz Design 负责界面的全部视觉**（构图、卡片、按钮外观、图标、配图、动效、主题和原型的外观，令牌来自 `export_tokens.py`）；两者的分界见 Luz-Design `references/ui-ownership.md`；**Luz Dev 负责把它变成可上线的前端**：真实接口与数据、登录与权限、状态处理、构建、联调、发布。Luz Dev 不改变已批准的页面、流程、权限与层级；需要改动时退回 Luz System。

UI 交付：新界面默认按 Luz-Design `references/component-reuse.md` 的组件复用合同交付；用户明确要求严格沿用已有界面时保留原件、只改允许的文字，不能把换框架或重新配色当成文字修改，细则见 Luz-Design `references/ui-ownership.md`。完整 UI 包（ZIP）先经 Luz-System `publish.py --check-ui` 与 Luz-Design `ui_package.py check` 核验；页面与动作取自实际入口和已验证的需求合同，不从说明文档猜。Dev 接入真实数据、权限、错误恢复与服务：功能要变退回 Luz System，组件或视觉要变退回 Luz Design，原型数据不直接进入生产。本篇的接入流程只在用户授权生产实现时适用。

工具：`scripts/design_intake.py`（测试 `tests/test_design_intake.py`）。

独立 System 会话通过下文的批准文件与稳定编号交接。商业项目读取 Project 当前账本：第一批需求与方案、第二批四份开发说明、第三批可操作原型，随后形成实施基线。早期项目按已登记阶段读取。检查命令与项目事实位置见 [项目交接](project-handoff.md)。

## 1. 设计产物与稳定 ID

Luz System 会话目录 `E:\Skill输出\Luz-System\NNN-项目\`：根目录只有汇总页 `NNN-项目.html` 和 `raw/`，批准文件与过程文件都在 `raw/` 下。`design_intake.py` 的会话参数可以是会话目录或它的 `raw/`；有 `raw/` 但根目录还有别的文件的、没有 `raw/`（`99-delivery/` 在根目录）的早期会话也认，清单里的路径相对 `raw/`（没有 `raw/` 时相对会话目录），找不到的文件再到会话根目录找。

| 文件 | 内容 |
|---|---|
| `raw/99-delivery/MANIFEST.json` | 会话、各阶段文件路径 |
| `raw/99-delivery/APPROVALS.json` | 各阶段状态、批准人、时间、文件 SHA-256；原型另有浏览器验收截图哈希 |
| `raw/01-system/03-system-architecture.html` | 功能、页面、导航、组件、操作、数据实体、流程、状态、集成、角色 |
| `raw/01-system/04-system-design.html` | 系统设计（页面细节、状态、权限） |
| `raw/02-visual/visual-board.html` | 视觉方向与令牌 |
| `raw/03-prototype/interactive-prototype.html` | 可交互原型（模拟数据） |
| `HANDOFF.json`（可选，交给其他团队时才有） | 页面、流程、组件、素材、接口意图、假设、证据；没有时以上面的批准文件和绑定表为准 |

| ID | 含义 | Luz Dev 的对应工作 |
|---|---|---|
| `F-` 功能 | 业务功能 | 方案模块与功能目录条目 |
| `P-` 页面 | 页面 | 前端路由 / 小程序页面；标注 `data-page-id` |
| `A-` 操作 | 按钮、提交、跳转 | 绑定到接口或跳转；标注 `data-action-id` |
| `D-` 数据实体 | 业务对象 | 数据表与接口模型 |
| `I-` 集成 | 支付、人脸、短信、地图等 | 后端适配器 |
| `FL-` 流程 | 用户旅程 | 端到端测试用例 |
| `S-` 状态 | 加载、空、错误、成功、禁用… | 每个页面的状态实现（UI-001） |
| `R-` 角色 | 用户、店员、管理员 | 权限码与数据范围 |
| `C-` 组件、`N-` 导航 | 复用组件、导航 | 组件库与导航结构 |

## 2. 接入步骤

```powershell
# 1) 核验：阶段已批准，且文件与批准时的哈希一致（原型还核验浏览器验收截图）
python -X utf8 scripts/design_intake.py inspect "E:\Skill输出\Luz-System\NNN-项目" --require architecture,system_design,prototype --out <方案会话>\raw\design-intake.json

# 2) 生成绑定表：每个操作 / 实体 / 集成 / 页面一行
python -X utf8 scripts/design_intake.py bind "<会话目录>" --out <项目>\packages\contracts\design-bindings.json

# 3) 填写绑定表（与 OpenAPI 契约同时完成），检查
python -X utf8 scripts/design_intake.py check <项目>\packages\contracts\design-bindings.json

# 4) 实现前端后检查覆盖：每个操作与页面都在源码中实现，没有残留原型模拟数据
python -X utf8 scripts/design_intake.py check <绑定表> --frontend <项目>\apps\miniprogram --frontend <项目>\apps\admin
```

平台演示会话（`approval_mode` 为 `authorization`，生成前一次签署）只用于销售演示，`inspect` 拒绝把它接入生产开发；开发从逐阶段批准的会话开始。

绑定表每个操作的 `kind`：`api`（填写“方法 路径”）、`navigate`（页面跳转）、`local`（纯前端交互）、`platform`（微信能力，如 `wx.requestPayment`，在 notes 说明）、`n/a`（说明原因）。设计更新后再次 `bind` 会保留已填内容，并把设计中删除的行标记为 `removedFromDesign`。

## 3. 实现规则

| 规则 | 做法 |
|---|---|
| 保留 ID | 页面根元素与操作控件保留 `data-page-id`、`data-action-id`（或在组件中用常量标注），用于覆盖检查、埋点与自动化测试 |
| 替换模拟数据 | 原型中的 `data-fixture-id` 与 DEMO 数据全部换成接口数据；正式代码不引用 mock 目录（PROC-001） |
| 状态 | 原型中每个 `data-state-kind`（加载、空、错误、成功、禁用）都要由真实接口状态驱动，补齐超时、离线、无权限、登录过期 |
| 令牌 | 使用 Design 批准的组件令牌，并显式覆盖组件库默认的成功、选择、聚焦和交互变体。将产品实际渲染的页面和状态交给 Ops 对照 [Design 成品要求](../../Luz-Design/docs/design/hard-rules.md) 核验。 |
| 新增交互 | 前端出现设计中不存在的 `A-` 操作时检查失败；先回到 Luz System 补设计并重新批准 |
| 技术约束 | 实现中发现平台限制（例如支付必须先查单再展示结果）时，把约束与选项写给 Luz System，由其更新设计 |
| 结果页 | 支付、提交、异步任务的落点按 `references/result-patterns.md` |
| 对照验收 | 关键页面截图与原型验收截图对照，差异写入实施记录 |

Element Plus 在应用主题统一接入 primary、success、warning、danger 的组件变量，并覆盖 hover、active、light 与 dark 变体。Vant 或小程序按所选版本在主题配置覆盖 Button、Radio、Checkbox、Switch、Tag 和成功图标。用实际组件触发选中、提交成功和失败，交 Ops 逐页运行 Design 检查。技术手册和阅读页面使用各自的文档模板。

在实现前用 [System 的任务路径](../../Luz-System/references/ui-standards.html#short-task-paths)核对入口、动作编号、必要确认和筛选归属。就近入口复用同一业务命令、权限校验与状态迁移。按合同恢复筛选、对象与焦点，错误区保留可恢复数据。布局和移动视口按 [Design 的移动产品页](../../Luz-Design/docs/design/app.md#手机浏览器中的稳定界面)验收。

## 4. 技术栈对应

| 端 | 默认 | 说明 |
|---|---|---|
| 小程序 | 原生小程序 + TDesign 小程序版 / Vant Weapp / WeUI（控件一律用库的真实组件，令牌经主题变量落到组件） | 页面目录对应 `P-`；请求统一封装（MP-001） |
| 管理后台 | Vue 3 + Vite + TypeScript + Element Plus（控件一律用库的真实组件，令牌经主题机制落到组件） | 路由对应 `P-`；按钮权限对应 `R-` 与权限码 |
| 移动 App | Flutter / React Native | 同上 |

契约：`packages/contracts/openapi.yaml` 是前后端唯一接口来源，前端客户端由它生成；绑定表中的 `api` 必须在 OpenAPI 中存在。

## 5. 门禁

- 方案的“页面与前端接入”章节写明：设计会话路径、各阶段批准状态、页面 / 操作数量、绑定表位置。
- 设计未批准或哈希不一致时，前端开发不开始（`inspect --require`）。
- 交付前 `check --frontend` 通过：操作与页面覆盖 100%，无模拟数据残留，无未设计的操作。

# 后端（backend）

本目录是 Luz Dev 的后端基线：包含架构规范、编号业务模块、可复用代码、契约、迁移与部署配置。先阅读 `SPEC.md` 与 `MODULES.md`，再只加载当前任务需要的模块文件。

## 入口与目录

| 路径 | 作用 |
|---|---|
| `SKILL.md` / `WORKFLOW.md` | 开发技能的入口与交付门禁（位于上一级） |
| `SPEC.md` | 分层、接口、错误码、幂等、并发、安全、测试与交付总则 |
| `API.md` | 接口通用约定（路径、请求与响应头、分页、错误码摘要）与“模块 → 接口表”索引 |
| `CONTRACTS.md` | 每个模块的公开导出（跨模块只调这些）与支付业务注册 |
| `ROUTING.md` | 网关路由、版本与灰度 |
| `SECURITY.md` | 认证、授权、输入输出、支付回调与 API 安全 |
| `MICROSERVICES.md` | 服务边界、数据归属、事件、Saga 与降级 |
| `MODULES.md` / `MODULE-TEMPLATE.md` | 编号模块目录与模块文档骨架 |
| `app.py` | 启动顺序（日志 → 运行配置 → 数据库 → 模块）、按功能开关自动发现并装配编号模块路由 |
| `config/runtime/` | 运行配置：`base.toml`（全部键与默认值）+ `dev.toml` / `staging.toml` / `prod.toml`（只写差异）；服务端热加载，字段说明在 `00-framework/code/luzback/runtime_config.py` |
| `NN-<name>/MODULE.md` | 当前模块的职责、数据、状态机、接口、并发与测试契约 |
| `NN-<name>/code/` | 可复用实现；只修改当前任务涉及的模块 |
| `alembic/` | 数据库迁移 |
| `deploy/` | 容器、环境与部署示例 |
| `tests/` | 跨模块测试：集成主链路、路由装配与冲突、`jobs list`、事件契约、迁移 |

## 模块

模块目录、分类、状态（标准 / 基础 / 规划）、规则、事件、权限码与定制点只在 `MODULES.md` 维护；跨模块可调用的导出见 `CONTRACTS.md`。目录编号是稳定引用，不表示所有模块默认随项目启用。

## 运行

依赖为 Python 3.12+：运行时依赖在 `requirements.txt`，开发与测试另装 `requirements-dev.txt`（含 pytest）。

~~~powershell
# 在 backend/ 目录执行
python -m pip install -r requirements-dev.txt
$env:PYTHONPATH = (Get-Item */code).FullName -join ';'   # 模块包在各 NN-name/code 下；python -m 运行模块命令前先设（pytest、alembic、uvicorn app:app 会自己补）
python -X utf8 -m pytest -q                 # 全部模块测试 + 跨模块测试（tests/）
$env:LUZ_DATABASE_URL = "sqlite:///./luz-dev.db"
alembic upgrade head                        # 建表（全部模块）；改模型后 alembic revision --autogenerate，CI 跑 alembic check
python -m admin_rbac.bootstrap --seed       # 同步权限码与内置角色（每次发布）
python -m admin_rbac.bootstrap boss 店长     # 首次部署：创建首个超级管理员（临时口令只显示一次）
uvicorn app:app --reload                    # API
python -m app_settings sync                 # 同步文案种子 23-app-settings/seed/texts.toml（每次发布，幂等）
python -m jobs list                         # 列出全部定时任务与事件订阅；python -m jobs worker / scheduler 运行
python -m luzback.config_check --env all    # 按字段说明检查三个运行配置文件并打印版本（CI 与发布前）
~~~

`LUZ_FEATURES` 控制模块装配（未启用的模块不导入、不暴露接口；表仍由迁移建立；23-app-settings 是基础设施，总是装配）。数据库、密钥和外部服务配置等部署参数与秘密通过环境变量提供；超时、上限、限流阈值、开关、日志级别等运行参数写在 `config/runtime/*.toml`，进程启动时校验（失败逐条打印后退出），运行中改文件即热加载（`assets/deploy/RUNBOOK.md` §5）；生产启动时 `Settings.assert_production_safe()` 检查框架配置并执行各模块用 `register_production_check` 登记的检查（identity、wechat_pay、wechat_mp），任何一项不通过即拒绝启动。

### 运行参数

字段类型、范围、热加载和客户端可见性由 `00-framework/code/luzback/runtime_config.py` 声明。模块通过 `luzback.module_config.ModuleConfig` 读取当前值。旧环境变量仍设置时，启动记录 `config.unknown_env` 并提供对应的新键。在测试中用模块的 `set_config(...)` 或 `luzback.testing.override_runtime(...)` 注入，测试结束后撤销。

### 业务配置

模块用 `luzback.business.declare_business_settings` 声明键，由 `23-app-settings` 的 `business_settings` 保存值。业务逻辑通过 `business_value(db, key, store_id)` 读取，未设置时取声明的默认值。修改高风险设置前重新验证身份，并记录变更审计。

## 模块使用方法

1. 页面、操作、实体与接口意图来自已批准的 Luz System 会话：`tech_plan.py design NN --session <会话目录>` 登记，`design_intake.py bind` 生成绑定表（上一级 `SKILL.md`、`references/design-integration.md`）。
2. 启用哪些模块、本项目的参数与偏离记在技术方案的标准模块表（`tech_plan.py standard NN --module … --set … --deviation …`），偏离只通过模块 MODULE.md 的定制点实现。
3. 阅读所选 `NN-<name>/MODULE.md`，先确定数据所有权、事务边界与状态机，再实现代码。
4. 契约变化先改 MODULE.md §6（接口）或 `CONTRACTS.md`（跨模块导出），再修改生产者和消费者。
5. 为正常、非法状态、权限、重复请求、并发、依赖失败与恢复路径补测试。
6. 在实现报告里记录设计 ID 到实现和测试证据的映射（项目模式是 `docs/02-产品开发/06-实现报告.html`，独立调用写进会话 `raw\`）。

## 职责边界

- Luz Dev 负责 API、数据模型、事务、权限执行、审计、缓存、后台任务和部署实现。Luz-Ops 根据验证与恢复证据审查发布。
- Luz System 负责用户角色、流程、页面层级、组件、交互状态与接口意图（交接契约），Luz Design 负责视觉令牌与素材规范。
- 平台限制导致用户体验变化时，先向 Luz System 提供约束和选项并更新交接，不在后端或前端静默改写已批准体验。
- 页面到 API 的绑定不作为后端设计的依据；以各模块 `MODULE.md` §6 与 `CONTRACTS.md` 的实际契约为准。

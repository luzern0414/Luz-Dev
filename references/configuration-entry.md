# 统一配置入口与日志自动清理

系统参数统一从项目 `config/config.toml` 找到来源。应用、Nginx、Docker、PostgreSQL、Redis、监控、宿主机和发布、备份、采集等工具的非秘密参数都在同一个 `config/` 树里；组件原生文件仍保留原生格式。每个参数只有一个维护位置，生成文件、环境注入、服务器副本都是它的派生物。这个入口是文件与命令，不创建后台配置页面。经营规则和文案仍在数据库。

## 1. 创建与检查

在批准的项目中创建配置；技能维护测试只能使用隔离目录。初始化拒绝覆盖已有目录，已有项目按第 5 节迁移。

```powershell
python -X utf8 scripts/config_bundle.py init <项目>/config
python -X utf8 scripts/config_bundle.py check <项目>/config/config.toml
python -X utf8 scripts/config_bundle.py render <项目>/config/config.toml
```

`init` 复用技能里的 `backend/config/runtime/`、部署与监控模板，生成完整的配置树。字段与模板需要按项目实值填写，示例域名、appid、镜像版本、证书和密钥引用不能直接作为上线实值。配置工具需要 Python 3.11+ 与 PyYAML；清理器只依赖标准库。把 `config_bundle.py` 与 `log_cleanup.py` 一起复制到项目脚本目录；主机清理脚本的部署路径在总入口登记。

| 入口/来源 | 管理范围 | 生效 |
|---|---|---|
| `config/config.toml` | 组件清单、原生文件位置、负责人、检查命令、生效方式、秘密引用；日志轮转、留存、定时、限额、告警参数 | 先 `render`，再按下面各消费者生效 |
| `config/runtime/*.toml` | 应用与智能体的超时、开关、上限、日志级别；base 加 dev/staging/prod 差异 | 模型里 `reloadable` 为真时热加载，其他键重启 |
| `config/system/api.env`、`config/deploy/docker-compose.prod.yml` | 服务环境、地址引用、网络、端口、副本、连接池、资源/健康检查，PostgreSQL 参数与容器挂载 | 重建相关容器；数据库参数按实际 pg_settings.context 处理 |
| `config/nginx/nginx.conf`、`config/redis/redis.conf` | 网关 TLS、超时、限流、访问日志；Redis 连接、持久化与内存 | Nginx `-t` 通过后 reload；Redis 按项目验证后的重启流程 |
| `config/monitoring/` | Prometheus 抓取、告警规则、Alertmanager 路由、导出器、Grafana | 各组件校验后 reload；只支持启动参数的项重启 |
| `config/system/sysctl.conf`、`config/tools/*.env` | 宿主机内核参数；发布、备份、恢复、命令位置与阈值 | 系统变更按主机验证；工具下次运行生效 |
| `config/generated/` | Docker 日志变量、journald 策略、Loki 片段、清理 service/timer、告警与预期指标 | 派生物，只由 render 生成 |
| 外部密钥文件/密钥服务 | 口令、令牌、私钥、带凭据的连接串；总入口只登记 `secret_refs` | 按轮换协议，不回写到 config |

新组件、工具、客户端库或系统调优参数也按这个表登记，不另开散落的配置入口。纯协议常量可留代码；可调的数字、地址、名单、路径与开关进入 config。跨组件共用同一值时由同一个源键生成或引用，不能各手抄一份。组件没有可变参数时登记“不适用”的范围和依据。

每个原生字段在模型或相邻注释说明类型、默认、单位/范围、用途、负责人、生效方式；高风险、客户端可见性和秘密引用按配置主规范。总入口只登记文件级边界，不代替 Nginx、PostgreSQL 等完整字段校验。部署说明中的数字是解释，不是另一个参数源。

`check` 检查缺失/额外/重复登记、路径越界或链接、类型/范围、最低留存、所有环境的 TOML 语法、JSON/YAML 语法、env 秘密变量和生成物是否过期。返回 `native_checks: not_run`，组件的检查命令列在输出里。它不证明应用语义校验、Nginx/Redis 启动、PromQL 执行或通知送达已成功。运行配置仍需 `python -m luzback.config_check --env all --dir <config/runtime>`；其他原生验证在目标容器或预发环境执行并保存输出。

本 Compose 模板还校验实际绑定：`log_cleanup.textfile_dir` 生成采集器与三个工具共用的 `LUZ_TEXTFILE_DIR`；`tools/backup.env` 的 `WAL_DIR` 生成 PostgreSQL 挂载使用的 `LUZ_WAL_DIR`；工具的 Compose 路径只由 `LUZ_CONFIG_ROOT` 推导。`exporter_job` 必须引用实际采集 node-exporter 的 Prometheus job。改后需 render；独立覆盖这些值、断开挂载或移除清理告警引用会使 check 失败。改用其他编排平台时，项目须提供等价的绑定检查。

工具 `.env` 只写 `NAME=字面值`，带空格的值加引号，注释独占一行；不支持命令、变量展开或重定向。生成路径允许字母、数字、空格和路径分隔符等普通字符，拒绝 shell/systemd 展开符号。部署三个工具时同时复制 `assets/deploy/config-env.sh`；它统一加载所选 config 树，生成值覆盖旧环境变量。CI 必须运行 config_bundle 的 check，不能自动 render 后掩盖未提交的配置变更。

## 2. 三层日志生命周期

| 层 | 自动清理方式 | config 中的参数与限制 |
|---|---|---|
| Docker/容器标准流 | Docker json-file 原生轮转，超出文件数移除最旧文件 | `container_logs` 的大小与数量；生成 logging.env 供 Compose 使用；变更后已有容器必须重建。外部脚本不得删除 Docker 内部文件 |
| 宿主机 journal/本地已关闭归档 | journald 原生容量/时间策略；专用归档由本页清理器与 timer 执行 | `journal` 的缓冲期限、容量与保留空间；`log_cleanup` 的周期、目录、限额、超时和逐类保留天数 |
| 集中日志与长期留存 | 日志平台生命周期；Loki 用 Compactor | `central_logs` 生成 Loki 片段：开启 retention、配置删除请求存储、删除延迟、并发、周期与逐类期限；项目合入实际配置并验证 |

本地缓冲和备份保留天数不能代替集中日志留存。默认网络/运行/安全日志取 184 天以保守覆盖六个日历月；审计归档底线取 366 天；涉及更长义务时提高 `minimum_days`。本工具不清理数据库审计记录、订单和会计凭证。按 `config-logging.md` §3.9 确定项目适用期限，不能通过调低参数绕过底线。

主机工具标准流由 systemd/journal 收集；定时备份示例使用 `systemd-cat`，人工发布可用 `systemd-cat -t luz-release <release.sh> deploy <镜像>`，CI 发布保存流水线输出并按配置集中归档。release.sh 不再另写无上限的 release.log。已有 backup.log/release.log 先停写、归档并标为 `.closed` 后才纳入清理。发布状态与 history.tsv 是版本/审计依据，按独立审计保留要求处理，不能混入普通工具日志目录。

Loki 还需 TSDB/v13、24h 索引周期、单实例 Compactor、持久化删除标记及实际存储权限；留存执行周期必须是压缩周期的整数倍。`generated/loki-retention.yml` 是片段，不是可直接启动的完整服务配置。类别覆盖依赖采集器实际设置 `category=security/audit`；漏标签会用全局期限，交付时必须抽查。修改期限不追溯已摄取日志。对象存储兜底生命周期只匹配租户块前缀，期限晚于日志保留期加删除延迟；禁止整桶按年龄清理，不能删索引、集群种子、删除请求或规则文件。

## 3. 本地归档清理契约

1. 归档生产者先关闭文件/完成压缩，更新时间，再原子改名为 `*.log.closed`、`*.jsonl.closed` 或 `*.log.gz.closed`、`*.jsonl.gz.closed`，放入总入口指定的专用分类目录。日志写入者不得继续写 `.closed` 文件。当前应用与 Nginx 仍走 stdout；这一步用于主机工具或项目新增的独立归档。
2. 清理器按关闭时的 mtime 计算整日保留期；到期含边界。活动日志、子目录、符号链接、Windows junction/reparse point、多重硬链接一律保留，不做递归删除。状态和指标目录与归档目录分离；这些目录仅允许受信任的归档生产者/清理账号写入。
3. `legal_hold=true` 保全整类归档；同名 `.hold` 旁文件保全单份。锁定/保全未解除不能删除；任何人不能用缩短期限代替解除程序。源文件变更、文件身份变化或路径异常则跳过/失败。
4. 一轮只有一个实例；OS 文件锁在进程退出时释放。每轮有扫描数、删除文件数、删除字节与耗时上限；最旧的已扫描文件优先。超大文件和剩余到期文件计入 backlog；扫描截断或耗时超限计失败。单次文件系统调用返回后再检查耗时，不能强行中断该调用；超限后不再删除，也不推进成功时间。
5. 默认预演，预演不删文件、不创建状态、不更新“上次成功”。`--apply` 只用于批准的部署或隔离测试。生产接入先预演核对候选，再启用定时器。

```powershell
python -X utf8 scripts/log_cleanup.py --config <项目>/config/config.toml
# 仅在隔离测试或已批准的日志清理部署中使用：
python -X utf8 scripts/log_cleanup.py --config <项目>/config/config.toml --apply
```

每次真实执行输出单行 JSON：`log.cleanup_started`、`log.cleanup_completed` / `log.cleanup_failed`，带 `run_id`、配置摘要、逐类候选/删除数与字节、积压、保全数、扫描是否截断、耗时与错误类型，不输出日志正文、文件名或秘密。状态存 `cleanup-state.json`，原子更新；失败保留最近成功时间，失败计数递增。定时器的 journal 输出也必须被采集。

状态结构在删除前校验。损坏时不删除，保留原状态以供恢复，输出 `InvalidCleanupState` 失败事件和指标；无法信任的历史成功时间按 0 暴露，不能当作新成功。先停止调度，从可信副本修复状态并预演，再恢复；故障期间不能根据重置的计数推断历史失败次数。

## 4. 调度与告警接入

`render` 只生成文件，不安装或启动任何服务。部署时按 `installed_config`、`script`、`root`、`state_dir`、`textfile_dir` 准备路径与权限；配置是只读输入，状态与归档目录可写。采用下列顺序并保存证据：

1. 在隔离目录验证到期/未到期/活跃/保全/链接/重复执行/失败；预演确认生产范围。
2. 复制生成的 `.service`、`.timer` 到 systemd 单元目录，运行 `systemd-analyze verify`，`daemon-reload` 后启用定时器；周期变更后重新 render、验证、重启 timer，不能只改 TOML 就声称周期生效。非 systemd 主机用既有调度器调用同一命令，间隔仍从总入口生成。
3. 将预期指标 `luz-log-cleanup-expected.prom` 发布到 textfile 目录；清理器在同目录更新 `luz_log_cleanup.prom`。新建指标/生成物目录权限为 755、公开文件为 644，已有目录及祖先权限需部署时核验；状态目录保持受限。Compose 按生成变量挂载 textfile，Prometheus 以目录挂载配置和生成规则，原子替换后重载能看到新文件。
4. 按配置部署 `journald-luz.conf` 并验证宿主机轮转；集中平台按第 2 节接入其生命周期。
5. 运行 `promtool check rules`，再做失败、停跑/从未运行、指标文件未安装、持续积压四类触发与恢复测试；核验 Alertmanager 实际送达和负责人接手。

| 规则 | 指标或判据 | 阈值来源 |
|---|---|---|
| `LogCleanupFailed` | 逐类 `last_status=0` | `failure_after_seconds` |
| `LogCleanupStale` | 距最近成功超时，或有 expected 却从无成功指标 | `stale_after_seconds`、`missing_after_seconds` |
| `LogCleanupMetricsMissing` | 对应 `exporter_job` 可抓取，但没有 expected 指标 | `exporter_job`、`missing_after_seconds` |
| `LogCleanupBacklog` | 持续存在到期未删除文件 | `backlog_after_seconds` |

新规则都带 `owner` 和 `runbook`；期望指标是部署清单，不靠任务自己首次成功才创建。配置损坏导致清理器启动失败时不会删除任何文件；若无法安全确定指标路径，失败由 JSON/journal 和随后停跑告警体现。Exporter 整体不可用还要依赖已有基础监控，不能把无数据当作正常。

## 5. 已有项目迁移与交付证据

1. 保存当前配置与有效值，建立 config 总入口；旧 `/etc/luz/api.env` 中的非秘密参数移入 `config/system/api.env`，秘密移入外部受限文件。网关网段、环境等已在 Compose 定义的项不得重复保留。
2. 迁入 Nginx、Redis、监控、系统和工具配置，登记各文件与秘密引用；服务器的原生路径变为 config 源的挂载/发布副本。Redis 的 requirepass 单独由 secret 引入。
3. `init` 不覆盖旧 config；可在会话 raw 中生成参考树，逐项合并到已批准的项目。保留应用代码的现有配置适配器，更新注入与挂载；删除旧参数副本前核对每个消费者。
4. 校验、生成、原生验证后，按 hot-reload/reload/restart/next-run/provision 的区别发布，并记录版本与回滚方法。调用 `release.sh`、`backup.sh`、`verify-restore.sh` 时只用 `LUZ_CONFIG_ROOT` 选择配置树，普通调优值不再临时散落到环境变量。
5. 交付至少附：配置清单与 check 输出、全部环境的应用语义校验、组件原生验证、运行版本/回滚、日志清理边界及真实调度、四类告警触发与恢复、集中存储到期删除证明。静态检查或模板存在不能替代后四项。

依据：Docker [json-file](https://docs.docker.com/engine/logging/drivers/json-file/)、Nginx [控制与日志重开](https://nginx.org/en/docs/control.html)、Grafana Loki [日志留存](https://grafana.com/docs/loki/latest/operations/storage/retention/)、Prometheus [告警规则](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)。

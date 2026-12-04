# Luz Dev 经验库

保存每次调用沉淀的偏好、教训与事实，以及任务经验记录、已验证的 Playbook 和可复用实现。

## 两类条目

| 存放位置 | 内容 | 写入 | 上限 |
|---|---|---|---|
| `notes.json` | 偏好（preference）、教训（lesson）、事实（fact），每条一句通用原则；与 Luz-System、Luz-Design、Luz-Writing 同一结构与命令 | `record_experience.py note --kind … --key … --text … [--why …] [--scope …] [--codified …]`，另有 `list`、`search`、`prune`、`check` | 印在规则卡上的：偏好 80、教训 120、事实 120；不上卡的另算，共 240 |
| `records/EXP-*.md` | 一次任务的完整经验：摘要、决策、失败尝试、证据、可复用候选 | `record_experience.py record --key … …` | 有效记录 120 |

`notes.json` 的结构：`{"schema_version": "1.0", "caps": {...}, "notes": [...]}`。每条有 `key`、`kind`、`text`、`uses`、`first_seen`、`last_confirmed`（年-月-日），可选 `why`、`scope`、`codified`，被替换过的再带 `previous`（`text`、`replaced_at`）。

- **范围。** `--scope project` 只属于某个项目（正文写明项目），`--scope maintenance` 只在维护本技能时用，`--codified "<规范页 › 小节>"` 表示规则已写进规范页。这三类仍可检索，但不印在规则卡上，也不占上卡的上限。
- **替换，不堆积。** 同一 key 再写即替换文字（旧文留一份 `previous`，`uses` 加一）；另一 key 下的相同表述转为确认原记录。超限时先清理使用最少、确认最早的条目。
- **检查。** `list [--kind]` 查看；`prune` 执行上限、列出 180 天未确认的条目，并弃用超出 120 条的经验记录；`check` 对重复 key 或表述、缺字段、超限和私密数据报失败，`validate_skill_package.py` 会运行它。`INDEX.md` 在每次写入后自动重建。
- **只测试与演练用。** `LUZ_EXPERIENCE_STORE=<另一个 notes.json>` 让 `note`、`list`、`search`、`prune`、规则卡和“本次沉淀”门禁改用该文件，不动技能自己的经验；真实交付不设置。

## 记录状态

- candidate：来自单次任务，可用于检索和观察，不能作为默认规则。
- verified：有测试、生产结果或用户确认支持，可被后续方案引用。
- deprecated：已失效或被替代，保留历史，不再用于新任务。

每条记录有主题 `key`。活跃记录已用该 key 时原地更新：合并证据与标签，旧摘要留一份 `previous`，未验证的回到 candidate，不新增第二个 EXP 编号。

```powershell
python -X utf8 scripts/record_experience.py record --key payment-callback-idempotency --title "支付回调幂等处理" --task-mode implementation --plan "E:\Skill输出\Luz-Dev\006-健身房下单小程序\006-健身房下单小程序.html" --summary "使用持久化事件标识过滤重复回调。" --tag payment --tag idempotency
python -X utf8 scripts/record_experience.py promote EXP-0001 --evidence "test:test_payment_callback_replay"
```

## 使用流程

1. 任务开始时运行 `record_experience.py search <关键词> [--kind preference|lesson|fact|record]`，应用匹配的偏好与教训，优先读取 verified 资产。
2. 每次调用结束前用 `note` 写入或确认至少一条偏好、教训或事实，再用 `tech_plan.py sediment NN --key <key>` 登记到方案的“本次沉淀”；产出了可复用做法、失败分析或值得保留的证据时，再用 `record` 记录任务经验，同一主题沿用原 key。
3. 证据充分后用 `promote` 转为 verified。
4. 规则失效时用 `deprecate`，写明原因和替代经验。

知识单向流转：经验记录（证据）→ 核验 → 规范规则、模式或功能目录条目。通用教训附来源与核验日期进入 `references/standards.json`；可复用的模块逻辑形成带测试代码的模式和功能目录条目。

## 复用边界

可复用代码必须包含说明、依赖、最小示例、测试和已知限制。不得保存真实凭证、商户数据、支付私钥、易变价格、未经验证的代码或个人敏感信息。仓库是公开的：姓名、手机号、邮箱、微信号、客户或公司名称、本机路径不写进经验，`note` 会拒绝；确需保留的只能放在 git 忽略的 `*.local.json` 中。代表客户调用技能的程序只写通用经验：先搜索并确认已有 key，不新增重复条目，不记录客户上下文。

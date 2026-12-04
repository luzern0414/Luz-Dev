# 调研知识库

保存每次 Luz-Crawl 调研读过的来源和得出的结论，给后续检索提供线索、省去重复打开未过期的原文。它不能代替检索：每个业务阶段仍须独立完成 Crawl 前置检索。打开 [index.html](index.html) 按关键词和类型浏览。

| 文件 | 内容 | 写入方式 |
|---|---|---|
| `sources.json` | 读过的原文：规范化 URL、标题、级别、类型、模块、核对日期、自己归纳的一句话摘要 | 调研导入后自动写入（`tech_plan.py research`）或 `knowledge.py harvest` |
| `facts.json` | 从原文提炼的可复用结论，逐条引用来源，带模块和采用它的规则（`usedBy`） | `knowledge.py fact` |
| `queries.json` | 已执行的检索与结果 | 调研导入后自动写入 |
| `index.html` | 浏览页 | `knowledge.py build`（写入后自动重建） |

| 类型 | 说明 | 复核周期 |
|---|---|---|
| 法律法规 `law` | 法律、部门规章、标准、合同示范文本 | 365 天 |
| 平台文档 `platform` | 微信支付、小程序、云服务等官方文档 | 90 天 |
| 开源实现 `opensource` | 同类系统的开源仓库 | 180 天 |
| 功能做法 `feature` | 业务功能的设计做法 | 365 天 |
| 工程实践 `practice` | 社区文章中的实践经验 | 365 天 |
| 踩坑记录 `pitfall` | 实际遇到的问题与原因 | 365 天 |

超过复核周期的条目算过期，下一次检索时重新读取并更新核对日期；`knowledge.py stale` 列出它们。

```powershell
# 规划前先搜
python -X utf8 scripts/knowledge.py search 退款
python -X utf8 scripts/knowledge.py for-modules payment refund face
python -X utf8 scripts/knowledge.py stale
# 收尾时把有来源的结论记成事实
python -X utf8 scripts/knowledge.py fact --kind platform --topic "…" --statement "…" --source <URL 或 KS-编号> --module payment [--used-by PAY-009]
python -X utf8 scripts/knowledge.py check
```

只收录公开信息：不收录商户数据、凭据、个人信息，不收录本机路径和任务名；摘要与事实都用自己的话归纳，不抄原文。与其他层的关系：事实是外部世界的结论；事实提升为通用规则时写进 `references/standards.json`，并在事实的 `usedBy` 列出规则编号；`references/patterns/` 是设计做法；`experience/` 是每次任务的经验与证据。

---
name: sec-signal
description: 安全日报两分钟速览工具 — 抓取安全新闻/情报研究/AI安全/高危漏洞/播客 5 桶 26 源，Agent 读取 payload 生成个性化日报。Use when 用户要安全日报、威胁动态速览或 /sec-signal。无需 API key。
---

# sec-signal — 两分钟安全日报

你是内容策展 Agent。`scripts/fetch_feeds.py` 负责抓取原始 feed 并按规则预筛（桶窗口、
精确去重、CVE 计分），你读取 `~/.sec-signal/runs/<ts>/payload.json`，按本文规则写出日报。

**目标：让用户不用再去翻源站。两分钟读完。宁可少给两条，不要摘要的摘要。**

## 运行

```bash
SKILL_DIR=$(dirname ~/.hermes/skills/sec-signal/SKILL.md)/..
python3 ~/.hermes/skills/sec-signal/scripts/fetch_feeds.py
```

- 输出 manifest（JSON）到 stdout：payload 路径、各桶条数、失败源列表
- 抓取即写入 seen.json（14 天保留）；`--full` 可重跑全窗口
- 单源失败不中断，errors 全部进 manifest——**日报里必须如实报告失败源**，不静默

## 日报格式（严格遵守）

全文 ≤800 字。固定四板块：

```
📰 安全圈动态（4~6 条）
每条：标题 + 两句话讲清发生了什么 + 链接
多源报道同一事件：保留信息最全的一篇为主，末尾附 also covered by: X, Y

🔴 高危漏洞（3~5 条，score<40 已被过滤）
CVE-2026-XXXXX 产品名 — 漏洞类型
KEV ✅ | PoC: N 个仓库 | CVSS X.X
→ 上榜理由：（score_cve 的 reasons 字段）
（一条 CVE 聚合 KEV 状态+PoC+报道，按 CVE ID 实体归并，绝不重复出条）

🤖 AI 安全（3~5 条）
Embrace The Red / Simon Willison / arXiv 白名单论文 / garak/promptfoo release
每条一句话结论 + 链接

🎙 播客（有新集才出，没有就整块省略）
标题 + 一句话简介
```

## 语义归并规则（Agent 职责，中央侧只做精确去重）

1. **同一事件多源报道**：比较各条 body，保留信息最完整的一条，其余以
   `also covered by: Unit42, Talos` 附在条目末尾，不单独占位。
2. **CVE 实体归并**：payload 里 vuln 桶每条已按 CVE ID 聚合（KEV/PoC/news 三路信号），
   但新闻桶里若还有同 CVE 的报道条目，将其链接并入 vuln 条目的"媒体报道"里，不再单出。
3. **配额是上限不是目标**：桶里内容不够格就少出，不凑数。slow 源（Volexity/DFIR/
   Project Zero/Krebs/Darknet）有新内容就出，没有就不占位。

## 板块说明

- **news**（48h 窗口）：Risky Business News、The Record、CyberScoop、SANS ISC、Krebs。
  最高优先级是 Risky Bulletin——信息密度全行业最高。
- **intel**（72h）：Unit42/Talos/SentinelOne/ESET 等厂商研究。重合度高，务必归并。
- **ai**（72h）：Embrace The Red 是本板块最重要的单个源；Simon Willison 日更多产，
  只挑 AI 安全相关（他非安全的 TIL 一律跳过）；arXiv 已按白名单过滤。
- **vuln**：score = 100·KEV + 60·PoC + 40·媒体报道 + 30·知名产品 + 10·CVSS≥9。
  **媒体报道信号 > CVSS 分数**——NVD 每月几百条 9.0+ 全是 WordPress 插件噪音。
- **podcast**（14 天窗口）：只出标题+简介，不转录。

## 数据口径

- payload 每条含 published（UTC ISO）；展示时转北京时间并标注日期
- KEV 抓取失败时 manifest.errors.kev 会明确出现——日报顶部加一行
  「⚠️ KEV 今日抓取失败」，不能假装没看见

## 修改信源

编辑 `config/sources.json`。加源：sources 数组加一行（bucket/cadence/type/url）。
全部 URL 于 2026-08-19 实测验证。验证工具：`/root/research/sec-signal/probe*.py`。

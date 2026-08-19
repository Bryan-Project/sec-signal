# sec-signal — 两分钟安全日报 / 2-Minute Daily Security Digest

[![Python](https://img.shields.io/badge/python-3.10+-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**中文说明在前，English below.**

---

## 这是什么

sec-signal 从 26 个精选信源抓取安全情报，交给 LLM Agent 策展成一份每天 800 字以内、两分钟读完的日报：

| 板块 | 内容 | 每日配额 |
|---|---|---|
| 📰 安全圈动态 | 新闻、事件、执法行动 | 4~6 条 |
| 🔍 情报研究 | 厂商威胁情报深度分析 | 2~3 条 |
| 🔴 高危漏洞 | CVE 智能计分（见下文） | 3~5 条 |
| 🤖 AI 安全 | prompt injection、agent 安全、红队 | 1~5 条 |
| 🎙 播客 | 新集标题 + 一句话简介 | 有新集才出 |

设计哲学：目标是「知道安全圈今天发生了什么」，不是漏洞管理工具。筛选标准是**这件事重不重要**，不是「影不影响我的资产」。完整性和可读性冲突时，永远选可读性。

**信源策展原则**：追做事的人，不追转述者；只要「主题的 feed」，不要「组织的某个 feed」（NVIDIA/MS 官方博客因产品稿占比 >90% 被实测后砍掉）；每个 URL 都经过 HTTP 实测验证（状态码 + 条目数 + 更新日期），记录见 [`research/SOURCES.md`](research/SOURCES.md)。

---

## 安装

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal && pip install httpx   # 唯一依赖，Python 3.10+
```

## 作为 Agent Skill 使用（推荐）

给任何能跑 shell 的 LLM Agent（如 [Hermes Agent](https://github.com/NousResearch/hermes-agent)）一句话即可自动安装：

```
git clone https://github.com/Bryan-Project/sec-signal.git ~/.hermes/skills/sec-signal
```

之后对 Agent 说「跑一下 sec-signal 给我今日安全日报」，它会按 [`SKILL.md`](SKILL.md) 的规则调起脚本并完成策展——无需其他配置。

## 手动使用

```bash
python3 scripts/fetch_feeds.py            # 抓取 + 生成 payload
python3 scripts/fetch_feeds.py --full     # 忽略已读状态，重跑全窗口
```

输出 manifest JSON（payload 路径、各桶条数、失败源）。payload 在 `~/.sec-signal/runs/<时间戳>/`，每条含来源、板块、标题、链接、发布时间（UTC）、正文摘要；已读去重状态保留 14 天。单源失败不影响整体，失败源在 manifest 的 `errors` 中如实列出。

---

## CVE 计分

不做「CVSS ≥ 9」机械筛选——NVD 每月几百条 9.0+，绝大多数是没人用的 WordPress 插件。计分逻辑：

```
score = 100 × CISA KEV（在野利用）
      +  60 × GitHub 出现 PoC 仓库
      +  40 × 新闻媒体报道（最有用的信号）
      +  30 × 知名产品
      +  10 × CVSS ≥ 9
```

每天取 top 3~5，score < 40 不进日报。**媒体报道 > CVSS 分数**：有记者写它，说明这是件事。

---

## 自定义

所有配置集中在 [`config/sources.json`](config/sources.json)：

- **加源**：`sources` 数组加一行（`id` / `name` / `bucket` / `cadence` / `type` / `url`，可选 `max_chars`、`exclude_pattern`）
- **调窗口与配额**：`buckets.*.window_hours`、`buckets.*.quota`
- **arXiv 白名单**：`arxiv.keyword_whitelist`（多词短语全文匹配，单词仅标题匹配，防误报）
- **慢源**：`cadence: "slow"` 不参与每日配额竞争，有新内容才出

## 结构

```
SKILL.md               # Agent 策展规则
config/sources.json    # 全部信源与参数
scripts/fetch_feeds.py # 抓取核心
research/              # 信源实测记录 + 健康探测脚本
```

---

## What is this

sec-signal fetches cybersecurity intelligence from 26 hand-curated sources and hands it to an LLM agent, which curates a daily digest under 800 words — readable in two minutes. Five buckets: **News** (4–6), **Threat Intel** (2–3), **Critical Vulns** (3–5), **AI Security** (1–5), **Podcasts** (only when new).

Philosophy: "know what happened in security today" — not a vulnerability-management tool. Selection is judged by *is this important*, never by *does it affect my assets*. Readability always beats completeness.

Source curation: follow doers, not aggregators; topic feeds only, never an org's feed (NVIDIA/MS blogs tested and rejected — >90% product marketing); every URL verified live by HTTP probes, see [`research/SOURCES.md`](research/SOURCES.md).

## Install

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal && pip install httpx   # the only dependency, Python 3.10+
```

## Use as an Agent Skill (recommended)

One command turns it into a skill for any shell-capable LLM agent (e.g. [Hermes Agent](https://github.com/NousResearch/hermes-agent)):

```
git clone https://github.com/Bryan-Project/sec-signal.git ~/.hermes/skills/sec-signal
```

Then just say "run sec-signal and give me today's security digest" — the agent follows [`SKILL.md`](SKILL.md) and does the rest. Zero extra config.

## Manual usage

```bash
python3 scripts/fetch_feeds.py          # fetch + build payload
python3 scripts/fetch_feeds.py --full   # re-digest the entire window
```

Prints a manifest JSON (payload path, per-bucket counts, failed sources). Payload lands in `~/.sec-signal/runs/<timestamp>/` with source, bucket, title, URL, published (UTC), and a body excerpt per item; read-state dedup persists 14 days. A single failed source never kills the run — failures surface in `errors`.

## CVE scoring

No mechanical CVSS ≥ 9 filtering — NVD publishes hundreds of 9.0+ per month, mostly unused WordPress plugins. Instead:

```
score = 100 × in CISA KEV (exploited in the wild)
      +  60 × PoC repo on GitHub
      +  40 × mentioned in news coverage (the most useful signal)
      +  30 × well-known product
      +  10 × CVSS ≥ 9
```

Top 3–5 per day, minimum 40. **News coverage beats CVSS**: if reporters write about it, it's a story.

## Credits & License

- Architecture inspired by [ai-signal](https://github.com/Benboerba620/ai-signal), reworked as a standalone local fetcher — no GitHub Actions, no API keys
- All sources are public RSS/JSON feeds, fetched once daily
- MIT License — see [LICENSE](LICENSE)

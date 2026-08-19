# sec-signal — 两分钟安全日报 / A 2-Minute Daily Security Digest

[![Python](https://img.shields.io/badge/python-3.10+-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**中文说明见下方 / English section below.**

---

## 这是什么 / What is this

**中文**

sec-signal 是一个「两分钟读完」的网络安全情报日报工具。它从 26 个精选信源抓取内容，按五个板块分类，最终由 LLM Agent 策展成一份每天 800 字以内的日报：

| 板块 | 内容 | 每日配额 |
|---|---|---|
| 📰 安全圈动态 | 新闻、事件、执法行动 | 4~6 条 |
| 🔍 情报研究 | 厂商威胁情报深度分析 | 2~3 条 |
| 🔴 高危漏洞 | CVE 智能计分（KEV/PoC/媒体报道） | 3~5 条 |
| 🤖 AI 安全 | prompt injection、agent 安全、红队 | 1~5 条 |
| 🎙 播客 | 新集标题 + 一句话简介 | 有新集才出 |

**设计哲学**：目标是「知道安全圈今天发生了什么」，不是漏洞管理或补丁合规工具。筛选标准是**这件事重不重要 / 有没有意思**，不是「会不会影响我的资产」。当「完整性」和「读起来轻」冲突时，永远选后者。

**English**

sec-signal is a "read-it-in-two-minutes" daily cybersecurity intelligence digest. It fetches content from 26 hand-curated sources, organizes it into five buckets, and an LLM agent curates everything into a daily digest under 800 words:

| Bucket | Content | Daily quota |
|---|---|---|
| 📰 News | breaches, incidents, law enforcement | 4–6 items |
| 🔍 Threat Intel | vendor research deep-dives | 2–3 items |
| 🔴 Vulns | CVEs scored by KEV/PoC/news coverage | 3–5 items |
| 🤖 AI Security | prompt injection, agent security, red teaming | 1–5 items |
| 🎙 Podcasts | new episodes, title + one-liner | only when new |

**Philosophy**: the goal is "know what happened in security today" — NOT vulnerability management or patch compliance. Relevance is judged by *is this important / interesting*, never by *does it affect my assets*. When completeness and readability conflict, readability always wins.

---

## 信源策展原则 / Source Curation Principles

**中文**

- **追做事的人，不追转述者**：优先一线研究者和原发媒体，不收聚合洗稿站
- **必须是「主题的 feed」，不是「组织的某个 feed」**：曾实测并砍掉 NVIDIA 博客和 Microsoft 安全博客——它们 95% 是产品稿，AI Red Team 内容占比极低，接进来会静默稀释板块质量
- **每个 URL 都实测过**：全部 26 源经过 HTTP 探测验证（状态码 + 条目数 + 最近更新日期），验证脚本在 `research/` 目录
- **砍掉的知名源及原因**：BleepingComputer（Cloudflare 拦数据中心 IP）、CyberWire/n2k（被收购后无公开 feed）、OWASP GenAI（仓库 404）、Malicious Life（域名被停放）

**English**

- **Follow doers, not aggregators**: first-party researchers and original reporting only
- **A topic feed, not an org's feed**: NVIDIA's and Microsoft's blogs were tested and rejected — 95% product marketing, AI red-team content <10%. Wiring them in would silently drown the bucket
- **Every URL verified live**: all 26 sources probed by HTTP (status + item count + last-updated date); probe scripts live in `research/`
- **Rejected famous sources, with reasons**: BleepingComputer (Cloudflare blocks datacenter IPs), CyberWire/n2k (no public feed after acquisition), OWASP GenAI (repo 404), Malicious Life (domain parked)

---

## 安装 / Install

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal
pip install httpx        # 唯一依赖 / the only dependency
```

> Python 3.10+ required (uses `X | Y` type unions).

---

## 使用 / Usage

**中文**

```bash
# 抓取 + 生成 payload（首次运行抓全窗口）
python3 scripts/fetch_feeds.py

# 输出 manifest JSON：
#   payload 路径、各桶条数、失败源列表（单源失败不影响整体）

# 忽略已读状态，重跑全窗口
python3 scripts/fetch_feeds.py --full

# 静默模式（只输出 manifest）
python3 scripts/fetch_feeds.py --quiet
```

payload.json 在 `~/.sec-signal/runs/<时间戳>/` 下，每条含：来源、板块、标题、链接、发布时间（UTC）、正文摘要。已读去重状态存 `~/.sec-signal/seen.json`（保留 14 天）。

最后一步是把 payload 交给 LLM（我们用 [Hermes Agent](https://github.com/NousResearch/hermes-agent) 的定时任务）按 `SKILL.md` 的规则策展成日报。规则要点：

- 同一事件多源报道 → 保留信息最全的一条，其余以 `also covered by: X, Y` 附注
- CVE 按编号实体归并（KEV 状态 + PoC 链接 + 媒体报道聚合为一条）
- 配额是上限不是目标，内容不够格就少出，绝不凑数

**English**

```bash
python3 scripts/fetch_feeds.py          # fetch + build payload
python3 scripts/fetch_feeds.py --full   # re-digest entire window
python3 scripts/fetch_feeds.py --quiet  # manifest only
```

Payload lands in `~/.sec-signal/runs/<timestamp>/payload.json`; each item carries source, bucket, title, URL, published (UTC), and a body excerpt. Read-state dedup persists in `~/.sec-signal/seen.json` (14-day retention).

The final step hands the payload to an LLM (we use a [Hermes Agent](https://github.com/NousResearch/hermes-agent) cron job) which curates it per the rules in `SKILL.md`: semantic merge of same-story coverage, entity merge by CVE ID, and quotas treated as ceilings — never padded.

---

## CVE 计分 / CVE Scoring

**中文**

高危漏洞板块不做「CVSS ≥ 9」的机械筛选——NVD 每月几百条 9.0+，绝大多数是没人用的 WordPress 插件和杂牌 IoT 固件。计分逻辑：

```
score = 100 × 进了 CISA KEV（在野利用）
      +  60 × GitHub 出现 PoC 仓库
      +  40 × 新闻媒体报道（最有用的信号）
      +  30 × 知名产品
      +  10 × CVSS ≥ 9
```

每天取 top 3~5，score < 40 不进日报。**媒体报道 > CVSS 分数**：有记者写它，说明这是件事。

**English**

The vuln bucket never filters by plain CVSS ≥ 9 — NVD publishes hundreds of 9.0+ per month, mostly unused WordPress plugins and no-name IoT firmware. Instead:

```
score = 100 × in CISA KEV (exploited in the wild)
      +  60 × PoC repo appeared on GitHub
      +  40 × mentioned in news coverage (the most useful signal)
      +  30 × well-known product
      +  10 × CVSS ≥ 9
```

Top 3–5 per day, minimum score 40. **News coverage beats CVSS**: if reporters are writing about it, it's a story.

---

## 自定义 / Customization

**中文**

所有配置集中在 `config/sources.json`：

- **加源**：`sources` 数组加一行，字段：`id`（唯一标识）、`name`、`bucket`（news/intel/podcast/ai/vuln）、`cadence`（daily/slow/tooling）、`type`、`url`，可选 `max_chars`、`exclude_pattern`、`max_items`
- **调窗口**：`buckets.*.window_hours`（各桶抓取时间窗）
- **调配额**：`buckets.*.quota`
- **arXiv 白名单**：`arxiv.keyword_whitelist`（多词短语全文匹配，单词仅标题匹配——防误报）
- **慢源**：`cadence: "slow"` 的源不参与每日配额竞争，有新内容就出

**English**

Everything lives in `config/sources.json`:

- **Add a source**: append to `sources` with `id`, `name`, `bucket` (news/intel/podcast/ai/vuln), `cadence` (daily/slow/tooling), `type`, `url`; optional `max_chars`, `exclude_pattern`, `max_items`
- **Windows**: `buckets.*.window_hours`
- **Quotas**: `buckets.*.quota`
- **arXiv whitelist**: `arxiv.keyword_whitelist` (multi-word phrases match full text; single words match title only — false-positive guard)
- **Slow sources**: `cadence: "slow"` bypasses daily quota competition; items appear only when new

---

## 定时推送 / Scheduled Delivery

**中文**

配合 Hermes Agent 的 cron 定时任务（我们设的是北京时间每天 10:00）：脚本抓取 → Agent 读 payload → 按规则生成日报 → 推送到飞书/Telegram/任意 IM。参考 `SKILL.md` 里的完整策展提示词。

cron 示例（纯抓取，不含 LLM 策展）：

```cron
0 2 * * *  cd /path/to/sec-signal && python3 scripts/fetch_feeds.py --quiet
```

**English**

Pair with a Hermes Agent cron job (ours fires daily at 10:00 Beijing time): script fetches → agent reads payload → digest per the rules → delivered to Feishu/Telegram/any IM. See `SKILL.md` for the full curation prompt. A plain crontab for fetch-only:

```cron
0 2 * * *  cd /path/to/sec-signal && python3 scripts/fetch_feeds.py --quiet
```

---

## 项目结构 / Layout

```
sec-signal/
├── SKILL.md              # Agent 策展规则（日报格式/归并/配额）/ curation prompt
├── README.md             # 本文件 / this file
├── config/
│   └── sources.json      # 26 源 + 5 桶 + arXiv/vuln 参数 / all sources & tuning
├── scripts/
│   └── fetch_feeds.py    # 抓取核心 ~550 行 / the fetcher core
└── research/
    ├── SOURCES.md        # 信源策展记录（含被砍源及原因）/ curation log
    └── probe_feeds.py    # 信源健康探测脚本 / feed health probes
```

---

## 致谢与许可 / Credits & License

- 架构灵感来自 [ai-signal](https://github.com/Benboerba620/ai-signal)（中央抓取 + 订阅消费两层设计）；本仓库改为**单机本地抓取**，无需 GitHub Actions，无需 API key
- 信源均为公开 RSS/JSON API；抓取频率每天一次，请尊重各源站点
- MIT License — 详见 [LICENSE](LICENSE)

**English**: architecture inspired by [ai-signal](https://github.com/Benboerba620/ai-signal) (central-fetch + subscriber layers), reworked as a **standalone local fetcher** — no GitHub Actions, no API keys. All sources are public RSS/JSON feeds; we fetch once daily, please respect each site. MIT License — see [LICENSE](LICENSE).

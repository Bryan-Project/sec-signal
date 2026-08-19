# sec-signal

从 26 个信源抓取安全资讯，去重粗筛后交给 LLM，生成一份两分钟读完的日报。配合 cron 每天定时跑，直接推到手机上。

## 信源

- 新闻（4~6 条/天）：Risky Business News、The Record、CyberScoop、Krebs on Security、SANS ISC
- 情报研究（2~3 条/天）：Unit 42、Talos、ESET、Project Zero、Volexity、ZDI、Rapid7、Trail of Bits、SentinelOne、The DFIR Report
- AI 安全：Embrace The Red、Simon Willison、arXiv（关键词白名单过滤）、garak / promptfoo releases
- 高危漏洞（3~5 条/天）：CISA KEV、NVD 增量、GitHub PoC 仓库监控、Nuclei / Metasploit releases
- 播客：Risky Business、Darknet Diaries、Defensive Security，有新集才出

配额凑不满就少出，不硬凑。完整配置见 `config/sources.json`。

## 安装

Python 3.10+，唯一依赖 httpx。

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal
pip install httpx
python3 scripts/fetch_feeds.py
```

payload 输出到 `~/.sec-signal/runs/<时间戳>/payload.json`，含来源、标题、链接、时间、摘要。已读状态保留 14 天，重复内容不会再出。单源失败不影响整体，失败源记在 manifest 的 errors 里。

## 作为 agent skill 用

```bash
git clone https://github.com/Bryan-Project/sec-signal.git ~/.hermes/skills/sec-signal
```

然后对 agent 说一句「跑一下 sec-signal」。日报格式、跨源归并、配额控制都定义在 `SKILL.md` 里，agent 照着执行。

## 自定义

都在 `config/sources.json`：加源就是加一行，抓取窗口、每日配额、关键词白名单也在同一个文件里。

## 结构

```
SKILL.md               agent 策展规则
config/sources.json    信源与参数
scripts/fetch_feeds.py 抓取脚本
research/              信源实测记录与探测工具
```

架构参考 [ai-signal](https://github.com/Benboerba620/ai-signal)，改为本地单机运行，不需要 GitHub Actions，不需要 API key。MIT。

---

# English

sec-signal pulls from 26 security feeds, deduplicates and pre-filters them, then hands the payload to an LLM to write a daily digest readable in two minutes. Runs on cron once a day and lands on my phone.

## Sources

- News (4-6/day): Risky Business News, The Record, CyberScoop, Krebs on Security, SANS ISC
- Threat research (2-3/day): Unit 42, Talos, ESET, Project Zero, Volexity, ZDI, Rapid7, Trail of Bits, SentinelOne, The DFIR Report
- AI security: Embrace The Red, Simon Willison, arXiv (keyword whitelist), garak / promptfoo releases
- Critical vulns (3-5/day): CISA KEV, NVD increments, GitHub PoC repo monitoring, Nuclei / Metasploit releases
- Podcasts: Risky Business, Darknet Diaries, Defensive Security — only when there's a new episode

If a bucket can't fill its quota, it just ships fewer items. Full config in `config/sources.json`.

## Install

Python 3.10+, single dependency (httpx).

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal
pip install httpx
python3 scripts/fetch_feeds.py
```

The payload lands in `~/.sec-signal/runs/<timestamp>/payload.json` with source, title, link, date, and an excerpt per item. Read state persists 14 days, so nothing shows up twice. A failed feed never kills the run; failures are listed in the manifest's errors field.

## As an agent skill

```bash
git clone https://github.com/Bryan-Project/sec-signal.git ~/.hermes/skills/sec-signal
```

Then tell your agent "run sec-signal". Digest format, cross-source merging, and quota rules live in `SKILL.md`.

## Customizing

Everything is in `config/sources.json`: adding a feed is one line, and fetch windows, daily quotas, and keyword whitelists live in the same file.

## Layout

```
SKILL.md               curation rules for the agent
config/sources.json    sources and tuning knobs
scripts/fetch_feeds.py the fetcher
research/              source verification notes and probe tools
```

Architecture borrowed from [ai-signal](https://github.com/Benboerba620/ai-signal), reworked to run locally — no GitHub Actions, no API keys. MIT.

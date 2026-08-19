# sec-signal

从 26 个信源抓安全新闻，筛掉重复和噪音，交给 LLM 写成一份两分钟能读完的日报。我自己配合 cron 每天北京时间 10 点跑一次，推到手机上，省掉每天翻十几个网站的功夫。

English section below.

## 它抓什么

新闻（Risky Business News、The Record、CyberScoop、Krebs、SANS ISC）、厂商研究（Unit 42、Talos、ESET、Project Zero、Volexity 这些）、AI 安全（Embrace The Red、Simon Willison、arXiv 论文）、CVE，外加几个播客的新集。每天新闻 4~6 条、研究 2~3 条、CVE 3~5 条，凑不满就少出，不硬凑。

为什么没有 BleepingComputer？Cloudflare 拦数据中心 IP，而且内容和 The Record 重合度本来就高。为什么没有 NVIDIA 和微软的博客？试过，95% 是产品稿，AI Red Team 的干货在里面占比太低，接进来整个板块会被灌水，而且这种劣化要过两周才察觉。这类取舍的完整记录在 `research/SOURCES.md`，每个 URL 都是实测过的，不是抄来的清单。

## CVE 怎么筛

不按 CVSS 筛。NVD 每月几百条 9.0+，大部分是没人用的 WordPress 插件和杂牌固件。打分是这样的：

```
100 分   进了 CISA KEV（在野利用）
 60 分   GitHub 上出现 PoC 仓库
 40 分   新闻媒体报道了
 30 分   知名产品
 10 分   CVSS ≥ 9
```

媒体报道比 CVSS 分数靠谱：有记者写它，说明这是件事。每天取前 3~5 条，40 分以下不进日报。

## 装和使用

Python 3.10+，依赖只有 httpx：

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal && pip install httpx
python3 scripts/fetch_feeds.py
```

跑完在 `~/.sec-signal/runs/` 下生成 payload.json，是去重后的条目（来源、标题、链接、时间、摘要）。已读状态保留 14 天，所以每天只会拿到新东西。某个源挂了不影响整体，失败源写在 manifest 的 errors 里，日报里也会如实报出来。

最后一步是把 payload 交给 LLM 写成日报。脚本只管抓取和粗筛，「这件事重不重要」的判断是模型的事。

## 当作 agent skill 用

```bash
git clone https://github.com/Bryan-Project/sec-signal.git ~/.hermes/skills/sec-signal
```

然后对 agent 说一句「跑一下 sec-signal」就行。`SKILL.md` 里写了日报格式、同一事件多源报道怎么归并、各板块配额怎么控制，agent 照着做。我用的是 Hermes Agent，其他能跑 shell 的 agent 应该也行。

## 改信源

都在 `config/sources.json`，加一个源就是加一行。桶（news/intel/podcast/ai/vuln）、抓取窗口、每日配额、arXiv 关键词白名单也在这个文件里，字段名一看就懂。

## 结构

```
SKILL.md               agent 策展规则
config/sources.json    信源和参数
scripts/fetch_feeds.py 抓取，单文件，除 httpx 无依赖
research/              信源实测记录 + 探测脚本
```

架构参考了 [ai-signal](https://github.com/Benboerba620/ai-signal)，改成单机本地跑，不需要 GitHub Actions，不需要任何 API key。信源全是公开 RSS/JSON，每天抓一次。MIT。

---

# English

A small script that pulls security news from 26 feeds, filters the noise, and hands the result to an LLM to write a daily digest you can read in about two minutes. Mine runs on cron at 10am Beijing time and lands on my phone; it replaced an hour of tab-hopping every morning.

## What it tracks

News (Risky Business News, The Record, CyberScoop, Krebs, SANS ISC), vendor research (Unit 42, Talos, ESET, Project Zero, Volexity and friends), AI security (Embrace The Red, Simon Willison, arXiv papers), CVEs, and new podcast episodes. Roughly 4-6 news items, 2-3 research writeups, 3-5 CVEs a day. If a bucket has nothing worth reading, it ships fewer items. It doesn't pad.

Why no BleepingComputer? Cloudflare blocks datacenter IPs, and its content overlaps heavily with The Record anyway. Why no NVIDIA or Microsoft blogs? I tried them: 95% product marketing, with the actual AI red-team posts buried in it. You wire those in and the bucket quietly fills with vendor fluff, and it takes about two weeks to notice. The full record of these decisions is in `research/SOURCES.md`. Every URL in the config was probed live before it went in.

## How CVEs are filtered

Not by CVSS. NVD publishes hundreds of 9.0+ a month, most of them unused WordPress plugins. The score:

```
100   in CISA KEV (exploited in the wild)
 60   PoC repo appeared on GitHub
 40   covered by news media
 30   well-known product
 10   CVSS >= 9
```

News coverage beats CVSS: if reporters are writing about it, it's a story. Top 3-5 per day make the digest; anything under 40 doesn't.

## Install and run

Python 3.10+, one dependency (httpx):

```bash
git clone https://github.com/Bryan-Project/sec-signal.git
cd sec-signal && pip install httpx
python3 scripts/fetch_feeds.py
```

This writes a payload.json under `~/.sec-signal/runs/` with the deduplicated items. Read state persists for 14 days, so each run only surfaces new stuff. A dead feed never kills the run; failures land in the manifest's errors field and get reported in the digest instead of being silently dropped.

The payload then goes to an LLM for the actual digest. The script fetches and pre-filters; deciding "is this interesting" is the model's job.

## Use as an agent skill

```bash
git clone https://github.com/Bryan-Project/sec-signal.git ~/.hermes/skills/sec-signal
```

Then just tell your agent "run sec-signal". `SKILL.md` covers the digest format, how to merge the same story across outlets, and per-bucket quotas. I use Hermes Agent; anything that can run shell commands should work.

## Tweaking sources

It's all in `config/sources.json`. Adding a feed is one line. Buckets (news/intel/podcast/ai/vuln), fetch windows, daily quotas, and the arXiv keyword whitelist live there too.

## Layout

```
SKILL.md               curation rules for the agent
config/sources.json    sources and tuning knobs
scripts/fetch_feeds.py the fetcher, single file, no deps beyond httpx
research/              source verification notes + probe scripts
```

Architecture borrows from [ai-signal](https://github.com/Benboerba620/ai-signal), reworked to run locally: no GitHub Actions, no API keys. Every source is a public RSS/JSON feed, fetched once a day. MIT license.

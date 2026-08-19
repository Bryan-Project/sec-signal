# sec-signal 信源清单 v1

> 验证时间：2026-08-19（UTC），全部 URL 实测通过 HTTP 探测（200 + 有条目 + 日期新鲜）。
> 探测脚本：`probe2.py` / `probe4.py`（复验可重跑）。

## 一、播客（5 个全验证）

| 源 | Feed URL | 最近更新 | 价值 |
|---|---|---|---|
| Risky Business | https://risky.biz/rss.xml | 8/18 | 安全圈第一播客，Patrick Gray + Catalyst 情报环节 |
| Darknet Diaries | https://feeds.megaphone.fm/darknetdiaries | 8/6 | 叙事类王牌，故事化案例 |
| Defensive Security | https://defensivesecurity.org/feed/ | 8/15 | 防御视角新闻评论，周更稳定 |
| Unsupervised Learning | https://omny.fm/shows/unsupervised-learning/playlists/podcast.rss | 8/14 | Daniel Miessler，AI×安全交叉视角（可选） |
| SpecterOps Podcast | https://specterops.io/feed/podcast | 2025-11 | 红队方法论（更新慢，可留可删） |

**淘汰**：CyberWire 系（搬去 n2k.com 后 RSS 全断）、Malicious Life（域名被停放/停更 2024-11）、Security Weekly（blubrry 403）。

## 二、研究博客 / 厂商情报（15 个全验证）

| 源 | Feed URL | 最近更新 | 类型 |
|---|---|---|---|
| SANS ISC | https://isc.sans.edu/rssfeed.xml | 8/19 ✅最新 | 日更事件日志 |
| Unit 42 (Palo Alto) | https://unit42.paloaltonetworks.com/feed/ | 8/18 | APT/恶意软件深度分析 |
| Recorded Future | https://www.recordedfuture.com/feed | 8/18 | 情报分析（50条大feed） |
| Cloudflare Blog | https://blog.cloudflare.com/rss/ | 8/18 | 攻击面/DDoS 数据（量大，可选） |
| Rapid7 | https://blog.rapid7.com/rss/ | 8/18 | 漏洞研究 |
| Google Security Blog | https://security.googleblog.com/feeds/posts/default | 8/15 | 官方安全研究 |
| Project Zero | https://googleprojectzero.blogspot.com/feeds/posts/default | 8/18 | 漏洞研究天花板 |
| ESET WeLiveSecurity | https://www.welivesecurity.com/feed/ | 8/17 | 恶意软件分析 |
| Krebs on Security | https://krebsonsecurity.com/feed/ | 8/14 | 犯罪生态调查 |
| Talos (Cisco) | https://blog.talosintelligence.com/rss/ | 8/13 | 威胁情报 |
| SentinelOne Labs | https://www.sentinelone.com/labs/feed/ | 8/13 | 深度研究 |
| Elastic Security Labs | https://www.elastic.co/security-labs/rss/feed.xml | 8/11 | 检测工程 |
| Trail of Bits | https://blog.trailofbits.com/feed/ | 8/11 | 密码学/审计 |
| ZDI | https://www.thezdi.com/blog?format=rss | 8/11 | 0day/Pwn2Own |
| Volexity | https://www.volexity.com/feed/ | 7/17 | APT 追踪 |
| 腾讯玄武实验室 | https://xlab.tencent.com/cn/feed/ | 7/17 | 中文一线研究 |

**特殊（对用户 HTB 场景直接相关）**：
| 源 | Feed URL | 最近更新 | 价值 |
|---|---|---|---|
| 0xdf HTB writeups | https://0xdf.gitlab.io/feed.xml | 8/15 | HTB 机器 writeup，50条 |
| The DFIR Report | https://thedfirreport.com/feed/ | 6/29 | 真实入侵全链路复盘（进攻+防御双向参考） |

**淘汰/搁置**：Mandiant 博客（feed URL 已变 HTML，需走 sitemap 方案）、MSRC（页面无 feed link）、Outflank（403 反爬）、FreeBuf/安全客/奇安信（均无公开 feed）。

## 三、结构化数据源（全部验证）

| 源 | URL | 状态 | 用途 |
|---|---|---|---|
| CISA KEV | https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json | ✅ 8/18，1670 条 | 新增 KEV 直接进日报（高优先级） |
| CISA Advisories | https://www.cisa.gov/cybersecurity-advisories/all.xml | ✅ 30 条，8/18 | 官方通告（需完整浏览器头，裸 curl 403） |
| NVD CVE API 2.0 | https://services.nvd.nist.gov/rest/json/cves/2.0 | ✅ | CVSS≥9 过滤流水 |
| EPSS (FIRST) | https://api.first.org/data/v1/epss?recent=true | ✅ | 漏洞利用概率评分 |
| Metasploit releases | https://github.com/rapid7/metasploit-framework/releases.atom | ✅ 8/13 | 新模块 = 新利用 |
| Nuclei releases | https://github.com/projectdiscovery/nuclei/releases.atom | ✅ 8/8 | 新检测模板 |

**待定**：GitHub Security Advisories atom（本地 406，GitHub Actions 环境可能可行，上线后复测）。

## 四、X/Twitter 账号（待 cookie 验证）

无法在无 cookie 环境验证，以下为候选（配好 TWITTER_COOKIES 后先跑一轮实测再定稿）：

**tier: analyst（观点输出者，豁免关键词过滤）**
- @gossithedog（Kevin Beaumont，勒索/企业安全）
- @SwiftOnSecurity（防御科普顶流）
- @MalwareTechBlog（Marcus Hutchins，漏洞/恶意软件）
- @malwarejake（Jake Williams，DFIR/红队）
- @Dinosn（Catalin Cimpanu，The Record 主编）

**tier: announcement（官方号，保留关键词门）**
- @CISAalert / @CISAgov（官方警报）
- @Unit42_Intel（威胁情报）
- @RecordedFuture（情报推送）

## 五、arXiv

分类 `cs.AI/cs.CL/cs.LG` → **`cs.CR`**（Cryptography and Security），配置一行改动。

## 六、配置映射（对应 ai-signal sources.json）

```json
{
  "twitter": { "lookback_hours": 48, "relevance_keywords": ["cve","0day","zero-day","rce","apt","ransomware","exploit","malware","backdoor","c2","edr","siem","dfir","threat intel","breach","patch","cisa","kev","vulnerability","phishing","initial access","priv esc","adversary","ioc"] },
  "podcasts": { "channels": [上述5个] },
  "arxiv": { "categories": [{"id": "cs.CR", "name": "Cryptography and Security"}] },
  "blogs": { "sources": [上述RSS, type=rss] }
}
```

新增 feed 类型（需要小改 generate_feed.py，每种约 50-100 行）：
- `kev`：diff KEV JSON 日期字段，只发新增
- `cve`：NVD API + CVSS≥9.0 + EPSS 交叉
- `tooling`：MSF/Nuclei releases atom 聚合

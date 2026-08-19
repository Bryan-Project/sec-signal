#!/usr/bin/env python3
"""Probe candidate security feeds: status, item count, latest pubDate."""
import re
import sys
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

import httpx

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

PODCASTS = {
    "Risky Business": "https://feeds.risky.biz/riskybusiness",
    "Darknet Diaries": "https://darknetdiaries.com/feed.xml",
    "Malicious Life": "https://maliciouslife.com/feed/",
    "CyberWire Daily": "https://thecyberwire.com/podcasts/daily-podcast/rss",
    "Unsupervised Learning": "https://danielmiessler.com/podcast/feed/",
    "Risky Business News": "https://feeds.risky.biz/riskybusinessnews",
    "Tales From The Click": "https://feeds.risky.biz/talesfromtheclick",
    "Snake Oil": "https://feeds.risky.biz/snakeoil",
}

BLOGS = {
    "Project Zero": "https://googleprojectzero.blogspot.com/feeds/posts/default",
    "Krebs on Security": "https://krebsonsecurity.com/feed/",
    "Mandiant (Google Cloud)": "https://cloud.google.com/blog/feeds/threat-intelligence/rss.xml",
    "Talos (Cisco)": "https://blog.talosintelligence.com/rss/",
    "Volexity": "https://www.volexity.com/feed/",
    "SentinelOne LABS": "https://www.sentinelone.com/labs/feed/",
    "Elastic Security Labs": "https://www.elastic.co/security-labs/rss/feed.xml",
    "Microsoft Security Response": "https://msrc.microsoft.com/blog/feed/",
    "CISA Alerts": "https://www.cisa.gov/cybersecurity-advisories/all.xml",
    "Recorded Future": "https://www.recordedfuture.com/feed",
    "Schneier on Security": "https://www.schneier.com/feed/",
    "PortSwigger Daily Swig": "https://portswigger.net/daily-swig/rss",
}

STRUCTURED = {
    "CISA KEV JSON": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
    "NVD Recent CVEs": "https://services.nvd.nist.gov/rest/json/cves/2.0?resultsPerPage=1",
    "GitHub Security Advisories": "https://github.com/advisories.atom",
    "CISA Alerts RSS": "https://www.cisa.gov/cybersecurity-advisories/all.xml",
}

def probe(name, url):
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, follow_redirects=True, timeout=15)
        body = r.text
        items = len(re.findall(r"<item>|<entry>", body))
        # try several date fields
        dates = re.findall(
            r"<(?:pubDate|published|updated)>([^<]+)</", body)[:3]
        # for JSON
        if "json" in r.headers.get("content-type", "") or body.lstrip().startswith("{"):
            items = body.count('"cveID"') or "-"
            m = re.search(r'"dateReleased"\s*:\s*"([^"]+)"', body)
            if m:
                dates = [m.group(1)]
        status = r.status_code
        d0 = dates[0][:30] if dates else "?"
        return f"{'OK ' if status == 200 else status:>3} | items={items:<4} | latest={d0:<30} | {name}"
    except Exception as e:
        return f"ERR | {type(e).__name__}: {str(e)[:40]} | {name}"


def main():
    print("== PODCASTS ==")
    for name, url in PODCASTS.items():
        print(probe(name, url))
    print("\n== BLOGS / RESEARCH ==")
    for name, url in BLOGS.items():
        print(probe(name, url))
    print("\n== STRUCTURED / ADVISORY ==")
    for name, url in STRUCTURED.items():
        print(probe(name, url))


if __name__ == "__main__":
    main()

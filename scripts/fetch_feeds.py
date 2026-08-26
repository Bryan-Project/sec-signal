#!/usr/bin/env python3
"""sec-signal: fetch security feeds, build a two-minute daily digest payload.

Design (from the security-signal spec):
- Buckets: news / intel / podcast / ai / vuln with per-bucket window + quota.
- cadence=slow sources use a wider window and never compete for daily quota.
- Central-side dedup is EXACT only (URL + normalized title). Semantic merging
  (same-story-across-outlets) is the LLM agent's job, guided by prompts/.
- Vuln scoring: is_kev + has_poc + mentioned_in_news + wellknown + cvss,
  NOT plain CVSS>=9 — NVD drowns in 9.0+ WordPress plugin noise.
- Single-source failure never kills the run; errors land in the manifest.

Usage:
    python3 fetch_feeds.py [--out DIR] [--full] [--quiet]
    --full   ignore per-user seen.json (re-digest everything in window)
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse

import httpx

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG = SCRIPT_DIR.parent / "config" / "sources.json"
STATE_DIR = Path.home() / ".sec-signal"
SEEN_PATH = STATE_DIR / "seen.json"

CHROME_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": CHROME_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

CVE_RE = re.compile(r"CVE-\d{4}-\d{4,7}", re.IGNORECASE)


# ---------------------------------------------------------------- helpers

def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)  # RFC 822
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).astimezone(timezone.utc)
        except ValueError:
            continue
    return None


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def norm_title(title: str) -> str:
    """Aggressive normalization for exact-dedup across outlets."""
    t = strip_html(title).lower()
    t = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", t)
    return t


def guid(item: dict) -> str:
    key = item.get("url") or item.get("title", "")
    return hashlib.sha1(key.encode("utf-8", "replace")).hexdigest()[:16]


# ---------------------------------------------------------------- RSS/Atom

def tag_ns(name: str) -> str:
    # ElementTree puts RSS2 tags bare; Atom/ RDF feeds get {ns}local
    return name.split("}")[-1]


def parse_feed(xml_text: str, feed_url: str) -> list[dict]:
    """Parse RSS 2.0 / Atom / RDF into plain item dicts."""
    root = ET.fromstring(xml_text)
    out: list[dict] = []

    # RSS 2.0 <channel><item>
    for it in root.iter():
        if tag_ns(it.tag) != "item":
            continue
        d = {}
        for ch in it:
            t = tag_ns(ch.tag)
            if t == "title":
                d["title"] = strip_html(ch.text or "")
            elif t == "link":
                d["url"] = (ch.text or "").strip()
            elif t == "pubDate" or t == "date":
                d["date_raw"] = (ch.text or "").strip()
            elif t == "description" or t == "encoded":
                if "body" not in d and ch.text:
                    d["body"] = ch.text
        if d.get("title") or d.get("url"):
            out.append(d)

    if out:
        return out

    # Atom <feed><entry>
    for it in root.iter():
        if tag_ns(it.tag) != "entry":
            continue
        d = {}
        for ch in it:
            t = tag_ns(ch.tag)
            if t == "title":
                d["title"] = strip_html(ch.text or "")
            elif t == "link" and not d.get("url"):
                href = ch.attrib.get("href")
                if href and ch.attrib.get("rel", "alternate") == "alternate":
                    d["url"] = href.strip()
            elif t == "published" or t == "updated":
                d.setdefault("date_raw", (ch.text or "").strip())
            elif t == "summary" or t == "content":
                if not d.get("body") and ch.text:
                    d["body"] = ch.text
        if d.get("title") or d.get("url"):
            out.append(d)

    return out


def fetch_source(src: dict, client: httpx.Client) -> tuple[list[dict], str | None]:
    """Fetch one source; return (items, error). Never raises."""
    try:
        r = client.get(src["url"])
        r.raise_for_status()
        entries = parse_feed(r.text, src["url"])
    except Exception as e:
        return [], f"{type(e).__name__}: {str(e)[:120]}"

    items = []
    for e in entries:
        date = parse_date(e.get("date_raw"))
        body = strip_html(e.get("body", ""))[: src.get("max_chars", 1500)]
        items.append({
            "source": src["id"],
            "source_name": src["name"],
            "bucket": src["bucket"],
            "title": e.get("title", "")[:200],
            "url": e.get("url", ""),
            "published": date.isoformat() if date else None,
            "body": body,
        })
    return items, None


# ---------------------------------------------------------------- arXiv

def fetch_arxiv(cfg: dict, client: httpx.Client) -> tuple[list[dict], str | None]:
    cats = " OR ".join(f"cat:{c}" for c in cfg["categories"])
    q = f"({cats}) AND submittedDate:[{now_utc().strftime('%Y%m%d')}0000 TO {now_utc().strftime('%Y%m%d')}2359]"
    # use a 3-day window instead (arXiv indexing lag), then filter by keywords
    q = f"({cats}) AND submittedDate:[{(now_utc() - timedelta(days=3)).strftime('%Y%m%d')}0000 TO {now_utc().strftime('%Y%m%d')}2359]"
    for attempt in range(4):
        try:
            r = client.get(
                "https://export.arxiv.org/api/query",
                params={"search_query": q, "sortBy": "submittedDate",
                        "sortOrder": "descending", "max_results": cfg["max_results"]},
            )
            if r.status_code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            entries = parse_feed(r.text, "arxiv")
            break
        except Exception as e:
            if attempt == 3:
                return [], f"arxiv {type(e).__name__}: {str(e)[:100]}"
            time.sleep(5 * (attempt + 1))
    else:
        return [], "arxiv: rate-limited (429) after 4 attempts"

    # Split into strict (multi-word phrases, match exactly) and loose (single words)
    strict_kw = [k.lower() for k in cfg["keyword_whitelist"] if " " in k]
    loose_kw = [k.lower() for k in cfg["keyword_whitelist"] if " " not in k]
    kept = []
    for e in entries:
        title_low = e.get("title", "").lower()
        body_low = strip_html(e.get("body", "")).lower()
        hay = title_low + " " + body_low
        # Strict phrases: substring match anywhere
        hit = next((k for k in strict_kw if k in hay), None)
        # Loose single words: must appear in TITLE (not just abstract)
        if not hit:
            hit = next((k for k in loose_kw if k in title_low), None)
        if not hit:
            continue
        date = parse_date(e.get("date_raw"))
        kept.append({
            "source": "arxiv", "source_name": "arXiv", "bucket": "ai",
            "title": e.get("title", "")[:200],
            "url": e.get("url", ""),
            "published": date.isoformat() if date else None,
            "body": strip_html(e.get("body", ""))[:600],
            "keyword": hit,
        })
        if len(kept) >= cfg["keep_max"]:
            break
    return kept, None


# ---------------------------------------------------------------- vuln

def fetch_kev(cfg: dict, client: httpx.Client, window_h: int) -> tuple[list[dict], str | None]:
    """KEV entries added inside the window. Retries because CISA sits behind Akamai."""
    last_err = None
    for attempt in range(3):
        try:
            r = client.get(cfg["kev_url"])
            r.raise_for_status()
            data = json.loads(r.text)
            cutoff = now_utc() - timedelta(hours=window_h)
            out = []
            for v in data.get("vulnerabilities", []):
                dr = parse_date(v.get("dateReleased") or v.get("dateAdded"))
                if dr and dr >= cutoff:
                    out.append({
                        "cve": v.get("cveID"),
                        "product": f"{v.get('vendorProject','')} {v.get('product','')}".strip(),
                        "name": v.get("vulnerabilityName", ""),
                        "date_released": dr.isoformat(),
                        "due_date": v.get("dueDate"),
                        "required_action": v.get("requiredAction", ""),
                        "known_ransomware": v.get("knownRansomwareCampaignUse", "Unknown"),
                        "url": next((u for u in v.get("references", []) if isinstance(u, str)), ""),
                    })
            return out, None
        except Exception as e:
            last_err = f"kev {type(e).__name__}: {str(e)[:100]}"
            time.sleep(2 * (attempt + 1))
    return [], f"KEV FETCH FAILED — {last_err}"  # must surface, never silent


def fetch_poc_repos(cfg: dict, client: httpx.Client) -> dict[str, list[dict]]:
    """GitHub search for freshly-created CVE-named repos (needs no token)."""
    since = (now_utc() - timedelta(days=cfg["github_poc_search_days"])).strftime("%Y-%m-%d")
    m = {}
    try:
        r = client.get(
            "https://api.github.com/search/repositories",
            params={"q": f"CVE- created:>{since}", "sort": "updated",
                    "order": "desc", "per_page": 100},
        )
        if r.status_code in (200,):
            for repo in r.json().get("items", []):
                m.setdefault(repo["name"].upper(), []).append({
                    "repo": repo["full_name"],
                    "stars": repo["stargazers_count"],
                    "url": repo["html_url"],
                    "created": repo["created_at"],
                })
    except Exception as e:
        log(f"  ! poc search failed: {e}")
    return m


def nvd_lookup(cve_id: str, client: httpx.Client) -> dict | None:
    try:
        r = client.get(cfg_g["nvd_api"], params={"cveId": cve_id}, timeout=20)
        if r.status_code != 200:
            return None
        vulns = r.json().get("vulnerabilities", [])
        if not vulns:
            return None
        v = vulns[0]["cve"]
        score = None
        desc = ""
        for m0 in v.get("metrics", {}).get("cvssMetricV31", []) or v.get("metrics", {}).get("cvssMetricV30", []):
            score = m0["cvssData"].get("baseScore")
        for d in v.get("descriptions", []):
            if d.get("lang") == "en":
                desc = d.get("value", "")
                break
        return {"cvss": score, "desc": desc[:400]}
    except Exception:
        return None


def score_cve(cve: str, is_kev: bool, poc_count: int, news_hits: int,
              product: str, cvss: float | None, wellknown: list[str]) -> dict:
    s = 0
    reasons = []
    if is_kev:
        s += 100
        reasons.append("CISA KEV 在野利用")
    if poc_count > 0:
        s += min(60, 20 * poc_count) if poc_count < 3 else 60
        reasons.append(f"PoC {poc_count} 个仓库")
    if news_hits > 0:
        s += 40
        reasons.append("媒体报道")
    prod = (product or "").lower()
    if any(w in prod for w in wellknown):
        s += 30
        reasons.append("知名产品")
    if cvss and cvss >= 9:
        s += 10
        reasons.append(f"CVSS {cvss}")
    return {"score": s, "reasons": reasons}


# ---------------------------------------------------------------- main

cfg_g: dict = {}


def commit_seen(payload_path: str) -> int:
    """Phase 2 of two-phase commit: mark payload's pending guids as seen."""
    p = json.loads(Path(payload_path).read_text())
    guids = p.get("pending_commit") or []
    if not guids:
        print(json.dumps({"ok": True, "committed": 0, "note": "nothing pending"}))
        return 0
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    seen: dict[str, str] = {}
    if SEEN_PATH.exists():
        try:
            seen = json.loads(SEEN_PATH.read_text())
        except Exception:
            seen = {}
    now = now_utc().isoformat()
    for g in guids:
        seen[g] = now
    cutoff_ts = (now_utc() - timedelta(days=14)).isoformat()
    seen = {k: v for k, v in seen.items() if v >= cutoff_ts}
    SEEN_PATH.write_text(json.dumps(seen, ensure_ascii=False, indent=0))
    print(json.dumps({"ok": True, "committed": len(guids), "retained": len(seen)}))
    return 0


def main() -> int:
    global cfg_g
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(STATE_DIR / "runs" / now_utc().strftime("%Y%m%d-%H%M")))
    ap.add_argument("--full", action="store_true", help="ignore seen.json")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--commit-seen", dest="commit_seen_path", metavar="PAYLOAD_JSON",
                    help="phase 2: mark payload's pending_commit guids as seen")
    args = ap.parse_args()

    if args.commit_seen_path:
        return commit_seen(args.commit_seen_path)

    cfg = json.loads(CONFIG.read_text())
    cfg_g = cfg["vuln"]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=20) as client:
        all_items: list[dict] = []
        errors: dict[str, str] = {}
        stats: dict[str, int] = {}

        # 1. RSS/Atom sources
        for src in cfg["sources"]:
            items, err = fetch_source(src, client)
            if err:
                errors[src["id"]] = err
                stats[src["id"]] = 0
                if not args.quiet:
                    log(f"  ✗ {src['id']}: {err}")
                continue
            bucket = src["bucket"]
            bcfg = cfg["buckets"][bucket]
            window = bcfg["window_hours"]
            if src.get("cadence") == "slow":
                window = cfg["slow_window_hours"]
            if src.get("cadence") == "tooling":
                window = cfg["tooling_window_hours"]
            cutoff = now_utc() - timedelta(hours=window)
            kept = [i for i in items if i.get("published") and parse_date(i["published"]) >= cutoff]

            # Per-source exclude_pattern
            if src.get("exclude_pattern"):
                pat = re.compile(src["exclude_pattern"], re.IGNORECASE)
                kept = [i for i in kept if not pat.search(i.get("title", ""))]

            # Source-specific content filtering
            if src["id"] == "simonwillison":
                sec_kw = ["security", "vulnerability", "exploit", "injection", "jailbreak",
                          "safety", "red team", "mcp", "hack", "sandbox escape"]
                kept = [i for i in kept if any(k in i["title"].lower() for k in sec_kw)]

            if src.get("max_items"):
                kept = kept[: src["max_items"]]
            if not src.get("max_items"):
                kept = kept[: bcfg["max_per_source"]]
            stats[src["id"]] = len(kept)
            all_items.extend(kept)
            if not args.quiet:
                log(f"  ✓ {src['id']}: {len(kept)}/{len(items)} in window")

        # 2. arXiv
        ax, ax_err = fetch_arxiv(cfg["arxiv"], client)
        if ax_err:
            errors["arxiv"] = ax_err
        else:
            stats["arxiv"] = len(ax)
            all_items.extend(ax)
            if not args.quiet:
                log(f"  ✓ arxiv: {len(ax)} matched whitelist")

        # 3. vuln bucket
        v_items: list[dict] = []
        kev, kev_err = fetch_kev(cfg["vuln"], client, cfg["buckets"]["vuln"]["window_hours"])
        if kev_err:
            errors["kev"] = kev_err
        else:
            if not args.quiet:
                log(f"  ✓ kev: {len(kev)} new in window")
        pocs = fetch_poc_repos(cfg["vuln"], client)
        # CVE ids mentioned in news bodies/titles today
        news_cves: set[str] = set()
        for i in all_items:
            if i["bucket"] == "news":
                news_cves.update(CVE_RE.findall(i.get("title", "") + " " + i.get("body", "")))
        news_cves = {c.upper() for c in news_cves}

        # candidates: KEV ∪ news-mentioned ∪ top-starred PoC
        cands: dict[str, dict] = {}
        for k in kev:
            cands[k["cve"]] = {
                "cve": k["cve"], "kev": True, "product": k["product"],
                "name": k["name"], "kev_url": k.get("url", ""),
                "ransomware": k.get("known_ransomware", ""),
            }
        for cve in news_cves:
            if cve not in cands:
                cands[cve] = {"cve": cve, "kev": False, "product": "", "name": ""}
        for cve, plist in pocs.items():
            top = max(plist, key=lambda p: p["stars"])
            if cve in cands:
                cands[cve].setdefault("poc", plist[:3])
            else:
                # PoC alone can qualify if starred (POC=60 baseline)
                if top["stars"] >= 3:
                    cands[cve] = {"cve": cve, "kev": False, "product": "", "name": "", "poc": plist[:3]}

        # enrich + score (bounded NVD lookups — rate limited without key)
        lookups = 0
        for cve, c in cands.items():
            if lookups < cfg_g["nvd_max_lookups"]:
                info = nvd_lookup(cve, client)
                lookups += 1
                if lookups < cfg_g["nvd_max_lookups"]:
                    time.sleep(cfg_g["nvd_sleep_seconds"])
                if info:
                    c["cvss"] = info["cvss"]
                    if not c.get("product") and info["desc"]:
                        c["product"] = info["desc"].split(".")[0][:80]
                    c["desc"] = info["desc"]
            poc_n = len(c.get("poc", []))
            scored = score_cve(cve, c.get("kev", False), poc_n,
                               1 if cve in news_cves else 0,
                               c.get("product", ""), c.get("cvss"),
                               cfg_g["wellknown_products"])
            c.update(scored)
        scored_list = sorted(cands.values(), key=lambda x: -x["score"])
        v_items = [c for c in scored_list if c["score"] >= cfg_g["score_min"]][: cfg_g["top_n"]]
        for c in v_items:
            c["bucket"] = "vuln"
            c["source"] = "vuln"
            c["source_name"] = "Vuln Intel"
            c["title"] = f"{c['cve']} — {c.get('product') or c.get('name') or ''}".strip(" —")
            c["url"] = c.get("kev_url") or f"https://nvd.nist.gov/vuln/detail/{c['cve']}"
            c["published"] = now_utc().isoformat()
        stats["vuln"] = len(v_items)
        stats["poc_repos_found"] = len(pocs)
        stats["news_cve_mentions"] = len(news_cves)
        if not args.quiet:
            log(f"  ✓ vuln: {len(v_items)} scored ≥{cfg_g['score_min']} "
                f"(candidates={len(cands)}, news-mentioned={len(news_cves)})")

        # 4. exact dedup across sources (URL + normalized title)
        seen_url: set[str] = set()
        seen_title: set[str] = set()
        deduped: list[dict] = []
        for i in all_items:
            u = (i.get("url") or "").rstrip("/")
            nt = norm_title(i.get("title", ""))
            if u and u in seen_url:
                continue
            if nt and len(nt) > 10 and nt in seen_title:
                continue
            if u:
                seen_url.add(u)
            if nt:
                seen_title.add(nt)
            deduped.append(i)
        dropped = len(all_items) - len(deduped)
        # vuln items are entity-keyed already
        deduped.extend(v_items)

        # 5. per-user seen filter
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        seen_store: dict[str, str] = {}
        if SEEN_PATH.exists():
            try:
                seen_store = json.loads(SEEN_PATH.read_text())
            except Exception:
                seen_store = {}
        if not args.full:
            fresh = [i for i in deduped if seen_store.get(guid(i)) is None]
        else:
            fresh = deduped
        # Two-phase commit: do NOT write seen here. The payload carries pending guids;
        # run `--commit-seen <payload.json>` AFTER the digest is delivered.
        pending = [guid(i) for i in fresh]

        # 6. bucket stats for manifest
        bucket_counts = {}
        for i in fresh:
            bucket_counts[i["bucket"]] = bucket_counts.get(i["bucket"], 0) + 1

        # 7. write payload
        payload = {
            "generated_at": now_utc().isoformat(),
            "counts": {
                "raw_fetched": sum(stats.values()),
                "after_dedup": len(deduped),
                "fresh_for_user": len(fresh),
                "exact_dups_dropped": dropped,
            },
            "bucket_counts": bucket_counts,
            "source_stats": stats,
            "errors": errors,
            "quotas": {b: cfg["buckets"][b]["quota"] for b in cfg["buckets"]},
            "items": fresh,
            "pending_commit": pending,
        }
        (out_dir / "payload.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1))
        # latest pointer
        (STATE_DIR / "latest").write_text(str(out_dir))

        manifest = {
            "ok": len(errors) == 0,
            "out_dir": str(out_dir),
            "payload": str(out_dir / "payload.json"),
            "counts": payload["counts"],
            "bucket_counts": bucket_counts,
            "errors": errors,
            "commit_hint": "after digest delivered: fetch_feeds.py --commit-seen " + str(out_dir / "payload.json"),
        }
        print(json.dumps(manifest, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Collect public RSS/Atom headlines for the daily intelligence workflow.

No API keys, AI model, or third-party Python packages are required.
"""
from __future__ import annotations

import json
import re
import sys
import time
import hashlib
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))
DOCS = ROOT / "docs"
DATA = DOCS / "data"
ARCHIVE = DOCS / "archive"
USER_AGENT = "DailyIntelligenceCollector/1.0 (+https://github.com/)"

def clean_html(value: str, max_len: int = 700) -> str:
    value = re.sub(r"<script\b[^>]*>.*?</script>", " ", value or "", flags=re.I | re.S)
    value = re.sub(r"<style\b[^>]*>.*?</style>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    value = unescape(value)
    value = re.sub(r"\s+", " ", value).strip()
    return value[:max_len]

def parse_date(value: str | None):
    if not value:
        return None
    value = value.strip()
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None

def child_text(node, names):
    for name in names:
        found = node.find(name)
        if found is not None and found.text:
            return found.text.strip()
    # Namespace-tolerant fallback
    wanted = set(names)
    for child in list(node):
        local = child.tag.rsplit("}", 1)[-1]
        if local in wanted and child.text:
            return child.text.strip()
    return ""

def item_link(node):
    link = child_text(node, ["link"])
    if link:
        return link
    for child in list(node):
        if child.tag.rsplit("}", 1)[-1] == "link":
            href = child.attrib.get("href")
            if href:
                return href
    return ""

def fetch_feed(feed):
    req = urllib.request.Request(feed["url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=25) as response:
        raw = response.read(4_000_000)
    root = ET.fromstring(raw)
    nodes = root.findall(".//item")
    if not nodes:
        nodes = [n for n in root.iter() if n.tag.rsplit("}", 1)[-1] == "entry"]
    results = []
    for node in nodes[: max(feed.get("limit", 10) * 3, 30)]:
        title = clean_html(child_text(node, ["title"]), 300)
        link = item_link(node)
        desc = child_text(node, ["description", "summary", "content:encoded", "content"])
        if not title or not link:
            continue
        pub = child_text(node, ["pubDate", "published", "updated", "date"])
        dt = parse_date(pub)
        results.append({
            "source": feed["name"],
            "category": feed.get("category", "other"),
            "title": title,
            "url": link,
            "published_at": dt.isoformat() if dt else None,
            "published_epoch": dt.timestamp() if dt else 0,
            "summary": clean_html(desc),
        })
    results.sort(key=lambda x: x["published_epoch"], reverse=True)
    return results[: feed.get("limit", 10)]

def main():
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=int(CONFIG.get("window_hours", 36)))
    all_items = []
    failures = []
    for feed in CONFIG["feeds"]:
        try:
            rows = fetch_feed(feed)
            for row in rows:
                if row["published_epoch"] == 0 or row["published_epoch"] >= cutoff.timestamp():
                    all_items.append(row)
            print(f"OK {feed['name']}: {len(rows)}")
        except Exception as exc:
            failures.append({"source": feed["name"], "error": str(exc)[:300]})
            print(f"WARN {feed['name']}: {exc}", file=sys.stderr)

    seen = set()
    unique = []
    for row in sorted(all_items, key=lambda x: x["published_epoch"], reverse=True):
        key = row["url"].split("#", 1)[0].rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    unique = unique[: int(CONFIG.get("max_items", 120))]
    stamp = now.strftime("%Y-%m-%d")
    payload = {
        "generated_at": now.isoformat(),
        "timezone_note": "Timestamps are UTC; ChatGPT should present dates in Asia/Tokyo.",
        "window_hours": int(CONFIG.get("window_hours", 36)),
        "item_count": len(unique),
        "source_count": len(CONFIG["feeds"]),
        "failed_sources": failures,
        "items": unique,
    }

    DATA.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    (DATA / "latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / f"{stamp}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Daily Intelligence — Raw Source Collection ({stamp})",
        "",
        f"- Generated: {now.isoformat()}",
        f"- Window: last {payload['window_hours']} hours",
        f"- Items: {len(unique)}",
        f"- Feeds configured: {len(CONFIG['feeds'])}",
        f"- Failed feeds: {len(failures)}",
        "",
        "> This is a source collection, not an AI-generated analysis. Verify important claims against original sources.",
        "",
    ]
    for category in ["ai", "ai_embedded", "software", "linux_embedded", "technology", "finance", "geopolitics", "business", "other"]:
        group = [x for x in unique if x["category"] == category]
        if not group:
            continue
        lines += [f"## {category.replace('_', ' ').title()}", ""]
        for item in group:
            date = item["published_at"] or "date unavailable"
            lines.append(f"### [{item['title']}]({item['url']})")
            lines.append(f"- Source: {item['source']} | Published: {date}")
            if item["summary"]:
                lines.append(f"- {item['summary']}")
            lines.append("")
    if failures:
        lines += ["## Collection warnings", ""]
        for f in failures:
            lines.append(f"- {f['source']}: {f['error']}")
        lines.append("")

    md = "\n".join(lines)
    (DOCS / "latest.md").write_text(md, encoding="utf-8")
    (ARCHIVE / f"{stamp}.md").write_text(md, encoding="utf-8")
    print(f"Collected {len(unique)} unique items; {len(failures)} source failures.")

if __name__ == "__main__":
    main()

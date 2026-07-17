from __future__ import annotations

import html
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

from reddit_demand.config import DemandConfig
from reddit_demand.signals import score_item

ATOM = {"atom": "http://www.w3.org/2005/Atom"}


def fetch_rss(subreddit: str, limit: int = 25, timeout: int = 30) -> str:
    safe_sub = urllib.parse.quote(subreddit.strip("/"), safe="")
    url = f"https://www.reddit.com/r/{safe_sub}/new/.rss?limit={int(limit)}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; PaseoDemandResearch/0.1; +local)",
            "Accept": "application/atom+xml,application/xml,text/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def scan_rss(config: DemandConfig, limit: int = 25, delay_seconds: float = 2.0) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    items: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for index, subreddit in enumerate(config.subreddits):
        if index:
            time.sleep(delay_seconds)
        try:
            xml = fetch_rss(subreddit, limit=limit)
        except Exception as exc:
            errors.append({"subreddit": subreddit, "error": str(exc)})
            continue
        items.extend(parse_rss_feed(xml, subreddit, config.keywords, config.pain_terms))
    return items, errors


def parse_rss_feed(
    xml_text: str,
    subreddit: str,
    keywords: list[str],
    pain_terms: list[str] | None = None,
) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    rows: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ATOM):
        title = _text(entry, "atom:title")
        content = _clean_html(_text(entry, "atom:content"))
        reddit_id = _text(entry, "atom:id")
        link = _link(entry)
        published = _text(entry, "atom:published") or _text(entry, "atom:updated")
        demand = score_item(title, content, keywords, pain_terms)
        rows.append(
            {
                "reddit_id": reddit_id,
                "kind": "post",
                "subreddit": subreddit,
                "title": title,
                "body": content,
                "url": link,
                "permalink": urllib.parse.urlparse(link).path if link else "",
                "score": 0,
                "num_comments": 0,
                "created_utc": _parse_timestamp(published),
                "matched_keywords": demand.keyword_hits,
                "pain_hits": demand.pain_hits,
                "demand_score": demand.total,
            }
        )
    return rows


def _text(entry: ET.Element, path: str) -> str:
    child = entry.find(path, ATOM)
    return child.text.strip() if child is not None and child.text else ""


def _link(entry: ET.Element) -> str:
    child = entry.find("atom:link", ATOM)
    return child.attrib.get("href", "") if child is not None else ""


def _clean_html(value: str) -> str:
    text = html.unescape(value)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\bsubmitted by\s+/u/\S+.*$", " ", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def _parse_timestamp(value: str) -> int:
    if not value:
        return 0
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return 0

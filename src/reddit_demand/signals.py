from __future__ import annotations

from dataclasses import dataclass

from reddit_demand.config import DEFAULT_PAIN_TERMS


@dataclass(frozen=True)
class DemandScore:
    total: int
    keyword_hits: list[str]
    pain_hits: list[str]
    summary: str


def score_item(
    title: str,
    body: str,
    keywords: list[str],
    pain_terms: list[str] | None = None,
) -> DemandScore:
    haystack = f"{title}\n{body}".casefold()
    keyword_hits = _hits(haystack, keywords)
    pain_hits = _hits(haystack, pain_terms or DEFAULT_PAIN_TERMS)
    total = len(keyword_hits) * 2 + len(pain_hits)
    if "?" in title or "?" in body:
        total += 1
    summary_parts = []
    if keyword_hits:
        summary_parts.append("keyword: " + ", ".join(keyword_hits[:3]))
    if pain_hits:
        summary_parts.append("pain: " + ", ".join(pain_hits[:3]))
    return DemandScore(
        total=total,
        keyword_hits=keyword_hits,
        pain_hits=pain_hits,
        summary="; ".join(summary_parts) if summary_parts else "no demand signal",
    )


def _hits(haystack: str, terms: list[str]) -> list[str]:
    seen: set[str] = set()
    matches: list[str] = []
    for term in terms:
        cleaned = term.strip()
        if not cleaned:
            continue
        key = cleaned.casefold()
        if key in haystack and key not in seen:
            seen.add(key)
            matches.append(cleaned)
    return matches

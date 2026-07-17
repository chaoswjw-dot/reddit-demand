from __future__ import annotations

import os
from collections.abc import Iterable
from typing import Any

from reddit_demand.config import DemandConfig
from reddit_demand.signals import score_item


def build_reddit() -> Any:
    try:
        import praw
    except ImportError as exc:
        raise RuntimeError("PRAW is not installed. Run `uv sync` or `make install-local`.") from exc

    kwargs: dict[str, str] = {
        "client_id": os.environ["REDDIT_CLIENT_ID"],
        "client_secret": os.environ["REDDIT_CLIENT_SECRET"],
        "user_agent": os.environ["REDDIT_USER_AGENT"],
    }
    if os.environ.get("REDDIT_USERNAME") and os.environ.get("REDDIT_PASSWORD"):
        kwargs["username"] = os.environ["REDDIT_USERNAME"]
        kwargs["password"] = os.environ["REDDIT_PASSWORD"]
    return praw.Reddit(**kwargs)


def scan_subreddits(reddit: Any, config: DemandConfig, limit: int = 25) -> Iterable[dict[str, Any]]:
    for subreddit_name in config.subreddits:
        subreddit = reddit.subreddit(subreddit_name)
        for submission in subreddit.new(limit=limit):
            body = getattr(submission, "selftext", "") or ""
            title = getattr(submission, "title", "") or ""
            demand = score_item(title, body, config.keywords, config.pain_terms)
            yield {
                "reddit_id": str(getattr(submission, "id")),
                "kind": "post",
                "subreddit": subreddit_name,
                "title": title,
                "body": body,
                "url": str(getattr(submission, "url", "")),
                "permalink": str(getattr(submission, "permalink", "")),
                "score": int(getattr(submission, "score", 0) or 0),
                "num_comments": int(getattr(submission, "num_comments", 0) or 0),
                "created_utc": int(getattr(submission, "created_utc", 0) or 0),
                "matched_keywords": demand.keyword_hits,
                "pain_hits": demand.pain_hits,
                "demand_score": demand.total,
            }

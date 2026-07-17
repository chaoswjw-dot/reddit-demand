from pathlib import Path

from reddit_demand.config import load_config, load_env_file
from reddit_demand.rss_client import parse_rss_feed
from reddit_demand.signals import score_item
from reddit_demand.store import DemandStore


def test_load_env_file_ignores_comments_and_keeps_quoted_values(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "# local secret file",
                "REDDIT_CLIENT_ID=abc",
                'REDDIT_USER_AGENT="paseo demand research"',
                "EMPTY=",
            ]
        ),
        encoding="utf-8",
    )

    values = load_env_file(env_file)

    assert values["REDDIT_CLIENT_ID"] == "abc"
    assert values["REDDIT_USER_AGENT"] == "paseo demand research"
    assert values["EMPTY"] == ""


def test_load_config_normalizes_subreddits_and_keywords(tmp_path: Path):
    config_file = tmp_path / "subreddits.json"
    config_file.write_text(
        """
        {
          "subreddits": ["r/smallbusiness", "SaaS"],
          "keywords": ["invoice approval", "too expensive"],
          "pain_terms": ["how do I", "alternative"]
        }
        """,
        encoding="utf-8",
    )

    config = load_config(config_file)

    assert config.subreddits == ["smallbusiness", "SaaS"]
    assert config.keywords == ["invoice approval", "too expensive"]
    assert "alternative" in config.pain_terms


def test_score_item_combines_keyword_and_pain_signals():
    score = score_item(
        "Need an invoice approval alternative",
        "How do I replace our spreadsheet workflow? Existing tools are too expensive.",
        keywords=["invoice approval", "spreadsheet workflow"],
    )

    assert score.total >= 5
    assert "invoice approval" in score.keyword_hits
    assert "too expensive" in score.pain_hits
    assert score.summary.startswith("keyword:")


def test_store_upserts_items_and_searches_by_keyword(tmp_path: Path):
    db_path = tmp_path / "demand.sqlite"
    store = DemandStore(db_path)
    store.init()

    store.upsert_item(
        {
            "reddit_id": "abc123",
            "kind": "post",
            "subreddit": "smallbusiness",
            "title": "Need invoice approval help",
            "body": "Spreadsheet workflow is painful",
            "url": "https://reddit.com/r/smallbusiness/comments/abc123",
            "permalink": "/r/smallbusiness/comments/abc123",
            "score": 42,
            "num_comments": 9,
            "created_utc": 1700000000,
            "matched_keywords": ["invoice approval"],
            "pain_hits": ["painful"],
            "demand_score": 6,
        }
    )
    store.upsert_item(
        {
            "reddit_id": "abc123",
            "kind": "post",
            "subreddit": "smallbusiness",
            "title": "Need invoice approval help updated",
            "body": "Spreadsheet workflow is still painful",
            "url": "https://reddit.com/r/smallbusiness/comments/abc123",
            "permalink": "/r/smallbusiness/comments/abc123",
            "score": 50,
            "num_comments": 10,
            "created_utc": 1700000000,
            "matched_keywords": ["invoice approval"],
            "pain_hits": ["painful"],
            "demand_score": 7,
        }
    )

    rows = store.search("invoice approval", limit=10)

    assert len(rows) == 1
    assert rows[0]["title"] == "Need invoice approval help updated"
    assert rows[0]["score"] == 50


def test_parse_rss_feed_extracts_posts_without_author_identity():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <author><name>/u/example</name></author>
        <category term="smallbusiness" label="r/smallbusiness"/>
        <content type="html">&amp;lt;div&amp;gt;&amp;lt;p&amp;gt;How do I replace spreadsheet approvals?&amp;lt;/p&amp;gt;&amp;lt;/div&amp;gt; submitted by /u/example [link] [comments]</content>
        <id>t3_abc123</id>
        <link href="https://www.reddit.com/r/smallbusiness/comments/abc123/example/"/>
        <published>2026-07-17T05:38:09+00:00</published>
        <title>Need invoice approval alternative</title>
      </entry>
    </feed>
    """

    rows = parse_rss_feed(xml, "smallbusiness", ["invoice approval", "spreadsheet approvals"])

    assert len(rows) == 1
    assert rows[0]["reddit_id"] == "t3_abc123"
    assert rows[0]["subreddit"] == "smallbusiness"
    assert rows[0]["title"] == "Need invoice approval alternative"
    assert "replace spreadsheet approvals" in rows[0]["body"]
    assert "/u/example" not in rows[0]["body"]
    assert rows[0]["matched_keywords"] == ["invoice approval", "spreadsheet approvals"]
    assert "author" not in rows[0]

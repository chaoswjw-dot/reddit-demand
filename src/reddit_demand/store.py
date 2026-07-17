from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class DemandStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

    def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    reddit_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    subreddit TEXT NOT NULL,
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    url TEXT NOT NULL,
                    permalink TEXT NOT NULL,
                    score INTEGER NOT NULL DEFAULT 0,
                    num_comments INTEGER NOT NULL DEFAULT 0,
                    created_utc INTEGER NOT NULL DEFAULT 0,
                    matched_keywords TEXT NOT NULL DEFAULT '[]',
                    pain_hits TEXT NOT NULL DEFAULT '[]',
                    demand_score INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_items_demand ON items(demand_score DESC, score DESC)"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_items_subreddit ON items(subreddit)")

    def upsert_item(self, item: dict[str, Any]) -> None:
        payload = dict(item)
        payload["matched_keywords"] = json.dumps(payload.get("matched_keywords", []), ensure_ascii=False)
        payload["pain_hits"] = json.dumps(payload.get("pain_hits", []), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO items (
                    reddit_id, kind, subreddit, title, body, url, permalink,
                    score, num_comments, created_utc, matched_keywords, pain_hits, demand_score
                ) VALUES (
                    :reddit_id, :kind, :subreddit, :title, :body, :url, :permalink,
                    :score, :num_comments, :created_utc, :matched_keywords, :pain_hits, :demand_score
                )
                ON CONFLICT(reddit_id) DO UPDATE SET
                    kind=excluded.kind,
                    subreddit=excluded.subreddit,
                    title=excluded.title,
                    body=excluded.body,
                    url=excluded.url,
                    permalink=excluded.permalink,
                    score=excluded.score,
                    num_comments=excluded.num_comments,
                    created_utc=excluded.created_utc,
                    matched_keywords=excluded.matched_keywords,
                    pain_hits=excluded.pain_hits,
                    demand_score=excluded.demand_score,
                    updated_at=CURRENT_TIMESTAMP
                """,
                payload,
            )

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        like = f"%{query}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM items
                WHERE title LIKE ? OR body LIKE ? OR matched_keywords LIKE ?
                ORDER BY demand_score DESC, score DESC, num_comments DESC
                LIMIT ?
                """,
                (like, like, like, limit),
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def top(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM items
                ORDER BY demand_score DESC, score DESC, num_comments DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["matched_keywords"] = json.loads(data["matched_keywords"])
        data["pain_hits"] = json.loads(data["pain_hits"])
        return data

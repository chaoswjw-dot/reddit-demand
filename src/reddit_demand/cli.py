from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from reddit_demand.config import apply_env_file, env_status, load_config
from reddit_demand.reddit_client import build_reddit, scan_subreddits
from reddit_demand.rss_client import scan_rss
from reddit_demand.signals import score_item
from reddit_demand.store import DemandStore


DEFAULT_DB = Path("data/reddit-demand.sqlite")
DEFAULT_CONFIG = Path("config/subreddits.json")
DEFAULT_ENV = Path(".env")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "seed-fixture" in argv:
        return hidden_seed_fixture(argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    apply_env_file(args.env_file)
    store = DemandStore(args.db)
    if args.command == "doctor":
        return cmd_doctor(args)
    if args.command == "init":
        return cmd_init(args)
    if args.command == "scan":
        return cmd_scan(args, store)
    if args.command == "search":
        return cmd_search(args, store)
    if args.command == "report":
        return cmd_report(args, store)
    parser.print_help()
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reddit-demand",
        description="Local read-only Reddit demand research CLI.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON to stdout.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite database path.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Subreddit/keyword JSON config.")
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV, help="Local .env credential file.")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="Check local config, auth variables, and database path.")
    sub.add_parser("init", help="Create example config and .env files if missing.")

    scan = sub.add_parser("scan", help="Read new posts from configured subreddits and store demand signals.")
    scan.add_argument("--limit", type=int, default=25, help="Posts per subreddit.")

    search = sub.add_parser("search", help="Search locally stored Reddit rows.")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=20)

    report = sub.add_parser("report", help="Report highest-scoring local demand signals.")
    report.add_argument("--limit", type=int, default=20)

    return parser


def cmd_doctor(args: argparse.Namespace) -> int:
    env = dict(os.environ)
    env.update(apply_env_file(args.env_file))
    status = env_status(env)
    status.update(
        {
            "db": str(args.db),
            "db_parent_exists": args.db.parent.exists(),
            "config": str(args.config),
            "config_exists": args.config.exists(),
            "env_file": str(args.env_file),
            "env_file_exists": args.env_file.exists(),
        }
    )
    emit(status, args.json)
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    args.config.parent.mkdir(parents=True, exist_ok=True)
    if not args.config.exists():
        args.config.write_text(
            json.dumps(
                {
                    "subreddits": ["smallbusiness", "Entrepreneur", "SaaS"],
                    "keywords": [
                        "invoice approval",
                        "spreadsheet workflow",
                        "document automation",
                        "construction accounting",
                    ],
                    "pain_terms": [
                        "how do I",
                        "alternative",
                        "too expensive",
                        "manual",
                        "spreadsheet",
                        "looking for",
                        "need a tool",
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    if not args.env_file.exists():
        args.env_file.write_text(
            "\n".join(
                [
                    "REDDIT_CLIENT_ID=",
                    "REDDIT_CLIENT_SECRET=",
                    "REDDIT_USERNAME=",
                    "REDDIT_PASSWORD=",
                    'REDDIT_USER_AGENT="paseo-demand-research/0.1 by u_yourname"',
                    "",
                ]
            ),
            encoding="utf-8",
        )
        args.env_file.chmod(0o600)
    emit({"ok": True, "config": str(args.config), "env_file": str(args.env_file)}, args.json)
    return 0


def cmd_scan(args: argparse.Namespace, store: DemandStore) -> int:
    status = env_status()
    config = load_config(args.config)
    if not config.subreddits:
        emit({"ok": False, "error": "no subreddits configured", "config": str(args.config)}, args.json)
        return 2
    store.init()
    count = 0
    source = "api"
    errors: list[dict[str, str]] = []
    if status["ok"]:
        reddit = build_reddit()
        items = scan_subreddits(reddit, config, limit=args.limit)
    else:
        source = "rss"
        rss_items, errors = scan_rss(config, limit=args.limit)
        items = rss_items
    for item in items:
        store.upsert_item(item)
        count += 1
    emit({"ok": True, "source": source, "stored": count, "errors": errors, "db": str(args.db)}, args.json)
    return 0


def cmd_search(args: argparse.Namespace, store: DemandStore) -> int:
    store.init()
    rows = store.search(args.query, limit=args.limit)
    emit({"count": len(rows), "items": rows}, args.json)
    return 0


def cmd_report(args: argparse.Namespace, store: DemandStore) -> int:
    store.init()
    rows = store.top(limit=args.limit)
    emit({"count": len(rows), "items": rows}, args.json)
    return 0


def cmd_seed_fixture(args: argparse.Namespace, store: DemandStore) -> int:
    store.init()
    demand = score_item(
        args.title,
        args.body,
        keywords=["invoice approval", "spreadsheet workflow", "document automation"],
    )
    store.upsert_item(
        {
            "reddit_id": "fixture-1",
            "kind": "post",
            "subreddit": "fixture",
            "title": args.title,
            "body": args.body,
            "url": "https://reddit.com/r/fixture/comments/fixture1",
            "permalink": "/r/fixture/comments/fixture1",
            "score": 1,
            "num_comments": 0,
            "created_utc": 0,
            "matched_keywords": demand.keyword_hits,
            "pain_hits": demand.pain_hits,
            "demand_score": demand.total,
        }
    )
    emit({"ok": True, "stored": 1}, args.json)
    return 0


def hidden_seed_fixture(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="reddit-demand seed-fixture")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV)
    parser.add_argument("command", choices=["seed-fixture"])
    parser.add_argument("--title", required=True)
    parser.add_argument("--body", required=True)
    args = parser.parse_args(argv)
    return cmd_seed_fixture(args, DemandStore(args.db))


def emit(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    if "items" in payload:
        for item in payload["items"]:
            print(f"[{item['demand_score']}] r/{item['subreddit']} {item['title']}")
            print(f"    {item['url']}")
        return
    for key, value in payload.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    raise SystemExit(main())

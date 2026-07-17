from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


DEFAULT_PAIN_TERMS = [
    "how do i",
    "how do I",
    "alternative",
    "replace",
    "too expensive",
    "painful",
    "frustrating",
    "manual",
    "spreadsheet",
    "recommend",
    "looking for",
    "need a tool",
]

REQUIRED_ENV = [
    "REDDIT_CLIENT_ID",
    "REDDIT_CLIENT_SECRET",
    "REDDIT_USER_AGENT",
]

OPTIONAL_AUTH_ENV = [
    "REDDIT_USERNAME",
    "REDDIT_PASSWORD",
]


@dataclass(frozen=True)
class DemandConfig:
    subreddits: list[str]
    keywords: list[str]
    pain_terms: list[str]


def load_env_file(path: str | Path) -> dict[str, str]:
    env_path = Path(path)
    if not env_path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def apply_env_file(path: str | Path) -> dict[str, str]:
    values = load_env_file(path)
    for key, value in values.items():
        os.environ.setdefault(key, value)
    return values


def load_config(path: str | Path) -> DemandConfig:
    config_path = Path(path)
    if not config_path.exists():
        return DemandConfig(subreddits=[], keywords=[], pain_terms=DEFAULT_PAIN_TERMS.copy())
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    subreddits = [_normalize_subreddit(str(item)) for item in payload.get("subreddits", [])]
    keywords = [str(item).strip() for item in payload.get("keywords", []) if str(item).strip()]
    pain_terms = [
        str(item).strip()
        for item in payload.get("pain_terms", DEFAULT_PAIN_TERMS)
        if str(item).strip()
    ]
    return DemandConfig(subreddits=subreddits, keywords=keywords, pain_terms=pain_terms)


def env_status(env_values: dict[str, str] | None = None) -> dict[str, object]:
    source = env_values if env_values is not None else os.environ
    missing = [key for key in REQUIRED_ENV if _missing_value(key, source.get(key, ""))]
    optional_missing = [key for key in OPTIONAL_AUTH_ENV if not source.get(key)]
    return {
        "ok": not missing,
        "mode": "read-only" if not missing else "missing-auth",
        "missing": missing,
        "optional_missing": optional_missing,
        "auth_source": "env-or-dotenv",
    }


def _normalize_subreddit(value: str) -> str:
    value = value.strip()
    if value.startswith("/r/"):
        return value[3:]
    if value.startswith("r/"):
        return value[2:]
    return value


def _missing_value(key: str, value: str) -> bool:
    if not value:
        return True
    if key == "REDDIT_USER_AGENT" and "u_yourname" in value:
        return True
    return False

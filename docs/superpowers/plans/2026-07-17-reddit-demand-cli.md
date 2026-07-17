# Reddit Demand CLI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local read-only Reddit demand-research CLI that Codex can run from any project.

**Architecture:** The CLI loads credentials from environment or `.env`, loads subreddits/keywords from JSON config, uses PRAW only at the network boundary, stores normalized posts/comments in SQLite, and reports demand signals from local rows. Core scoring and persistence are pure Python so they can be tested without Reddit access.

**Tech Stack:** Python 3.11+, stdlib argparse/sqlite/json, PRAW for Reddit access, pytest for tests, uv for local environment management.

## Global Constraints

- Credentials must never be committed, printed, or copied to shared memory.
- Default behavior is read-only: no posts, comments, votes, DMs, deletes, or moderation actions.
- Commands must support `--json` for Codex-readable output.
- `doctor --json` must work when auth is missing and report missing fields instead of crashing.
- SQLite rows must keep source URLs and demand evidence while avoiding unnecessary personal data storage.

---

### Task 1: Core Config, Scoring, And Storage

**Files:**
- Create: `src/reddit_demand/config.py`
- Create: `src/reddit_demand/signals.py`
- Create: `src/reddit_demand/store.py`
- Test: `tests/test_core.py`

**Interfaces:**
- Produces: `load_env_file(path) -> dict[str, str]`, `load_config(path) -> DemandConfig`, `score_item(title, body, keywords) -> DemandScore`, `DemandStore.upsert_item(item)`.

- [x] **Step 1: Write failing tests**
- [x] **Step 2: Run tests and verify import failures**
- [x] **Step 3: Implement minimal core modules**
- [x] **Step 4: Run tests and verify pass**

### Task 2: CLI Commands

**Files:**
- Create: `src/reddit_demand/cli.py`
- Create: `src/reddit_demand/reddit_client.py`
- Modify: `pyproject.toml`
- Test: `tests/test_cli.py`

**Interfaces:**
- Produces command surface: `doctor`, `scan`, `search`, `report`, `init`.

- [x] **Step 1: Write failing CLI tests for no-auth doctor and report output**
- [x] **Step 2: Implement argparse command handlers**
- [x] **Step 3: Run CLI tests**

### Task 3: Local Install And Docs

**Files:**
- Create: `.env.example`
- Create: `.gitignore`
- Create: `config/subreddits.json`
- Create: `README.md`
- Create: `Makefile`
- Create: `/home/home/.codex/skills/reddit-demand/SKILL.md`

**Interfaces:**
- Produces installed executable `reddit-demand`.

- [x] **Step 1: Add config examples and docs**
- [x] **Step 2: Install executable into `~/.local/bin`**
- [x] **Step 3: Run `reddit-demand --help`, `reddit-demand --json doctor`, and test suite**

# reddit-demand

本地只读 Reddit 需求发现 CLI。它读取配置里的 subreddit 和关键词，拉取帖子，按关键词和痛点词打分，写入 SQLite，供 Codex 后续生成需求线索报告。

## 安装

```bash
cd /mnt/dev-data/projects/reddit-demand
make install-local
```

确认命令可用：

```bash
reddit-demand --help
reddit-demand --json doctor
```

## 凭据

不要把 Reddit 密码发到聊天里。复制样例后在本机编辑：

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

需要填写：

```bash
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USERNAME=
REDDIT_PASSWORD=
REDDIT_USER_AGENT="paseo-demand-research/0.1 by u_yourname"
```

`doctor` 会显示缺哪些字段，但不会打印密钥值。

## 常用命令

```bash
reddit-demand --json doctor
reddit-demand --json scan --limit 25
reddit-demand --json search "invoice approval" --limit 10
reddit-demand --json report --limit 20
```

`scan` 有 Reddit API 凭据时使用 PRAW；没有凭据时自动使用公开 RSS 只读 fallback。RSS 模式只能读取帖子标题、正文摘要和链接，不读取评论分数等完整 API 字段。

## 数据

- 默认数据库：`data/reddit-demand.sqlite`
- 默认配置：`config/subreddits.json`
- 默认凭据文件：`.env`

工具默认只读，不提供发帖、评论、投票、私信、删除或 moderation 命令。

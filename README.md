# Slack PR Approver

Slack bot that approves a GitHub pull request when given its URL.

## Setup

1. Create a Slack app (Socket Mode) and add a slash command `/approve-pr`.
2. Add bot scopes: `commands`.
3. Install the app to your workspace and get:
   - `SLACK_BOT_TOKEN`
   - `SLACK_SIGNING_SECRET`
   - `SLACK_APP_TOKEN` (Socket Mode)
4. Create a GitHub personal access token with `repo` scope (or fine-grained equivalent with PR review permission).

## Run (uv)

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -e .
cp .env.example .env
python app.py
```

## Docker

```bash
docker build -t slack-pr-approver .
docker run --rm --env-file .env slack-pr-approver
```

## Usage

In Slack:

```
/approve-pr https://github.com/OWNER/REPO/pull/123
```

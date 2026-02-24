import logging
import os
import re
from dataclasses import dataclass

from dotenv import load_dotenv
import requests
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler


PR_URL_RE = re.compile(
    r"https?://github\.com/(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)/pull/(?P<number>\d+)(?:/[^\s>]*)?"
)


@dataclass(frozen=True)
class PullRequestRef:
    owner: str
    repo: str
    number: int


class GitHubApprovalError(RuntimeError):
    pass


def parse_pr_url(url: str) -> PullRequestRef:
    cleaned = url.strip()
    if cleaned.startswith("<") and cleaned.endswith(">"):
        cleaned = cleaned[1:-1]
    if "|" in cleaned:
        cleaned = cleaned.split("|", 1)[0]
    match = PR_URL_RE.search(cleaned)
    if not match:
        raise GitHubApprovalError("Expected a GitHub PR URL like https://github.com/OWNER/REPO/pull/123")
    return PullRequestRef(
        owner=match.group("owner"),
        repo=match.group("repo"),
        number=int(match.group("number")),
    )


def approve_pr(pr: PullRequestRef, token: str) -> dict:
    api_url = f"https://api.github.com/repos/{pr.owner}/{pr.repo}/pulls/{pr.number}/reviews"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    payload = {"event": "APPROVE"}
    response = requests.post(api_url, headers=headers, json=payload, timeout=20)
    if response.status_code >= 400:
        detail = response.text.strip()
        raise GitHubApprovalError(
            f"GitHub API error ({response.status_code}) approving PR: {detail}"
        )
    return response.json()


def build_app() -> App:
    slack_bot_token = os.getenv("SLACK_BOT_TOKEN")
    slack_signing_secret = os.getenv("SLACK_SIGNING_SECRET")

    if not slack_bot_token or not slack_signing_secret:
        raise RuntimeError("Missing SLACK_BOT_TOKEN or SLACK_SIGNING_SECRET")

    app = App(token=slack_bot_token, signing_secret=slack_signing_secret)

    @app.command("/approve-pr")
    def approve_pr_command(ack, respond, command, logger):
        ack()
        github_token = os.getenv("GITHUB_TOKEN")
        if not github_token:
            respond("Missing GITHUB_TOKEN env var.")
            return

        text = (command.get("text") or "").strip()
        logger.info("approve_pr_command text=%r raw_command=%s", text, command)
        if not text:
            respond("Provide a GitHub PR URL. Example: /approve-pr https://github.com/OWNER/REPO/pull/123")
            return

        try:
            pr = parse_pr_url(text)
            approval = approve_pr(pr, github_token)
        except GitHubApprovalError as exc:
            respond(f"Approval failed: {exc}")
            return
        except Exception:
            respond("Approval failed: unexpected error.")
            raise

        url = approval.get("html_url") or text
        respond(f"Approved PR: {url}")

    return app


def main() -> None:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    app = build_app()
    app_token = os.getenv("SLACK_APP_TOKEN")
    if not app_token:
        raise RuntimeError("Missing SLACK_APP_TOKEN")

    SocketModeHandler(app, app_token).start()


if __name__ == "__main__":
    main()

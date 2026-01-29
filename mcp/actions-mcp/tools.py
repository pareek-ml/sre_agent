import httpx
import os
# from typing import Dict, Any, List, Optional

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

async def notify_slack(channel: str, message: str) -> str:
    """
    Send a message to a Slack channel.
    """
    if not SLACK_BOT_TOKEN:
        print(f"[SIMULATION] Slack notify to #{channel}: {message}")
        return "Simulated: Slack message sent (Token not set)"
        
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            "https://slack.com/api/chat.postMessage",
            headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
            json={"channel": channel, "text": message}
        )
        if response.status_code != 200 or not response.json().get("ok"):
             return f"Error sending Slack message: {response.text}"
        
        return f"Slack message sent to {channel}"

async def create_github_issue(repo: str, title: str, body: str, labels: list[str] = []) -> str:
    """
    Create a GitHub issue in 'owner/repo'.
    """
    if not GITHUB_TOKEN:
         print(f"[SIMULATION] Create GitHub Issue in {repo}: {title} | Labels: {labels}")
         return "Simulated: GitHub issue created (Token not set)"

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"https://api.github.com/repos/{repo}/issues",
            headers={
                "Authorization": f"Bearer {GITHUB_TOKEN}",
                "Accept": "application/vnd.github.v3+json"
            },
            json={
                "title": title,
                "body": body,
                "labels": labels
            }
        )
        if response.status_code != 201:
             return f"Error creating GitHub issue: {response.text}"
             
        data = response.json()
        return f"Created Issue #{data.get('number')}: {data.get('html_url')}"

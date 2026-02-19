from fastapi import FastAPI, BackgroundTasks
from agent.models import WebhookPayload
from agent.settings import settings
from agent.mcp_client import MCPClient
import logging
import json

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sre-agent")

app = FastAPI()

# Initialize Clients
prom_client = MCPClient(settings.PROM_MCP_URL)
loki_client = MCPClient(settings.LOKI_MCP_URL)
actions_client = MCPClient(settings.ACTIONS_MCP_URL)


async def investigate_alert(payload: WebhookPayload):
    """
    Orchestrates the investigation of an alert.
    """
    logger.info(f"🕵️‍♂️ Starting investigation for {len(payload.alerts)} alerts")

    for alert in payload.alerts:
        logger.info(
            f"Processing alert: {alert.labels.get('alertname')} - {alert.status}"
        )

        # 1. Gather Context (Prometheus)
        # We want to see the actual metric value.
        # Construct a query based on labels.
        # E.g. if alertname="HighErrorRate", we might look for 'http_requests_total'.

        investigation_summary = []
        investigation_summary.append(f"**Alert**: {alert.labels.get('alertname')}")
        investigation_summary.append(f"**Severity**: {alert.labels.get('severity')}")
        investigation_summary.append(
            f"**Description**: {alert.annotations.get('description')}"
        )

        # Determine relevant service
        service_name = (
            alert.labels.get("service") or alert.labels.get("job") or "telemetry-gen"
        )

        # 2. Get Recent Logs (Loki)
        # We'll look for error samples in the last 15 minutes.
        try:
            logger.info(f"  🔍 Querying Loki for service: {service_name}")
            logs_result = await loki_client.call_tool(
                "error_samples", {"service": service_name, "limit": 5, "window": "15m"}
            )

            # Extract text from result
            # MCP call_tool returns CallToolResult, which has content=[TextContent(...)]
            log_content = logs_result.content[0].text
            investigation_summary.append("\n**Recent Error Logs (Loki)**:")
            investigation_summary.append(f"```json\n{log_content}\n```")

        except Exception as e:
            logger.error(f"Failed to query Loki: {e}")
            investigation_summary.append(f"\n*Failed to fetch logs: {e}*")

        # 3. Take Action (GitHub Issue)
        # Create a detailed issue body
        issue_title = f"Incident: {alert.labels.get('alertname')} on {service_name}"
        issue_body = "\n".join(investigation_summary)

        try:
            logger.info("  📝 Creating GitHub Issue...")
            gh_result = await actions_client.call_tool(
                "create_github_issue",
                {
                    "repo": "pareek-ml/sre_agent",  # Demo repo
                    "title": issue_title,
                    "body": issue_body,
                    "labels": ["incident", "automated"],
                },
            )
            gh_link = gh_result.content[0].text
            logger.info(f"  ✅ Issue created: {gh_link}")
        except Exception as e:
            logger.error(f"Failed to create GitHub issue: {e}")

        # 4. Notify Slack
        try:
            logger.info("  📢 Notifying Slack...")
            slack_msg = f"🚨 *Incident Detected* 🚨\nAlert: {alert.labels.get('alertname')}\nService: {service_name}\nStatus: {alert.status}\n\nInvestigation started. Issue created."
            await actions_client.call_tool(
                "notify_slack", {"channel": "#ops", "message": slack_msg}
            )
        except Exception as e:
            logger.error(f"Failed to notify Slack: {e}")


@app.post("/alert")
async def receive_alert(payload: WebhookPayload, background_tasks: BackgroundTasks):
    """
    Webhook receiver for Alertmanager.
    """
    logger.info(f"Received webhook: {payload}")
    # Run investigation in background so we don't block Alertmanager
    background_tasks.add_task(investigate_alert, payload)
    return {"status": "received", "processing": True}


@app.get("/health")
def health():
    return {"status": "ok"}

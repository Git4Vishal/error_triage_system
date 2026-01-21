"""Notification Generator Agent - Creates alerts for SRE team"""
from typing import Dict
from ..graph.state import ErrorTriageState
import logging
import json

logger = logging.getLogger(__name__)

class NotificationGeneratorAgent:
    """
    Generates contextual notifications for SRE team.

    Only sends notifications if manual intervention is required.
    """

    SEVERITY_COLORS = {
        "critical": "#FF0000",  # Red
        "high": "#FF6600",      # Orange
        "medium": "#FFCC00",    # Yellow
        "low": "#00CC00"        # Green
    }

    def determine_severity(self, state: ErrorTriageState) -> str:
        """Determine alert severity based on error category and confidence"""

        error_category = state.get("error_category", "unknown")
        confidence = state.get("root_cause", {}).get("confidence", 0.5)

        # Critical: permission errors, unknown errors with high confidence
        if error_category == "permission_error":
            return "critical"
        if error_category == "unknown" and confidence > 0.7:
            return "critical"

        # High: data errors, timeouts
        if error_category in ["data_error", "timeout"]:
            return "high"

        # Medium: dependency errors (usually easy fix)
        if error_category == "dependency_error":
            return "medium"

        # Low: resource exhaustion (auto-fixable)
        if error_category == "resource_exhaustion":
            return "low"

        return "medium"

    def create_slack_message(self, state: ErrorTriageState) -> Dict:
        """
        Create Slack message payload.

        Returns formatted Slack blocks with error context.
        """

        severity = self.determine_severity(state)
        color = self.SEVERITY_COLORS[severity]

        root_cause = state.get("root_cause", {})
        remediation_plan = state.get("remediation_plan", {})
        fix_result = state.get("fix_result", {})

        # Build message blocks
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🚨 {state['service_name'].upper()} Error: {state['resource_id']}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Service:*\n{state['service_name']}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Resource ID:*\n`{state['resource_id']}`"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Severity:*\n{severity.upper()}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Error Category:*\n{state.get('error_category', 'unknown')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Timestamp:*\n{state['error_timestamp']}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Project:*\n{state['project_id']}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Root Cause:*\n{root_cause.get('details', 'Unknown')} (confidence: {root_cause.get('confidence', 0)*100:.0f}%)"
                }
            }
        ]

        # Add auto-fix status if applicable
        if state.get("is_auto_fixable"):
            fix_status = "✅ Successfully applied" if state.get("auto_fix_applied") else "❌ Fix failed"
            fix_details = fix_result.get("message", "No details")

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Auto-Fix Status:*\n{fix_status}\n_{fix_details}_"
                }
            })
        else:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*Manual Intervention Required*\n⚠️ This issue cannot be auto-fixed"
                }
            })

        # Add remediation steps
        steps = remediation_plan.get("steps", [])
        if steps:
            steps_text = "\n".join([f"{i+1}. {step}" for i, step in enumerate(steps)])
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Recommended Actions:*\n{steps_text}"
                }
            })

        # Add links
        logs_url = f"https://console.cloud.google.com/logs/query;query={state['resource_id']};project={state['project_id']}"
        blocks.append({
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "View Logs"
                    },
                    "url": logs_url
                },
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "View Runbook"
                    },
                    "url": "https://runbook.example.com"
                }
            ]
        })

        return {
            "attachments": [
                {
                    "color": color,
                    "blocks": blocks
                }
            ]
        }

    def send_notification(self, message: Dict) -> bool:
        """
        Send notification to Slack.

        In production: Uses Slack webhook
        For demo: Logs the message
        """

        import os
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")

        if not webhook_url or webhook_url == "https://hooks.slack.com/services/YOUR/WEBHOOK/URL":
            logger.info("Slack webhook not configured, logging notification instead")
            logger.info(f"Notification payload:\n{json.dumps(message, indent=2)}")
            return True

        # Send to Slack
        import requests
        try:
            response = requests.post(
                webhook_url,
                json=message,
                timeout=10
            )
            response.raise_for_status()
            logger.info("Notification sent successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False

    def generate(self, state: ErrorTriageState) -> Dict:
        """
        Generate and send notification if needed.

        Returns:
            Dict with notification payload
        """

        # Only send notification if manual intervention is required
        if state.get("auto_fix_applied"):
            logger.info("Fix applied automatically, no notification needed")
            return {"notification": None}

        logger.info("Generating notification for manual intervention")

        message = self.create_slack_message(state)
        self.send_notification(message)

        return {"notification": message}

def notification_agent(state: ErrorTriageState) -> Dict:
    """
    Agent entry point for LangGraph workflow.
    """
    generator = NotificationGeneratorAgent()
    return generator.generate(state)
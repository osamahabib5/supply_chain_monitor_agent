"""
Notification service for approval workflow emails and alerts.
"""
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


async def send_approval_notification(
    shipment_id: str,
    risk_level: str,
    recommendation_text: str,
    approver_email: str | None = None,
) -> dict:
    """
    Send notification to approvers about a new recommendation requiring review.

    In production, this would integrate with email service (SendGrid, SES),
    Slack webhooks, or SMS providers. For MVP, logs the notification.
    """
    notification = {
        "type": "approval_required",
        "shipment_id": shipment_id,
        "risk_level": risk_level,
        "subject": f"Action Required: Risk Assessment for {shipment_id}",
        "body": f"""
Supply Chain Disruption Alert

Shipment: {shipment_id}
Risk Level: {risk_level.upper()}
Recommendation: {recommendation_text}

Please review and approve/reject in the dashboard.

Time: {datetime.utcnow().isoformat()}
        """.strip(),
        "sent_to": approver_email or "approvers@company.com",
        "timestamp": datetime.utcnow().isoformat(),
    }

    logger.info(f"Notification sent for shipment {shipment_id}: risk={risk_level}")

    # In production, would call email/Slack API here
    # For MVP, we log and return the notification payload

    return {"status": "logged", "notification": notification}

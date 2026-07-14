"""
Audit trail utility — records all actions for compliance via asyncpg.
"""
import json
import uuid
from datetime import datetime
from api.database import execute


async def log_action(
    action_type: str,
    shipment_id: uuid.UUID | None = None,
    user_id: str | None = None,
    user_email: str | None = None,
    action_details: dict | None = None,
    ip_address: str | None = None,
) -> dict:
    """
    Record an audit trail entry for compliance and traceability.
    """
    entry = {
        "id": str(uuid.uuid4()),
        "action_type": action_type,
        "shipment_id": str(shipment_id) if shipment_id else None,
        "user_id": user_id,
        "user_email": user_email,
        "action_details": action_details or {},
        "timestamp": datetime.utcnow(),
        "ip_address": ip_address,
        "status": "completed",
    }

    await execute(
        """INSERT INTO audit_logs (id, action_type, shipment_id, user_id, user_email,
           action_details, timestamp, ip_address, status)
           VALUES ($1,$2,$3,$4,$5,$6::jsonb,$7,$8,$9)""",
        entry["id"], entry["action_type"], entry["shipment_id"],
        entry["user_id"], entry["user_email"],
        json.dumps(entry["action_details"]), entry["timestamp"],
        entry["ip_address"], entry["status"],
    )
    return entry

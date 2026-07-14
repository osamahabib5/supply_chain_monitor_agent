"""
Audit trail API routes (asyncpg).
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.database import fetch, fetch_one

router = APIRouter(prefix="/api/audit", tags=["Audit Trail"])


@router.get("/log")
async def get_audit_logs(
    shipment_id: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    user_email: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """Retrieve audit trail logs with optional filters."""
    if shipment_id:
        ship = await fetch_one("SELECT id FROM shipments WHERE shipment_id = $1", shipment_id)
        if not ship:
            return []
        query = "SELECT * FROM audit_logs WHERE shipment_id = $1"
        params: list = [ship["id"]]
        idx = 2
    else:
        query = "SELECT * FROM audit_logs WHERE 1=1"
        params = []
        idx = 1

    if action_type:
        query += f" AND action_type = ${idx}"
        params.append(action_type)
        idx += 1

    if user_email:
        query += f" AND user_email ILIKE ${idx}"
        params.append(f"%{user_email}%")
        idx += 1

    query += f" ORDER BY timestamp DESC LIMIT ${idx} OFFSET ${idx + 1}"
    params.extend([limit, offset])

    rows = await fetch(query, *params)
    return rows


@router.get("/log/{log_id}")
async def get_audit_log_entry(log_id: str):
    """Get a specific audit log entry."""
    row = await fetch_one("SELECT * FROM audit_logs WHERE id = $1", log_id)
    if not row:
        raise HTTPException(status_code=404, detail="Audit log entry not found")
    return row

"""
Recommendation management and approval API routes (asyncpg).
"""
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.database import fetch, fetch_one, execute
from api.utils.audit import log_action

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])


@router.get("/list")
async def list_recommendations(
    shipment_id: Optional[str] = Query(None),
    approval_status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List recommendations with optional filters."""
    if shipment_id:
        ship = await fetch_one("SELECT id FROM shipments WHERE shipment_id = $1", shipment_id)
        if not ship:
            return []
        if approval_status:
            rows = await fetch(
                "SELECT * FROM recommendations WHERE shipment_id=$1 AND approval_status=$2 ORDER BY created_at DESC LIMIT $3 OFFSET $4",
                ship["id"], approval_status, limit, offset,
            )
        else:
            rows = await fetch(
                "SELECT * FROM recommendations WHERE shipment_id=$1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",
                ship["id"], limit, offset,
            )
    elif approval_status:
        rows = await fetch(
            "SELECT * FROM recommendations WHERE approval_status=$1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",
            approval_status, limit, offset,
        )
    else:
        rows = await fetch(
            "SELECT * FROM recommendations ORDER BY created_at DESC LIMIT $1 OFFSET $2",
            limit, offset,
        )
    return rows


@router.get("/{recommendation_id}")
async def get_recommendation(recommendation_id: str):
    """Get a specific recommendation by ID."""
    row = await fetch_one("SELECT * FROM recommendations WHERE id = $1", recommendation_id)
    if not row:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return row


@router.post("/review")
async def review_recommendation(review: dict):
    """
    Approve or reject a recommendation (human-in-the-loop).
    """
    action = review.get("action", "")
    if action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")

    rec = await fetch_one("SELECT * FROM recommendations WHERE id = $1", review["recommendation_id"])
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    if rec["approval_status"] != "pending":
        raise HTTPException(status_code=400, detail=f"Recommendation already {rec['approval_status']}")

    new_status = "approved" if action == "approve" else "rejected"
    now = datetime.utcnow()

    await execute(
        """UPDATE recommendations SET approval_status=$1, approval_timestamp=$2,
           approval_notes=$3, approved_by_user_id=$4 WHERE id=$5""",
        new_status, now, review.get("notes"), review.get("user_id"),
        review["recommendation_id"],
    )

    await log_action(
        action_type=f"recommendation_{new_status}",
        shipment_id=uuid.UUID(rec["shipment_id"]) if rec.get("shipment_id") else None,
        user_id=review.get("user_id"),
        user_email=review.get("user_email"),
        action_details={
            "recommendation_id": str(rec["id"]),
            "action": action,
            "notes": review.get("notes"),
            "previous_status": "pending",
            "new_status": new_status,
        },
    )

    row = await fetch_one("SELECT * FROM recommendations WHERE id = $1", review["recommendation_id"])
    return row

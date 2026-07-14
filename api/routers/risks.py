"""
Risk assessment API routes (asyncpg).
"""
import json
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.database import fetch, fetch_one, execute
from api.services.agent_loop import assess_shipment_risk
from api.services.notification_service import send_approval_notification
from api.utils.audit import log_action

router = APIRouter(prefix="/api/risks", tags=["Risk Assessments"])


@router.post("/assess")
async def trigger_risk_assessment(request: dict):
    """
    Trigger a risk assessment for a shipment.
    Runs the full agent loop: gather data → LLM analysis → recommendation.
    """
    shipment = await fetch_one(
        "SELECT * FROM shipments WHERE shipment_id = $1", request["shipment_id"]
    )
    if not shipment:
        raise HTTPException(status_code=404, detail=f"Shipment {request['shipment_id']} not found")

    shipment_dict = {
        "shipment_id": shipment["shipment_id"],
        "origin_port": shipment["origin_port"],
        "destination_port": shipment["destination_port"],
        "origin_country": shipment.get("origin_country"),
        "destination_country": shipment.get("destination_country"),
        "goods_type": shipment.get("goods_type"),
        "cargo_weight_kg": float(shipment["cargo_weight_kg"]) if shipment.get("cargo_weight_kg") else 0,
        "shipping_line": shipment.get("shipping_line"),
        "estimated_departure": str(shipment.get("estimated_departure", "")),
        "estimated_arrival": str(shipment.get("estimated_arrival", "")),
        "status": shipment.get("status", "in_transit"),
    }

    result = await assess_shipment_risk(
        shipment=shipment_dict,
        llm_provider=request.get("llm_provider"),
    )

    now = datetime.utcnow()
    risk_id = str(uuid.uuid4())
    rec_id = str(uuid.uuid4())

    # Store risk assessment
    await execute(
        """INSERT INTO risk_assessments (id, shipment_id, assessment_timestamp,
           risk_level, risk_score, risk_factors, llm_provider, llm_response, created_at)
           VALUES ($1,$2,$3,$4,$5,$6::jsonb,$7,$8::jsonb,$9)""",
        risk_id, shipment["id"], now,
        result["risk_level"], str(result["risk_score"]),
        json.dumps(result["risk_factors"]), result["llm_provider"],
        json.dumps(result.get("llm_response_raw")) if result.get("llm_response_raw") else None, now,
    )

    # Store recommendation
    await execute(
        """INSERT INTO recommendations (id, risk_assessment_id, shipment_id,
           recommendation_type, recommendation_text, alternative_routes,
           estimated_cost_impact, approval_status, created_at)
           VALUES ($1,$2,$3,$4,$5,$6::jsonb,$7,$8,$9)""",
        rec_id, risk_id, shipment["id"],
        result["recommendation_type"], result["recommendation_text"],
        json.dumps(result.get("alternative_routes", [])),
        str(result.get("estimated_cost_impact", 0)),
        "pending", now,
    )

    await log_action(
        action_type="risk_assessed",
        shipment_id=uuid.UUID(shipment["id"]),
        action_details={
            "risk_level": result["risk_level"],
            "risk_score": result["risk_score"],
            "llm_provider": result["llm_provider"],
            "cost_usd": result.get("cost_usd", 0),
        },
    )

    if result["risk_level"] in ("high", "critical"):
        await send_approval_notification(
            shipment_id=request["shipment_id"],
            risk_level=result["risk_level"],
            recommendation_text=result["recommendation_text"],
        )

    return result


@router.get("/list")
async def list_risk_assessments(
    shipment_id: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List risk assessments with optional filters."""
    if shipment_id:
        ship = await fetch_one("SELECT id FROM shipments WHERE shipment_id = $1", shipment_id)
        if not ship:
            return []
        if risk_level:
            rows = await fetch(
                "SELECT * FROM risk_assessments WHERE shipment_id=$1 AND risk_level=$2 ORDER BY created_at DESC LIMIT $3 OFFSET $4",
                ship["id"], risk_level, limit, offset,
            )
        else:
            rows = await fetch(
                "SELECT * FROM risk_assessments WHERE shipment_id=$1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",
                ship["id"], limit, offset,
            )
    elif risk_level:
        rows = await fetch(
            "SELECT * FROM risk_assessments WHERE risk_level=$1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",
            risk_level, limit, offset,
        )
    else:
        rows = await fetch(
            "SELECT * FROM risk_assessments ORDER BY created_at DESC LIMIT $1 OFFSET $2",
            limit, offset,
        )
    return rows


@router.get("/{assessment_id}")
async def get_risk_assessment(assessment_id: str):
    """Get a specific risk assessment by ID."""
    row = await fetch_one("SELECT * FROM risk_assessments WHERE id = $1", assessment_id)
    if not row:
        raise HTTPException(status_code=404, detail="Risk assessment not found")
    return row

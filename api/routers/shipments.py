"""
Shipment management API routes (asyncpg).
"""
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.database import fetch, fetch_one, execute

router = APIRouter(prefix="/api/shipments", tags=["Shipments"])


@router.get("/")
async def list_shipments(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List all shipments with optional status filter."""
    if status:
        rows = await fetch(
            "SELECT * FROM shipments WHERE status = $1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",
            status, limit, offset,
        )
    else:
        rows = await fetch(
            "SELECT * FROM shipments ORDER BY created_at DESC LIMIT $1 OFFSET $2",
            limit, offset,
        )
    return rows


@router.get("/{shipment_id}")
async def get_shipment(shipment_id: str):
    """Get a specific shipment by its shipment_id."""
    row = await fetch_one(
        "SELECT * FROM shipments WHERE shipment_id = $1", shipment_id
    )
    if not row:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return row


@router.post("/", status_code=201)
async def create_shipment(data: dict):
    """Create a new shipment."""
    existing = await fetch_one(
        "SELECT id FROM shipments WHERE shipment_id = $1", data["shipment_id"]
    )
    if existing:
        raise HTTPException(status_code=400, detail="Shipment with this ID already exists")

    now = datetime.utcnow()
    sid = str(uuid.uuid4())
    await execute(
        """INSERT INTO shipments (id, shipment_id, origin_port, destination_port,
           origin_country, destination_country, goods_type, cargo_weight_kg,
           shipping_line, estimated_departure, estimated_arrival, status,
           created_at, updated_at)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)""",
        sid, data["shipment_id"], data["origin_port"], data["destination_port"],
        data.get("origin_country"), data.get("destination_country"),
        data.get("goods_type"), str(data.get("cargo_weight_kg") or ""),
        data.get("shipping_line"),
        data.get("estimated_departure"), data.get("estimated_arrival"),
        data.get("status", "in_transit"), now, now,
    )
    row = await fetch_one("SELECT * FROM shipments WHERE id = $1", sid)
    return row


@router.put("/{shipment_id}")
async def update_shipment(shipment_id: str, data: dict):
    """Update an existing shipment."""
    existing = await fetch_one("SELECT * FROM shipments WHERE shipment_id = $1", shipment_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Shipment not found")

    now = datetime.utcnow()
    await execute(
        """UPDATE shipments SET origin_port=$1, destination_port=$2, origin_country=$3,
           destination_country=$4, goods_type=$5, cargo_weight_kg=$6,
           shipping_line=$7, estimated_departure=$8, estimated_arrival=$9,
           status=$10, updated_at=$11
           WHERE shipment_id=$12""",
        data["origin_port"], data["destination_port"],
        data.get("origin_country"), data.get("destination_country"),
        data.get("goods_type"), str(data.get("cargo_weight_kg") or ""),
        data.get("shipping_line"),
        data.get("estimated_departure"), data.get("estimated_arrival"),
        data.get("status", "in_transit"), now,
        shipment_id,
    )
    row = await fetch_one("SELECT * FROM shipments WHERE shipment_id = $1", shipment_id)
    return row


@router.delete("/{shipment_id}", status_code=204)
async def delete_shipment(shipment_id: str):
    """Delete a shipment."""
    existing = await fetch_one("SELECT id FROM shipments WHERE shipment_id = $1", shipment_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Shipment not found")
    await execute("DELETE FROM shipments WHERE shipment_id = $1", shipment_id)
    return None

"""
User management API routes (asyncpg).
"""
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.database import fetch, fetch_one, execute

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/")
async def list_users(
    role: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List all users."""
    if role:
        rows = await fetch(
            "SELECT * FROM users WHERE role = $1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",
            role, limit, offset,
        )
    else:
        rows = await fetch(
            "SELECT * FROM users ORDER BY created_at DESC LIMIT $1 OFFSET $2",
            limit, offset,
        )
    return rows


@router.get("/{user_id}")
async def get_user(user_id: str):
    """Get a specific user."""
    row = await fetch_one("SELECT * FROM users WHERE id = $1", user_id)
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return row


@router.post("/", status_code=201)
async def create_user(data: dict):
    """Create a new user."""
    existing = await fetch_one("SELECT id FROM users WHERE email = $1", data["email"])
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    uid = str(uuid.uuid4())
    now = datetime.utcnow()

    await execute(
        """INSERT INTO users (id, email, name, role, department,
           can_approve_recommendations, created_at)
           VALUES ($1,$2,$3,$4,$5,$6,$7)""",
        uid, data["email"], data["name"],
        data.get("role"), data.get("department"),
        data.get("can_approve_recommendations", False),
        now,
    )
    row = await fetch_one("SELECT * FROM users WHERE id = $1", uid)
    return row

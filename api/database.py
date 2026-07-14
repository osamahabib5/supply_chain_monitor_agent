"""
Database connection — asyncpg pool via Supabase PostgreSQL connection string.
All database operations use this single connection pool.
"""
import logging
from typing import Any

import asyncpg
from api.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool:
    """
    Return the asyncpg connection pool, creating it lazily on first call.
    Uses the Supabase session pooler (port 6543) — ideal for serverless.
    """
    global _pool
    if _pool is None:
        if not settings.database_url:
            raise RuntimeError(
                "DATABASE_URL not set. Copy it from Supabase Dashboard → Settings → Database → Connection string → Session pooler"
            )
        logger.info("Initializing database connection pool...")
        _pool = await asyncpg.create_pool(
            settings.database_url,
            min_size=1,
            max_size=10,
            command_timeout=30,
            statement_cache_size=0,  # Required for Supabase PgBouncer (transaction mode)
        )
        logger.info("Database connection pool ready")
    return _pool


async def close_pool() -> None:
    """Close the connection pool (call during shutdown)."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("Database connection pool closed")


async def fetch(query: str, *args: Any) -> list[dict]:
    """Execute a SELECT query and return rows as dicts."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *args)
        return [dict(row) for row in rows]


async def fetch_one(query: str, *args: Any) -> dict | None:
    """Execute a SELECT query and return a single row as dict, or None."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, *args)
        return dict(row) if row else None


async def execute(query: str, *args: Any) -> str:
    """Execute an INSERT/UPDATE/DELETE and return the status."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(query, *args)
        return result


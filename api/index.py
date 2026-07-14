"""
FastAPI application — main entry point.
Supports both local development (uvicorn) and serverless deployment (Mangum for Vercel).
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings
from api.routers import (
    shipments_router,
    risks_router,
    recommendations_router,
    audit_router,
    users_router,
)
from api.schemas import HealthResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info(f"Starting Supply Chain Monitor Agent (env={settings.app_env})")
    logger.info(f"Default LLM provider: {settings.default_llm_provider}")

    # Verify database connection on startup
    try:
        from api.database import get_pool
        pool = await get_pool()
        logger.info("Database connection verified")
    except Exception as e:
        logger.warning(f"Database not available: {e}")

    yield

    # Clean up pool on shutdown
    try:
        from api.database import close_pool
        await close_pool()
    except Exception:
        pass

    logger.info("Shutting down Supply Chain Monitor Agent")


# Initialize FastAPI app
app = FastAPI(
    title="Supply Chain Disruption Monitor",
    description="AI-powered supply chain risk assessment agent with human-in-the-loop approval workflow",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(shipments_router)
app.include_router(risks_router)
app.include_router(recommendations_router)
app.include_router(audit_router)
app.include_router(users_router)


# ─── Health Check ───────────────────────────────────────────

@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring and deployment verification."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        default_llm_provider=settings.default_llm_provider,
    )


@app.get("/api/", tags=["Health"])
async def root():
    """Root endpoint."""
    return {
        "service": "Supply Chain Disruption Monitor Agent",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


# ─── Mangum handler for Vercel serverless ───────────────────

try:
    from mangum import Mangum
    handler = Mangum(app, lifespan="off")
except ImportError:
    handler = None
    logger.info("Mangum not available — running in non-serverless mode")

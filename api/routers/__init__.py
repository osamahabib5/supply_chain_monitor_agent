from api.routers.shipments import router as shipments_router
from api.routers.risks import router as risks_router
from api.routers.recommendations import router as recommendations_router
from api.routers.audit import router as audit_router
from api.routers.users import router as users_router

__all__ = [
    "shipments_router",
    "risks_router",
    "recommendations_router",
    "audit_router",
    "users_router",
]

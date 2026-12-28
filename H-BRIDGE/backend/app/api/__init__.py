from app.api.auth import router as auth_router
from app.api.accounts import router as accounts_router
from app.api.transfers import router as transfers_router
from app.api.verification import router as verification_router
from app.api.admin import router as admin_router
from app.api.health import router as health_router
from app.api.agent import router as agent_router
from app.api.enrollment import router as enrollment_router

__all__ = [
    "auth_router",
    "accounts_router",
    "transfers_router",
    "verification_router",
    "admin_router",
    "health_router",
    "agent_router",
    "enrollment_router"
]

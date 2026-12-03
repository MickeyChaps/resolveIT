from fastapi import APIRouter

from app.internal.agents.router import router as agents_router
from app.internal.auth.router import router as auth_router
from app.internal.dashboard.router import router as dashboard_router
from app.internal.reports.router import router as reports_router
from app.internal.tickets.router import router as tickets_router
from app.internal.users.router import router as users_router

router_handler = APIRouter(prefix="/api/v1")
router_handler.include_router(auth_router)
router_handler.include_router(users_router)
router_handler.include_router(agents_router)
router_handler.include_router(tickets_router)
router_handler.include_router(dashboard_router)
router_handler.include_router(reports_router)

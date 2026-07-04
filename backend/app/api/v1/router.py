from fastapi import APIRouter
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.events import router as events_router
from app.api.v1.endpoints.orders import router as orders_router
from app.api.v1.endpoints.admin.events import router as admin_events_router
from app.api.v1.endpoints.admin.tickets import router as admin_tickets_router
from app.api.v1.endpoints.admin.orders import router as admin_orders_router
from app.api.v1.endpoints.admin.members import router as admin_members_router

api_router = APIRouter()

# Public & Member Router
api_router.include_router(auth_router)
api_router.include_router(events_router)
api_router.include_router(orders_router)

# Admin Router
api_router.include_router(admin_events_router)
api_router.include_router(admin_tickets_router)
api_router.include_router(admin_orders_router)
api_router.include_router(admin_members_router)

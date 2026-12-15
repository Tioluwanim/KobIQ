"""Versioned API root."""

from fastapi import APIRouter

from app.modules.activity.routes import router as activity_router
from app.modules.auth.routes import router as auth_router
from app.modules.bank_connections.routes import router as bank_connections_router
from app.modules.financial_profiles.routes import router as finance_router
from app.modules.intelligence.api.routes import router as intelligence_v2_router
from app.modules.intelligence.routes import router as intelligence_router
from app.modules.opportunities.admin_routes import router as moderation_router
from app.modules.opportunities.routes import router as opportunities_router
from app.modules.payments.routes import router as payments_router
from app.modules.payments.webhooks.novac import router as novac_webhook_router
from app.modules.savings.routes import router as savings_router
from app.modules.users.admin_routes import router as admin_router
from app.modules.users.routes import router as users_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(finance_router)
api_v1_router.include_router(intelligence_router)
api_v1_router.include_router(intelligence_v2_router)
api_v1_router.include_router(savings_router)
api_v1_router.include_router(opportunities_router)
api_v1_router.include_router(moderation_router)
api_v1_router.include_router(payments_router)
api_v1_router.include_router(novac_webhook_router)
api_v1_router.include_router(bank_connections_router)
api_v1_router.include_router(activity_router)

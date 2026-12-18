"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    ai,
    analytics,
    auth,
    blockchain,
    documents,
    health,
    organizations,
    verification,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(documents.router)
api_router.include_router(verification.router)
api_router.include_router(blockchain.router)
api_router.include_router(analytics.router)
api_router.include_router(ai.router)
api_router.include_router(admin.router)

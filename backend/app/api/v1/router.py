"""Root router for API version 1."""

from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router
from app.modules.identity.router import router as identity_router
from app.modules.preferences.router import router as preferences_router
from app.modules.organizations.router import router as organizations_router

api_router = APIRouter()

# Infrastructure and application health.
api_router.include_router(health_router)

# Identity and authentication.
api_router.include_router(identity_router)
api_router.include_router(preferences_router)
api_router.include_router(organizations_router)

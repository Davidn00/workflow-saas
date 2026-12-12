"""Root router for API version 1."""

from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router
from app.modules.crm.router import router as crm_router
from app.modules.identity.router import router as identity_router
from app.modules.identity.router import users_router
from app.modules.organizations.router import router as organizations_router
from app.modules.preferences.router import router as preferences_router
from app.modules.tasks.router import router as tasks_router

api_router = APIRouter()

# Health and infrastructure.
api_router.include_router(health_router)

# Authentication and user profile.
api_router.include_router(identity_router)
api_router.include_router(users_router)

# User preferences.
api_router.include_router(preferences_router)

# Organization and membership management.
api_router.include_router(organizations_router)

# Customer relationship management and commercial pipeline.
api_router.include_router(crm_router)

# Task management, assignments, comments, and business rules.
api_router.include_router(tasks_router)

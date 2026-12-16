"""Root router for API version 1."""

from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router
from app.modules.audit.router import router as audit_router
from app.modules.crm.router import router as crm_router
from app.modules.exports.router import router as exports_router
from app.modules.identity.router import router as identity_router
from app.modules.identity.router import users_router
from app.modules.jobs.router import router as jobs_router
from app.modules.organizations.router import router as organizations_router
from app.modules.preferences.router import router as preferences_router
from app.modules.tasks.router import router as tasks_router
from app.modules.workflows.approval_router import router as approvals_router
from app.modules.workflows.router import router as workflows_router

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

# Workflow definitions and immutable publications.
api_router.include_router(workflows_router)

# Approval requests and sequential decision engine.
api_router.include_router(approvals_router)

# Organization-scoped immutable audit queries.
api_router.include_router(audit_router)

# Background jobs and exports.
api_router.include_router(jobs_router)
api_router.include_router(exports_router)

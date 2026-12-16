"""Central ORM metadata imports for Alembic.

Every domain model must be imported here so that all tables
are registered in Base.metadata before migration autogeneration.
"""

from app.db.session import Base

# Immutable audit events.
from app.modules.audit.models import AuditEvent

# Authorization.
from app.modules.authorization.models import (
    Permission,
    Role,
    RolePermission,
)

# CRM.
from app.modules.crm.models import Contact, Customer, CustomerNote, Deal

# Export artifacts.
from app.modules.exports.models import ExportArtifact

# Identity.
from app.modules.identity.models import (
    AuthSession,
    IdentityEmailOutbox,
    OneTimeToken,
    RefreshTokenHistory,
    User,
)

# Background job persistence.
from app.modules.jobs.models import BackgroundJob

# Transactional notifications.
from app.modules.notifications.models import EmailDelivery

# Organizations.
from app.modules.organizations.models import (
    Membership,
    Organization,
    OrganizationInvitation,
)

# Stage 6: asynchronous jobs.
# Stage 6: transactional outbox.
from app.modules.outbox.models import (
    OutboxEvent,
    ProcessedEvent,
)

# User preferences.
from app.modules.preferences.models import UserPreference

# Task management.
from app.modules.tasks.models import Task, TaskComment, TaskHistory

# Workflow definitions and approval engine.
from app.modules.workflows.models import (
    ApprovalDecision,
    ApprovalRequest,
    ApprovalStep,
    Workflow,
    WorkflowVersion,
)

# Notifications.

# Exports.

# Keep explicit exports for predictable imports.
__all__ = [
    "Base",
    "User",
    "AuthSession",
    "OneTimeToken",
    "UserPreference",
    "Organization",
    "Membership",
    "OrganizationInvitation",
    "Role",
    "Permission",
    "RolePermission",
    "RefreshTokenHistory",
    "IdentityEmailOutbox",
    "Customer",
    "Contact",
    "CustomerNote",
    "Deal",
    "Task",
    "TaskComment",
    "TaskHistory",
    "Workflow",
    "WorkflowVersion",
    "ApprovalRequest",
    "ApprovalStep",
    "ApprovalDecision",
    "AuditEvent",
    "BackgroundJob",
    "EmailDelivery",
    "ExportArtifact",
    "BackgroundJob",
    "OutboxEvent",
    "ProcessedEvent",
    "EmailDelivery",
    "ExportArtifact",
]

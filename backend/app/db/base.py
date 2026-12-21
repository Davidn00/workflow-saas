"""Central ORM metadata imports for Alembic.

Every domain model must be imported here so that all tables
are registered in Base.metadata before migration autogeneration.
"""

from app.db.session import Base

# AI: knowledge base, conversations, usage/quotas and action proposals.
# NUEVO: AIActionProposal (tabla ai_action_proposals). El nombre debe
# coincidir exactamente con la clase definida en models.py.
from app.modules.assistants.models import (
    AIActionProposal,
    AIConversation,
    AIMessage,
    AIOrganizationQuota,
    AIUsageLog,
    KnowledgeChunk,
    KnowledgeDocument,
)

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

# Transactional outbox.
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

# Keep explicit exports for predictable imports.
__all__ = [
    "Base",
    # Identity.
    "User",
    "AuthSession",
    "OneTimeToken",
    "UserPreference",
    "RefreshTokenHistory",
    "IdentityEmailOutbox",
    # Organizations.
    "Organization",
    "Membership",
    "OrganizationInvitation",
    # Authorization.
    "Role",
    "Permission",
    "RolePermission",
    # CRM.
    "Customer",
    "Contact",
    "CustomerNote",
    "Deal",
    # Tasks.
    "Task",
    "TaskComment",
    "TaskHistory",
    # Workflows.
    "Workflow",
    "WorkflowVersion",
    "ApprovalRequest",
    "ApprovalStep",
    "ApprovalDecision",
    # Audit, jobs, notifications, exports, outbox.
    "AuditEvent",
    "BackgroundJob",
    "EmailDelivery",
    "ExportArtifact",
    "OutboxEvent",
    "ProcessedEvent",
    # AI.
    "AIActionProposal",
    "AIConversation",
    "AIMessage",
    "AIOrganizationQuota",
    "AIUsageLog",
    "KnowledgeChunk",
    "KnowledgeDocument",
]

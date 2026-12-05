
"""Central permission catalog and default role policies."""

from collections.abc import Mapping

# Permission code -> human-readable description.
PERMISSIONS: dict[str, str] = {
    # Organization administration.
    "organization:read": "View organization information.",
    "organization:update": "Update organization settings.",
    "organization:delete": "Delete an organization.",
    "organization:members:read": "View organization members.",
    "organization:members:invite": "Invite organization members.",
    "organization:members:update": "Update member information.",
    "organization:members:suspend": "Suspend organization members.",
    "organization:roles:assign": "Assign allowed organization roles.",

    # CRM.
    "customer:read": "View customers.",
    "customer:create": "Create customers.",
    "customer:update": "Update customers.",
    "customer:delete": "Archive or delete customers.",

    # Contacts and commercial opportunities.
    "contact:read": "View contacts.",
    "contact:create": "Create contacts.",
    "contact:update": "Update contacts.",
    "contact:delete": "Delete contacts.",

    "deal:read": "View commercial opportunities.",
    "deal:create": "Create opportunities.",
    "deal:update": "Update opportunities.",
    "deal:delete": "Delete opportunities.",

    # Task management.
    "task:read": "View tasks.",
    "task:create": "Create tasks.",
    "task:update": "Update tasks.",
    "task:assign": "Assign tasks.",
    "task:delete": "Delete tasks.",

    # Workflow and approvals.
    "workflow:read": "View workflows.",
    "workflow:create": "Create workflows.",
    "workflow:update": "Update draft workflows.",
    "workflow:publish": "Publish workflow versions.",

    "approval:read": "View approval requests.",
    "approval:decide": "Make approval decisions.",

    # Audit.
    "audit:read": "View organization audit events.",
}

# The role names and their permissions are deliberately centralized.
ROLE_PERMISSIONS: Mapping[str, set[str]] = {
    "OWNER": set(PERMISSIONS),

    "ADMIN": set(PERMISSIONS) - {
        "organization:delete",
    },

    "MANAGER": {
        "organization:read",
        "organization:members:read",
        "customer:read",
        "customer:create",
        "customer:update",
        "contact:read",
        "contact:create",
        "contact:update",
        "deal:read",
        "deal:create",
        "deal:update",
        "task:read",
        "task:create",
        "task:update",
        "task:assign",
        "workflow:read",
        "workflow:create",
        "workflow:update",
        "workflow:publish",
        "approval:read",
        "approval:decide",
        "audit:read",
    },

    "MEMBER": {
        "organization:read",
        "customer:read",
        "customer:create",
        "customer:update",
        "contact:read",
        "contact:create",
        "contact:update",
        "deal:read",
        "deal:create",
        "deal:update",
        "task:read",
        "task:create",
        "task:update",
        "workflow:read",
        "approval:read",
    },

    "VIEWER": {
        "organization:read",
        "customer:read",
        "contact:read",
        "deal:read",
        "task:read",
        "workflow:read",
        "approval:read",
    },
}

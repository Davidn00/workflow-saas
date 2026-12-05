
"""Idempotent initialization of built-in roles and permissions."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.authorization.models import (
    Permission,
    Role,
    RolePermission,
)
from app.modules.authorization.permissions import (
    PERMISSIONS,
    ROLE_PERMISSIONS,
)


def seed_authorization(db: Session) -> None:
    """Create missing built-in permissions, roles, and assignments."""

    try:
        permission_records: dict[str, Permission] = {}

        for code, description in PERMISSIONS.items():
            permission = db.scalar(
                select(Permission).where(Permission.code == code)
            )

            if permission is None:
                permission = Permission(
                    code=code,
                    description=description,
                )
                db.add(permission)
                db.flush()

            permission_records[code] = permission

        role_records: dict[str, Role] = {}

        role_names = {
            "OWNER": "Organization Owner",
            "ADMIN": "Organization Admin",
            "MANAGER": "Manager",
            "MEMBER": "Member",
            "VIEWER": "Viewer",
        }

        for code, name in role_names.items():
            role = db.scalar(
                select(Role).where(
                    Role.code == code,
                    Role.organization_id.is_(None),
                )
            )

            if role is None:
                role = Role(
                    code=code,
                    name=name,
                    organization_id=None,
                    is_system=True,
                )
                db.add(role)
                db.flush()

            role_records[code] = role

        for role_code, permission_codes in ROLE_PERMISSIONS.items():
            role = role_records[role_code]

            for permission_code in permission_codes:
                permission = permission_records[permission_code]

                assignment = db.scalar(
                    select(RolePermission).where(
                        RolePermission.role_id == role.id,
                        RolePermission.permission_id == permission.id,
                    )
                )

                if assignment is None:
                    db.add(
                        RolePermission(
                            role_id=role.id,
                            permission_id=permission.id,
                        )
                    )

        db.commit()

    except Exception:
        db.rollback()
        raise

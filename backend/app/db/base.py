
"""Central ORM metadata imports for Alembic."""

from app.db.session import Base

# Domain models will be imported here as they are implemented.
# This ensures Alembic can discover all registered ORM models.

__all__ = ["Base"]

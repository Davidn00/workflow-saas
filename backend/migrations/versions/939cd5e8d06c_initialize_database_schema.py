"""initialize database schema

Revision ID: 939cd5e8d06c
Revises: 
Create Date: 2026-11-28 11:42:18.319357

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '939cd5e8d06c'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Apply the initial schema."""
    pass


def downgrade() -> None:
    """Revert the initial schema."""
    pass

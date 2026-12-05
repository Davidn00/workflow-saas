"""Persistent user preference models."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class UserPreference(Base):
    """Language and appearance preferences for a user."""

    __tablename__ = "user_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    locale: Mapped[str] = mapped_column(
        String(5),
        nullable=False,
        default="en",
    )

    theme: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="system",
    )

    __table_args__ = (
        CheckConstraint(
            "locale IN ('es', 'en')",
            name="ck_user_preferences_locale",
        ),
        CheckConstraint(
            "theme IN ('light', 'dark', 'system')",
            name="ck_user_preferences_theme",
        ),
    )

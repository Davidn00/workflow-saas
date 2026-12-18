"""Pydantic schemas for user preferences."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class UserPreferenceUpdate(BaseModel):
    """Partial update of user preferences."""

    locale: Literal["es", "en"] | None = None
    theme: Literal["light", "dark", "system"] | None = None


class UserPreferenceResponse(BaseModel):
    """Public user preference representation."""

    model_config = ConfigDict(from_attributes=True)

    locale: Literal["es", "en"]
    theme: Literal["light", "dark", "system"]

    # Indicates whether the user already had a saved preference.
    is_initialized: bool = True

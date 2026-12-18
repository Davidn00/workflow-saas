"""User preference endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.identity.dependencies import CurrentUser
from app.modules.preferences.models import UserPreference
from app.modules.preferences.schemas import (
    UserPreferenceResponse,
    UserPreferenceUpdate,
)

router = APIRouter(prefix="/users/me/preferences", tags=["Preferences"])


@router.get("", response_model=UserPreferenceResponse)
def get_preferences(
    user: CurrentUser,
    db: Session = Depends(get_db),
) -> UserPreferenceResponse:
    """Return saved preferences without overwriting guest choices."""

    preference = db.get(UserPreference, user.id)

    if preference is None:
        return UserPreferenceResponse(
            locale="en",
            theme="system",
            is_initialized=False,
        )

    return UserPreferenceResponse.model_validate(
        {
            "locale": preference.locale,
            "theme": preference.theme,
            "is_initialized": True,
        }
    )


@router.patch("", response_model=UserPreferenceResponse)
def update_preferences(
    data: UserPreferenceUpdate,
    user: CurrentUser,
    db: Session = Depends(get_db),
) -> UserPreference:
    """Update the authenticated user's preferences."""

    preference = db.get(UserPreference, user.id)

    if preference is None:
        preference = UserPreference(
            user_id=user.id,
            locale="en",
            theme="system",
        )
        db.add(preference)

    # Exclude omitted fields so PATCH preserves existing values.
    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        if value is not None:
            setattr(preference, field, value)

    db.commit()
    db.refresh(preference)

    return preference

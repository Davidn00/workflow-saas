"""Authentication and identity HTTP endpoints."""

from datetime import timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.identity.dependencies import CurrentUser
from app.modules.identity.schemas import (
    EmailVerificationRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.modules.identity.service import IdentityService

router = APIRouter(prefix="/auth", tags=["Authentication"])
users_router = APIRouter(prefix="/users", tags=["Users"])
settings = get_settings()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: UserRegister,
    db: Session = Depends(get_db),
) -> UserResponse:
    """Register a new user account."""

    user = IdentityService(db).register(data)

    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    data: UserLogin,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a user and issue a token pair."""

    result = IdentityService(db).authenticate(
        email=str(data.email),
        password=data.password,
    )

    return TokenResponse.model_validate(result)


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
def refresh(
    data: RefreshRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Rotate the refresh token."""

    return TokenResponse.model_validate(IdentityService(db).refresh(data.refresh_token))


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
def logout(
    data: RefreshRequest,
    db: Session = Depends(get_db),
) -> None:
    """Revoke the current authentication session."""

    IdentityService(db).logout(data.refresh_token)


@users_router.get("/me", response_model=UserResponse)
def get_current_user_profile(
    user: CurrentUser,
) -> UserResponse:
    """Return the authenticated user's public profile."""

    return UserResponse.model_validate(user)


@router.post(
    "/verify-email",
    response_model=MessageResponse,
)
def verify_email(
    data: EmailVerificationRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Verify ownership of an email address."""

    service = IdentityService(db)

    try:
        service.consume_one_time_token(
            data.token,
            "email_verification",
        )
        db.commit()

    except Exception:
        db.rollback()
        raise

    return MessageResponse(message="Email verification completed.")


@router.post(
    "/password-reset/request",
    response_model=MessageResponse,
)
def request_password_reset(
    data: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Request a password recovery email.

    The public response is identical whether the account exists or not.
    The notification adapter will deliver the generated token.
    """

    service = IdentityService(db)
    user = service.repository.get_user_by_email(str(data.email))

    if user is not None and user.is_active:
        service.issue_one_time_token(
            user=user,
            purpose="password_reset",
            lifetime=timedelta(minutes=settings.password_reset_token_expire_minutes),
        )

        # Do not expose the token in this HTTP response or logs.
        # Connect the notification outbox/email adapter before production.

    return MessageResponse(
        message=(
            "If the account exists, instructions will be sent to the registered email address."
        )
    )


@router.post(
    "/password-reset/confirm",
    response_model=MessageResponse,
)
def confirm_password_reset(
    data: PasswordResetConfirm,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Set a new password using a valid one-time token."""

    service = IdentityService(db)

    try:
        if len(data.new_password) < settings.password_min_length:
            raise ApplicationError(
                code="validation_error",
                status_code=422,
            )

        service.reset_password(
            raw_token=data.token,
            new_password=data.new_password,
        )

    except Exception:
        db.rollback()
        raise

    return MessageResponse(message="Password updated successfully.")

"""Reusable authentication dependencies."""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.identity.models import AuthSession, User
from app.modules.identity.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DbSession = Annotated[Session, Depends(get_db)]
BearerToken = Annotated[str, Depends(oauth2_scheme)]


def get_current_user(
    token: BearerToken,
    db: DbSession,
) -> User:
    """Resolve the authenticated user from a valid access token."""

    try:
        payload: dict[str, Any] = decode_access_token(token)

        user_id = uuid.UUID(payload["sub"])
        session_id = uuid.UUID(payload["sid"])

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise ApplicationError(
            code="authentication_required",
            status_code=401,
        ) from None

    session = db.scalar(
        select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
        )
    )

    if session is None:
        raise ApplicationError(
            code="authentication_required",
            status_code=401,
        )

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise ApplicationError(
            code="authentication_required",
            status_code=401,
        )

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

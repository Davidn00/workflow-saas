"""Application services for user identity and authentication."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.identity.models import (
    AuthSession,
    OneTimeToken,
    User,
)
from app.modules.identity.repository import IdentityRepository
from app.modules.identity.schemas import UserRegister
from app.modules.identity.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)

settings = get_settings()


class IdentityService:
    """Coordinate authentication use cases."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = IdentityRepository(db)

    def register(self, data: UserRegister) -> User:
        """Create a new user account."""

        if self.repository.get_user_by_email(str(data.email)):
            raise ApplicationError(
                code="resource_conflict",
                status_code=409,
            )

        user = User(
            email=str(data.email).lower().strip(),
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )

        try:
            self.repository.create_user(user)

            # Generate an email verification token.
            # Only its digest is persisted.
            raw_token = generate_opaque_token()

            verification = OneTimeToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                purpose="email_verification",
                expires_at=datetime.now(UTC)
                + timedelta(hours=settings.email_verification_token_expire_hours),
            )

            self.db.add(verification)
            self.db.commit()
            self.db.refresh(user)

            # Email delivery is intentionally delegated to the
            # notification/outbox integration.
            # Never log or return raw verification tokens.

            return user

        except Exception:
            self.db.rollback()
            raise

    def authenticate(
        self,
        email: str,
        password: str,
    ) -> dict[str, object]:
        """Validate credentials and create a new session."""

        user = self.repository.get_user_by_email(email)

        # Use the same public error for unknown users and incorrect
        # passwords to avoid account enumeration.
        if user is None:
            raise ApplicationError(
                code="invalid_credentials",
                status_code=401,
            )

        now = datetime.now(UTC)

        if user.locked_until is not None:
            locked_until = user.locked_until

            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=UTC)

            if locked_until > now:
                raise ApplicationError(
                    code="authentication_rate_limited",
                    status_code=429,
                )

        if not user.is_active:
            raise ApplicationError(
                code="invalid_credentials",
                status_code=401,
            )

        if not verify_password(password, user.hashed_password):
            user.failed_login_attempts += 1

            if user.failed_login_attempts >= settings.auth_max_failed_attempts:
                user.locked_until = now + timedelta(minutes=settings.auth_lockout_minutes)
                user.failed_login_attempts = 0

            self.db.commit()

            raise ApplicationError(
                code="invalid_credentials",
                status_code=401,
            )

        # Reset failed attempts after successful authentication.
        user.failed_login_attempts = 0
        user.locked_until = None

        session_id = uuid.uuid4()
        family_id = uuid.uuid4()
        refresh_token = generate_opaque_token()

        auth_session = AuthSession(
            id=session_id,
            user_id=user.id,
            family_id=family_id,
            refresh_token_hash=hash_token(refresh_token),
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        )

        try:
            self.db.add(auth_session)
            self.db.commit()

            access_token = create_access_token(
                user_id=user.id,
                session_id=session_id,
            )

        except Exception:
            self.db.rollback()
            raise

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }

    def refresh(self, raw_refresh_token: str) -> dict[str, object]:
        """Rotate a refresh token and revoke its previous value."""

        now = datetime.now(UTC)
        token_digest = hash_token(raw_refresh_token)

        session = self.repository.get_session_by_refresh_hash(
            token_digest,
            lock=True,
        )

        if session is None:
            # Do not reveal whether the token existed.
            raise ApplicationError(
                code="authentication_required",
                status_code=401,
            )

        expires_at = session.expires_at

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)

        if session.revoked_at is not None or expires_at <= now:
            raise ApplicationError(
                code="authentication_required",
                status_code=401,
            )

        user = self.repository.get_user_by_id(session.user_id)

        if user is None or not user.is_active:
            session.revoked_at = now
            self.db.commit()

            raise ApplicationError(
                code="authentication_required",
                status_code=401,
            )

        new_refresh_token = generate_opaque_token()

        # The old token is invalidated before the new one is issued.
        session.refresh_token_hash = hash_token(new_refresh_token)
        session.expires_at = now + timedelta(days=settings.refresh_token_expire_days)

        try:
            self.db.commit()

            access_token = create_access_token(
                user_id=user.id,
                session_id=session.id,
            )

        except Exception:
            self.db.rollback()
            raise

        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }

    def logout(self, raw_refresh_token: str) -> None:
        """Revoke the session associated with a refresh token."""

        session = self.repository.get_session_by_refresh_hash(
            hash_token(raw_refresh_token),
            lock=True,
        )

        if session is None:
            return

        if session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)
            self.db.commit()

    def revoke_all_sessions(self, user_id: uuid.UUID) -> None:
        """Revoke all sessions belonging to a user."""

        self.db.execute(
            update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )

        self.db.commit()

    def issue_one_time_token(
        self,
        user: User,
        purpose: str,
        lifetime: timedelta,
    ) -> str:
        """Create a hashed, single-use security token."""

        raw_token = generate_opaque_token()

        token = OneTimeToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            purpose=purpose,
            expires_at=datetime.now(UTC) + lifetime,
        )

        self.db.add(token)
        self.db.commit()

        return raw_token

    def consume_one_time_token(
        self,
        raw_token: str,
        purpose: str,
    ) -> User:
        """Validate and consume a single-use token atomically."""

        now = datetime.now(UTC)

        token = self.db.scalar(
            select(OneTimeToken)
            .where(
                OneTimeToken.token_hash == hash_token(raw_token),
                OneTimeToken.purpose == purpose,
                OneTimeToken.used_at.is_(None),
                OneTimeToken.expires_at > now,
            )
            .with_for_update()
        )

        if token is None:
            raise ApplicationError(
                code="invalid_or_expired_token",
                status_code=400,
            )

        user = self.repository.get_user_by_id(token.user_id)

        if user is None:
            raise ApplicationError(
                code="invalid_or_expired_token",
                status_code=400,
            )

        token.used_at = now

        if purpose == "email_verification":
            user.is_email_verified = True

        self.db.flush()

        return user

    def reset_password(
        self,
        raw_token: str,
        new_password: str,
    ) -> None:
        """Reset a password and invalidate every active session."""

        user = self.consume_one_time_token(
            raw_token,
            "password_reset",
        )

        user.hashed_password = hash_password(new_password)

        # A password reset invalidates all existing refresh sessions.
        self.db.execute(
            update(AuthSession)
            .where(
                AuthSession.user_id == user.id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )

        self.db.commit()

"""Persistence operations for the identity module."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity.models import AuthSession, User


class IdentityRepository:
    """Repository for user accounts and authentication sessions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_by_email(self, email: str) -> User | None:
        """Find a user using a normalized email address."""

        return self.db.scalar(select(User).where(User.email == email.lower().strip()))

    def get_user_by_id(self, user_id: uuid.UUID) -> User | None:
        """Retrieve a user by primary key."""

        return self.db.get(User, user_id)

    def create_user(self, user: User) -> User:
        """Persist a new user account."""

        self.db.add(user)
        self.db.flush()

        return user

    def get_session(
        self,
        session_id: uuid.UUID,
    ) -> AuthSession | None:
        """Retrieve an authentication session."""

        return self.db.get(AuthSession, session_id)

    def get_session_by_refresh_hash(
        self,
        token_hash: str,
        *,
        lock: bool = False,
    ) -> AuthSession | None:
        """Find a refresh session, optionally acquiring a row lock."""

        statement = select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)

        if lock:
            statement = statement.with_for_update()

        return self.db.scalar(statement)

    def add_session(self, session: AuthSession) -> AuthSession:
        """Add a new authentication session."""

        self.db.add(session)
        self.db.flush()

        return session

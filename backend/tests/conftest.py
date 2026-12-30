"""Shared pytest fixtures using the production PostgreSQL dialect."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import engine, get_db
from app.main import app
from app.modules.authorization.seed import seed_authorization


@pytest.fixture(scope="session", autouse=True)
def verify_test_database() -> None:
    """Ensure the test suite uses a migrated PostgreSQL database."""

    if engine.dialect.name != "postgresql":
        pytest.fail("Tests require PostgreSQL. Set DATABASE_URL to the test database.")

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

        # pgvector must be available before testing the AI module.
        vector_extension = connection.scalar(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_extension
                    WHERE extname = 'vector'
                )
                """
            )
        )

        if not vector_extension:
            pytest.fail("The PostgreSQL pgvector extension is not installed.")


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide a rollback-isolated session for each test."""

    connection = engine.connect()
    outer_transaction = connection.begin()

    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        # Initialize built-in permissions inside the isolated transaction.
        seed_authorization(session)

        yield session

    finally:
        try:
            session.close()
        finally:
            # Always runs, even if session.close() raises
            try:
                if outer_transaction.is_active:
                    outer_transaction.rollback()  # Discards all test data
            finally:
                connection.close()  # Returns the connection to the pool


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide an API client using the isolated database session."""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.clear()

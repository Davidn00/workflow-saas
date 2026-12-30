"""Real integration tests for PostgreSQL, pgvector and Redis."""

import uuid
from collections.abc import Iterator

import pytest
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings


@pytest.fixture
def redis_client() -> Iterator[Redis]:
    """Connect to the isolated Redis database reserved for tests."""

    settings = get_settings()

    client = Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3,
    )

    try:
        client.ping()
    except RedisError:
        client.close()
        pytest.fail("Redis is unavailable during integration tests.")

    # Tests must use a dedicated Redis database, not development data.
    client.flushdb()

    yield client

    client.flushdb()
    client.close()


def test_postgresql_connection(db_session: Session) -> None:
    """Verify the actual PostgreSQL connection."""

    result = db_session.execute(text("SELECT current_database()")).scalar_one()

    assert result


def test_pgvector_extension_is_available(db_session: Session) -> None:
    """Verify the vector extension is installed."""

    result = db_session.execute(
        text(
            """
            SELECT extversion
            FROM pg_extension
            WHERE extname = 'vector'
            """
        )
    ).scalar_one_or_none()

    assert result is not None


def test_postgresql_jsonb_support(db_session: Session) -> None:
    """Verify native PostgreSQL JSONB operations."""

    result = db_session.execute(
        text("SELECT '{\"status\": \"ok\"}'::jsonb ->> 'status'")
    ).scalar_one()

    assert result == "ok"


def test_redis_read_write(redis_client: Redis) -> None:
    """Verify that Redis can persist and retrieve values."""

    key = f"workflow-test:{uuid.uuid4()}"

    redis_client.set(key, "integration-ok", ex=30)

    assert redis_client.get(key) == "integration-ok"


def test_redis_expiration(redis_client: Redis) -> None:
    """Verify expiration support."""

    key = f"workflow-expiration:{uuid.uuid4()}"

    redis_client.set(key, "temporary", ex=30)

    assert redis_client.ttl(key) > 0

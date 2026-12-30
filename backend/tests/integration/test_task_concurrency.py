"""Integration tests for optimistic task concurrency."""

import uuid

import pytest
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.orm.exc import StaleDataError

from app.modules.tasks.models import Task


def test_concurrent_updates_reject_stale_version(client, db_session):
    """Two sessions cannot silently overwrite the same task version."""

    from tests.api.test_tasks import create_task, create_workspace

    headers = create_workspace(
        client,
        "task-concurrency@example.com",
    )

    created = create_task(
        client,
        headers,
        title="Concurrent task",
    )

    assert created.status_code == 201

    task_id = created.json()["id"]  # str: para URLs de la API
    task_uuid = uuid.UUID(task_id)  # UUID: para consultas ORM

    # Create two independent ORM sessions on the same test connection.
    TestingSession = sessionmaker(
        bind=db_session.get_bind(),
        class_=Session,
        autoflush=False,
        expire_on_commit=False,  # Keeps the loaded version after commit
        # Commit and rollback only affect this session's savepoint
        join_transaction_mode="create_savepoint",
    )

    first_session = TestingSession()
    second_session = TestingSession()

    try:
        first_task = first_session.get(Task, task_uuid)
        # Release this savepoint before the other session opens one
        first_session.commit()

        second_task = second_session.get(Task, task_uuid)
        second_session.commit()

        assert first_task is not None
        assert second_task is not None
        assert first_task.version == second_task.version

        # First writer commits version N+1
        first_task.title = "Updated by transaction one"
        first_session.commit()

        # Second writer still holds version N
        second_task.title = "Updated by transaction two"

        # SQLAlchemy must reject the stale UPDATE
        with pytest.raises(StaleDataError):
            second_session.commit()

        second_session.rollback()

        # The stale write must not have replaced the first one
        first_session.refresh(first_task)
        assert first_task.title == "Updated by transaction one"

    finally:
        second_session.close()
        first_session.close()

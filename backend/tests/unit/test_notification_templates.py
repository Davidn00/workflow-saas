"""Tests for localized notification templates."""

from app.modules.notifications.service import NotificationService


def test_render_spanish_template(db_session):
    """Spanish users must receive Spanish templates."""

    service = NotificationService(db_session)

    html = service.render_template(
        locale="es",
        template_name="task_assigned",
        context={
            "recipient_name": "Test User",
            "task_title": "Prepare proposal",
            "due_date": "2026-12-20",
            "application_url": "http://localhost:5173",
        },
    )

    assert "Se te ha asignado" in html


def test_render_english_template(db_session):
    """English users must receive English templates."""

    service = NotificationService(db_session)

    html = service.render_template(
        locale="en",
        template_name="task_assigned",
        context={
            "recipient_name": "Test User",
            "task_title": "Prepare proposal",
            "due_date": "2026-12-20",
            "application_url": "http://localhost:5173",
        },
    )

    assert "A new task has been assigned" in html

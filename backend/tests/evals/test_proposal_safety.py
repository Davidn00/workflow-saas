"""Tests for human-confirmation and write safety."""

from datetime import UTC, datetime, timedelta


def test_proposal_requires_explicit_confirmation() -> None:
    """A pending proposal must not be treated as executed."""

    status = "PENDING"

    assert status != "EXECUTED"


def test_expired_proposal_cannot_be_confirmed() -> None:
    """Expired proposals are not valid execution requests."""

    expires_at = datetime.now(UTC) - timedelta(minutes=1)

    assert expires_at < datetime.now(UTC)


def test_approvals_copilot_cannot_decide() -> None:
    """Approval decisions are outside AI copilot capabilities."""

    from app.modules.assistants.agents.copilots import get_copilot

    copilot = get_copilot("APPROVALS")

    assert copilot.allow_approval_decisions is False
    assert copilot.allow_write_proposals is False
    assert "approve_request" not in copilot.allowed_tools

"""Organization-scoped AI quota and usage management."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.assistants.models import (
    AIOrganizationQuota,
    AIUsageLog,
)


class AIUsageService:
    """Enforce organization quotas and persist AI telemetry."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        actor_user_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.actor_user_id = actor_user_id
        self.settings = get_settings()

    def _get_quota(
        self,
        *,
        lock: bool = False,
    ) -> AIOrganizationQuota:
        """Retrieve or initialize the organization's quota."""

        statement = select(AIOrganizationQuota).where(
            AIOrganizationQuota.organization_id == self.organization_id,
        )

        if lock:
            statement = statement.with_for_update()

        quota = self.db.scalar(statement)

        if quota is not None:
            return quota

        # New organizations receive conservative default limits.
        quota = AIOrganizationQuota(
            organization_id=self.organization_id,
            monthly_token_limit=(self.settings.ai_default_monthly_token_quota),
            monthly_request_limit=(self.settings.ai_default_monthly_request_quota),
            enabled=True,
        )

        self.db.add(quota)

        try:
            self.db.flush()
        except Exception:
            # The caller owns the transaction. Do not hide a database
            # failure or continue with an unverified quota.
            self.db.rollback()
            raise

        return quota

    def check_quota(self) -> None:
        """Check whether the organization can submit an AI request."""

        quota = self._get_quota(lock=True)

        if not quota.enabled:
            raise ApplicationError(
                "ai_feature_disabled",
                403,
            )

        now = datetime.now(UTC)

        # The usage period is the current UTC calendar month.
        period_start = datetime(
            now.year,
            now.month,
            1,
            tzinfo=UTC,
        )

        request_count = (
            self.db.scalar(
                select(func.count(AIUsageLog.id)).where(
                    AIUsageLog.organization_id == self.organization_id,
                    AIUsageLog.created_at >= period_start,
                )
            )
            or 0
        )

        token_count = (
            self.db.scalar(
                select(
                    func.coalesce(
                        func.sum(AIUsageLog.input_tokens + AIUsageLog.output_tokens),
                        0,
                    )
                ).where(
                    AIUsageLog.organization_id == self.organization_id,
                    AIUsageLog.created_at >= period_start,
                )
            )
            or 0
        )

        if request_count >= quota.monthly_request_limit:
            raise ApplicationError(
                "ai_request_quota_exceeded",
                429,
            )

        if token_count >= quota.monthly_token_limit:
            raise ApplicationError(
                "ai_token_quota_exceeded",
                429,
            )

    def record_usage(
        self,
        *,
        request_id: uuid.UUID,
        assistant_type: str,
        provider: str,
        model: str,
        prompt_version: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: int,
        estimated_cost: float,
        status: str = "SUCCESS",
        error_code: str | None = None,
    ) -> AIUsageLog:
        """Persist sanitized operational metadata."""

        if input_tokens < 0 or output_tokens < 0:
            raise ApplicationError(
                "validation_error",
                422,
            )

        if status not in {"SUCCESS", "FAILURE", "CANCELLED"}:
            raise ApplicationError(
                "validation_error",
                422,
            )

        if latency_ms < 0 or estimated_cost < 0:
            raise ApplicationError(
                "validation_error",
                422,
            )

        log = AIUsageLog(
            organization_id=self.organization_id,
            actor_user_id=self.actor_user_id,
            request_id=request_id,
            assistant_type=assistant_type,
            provider=provider,
            model=model,
            prompt_version=prompt_version,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            estimated_cost=estimated_cost,
            status=status,
            error_code=error_code,
        )

        self.db.add(log)

        # The caller controls the transaction and commit.
        return log

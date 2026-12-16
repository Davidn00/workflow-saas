"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Annotated, Any, Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

DEFAULT_JWT_SECRET = "development_only_replace_this_secret"


class Settings(BaseSettings):
    """Typed configuration for the WorkFlow SaaS backend."""

    app_name: str = "WorkFlow SaaS"
    app_version: str = "0.1.0"
    environment: Literal["development", "testing", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+psycopg://workflow_user:change_me_local_only@localhost:5430/workflow_saas"
    )
    redis_url: str = "redis://localhost:6379/0"

    # ========================================================
    # Stage 6: Celery and asynchronous processing
    # ========================================================

    # Redis database 0: Celery message broker.
    celery_broker_url: str = "redis://localhost:6379/0"

    # Redis database 1: Celery task result backend.
    celery_result_backend: str = "redis://localhost:6379/1"

    # Maximum execution time for regular background jobs.
    celery_task_soft_time_limit: int = 240

    # Hard execution limit.
    celery_task_time_limit: int = 300

    # Maximum retries for recoverable background failures.
    celery_max_retries: int = 5

    # Delay used by exponential retry policies.
    celery_retry_backoff_max: int = 600

    # General worker concurrency.
    celery_worker_concurrency: int = 4

    # AI jobs are deliberately isolated from normal business work.
    celery_ai_worker_concurrency: int = 1

    # AI task execution limits.
    celery_ai_task_soft_time_limit: int = 600
    celery_ai_task_time_limit: int = 660

    # Maximum number of events processed per outbox batch.
    outbox_batch_size: int = 50

    # Maximum number of delivery attempts before permanent failure.
    outbox_max_attempts: int = 10

    # ========================================================
    # Stage 6: Email configuration
    # ========================================================
    # Dedicated key for encrypted email verification and invitation tokens.
    email_token_encryption_key: str | None = None

    email_enabled: bool = False

    email_provider: Literal["smtp"] = "smtp"

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None

    smtp_use_tls: bool = True

    email_from_address: str | None = None
    email_from_name: str = "WorkFlow SaaS"

    # Frontend URLs used in transactional email templates.
    email_verification_url: str = "http://localhost:5173/verify-email"
    password_reset_url: str = "http://localhost:5173/reset-password"
    invitation_url: str = "http://localhost:5173/invitations/accept"

    # ========================================================
    # Stage 6: Export storage
    # ========================================================

    export_directory: str = "./storage/exports"

    # Temporary download lifetime.
    export_expiration_hours: int = 24

    # Maximum number of rows accepted in a single export.
    export_max_rows: int = 100_000

    # Maximum number of rows retrieved per database batch.
    export_batch_size: int = 1_000

    frontend_url: str = "http://localhost:5173"

    default_locale: Literal["en", "es"] = "en"
    supported_locales: Annotated[list[str], NoDecode] = ["es", "en"]
    default_theme: Literal["light", "dark", "system"] = "system"

    # ========================================================
    # Stage 2: Authentication and security
    # ========================================================
    jwt_secret_key: str = DEFAULT_JWT_SECRET
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    email_verification_token_expire_hours: int = 24
    password_reset_token_expire_minutes: int = 30
    organization_invitation_expire_days: int = 7
    password_min_length: int = 12
    auth_max_failed_attempts: int = 5
    auth_lockout_minutes: int = 15

    @field_validator("supported_locales", mode="before")
    @classmethod
    def split_locales(cls, v: Any) -> Any:
        """Accept comma-separated locales such as ``es,en``."""
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        """Reject short JWT secrets."""
        if len(value) < 32:
            raise ValueError("JWT secret must contain at least 32 characters.")
        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_access_token_expiration(cls, value: int) -> int:
        """Ensure access tokens have a short, positive lifetime."""
        if not 1 <= value <= 60:
            raise ValueError("Access token expiration must be between 1 and 60 minutes.")
        return value

    @model_validator(mode="after")
    def reject_default_secret_outside_development(self) -> "Settings":
        """Never allow the placeholder secret outside local environments."""
        if (
            self.environment in ("staging", "production")
            and self.jwt_secret_key == DEFAULT_JWT_SECRET
        ):
            raise ValueError("Set a unique JWT_SECRET_KEY for staging and production.")
        return self

    @field_validator("celery_task_soft_time_limit")
    @classmethod
    def validate_soft_time_limit(cls, value: int) -> int:
        """Ensure the soft time limit is positive."""
        if value < 1:
            raise ValueError("Soft task time limit must be positive.")
        return value

    @model_validator(mode="after")
    def validate_celery_limits(self) -> "Settings":
        """Ensure hard limits are greater than soft limits."""

        if self.celery_task_time_limit <= self.celery_task_soft_time_limit:
            raise ValueError("CELERY_TASK_TIME_LIMIT must exceed CELERY_TASK_SOFT_TIME_LIMIT.")

        if self.celery_ai_task_time_limit <= self.celery_ai_task_soft_time_limit:
            raise ValueError(
                "CELERY_AI_TASK_TIME_LIMIT must exceed CELERY_AI_TASK_SOFT_TIME_LIMIT."
            )

        if self.celery_worker_concurrency < 1:
            raise ValueError("Worker concurrency must be positive.")

        if self.celery_ai_worker_concurrency < 1:
            raise ValueError("AI worker concurrency must be positive.")

        return self

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Reject development-only secrets in staging and production."""

        if self.environment in {"staging", "production"}:
            if not self.email_token_encryption_key:
                raise ValueError("EMAIL_TOKEN_ENCRYPTION_KEY is required outside development.")
            if "development_only" in self.jwt_secret_key or "replace_with" in self.jwt_secret_key:
                raise ValueError("A production-grade JWT secret must be configured.")

            if self.debug:
                raise ValueError("DEBUG must be disabled outside development.")

        return self

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()

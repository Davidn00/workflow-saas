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

    # ========================================================
    # Stage 8: AI configuration
    # ========================================================

    # The provider is selected on the server.
    # Never allow the frontend to choose a provider or model.
    ai_provider: Literal["ollama", "mock"] = "ollama"

    # Ollama runs locally and exposes an HTTP API.
    ai_ollama_base_url: str = "http://localhost:11434"
    ai_chat_model: str = "qwen2.5:3b"
    ai_embedding_model: str = "nomic-embed-text"

    # Connection and generation timeouts.
    ai_connect_timeout_seconds: int = 5
    ai_read_timeout_seconds: int = 90
    ai_total_timeout_seconds: int = 120

    # Retry only transient provider failures.
    ai_max_retries: int = 2
    ai_retry_base_delay_seconds: float = 0.5
    ai_retry_max_delay_seconds: float = 3.0

    # Protect the application against unexpectedly large prompts.
    ai_max_input_characters: int = 12_000
    ai_max_input_tokens: int = 4_000
    ai_max_output_tokens: int = 1_000
    ai_max_context_chunks: int = 6
    ai_max_conversation_messages: int = 20

    # Organization usage limits.
    ai_default_monthly_token_quota: int = 100_000
    ai_default_monthly_request_quota: int = 500

    # Local inference has no external per-token provider charge.
    # This value can be configured for infrastructure cost estimation.
    ai_local_cost_per_1k_tokens: float = 0.0

    # Conversation retention in days.
    ai_conversation_retention_days: int = 90

    # Agent execution limits.
    ai_agent_max_steps: int = 5
    ai_agent_max_tool_calls: int = 5
    ai_agent_timeout_seconds: int = 60

    # Prompt injection protection.
    ai_max_source_content_characters: int = 4_000

    # ========================================================
    # Stage 8: RAG configuration
    # ========================================================

    # The embedding dimension must match the configured Ollama model.
    ai_embedding_dimensions: int = 768

    # Maximum text size per indexed chunk.
    ai_chunk_size: int = 1200
    ai_chunk_overlap: int = 180

    # Number of candidates retrieved from each search strategy.
    ai_vector_candidates: int = 20
    ai_text_candidates: int = 20

    # Final context size.
    ai_max_retrieval_results: int = 6

    # Minimum relevance score required for a citation.
    ai_min_relevance_score: float = 0.35

    # Conversation and message retention.
    ai_max_conversation_title_length: int = 150

    # Agent and proposal lifecycle.
    ai_action_proposal_expiration_minutes: int = 15

    # Prevent large source documents from being indexed.
    ai_max_indexed_document_characters: int = 100_000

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

    @model_validator(mode="after")
    def validate_ai_configuration(self) -> "Settings":
        """Validate AI limits before the application starts."""

        positive_limits = {
            "AI_CONNECT_TIMEOUT_SECONDS": self.ai_connect_timeout_seconds,
            "AI_READ_TIMEOUT_SECONDS": self.ai_read_timeout_seconds,
            "AI_TOTAL_TIMEOUT_SECONDS": self.ai_total_timeout_seconds,
            "AI_MAX_INPUT_CHARACTERS": self.ai_max_input_characters,
            "AI_MAX_INPUT_TOKENS": self.ai_max_input_tokens,
            "AI_MAX_OUTPUT_TOKENS": self.ai_max_output_tokens,
            "AI_DEFAULT_MONTHLY_TOKEN_QUOTA": (self.ai_default_monthly_token_quota),
            "AI_DEFAULT_MONTHLY_REQUEST_QUOTA": (self.ai_default_monthly_request_quota),
            "AI_AGENT_MAX_STEPS": self.ai_agent_max_steps,
            "AI_AGENT_MAX_TOOL_CALLS": self.ai_agent_max_tool_calls,
        }

        for name, value in positive_limits.items():
            if value < 1:
                raise ValueError(f"{name} must be greater than zero.")

        if self.ai_max_retries < 0 or self.ai_max_retries > 5:
            raise ValueError("AI_MAX_RETRIES must be between 0 and 5.")

        if self.ai_max_input_tokens > 32_000:
            raise ValueError("AI_MAX_INPUT_TOKENS cannot exceed 32000.")

        if self.ai_max_output_tokens > 8_000:
            raise ValueError("AI_MAX_OUTPUT_TOKENS cannot exceed 8000.")

        if self.ai_local_cost_per_1k_tokens < 0:
            raise ValueError("AI_LOCAL_COST_PER_1K_TOKENS cannot be negative.")

        if self.ai_provider == "ollama":
            if not self.ai_ollama_base_url.startswith(("http://", "https://")):
                raise ValueError("AI_OLLAMA_BASE_URL must be a valid HTTP URL.")

        return self

    @model_validator(mode="after")
    def validate_rag_configuration(self) -> "Settings":
        """Validate vector search and document indexing limits."""

        if self.ai_embedding_dimensions != 768:
            raise ValueError("The configured nomic-embed-text model requires 768 dimensions.")

        if self.ai_chunk_size <= self.ai_chunk_overlap:
            raise ValueError("AI_CHUNK_SIZE must exceed AI_CHUNK_OVERLAP.")

        if self.ai_chunk_overlap < 0:
            raise ValueError("AI_CHUNK_OVERLAP cannot be negative.")

        if not 0 <= self.ai_min_relevance_score <= 1:
            raise ValueError("AI_MIN_RELEVANCE_SCORE must be between 0 and 1.")

        if self.ai_max_retrieval_results < 1:
            raise ValueError("AI_MAX_RETRIEVAL_RESULTS must be positive.")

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

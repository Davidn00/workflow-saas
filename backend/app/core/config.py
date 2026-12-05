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

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Reject development-only secrets in staging and production."""

        if self.environment in {"staging", "production"}:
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

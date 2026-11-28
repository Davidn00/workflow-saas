
"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal, Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for the WorkFlow SaaS backend."""

    app_name: str = "WorkFlow SaaS"
    app_version: str = "0.1.0"
    environment: Literal["development", "testing", "staging", "production"] = (
        "development"
    )
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+psycopg://workflow_user:"
        "change_me_local_only@localhost:5430/workflow_saas"
    )
    redis_url: str = "redis://localhost:6379/0"

    frontend_url: str = "http://localhost:5173"

    default_locale: Literal["en", "es"] = "en"
    #supported_locales: list[str] = Field(default_factory=lambda: ["en", "es"])
    supported_locales: Annotated[list[str], NoDecode] = ["es", "en"]
    default_theme: Literal["light", "dark", "system"] = "system"

    @field_validator("supported_locales", mode="before")
    @classmethod
    def split_locales(cls, v):
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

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

from functools import lru_cache
from typing import List

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    cors_origins: List[str] = ["http://localhost:3000"]

    database_url: str = "sqlite:///./data/dev.db"

    # -----------------------------------------------------------------------
    # Microsoft Graph / Outlook
    # Accepted without the APP_ prefix so they can be set directly as
    # MICROSOFT_TENANT_ID etc., which is the industry convention.
    # -----------------------------------------------------------------------
    microsoft_tenant_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MICROSOFT_TENANT_ID", "APP_MICROSOFT_TENANT_ID"),
    )
    microsoft_client_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MICROSOFT_CLIENT_ID", "APP_MICROSOFT_CLIENT_ID"),
    )
    microsoft_client_secret: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MICROSOFT_CLIENT_SECRET", "APP_MICROSOFT_CLIENT_SECRET"),
    )
    microsoft_sender_email: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MICROSOFT_SENDER_EMAIL", "APP_MICROSOFT_SENDER_EMAIL"),
    )
    microsoft_authority_url: str = Field(
        default="https://login.microsoftonline.com",
        validation_alias=AliasChoices("MICROSOFT_AUTHORITY_URL", "APP_MICROSOFT_AUTHORITY_URL"),
    )
    microsoft_graph_base_url: str = Field(
        default="https://graph.microsoft.com/v1.0",
        validation_alias=AliasChoices("MICROSOFT_GRAPH_BASE_URL", "APP_MICROSOFT_GRAPH_BASE_URL"),
    )

    @property
    def app_env(self) -> str:
        return self.env

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors(cls, v: object) -> object:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("log_level", mode="before")
    @classmethod
    def upper_log_level(cls, v: str) -> str:
        return v.upper()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

"""Environment-based configuration. Every setting is read from the environment or `.env`."""

from enum import StrEnum
from functools import lru_cache
from typing import Annotated, Literal, Self

from pydantic import (
    AliasChoices,
    Field,
    PostgresDsn,
    RedisDsn,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
        hide_input_in_errors=True,  # never echo a bad secret into a startup traceback
    )

    app_name: str = "KobIQ API"
    # No default: a deployment that forgets it must not start with local-only allowances.
    environment: Environment = Environment.LOCAL
    debug: bool = False
    log_level: str = "INFO"
    docs_enabled: bool = True

    database_url: SecretStr
    database_pool_size: int = Field(default=5, ge=1, le=50)
    database_max_overflow: int = Field(default=5, ge=0, le=50)
    database_pool_timeout_seconds: float = Field(default=10, gt=0)

    redis_url: SecretStr

    jwt_secret: SecretStr
    access_token_ttl_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_ttl_days: int = Field(default=30, ge=1, le=90)

    email_backend: Literal["console", "smtp"] = "console"
    email_from: str = "KobIQ <no-reply@kobiq.local>"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    # Web app that receives verification and reset links.
    frontend_base_url: str = "http://localhost:3000"

    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    health_check_timeout_seconds: float = Field(default=2, gt=0, le=30)

    firebase_project_id: str | None = Field(default=None)
    firebase_credentials_file: str | None = Field(
        default=None,
        validation_alias=AliasChoices("FIREBASE_CREDENTIALS_FILE", "FIREBASE_CREDENTIALS_PATH"),
    )

    novac_public_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("NOVAC_PUBLIC_KEY", "NOVAC_TEST_KEY"),
    )
    novac_secret_key: SecretStr | None = None
    novac_receiving_enabled: bool = False
    novac_base_url: str = "https://api.novacpayment.com"
    novac_environment: Literal["test", "live"] = "test"
    novac_webhook_allowed_ips: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["18.233.137.110"]
    )
    novac_timeout_seconds: float = Field(default=20, gt=0, le=120)

    mono_enabled: bool = False
    mono_public_key: SecretStr | None = None
    mono_secret_key: SecretStr | None = None
    mono_webhook_secret: SecretStr | None = None
    mono_base_url: str = "https://api.withmono.com"
    mono_environment: Literal["test", "live"] = "test"
    mono_timeout_seconds: float = Field(default=30, gt=0, le=120)

    groq_api_key: SecretStr | None = None
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-20b"
    groq_timeout_seconds: float = Field(default=30, gt=0, le=120)

    hf_token: SecretStr | None = None
    hf_model_embedding: str | None = None
    hf_model_classification: str | None = None
    hf_model_ranking: str | None = None
    hf_base_url: str = "https://router.huggingface.co"
    hf_timeout_seconds: float = Field(default=30, gt=0, le=120)

    encryption_key: SecretStr | None = None

    forwarded_allow_ips: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["127.0.0.1"]
    )

    @field_validator("forwarded_allow_ips", mode="before")
    @classmethod
    def split_forwarded_ips(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip().rstrip("/") for item in value.split(",") if item.strip()]
        return value

    @field_validator("novac_webhook_allowed_ips", mode="before")
    @classmethod
    def split_novac_ips(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("database_url")
    @classmethod
    def require_asyncpg(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value()
        if url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url.removeprefix("postgresql://")
            value = SecretStr(url)
        if not url.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must start with postgresql+asyncpg://")
        PostgresDsn(url)
        return value

    @field_validator("redis_url")
    @classmethod
    def valid_redis(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value().strip()
        if url.lower().startswith("redis-cli"):
            marker = "redis://"
            position = url.lower().find(marker)
            if position >= 0:
                url = url[position:].strip().strip("\"'")
                value = SecretStr(url)
        RedisDsn(url)
        return value

    @field_validator("jwt_secret")
    @classmethod
    def strong_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return value

    @field_validator("log_level")
    @classmethod
    def valid_log_level(cls, value: str) -> str:
        value = value.upper()
        if value not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR or CRITICAL")
        return value

    @model_validator(mode="after")
    def guard_unsafe_settings(self) -> Self:
        if "*" in self.cors_allowed_origins:
            raise ValueError("CORS_ALLOWED_ORIGINS must list explicit origins, not '*'")
        if self.email_backend == "smtp" and not self.smtp_host:
            raise ValueError("SMTP_HOST is required when EMAIL_BACKEND=smtp")
        if self.environment in {Environment.STAGING, Environment.PRODUCTION}:
            if "change-me" in self.jwt_secret.get_secret_value():
                raise ValueError("JWT_SECRET still holds the example value")
            if self.email_backend == "console":
                raise ValueError("EMAIL_BACKEND=console prints secret links; use smtp")
            if not self.frontend_base_url.startswith("https://"):
                raise ValueError("FRONTEND_BASE_URL must use https")
            if self.debug:
                raise ValueError("DEBUG must be false in staging and production")
            if any(not o.startswith("https://") for o in self.cors_allowed_origins):
                raise ValueError("CORS origins must use https in staging and production")
        if self.environment is Environment.PRODUCTION and self.docs_enabled:
            raise ValueError("DOCS_ENABLED must be false in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

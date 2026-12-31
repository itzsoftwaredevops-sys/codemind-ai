"""Environment-driven configuration for CODEMIND AI API."""

from __future__ import annotations

import os
from collections.abc import Mapping
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class PlatformSettings(BaseSettings):
    """Validated, environment-driven platform settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = Field(default="development", alias="APP_ENV")
    app_name: str = Field(default="codemind-ai", alias="APP_NAME")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    app_log_format: str = Field(default="text", alias="APP_LOG_FORMAT")
    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")

    jwt_secret_key: str = Field(
        default="change-me-generate-at-least-32-random-bytes",
        alias="JWT_SECRET_KEY",
    )
    app_encryption_key: str = Field(
        default="change-me-fernet-or-32-byte-base64-key",
        alias="APP_ENCRYPTION_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS")
    cookie_secure: bool = Field(default=False, alias="COOKIE_SECURE")
    cookie_domain: str = Field(default="", alias="COOKIE_DOMAIN")
    cookie_samesite: str = Field(default="lax", alias="COOKIE_SAMESITE")
    dev_expose_auth_tokens: bool = Field(default=False, alias="DEV_EXPOSE_AUTH_TOKENS")
    invite_only_registration: bool = Field(default=False, alias="INVITE_ONLY_REGISTRATION")
    beta_invite_codes: str = Field(default="", alias="BETA_INVITE_CODES")
    beta_allowed_emails: str = Field(default="", alias="BETA_ALLOWED_EMAILS")
    skip_migrations_on_boot: bool = Field(default=False, alias="SKIP_MIGRATIONS_ON_BOOT")

    database_url: str = Field(
        default="sqlite:///./storage/codemind_dev.db",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    storage_backend: str = Field(default="local", alias="STORAGE_BACKEND")
    storage_root: str = Field(default="./storage", alias="STORAGE_ROOT")
    gcs_bucket_name: str = Field(default="", alias="GCS_BUCKET_NAME")
    max_upload_size_mb: int = Field(default=100, alias="MAX_UPLOAD_SIZE_MB")
    max_extracted_size_mb: int = Field(default=500, alias="MAX_EXTRACTED_SIZE_MB")
    max_archive_files: int = Field(default=25_000, alias="MAX_ARCHIVE_FILES")
    job_dispatch_mode: str = Field(default="auto", alias="JOB_DISPATCH_MODE")
    ai_allow_external_egress_default: bool = Field(
        default=False,
        alias="AI_ALLOW_EXTERNAL_EGRESS_DEFAULT",
    )
    default_ai_provider: str = Field(default="GEMINI", alias="DEFAULT_AI_PROVIDER")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    auth_rate_limit_enabled: bool = Field(default=True, alias="AUTH_RATE_LIMIT_ENABLED")
    auth_rate_limit_window_seconds: int = Field(
        default=60, alias="AUTH_RATE_LIMIT_WINDOW_SECONDS"
    )
    auth_login_max_attempts: int = Field(default=20, alias="AUTH_LOGIN_MAX_ATTEMPTS")
    auth_register_max_attempts: int = Field(default=10, alias="AUTH_REGISTER_MAX_ATTEMPTS")
    auth_reset_max_attempts: int = Field(default=5, alias="AUTH_RESET_MAX_ATTEMPTS")

    email_transport: str = Field(default="disabled", alias="EMAIL_TRANSPORT")
    email_from_address: str = Field(
        default="no-reply@codemind.local", alias="EMAIL_FROM_ADDRESS"
    )
    email_from_name: str = Field(default="CODEMIND AI", alias="EMAIL_FROM_NAME")
    email_public_app_url: str = Field(
        default="http://localhost:3000", alias="EMAIL_PUBLIC_APP_URL"
    )
    email_capture_dir: str = Field(default="", alias="EMAIL_CAPTURE_DIR")
    smtp_host: str = Field(default="", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    smtp_use_tls: bool = Field(default=True, alias="SMTP_USE_TLS")
    smtp_use_ssl: bool = Field(default=False, alias="SMTP_USE_SSL")
    smtp_timeout_seconds: float = Field(default=10.0, alias="SMTP_TIMEOUT_SECONDS")
    smtp_max_retries: int = Field(default=2, alias="SMTP_MAX_RETRIES")

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def can_expose_dev_tokens(self) -> bool:
        """Only allow dev auth token previews outside production when explicitly enabled."""
        return self.dev_expose_auth_tokens and self.app_env.lower() in {"development", "test"}

    @property
    def normalized_cookie_domain(self) -> str | None:
        """Return optional cookie Domain attribute or None for host-only cookies."""
        cleaned = self.cookie_domain.strip()
        return cleaned or None

    @property
    def normalized_cookie_samesite(self) -> Literal["lax", "strict", "none"]:
        """Normalize COOKIE_SAMESITE to a FastAPI-compatible value."""
        value = self.cookie_samesite.strip().lower()
        if value == "strict":
            return "strict"
        if value == "none":
            return "none"
        return "lax"

    @property
    def beta_invite_code_list(self) -> list[str]:
        """Parse comma-separated Private Beta invite codes."""
        return [code.strip() for code in self.beta_invite_codes.split(",") if code.strip()]

    @property
    def beta_allowed_email_set(self) -> set[str]:
        """Parse comma-separated pre-approved Private Beta email addresses."""
        return {
            email.strip().lower()
            for email in self.beta_allowed_emails.split(",")
            if email.strip()
        }

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> PlatformSettings:
        """Build settings from a mapping or process environment without hardcoding secrets."""
        source = os.environ if env is None else env
        init_kwargs: dict[str, object] = {}
        mapping_keys = {
            "APP_ENV": "APP_ENV",
            "APP_NAME": "APP_NAME",
            "APP_DEBUG": "APP_DEBUG",
            "LOG_LEVEL": "LOG_LEVEL",
            "APP_LOG_FORMAT": "APP_LOG_FORMAT",
            "API_HOST": "API_HOST",
            "API_PORT": "API_PORT",
            "CORS_ORIGINS": "CORS_ORIGINS",
            "JWT_SECRET_KEY": "JWT_SECRET_KEY",
            "APP_ENCRYPTION_KEY": "APP_ENCRYPTION_KEY",
            "JWT_ALGORITHM": "JWT_ALGORITHM",
            "ACCESS_TOKEN_EXPIRE_MINUTES": "ACCESS_TOKEN_EXPIRE_MINUTES",
            "REFRESH_TOKEN_EXPIRE_DAYS": "REFRESH_TOKEN_EXPIRE_DAYS",
            "COOKIE_SECURE": "COOKIE_SECURE",
            "COOKIE_DOMAIN": "COOKIE_DOMAIN",
            "COOKIE_SAMESITE": "COOKIE_SAMESITE",
            "DEV_EXPOSE_AUTH_TOKENS": "DEV_EXPOSE_AUTH_TOKENS",
            "INVITE_ONLY_REGISTRATION": "INVITE_ONLY_REGISTRATION",
            "BETA_INVITE_CODES": "BETA_INVITE_CODES",
            "BETA_ALLOWED_EMAILS": "BETA_ALLOWED_EMAILS",
            "SKIP_MIGRATIONS_ON_BOOT": "SKIP_MIGRATIONS_ON_BOOT",
            "DATABASE_URL": "DATABASE_URL",
            "REDIS_URL": "REDIS_URL",
            "STORAGE_BACKEND": "STORAGE_BACKEND",
            "STORAGE_ROOT": "STORAGE_ROOT",
            "GCS_BUCKET_NAME": "GCS_BUCKET_NAME",
            "MAX_UPLOAD_SIZE_MB": "MAX_UPLOAD_SIZE_MB",
            "MAX_EXTRACTED_SIZE_MB": "MAX_EXTRACTED_SIZE_MB",
            "MAX_ARCHIVE_FILES": "MAX_ARCHIVE_FILES",
            "JOB_DISPATCH_MODE": "JOB_DISPATCH_MODE",
            "AI_ALLOW_EXTERNAL_EGRESS_DEFAULT": "AI_ALLOW_EXTERNAL_EGRESS_DEFAULT",
            "DEFAULT_AI_PROVIDER": "DEFAULT_AI_PROVIDER",
            "GEMINI_API_KEY": "GEMINI_API_KEY",
            "ANTHROPIC_API_KEY": "ANTHROPIC_API_KEY",
            "OPENAI_API_KEY": "OPENAI_API_KEY",
            "AUTH_RATE_LIMIT_ENABLED": "AUTH_RATE_LIMIT_ENABLED",
            "AUTH_RATE_LIMIT_WINDOW_SECONDS": "AUTH_RATE_LIMIT_WINDOW_SECONDS",
            "AUTH_LOGIN_MAX_ATTEMPTS": "AUTH_LOGIN_MAX_ATTEMPTS",
            "AUTH_REGISTER_MAX_ATTEMPTS": "AUTH_REGISTER_MAX_ATTEMPTS",
            "AUTH_RESET_MAX_ATTEMPTS": "AUTH_RESET_MAX_ATTEMPTS",
            "EMAIL_TRANSPORT": "EMAIL_TRANSPORT",
            "EMAIL_FROM_ADDRESS": "EMAIL_FROM_ADDRESS",
            "EMAIL_FROM_NAME": "EMAIL_FROM_NAME",
            "EMAIL_PUBLIC_APP_URL": "EMAIL_PUBLIC_APP_URL",
            "EMAIL_CAPTURE_DIR": "EMAIL_CAPTURE_DIR",
            "SMTP_HOST": "SMTP_HOST",
            "SMTP_PORT": "SMTP_PORT",
            "SMTP_USERNAME": "SMTP_USERNAME",
            "SMTP_PASSWORD": "SMTP_PASSWORD",
            "SMTP_USE_TLS": "SMTP_USE_TLS",
            "SMTP_USE_SSL": "SMTP_USE_SSL",
            "SMTP_TIMEOUT_SECONDS": "SMTP_TIMEOUT_SECONDS",
            "SMTP_MAX_RETRIES": "SMTP_MAX_RETRIES",
        }
        for env_key, field_alias in mapping_keys.items():
            if env_key in source:
                init_kwargs[field_alias] = source[env_key]
        if env is not None:
            return cls.model_validate(init_kwargs)
        return cls()


@lru_cache(maxsize=1)
def get_settings() -> PlatformSettings:
    """Return cached process settings."""
    return PlatformSettings()

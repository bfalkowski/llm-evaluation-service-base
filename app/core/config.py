from __future__ import annotations

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_ENVIRONMENT = "local"
DEMO_AUTH_SECRET = "local-demo-secret"
MIN_AUTH_SECRET_LENGTH = 32


class UnsafeSettingsError(RuntimeError):
    """The settings would run a shared environment on demo defaults."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    service_name: str = "llm-evaluation-service"
    process_role: Literal["combined", "api", "worker"] = "combined"
    environment: str = LOCAL_ENVIRONMENT
    log_level: str = "INFO"
    cors_allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    otel_enabled: bool = True
    otel_exporter: Literal["console", "otlp", "none"] = "console"
    otel_otlp_endpoint: str | None = None
    worker_poll_seconds: float = 0.05
    worker_stale_job_seconds: float = 300.0
    evaluator_timeout_seconds: float = 5.0
    storage_backend: str = "postgres"
    database_url: str = "postgresql+asyncpg://app:app@localhost:5432/llm_evaluations"
    auto_create_schema: bool = True
    rate_limit_enabled: bool = True
    rate_limit_submit_per_minute: int = 30
    rate_limit_read_per_minute: int = 120
    rate_limit_list_per_minute: int = 60
    auth_enabled: bool = False
    auth_issuer: str = "llm-evaluation-service"
    auth_audience: str = "llm-evaluation-service"
    auth_demo_secret: str = DEMO_AUTH_SECRET


def check_api_settings(settings: Settings) -> None:
    """Refuse to serve the API on demo auth defaults outside a local environment.

    The defaults let the service start on a laptop with no setup. The default
    signing secret is public, so outside a local environment anyone could sign
    a valid token for any tenant with it.
    """
    if settings.environment == LOCAL_ENVIRONMENT:
        return
    if not settings.auth_enabled:
        raise UnsafeSettingsError(
            f"APP_AUTH_ENABLED=false is only allowed when APP_ENVIRONMENT={LOCAL_ENVIRONMENT}. "
            "Without auth the API trusts the tenant id in the request."
        )
    if settings.auth_demo_secret == DEMO_AUTH_SECRET:
        raise UnsafeSettingsError(
            "APP_AUTH_DEMO_SECRET is not set, so the public demo value would sign tokens. "
            f"Set it to a random value of {MIN_AUTH_SECRET_LENGTH} characters or more."
        )
    if len(settings.auth_demo_secret) < MIN_AUTH_SECRET_LENGTH:
        raise UnsafeSettingsError(
            f"APP_AUTH_DEMO_SECRET must have {MIN_AUTH_SECRET_LENGTH} characters or more "
            f"when APP_ENVIRONMENT is not {LOCAL_ENVIRONMENT}."
        )


def get_settings() -> Settings:
    return Settings()

from __future__ import annotations

import pytest
from pytest import MonkeyPatch

from app.core.config import Settings, UnsafeSettingsError, check_api_settings

LONG_SECRET = "0123456789abcdef0123456789abcdef"


def test_local_environment_allows_demo_defaults() -> None:
    check_api_settings(Settings(environment="local"))
    check_api_settings(Settings(environment="local", auth_enabled=True))


def test_shared_environment_allows_auth_with_long_secret() -> None:
    check_api_settings(Settings(environment="dev", auth_enabled=True, auth_demo_secret=LONG_SECRET))


def test_shared_environment_refuses_auth_off() -> None:
    with pytest.raises(UnsafeSettingsError, match="APP_AUTH_ENABLED=false"):
        check_api_settings(
            Settings(environment="dev", auth_enabled=False, auth_demo_secret=LONG_SECRET)
        )


def test_shared_environment_refuses_public_demo_secret() -> None:
    with pytest.raises(UnsafeSettingsError, match="APP_AUTH_DEMO_SECRET is not set"):
        check_api_settings(Settings(environment="dev", auth_enabled=True))


def test_shared_environment_refuses_short_secret() -> None:
    with pytest.raises(UnsafeSettingsError, match="32 characters"):
        check_api_settings(
            Settings(environment="dev", auth_enabled=True, auth_demo_secret="short-secret")
        )


def test_app_does_not_start_on_demo_secret_in_shared_environment(
    monkeypatch: MonkeyPatch,
) -> None:
    from app.main import create_app

    monkeypatch.setenv("APP_ENVIRONMENT", "production")
    monkeypatch.setenv("APP_AUTH_ENABLED", "true")
    monkeypatch.delenv("APP_AUTH_DEMO_SECRET", raising=False)

    with pytest.raises(UnsafeSettingsError):
        create_app()


def test_app_starts_with_long_secret_in_shared_environment(monkeypatch: MonkeyPatch) -> None:
    from app.main import create_app

    monkeypatch.setenv("APP_ENVIRONMENT", "production")
    monkeypatch.setenv("APP_AUTH_ENABLED", "true")
    monkeypatch.setenv("APP_AUTH_DEMO_SECRET", LONG_SECRET)

    assert create_app().title == "LLM Evaluation Service"

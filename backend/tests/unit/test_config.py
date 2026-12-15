import pytest
from pydantic import ValidationError

from app.core.config import Environment, Settings
from tests.conftest import (
    TEST_DATABASE_URL,
    TEST_JWT_SECRET,
    TEST_REDIS_URL,
    make_settings,
)


def test_local_environment_is_the_default() -> None:
    settings = Settings(
        _env_file=None,
        database_url=TEST_DATABASE_URL,
        redis_url=TEST_REDIS_URL,
        jwt_secret=TEST_JWT_SECRET,
    )
    assert settings.environment is Environment.LOCAL


def test_cors_origins_are_split_and_normalised() -> None:
    settings = make_settings(cors_allowed_origins="http://localhost:3000/, https://kobiq.app")
    assert settings.cors_allowed_origins == ["http://localhost:3000", "https://kobiq.app"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"cors_allowed_origins": "*"},
        {"database_url": "mysql://u:p@localhost/db"},
        {"redis_url": "http://localhost"},
        {"log_level": "LOUD"},
        {"environment": Environment.PRODUCTION, "docs_enabled": True},
        {"environment": Environment.STAGING, "debug": True},
        {"environment": Environment.STAGING, "cors_allowed_origins": "http://kobiq.app"},
    ],
)
def test_unsafe_or_invalid_settings_are_rejected(overrides: dict[str, object]) -> None:
    deployable: dict[str, object] = {
        "email_backend": "smtp",
        "smtp_host": "smtp.example.com",
        "frontend_base_url": "https://kobiq.app",
    }
    with pytest.raises(ValidationError):
        make_settings(**{**deployable, **overrides})


def test_legacy_provider_environment_names_are_accepted() -> None:
    settings = Settings(
        _env_file=None,
        environment=Environment.TEST,
        database_url=TEST_DATABASE_URL,
        redis_url=TEST_REDIS_URL,
        jwt_secret=TEST_JWT_SECRET,
        NOVAC_TEST_KEY="nc_testpk_abcdefghijklmnop",
        NOVAC_SECRET_KEY="nc_testsk_abcdefghijklmnop",
        FIREBASE_PROJECT_ID="kobiq-test",
        FIREBASE_CREDENTIALS_PATH="firebase-service-account.json",
    )
    assert settings.novac_public_key is not None
    assert settings.novac_public_key.get_secret_value().startswith("nc_testpk_")
    assert settings.firebase_credentials_file == "firebase-service-account.json"


def test_secrets_are_not_exposed_by_repr_or_errors() -> None:
    settings = make_settings(database_url="postgresql+asyncpg://u:hunter2@localhost/db")
    assert "hunter2" not in repr(settings)

    with pytest.raises(ValidationError) as error:
        make_settings(database_url="mysql://u:hunter2@localhost/db")
    assert "hunter2" not in str(error.value)


@pytest.mark.parametrize(
    "overrides",
    [
        {"jwt_secret": "too-short"},
        {"jwt_secret": "change-me-local-development-only-secret"},
        {"email_backend": "console"},
        {"email_backend": "smtp"},
        {"frontend_base_url": "http://kobiq.app"},
    ],
)
def test_deployed_environments_need_real_secrets_and_email(overrides: dict[str, object]) -> None:
    safe: dict[str, object] = {
        "environment": Environment.STAGING,
        "email_backend": "smtp",
        "smtp_host": "smtp.example.com",
        "frontend_base_url": "https://kobiq.app",
    }
    if overrides == {"email_backend": "smtp"}:
        del safe["smtp_host"]
    make_settings(**{**safe, "smtp_host": "smtp.example.com"})  # the baseline is valid
    with pytest.raises(ValidationError):
        make_settings(**{**safe, **overrides})

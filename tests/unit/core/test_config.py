import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_require_demo_token_without_exposing_a_default(monkeypatch) -> None:
    monkeypatch.delenv("DEMO_API_TOKEN", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_accept_demo_token_as_a_secret() -> None:
    token = "synthetic-test-token-for-phase-one-1234"
    settings = Settings(_env_file=None, demo_api_token=token)
    assert settings.demo_api_token.get_secret_value() == token
    assert token not in repr(settings)


def test_settings_bind_demo_token_to_the_seeded_synthetic_session_by_default() -> None:
    settings = Settings(
        _env_file=None,
        demo_api_token="synthetic-test-token-for-phase-one-1234",
    )
    assert str(settings.demo_session_id) == "50000000-0000-4000-8000-000000000001"


def test_settings_reject_non_contract_embedding_dimensions() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            demo_api_token="synthetic-test-token-for-phase-one-1234",
            embedding_dimensions=768,
        )

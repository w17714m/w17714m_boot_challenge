from unittest.mock import MagicMock, patch

from app.api.deps import get_current_user
from app.core.errors import AppError, ErrorCode
from fastapi.security import HTTPAuthorizationCredentials


@patch("app.api.deps.get_settings")
def test_get_current_user_anonymous_when_auth_disabled(
    mock_get_settings: MagicMock,
) -> None:
    mock_get_settings.return_value.auth_enabled = False
    assert get_current_user(None) == "anonymous"


@patch("app.api.deps.decode_token", return_value={"sub": "admin"})
@patch("app.api.deps.get_settings")
def test_get_current_user_accepts_bearer_when_auth_enabled(
    mock_get_settings: MagicMock,
    _mock_decode: MagicMock,
) -> None:
    mock_get_settings.return_value.auth_enabled = True
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="any-token",
    )
    assert get_current_user(credentials) == "admin"


@patch("app.api.deps.get_settings")
def test_get_current_user_rejects_missing_token_when_auth_enabled(
    mock_get_settings: MagicMock,
) -> None:
    mock_get_settings.return_value.auth_enabled = True
    try:
        get_current_user(None)
        raise AssertionError("expected AppError")
    except AppError as exc:
        assert exc.code == ErrorCode.UNAUTHORIZED

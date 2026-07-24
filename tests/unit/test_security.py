from unittest.mock import MagicMock, patch

import jwt
from app.core.errors import AppError, ErrorCode
from app.core.security import create_access_token, decode_token


@patch("app.core.security.jwt.encode", return_value="signed.jwt.token")
@patch("app.core.security.get_settings")
def test_create_access_token(
    mock_get_settings: MagicMock,
    mock_encode: MagicMock,
) -> None:
    mock_get_settings.return_value.jwt_expire_minutes = 60
    mock_get_settings.return_value.jwt_secret = "secret"
    mock_get_settings.return_value.jwt_algorithm = "HS256"

    token, expires_in = create_access_token("admin")

    assert token == "signed.jwt.token"
    assert expires_in == 3600
    mock_encode.assert_called_once()
    payload = mock_encode.call_args.args[0]
    assert payload["sub"] == "admin"


@patch("app.core.security.jwt.decode", return_value={"sub": "admin"})
@patch("app.core.security.get_settings")
def test_decode_token(
    mock_get_settings: MagicMock,
    mock_decode: MagicMock,
) -> None:
    mock_get_settings.return_value.jwt_secret = "secret"
    mock_get_settings.return_value.jwt_algorithm = "HS256"

    payload = decode_token("any-token")

    assert payload["sub"] == "admin"
    mock_decode.assert_called_once_with(
        "any-token",
        "secret",
        algorithms=["HS256"],
    )


@patch("app.core.security.jwt.decode", side_effect=jwt.InvalidTokenError())
@patch("app.core.security.get_settings")
def test_invalid_token_raises(
    mock_get_settings: MagicMock,
    _mock_decode: MagicMock,
) -> None:
    mock_get_settings.return_value.jwt_secret = "secret"
    mock_get_settings.return_value.jwt_algorithm = "HS256"

    try:
        decode_token("not-a-token")
        raise AssertionError("expected AppError")
    except AppError as exc:
        assert exc.code == ErrorCode.UNAUTHORIZED
        assert exc.status_code == 401

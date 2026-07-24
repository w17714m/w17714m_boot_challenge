from unittest.mock import MagicMock, patch

import pytest
from app.core.errors import AppError, ErrorCode
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


@patch("app.api.v1.endpoints.websocket.get_settings")
def test_ws_rejects_when_auth_enabled_and_no_token(
    mock_get_settings: MagicMock,
    client: TestClient,
) -> None:
    mock_get_settings.return_value.auth_enabled = True
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/sessions/session-1"):
            pass
    assert exc_info.value.code == 4401


@patch(
    "app.api.v1.endpoints.websocket.decode_token",
    side_effect=AppError(
        ErrorCode.UNAUTHORIZED,
        message="No autorizado",
        status_code=401,
    ),
)
@patch("app.api.v1.endpoints.websocket.get_settings")
def test_ws_rejects_invalid_token(
    mock_get_settings: MagicMock,
    _mock_decode: MagicMock,
    client: TestClient,
) -> None:
    mock_get_settings.return_value.auth_enabled = True
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/sessions/session-1?token=bad-token"):
            pass
    assert exc_info.value.code == 4401


@patch(
    "app.api.v1.endpoints.websocket.decode_token",
    return_value={"sub": "admin"},
)
@patch("app.api.v1.endpoints.websocket.get_settings")
def test_ws_connects_with_valid_token(
    mock_get_settings: MagicMock,
    _mock_decode: MagicMock,
    client: TestClient,
) -> None:
    mock_get_settings.return_value.auth_enabled = True
    with client.websocket_connect("/ws/sessions/session-1?token=ok-token") as ws:
        ws.send_text("ping")


@patch("app.api.v1.endpoints.websocket.get_settings")
def test_ws_connects_when_auth_disabled(
    mock_get_settings: MagicMock,
    client: TestClient,
) -> None:
    mock_get_settings.return_value.auth_enabled = False
    with client.websocket_connect("/ws/sessions/session-demo") as ws:
        ws.send_text("ping")

from unittest.mock import AsyncMock, MagicMock, patch

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from fastapi.testclient import TestClient

TEST_AUTH_HEADERS = {"Authorization": "Bearer test-token"}


@patch(
    "app.api.v1.endpoints.auth.create_access_token",
    return_value=("tok-123", 3600),
)
@patch(
    "app.api.v1.endpoints.auth.authenticate_user",
    return_value="admin",
)
def test_login_ok(
    _mock_authenticate: MagicMock,
    _mock_create_token: MagicMock,
    client: TestClient,
) -> None:
    response = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["data"]["token_type"] == "bearer"
    assert body["data"]["access_token"] == "tok-123"
    assert body["data"]["expires_in"] == 3600


@patch(
    "app.api.v1.endpoints.auth.authenticate_user",
    side_effect=AppError(
        ErrorCode.UNAUTHORIZED,
        message="Credenciales inválidas",
        status_code=401,
    ),
)
def test_login_fail(_mock_authenticate: MagicMock, client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "wrong"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_messages_require_auth_when_enabled(
    client: TestClient,
    sample_message_payload: dict[str, object],
) -> None:
    with patch.object(get_settings(), "auth_enabled", True):
        response = client.post("/api/messages", json=sample_message_payload)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


@patch(
    "app.api.v1.endpoints.messages.connection_manager.broadcast",
    new_callable=AsyncMock,
)
def test_messages_without_auth_when_disabled(
    _mock_broadcast: AsyncMock,
    client: TestClient,
    sample_message_payload: dict[str, object],
) -> None:
    with patch.object(get_settings(), "auth_enabled", False):
        create_response = client.post(
            "/api/messages",
            json=sample_message_payload,
        )
        assert create_response.status_code == 201
        assert create_response.headers.get("X-Access-Token") is None
        body = create_response.json()
        assert body["status"] == "success"
        assert body["data"]["message_id"] == sample_message_payload["message_id"]

        list_response = client.get(
            f"/api/messages/{sample_message_payload['session_id']}",
        )
        assert list_response.status_code == 200
        assert list_response.headers.get("X-Access-Token") is None
        assert list_response.json()["data"]["pagination"]["total"] == 1


@patch(
    "app.api.v1.endpoints.messages.connection_manager.broadcast",
    new_callable=AsyncMock,
)
def test_create_and_list_messages_when_auth_enabled(
    _mock_broadcast: AsyncMock,
    client: TestClient,
    sample_message_payload: dict[str, object],
    patch_auth_user: None,
) -> None:
    create_response = client.post(
        "/api/messages",
        json=sample_message_payload,
        headers=TEST_AUTH_HEADERS,
    )
    assert create_response.status_code == 201
    body = create_response.json()
    assert body["status"] == "success"
    assert body["data"]["metadata"]["word_count"] >= 1
    assert create_response.headers.get("X-Access-Token") == "renewed-token"

    list_response = client.get(
        f"/api/messages/{sample_message_payload['session_id']}",
        headers=TEST_AUTH_HEADERS,
    )
    assert list_response.status_code == 200
    listed = list_response.json()
    assert listed["data"]["pagination"]["total"] == 1
    first_id = listed["data"]["items"][0]["message_id"]
    assert first_id == sample_message_payload["message_id"]


def test_inappropriate_content(
    client: TestClient,
    sample_message_payload: dict[str, object],
    patch_auth_user: None,
) -> None:
    sample_message_payload["content"] = "esto es spam"
    sample_message_payload["message_id"] = "msg-bad"
    response = client.post(
        "/api/messages",
        json=sample_message_payload,
        headers=TEST_AUTH_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INAPPROPRIATE_CONTENT"


def test_invalid_sender(
    client: TestClient,
    sample_message_payload: dict[str, object],
    patch_auth_user: None,
) -> None:
    sample_message_payload["sender"] = "bot"
    response = client.post(
        "/api/messages",
        json=sample_message_payload,
        headers=TEST_AUTH_HEADERS,
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_FORMAT"


@patch(
    "app.api.v1.endpoints.messages.connection_manager.broadcast",
    new_callable=AsyncMock,
)
def test_filter_by_sender_and_search(
    _mock_broadcast: AsyncMock,
    client: TestClient,
    patch_auth_user: None,
) -> None:
    payloads = [
        {
            "message_id": "msg-u1",
            "session_id": "session-search",
            "content": "hola mundo",
            "timestamp": "2023-06-15T14:30:00Z",
            "sender": "user",
        },
        {
            "message_id": "msg-s1",
            "session_id": "session-search",
            "content": "respuesta sistema",
            "timestamp": "2023-06-15T14:31:00Z",
            "sender": "system",
        },
    ]
    for payload in payloads:
        created = client.post(
            "/api/messages",
            json=payload,
            headers=TEST_AUTH_HEADERS,
        )
        assert created.status_code == 201

    by_sender = client.get(
        "/api/messages/session-search",
        params={"sender": "user"},
        headers=TEST_AUTH_HEADERS,
    )
    assert by_sender.status_code == 200
    assert by_sender.json()["data"]["pagination"]["total"] == 1

    by_q = client.get(
        "/api/messages/session-search",
        params={"q": "sistema"},
        headers=TEST_AUTH_HEADERS,
    )
    assert by_q.status_code == 200
    assert by_q.json()["data"]["pagination"]["total"] == 1

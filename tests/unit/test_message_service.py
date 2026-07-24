from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

from app.core.errors import AppError, ErrorCode
from app.schemas.message import MessageCreate, MessageMetadata, Sender
from app.services.message_service import MessageService


def _payload() -> MessageCreate:
    return MessageCreate(
        message_id="msg-1",
        session_id="session-1",
        content="hola mundo",
        timestamp=datetime(2023, 6, 15, 14, 30, tzinfo=UTC),
        sender=Sender.USER,
    )


@patch("app.services.message_service.enrich_metadata")
@patch("app.services.message_service.filter_inappropriate")
@patch("app.services.message_service.validate_message")
def test_process_and_store(
    mock_validate: MagicMock,
    mock_filter: MagicMock,
    mock_enrich: MagicMock,
) -> None:
    payload = _payload()
    mock_validate.return_value = payload
    metadata = MessageMetadata(
        word_count=2,
        character_count=10,
        processed_at=datetime(2023, 6, 15, 14, 30, 1, tzinfo=UTC),
    )
    mock_enrich.return_value = metadata

    entity = MagicMock()
    entity.message_id = payload.message_id
    entity.session_id = payload.session_id
    entity.content = payload.content
    entity.timestamp = payload.timestamp
    entity.sender = payload.sender.value
    entity.metadata_json = metadata.model_dump(mode="json")

    repository = MagicMock()
    repository.create.return_value = entity
    service = MessageService(repository)

    result = service.process_and_store(payload)

    mock_validate.assert_called_once_with(payload)
    mock_filter.assert_called_once_with(payload.content)
    mock_enrich.assert_called_once_with(payload.content)
    repository.create.assert_called_once()
    assert result.message_id == "msg-1"
    assert result.metadata.word_count == 2


@patch("app.services.message_service.filter_inappropriate")
@patch("app.services.message_service.validate_message")
def test_process_and_store_stops_on_inappropriate(
    mock_validate: MagicMock,
    mock_filter: MagicMock,
) -> None:
    payload = _payload()
    mock_validate.return_value = payload
    mock_filter.side_effect = AppError(
        ErrorCode.INAPPROPRIATE_CONTENT,
        message="Contenido inapropiado",
        status_code=400,
    )
    repository = MagicMock()
    service = MessageService(repository)

    try:
        service.process_and_store(payload)
        raise AssertionError("expected AppError")
    except AppError as exc:
        assert exc.code == ErrorCode.INAPPROPRIATE_CONTENT

    repository.create.assert_not_called()


def test_list_messages() -> None:
    metadata = {
        "word_count": 2,
        "character_count": 10,
        "processed_at": "2023-06-15T14:30:01Z",
    }
    entity = MagicMock()
    entity.message_id = "msg-1"
    entity.session_id = "session-1"
    entity.content = "hola mundo"
    entity.timestamp = datetime(2023, 6, 15, 14, 30, tzinfo=UTC)
    entity.sender = "user"
    entity.metadata_json = metadata

    repository = MagicMock()
    repository.list_by_session.return_value = [entity]
    repository.count_by_session.return_value = 1
    service = MessageService(repository)

    result = service.list_messages("session-1", limit=10, offset=0, sender=Sender.USER)

    assert result.pagination.total == 1
    assert result.items[0].message_id == "msg-1"
    repository.list_by_session.assert_called_once_with(
        "session-1",
        limit=10,
        offset=0,
        sender=Sender.USER,
        q=None,
    )

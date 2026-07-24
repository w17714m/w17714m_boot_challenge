from unittest.mock import MagicMock, patch

from app.core.errors import AppError, ErrorCode
from app.schemas.message import MessageCreate, Sender
from app.services.pipeline import (
    enrich_metadata,
    filter_inappropriate,
    validate_message,
)


def test_enrich_metadata_counts() -> None:
    metadata = enrich_metadata("Hola mundo demo")
    assert metadata.word_count == 3
    assert metadata.character_count == 15


@patch("app.services.pipeline.get_settings")
def test_filter_inappropriate_blocks_banned_word(
    mock_get_settings: MagicMock,
) -> None:
    mock_get_settings.return_value.banned_words_list = ["spam", "abuse"]
    try:
        filter_inappropriate("this is spam content")
        raise AssertionError("expected AppError")
    except AppError as exc:
        assert exc.code == ErrorCode.INAPPROPRIATE_CONTENT


def test_validate_message_ok() -> None:
    payload = MessageCreate(
        message_id="msg-1",
        session_id="session-1",
        content="hola",
        timestamp="2023-06-15T14:30:00Z",
        sender=Sender.USER,
    )
    assert validate_message(payload).content == "hola"

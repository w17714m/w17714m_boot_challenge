import logging
import sys
from unittest.mock import MagicMock, patch

from app.core.logging import setup_logger


@patch("app.core.logging.get_settings")
def test_setup_logger_text_format(mock_get_settings: MagicMock) -> None:
    mock_get_settings.return_value.log_level = "INFO"
    mock_get_settings.return_value.log_format = "text"

    logger = setup_logger("test-text-logger")
    assert logger.level == logging.INFO
    assert logger.handlers
    assert logger.propagate is False


@patch("app.core.logging.get_settings")
def test_setup_logger_returns_existing_handlers(
    mock_get_settings: MagicMock,
) -> None:
    mock_get_settings.return_value.log_level = "INFO"
    mock_get_settings.return_value.log_format = "text"

    first = setup_logger("test-reuse-logger")
    second = setup_logger("test-reuse-logger")
    assert first is second
    assert len(first.handlers) == 1


@patch("app.core.logging.get_settings")
def test_setup_logger_json_format_with_exc_info(
    mock_get_settings: MagicMock,
) -> None:
    mock_get_settings.return_value.log_level = "DEBUG"
    mock_get_settings.return_value.log_format = "json"

    logger = setup_logger("test-json-logger")
    handler = logger.handlers[0]
    record = logger.makeRecord(
        "test-json-logger",
        logging.ERROR,
        __file__,
        1,
        "boom",
        args=(),
        exc_info=None,
    )
    formatted = handler.format(record)
    assert '"level": "ERROR"' in formatted
    assert '"message": "boom"' in formatted

    try:
        raise ValueError("fail")
    except ValueError:
        record.exc_info = sys.exc_info()
    formatted_exc = handler.format(record)
    assert "exc_info" in formatted_exc

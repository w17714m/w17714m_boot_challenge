from unittest.mock import MagicMock, patch

from app.db.session import get_db


@patch("app.db.session.SessionLocal")
def test_get_db_yields_session_and_closes(mock_session_local: MagicMock) -> None:
    session = MagicMock()
    mock_session_local.return_value = session

    generator = get_db()
    yielded = next(generator)

    assert yielded is session
    generator.close()
    session.close.assert_called_once()

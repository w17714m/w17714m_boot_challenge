from collections.abc import Generator
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.factory import get_application
from app.models import message as _message_model  # noqa: F401
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

TEST_AUTH_HEADERS = {"Authorization": "Bearer test-token"}


@pytest.fixture()
def db_session() -> Generator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient]:
    get_settings.cache_clear()
    application = get_application()

    def override_get_db() -> Generator[Session]:
        yield db_session

    application.dependency_overrides[get_db] = override_get_db
    with TestClient(application) as test_client:
        yield test_client
    application.dependency_overrides.clear()
    get_settings.cache_clear()


@pytest.fixture()
def sample_message_payload() -> dict[str, object]:
    return {
        "message_id": "msg-123456",
        "session_id": "session-abcdef",
        "content": "Hola, como puedo ayudarte hoy?",
        "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "sender": "system",
    }


@pytest.fixture()
def patch_auth_user() -> Generator[None]:
    payload = {"sub": "admin"}
    with (
        patch("app.api.deps.decode_token", return_value=payload),
        patch("app.core.middleware.decode_token", return_value=payload),
        patch(
            "app.core.middleware.create_access_token",
            return_value=("renewed-token", 3600),
        ),
    ):
        yield

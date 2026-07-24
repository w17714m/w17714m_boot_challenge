from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.core.security import decode_token
from app.db.session import get_db
from app.repositories.message_repository import MessageRepository
from app.services.message_service import MessageService

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_message_repository(db: DbSession) -> MessageRepository:
    return MessageRepository(db)


MessageRepo = Annotated[MessageRepository, Depends(get_message_repository)]


def get_message_service(repository: MessageRepo) -> MessageService:
    return MessageService(repository)


MessageSvc = Annotated[MessageService, Depends(get_message_service)]

BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(bearer_scheme),
]


def get_current_user(credentials: BearerCredentials) -> str:
    if not get_settings().auth_enabled:
        return "anonymous"

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            ErrorCode.UNAUTHORIZED,
            message="No autorizado",
            details="Se requiere header Authorization: Bearer <token>",
            status_code=401,
        )
    payload = decode_token(credentials.credentials)
    subject = payload.get("sub")
    if not subject:
        raise AppError(
            ErrorCode.UNAUTHORIZED,
            message="No autorizado",
            details="Token sin subject",
            status_code=401,
        )
    return str(subject)


CurrentUser = Annotated[str, Depends(get_current_user)]

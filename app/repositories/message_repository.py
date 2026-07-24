from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorCode
from app.models.message import Message
from app.schemas.message import MessageMetadata, Sender


class MessageRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_message_id(self, message_id: str) -> Message | None:
        stmt = select(Message).where(Message.message_id == message_id)
        return self._db.scalar(stmt)

    def create(
        self,
        *,
        message_id: str,
        session_id: str,
        content: str,
        timestamp: datetime,
        sender: Sender,
        metadata: MessageMetadata,
    ) -> Message:
        entity = Message(
            message_id=message_id,
            session_id=session_id,
            content=content,
            timestamp=timestamp,
            sender=sender.value,
            metadata_json=metadata.model_dump(mode="json"),
        )
        self._db.add(entity)
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise AppError(
                ErrorCode.DUPLICATE_MESSAGE,
                message="Mensaje duplicado",
                details=f"Ya existe un mensaje con message_id '{message_id}'",
                status_code=409,
            ) from exc
        self._db.refresh(entity)
        return entity

    def list_by_session(
        self,
        session_id: str,
        *,
        limit: int,
        offset: int,
        sender: Sender | None = None,
        q: str | None = None,
    ) -> list[Message]:
        stmt = select(Message).where(Message.session_id == session_id)
        if sender is not None:
            stmt = stmt.where(Message.sender == sender.value)
        if q:
            stmt = stmt.where(Message.content.ilike(f"%{q}%"))
        stmt = stmt.order_by(Message.timestamp.asc()).limit(limit).offset(offset)
        return list(self._db.scalars(stmt).all())

    def count_by_session(
        self,
        session_id: str,
        *,
        sender: Sender | None = None,
        q: str | None = None,
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(Message)
            .where(Message.session_id == session_id)
        )
        if sender is not None:
            stmt = stmt.where(Message.sender == sender.value)
        if q:
            stmt = stmt.where(Message.content.ilike(f"%{q}%"))
        return int(self._db.scalar(stmt) or 0)

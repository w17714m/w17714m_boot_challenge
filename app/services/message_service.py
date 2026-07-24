from app.models.message import Message
from app.repositories.message_repository import MessageRepository
from app.schemas.message import (
    MessageCreate,
    MessageData,
    MessageListData,
    MessageMetadata,
    PaginationMeta,
    Sender,
)
from app.services.pipeline import (
    enrich_metadata,
    filter_inappropriate,
    validate_message,
)


class MessageService:
    def __init__(self, repository: MessageRepository) -> None:
        self._repository = repository

    def process_and_store(self, payload: MessageCreate) -> MessageData:
        validate_message(payload)
        filter_inappropriate(payload.content)
        metadata = enrich_metadata(payload.content)
        entity = self._repository.create(
            message_id=payload.message_id,
            session_id=payload.session_id,
            content=payload.content,
            timestamp=payload.timestamp,
            sender=payload.sender,
            metadata=metadata,
        )
        return self._to_message_data(entity)

    def list_messages(
        self,
        session_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
        sender: Sender | None = None,
        q: str | None = None,
    ) -> MessageListData:
        items = self._repository.list_by_session(
            session_id,
            limit=limit,
            offset=offset,
            sender=sender,
            q=q,
        )
        total = self._repository.count_by_session(session_id, sender=sender, q=q)
        return MessageListData(
            items=[self._to_message_data(item) for item in items],
            pagination=PaginationMeta(limit=limit, offset=offset, total=total),
        )

    @staticmethod
    def _to_message_data(entity: Message) -> MessageData:
        metadata = MessageMetadata.model_validate(entity.metadata_json)
        return MessageData(
            message_id=entity.message_id,
            session_id=entity.session_id,
            content=entity.content,
            timestamp=entity.timestamp,
            sender=Sender(entity.sender),
            metadata=metadata,
        )

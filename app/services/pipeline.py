import re
from datetime import UTC, datetime

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.schemas.message import MessageCreate, MessageMetadata


def validate_message(payload: MessageCreate) -> MessageCreate:
    if not payload.message_id.strip() or not payload.session_id.strip():
        raise AppError(
            ErrorCode.INVALID_FORMAT,
            message="Formato de mensaje inválido",
            details="message_id y session_id son obligatorios",
            status_code=400,
        )
    if not payload.content.strip():
        raise AppError(
            ErrorCode.INVALID_FORMAT,
            message="Formato de mensaje inválido",
            details="El campo 'content' no puede estar vacío",
            status_code=400,
        )
    return payload


def filter_inappropriate(content: str) -> str:
    banned = get_settings().banned_words_list
    if not banned:
        return content

    lowered = content.lower()
    for word in banned:
        pattern = rf"\b{re.escape(word)}\b"
        if re.search(pattern, lowered, flags=re.IGNORECASE):
            raise AppError(
                ErrorCode.INAPPROPRIATE_CONTENT,
                message="Contenido inapropiado",
                details=f"El mensaje contiene la palabra prohibida '{word}'",
                status_code=400,
            )
    return content


def enrich_metadata(content: str) -> MessageMetadata:
    words = [part for part in content.split() if part]
    return MessageMetadata(
        word_count=len(words),
        character_count=len(content),
        processed_at=datetime.now(UTC),
    )

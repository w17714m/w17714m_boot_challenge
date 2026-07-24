from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Sender(StrEnum):
    USER = "user"
    SYSTEM = "system"


class MessageMetadata(BaseModel):
    word_count: Annotated[int, Field(description="Cantidad de palabras del content")]
    character_count: Annotated[
        int, Field(description="Cantidad de caracteres del content")
    ]
    processed_at: Annotated[
        datetime, Field(description="Momento UTC en que se procesó el mensaje")
    ]


class MessageCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message_id": "msg-123456",
                    "session_id": "session-abcdef",
                    "content": "Hola, como puedo ayudarte hoy?",
                    "timestamp": "2023-06-15T14:30:00Z",
                    "sender": "system",
                }
            ]
        }
    )

    message_id: Annotated[
        str, Field(min_length=1, description="Identificador único del mensaje")
    ]
    session_id: Annotated[
        str, Field(min_length=1, description="Identificador de la sala/conversación")
    ]
    content: Annotated[str, Field(min_length=1, description="Texto del mensaje")]
    timestamp: Annotated[datetime, Field(description="Marca de tiempo ISO del mensaje")]
    sender: Annotated[Sender, Field(description="Remitente: user o system")]

    @field_validator("message_id", "session_id", "content")
    @classmethod
    def strip_not_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("El campo no puede estar vacío")
        return stripped


class MessageData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message_id: Annotated[str, Field(description="Identificador único del mensaje")]
    session_id: Annotated[str, Field(description="Identificador de la sala")]
    content: Annotated[str, Field(description="Texto del mensaje")]
    timestamp: Annotated[datetime, Field(description="Marca de tiempo del mensaje")]
    sender: Annotated[Sender, Field(description="Remitente del mensaje")]
    metadata: Annotated[
        MessageMetadata, Field(description="Metadatos calculados por el pipeline")
    ]


class SuccessResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "data": {
                        "message_id": "msg-123456",
                        "session_id": "session-abcdef",
                        "content": "Hola, como puedo ayudarte hoy?",
                        "timestamp": "2023-06-15T14:30:00Z",
                        "sender": "system",
                        "metadata": {
                            "word_count": 6,
                            "character_count": 32,
                            "processed_at": "2023-06-15T14:30:01Z",
                        },
                    },
                }
            ]
        }
    )

    status: Annotated[str, Field(description="Estado de la respuesta")] = "success"
    data: Annotated[MessageData, Field(description="Mensaje procesado")]


class PaginationMeta(BaseModel):
    limit: Annotated[int, Field(description="Límite solicitado")]
    offset: Annotated[int, Field(description="Offset solicitado")]
    total: Annotated[int, Field(description="Total de mensajes que cumplen el filtro")]


class MessageListData(BaseModel):
    items: Annotated[list[MessageData], Field(description="Mensajes de la sesión")]
    pagination: Annotated[PaginationMeta, Field(description="Metadatos de paginación")]


class MessageListResponse(BaseModel):
    status: Annotated[str, Field(description="Estado de la respuesta")] = "success"
    data: Annotated[MessageListData, Field(description="Listado paginado")]


class ErrorDetail(BaseModel):
    code: Annotated[str, Field(description="Código de error de negocio")]
    message: Annotated[str, Field(description="Mensaje legible del error")]
    details: Annotated[str | None, Field(description="Detalle adicional")] = None


class ErrorResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "error",
                    "error": {
                        "code": "INVALID_FORMAT",
                        "message": "Formato de mensaje inválido",
                        "details": "El campo 'sender' debe ser 'user' o 'system'",
                    },
                }
            ]
        }
    )

    status: Annotated[str, Field(description="Estado de la respuesta")] = "error"
    error: Annotated[ErrorDetail, Field(description="Detalle del error")]

from typing import Annotated

from fastapi import Path, Query

from app.schemas.message import Sender

SessionIdPath = Annotated[
    str,
    Path(
        min_length=1,
        description="Identificador de la sala/conversación (session_id)",
        examples=["session-abcdef"],
    ),
]

LimitQuery = Annotated[
    int,
    Query(ge=1, le=100, description="Máximo de mensajes a devolver"),
]

OffsetQuery = Annotated[
    int,
    Query(ge=0, description="Desplazamiento para paginación"),
]

SenderQuery = Annotated[
    Sender | None,
    Query(description="Filtrar por remitente: user o system"),
]

SearchQuery = Annotated[
    str | None,
    Query(min_length=1, description="Búsqueda parcial en el contenido del mensaje"),
]

WsTokenQuery = Annotated[
    str | None,
    Query(description="JWT de acceso (mismo token que Authorization Bearer)"),
]

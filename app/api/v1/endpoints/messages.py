from fastapi import APIRouter, Request, status

from app.api.annotations import (
    LimitQuery,
    OffsetQuery,
    SearchQuery,
    SenderQuery,
    SessionIdPath,
)
from app.api.deps import CurrentUser, MessageSvc
from app.api.openapi import ERROR_RESPONSES, X_ACCESS_TOKEN_HEADER
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.schemas.message import MessageCreate, MessageListResponse, SuccessResponse
from app.services.connection_manager import connection_manager

router = APIRouter(prefix="/messages", tags=["messages"])
settings = get_settings()


@router.post(
    "",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear y procesar mensaje",
    description=(
        "Valida el mensaje, filtra contenido inapropiado, calcula metadatos "
        "(word_count, character_count, processed_at), lo persiste y notifica "
        "por WebSocket a la sesión. Requiere Bearer JWT. "
        "La respuesta 201 incluye header `X-Access-Token` con JWT renovado."
    ),
    responses={
        201: {
            "description": "Mensaje procesado y almacenado",
            "headers": X_ACCESS_TOKEN_HEADER,
        },
        400: ERROR_RESPONSES[400],
        401: ERROR_RESPONSES[401],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
        429: ERROR_RESPONSES[429],
    },
)
@limiter.limit(settings.rate_limit)
async def create_message(
    request: Request,
    payload: MessageCreate,
    current_user: CurrentUser,
    service: MessageSvc,
) -> SuccessResponse:
    _ = request
    _ = current_user
    data = service.process_and_store(payload)
    await connection_manager.broadcast(
        payload.session_id,
        {"type": "message.created", "data": data.model_dump(mode="json")},
    )
    return SuccessResponse(data=data)


@router.get(
    "/{session_id}",
    response_model=MessageListResponse,
    summary="Listar mensajes de una sesión",
    description=(
        "Devuelve mensajes de una sala (`session_id`) con paginación "
        "(`limit`/`offset`), filtro opcional por `sender` y búsqueda `q`. "
        "Requiere Bearer JWT. La respuesta 200 incluye `X-Access-Token` renovado."
    ),
    responses={
        200: {
            "description": "Listado paginado de mensajes",
            "headers": X_ACCESS_TOKEN_HEADER,
        },
        401: ERROR_RESPONSES[401],
        422: ERROR_RESPONSES[422],
        429: ERROR_RESPONSES[429],
    },
)
@limiter.limit(settings.rate_limit)
async def list_messages(
    request: Request,
    session_id: SessionIdPath,
    current_user: CurrentUser,
    service: MessageSvc,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
    sender: SenderQuery = None,
    q: SearchQuery = None,
) -> MessageListResponse:
    _ = request
    _ = current_user
    data = service.list_messages(
        session_id,
        limit=limit,
        offset=offset,
        sender=sender,
        q=q,
    )
    return MessageListResponse(data=data)

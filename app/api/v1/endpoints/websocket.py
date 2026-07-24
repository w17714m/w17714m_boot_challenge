from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.annotations import SessionIdPath, WsTokenQuery
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import decode_token
from app.services.connection_manager import connection_manager

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/sessions/{session_id}")
async def session_websocket(
    websocket: WebSocket,
    session_id: SessionIdPath,
    token: WsTokenQuery = None,
) -> None:
    if get_settings().auth_enabled:
        if not token:
            await websocket.close(code=4401, reason="Missing token")
            return
        try:
            decode_token(token)
        except AppError:
            await websocket.close(code=4401, reason="Invalid token")
            return

    await connection_manager.connect(session_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await connection_manager.disconnect(session_id, websocket)

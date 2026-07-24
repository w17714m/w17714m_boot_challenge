import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.connection_manager import ConnectionManager


def test_connect_and_disconnect() -> None:
    async def _run() -> None:
        manager = ConnectionManager()
        websocket = MagicMock()
        websocket.accept = AsyncMock()

        await manager.connect("session-1", websocket)
        assert websocket in manager._connections["session-1"]

        await manager.disconnect("session-1", websocket)
        assert "session-1" not in manager._connections

    asyncio.run(_run())


def test_disconnect_unknown_session_is_noop() -> None:
    async def _run() -> None:
        manager = ConnectionManager()
        websocket = MagicMock()
        await manager.disconnect("missing", websocket)

    asyncio.run(_run())


def test_broadcast_sends_json() -> None:
    async def _run() -> None:
        manager = ConnectionManager()
        websocket = MagicMock()
        websocket.accept = AsyncMock()
        websocket.send_json = AsyncMock()

        await manager.connect("session-1", websocket)
        await manager.broadcast("session-1", {"type": "message.created"})

        websocket.send_json.assert_awaited_once_with({"type": "message.created"})

    asyncio.run(_run())


@patch.object(ConnectionManager, "disconnect", new_callable=AsyncMock)
def test_broadcast_disconnects_on_send_error(mock_disconnect: AsyncMock) -> None:
    async def _run() -> None:
        manager = ConnectionManager()
        websocket = MagicMock()
        websocket.accept = AsyncMock()
        websocket.send_json = AsyncMock(side_effect=RuntimeError("gone"))

        await manager.connect("session-1", websocket)
        await manager.broadcast("session-1", {"type": "message.created"})

        mock_disconnect.assert_awaited_once_with("session-1", websocket)

    asyncio.run(_run())

from fastapi import APIRouter

from app.api.v1.endpoints import auth, health, messages, pages, websocket

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/api")
api_router.include_router(messages.router, prefix="/api")
api_router.include_router(health.router)
api_router.include_router(pages.router)
api_router.include_router(websocket.router)

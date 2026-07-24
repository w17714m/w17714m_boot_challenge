from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings
from app.core.security import create_access_token, decode_token

CallNext = Callable[[Request], Awaitable[Response]]


class TokenRefreshMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: CallNext) -> Response:
        response = await call_next(request)
        if not get_settings().auth_enabled:
            return response
        if response.status_code < 200 or response.status_code >= 300:
            return response

        path = request.url.path
        public_prefixes = (
            "/health",
            "/docs",
            "/redoc",
            "/openapi",
            "/static",
            "/ws-demo",
        )
        if path.startswith(public_prefixes):
            return response
        if path == "/api/auth/login" or path.startswith("/ws/"):
            return response
        if not path.startswith("/api/"):
            return response

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return response

        token = auth_header.removeprefix("Bearer ").strip()
        try:
            payload = decode_token(token)
            subject = str(payload.get("sub", ""))
            if not subject:
                return response
            new_token, _ = create_access_token(subject)
            response.headers["X-Access-Token"] = new_token
        except Exception:
            return response

        return response

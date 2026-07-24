from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode


def create_access_token(subject: str) -> tuple[str, int]:
    settings = get_settings()
    expires_delta = timedelta(minutes=settings.jwt_expire_minutes)
    expire = datetime.now(UTC) + expires_delta
    payload = {"sub": subject, "exp": expire}
    token = jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    return token, int(expires_delta.total_seconds())


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AppError(
            ErrorCode.TOKEN_EXPIRED,
            message="Token expirado",
            details="El access token ha expirado; inicie sesión nuevamente",
            status_code=401,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError(
            ErrorCode.UNAUTHORIZED,
            message="No autorizado",
            details="Token inválido",
            status_code=401,
        ) from exc


def authenticate_user(username: str, password: str) -> str:
    settings = get_settings()
    if username != settings.auth_username or password != settings.auth_password:
        raise AppError(
            ErrorCode.UNAUTHORIZED,
            message="Credenciales inválidas",
            details="Usuario o contraseña incorrectos",
            status_code=401,
        )
    return username

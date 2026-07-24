from typing import Any

from app.schemas.message import ErrorResponse

ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: {
        "model": ErrorResponse,
        "description": "Error de negocio (formato inválido o contenido inapropiado)",
    },
    401: {
        "model": ErrorResponse,
        "description": "No autenticado o token inválido/expirado",
    },
    409: {
        "model": ErrorResponse,
        "description": "Mensaje duplicado (message_id ya existe)",
    },
    422: {
        "model": ErrorResponse,
        "description": "Error de validación de payload",
    },
    429: {
        "model": ErrorResponse,
        "description": "Límite de tasa excedido",
    },
}

X_ACCESS_TOKEN_HEADER: dict[str, Any] = {
    "X-Access-Token": {
        "description": (
            "JWT renovado tras una respuesta 2xx autenticada. "
            "El cliente debe reemplazar el token local."
        ),
        "schema": {"type": "string"},
    }
}

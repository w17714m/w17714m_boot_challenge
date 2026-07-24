from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode
from app.core.logging import setup_logger
from app.core.middleware import TokenRefreshMiddleware
from app.core.rate_limit import limiter
from app.db.session import engine

logger = setup_logger(__name__)
ExceptionHandler = Callable[[Request, Exception], Any]


def _error_payload(
    code: ErrorCode, message: str, details: str | None
) -> dict[str, object]:
    return {
        "status": "error",
        "error": {
            "code": code.value,
            "message": message,
            "details": details,
        },
    }


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    if exc.status_code >= 500:
        logger.error("%s: %s", exc.code.value, exc.details or exc.message)
    else:
        logger.warning("%s: %s", exc.code.value, exc.details or exc.message)
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())


async def validation_error_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = exc.errors()
    first = errors[0] if errors else {}
    loc = ".".join(str(part) for part in first.get("loc", []) if part != "body")
    msg = str(first.get("msg", "Validation error"))
    details = f"{loc}: {msg}" if loc else msg
    code = (
        ErrorCode.MISSING_FIELD
        if first.get("type") == "missing"
        else ErrorCode.INVALID_FORMAT
    )
    message = (
        "Campo requerido faltante"
        if code == ErrorCode.MISSING_FIELD
        else "Formato de mensaje inválido"
    )
    logger.warning("validation_error: %s", details)
    return JSONResponse(
        status_code=422,
        content=_error_payload(code, message, details),
    )


async def rate_limit_handler(_: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content=_error_payload(
            ErrorCode.RATE_LIMITED,
            "Límite de solicitudes excedido",
            str(exc.detail),
        ),
    )


async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content=_error_payload(
            ErrorCode.INTERNAL_ERROR,
            "Error interno del servidor",
            "Ocurrió un error inesperado",
        ),
    )


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logger.info("Application startup complete")
    yield
    engine.dispose()
    logger.info("Application shutdown complete")


def get_application() -> FastAPI:
    settings = get_settings()
    docs_url = "/docs" if settings.enable_public_docs else None
    redoc_url = "/redoc" if settings.enable_public_docs else None

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "API REST para procesar mensajes de chat: validación, filtro de contenido, "
            "metadatos y persistencia en SQLite.\n\n"
            "## Autenticación\n"
            f"Feature toggle `AUTH_ENABLED={settings.auth_enabled}`.\n"
            "Con auth habilitada:\n"
            "1. `POST /api/auth/login` para obtener un JWT.\n"
            "2. Enviar `Authorization: Bearer <token>` en `/api/messages`.\n"
            "3. En respuestas **2xx** autenticadas, leer el header "
            "`X-Access-Token` y reemplazar el token local (renovación sliding).\n"
            "Con auth deshabilitada, `/api/messages` y WS no exigen token.\n\n"
            "## Demo\n"
            "UI WebSocket en `/ws-demo`."
        ),
        lifespan=lifespan,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_tags=[
            {
                "name": "auth",
                "description": "Login y emisión de JWT",
            },
            {
                "name": "messages",
                "description": "Creación y consulta de mensajes por sesión",
            },
            {
                "name": "health",
                "description": "Healthcheck de la aplicación",
            },
            {
                "name": "pages",
                "description": "Páginas HTML de demostración",
            },
            {
                "name": "websocket",
                "description": "Canal en tiempo real por session_id",
            },
        ],
    )
    application.state.limiter = limiter

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Access-Token"],
    )
    application.add_middleware(TokenRefreshMiddleware)

    application.add_exception_handler(
        AppError,
        cast(ExceptionHandler, app_error_handler),
    )
    application.add_exception_handler(
        RequestValidationError,
        cast(ExceptionHandler, validation_error_handler),
    )
    application.add_exception_handler(
        RateLimitExceeded,
        cast(ExceptionHandler, rate_limit_handler),
    )
    application.add_exception_handler(
        SQLAlchemyError,
        cast(ExceptionHandler, unhandled_error_handler),
    )
    application.add_exception_handler(
        Exception,
        cast(ExceptionHandler, unhandled_error_handler),
    )

    static_dir = Path(__file__).resolve().parent / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    application.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    application.include_router(api_router)
    return application

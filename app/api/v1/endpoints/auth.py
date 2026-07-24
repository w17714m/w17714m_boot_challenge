from fastapi import APIRouter, status

from app.api.openapi import ERROR_RESPONSES
from app.core.security import authenticate_user, create_access_token
from app.schemas.auth import LoginRequest, TokenData, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión",
    description=(
        "Autentica con usuario/contraseña de configuración y devuelve un JWT. "
        "Usar el token en `Authorization: Bearer <access_token>`."
    ),
    responses={
        200: {"description": "Token emitido correctamente"},
        401: ERROR_RESPONSES[401],
        422: ERROR_RESPONSES[422],
    },
)
def login(payload: LoginRequest) -> TokenResponse:
    username = authenticate_user(payload.username, payload.password)
    token, expires_in = create_access_token(username)
    return TokenResponse(
        data=TokenData(access_token=token, expires_in=expires_in),
    )

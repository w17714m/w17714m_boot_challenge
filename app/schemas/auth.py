from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"username": "admin", "password": "admin123"}]}
    )

    username: Annotated[
        str, Field(min_length=1, description="Usuario de autenticación")
    ]
    password: Annotated[
        str, Field(min_length=1, description="Contraseña de autenticación")
    ]


class TokenData(BaseModel):
    access_token: Annotated[str, Field(description="JWT de acceso")]
    token_type: Annotated[str, Field(description="Tipo de token")] = "bearer"
    expires_in: Annotated[int, Field(description="Segundos hasta la expiración")]


class TokenResponse(BaseModel):
    status: Annotated[str, Field(description="Estado de la respuesta")] = "success"
    data: Annotated[TokenData, Field(description="Datos del token emitido")]

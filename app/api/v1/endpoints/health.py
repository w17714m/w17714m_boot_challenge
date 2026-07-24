from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Healthcheck",
    description="Liveness probe para Docker Compose y orquestadores.",
    responses={200: {"description": "Servicio disponible"}},
)
def health() -> dict[str, str]:
    return {"status": "ok"}

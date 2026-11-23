from fastapi import APIRouter

router = APIRouter()


@router.get("/api/health", tags=["service"])
async def health() -> dict:
    """Простейшая проверка живости сервиса."""
    return {"status": "ok"}

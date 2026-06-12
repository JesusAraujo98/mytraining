from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

from app.db import get_db

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def live() -> dict:
    """Liveness: el proceso responde. No toca dependencias — si Postgres
    está caído, reiniciar el pod no lo arregla, así que no debe fallar."""
    return {"status": "alive"}


@router.get("/ready")
async def ready(request: Request, response: Response) -> dict:
    """Readiness: las dependencias responden. Si falla, K8s saca al pod
    del Service hasta que se recupere — sin matarlo."""
    checks: dict[str, str] = {}

    try:
        async for db in get_db():
            await db.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["postgres"] = f"error: {type(exc).__name__}"

    try:
        await request.app.state.redis.ping()
        checks["redis"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["redis"] = f"error: {type(exc).__name__}"

    if any(v != "ok" for v in checks.values()):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready", "checks": checks}
    return {"status": "ready", "checks": checks}

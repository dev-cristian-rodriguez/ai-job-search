from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.api.deps import Session

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(session: Session, response: Response) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - any DB failure means "not healthy"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "database": "unreachable"}
    return {"status": "ok", "database": "ok"}

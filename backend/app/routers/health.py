"""Health-check and Overall Financial Health Score routers."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.database import get_db
from backend.app.core.redis_client import get_cache_client
from backend.app.schemas.common import HealthResponse
from backend.app.schemas.phase6 import OverallHealthScoreResponse
from backend.app.services.health_score_service import compute_overall_health_score

router = APIRouter(tags=["Health"])
api_health_router = APIRouter(tags=["Health & Financial Health Score"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Platform health check",
)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Return service health along with database and Redis connectivity status."""
    settings = get_settings()

    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unavailable"

    redis_status = "ok" if get_cache_client().ping() else "unavailable"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        database=db_status,
        redis=redis_status,
    )


@api_health_router.get(
    "/health-score",
    response_model=OverallHealthScoreResponse,
    summary="Overall 0-100 Financial Health Score across all modules",
)
def read_overall_health_score(
    db: Session = Depends(get_db),
) -> OverallHealthScoreResponse:
    """Aggregate Market Sentiment, Fraud, Portfolio Risk, and Business KPIs."""
    return compute_overall_health_score(db)

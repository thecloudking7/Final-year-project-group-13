"""Global model explainability and SHAP feature-importance router."""

from fastapi import APIRouter, Depends

from backend.app.core.security import require_analyst_or_admin
from backend.app.models.user import User
from backend.app.schemas.phase6 import ExplainabilityResponse
from backend.app.services.explainability_service import get_explainability_summary

router = APIRouter(prefix="/explainability", tags=["Explainability"])


@router.get(
    "/summary",
    response_model=ExplainabilityResponse,
    summary="Get SHAP feature importance and plain-English model explanations",
)
def read_explainability_summary(
    _current_user: User = Depends(require_analyst_or_admin),
) -> ExplainabilityResponse:
    """Return global SHAP attributions and plain-English descriptions for Fraud & Credit models."""
    return get_explainability_summary()

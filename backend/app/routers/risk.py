"""Risk assessment router."""

from fastapi import APIRouter, Depends

from backend.app.core.security import require_analyst_or_admin
from backend.app.models.user import User
from backend.app.schemas.risk import (
    CreditRiskRequest,
    CreditRiskResponse,
    PortfolioRiskRequest,
    PortfolioRiskResponse,
    RiskAssessRequest,
    RiskAssessResponse,
)
from backend.app.services.risk_service import (
    analyze_portfolio_risk,
    assess_risk,
    score_credit_risk,
)

# Existing v1 router preserved for backward compatibility
router = APIRouter(prefix="/risk", tags=["Risk Assessment"])

# Phase 4 router mounted at /api/risk
api_risk_router = APIRouter(prefix="/risk", tags=["Risk Assessment"])


@router.post(
    "/assess",
    response_model=RiskAssessResponse,
    summary="Assess portfolio and credit risk metrics (v1)",
)
def assess_portfolio_risk(
    payload: RiskAssessRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> RiskAssessResponse:
    """Compute Value-at-Risk, volatility, Sharpe ratio, and overall risk tier."""
    return assess_risk(payload)


@api_risk_router.post(
    "/credit",
    response_model=CreditRiskResponse,
    summary="Score applicant credit default risk with SHAP reason codes",
)
def score_applicant_credit_risk(
    payload: CreditRiskRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> CreditRiskResponse:
    """Predict credit default probability, Low/Medium/High band, and SHAP explanations."""
    return score_credit_risk(payload)


@api_risk_router.post(
    "/portfolio",
    response_model=PortfolioRiskResponse,
    summary="Compute portfolio VaR/CVaR, Monte Carlo fan, drawdown, and stress tests",
)
def run_portfolio_risk_analysis(
    payload: PortfolioRiskRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> PortfolioRiskResponse:
    """Analyze portfolio volatility, Sharpe, VaR/CVaR (95%/99%), MC paths, and shocks."""
    return analyze_portfolio_risk(payload)

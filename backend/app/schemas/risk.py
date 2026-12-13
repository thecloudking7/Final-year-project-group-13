"""Risk assessment request and response schemas."""

from typing import List, Literal
from pydantic import BaseModel, Field

from backend.app.schemas.common import DisclaimerMixin

RISK_DISCLAIMER = "Predictions are informational, not financial advice."


class PortfolioPosition(BaseModel):
    """Single asset allocation inside a portfolio."""

    ticker: str = Field(min_length=1, max_length=12)
    weight: float = Field(..., gt=0.0, le=1.0, description="Portfolio weight (0-1).")
    annual_volatility: float = Field(
        default=0.22,
        ge=0.0,
        le=5.0,
        description="Estimated annualized volatility.",
    )


class RiskAssessRequest(BaseModel):
    """Portfolio and credit risk assessment input."""

    portfolio_name: str = Field(default="Core Growth Portfolio", max_length=100)
    portfolio_value_usd: float = Field(default=100000.0, gt=0.0)
    confidence_level: float = Field(default=0.95, ge=0.80, le=0.999)
    debt_to_income_ratio: float = Field(default=0.28, ge=0.0, le=5.0)
    positions: List[PortfolioPosition] = Field(min_length=1)


class RiskFactorContribution(BaseModel):
    """Factor contributing to overall risk score."""

    factor: str
    impact_score: float


class RiskAssessResponse(DisclaimerMixin):
    """Quantitative risk assessment result (v1 preserved)."""

    disclaimer: str = Field(default=RISK_DISCLAIMER)
    portfolio_name: str
    overall_risk_score: float = Field(ge=0.0, le=100.0)
    risk_tier: str
    value_at_risk_usd: float
    estimated_annual_volatility: float
    estimated_sharpe_ratio: float
    factor_breakdown: List[RiskFactorContribution]


class CreditRiskRequest(BaseModel):
    """Credit risk applicant payload."""

    applicant_id: str = Field(default="APP-1042", max_length=64)
    income: float = Field(..., gt=0.0, description="Annual income in USD.")
    age: int = Field(..., ge=18, le=100, description="Applicant age in years.")
    debt_ratio: float = Field(..., ge=0.0, le=5.0, description="Debt-to-income ratio.")
    credit_history_years: float = Field(
        ..., ge=0.0, le=80.0, description="Length of credit history in years."
    )
    late_payments: int = Field(..., ge=0, le=50, description="Count of past late payments.")

    model_config = {
        "json_schema_extra": {
            "example": {
                "applicant_id": "APP-2048",
                "income": 48000.0,
                "age": 29,
                "debt_ratio": 0.62,
                "credit_history_years": 3.5,
                "late_payments": 3,
            }
        }
    }


class CreditShapReason(BaseModel):
    """SHAP feature attribution and corresponding human-readable reason code."""

    feature: str
    shap_value: float
    reason_code: str


class CreditRiskResponse(BaseModel):
    """Credit default probability, risk band, and SHAP explanations."""

    applicant_id: str
    default_probability: float = Field(ge=0.0, le=1.0)
    risk_band: Literal["Low", "Medium", "High"]
    reason_codes: List[str]
    top_shap_reasons: List[CreditShapReason]
    model_used: str
    model_status: str
    disclaimer: str = Field(default=RISK_DISCLAIMER)


class PortfolioAssetWeight(BaseModel):
    """Symbol + allocation weight pair for portfolio risk analysis."""

    symbol: str = Field(min_length=1, max_length=16)
    weight: float = Field(..., gt=0.0)


class PortfolioRiskRequest(BaseModel):
    """Portfolio risk, Monte Carlo, and stress-testing input."""

    portfolio_name: str = Field(default="FinSight Core Basket", max_length=100)
    portfolio_value: float = Field(default=100000.0, gt=0.0)
    positions: List[PortfolioAssetWeight] = Field(min_length=1)

    model_config = {
        "json_schema_extra": {
            "example": {
                "portfolio_name": "Nifty Core Leaders",
                "portfolio_value": 100000.0,
                "positions": [
                    {"symbol": "RELIANCE.NS", "weight": 0.4},
                    {"symbol": "TCS.NS", "weight": 0.35},
                    {"symbol": "INFY.NS", "weight": 0.25},
                ],
            }
        }
    }


class MonteCarloPoint(BaseModel):
    """Single daily percentile summary across 1,000 Monte Carlo paths."""

    day: int
    p5: float
    p50: float
    p95: float


class DrawdownPoint(BaseModel):
    """Historical drawdown observation."""

    date: str
    drawdown_pct: float


class StressScenarioResult(BaseModel):
    """Portfolio impact under a macroeconomic or market shock."""

    scenario: str
    shock_pct: float
    portfolio_impact_pct: float
    estimated_loss_usd: float


class PortfolioRiskResponse(BaseModel):
    """Comprehensive portfolio risk, VaR/CVaR, Monte Carlo, and stress-test output."""

    portfolio_name: str
    portfolio_value: float
    annual_volatility_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    var_95: float
    cvar_95: float
    var_99: float
    cvar_99: float
    monte_carlo: List[MonteCarloPoint]
    drawdown_series: List[DrawdownPoint]
    stress_tests: List[StressScenarioResult]
    data_source: str
    disclaimer: str = Field(default=RISK_DISCLAIMER)

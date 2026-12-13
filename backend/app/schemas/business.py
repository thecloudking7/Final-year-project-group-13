"""Business performance analysis request and response schemas."""

from typing import List, Optional
from pydantic import BaseModel, Field

from backend.app.schemas.common import DisclaimerMixin

BUSINESS_DISCLAIMER = "Predictions are informational, not financial advice."


class BusinessPeriodRecord(BaseModel):
    """Monthly or quarterly operational financial record."""

    period: str = Field(description="Period label (e.g., 2026-01, Q1-2026).")
    revenue: float = Field(..., ge=0.0)
    operating_cost: float = Field(..., ge=0.0)
    customers: int = Field(default=100, ge=0)


class BusinessAnalyzeRequest(BaseModel):
    """Business KPI dataset for performance and anomaly analysis."""

    company_name: str = Field(default="FinSight Demo Corp", max_length=120)
    forecast_periods: int = Field(default=3, ge=1, le=12)
    records: List[BusinessPeriodRecord] = Field(min_length=2)


class BusinessForecastPoint(BaseModel):
    """Period metrics and projected revenue/margin point."""

    period: str
    revenue: float
    operating_cost: float
    net_profit: float
    profit_margin_pct: float
    is_anomaly: bool = False
    kind: str = Field(description="'actual' or 'forecast'")


class BusinessAnalyzeResponse(DisclaimerMixin):
    """Summary KPIs, anomaly flags, and revenue forecast (v1 preserved)."""

    disclaimer: str = Field(default=BUSINESS_DISCLAIMER)
    company_name: str
    total_revenue: float
    average_profit_margin_pct: float
    revenue_growth_pct: float
    anomaly_periods: List[str]
    timeline: List[BusinessForecastPoint]


class BusinessKPIs(BaseModel):
    """Auto-computed financial KPIs from uploaded statements."""

    total_revenue: float
    total_profit: float
    revenue_growth_mom_pct: float
    revenue_growth_yoy_pct: float
    gross_margin_pct: float
    net_margin_pct: float
    roi_pct: float
    cash_flow_latest: float
    cash_flow_trend: str
    current_ratio: float
    debt_to_asset_ratio: float


class BusinessPeriodPoint(BaseModel):
    """Actual or forecast financial observation with confidence intervals."""

    date: str
    revenue: float
    cost: float
    profit: float
    cash_flow: float
    profit_margin_pct: float
    revenue_lower: Optional[float] = None
    revenue_upper: Optional[float] = None
    profit_lower: Optional[float] = None
    profit_upper: Optional[float] = None
    is_anomaly: bool = False
    anomaly_reasons: List[str] = Field(default_factory=list)
    kind: str = Field(description="'actual' or 'forecast'")


class BusinessAnomaly(BaseModel):
    """Flagged anomalous period detected by Isolation Forest / Z-score."""

    date: str
    revenue: float
    cost: float
    cash_flow: float
    reasons: List[str]


class BusinessInsight(BaseModel):
    """Plain-English business insight structured for drop-in LLM replacement."""

    category: str
    title: str
    detail: str


class BusinessUploadAnalyzeResponse(BaseModel):
    """Comprehensive financial upload analytics, forecast, anomalies, and health score."""

    company_name: str
    periods_analyzed: int
    forecast_method: str
    financial_health_score: float = Field(ge=0.0, le=100.0)
    kpis: BusinessKPIs
    forecast: List[BusinessPeriodPoint]
    timeline: List[BusinessPeriodPoint]
    anomalies: List[BusinessAnomaly]
    insights: List[BusinessInsight]
    disclaimer: str = Field(default=BUSINESS_DISCLAIMER)

"""Schemas for Phase 6 Overall Health Score, Explainability, and Report Exports."""

from typing import Any, Dict, List, Literal
from pydantic import BaseModel, Field

PHASE6_DISCLAIMER = "Predictions are informational, not financial advice."


class HealthScoreBreakdownItem(BaseModel):
    """Individual module contribution to the Overall Financial Health Score."""

    module: str
    score: float = Field(ge=0.0, le=100.0)
    weight: float = Field(ge=0.0, le=1.0)
    signal_summary: str


class OverallHealthScoreResponse(BaseModel):
    """Combined 0-100 platform health score across Market, Fraud, Risk, and Business."""

    overall_score: float = Field(ge=0.0, le=100.0)
    status_band: Literal["Strong", "Moderate", "Elevated Risk"]
    breakdown: List[HealthScoreBreakdownItem]
    computed_at: str
    disclaimer: str = Field(default=PHASE6_DISCLAIMER)


class ModelFeatureImportanceItem(BaseModel):
    """Feature attribution metric for global model explainability charts."""

    feature: str
    mean_abs_shap: float
    importance_pct: float
    plain_english: str


class ModelExplainabilitySummary(BaseModel):
    """Explainability summary and evaluation metrics for a trained model."""

    module: str
    model_name: str
    dataset_source: str
    plain_english_overview: str
    metrics: Dict[str, Any]
    features: List[ModelFeatureImportanceItem]


class ExplainabilityResponse(BaseModel):
    """Combined Fraud + Credit Risk explainability payload."""

    fraud_model: ModelExplainabilitySummary
    credit_risk_model: ModelExplainabilitySummary
    disclaimer: str = Field(default=PHASE6_DISCLAIMER)


class ReportSeriesPoint(BaseModel):
    """Generic numeric chart point embedded in CSV/PDF exports."""

    label: str
    value: float


class ReportExportRequest(BaseModel):
    """Payload to export CSV or PDF reports for any FinSight AI module."""

    module_name: str = Field(default="Dashboard", max_length=60)
    format: Literal["csv", "pdf"] = "pdf"
    title: str = Field(default="FinSight AI Analysis Report", max_length=160)
    summary_metrics: Dict[str, Any] = Field(default_factory=dict)
    chart_points: List[ReportSeriesPoint] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)

    model_config = {
        "json_schema_extra": {
            "example": {
                "module_name": "Fraud Detection",
                "format": "pdf",
                "title": "FinSight AI Fraud Screening Report",
                "summary_metrics": {"Risk Score": 93.8, "Flagged": True, "Model": "XGB+IF+AE"},
                "chart_points": [
                    {"label": "distance_km", "value": 4.92},
                    {"label": "txns_24h", "value": 1.84},
                    {"label": "amount", "value": 1.31},
                ],
                "notes": ["HIGH_AMOUNT_OUTLIER", "UNUSUAL_DISTANCE_KM"],
            }
        }
    }

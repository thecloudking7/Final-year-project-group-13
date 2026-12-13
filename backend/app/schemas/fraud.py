"""Fraud detection request and response schemas."""

from typing import Dict, List
from pydantic import BaseModel, Field

from backend.app.schemas.common import DisclaimerMixin


class FraudPredictRequest(BaseModel):
    """Transaction payload aligned with Kaggle Credit Card Fraud feature schema."""

    transaction_id: str = Field(default="TXN-0001", max_length=64)
    amount: float = Field(..., ge=0.0, description="Transaction amount in USD.")
    time_seconds: float = Field(
        default=0.0,
        ge=0.0,
        description="Seconds elapsed since first transaction in dataset window.",
    )
    pca_features: Dict[str, float] = Field(
        default_factory=dict,
        description="Optional PCA features V1..V28 from Kaggle creditcard.csv.",
    )


class ShapContribution(BaseModel):
    """Single feature attribution value from SHAP explainability."""

    feature: str
    shap_value: float


class FraudPredictResponse(DisclaimerMixin):
    """Fraud prediction result with probability and SHAP explanations."""

    transaction_id: str
    fraud_probability: float = Field(ge=0.0, le=1.0)
    is_flagged: bool
    risk_band: str
    top_shap_factors: List[ShapContribution]


FRAUD_DISCLAIMER = "Predictions are informational, not financial advice."


class FraudScoreRequest(BaseModel):
    """Transaction scoring payload for the Phase 2 ensemble fraud detector."""

    transaction_id: str = Field(default="TXN-2048", max_length=64)
    amount: float = Field(..., ge=0.0, description="Transaction amount in USD.")
    hour: int = Field(..., ge=0, le=23, description="Hour of day (0-23).")
    distance_km: float = Field(..., ge=0.0, description="Distance from home location in km.")
    txns_24h: int = Field(..., ge=0, description="Number of transactions in the last 24 hours.")

    model_config = {
        "json_schema_extra": {
            "example": {
                "transaction_id": "TXN-9042",
                "amount": 2450.0,
                "hour": 2,
                "distance_km": 420.0,
                "txns_24h": 11,
            }
        }
    }


class FraudScoreResponse(BaseModel):
    """Ensemble fraud scoring response with 0-100 risk score, reasons, and SHAP features."""

    transaction_id: str
    risk_score: float = Field(ge=0.0, le=100.0)
    flag: bool
    reason_codes: List[str]
    top_shap_features: List[ShapContribution]
    model_breakdown: Dict[str, float]
    model_status: str
    disclaimer: str = Field(default=FRAUD_DISCLAIMER)


class FraudAlertItem(BaseModel):
    """Single persisted flagged fraud transaction record."""

    id: int
    transaction_id: str
    amount: float
    hour: int
    distance_km: float
    txns_24h: int
    risk_score: float
    flag: bool
    reason_codes: List[str]
    created_by: str
    created_at: str


class FraudAlertsResponse(BaseModel):
    """Latest flagged transactions list with informational disclaimer."""

    alerts: List[FraudAlertItem]
    total: int
    disclaimer: str = Field(default=FRAUD_DISCLAIMER)

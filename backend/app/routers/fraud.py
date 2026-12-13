"""Fraud detection router."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import require_analyst_or_admin
from backend.app.models.user import User
from backend.app.schemas.fraud import (
    FraudAlertsResponse,
    FraudPredictRequest,
    FraudPredictResponse,
    FraudScoreRequest,
    FraudScoreResponse,
)
from backend.app.services.fraud_service import (
    list_fraud_alerts,
    predict_fraud,
    score_transaction,
)

# Existing v1 router preserved for backward compatibility
router = APIRouter(prefix="/fraud", tags=["Fraud Detection"])

# Phase 2 router mounted at /api/fraud
api_fraud_router = APIRouter(prefix="/fraud", tags=["Fraud Detection"])


@router.post(
    "/predict",
    response_model=FraudPredictResponse,
    summary="Score transaction fraud probability with SHAP attribution (v1)",
)
def predict_transaction_fraud(
    payload: FraudPredictRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> FraudPredictResponse:
    """Evaluate a financial transaction and return fraud probability + SHAP drivers."""
    return predict_fraud(payload)


@api_fraud_router.post(
    "/score",
    response_model=FraudScoreResponse,
    summary="Score a transaction using Isolation Forest + XGBoost + Autoencoder",
)
def score_transaction_fraud(
    payload: FraudScoreRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
) -> FraudScoreResponse:
    """Score a transaction (0-100), explain via SHAP, and persist flagged alerts."""
    return score_transaction(payload=payload, db=db, actor_email=current_user.email)


@api_fraud_router.get(
    "/alerts",
    response_model=FraudAlertsResponse,
    summary="Retrieve latest flagged fraud transactions",
)
def get_fraud_alerts(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_analyst_or_admin),
) -> FraudAlertsResponse:
    """Return the latest flagged fraud transactions for Analyst and Admin users."""
    return list_fraud_alerts(db=db, limit=limit)

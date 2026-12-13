"""Fraud detection service (Phase 1 scaffold + Phase 2 ensemble inference)."""

from functools import lru_cache
import json
import math
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
import shap
import torch
from sqlalchemy.orm import Session

from backend.app.models.fraud_alert import FraudAlert
from backend.app.schemas.fraud import (
    FRAUD_DISCLAIMER,
    FraudAlertItem,
    FraudAlertsResponse,
    FraudPredictRequest,
    FraudPredictResponse,
    FraudScoreRequest,
    FraudScoreResponse,
    ShapContribution,
)
from backend.app.services.model_loader import model_registry
from ml.fraud.train_fraud import (
    FEATURE_COLUMNS,
    FraudAutoencoder,
    compute_ensemble_scores,
)


@lru_cache(maxsize=1)
def _load_trained_fraud_bundle() -> Optional[Dict[str, Any]]:
    """Load persisted Isolation Forest, XGBoost, PyTorch Autoencoder, and SHAP explainer."""
    ensemble_path = model_registry.get_artifact_path("fraud")
    ae_path = model_registry.get_artifact_path("fraud_autoencoder")
    if not ensemble_path or not ae_path:
        return None

    bundle = joblib.load(ensemble_path)
    ae_checkpoint = torch.load(ae_path, map_location="cpu", weights_only=True)
    autoencoder = FraudAutoencoder(input_dim=int(ae_checkpoint["input_dim"]))
    autoencoder.load_state_dict(ae_checkpoint["state_dict"])
    autoencoder.eval()

    explainer = shap.TreeExplainer(bundle["xgb_model"])
    return {
        **bundle,
        "autoencoder": autoencoder,
        "explainer": explainer,
    }


def predict_fraud(payload: FraudPredictRequest) -> FraudPredictResponse:
    """Legacy Phase 1 endpoint preserved for API stability."""
    artifact = model_registry.get_artifact_path("fraud")
    model_status = "trained_artifact" if artifact else "scaffold_stub"

    v14 = payload.pca_features.get("V14", 0.0)
    v17 = payload.pca_features.get("V17", 0.0)
    v12 = payload.pca_features.get("V12", 0.0)
    amount_signal = min(payload.amount / 2500.0, 1.5)

    raw_logit = -2.4 + 1.15 * amount_signal - 0.65 * v14 - 0.45 * v17 - 0.35 * v12
    probability = round(1.0 / (1.0 + math.exp(-raw_logit)), 4)

    is_flagged = probability >= 0.5
    if probability >= 0.75:
        risk_band = "high"
    elif probability >= 0.4:
        risk_band = "medium"
    else:
        risk_band = "low"

    contributions: List[ShapContribution] = [
        ShapContribution(feature="Amount", shap_value=round(1.15 * amount_signal, 4)),
        ShapContribution(feature="V14", shap_value=round(-0.65 * v14, 4)),
        ShapContribution(feature="V17", shap_value=round(-0.45 * v17, 4)),
        ShapContribution(feature="V12", shap_value=round(-0.35 * v12, 4)),
        ShapContribution(
            feature="Time",
            shap_value=round(min(payload.time_seconds / 172800.0, 0.2), 4),
        ),
    ]
    contributions.sort(key=lambda item: abs(item.shap_value), reverse=True)

    return FraudPredictResponse(
        model_status=model_status,
        transaction_id=payload.transaction_id,
        fraud_probability=probability,
        is_flagged=is_flagged,
        risk_band=risk_band,
        top_shap_factors=contributions,
    )


def _derive_reason_codes(
    payload: FraudScoreRequest,
    if_score: float,
    ae_score: float,
    xgb_score: float,
) -> List[str]:
    """Generate human-readable risk reason codes from transaction features and model signals."""
    reasons: List[str] = []
    if payload.amount >= 500.0:
        reasons.append("HIGH_AMOUNT_OUTLIER")
    if payload.hour <= 5 or payload.hour >= 22:
        reasons.append("ODD_HOUR_ACTIVITY")
    if payload.distance_km >= 100.0:
        reasons.append("UNUSUAL_DISTANCE_KM")
    if payload.txns_24h >= 6:
        reasons.append("VELOCITY_BURST_24H")
    if if_score >= 0.65:
        reasons.append("ISOLATION_FOREST_ANOMALY")
    if ae_score >= 0.65:
        reasons.append("AUTOENCODER_RECON_SPIKE")
    if xgb_score >= 0.65 and "HIGH_AMOUNT_OUTLIER" not in reasons:
        reasons.append("SUPERVISED_FRAUD_PATTERN")
    if not reasons:
        reasons.append("BASELINE_LOW_RISK_PROFILE")
    return reasons


def _score_with_bundle(
    payload: FraudScoreRequest,
    bundle: Dict[str, Any],
) -> Tuple[float, Dict[str, float], List[ShapContribution]]:
    """Run Isolation Forest, XGBoost, PyTorch Autoencoder, and SHAP TreeExplainer."""
    features_df = pd.DataFrame(
        [
            {
                "amount": float(payload.amount),
                "hour": int(payload.hour),
                "distance_km": float(payload.distance_km),
                "txns_24h": int(payload.txns_24h),
            }
        ],
        columns=bundle.get("feature_columns", FEATURE_COLUMNS),
    )

    X_scaled = bundle["scaler"].transform(features_df)
    xgb_probs = bundle["xgb_model"].predict_proba(features_df)[:, 1]
    if_raw = bundle["iso_forest"].decision_function(X_scaled)

    with torch.no_grad():
        tensor_x = torch.tensor(X_scaled, dtype=torch.float32)
        recon = bundle["autoencoder"](tensor_x)
        ae_mse = torch.mean((recon - tensor_x) ** 2, dim=1).numpy()

    risk_scores, if_probs, ae_probs = compute_ensemble_scores(
        xgb_probs, if_raw, ae_mse, bundle["calibration"]
    )

    shap_values = bundle["explainer"].shap_values(features_df)
    if isinstance(shap_values, list):
        row_shap = shap_values[-1][0]
    else:
        row_shap = shap_values[0]

    top_shap = [
        ShapContribution(feature=col, shap_value=round(float(val), 4))
        for col, val in zip(features_df.columns, row_shap)
    ]
    top_shap.sort(key=lambda item: abs(item.shap_value), reverse=True)

    breakdown = {
        "xgboost": round(float(xgb_probs[0]) * 100.0, 2),
        "isolation_forest": round(float(if_probs[0]) * 100.0, 2),
        "autoencoder": round(float(ae_probs[0]) * 100.0, 2),
    }
    return round(float(risk_scores[0]), 2), breakdown, top_shap


def _score_fallback(
    payload: FraudScoreRequest,
) -> Tuple[float, Dict[str, float], List[ShapContribution]]:
    """Fallback scorer when trained artifacts are unavailable."""
    amt = min(payload.amount / 1500.0, 1.0)
    dist = min(payload.distance_km / 400.0, 1.0)
    vel = min(payload.txns_24h / 12.0, 1.0)
    hr = 1.0 if (payload.hour <= 5 or payload.hour >= 22) else 0.15

    raw = (0.35 * amt + 0.30 * dist + 0.25 * vel + 0.10 * hr) * 100.0
    risk_score = round(min(100.0, max(0.0, raw)), 2)
    breakdown = {
        "xgboost": risk_score,
        "isolation_forest": risk_score,
        "autoencoder": risk_score,
    }
    top_shap = sorted(
        [
            ShapContribution(feature="amount", shap_value=round(amt * 1.4, 4)),
            ShapContribution(feature="distance_km", shap_value=round(dist * 1.2, 4)),
            ShapContribution(feature="txns_24h", shap_value=round(vel * 1.0, 4)),
            ShapContribution(feature="hour", shap_value=round(hr * 0.6, 4)),
        ],
        key=lambda item: abs(item.shap_value),
        reverse=True,
    )
    return risk_score, breakdown, top_shap


def score_transaction(
    payload: FraudScoreRequest,
    db: Session,
    actor_email: str,
) -> FraudScoreResponse:
    """Score a transaction with the Phase 2 ensemble, compute SHAP, and store alerts."""
    bundle = _load_trained_fraud_bundle()
    if bundle is not None:
        risk_score, breakdown, top_shap = _score_with_bundle(payload, bundle)
        model_status = "trained_artifact"
    else:
        risk_score, breakdown, top_shap = _score_fallback(payload)
        model_status = "scaffold_stub"

    flag = risk_score > 65.0
    reasons = _derive_reason_codes(
        payload,
        if_score=breakdown["isolation_forest"] / 100.0,
        ae_score=breakdown["autoencoder"] / 100.0,
        xgb_score=breakdown["xgboost"] / 100.0,
    )

    if flag:
        alert = FraudAlert(
            transaction_id=payload.transaction_id,
            amount=float(payload.amount),
            hour=int(payload.hour),
            distance_km=float(payload.distance_km),
            txns_24h=int(payload.txns_24h),
            risk_score=risk_score,
            flag=True,
            reason_codes_json=json.dumps(reasons),
            created_by=actor_email,
        )
        db.add(alert)
        db.commit()

    return FraudScoreResponse(
        transaction_id=payload.transaction_id,
        risk_score=risk_score,
        flag=flag,
        reason_codes=reasons,
        top_shap_features=top_shap,
        model_breakdown=breakdown,
        model_status=model_status,
        disclaimer=FRAUD_DISCLAIMER,
    )


def list_fraud_alerts(db: Session, limit: int = 50) -> FraudAlertsResponse:
    """Return latest flagged fraud transactions stored in the database."""
    rows = (
        db.query(FraudAlert)
        .filter(FraudAlert.flag.is_(True))
        .order_by(FraudAlert.created_at.desc(), FraudAlert.id.desc())
        .limit(limit)
        .all()
    )

    items = [
        FraudAlertItem(
            id=row.id,
            transaction_id=row.transaction_id,
            amount=row.amount,
            hour=row.hour,
            distance_km=row.distance_km,
            txns_24h=row.txns_24h,
            risk_score=row.risk_score,
            flag=row.flag,
            reason_codes=json.loads(row.reason_codes_json or "[]"),
            created_by=row.created_by,
            created_at=row.created_at.isoformat(),
        )
        for row in rows
    ]

    return FraudAlertsResponse(
        alerts=items,
        total=len(items),
        disclaimer=FRAUD_DISCLAIMER,
    )

"""Portfolio and credit risk assessment service (Phase 1 v1 + Phase 4 ML/Quant)."""

from functools import lru_cache
import math
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
import shap

from backend.app.schemas.risk import (
    CreditRiskRequest,
    CreditRiskResponse,
    CreditShapReason,
    DrawdownPoint,
    MonteCarloPoint,
    PortfolioRiskRequest,
    PortfolioRiskResponse,
    RISK_DISCLAIMER,
    RiskAssessRequest,
    RiskAssessResponse,
    RiskFactorContribution,
    StressScenarioResult,
)
from backend.app.services.model_loader import model_registry
from ml.risk.portfolio_risk import compute_portfolio_risk_metrics
from ml.risk.train_risk import CREDIT_FEATURES

_FEATURE_REASON_MAP: Dict[str, tuple[str, str]] = {
    "debt_ratio": ("HIGH_DEBT_TO_INCOME_RATIO", "HEALTHY_DEBT_TO_INCOME_RATIO"),
    "late_payments": ("RECENT_LATE_PAYMENTS", "CLEAN_PAYMENT_HISTORY"),
    "credit_history_years": ("THIN_CREDIT_HISTORY", "ESTABLISHED_CREDIT_HISTORY"),
    "income": ("INCOME_CAPACITY_PRESSURE", "STRONG_INCOME_COVERAGE"),
    "age": ("BORROWER_AGE_RISK_FACTOR", "MATURE_BORROWER_PROFILE"),
}


@lru_cache(maxsize=1)
def _load_credit_bundle() -> Optional[Dict[str, Any]]:
    """Load persisted credit risk classifier bundle from /ml/artifacts."""
    artifact_path = model_registry.get_artifact_path("risk")
    if artifact_path is None:
        return None
    bundle = joblib.load(artifact_path)
    explainer = shap.TreeExplainer(bundle["shap_tree_model"])
    return {**bundle, "explainer": explainer}


def assess_risk(payload: RiskAssessRequest) -> RiskAssessResponse:
    """Legacy Phase 1 endpoint preserved for API stability."""
    artifact = model_registry.get_artifact_path("risk")
    model_status = "trained_artifact" if artifact else "scaffold_stub"

    total_weight = sum(pos.weight for pos in payload.positions) or 1.0
    normalized_vol = sum(
        (pos.weight / total_weight) * pos.annual_volatility for pos in payload.positions
    )

    z_score = 2.326 if payload.confidence_level >= 0.99 else 1.645
    daily_vol = normalized_vol / math.sqrt(252.0)
    var_usd = round(payload.portfolio_value_usd * daily_vol * z_score, 2)

    hhi = sum((pos.weight / total_weight) ** 2 for pos in payload.positions)
    concentration_penalty = round(hhi * 30.0, 2)
    vol_component = round(min(normalized_vol * 100.0, 50.0), 2)
    leverage_component = round(min(payload.debt_to_income_ratio * 25.0, 25.0), 2)

    overall_score = round(
        min(100.0, max(0.0, vol_component + concentration_penalty + leverage_component)),
        2,
    )

    if overall_score >= 65.0:
        risk_tier = "high"
    elif overall_score >= 35.0:
        risk_tier = "moderate"
    else:
        risk_tier = "low"

    sharpe = round((0.08 - 0.04) / max(normalized_vol, 0.01), 3)

    breakdown: List[RiskFactorContribution] = [
        RiskFactorContribution(factor="Portfolio Volatility", impact_score=vol_component),
        RiskFactorContribution(factor="Position Concentration (HHI)", impact_score=concentration_penalty),
        RiskFactorContribution(factor="Debt-to-Income Leverage", impact_score=leverage_component),
    ]

    return RiskAssessResponse(
        model_status=model_status,
        disclaimer=RISK_DISCLAIMER,
        portfolio_name=payload.portfolio_name,
        overall_risk_score=overall_score,
        risk_tier=risk_tier,
        value_at_risk_usd=var_usd,
        estimated_annual_volatility=round(normalized_vol, 4),
        estimated_sharpe_ratio=sharpe,
        factor_breakdown=breakdown,
    )


def score_credit_risk(payload: CreditRiskRequest) -> CreditRiskResponse:
    """Predict default probability, risk band (Low/Medium/High), and SHAP reason codes."""
    bundle = _load_credit_bundle()
    row_df = pd.DataFrame(
        [
            {
                "income": float(payload.income),
                "age": int(payload.age),
                "debt_ratio": float(payload.debt_ratio),
                "credit_history_years": float(payload.credit_history_years),
                "late_payments": int(payload.late_payments),
            }
        ],
        columns=CREDIT_FEATURES,
    )

    if bundle is not None:
        model_status = "trained_artifact"
        model_used = str(bundle["model_name"])
        prob = float(bundle["model"].predict_proba(row_df)[0, 1])

        shap_vals = bundle["explainer"].shap_values(row_df)
        if isinstance(shap_vals, list):
            # Binary RandomForest returns list [class_0, class_1]
            row_shap = np.asarray(shap_vals[-1])[0]
        else:
            arr = np.asarray(shap_vals)
            # Some shap versions return (1, n_features, 2) for binary classifiers
            row_shap = arr[0, :, 1] if arr.ndim == 3 else arr[0]

        shap_pairs = [
            (col, float(val)) for col, val in zip(CREDIT_FEATURES, row_shap)
        ]
    else:
        model_status = "scaffold_stub"
        model_used = "HeuristicFallback"
        logit = (
            -2.8
            + 3.0 * (payload.debt_ratio - 0.35)
            + 0.7 * payload.late_payments
            - 0.07 * payload.credit_history_years
            - 0.00001 * (payload.income - 55000.0)
        )
        prob = float(1.0 / (1.0 + math.exp(-logit)))
        shap_pairs = [
            ("debt_ratio", round((payload.debt_ratio - 0.35) * 2.5, 4)),
            ("late_payments", round(payload.late_payments * 0.65, 4)),
            ("credit_history_years", round(-payload.credit_history_years * 0.05, 4)),
            ("income", round(-(payload.income - 55000.0) * 0.00001, 4)),
            ("age", round(-(payload.age - 35) * 0.01, 4)),
        ]

    prob = round(min(1.0, max(0.0, prob)), 4)
    if prob >= 0.65:
        risk_band = "High"
    elif prob >= 0.30:
        risk_band = "Medium"
    else:
        risk_band = "Low"

    shap_pairs.sort(key=lambda pair: abs(pair[1]), reverse=True)
    top_reasons: List[CreditShapReason] = []
    reason_codes: List[str] = []

    for feat, val in shap_pairs:
        pos_code, neg_code = _FEATURE_REASON_MAP.get(
            feat, (f"{feat.upper()}_RISK", f"{feat.upper()}_MITIGANT")
        )
        code = pos_code if val >= 0 else neg_code
        top_reasons.append(
            CreditShapReason(feature=feat, shap_value=round(val, 4), reason_code=code)
        )
        if len(reason_codes) < 3:
            reason_codes.append(code)

    return CreditRiskResponse(
        applicant_id=payload.applicant_id,
        default_probability=prob,
        risk_band=risk_band,
        reason_codes=reason_codes,
        top_shap_reasons=top_reasons,
        model_used=model_used,
        model_status=model_status,
        disclaimer=RISK_DISCLAIMER,
    )


def analyze_portfolio_risk(payload: PortfolioRiskRequest) -> PortfolioRiskResponse:
    """Evaluate portfolio VaR, CVaR, drawdown, Monte Carlo, and stress tests."""
    positions = [(pos.symbol, pos.weight) for pos in payload.positions]
    metrics = compute_portfolio_risk_metrics(
        positions=positions,
        portfolio_value=payload.portfolio_value,
    )

    return PortfolioRiskResponse(
        portfolio_name=payload.portfolio_name,
        portfolio_value=payload.portfolio_value,
        annual_volatility_pct=float(metrics["annual_volatility_pct"]),  # type: ignore[arg-type]
        sharpe_ratio=float(metrics["sharpe_ratio"]),  # type: ignore[arg-type]
        max_drawdown_pct=float(metrics["max_drawdown_pct"]),  # type: ignore[arg-type]
        var_95=float(metrics["var_95"]),  # type: ignore[arg-type]
        cvar_95=float(metrics["cvar_95"]),  # type: ignore[arg-type]
        var_99=float(metrics["var_99"]),  # type: ignore[arg-type]
        cvar_99=float(metrics["cvar_99"]),  # type: ignore[arg-type]
        monte_carlo=[MonteCarloPoint(**pt) for pt in metrics["monte_carlo"]],  # type: ignore[arg-type]
        drawdown_series=[DrawdownPoint(**pt) for pt in metrics["drawdown_series"]],  # type: ignore[arg-type]
        stress_tests=[StressScenarioResult(**st) for st in metrics["stress_tests"]],  # type: ignore[arg-type]
        data_source=str(metrics["data_source"]),
        disclaimer=RISK_DISCLAIMER,
    )

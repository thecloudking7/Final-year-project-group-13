"""Phase 4 Credit Risk Training & Comparison Pipeline.

Trains a class-balanced LightGBM classifier (with HistGradientBoosting fallback
if lightgbm is unavailable) and compares it against a balanced Random Forest
classifier on public credit data (ml/data/credit_risk.csv) or a realistic
synthetic applicant dataset (income, age, debt_ratio, credit_history_years,
late_payments, default).

Reports ROC-AUC, precision, and recall for both models and persists the winning
model and SHAP-ready artifact bundle to /ml/artifacts.

Disclaimer: Predictions are informational, not financial advice.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

from ml.common.data_utils import ensure_artifacts_dir, validate_required_columns

CREDIT_FEATURES: List[str] = [
    "income",
    "age",
    "debt_ratio",
    "credit_history_years",
    "late_payments",
]
DEFAULT_CREDIT_CSV = Path(__file__).resolve().parents[1] / "data" / "credit_risk.csv"


def generate_synthetic_credit_dataset(
    n_samples: int = 10000,
    random_state: int = 42,
) -> pd.DataFrame:
    """Generate realistic applicant credit profiles with ~12% imbalanced default rate."""
    rng = np.random.default_rng(random_state)

    income = np.clip(rng.lognormal(mean=10.9, sigma=0.55, size=n_samples), 18000.0, 350000.0)
    age = np.clip(rng.normal(loc=38.0, scale=11.0, size=n_samples), 21, 74).astype(int)
    debt_ratio = np.clip(rng.beta(a=2.0, b=4.5, size=n_samples) * 1.15, 0.02, 1.10)
    credit_history_years = np.clip(
        (age - 19) * rng.uniform(0.25, 0.85, size=n_samples), 0.5, 45.0
    )
    late_payments = rng.poisson(lam=0.55 + 1.4 * debt_ratio, size=n_samples)

    # Underlying default log-odds combining DTI, late payments, thin history, income
    logit = (
        -3.15
        + 3.1 * (debt_ratio - 0.35)
        + 0.72 * late_payments
        - 0.075 * credit_history_years
        - 0.000012 * (income - 55000.0)
        - 0.018 * (age - 35)
        + rng.normal(0.0, 0.45, size=n_samples)
    )
    probs = 1.0 / (1.0 + np.exp(-logit))
    default_flag = (rng.uniform(0.0, 1.0, size=n_samples) < probs).astype(int)

    return pd.DataFrame(
        {
            "income": np.round(income, 2),
            "age": age,
            "debt_ratio": np.round(debt_ratio, 4),
            "credit_history_years": np.round(credit_history_years, 1),
            "late_payments": late_payments.astype(int),
            "default": default_flag,
        }
    )


def load_credit_dataset(csv_path: Path = DEFAULT_CREDIT_CSV) -> Tuple[pd.DataFrame, str]:
    """Load public credit dataset CSV if present, otherwise generate synthetic data."""
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        validate_required_columns(df, CREDIT_FEATURES + ["default"])
        if len(df) > 20000:
            df = df.sample(n=20000, random_state=42).reset_index(drop=True)
        return df[CREDIT_FEATURES + ["default"]].dropna().reset_index(drop=True), "public_csv"

    return generate_synthetic_credit_dataset(), "synthetic_credit_data"


def _build_lightgbm_or_histgb(pos_weight: float) -> Tuple[Any, str]:
    """Build LightGBM classifier with automatic HistGradientBoosting fallback."""
    try:
        from lightgbm import LGBMClassifier  # type: ignore

        model = LGBMClassifier(
            n_estimators=180,
            learning_rate=0.05,
            num_leaves=31,
            scale_pos_weight=pos_weight,
            random_state=42,
            verbose=-1,
        )
        return model, "LightGBM"
    except ImportError:
        model = HistGradientBoostingClassifier(
            max_iter=180,
            learning_rate=0.05,
            max_leaf_nodes=31,
            class_weight="balanced",
            random_state=42,
        )
        return model, "HistGradientBoosting (LGBM fallback)"


def train_credit_risk_models(csv_path: Path = DEFAULT_CREDIT_CSV) -> Dict[str, Any]:
    """Train and compare LightGBM (or fallback) vs Random Forest on credit risk data."""
    t0 = time.perf_counter()
    df, data_source = load_credit_dataset(csv_path)

    X = df[CREDIT_FEATURES]
    y = df["default"].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    neg = int((y_train == 0).sum())
    pos = max(int((y_train == 1).sum()), 1)
    pos_weight = float(neg / pos)

    gb_model, gb_label = _build_lightgbm_or_histgb(pos_weight)
    rf_model = RandomForestClassifier(
        n_estimators=160,
        max_depth=10,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )

    candidates = {
        gb_label: gb_model,
        "RandomForest": rf_model,
    }

    comparison: Dict[str, Dict[str, float]] = {}
    trained_models: Dict[str, Any] = {}

    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        probs = clf.predict_proba(X_test)[:, 1]
        preds = (probs >= 0.50).astype(int)
        comparison[name] = {
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        }
        trained_models[name] = clf

    best_name = max(comparison.keys(), key=lambda k: comparison[k]["roc_auc"])
    best_model = trained_models[best_name]

    # Retain Random Forest reference alongside best model for reliable TreeExplainer SHAP
    shap_tree_model = rf_model

    elapsed = round(time.perf_counter() - t0, 2)
    print("=== FinSight AI Credit Risk Model Comparison ===")
    print(f"Dataset: {data_source} ({len(X_train)} train / {len(X_test)} test, default={y.mean():.2%})")
    for name, m in comparison.items():
        print(
            f"  - {name:<34} ROC-AUC={m['roc_auc']:.4f} "
            f"Precision={m['precision']:.4f} Recall={m['recall']:.4f}"
        )
    print(f"Selected Best Model: {best_name} ({elapsed}s)")

    artifacts_dir = ensure_artifacts_dir()
    model_path = artifacts_dir / "risk_credit_model.joblib"
    metrics_path = artifacts_dir / "risk_metrics.json"

    joblib.dump(
        {
            "model": best_model,
            "model_name": best_name,
            "shap_tree_model": shap_tree_model,
            "feature_columns": CREDIT_FEATURES,
            "background_sample": X_train.iloc[:100].copy(),
        },
        model_path,
    )

    metrics_payload = {
        "dataset_source": data_source,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "default_rate": round(float(y.mean()), 4),
        "best_model": best_name,
        "models": comparison,
        "training_seconds": elapsed,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": "Predictions are informational, not financial advice.",
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    return metrics_payload


if __name__ == "__main__":
    train_credit_risk_models()

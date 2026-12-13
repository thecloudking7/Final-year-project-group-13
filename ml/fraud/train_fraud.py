"""Phase 2 Fraud Detection Training Pipeline.

Trains a three-model fraud ensemble on a 10% stratified sample of the Kaggle
Credit Card Fraud dataset (if ml/data/creditcard.csv is present) or a realistic
synthetic transaction dataset (~1% fraud rate):
1. Isolation Forest (unsupervised anomaly detector)
2. XGBoost Classifier (class-weighted supervised model)
3. PyTorch Autoencoder (reconstruction-error anomaly detector)

Combines all three outputs into a 0-100 risk_score, prints Precision, Recall,
F1, and ROC-AUC, and saves artifacts to /ml/artifacts.

Disclaimer: Predictions are informational, not financial advice.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import RobustScaler
from torch.utils.data import DataLoader, TensorDataset
from xgboost import XGBClassifier

from ml.common.data_utils import ensure_artifacts_dir

FEATURE_COLUMNS: List[str] = ["amount", "hour", "distance_km", "txns_24h"]
DEFAULT_KAGGLE_PATH = Path(__file__).resolve().parents[1] / "data" / "creditcard.csv"


class FraudAutoencoder(nn.Module):
    """Compact symmetric PyTorch autoencoder for transaction anomaly detection."""

    def __init__(self, input_dim: int = 4) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 8),
            nn.ReLU(),
            nn.Linear(8, 3),
            nn.ReLU(),
        )
        self.decoder = nn.Sequential(
            nn.Linear(3, 8),
            nn.ReLU(),
            nn.Linear(8, input_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decoder(self.encoder(x))


def generate_synthetic_fraud_dataset(
    n_samples: int = 12000,
    fraud_rate: float = 0.01,
    random_state: int = 42,
) -> pd.DataFrame:
    """Generate realistic synthetic transactions with ~1% fraud prevalence."""
    rng = np.random.default_rng(random_state)
    n_fraud = max(1, int(n_samples * fraud_rate))
    n_legit = n_samples - n_fraud

    # Legitimate transactions: moderate amount, daytime hours, local distance, low velocity
    legit_amount = np.clip(rng.lognormal(mean=4.0, sigma=0.85, size=n_legit), 1.0, 2500.0)
    legit_hour = rng.choice(np.arange(24), size=n_legit, p=_hour_distribution(fraud=False))
    legit_distance = np.clip(rng.exponential(scale=14.0, size=n_legit), 0.1, 180.0)
    legit_txns = np.clip(rng.poisson(lam=2.4, size=n_legit) + 1, 1, 14)

    # Fraudulent transactions: higher amounts, late-night bias, long distance, velocity bursts
    fraud_amount = np.clip(rng.lognormal(mean=6.5, sigma=0.75, size=n_fraud), 120.0, 12000.0)
    fraud_hour = rng.choice(np.arange(24), size=n_fraud, p=_hour_distribution(fraud=True))
    fraud_distance = np.clip(rng.exponential(scale=280.0, size=n_fraud) + 45.0, 10.0, 3500.0)
    fraud_txns = np.clip(rng.poisson(lam=9.5, size=n_fraud) + 3, 2, 40)

    df_legit = pd.DataFrame(
        {
            "amount": np.round(legit_amount, 2),
            "hour": legit_hour.astype(int),
            "distance_km": np.round(legit_distance, 2),
            "txns_24h": legit_txns.astype(int),
            "is_fraud": 0,
        }
    )
    df_fraud = pd.DataFrame(
        {
            "amount": np.round(fraud_amount, 2),
            "hour": fraud_hour.astype(int),
            "distance_km": np.round(fraud_distance, 2),
            "txns_24h": fraud_txns.astype(int),
            "is_fraud": 1,
        }
    )

    combined = pd.concat([df_legit, df_fraud], ignore_index=True)
    return combined.sample(frac=1.0, random_state=random_state).reset_index(drop=True)


def _hour_distribution(fraud: bool) -> np.ndarray:
    """Return normalized 24-hour probability weights."""
    if not fraud:
        weights = np.array(
            [1, 1, 1, 1, 1, 2, 4, 6, 8, 9, 9, 9, 9, 9, 8, 8, 8, 8, 7, 6, 5, 4, 2, 1],
            dtype=float,
        )
    else:
        weights = np.array(
            [9, 10, 10, 9, 8, 5, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 4, 5, 6, 7, 8, 9],
            dtype=float,
        )
    return weights / weights.sum()


def load_fraud_dataset(kaggle_path: Path = DEFAULT_KAGGLE_PATH) -> Tuple[pd.DataFrame, str]:
    """Load a 10% stratified sample of Kaggle creditcard.csv or generate synthetic data."""
    if kaggle_path.exists():
        raw = pd.read_csv(kaggle_path)
        sample_df, _ = train_test_split(
            raw, train_size=0.10, stratify=raw["Class"], random_state=42
        )
        # Map Kaggle Time/Amount/PCA into unified operational feature schema
        mapped = pd.DataFrame(
            {
                "amount": sample_df["Amount"].astype(float),
                "hour": ((sample_df["Time"] / 3600.0) % 24).astype(int),
                "distance_km": np.round(
                    np.sqrt(
                        sample_df["V1"] ** 2 + sample_df["V2"] ** 2 + sample_df["V3"] ** 2
                    )
                    * 45.0,
                    2,
                ),
                "txns_24h": np.clip(
                    np.round(np.abs(sample_df["V14"]) + np.abs(sample_df["V17"]) + 1),
                    1,
                    40,
                ).astype(int),
                "is_fraud": sample_df["Class"].astype(int),
            }
        ).reset_index(drop=True)
        return mapped, "kaggle_10pct_sample"

    return generate_synthetic_fraud_dataset(), "synthetic_1pct_fraud"


def _train_autoencoder(
    X_legit_scaled: np.ndarray,
    epochs: int = 15,
    batch_size: int = 128,
) -> FraudAutoencoder:
    """Train the PyTorch FraudAutoencoder on legitimate transactions only."""
    torch.manual_seed(42)
    model = FraudAutoencoder(input_dim=X_legit_scaled.shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-2)
    criterion = nn.MSELoss()

    dataset = TensorDataset(torch.tensor(X_legit_scaled, dtype=torch.float32))
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    model.train()
    for _ in range(epochs):
        for (batch_x,) in loader:
            optimizer.zero_grad()
            recon = model(batch_x)
            loss = criterion(recon, batch_x)
            loss.backward()
            optimizer.step()

    model.eval()
    return model


def _ae_reconstruction_mse(model: FraudAutoencoder, X_scaled: np.ndarray) -> np.ndarray:
    """Compute per-row MSE reconstruction error from the PyTorch autoencoder."""
    model.eval()
    with torch.no_grad():
        tensor_x = torch.tensor(X_scaled, dtype=torch.float32)
        recon = model(tensor_x)
        mse = torch.mean((recon - tensor_x) ** 2, dim=1).numpy()
    return mse


def calibrate_minmax(values: np.ndarray, low: float, high: float) -> np.ndarray:
    """Clamp and scale values to [0, 1] using reference low/high quantiles."""
    denom = max(high - low, 1e-6)
    return np.clip((values - low) / denom, 0.0, 1.0)


def compute_ensemble_scores(
    xgb_probs: np.ndarray,
    if_raw_scores: np.ndarray,
    ae_mse: np.ndarray,
    calibration: Dict[str, float],
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Blend XGBoost, Isolation Forest, and Autoencoder into a 0-100 risk score."""
    # Higher IsolationForest anomaly_neg = more anomalous
    if_probs = calibrate_minmax(
        -if_raw_scores,
        calibration["if_low"],
        calibration["if_high"],
    )
    ae_probs = calibrate_minmax(
        ae_mse,
        calibration["ae_low"],
        calibration["ae_high"],
    )
    combined = 0.60 * xgb_probs + 0.20 * if_probs + 0.20 * ae_probs
    risk_scores = np.clip(combined * 100.0, 0.0, 100.0)
    return risk_scores, if_probs, ae_probs


def train_fraud_models(kaggle_path: Path = DEFAULT_KAGGLE_PATH) -> Dict[str, float]:
    """Train Isolation Forest, XGBoost, and PyTorch Autoencoder and persist artifacts."""
    start_time = time.perf_counter()
    df, dataset_source = load_fraud_dataset(kaggle_path)

    X = df[FEATURE_COLUMNS].copy()
    y = df["is_fraud"].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    scaler = RobustScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 1. Isolation Forest
    iso_forest = IsolationForest(
        n_estimators=150,
        contamination=float(max(y_train.mean(), 0.005)),
        random_state=42,
    )
    iso_forest.fit(X_train_scaled)

    # 2. XGBoost with class weighting for ~1% fraud imbalance
    neg_count = int((y_train == 0).sum())
    pos_count = max(int((y_train == 1).sum()), 1)
    scale_pos_weight = float(neg_count / pos_count)

    xgb_model = XGBClassifier(
        n_estimators=160,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.9,
        colsample_bytree=0.9,
        scale_pos_weight=scale_pos_weight,
        eval_metric="aucpr",
        random_state=42,
    )
    xgb_model.fit(X_train, y_train)

    # 3. PyTorch Autoencoder trained on legitimate rows
    X_legit_scaled = X_train_scaled[y_train == 0]
    autoencoder = _train_autoencoder(X_legit_scaled, epochs=15)

    # Calibration bounds from training set
    train_if_neg = -iso_forest.decision_function(X_train_scaled)
    train_ae_mse = _ae_reconstruction_mse(autoencoder, X_train_scaled)
    calibration = {
        "if_low": float(np.quantile(train_if_neg, 0.50)),
        "if_high": float(np.quantile(train_if_neg, 0.995)),
        "ae_low": float(np.quantile(train_ae_mse, 0.50)),
        "ae_high": float(np.quantile(train_ae_mse, 0.995)),
    }

    # Evaluate combined ensemble on test set (flag threshold: risk_score > 65)
    test_xgb_probs = xgb_model.predict_proba(X_test)[:, 1]
    test_if_raw = iso_forest.decision_function(X_test_scaled)
    test_ae_mse = _ae_reconstruction_mse(autoencoder, X_test_scaled)

    risk_scores, _, _ = compute_ensemble_scores(
        test_xgb_probs, test_if_raw, test_ae_mse, calibration
    )
    y_pred_flag = (risk_scores > 65.0).astype(int)

    metrics = {
        "dataset_source": dataset_source,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "fraud_rate": round(float(y.mean()), 4),
        "precision": round(float(precision_score(y_test, y_pred_flag, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred_flag, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred_flag, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, risk_scores / 100.0)), 4),
        "training_seconds": round(time.perf_counter() - start_time, 2),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    print("=== FinSight AI Fraud Ensemble Evaluation (Threshold > 65) ===")
    print(f"Dataset:   {metrics['dataset_source']} ({metrics['train_samples']} train / {metrics['test_samples']} test)")
    print(f"Precision: {metrics['precision']:.4f}")
    print(f"Recall:    {metrics['recall']:.4f}")
    print(f"F1 Score:  {metrics['f1']:.4f}")
    print(f"ROC-AUC:   {metrics['roc_auc']:.4f}")
    print(f"Elapsed:   {metrics['training_seconds']}s")

    artifacts_dir = ensure_artifacts_dir()
    ensemble_path = artifacts_dir / "fraud_ensemble.joblib"
    ae_path = artifacts_dir / "fraud_autoencoder.pt"
    metrics_path = artifacts_dir / "fraud_metrics.json"

    joblib.dump(
        {
            "scaler": scaler,
            "iso_forest": iso_forest,
            "xgb_model": xgb_model,
            "calibration": calibration,
            "feature_columns": FEATURE_COLUMNS,
        },
        ensemble_path,
    )
    torch.save(
        {
            "state_dict": autoencoder.state_dict(),
            "input_dim": len(FEATURE_COLUMNS),
        },
        ae_path,
    )
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    train_fraud_models()

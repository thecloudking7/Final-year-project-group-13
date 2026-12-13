"""Phase 5 Business Performance Training & Baseline Artifact Script.

Uses ml.business.analytics (Prophet with ARIMA/Ridge fallback + IsolationForest)
to run cleanly on sample or uploaded CSV financials.

Disclaimer: Predictions are informational, not financial advice.
"""

from pathlib import Path

import joblib
from sklearn.ensemble import IsolationForest

from ml.business.analytics import (
    generate_sample_financials_csv,
    parse_financial_file,
)
from ml.common.data_utils import ensure_artifacts_dir


def train_business_models(kpi_csv_path: Path | None = None) -> Path:
    """Fit baseline IsolationForest anomaly detector and store business artifact."""
    if kpi_csv_path is not None and kpi_csv_path.exists():
        df = parse_financial_file(kpi_csv_path.read_bytes(), kpi_csv_path.name)
    else:
        csv_bytes = generate_sample_financials_csv().encode("utf-8")
        df = parse_financial_file(csv_bytes, "sample.csv")

    anomaly_detector = IsolationForest(contamination=0.08, random_state=42)
    anomaly_detector.fit(df[["revenue", "cost", "cash_flow"]])

    artifacts_dir = ensure_artifacts_dir()
    out_path = artifacts_dir / "business_prophet.joblib"
    joblib.dump({"anomaly_detector": anomaly_detector}, out_path)
    return out_path


if __name__ == "__main__":
    artifact = train_business_models()
    print(f"Saved business baseline artifact -> {artifact}")

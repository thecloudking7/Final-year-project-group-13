"""Business Performance Analytics, Forecasting (Prophet/ARIMA/Fallback), Anomaly Detection & Insights.

Supports flexible CSV/Excel financial tables with canonical columns:
date, revenue, cost, profit, cash_flow, assets, liabilities, current_assets, current_liabilities.

Disclaimer: Predictions are informational, not financial advice.
"""

from __future__ import annotations

import io
import math
import statistics
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge

CANONICAL_COLUMNS: List[str] = [
    "date",
    "revenue",
    "cost",
    "profit",
    "cash_flow",
    "assets",
    "liabilities",
    "current_assets",
    "current_liabilities",
]

COLUMN_ALIASES: Dict[str, set[str]] = {
    "date": {"date", "period", "month", "ds", "quarter", "timestamp", "time"},
    "revenue": {"revenue", "sales", "turnover", "total_revenue", "rev", "gross_revenue"},
    "cost": {"cost", "operating_cost", "cogs", "expenses", "opex", "total_cost", "costs"},
    "profit": {"profit", "net_profit", "net_income", "earnings", "operating_profit"},
    "cash_flow": {"cash_flow", "cashflow", "operating_cash_flow", "fcf", "net_cash_flow"},
    "assets": {"assets", "total_assets"},
    "liabilities": {"liabilities", "total_liabilities", "debt", "total_debt"},
    "current_assets": {"current_assets", "short_term_assets"},
    "current_liabilities": {"current_liabilities", "short_term_liabilities"},
}

SAMPLE_FINANCIAL_ROWS: List[Dict[str, Any]] = [
    {"date": "2025-07-01", "revenue": 112000, "cost": 74000, "profit": 38000, "cash_flow": 34500, "assets": 620000, "liabilities": 240000, "current_assets": 210000, "current_liabilities": 105000},
    {"date": "2025-08-01", "revenue": 118500, "cost": 77200, "profit": 41300, "cash_flow": 37000, "assets": 635000, "liabilities": 238000, "current_assets": 218000, "current_liabilities": 106000},
    {"date": "2025-09-01", "revenue": 124000, "cost": 79500, "profit": 44500, "cash_flow": 40100, "assets": 650000, "liabilities": 235000, "current_assets": 225000, "current_liabilities": 107000},
    {"date": "2025-10-01", "revenue": 129000, "cost": 82100, "profit": 46900, "cash_flow": 42800, "assets": 668000, "liabilities": 232000, "current_assets": 232000, "current_liabilities": 108000},
    {"date": "2025-11-01", "revenue": 136500, "cost": 85000, "profit": 51500, "cash_flow": 46200, "assets": 685000, "liabilities": 230000, "current_assets": 242000, "current_liabilities": 109000},
    {"date": "2025-12-01", "revenue": 144000, "cost": 88400, "profit": 55600, "cash_flow": 49500, "assets": 704000, "liabilities": 228000, "current_assets": 250000, "current_liabilities": 110000},
    {"date": "2026-01-01", "revenue": 148000, "cost": 90200, "profit": 57800, "cash_flow": 51000, "assets": 720000, "liabilities": 225000, "current_assets": 258000, "current_liabilities": 111000},
    {"date": "2026-02-01", "revenue": 153000, "cost": 92800, "profit": 60200, "cash_flow": 53400, "assets": 738000, "liabilities": 223000, "current_assets": 266000, "current_liabilities": 112000},
    {"date": "2026-03-01", "revenue": 159500, "cost": 95100, "profit": 64400, "cash_flow": 57100, "assets": 756000, "liabilities": 220000, "current_assets": 274000, "current_liabilities": 112500},
    {"date": "2026-04-01", "revenue": 165000, "cost": 97900, "profit": 67100, "cash_flow": 59800, "assets": 775000, "liabilities": 218000, "current_assets": 284000, "current_liabilities": 113000},
    {"date": "2026-05-01", "revenue": 171000, "cost": 100500, "profit": 70500, "cash_flow": 62900, "assets": 794000, "liabilities": 215000, "current_assets": 292000, "current_liabilities": 114000},
    {"date": "2026-06-01", "revenue": 134000, "cost": 149000, "profit": -15000, "cash_flow": -18500, "assets": 780000, "liabilities": 245000, "current_assets": 250000, "current_liabilities": 138000},
    {"date": "2026-07-01", "revenue": 176500, "cost": 102000, "profit": 74500, "cash_flow": 66400, "assets": 815000, "liabilities": 222000, "current_assets": 302000, "current_liabilities": 116000},
    {"date": "2026-08-01", "revenue": 182000, "cost": 104500, "profit": 77500, "cash_flow": 69200, "assets": 838000, "liabilities": 219000, "current_assets": 312000, "current_liabilities": 117000},
    {"date": "2026-09-01", "revenue": 188500, "cost": 107000, "profit": 81500, "cash_flow": 72500, "assets": 860000, "liabilities": 216000, "current_assets": 324000, "current_liabilities": 118000},
    {"date": "2026-10-01", "revenue": 195000, "cost": 109800, "profit": 85200, "cash_flow": 76100, "assets": 884000, "liabilities": 213000, "current_assets": 336000, "current_liabilities": 119000},
    {"date": "2026-11-01", "revenue": 203000, "cost": 113200, "profit": 89800, "cash_flow": 80400, "assets": 910000, "liabilities": 210000, "current_assets": 348000, "current_liabilities": 120000},
    {"date": "2026-12-01", "revenue": 212000, "cost": 116800, "profit": 95200, "cash_flow": 85000, "assets": 938000, "liabilities": 207000, "current_assets": 362000, "current_liabilities": 121000},
]


def generate_sample_financials_csv() -> str:
    """Return a sample CSV string covering all canonical financial columns."""
    df = pd.DataFrame(SAMPLE_FINANCIAL_ROWS)
    return df.to_csv(index=False)


def _normalize_col(name: str) -> str:
    return str(name).strip().lower().replace(" ", "_").replace("-", "_")


def parse_financial_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Parse CSV or Excel bytes, auto-detect canonical columns, and validate completeness."""
    lower_name = (filename or "upload.csv").lower()
    if lower_name.endswith((".xlsx", ".xls")):
        try:
            raw_df = pd.read_excel(io.BytesIO(file_bytes))
        except ImportError as exc:
            raise ValueError(
                "Excel support requires openpyxl. Install openpyxl or upload a CSV file."
            ) from exc
        except Exception as exc:
            raise ValueError(f"Failed to parse Excel file: {exc}") from exc
    else:
        try:
            raw_df = pd.read_csv(io.BytesIO(file_bytes))
        except Exception as exc:
            raise ValueError(f"Failed to parse CSV file: {exc}") from exc

    if raw_df.empty or len(raw_df) < 3:
        raise ValueError("Uploaded financial dataset must contain at least 3 rows.")

    rename_map: Dict[str, str] = {}
    used_targets: set[str] = set()
    for orig_col in raw_df.columns:
        norm = _normalize_col(orig_col)
        for canonical, aliases in COLUMN_ALIASES.items():
            if norm in aliases and canonical not in used_targets:
                rename_map[orig_col] = canonical
                used_targets.add(canonical)
                break

    df = raw_df.rename(columns=rename_map)
    missing = [col for col in CANONICAL_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected: {', '.join(CANONICAL_COLUMNS)}. "
            f"Detected columns: {', '.join(str(c) for c in raw_df.columns)}."
        )

    df = df[CANONICAL_COLUMNS].copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if df["date"].isna().any():
        raise ValueError("Invalid date values detected in 'date' column.")

    for num_col in CANONICAL_COLUMNS[1:]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
        if df[num_col].isna().any():
            raise ValueError(f"Non-numeric or missing values found in '{num_col}' column.")

    return df.sort_values("date").reset_index(drop=True)


def compute_business_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute growth, margins, ROI, liquidity, leverage, and cash-flow trend KPIs."""
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    mom_growth = (
        ((latest["revenue"] - prev["revenue"]) / prev["revenue"]) * 100.0
        if prev["revenue"] > 0
        else 0.0
    )

    if len(df) >= 13:
        yoy_base = df.iloc[-13]["revenue"]
        yoy_growth = ((latest["revenue"] - yoy_base) / yoy_base) * 100.0 if yoy_base > 0 else 0.0
    else:
        first_rev = df.iloc[0]["revenue"]
        yoy_growth = ((latest["revenue"] - first_rev) / first_rev) * 100.0 if first_rev > 0 else 0.0

    total_rev = float(df["revenue"].sum())
    total_cost = float(df["cost"].sum())
    total_profit = float(df["profit"].sum())

    # Gross margin reflects revenue minus direct operating cost; net margin uses reported profit
    gross_margin_pct = ((total_rev - total_cost) / total_rev) * 100.0 if total_rev > 0 else 0.0
    net_margin_pct = (total_profit / total_rev) * 100.0 if total_rev > 0 else 0.0

    # Annualized ROI / ROA using average assets
    avg_assets = float(df["assets"].mean())
    periods_per_year = 12.0
    annualized_profit = float(df["profit"].mean()) * periods_per_year
    roi_pct = (annualized_profit / avg_assets) * 100.0 if avg_assets > 0 else 0.0

    # Cash flow trend slope
    cf_values = df["cash_flow"].values.astype(float)
    x_idx = np.arange(len(cf_values), dtype=float)
    cf_slope = float(np.polyfit(x_idx, cf_values, 1)[0]) if len(cf_values) > 1 else 0.0
    cf_trend = "improving" if cf_slope > 250 else ("declining" if cf_slope < -250 else "stable")

    current_ratio = (
        float(latest["current_assets"]) / float(latest["current_liabilities"])
        if latest["current_liabilities"] > 0
        else 0.0
    )
    debt_to_asset = (
        float(latest["liabilities"]) / float(latest["assets"])
        if latest["assets"] > 0
        else 0.0
    )

    return {
        "total_revenue": round(total_rev, 2),
        "total_profit": round(total_profit, 2),
        "revenue_growth_mom_pct": round(float(mom_growth), 2),
        "revenue_growth_yoy_pct": round(float(yoy_growth), 2),
        "gross_margin_pct": round(float(gross_margin_pct), 2),
        "net_margin_pct": round(float(net_margin_pct), 2),
        "roi_pct": round(float(roi_pct), 2),
        "cash_flow_latest": round(float(latest["cash_flow"]), 2),
        "cash_flow_trend": cf_trend,
        "current_ratio": round(float(current_ratio), 2),
        "debt_to_asset_ratio": round(float(debt_to_asset), 3),
    }


def _forecast_series(
    dates: pd.Series,
    values: np.ndarray,
    horizon: int = 6,
) -> Tuple[List[float], List[float], List[float], str]:
    """Forecast 6 periods using Prophet, falling back to ARIMA, then Ridge trend."""
    # 1. Try Prophet
    try:
        from prophet import Prophet  # type: ignore

        p_df = pd.DataFrame({"ds": dates, "y": values})
        model = Prophet(yearly_seasonality=len(p_df) >= 24, weekly_seasonality=False, daily_seasonality=False)
        model.fit(p_df)
        future = model.make_future_dataframe(periods=horizon, freq="MS")
        fc = model.predict(future).tail(horizon)
        return (
            [round(float(v), 2) for v in fc["yhat"].values],
            [round(float(v), 2) for v in fc["yhat_lower"].values],
            [round(float(v), 2) for v in fc["yhat_upper"].values],
            "prophet",
        )
    except Exception:
        pass

    # 2. Try ARIMA
    try:
        from statsmodels.tsa.arima.model import ARIMA  # type: ignore

        fit = ARIMA(values, order=(1, 1, 1)).fit()
        res = fit.get_forecast(steps=horizon)
        mean_fc = res.predicted_mean
        ci = res.conf_int(alpha=0.10)
        return (
            [round(float(v), 2) for v in mean_fc],
            [round(float(v), 2) for v in ci[:, 0]],
            [round(float(v), 2) for v in ci[:, 1]],
            "arima",
        )
    except Exception:
        pass

    # 3. Ridge regression trend + residual std fallback
    n = len(values)
    X = np.arange(n, dtype=float).reshape(-1, 1)
    reg = Ridge(alpha=1.0).fit(X, values)
    fitted = reg.predict(X)
    resid_std = float(np.std(values - fitted)) or max(abs(float(np.mean(values))) * 0.05, 1.0)

    future_X = np.arange(n, n + horizon, dtype=float).reshape(-1, 1)
    preds = reg.predict(future_X)

    yhat, lower, upper = [], [], []
    for step_idx, val in enumerate(preds):
        band = 1.645 * resid_std * math.sqrt(step_idx + 1)
        yhat.append(round(float(val), 2))
        lower.append(round(float(val - band), 2))
        upper.append(round(float(val + band), 2))
    return yhat, lower, upper, "linear_trend_fallback"


def detect_business_anomalies(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Detect anomalous financial periods using Isolation Forest and Z-score."""
    cols = ["revenue", "cost", "cash_flow"]
    matrix = df[cols].values.astype(float)

    iso_flags = np.zeros(len(df), dtype=bool)
    if len(df) >= 5:
        iso = IsolationForest(contamination=min(0.15, max(0.06, 1.0 / len(df))), random_state=42)
        iso_flags = iso.fit_predict(matrix) == -1

    z_matrix = np.zeros_like(matrix)
    for j in range(matrix.shape[1]):
        col_vals = matrix[:, j]
        std = float(np.std(col_vals))
        mean = float(np.mean(col_vals))
        if std > 1e-6:
            z_matrix[:, j] = np.abs((col_vals - mean) / std)

    anomalies: List[Dict[str, Any]] = []
    for idx in range(len(df)):
        reasons: List[str] = []
        if iso_flags[idx]:
            reasons.append("isolation_forest_outlier")
        for j, name in enumerate(cols):
            if z_matrix[idx, j] >= 1.75:
                reasons.append(f"{name}_zscore_{z_matrix[idx, j]:.1f}")
        if float(df.iloc[idx]["profit"]) < 0:
            reasons.append("negative_net_profit")

        if reasons:
            anomalies.append(
                {
                    "date": df.iloc[idx]["date"].strftime("%Y-%m-%d"),
                    "revenue": round(float(df.iloc[idx]["revenue"]), 2),
                    "cost": round(float(df.iloc[idx]["cost"]), 2),
                    "cash_flow": round(float(df.iloc[idx]["cash_flow"]), 2),
                    "reasons": reasons,
                }
            )
    return anomalies


def compute_financial_health_score(kpis: Dict[str, Any], anomaly_count: int, total_rows: int) -> float:
    """Compute a 0-100 composite financial health score from KPIs and stability."""
    score = 50.0
    score += max(-15.0, min(15.0, kpis["net_margin_pct"] * 0.45))
    score += max(-10.0, min(12.0, kpis["revenue_growth_mom_pct"] * 1.2))
    score += 10.0 if kpis["current_ratio"] >= 1.5 else (4.0 if kpis["current_ratio"] >= 1.0 else -12.0)
    score += 10.0 if kpis["debt_to_asset_ratio"] <= 0.45 else (-10.0 if kpis["debt_to_asset_ratio"] > 0.75 else 2.0)
    score += 6.0 if kpis["cash_flow_trend"] == "improving" else (-8.0 if kpis["cash_flow_trend"] == "declining" else 0.0)
    anomaly_penalty = min(15.0, (anomaly_count / max(total_rows, 1)) * 40.0)
    score -= anomaly_penalty
    return round(max(0.0, min(100.0, score)), 1)


def generate_business_insights(
    kpis: Dict[str, Any],
    anomalies: List[Dict[str, Any]],
    health_score: float,
) -> List[Dict[str, str]]:
    """Rule-based plain-English insights structured for easy drop-in LLM replacement."""
    insights: List[Dict[str, str]] = []

    if kpis["net_margin_pct"] >= 15.0:
        insights.append(
            {
                "category": "strength",
                "title": "Healthy Profitability Margin",
                "detail": (
                    f"Net margin averages {kpis['net_margin_pct']:.1f}% with "
                    f"{kpis['roi_pct']:.1f}% annualized ROI on total assets."
                ),
            }
        )
    else:
        insights.append(
            {
                "category": "risk",
                "title": "Compressed Operating Margin",
                "detail": (
                    f"Net margin is {kpis['net_margin_pct']:.1f}%. Cost optimization "
                    "is needed to widen operating buffers."
                ),
            }
        )

    if kpis["current_ratio"] >= 1.5 and kpis["debt_to_asset_ratio"] <= 0.5:
        insights.append(
            {
                "category": "strength",
                "title": "Strong Liquidity & Balance Sheet",
                "detail": (
                    f"Current ratio of {kpis['current_ratio']:.2f}x comfortably covers "
                    f"short-term obligations with low leverage ({kpis['debt_to_asset_ratio']:.2f} debt-to-asset)."
                ),
            }
        )
    else:
        insights.append(
            {
                "category": "risk",
                "title": "Balance Sheet Liquidity Watch",
                "detail": (
                    f"Current ratio ({kpis['current_ratio']:.2f}x) or debt-to-asset "
                    f"({kpis['debt_to_asset_ratio']:.2f}) warrants working-capital monitoring."
                ),
            }
        )

    if anomalies:
        dates_str = ", ".join(a["date"] for a in anomalies[:3])
        insights.append(
            {
                "category": "risk",
                "title": f"{len(anomalies)} Anomalous Period(s) Flagged",
                "detail": (
                    f"Isolation Forest & Z-score flagged unusual variance on {dates_str}. "
                    "Audit one-off expense spikes or revenue dips in those periods."
                ),
            }
        )

    if kpis["cash_flow_trend"] == "improving":
        insights.append(
            {
                "category": "recommendation",
                "title": "Deploy Surplus Operating Cash Flow",
                "detail": (
                    f"Cash flow trend is improving (${kpis['cash_flow_latest']:,.0f} latest); "
                    "consider accelerating high-ROI growth capex or retiring higher-cost debt."
                ),
            }
        )
    else:
        insights.append(
            {
                "category": "recommendation",
                "title": "Tighten Cash Conversion Cycle",
                "detail": (
                    f"Cash flow trend is {kpis['cash_flow_trend']}; prioritize receivables "
                    "collection and discretionary opex pacing to protect health score "
                    f"({health_score}/100)."
                ),
            }
        )

    return insights[:5]


def run_business_analytics_pipeline(
    file_bytes: bytes,
    filename: str = "financials.csv",
    company_name: str = "Uploaded Financial Dataset",
    forecast_periods: int = 6,
) -> Dict[str, Any]:
    """Execute end-to-end parsing, KPI computation, forecasting, anomaly detection, and insights."""
    df = parse_financial_file(file_bytes=file_bytes, filename=filename)
    kpis = compute_business_kpis(df)
    anomalies = detect_business_anomalies(df)
    anomaly_dates = {item["date"] for item in anomalies}
    anomaly_reason_map = {item["date"]: item["reasons"] for item in anomalies}

    rev_fc, rev_low, rev_high, rev_method = _forecast_series(
        df["date"], df["revenue"].values.astype(float), horizon=forecast_periods
    )
    prof_fc, prof_low, prof_high, _prof_method = _forecast_series(
        df["date"], df["profit"].values.astype(float), horizon=forecast_periods
    )

    timeline: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        d_str = row["date"].strftime("%Y-%m-%d")
        rev_val = float(row["revenue"])
        prof_val = float(row["profit"])
        timeline.append(
            {
                "date": d_str,
                "revenue": round(rev_val, 2),
                "cost": round(float(row["cost"]), 2),
                "profit": round(prof_val, 2),
                "cash_flow": round(float(row["cash_flow"]), 2),
                "profit_margin_pct": round((prof_val / rev_val) * 100.0, 2) if rev_val > 0 else 0.0,
                "revenue_lower": None,
                "revenue_upper": None,
                "profit_lower": None,
                "profit_upper": None,
                "is_anomaly": d_str in anomaly_dates,
                "anomaly_reasons": anomaly_reason_map.get(d_str, []),
                "kind": "actual",
            }
        )

    last_date = df["date"].iloc[-1]
    for step in range(forecast_periods):
        future_date = (last_date + pd.DateOffset(months=step + 1)).strftime("%Y-%m-%d")
        r_hat = rev_fc[step]
        p_hat = prof_fc[step]
        timeline.append(
            {
                "date": future_date,
                "revenue": r_hat,
                "cost": round(max(0.0, r_hat - p_hat), 2),
                "profit": p_hat,
                "cash_flow": round(p_hat * 0.9, 2),
                "profit_margin_pct": round((p_hat / r_hat) * 100.0, 2) if r_hat > 0 else 0.0,
                "revenue_lower": rev_low[step],
                "revenue_upper": rev_high[step],
                "profit_lower": prof_low[step],
                "profit_upper": prof_high[step],
                "is_anomaly": False,
                "anomaly_reasons": [],
                "kind": "forecast",
            }
        )

    health_score = compute_financial_health_score(kpis, len(anomalies), len(df))
    insights = generate_business_insights(kpis, anomalies, health_score)

    return {
        "company_name": company_name,
        "periods_analyzed": int(len(df)),
        "forecast_method": rev_method,
        "financial_health_score": health_score,
        "kpis": kpis,
        "timeline": timeline,
        "anomalies": anomalies,
        "insights": insights,
    }

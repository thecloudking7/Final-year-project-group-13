"""Phase 3 Stock Prediction Training & Model Selection Pipeline.

Fetches 5 years of OHLCV data via yfinance for RELIANCE.NS, TCS.NS, and INFY.NS
(with realistic synthetic OHLCV fallback if offline), computes RSI, MACD,
Bollinger Bands, and 20-day SMA, and compares three PyTorch sequence models
using a strict chronological train/test split:
1. StockLSTM
2. StockGRU
3. TemporalTransformer

Automatically selects the best model per ticker by test RMSE, reports RMSE,
MAPE, and Directional Accuracy, and persists artifacts to /ml/artifacts.

Disclaimer: Predictions are informational, not financial advice.
"""

from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from ml.common.data_utils import ensure_artifacts_dir

SUPPORTED_TICKERS: List[str] = ["RELIANCE.NS", "TCS.NS", "INFY.NS"]
LOOKBACK_WINDOW: int = 20
FEATURE_COLUMNS: List[str] = [
    "return_1d",
    "close_vs_sma20",
    "rsi_norm",
    "macd_norm",
    "bb_pos",
    "vol_norm",
    "news_sentiment",
]


class StockLSTM(nn.Module):
    """Multi-layer LSTM sequence forecaster with dropout for uncertainty estimation."""

    def __init__(
        self,
        input_size: int = len(FEATURE_COLUMNS),
        hidden_size: int = 48,
        num_layers: int = 2,
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout,
        )
        self.dropout = nn.Dropout(dropout)
        self.head = nn.Linear(hidden_size, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        return self.head(self.dropout(out[:, -1, :]))


class StockGRU(nn.Module):
    """Multi-layer GRU sequence forecaster with dropout."""

    def __init__(
        self,
        input_size: int = len(FEATURE_COLUMNS),
        hidden_size: int = 48,
        num_layers: int = 2,
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        self.gru = nn.GRU(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout,
        )
        self.dropout = nn.Dropout(dropout)
        self.head = nn.Linear(hidden_size, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.gru(x)
        return self.head(self.dropout(out[:, -1, :]))


class TemporalTransformer(nn.Module):
    """Compact Temporal Transformer encoder with learnable positional embeddings."""

    def __init__(
        self,
        input_size: int = len(FEATURE_COLUMNS),
        d_model: int = 32,
        nhead: int = 4,
        num_layers: int = 2,
        dropout: float = 0.2,
        seq_len: int = LOOKBACK_WINDOW,
    ) -> None:
        super().__init__()
        self.input_proj = nn.Linear(input_size, d_model)
        self.pos_emb = nn.Parameter(torch.zeros(1, seq_len, d_model))
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=64,
            dropout=dropout,
            batch_first=True,
        )
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.dropout = nn.Dropout(dropout)
        self.head = nn.Linear(d_model, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.input_proj(x) + self.pos_emb[:, : x.size(1), :]
        encoded = self.encoder(h)
        return self.head(self.dropout(encoded[:, -1, :]))


def ticker_artifact_key(symbol: str) -> str:
    """Normalize ticker symbol for artifact filenames (e.g., RELIANCE.NS -> RELIANCE_NS)."""
    return symbol.upper().strip().replace(".", "_").replace("/", "_")


def generate_synthetic_ohlcv(symbol: str, n_days: int = 1260) -> pd.DataFrame:
    """Generate deterministic realistic 5-year daily OHLCV data as offline fallback."""
    seed = sum(ord(ch) * (idx + 1) for idx, ch in enumerate(symbol.upper()))
    rng = np.random.default_rng(seed)

    base_map = {
        "RELIANCE.NS": 1150.0,
        "TCS.NS": 3450.0,
        "INFY.NS": 1480.0,
    }
    start_price = base_map.get(symbol.upper(), 1000.0 + (seed % 500))

    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n_days)
    # Realistic drift + cyclical regime + daily volatility
    t = np.arange(n_days, dtype=float)
    regime = 0.00025 + 0.0003 * np.sin(t / 95.0)
    shocks = rng.normal(loc=0.0, scale=0.0135, size=n_days)
    log_rets = regime + shocks
    closes = start_price * np.exp(np.cumsum(log_rets))

    spread = np.abs(rng.normal(loc=0.008, scale=0.004, size=n_days))
    opens = closes * (1.0 + rng.normal(0.0, 0.004, size=n_days))
    highs = np.maximum(opens, closes) * (1.0 + spread)
    lows = np.minimum(opens, closes) * (1.0 - spread)
    volumes = rng.integers(1_200_000, 9_500_000, size=n_days)

    return pd.DataFrame(
        {
            "Date": dates,
            "Open": np.round(opens, 2),
            "High": np.round(highs, 2),
            "Low": np.round(lows, 2),
            "Close": np.round(closes, 2),
            "Volume": volumes.astype(int),
        }
    )


def fetch_ohlcv_5y(symbol: str, period: str = "5y") -> Tuple[pd.DataFrame, str]:
    """Download 5 years of OHLCV bars from yfinance with clean synthetic fallback."""
    try:
        import yfinance as yf  # type: ignore

        hist = yf.Ticker(symbol).history(period=period, auto_adjust=True)
        if hist is not None and not hist.empty and len(hist) >= 120:
            df = hist.reset_index()
            date_col = "Date" if "Date" in df.columns else df.columns[0]
            df = df[[date_col, "Open", "High", "Low", "Close", "Volume"]].copy()
            df.rename(columns={date_col: "Date"}, inplace=True)
            df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
            df = df.dropna().sort_values("Date").reset_index(drop=True)
            if len(df) >= 120:
                return df, "yfinance"
    except Exception:
        pass

    return generate_synthetic_ohlcv(symbol), "synthetic_ohlcv"


def compute_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute RSI(14), MACD(12,26,9), Bollinger Bands(20), and 20-day SMA."""
    out = df.copy()
    close = out["Close"].astype(float)

    # 20-day SMA & Bollinger Bands
    out["sma_20"] = close.rolling(window=20).mean()
    rolling_std = close.rolling(window=20).std()
    out["bb_upper"] = out["sma_20"] + 2.0 * rolling_std
    out["bb_lower"] = out["sma_20"] - 2.0 * rolling_std

    # 14-day RSI (Wilder smoothing via EMA)
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out["rsi_14"] = (100.0 - (100.0 / (1.0 + rs))).fillna(50.0)

    # MACD (12, 26, 9)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    out["macd"] = ema_12 - ema_26
    out["macd_signal"] = out["macd"].ewm(span=9, adjust=False).mean()
    out["macd_hist"] = out["macd"] - out["macd_signal"]

    # Normalized model features
    out["return_1d"] = close.pct_change().fillna(0.0)
    out["close_vs_sma20"] = (close - out["sma_20"]) / out["sma_20"].replace(0.0, np.nan)
    out["rsi_norm"] = (out["rsi_14"] - 50.0) / 50.0
    out["macd_norm"] = out["macd"] / close.replace(0.0, np.nan)
    band_width = (out["bb_upper"] - out["bb_lower"]).replace(0.0, np.nan)
    out["bb_pos"] = ((close - out["bb_lower"]) / band_width) - 0.5

    vol_mean = out["Volume"].rolling(window=20).mean()
    vol_std = out["Volume"].rolling(window=20).std().replace(0.0, np.nan)
    out["vol_norm"] = ((out["Volume"] - vol_mean) / vol_std).clip(-3.0, 3.0).fillna(0.0)

    # Bounded [-1, 1] sentiment feature proxy for historical training windows
    out["news_sentiment"] = np.tanh(close.pct_change(5).fillna(0.0) * 5.0).clip(-1.0, 1.0)

    out = out.dropna().reset_index(drop=True)
    return out


def build_sequence_windows(
    ind_df: pd.DataFrame,
    lookback: int = LOOKBACK_WINDOW,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construct chronological sliding feature windows and next-day return targets."""
    features = ind_df[FEATURE_COLUMNS].values.astype(np.float32)
    closes = ind_df["Close"].values.astype(np.float32)
    returns = ind_df["return_1d"].values.astype(np.float32)

    X_list, y_list, base_close_list, next_close_list = [], [], [], []
    for idx in range(lookback, len(ind_df)):
        X_list.append(features[idx - lookback : idx])
        y_list.append(returns[idx])
        base_close_list.append(closes[idx - 1])
        next_close_list.append(closes[idx])

    return (
        np.array(X_list, dtype=np.float32),
        np.array(y_list, dtype=np.float32),
        np.array(base_close_list, dtype=np.float32),
        np.array(next_close_list, dtype=np.float32),
    )


def instantiate_model(model_name: str, input_size: int = len(FEATURE_COLUMNS)) -> nn.Module:
    """Factory creating one of the three supported PyTorch architectures."""
    if model_name == "LSTM":
        return StockLSTM(input_size=input_size)
    if model_name == "GRU":
        return StockGRU(input_size=input_size)
    if model_name == "TemporalTransformer":
        return TemporalTransformer(input_size=input_size)
    raise ValueError(f"Unsupported stock model architecture: {model_name}")


def _train_and_evaluate_model(
    model_name: str,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    base_close_test: np.ndarray,
    actual_close_test: np.ndarray,
    epochs: int = 12,
) -> Tuple[nn.Module, Dict[str, float], float]:
    """Train a PyTorch sequence model on chronological data and compute test metrics."""
    torch.manual_seed(42)
    model = instantiate_model(model_name, input_size=X_train.shape[2])
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    criterion = nn.MSELoss()

    train_ds = TensorDataset(
        torch.tensor(X_train, dtype=torch.float32),
        torch.tensor(y_train.reshape(-1, 1), dtype=torch.float32),
    )
    train_loader = DataLoader(train_ds, batch_size=64, shuffle=False)

    model.train()
    for _ in range(epochs):
        for bx, by in train_loader:
            optimizer.zero_grad()
            preds = model(bx)
            loss = criterion(preds, by)
            loss.backward()
            optimizer.step()

    model.eval()
    with torch.no_grad():
        pred_returns = (
            model(torch.tensor(X_test, dtype=torch.float32)).squeeze(-1).numpy()
        )

    pred_returns = np.clip(pred_returns, -0.08, 0.08)
    pred_prices = base_close_test * (1.0 + pred_returns)

    rmse = float(np.sqrt(np.mean((actual_close_test - pred_prices) ** 2)))
    mape = float(
        np.mean(
            np.abs((actual_close_test - pred_prices) / np.maximum(actual_close_test, 1e-6))
        )
        * 100.0
    )
    dir_acc = float(np.mean((pred_returns >= 0.0) == (y_test >= 0.0)) * 100.0)
    residual_std = float(np.std(y_test - pred_returns))

    metrics = {
        "rmse": round(rmse, 4),
        "mape": round(mape, 4),
        "directional_accuracy": round(dir_acc, 2),
    }
    return model, metrics, residual_std


def train_symbol_models(symbol: str, epochs: int = 12) -> Dict[str, object]:
    """Fetch data, engineer indicators, compare LSTM/GRU/Transformer, and save best artifact."""
    raw_df, data_source = fetch_ohlcv_5y(symbol)
    ind_df = compute_technical_indicators(raw_df)
    X, y, base_close, next_close = build_sequence_windows(ind_df)

    # Strict chronological 80/20 split (no shuffling)
    split_idx = int(len(X) * 0.80)
    X_train_raw, X_test_raw = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    base_close_test = base_close[split_idx:]
    actual_close_test = next_close[split_idx:]

    # Standardize across time & batch using training statistics only
    feat_mean = X_train_raw.mean(axis=(0, 1), keepdims=True)
    feat_std = np.maximum(X_train_raw.std(axis=(0, 1), keepdims=True), 1e-5)
    X_train = (X_train_raw - feat_mean) / feat_std
    X_test = (X_test_raw - feat_mean) / feat_std

    comparison: Dict[str, Dict[str, float]] = {}
    candidates: Dict[str, Tuple[nn.Module, float]] = {}

    for arch in ("LSTM", "GRU", "TemporalTransformer"):
        model, metrics, res_std = _train_and_evaluate_model(
            model_name=arch,
            X_train=X_train,
            y_train=y_train,
            X_test=X_test,
            y_test=y_test,
            base_close_test=base_close_test,
            actual_close_test=actual_close_test,
            epochs=epochs,
        )
        comparison[arch] = metrics
        candidates[arch] = (model, res_std)

    # Auto-select lowest RMSE, breaking ties by highest directional accuracy
    best_arch = min(
        comparison.keys(),
        key=lambda k: (comparison[k]["rmse"], -comparison[k]["directional_accuracy"]),
    )
    best_model, best_res_std = candidates[best_arch]

    artifacts_dir = ensure_artifacts_dir()
    artifact_path = artifacts_dir / f"stocks_{ticker_artifact_key(symbol)}_best.pt"
    torch.save(
        {
            "symbol": symbol,
            "model_name": best_arch,
            "state_dict": best_model.state_dict(),
            "feat_mean": feat_mean.squeeze().tolist(),
            "feat_std": feat_std.squeeze().tolist(),
            "residual_std": float(best_res_std),
            "lookback": LOOKBACK_WINDOW,
            "feature_columns": FEATURE_COLUMNS,
            "backtest_metrics": comparison,
        },
        artifact_path,
    )

    return {
        "symbol": symbol,
        "data_source": data_source,
        "rows_used": int(len(ind_df)),
        "train_windows": int(len(X_train)),
        "test_windows": int(len(X_test)),
        "best_model": best_arch,
        "models": comparison,
        "artifact_file": artifact_path.name,
    }


def train_all_stocks(epochs: int = 12) -> Dict[str, object]:
    """Train and compare models across RELIANCE.NS, TCS.NS, and INFY.NS."""
    t0 = time.perf_counter()
    results: Dict[str, object] = {}

    print("=== FinSight AI Stock Prediction Benchmark (Chronological 80/20) ===")
    for symbol in SUPPORTED_TICKERS:
        res = train_symbol_models(symbol, epochs=epochs)
        results[symbol] = res
        print(f"\n[{symbol}] Source={res['data_source']} | Best={res['best_model']}")
        for arch, m in res["models"].items():
            print(
                f"  - {arch:<20} RMSE={m['rmse']:<9.4f} "
                f"MAPE={m['mape']:<6.2f}% DirAcc={m['directional_accuracy']:.2f}%"
            )

    elapsed = round(time.perf_counter() - t0, 2)
    payload = {
        "tickers": results,
        "training_seconds": elapsed,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": "Predictions are informational, not financial advice.",
    }

    artifacts_dir = ensure_artifacts_dir()
    metrics_path = artifacts_dir / "stocks_backtest_metrics.json"
    metrics_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nTotal training time: {elapsed}s -> saved to {metrics_path.name}")
    return payload


if __name__ == "__main__":
    train_all_stocks()

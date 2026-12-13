"""Stock prediction service using Redis cache, yfinance/synthetic OHLCV, and Phase 3 PyTorch models."""

from datetime import date, timedelta
from functools import lru_cache
import json
import math
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch

from backend.app.core.redis_client import get_cache_client
from backend.app.schemas.stocks import (
    ModelBacktestMetrics,
    NewsHeadlineScore,
    NewsSentimentSummary,
    STOCKS_DISCLAIMER,
    StockHistoryPoint,
    StockHistoryResponse,
    StockIndicatorsSnapshot,
    StockPoint,
    StockPredictRequest,
    StockPredictResponse,
)
from backend.app.services.model_loader import model_registry
from ml.stocks.news_sentiment import get_ticker_news_sentiment
from ml.stocks.train_stocks import (
    FEATURE_COLUMNS,
    LOOKBACK_WINDOW,
    compute_technical_indicators,
    fetch_ohlcv_5y,
    instantiate_model,
)


@lru_cache(maxsize=8)
def _load_stock_checkpoint(artifact_path_str: str) -> dict:
    """Load and cache a saved PyTorch stock checkpoint from disk."""
    return torch.load(artifact_path_str, map_location="cpu", weights_only=False)


def _get_indicator_dataframe(symbol: str, lookback_days: int = 90) -> Tuple[pd.DataFrame, str, bool]:
    """Fetch 5-year OHLCV + technical indicators, caching tail slices in Redis."""
    ticker = symbol.upper().strip()
    cache = get_cache_client()
    cache_key = f"stocks:ind:{ticker}:{lookback_days}"
    cached = cache.get_json(cache_key)

    if cached:
        df = pd.DataFrame(cached["rows"])
        return df, cached["data_source"], True

    raw_df, data_source = fetch_ohlcv_5y(ticker, period="5y")
    ind_df = compute_technical_indicators(raw_df)
    sliced = ind_df.tail(max(lookback_days, LOOKBACK_WINDOW + 5)).copy()
    sliced["Date"] = pd.to_datetime(sliced["Date"]).dt.strftime("%Y-%m-%d")

    cache.set_json(
        cache_key,
        {"rows": sliced.to_dict(orient="records"), "data_source": data_source},
        ttl_seconds=300,
    )
    return sliced, data_source, False


def _snapshot_indicators(ind_df: pd.DataFrame) -> StockIndicatorsSnapshot:
    """Extract the latest row's technical indicators."""
    last = ind_df.iloc[-1]
    return StockIndicatorsSnapshot(
        rsi_14=round(float(last["rsi_14"]), 2),
        macd=round(float(last["macd"]), 4),
        macd_signal=round(float(last["macd_signal"]), 4),
        macd_hist=round(float(last["macd_hist"]), 4),
        sma_20=round(float(last["sma_20"]), 2),
        bb_upper=round(float(last["bb_upper"]), 2),
        bb_lower=round(float(last["bb_lower"]), 2),
    )


def _load_global_backtest_metrics(symbol: str) -> Dict[str, ModelBacktestMetrics]:
    """Read backtest comparison metrics if saved in /ml/artifacts."""
    metrics_file = model_registry.artifacts_dir / "stocks_backtest_metrics.json"
    if not metrics_file.exists():
        return {}
    try:
        data = json.loads(metrics_file.read_text(encoding="utf-8"))
        ticker_entry = data.get("tickers", {}).get(symbol.upper(), {})
        return {
            arch: ModelBacktestMetrics(**vals)
            for arch, vals in ticker_entry.get("models", {}).items()
        }
    except Exception:
        return {}


def _get_cached_news_sentiment(symbol: str) -> Optional[NewsSentimentSummary]:
    """Fetch and cache optional FinBERT / fallback news sentiment for a ticker."""
    ticker = symbol.upper().strip()
    cache = get_cache_client()
    cache_key = f"stocks:sentiment:{ticker}"
    cached = cache.get_json(cache_key)
    if cached:
        return NewsSentimentSummary(
            **{
                **cached,
                "headlines": [NewsHeadlineScore(**h) for h in cached.get("headlines", [])],
            }
        )

    try:
        raw = get_ticker_news_sentiment(ticker)
        cache.set_json(cache_key, raw, ttl_seconds=900)
        return NewsSentimentSummary(
            average_score=raw["average_score"],
            label=raw["label"],
            headline_count=raw["headline_count"],
            sentiment_source=raw["sentiment_source"],
            headline_source=raw["headline_source"],
            headlines=[NewsHeadlineScore(**h) for h in raw.get("headlines", [])],
        )
    except Exception:
        return None


def _forecast_with_pytorch_mc_dropout(
    ind_df: pd.DataFrame,
    checkpoint: dict,
    horizon_days: int,
    news_sentiment_score: float = 0.0,
    n_mc: int = 20,
) -> List[StockPoint]:
    """Run iterative MC Dropout forecasting + residual std confidence intervals."""
    model_name = checkpoint["model_name"]
    feat_cols = checkpoint.get("feature_columns", FEATURE_COLUMNS)
    lookback = int(checkpoint.get("lookback", LOOKBACK_WINDOW))
    feat_mean = np.array(checkpoint["feat_mean"], dtype=np.float32)
    feat_std = np.maximum(np.array(checkpoint["feat_std"], dtype=np.float32), 1e-5)
    residual_std = float(checkpoint.get("residual_std", 0.012))

    model = instantiate_model(model_name, input_size=len(feat_cols))
    model.load_state_dict(checkpoint["state_dict"])
    # Enable dropout layers during inference for Monte Carlo uncertainty estimation
    model.train()

    raw_window = ind_df[feat_cols].tail(lookback).values.astype(np.float32)
    if "news_sentiment" in feat_cols:
        sent_idx = feat_cols.index("news_sentiment")
        raw_window[-1, sent_idx] = float(news_sentiment_score)
    norm_window = (raw_window - feat_mean) / feat_std

    latest_close = float(ind_df.iloc[-1]["Close"])
    last_date = date.fromisoformat(str(ind_df.iloc[-1]["Date"]))

    # Sample n_mc autoregressive trajectories
    rng = np.random.default_rng(42)
    trajectories = np.zeros((n_mc, horizon_days), dtype=np.float32)

    with torch.no_grad():
        for mc_idx in range(n_mc):
            window = norm_window.copy()
            price_cursor = latest_close
            for step in range(horizon_days):
                x_tensor = torch.tensor(window[np.newaxis, :, :], dtype=torch.float32)
                pred_ret = float(model(x_tensor).item())
                pred_ret = float(np.clip(pred_ret, -0.04, 0.04))
                # Incorporate calibrated residual uncertainty on multi-step rollout
                noisy_ret = pred_ret + float(rng.normal(0.0, residual_std * 0.5))
                price_cursor = max(1.0, price_cursor * (1.0 + noisy_ret))
                trajectories[mc_idx, step] = price_cursor

                # Shift window and inject predicted normalized return
                next_row = window[-1].copy()
                next_row[0] = (pred_ret - feat_mean[0]) / feat_std[0]
                window = np.vstack([window[1:], next_row])

    forecast: List[StockPoint] = []
    trading_day = last_date
    for step in range(horizon_days):
        trading_day = trading_day + timedelta(days=1)
        while trading_day.weekday() >= 5:
            trading_day = trading_day + timedelta(days=1)

        step_prices = trajectories[:, step]
        mean_price = round(float(np.mean(step_prices)), 2)
        mc_std = float(np.std(step_prices))
        band = max(1.96 * mc_std, mean_price * residual_std * math.sqrt(step + 1) * 1.65)
        forecast.append(
            StockPoint(
                date=trading_day.isoformat(),
                price=mean_price,
                lower_bound=round(max(0.5, mean_price - band), 2),
                upper_bound=round(mean_price + band, 2),
                kind="forecast",
            )
        )
    return forecast


def _forecast_fallback(ind_df: pd.DataFrame, horizon_days: int) -> List[StockPoint]:
    """Fallback damped-trend + return volatility forecast when no .pt artifact exists."""
    closes = ind_df["Close"].values.astype(float)
    latest_close = float(closes[-1])
    first_close = float(closes[0])
    daily_slope = (latest_close - first_close) / max(len(closes) - 1, 1)
    damped_slope = max(min(daily_slope * 0.5, latest_close * 0.012), -latest_close * 0.012)
    ret_std = float(np.std(ind_df["return_1d"].values)) or 0.012

    trading_day = date.fromisoformat(str(ind_df.iloc[-1]["Date"]))
    forecast: List[StockPoint] = []
    for step in range(1, horizon_days + 1):
        trading_day = trading_day + timedelta(days=1)
        while trading_day.weekday() >= 5:
            trading_day = trading_day + timedelta(days=1)
        projected = round(max(1.0, latest_close + damped_slope * step), 2)
        band = round(projected * ret_std * 1.96 * math.sqrt(step), 2)
        forecast.append(
            StockPoint(
                date=trading_day.isoformat(),
                price=projected,
                lower_bound=round(max(0.5, projected - band), 2),
                upper_bound=round(projected + band, 2),
                kind="forecast",
            )
        )
    return forecast


def predict_stock(payload: StockPredictRequest) -> StockPredictResponse:
    """Forecast stock trajectory while preserving v1 response fields."""
    ticker = payload.ticker.upper().strip()
    ind_df, data_source, cache_hit = _get_indicator_dataframe(
        ticker, lookback_days=max(payload.lookback_days, 60)
    )

    display_df = ind_df.tail(payload.lookback_days)
    historical: List[StockPoint] = [
        StockPoint(
            date=str(row["Date"]),
            price=round(float(row["Close"]), 2),
            kind="historical",
            sma_20=round(float(row["sma_20"]), 2),
            bb_upper=round(float(row["bb_upper"]), 2),
            bb_lower=round(float(row["bb_lower"]), 2),
            rsi_14=round(float(row["rsi_14"]), 2),
            macd=round(float(row["macd"]), 4),
        )
        for _, row in display_df.iterrows()
    ]

    news_summary = _get_cached_news_sentiment(ticker)
    sentiment_score = news_summary.average_score if news_summary else 0.0

    artifact_path = model_registry.get_stock_artifact_path(ticker)
    if artifact_path is not None:
        checkpoint = _load_stock_checkpoint(str(artifact_path))
        forecast = _forecast_with_pytorch_mc_dropout(
            ind_df=ind_df,
            checkpoint=checkpoint,
            horizon_days=payload.horizon_days,
            news_sentiment_score=sentiment_score,
        )
        model_status = "trained_artifact"
        best_model = checkpoint.get("model_name")
        backtest_metrics = {
            arch: ModelBacktestMetrics(**vals)
            for arch, vals in checkpoint.get("backtest_metrics", {}).items()
        }
        confidence_method = "mc_dropout_residual_std"
    else:
        forecast = _forecast_fallback(ind_df=ind_df, horizon_days=payload.horizon_days)
        model_status = "scaffold_stub"
        best_model = None
        backtest_metrics = _load_global_backtest_metrics(ticker)
        confidence_method = "historical_volatility_band"

    latest_close = historical[-1].price
    predicted_end = forecast[-1].price
    expected_change_pct = round(((predicted_end - latest_close) / latest_close) * 100.0, 2)

    return StockPredictResponse(
        model_status=model_status,
        disclaimer=STOCKS_DISCLAIMER,
        ticker=ticker,
        data_source=data_source,
        cache_hit=cache_hit,
        latest_close=latest_close,
        predicted_end_price=predicted_end,
        expected_change_pct=expected_change_pct,
        series=historical + forecast,
        best_model=best_model,
        confidence_method=confidence_method,
        indicators=_snapshot_indicators(ind_df),
        backtest_metrics=backtest_metrics,
        news_sentiment=news_summary,
    )


def predict_stock_by_symbol(symbol: str, days: int = 5) -> StockPredictResponse:
    """Convenience entrypoint for GET /api/stocks/predict?symbol=&days=."""
    return predict_stock(
        StockPredictRequest(ticker=symbol, horizon_days=days, lookback_days=60)
    )


def get_stock_history(symbol: str, lookback_days: int = 90) -> StockHistoryResponse:
    """Return historical OHLCV bars and technical indicators for charting."""
    ticker = symbol.upper().strip()
    ind_df, data_source, _ = _get_indicator_dataframe(ticker, lookback_days=lookback_days)
    tail = ind_df.tail(lookback_days)

    points = [
        StockHistoryPoint(
            date=str(row["Date"]),
            open=round(float(row["Open"]), 2),
            high=round(float(row["High"]), 2),
            low=round(float(row["Low"]), 2),
            close=round(float(row["Close"]), 2),
            volume=int(row["Volume"]),
            sma_20=round(float(row["sma_20"]), 2),
            bb_upper=round(float(row["bb_upper"]), 2),
            bb_lower=round(float(row["bb_lower"]), 2),
            rsi_14=round(float(row["rsi_14"]), 2),
            macd=round(float(row["macd"]), 4),
            macd_signal=round(float(row["macd_signal"]), 4),
            macd_hist=round(float(row["macd_hist"]), 4),
        )
        for _, row in tail.iterrows()
    ]

    return StockHistoryResponse(
        symbol=ticker,
        data_source=data_source,
        points=points,
        disclaimer=STOCKS_DISCLAIMER,
    )

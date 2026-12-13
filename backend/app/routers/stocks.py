"""Stock prediction router."""

from fastapi import APIRouter, Depends, Query

from backend.app.core.security import require_analyst_or_admin
from backend.app.models.user import User
from backend.app.schemas.stocks import (
    StockHistoryResponse,
    StockPredictRequest,
    StockPredictResponse,
)
from backend.app.services.stocks_service import (
    get_stock_history,
    predict_stock,
    predict_stock_by_symbol,
)

# Existing v1 router preserved for backward compatibility
router = APIRouter(prefix="/stocks", tags=["Stock Prediction"])

# Phase 3 router mounted at /api/stocks
api_stocks_router = APIRouter(prefix="/stocks", tags=["Stock Prediction"])


@router.post(
    "/predict",
    response_model=StockPredictResponse,
    summary="Forecast stock prices from yfinance market history (v1)",
)
def predict_stock_prices(
    payload: StockPredictRequest,
    _current_user: User = Depends(require_analyst_or_admin),
) -> StockPredictResponse:
    """Return historical prices and forecast trajectory for a stock ticker."""
    return predict_stock(payload)


@api_stocks_router.get(
    "/predict",
    response_model=StockPredictResponse,
    summary="Forecast stock prices with confidence intervals, indicators, and backtest metrics",
)
def get_stock_prediction(
    symbol: str = Query(default="RELIANCE.NS", min_length=1, max_length=16),
    days: int = Query(default=5, ge=1, le=90),
    _current_user: User = Depends(require_analyst_or_admin),
) -> StockPredictResponse:
    """Return forecast with MC dropout intervals, RSI/MACD/BB/SMA20, and model backtest metrics."""
    return predict_stock_by_symbol(symbol=symbol, days=days)


@api_stocks_router.get(
    "/history",
    response_model=StockHistoryResponse,
    summary="Fetch OHLCV history and technical indicators for charting",
)
def read_stock_history(
    symbol: str = Query(default="RELIANCE.NS", min_length=1, max_length=16),
    days: int = Query(default=90, ge=20, le=365),
    _current_user: User = Depends(require_analyst_or_admin),
) -> StockHistoryResponse:
    """Return OHLCV bars and technical indicators (RSI, MACD, Bollinger Bands, SMA-20)."""
    return get_stock_history(symbol=symbol, lookback_days=days)

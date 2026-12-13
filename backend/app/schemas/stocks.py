"""Stock prediction request and response schemas."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from backend.app.schemas.common import DisclaimerMixin

STOCKS_DISCLAIMER = "Predictions are informational, not financial advice."


class StockPredictRequest(BaseModel):
    """Stock forecasting request parameters."""

    ticker: str = Field(
        default="AAPL",
        min_length=1,
        max_length=16,
        description="Stock ticker symbol (e.g., RELIANCE.NS, TCS.NS, INFY.NS).",
    )
    horizon_days: int = Field(
        default=14,
        ge=1,
        le=90,
        description="Number of future trading days to forecast.",
    )
    lookback_days: int = Field(
        default=60,
        ge=5,
        le=365,
        description="Historical lookback window in days.",
    )


class StockPoint(BaseModel):
    """Single historical or forecasted stock price observation."""

    date: str
    price: float
    lower_bound: float | None = None
    upper_bound: float | None = None
    kind: str = Field(description="'historical' or 'forecast'")
    sma_20: float | None = None
    bb_upper: float | None = None
    bb_lower: float | None = None
    rsi_14: float | None = None
    macd: float | None = None


class StockIndicatorsSnapshot(BaseModel):
    """Latest technical indicator values for a symbol."""

    rsi_14: float
    macd: float
    macd_signal: float
    macd_hist: float
    sma_20: float
    bb_upper: float
    bb_lower: float


class ModelBacktestMetrics(BaseModel):
    """Chronological out-of-sample backtest metrics for a candidate architecture."""

    rmse: float
    mape: float
    directional_accuracy: float


class NewsHeadlineScore(BaseModel):
    """Individual news headline scored by FinBERT or fallback lexicon."""

    title: str
    score: float
    label: str


class NewsSentimentSummary(BaseModel):
    """Aggregated news sentiment summary for a stock ticker."""

    average_score: float = Field(ge=-1.0, le=1.0)
    label: str
    headline_count: int
    sentiment_source: str
    headline_source: str
    headlines: List[NewsHeadlineScore] = Field(default_factory=list)


class StockPredictResponse(DisclaimerMixin):
    """Stock forecast response preserving v1 fields and adding indicators/backtests."""

    disclaimer: str = Field(default=STOCKS_DISCLAIMER)
    ticker: str
    data_source: str
    cache_hit: bool = False
    latest_close: float
    predicted_end_price: float
    expected_change_pct: float
    series: List[StockPoint]
    best_model: Optional[str] = None
    confidence_method: str = "mc_dropout_residual_std"
    indicators: Optional[StockIndicatorsSnapshot] = None
    backtest_metrics: Dict[str, ModelBacktestMetrics] = Field(default_factory=dict)
    news_sentiment: Optional[NewsSentimentSummary] = None


class StockHistoryPoint(BaseModel):
    """OHLCV bar enriched with technical indicators for charting."""

    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    sma_20: float
    bb_upper: float
    bb_lower: float
    rsi_14: float
    macd: float
    macd_signal: float
    macd_hist: float


class StockHistoryResponse(BaseModel):
    """Historical OHLCV and technical indicator series."""

    symbol: str
    data_source: str
    points: List[StockHistoryPoint]
    disclaimer: str = Field(default=STOCKS_DISCLAIMER)

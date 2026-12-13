"""Market sentiment dashboard schemas for /api/market/sentiment."""

from typing import List, Literal
from pydantic import BaseModel, Field

from backend.app.schemas.common import DisclaimerMixin


class IndexTicker(BaseModel):
    """Live index ticker summary with sparkline points."""

    symbol: str
    value: float
    change_pct: float
    sparkline: List[float]


class SentimentAssetTile(BaseModel):
    """Individual stock or crypto tile for the market-sentiment grid and hub."""

    ticker: str
    name: str
    side: Literal["bullish", "bearish"]
    price: float
    change_pct: float
    volume_label: str
    count_badge: int
    signal_strength: float = Field(ge=0.0, le=1.0)
    ai_signal: str
    ai_predicted_target: float
    risk_score: float = Field(ge=0.0, le=100.0)
    anomaly_flag: bool = False
    histogram: List[float]
    price_history: List[float]


class MarketSentimentResponse(DisclaimerMixin):
    """Full payload powering the FinSight AI neon market-sentiment front page."""

    universe: Literal["nifty50", "nifty500", "crypto"]
    bullish_count: int
    bearish_count: int
    hub_marker_value: float
    indices: List[IndexTicker]
    tiles: List[SentimentAssetTile]

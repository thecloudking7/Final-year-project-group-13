"""Market sentiment router powering the FinSight AI front-page dashboard."""

from typing import Literal
from fastapi import APIRouter, Query

from backend.app.schemas.market import MarketSentimentResponse
from backend.app.services.market_service import get_market_sentiment

router = APIRouter(prefix="/market", tags=["Market Sentiment"])


@router.get(
    "/sentiment",
    response_model=MarketSentimentResponse,
    summary="Fetch bullish/bearish market sentiment, indices, and stock tiles",
)
def read_market_sentiment(
    universe: Literal["nifty50", "nifty500", "crypto"] = Query(
        default="nifty50",
        description="Market universe filter: nifty50, nifty500, or crypto.",
    ),
) -> MarketSentimentResponse:
    """Return market sentiment counts, live index sparklines, and signal tiles."""
    return get_market_sentiment(universe=universe)

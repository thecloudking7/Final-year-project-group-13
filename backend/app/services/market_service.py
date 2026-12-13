"""Market sentiment feed service powering /api/market/sentiment."""

import math
from typing import Dict, List, Literal

from backend.app.schemas.market import (
    IndexTicker,
    MarketSentimentResponse,
    SentimentAssetTile,
)

UniverseType = Literal["nifty50", "nifty500", "crypto"]


def _build_tile(
    ticker: str,
    name: str,
    side: Literal["bullish", "bearish"],
    price: float,
    change_pct: float,
    volume_label: str,
    count_badge: int,
    signal_strength: float,
    ai_signal: str,
    risk_score: float,
    anomaly_flag: bool = False,
) -> SentimentAssetTile:
    seed = sum(ord(c) for c in ticker)
    histogram = [
        round(0.25 + 0.75 * abs(math.sin(seed * 0.3 + i * 0.75)) * signal_strength, 2)
        for i in range(10)
    ]
    direction = 1.0 if side == "bullish" else -1.0
    price_history = [
        round(
            price * (1.0 - direction * 0.03 * (1 - i / 11.0) + math.sin(i + seed) * 0.006),
            2,
        )
        for i in range(12)
    ]
    ai_predicted_target = round(
        price * (1.0 + direction * (0.025 + signal_strength * 0.04)),
        2,
    )
    return SentimentAssetTile(
        ticker=ticker,
        name=name,
        side=side,
        price=price,
        change_pct=change_pct,
        volume_label=volume_label,
        count_badge=count_badge,
        signal_strength=signal_strength,
        ai_signal=ai_signal,
        ai_predicted_target=ai_predicted_target,
        risk_score=risk_score,
        anomaly_flag=anomaly_flag,
        histogram=histogram,
        price_history=price_history,
    )


_UNIVERSE_DATA: Dict[UniverseType, dict] = {
    "nifty50": {
        "bullish_count": 48,
        "bearish_count": 172,
        "hub_marker_value": 21.8,
        "indices": [
            IndexTicker(
                symbol="NIFTY 50",
                value=24386.45,
                change_pct=-0.64,
                sparkline=[24540, 24510, 24495, 24460, 24485, 24420, 24405, 24386],
            ),
            IndexTicker(
                symbol="SENSEX",
                value=80142.10,
                change_pct=-0.52,
                sparkline=[80520, 80480, 80410, 80390, 80310, 80260, 80190, 80142],
            ),
        ],
        "tiles": [
            _build_tile("TCS", "Tata Consultancy", "bullish", 4182.5, 2.84, "4.2M", 18, 0.91, "STRONG MOMENTUM", 24.5),
            _build_tile("INFY", "Infosys Ltd", "bullish", 1894.2, 2.16, "7.8M", 14, 0.84, "ACCUMULATION", 28.0),
            _build_tile("TRENT", "Trent Ltd", "bullish", 6945.0, 3.42, "1.9M", 12, 0.94, "BREAKOUT BIAS", 39.2),
            _build_tile("HCLTECH", "HCL Technologies", "bullish", 1762.8, 1.75, "3.1M", 9, 0.78, "BULLISH FLOW", 27.1),
            _build_tile("BHARTIARTL", "Bharti Airtel", "bullish", 1648.3, 1.48, "5.4M", 11, 0.76, "TREND SUPPORT", 31.4),
            _build_tile("SUNPHARMA", "Sun Pharma", "bullish", 1812.6, 1.12, "2.7M", 7, 0.69, "DEFENSIVE BUY", 22.8),
            _build_tile("HDFCBANK", "HDFC Bank", "bearish", 1684.4, -1.94, "16.4M", 29, 0.87, "DISTRIBUTION", 58.6),
            _build_tile("RELIANCE", "Reliance Ind", "bearish", 1294.7, -2.18, "12.9M", 34, 0.90, "SELL PRESSURE", 62.3),
            _build_tile("ICICIBANK", "ICICI Bank", "bearish", 1248.1, -1.46, "11.1M", 22, 0.74, "WEAK BREADTH", 54.0),
            _build_tile("TATAMOTORS", "Tata Motors", "bearish", 814.3, -3.25, "19.8M", 41, 0.95, "ANOMALY SPIKE", 78.4, True),
            _build_tile("ADANIENT", "Adani Enterprises", "bearish", 2490.5, -2.88, "6.3M", 26, 0.89, "HIGH VOLATILITY", 81.2, True),
            _build_tile("SBIN", "State Bank India", "bearish", 792.6, -1.62, "14.2M", 19, 0.72, "RESISTANCE REJECT", 56.1),
        ],
    },
    "nifty500": {
        "bullish_count": 134,
        "bearish_count": 366,
        "hub_marker_value": 26.8,
        "indices": [
            IndexTicker(
                symbol="NIFTY 500",
                value=22614.80,
                change_pct=-0.81,
                sparkline=[22810, 22780, 22740, 22710, 22690, 22650, 22630, 22615],
            ),
            IndexTicker(
                symbol="NIFTY MID",
                value=56420.15,
                change_pct=-0.43,
                sparkline=[56680, 56620, 56590, 56510, 56540, 56490, 56450, 56420],
            ),
        ],
        "tiles": [
            _build_tile("DIXON", "Dixon Tech", "bullish", 15820.0, 4.18, "1.4M", 21, 0.95, "STRONG BREAKOUT", 42.0),
            _build_tile("PERSISTENT", "Persistent Sys", "bullish", 5910.4, 3.05, "1.8M", 16, 0.88, "BULLISH FLOW", 34.2),
            _build_tile("KPITTECH", "KPIT Tech", "bullish", 1482.0, 2.41, "2.9M", 13, 0.82, "ACCUMULATION", 36.5),
            _build_tile("COFORGE", "Coforge Ltd", "bullish", 8412.6, 1.92, "1.1M", 10, 0.76, "TREND SUPPORT", 31.8),
            _build_tile("BSE", "BSE Limited", "bullish", 4680.2, 2.68, "3.6M", 15, 0.86, "MOMENTUM", 46.1),
            _build_tile("SUZLON", "Suzlon Energy", "bearish", 61.4, -3.76, "68.5M", 44, 0.93, "ANOMALY SPIKE", 84.0, True),
            _build_tile("YESBANK", "Yes Bank", "bearish", 19.8, -2.94, "94.1M", 38, 0.85, "HEAVY SUPPLY", 79.5),
            _build_tile("IDEA", "Vodafone Idea", "bearish", 7.9, -4.12, "210M", 52, 0.96, "RISK ALERT", 89.2, True),
            _build_tile("PAYTM", "One97 Comm", "bearish", 864.5, -2.35, "8.2M", 27, 0.81, "DISTRIBUTION", 71.0),
            _build_tile("ZOMATO", "Zomato Ltd", "bearish", 242.7, -1.84, "34.7M", 24, 0.73, "PROFIT BOOKING", 61.4),
        ],
    },
    "crypto": {
        "bullish_count": 64,
        "bearish_count": 36,
        "hub_marker_value": 64.0,
        "indices": [
            IndexTicker(
                symbol="BTC / USD",
                value=98420.50,
                change_pct=2.34,
                sparkline=[95900, 96240, 96800, 96550, 97120, 97680, 98040, 98420],
            ),
            IndexTicker(
                symbol="ETH / USD",
                value=3684.20,
                change_pct=1.78,
                sparkline=[3590, 3605, 3620, 3612, 3640, 3655, 3670, 3684],
            ),
        ],
        "tiles": [
            _build_tile("BTC", "Bitcoin", "bullish", 98420.5, 2.34, "$42.8B", 31, 0.92, "SPOT INFLOW", 48.5),
            _build_tile("SOL", "Solana", "bullish", 228.4, 4.86, "$8.9B", 28, 0.95, "HIGH VELOCITY", 59.2),
            _build_tile("ETH", "Ethereum", "bullish", 3684.2, 1.78, "$21.4B", 22, 0.83, "ACCUMULATION", 46.8),
            _build_tile("AVAX", "Avalanche", "bullish", 46.8, 3.12, "$1.7B", 15, 0.81, "BREAKOUT BIAS", 57.0),
            _build_tile("LINK", "Chainlink", "bullish", 24.9, 2.95, "$1.4B", 14, 0.79, "ORACLE DEMAND", 52.3),
            _build_tile("DOGE", "Dogecoin", "bearish", 0.39, -2.41, "$3.8B", 19, 0.77, "LEVERAGE FLUSH", 74.6, True),
            _build_tile("XRP", "Ripple", "bearish", 2.28, -1.65, "$5.2B", 16, 0.71, "MEAN REVERT", 63.4),
            _build_tile("ADA", "Cardano", "bearish", 1.04, -2.08, "$1.9B", 13, 0.68, "WEAK BID", 60.2),
            _build_tile("SHIB", "Shiba Inu", "bearish", 0.000027, -3.45, "$1.1B", 23, 0.86, "ANOMALY SPIKE", 82.9, True),
        ],
    },
}


def get_market_sentiment(universe: UniverseType = "nifty50") -> MarketSentimentResponse:
    """Return structured market sentiment data for the requested universe."""
    data = _UNIVERSE_DATA.get(universe, _UNIVERSE_DATA["nifty50"])
    return MarketSentimentResponse(
        model_status="scaffold_stub",
        universe=universe,
        bullish_count=data["bullish_count"],
        bearish_count=data["bearish_count"],
        hub_marker_value=data["hub_marker_value"],
        indices=data["indices"],
        tiles=data["tiles"],
    )

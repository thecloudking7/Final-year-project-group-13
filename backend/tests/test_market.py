"""Unit test for the market sentiment front-page router."""


def test_market_sentiment_router(client):
    """GET /api/market/sentiment should return bullish/bearish counts, indices, and tiles."""
    for universe in ("nifty50", "nifty500", "crypto"):
        response = client.get(f"/api/market/sentiment?universe={universe}")
        assert response.status_code == 200
        body = response.json()
        assert body["universe"] == universe
        assert body["bullish_count"] > 0
        assert body["bearish_count"] > 0
        assert len(body["indices"]) >= 2
        assert len(body["tiles"]) >= 6
        assert "informational" in body["disclaimer"].lower()

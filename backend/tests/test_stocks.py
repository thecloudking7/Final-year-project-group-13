"""Unit tests for the stock prediction routers."""


def test_stocks_predict_router(client, analyst_headers):
    """POST /api/v1/stocks/predict should preserve v1 fields and disclaimer."""
    payload = {
        "ticker": "AAPL",
        "horizon_days": 7,
        "lookback_days": 15,
    }
    response = client.post("/api/v1/stocks/predict", json=payload, headers=analyst_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["ticker"] == "AAPL"
    assert len(body["series"]) >= 7
    assert any(point["kind"] == "forecast" for point in body["series"])
    assert body["disclaimer"] == "Predictions are informational, not financial advice."


def test_stocks_get_predict_and_history_endpoints(client, analyst_headers, admin_headers):
    """Verify JWT-protected GET /api/stocks/predict and GET /api/stocks/history."""
    # Unauthenticated requests must be rejected
    unauth_pred = client.get("/api/stocks/predict?symbol=RELIANCE.NS&days=5")
    assert unauth_pred.status_code in (401, 403)
    unauth_hist = client.get("/api/stocks/history?symbol=RELIANCE.NS")
    assert unauth_hist.status_code in (401, 403)

    # Authenticated Analyst GET /api/stocks/predict
    pred_resp = client.get(
        "/api/stocks/predict?symbol=RELIANCE.NS&days=5",
        headers=analyst_headers,
    )
    assert pred_resp.status_code == 200
    pred_body = pred_resp.json()
    assert pred_body["ticker"] == "RELIANCE.NS"
    assert pred_body["model_status"] == "trained_artifact"
    assert pred_body["best_model"] in {"LSTM", "GRU", "TemporalTransformer"}
    assert "indicators" in pred_body and pred_body["indicators"]["rsi_14"] >= 0.0
    assert set(pred_body["backtest_metrics"].keys()) == {
        "LSTM",
        "GRU",
        "TemporalTransformer",
    }
    forecast_pts = [pt for pt in pred_body["series"] if pt["kind"] == "forecast"]
    assert len(forecast_pts) == 5
    assert all(
        pt["lower_bound"] is not None and pt["upper_bound"] is not None
        for pt in forecast_pts
    )
    assert pred_body["disclaimer"] == "Predictions are informational, not financial advice."
    assert pred_body["news_sentiment"] is not None
    assert -1.0 <= pred_body["news_sentiment"]["average_score"] <= 1.0
    assert pred_body["news_sentiment"]["sentiment_source"] in {"finbert", "fallback_lexicon"}
    assert len(pred_body["news_sentiment"]["headlines"]) >= 1

    # Authenticated Admin GET /api/stocks/history
    hist_resp = client.get(
        "/api/stocks/history?symbol=TCS.NS&days=45",
        headers=admin_headers,
    )
    assert hist_resp.status_code == 200
    hist_body = hist_resp.json()
    assert hist_body["symbol"] == "TCS.NS"
    assert len(hist_body["points"]) == 45
    first_pt = hist_body["points"][0]
    for field in ("open", "high", "low", "close", "volume", "sma_20", "bb_upper", "bb_lower", "rsi_14", "macd"):
        assert field in first_pt
    assert hist_body["disclaimer"] == "Predictions are informational, not financial advice."


def test_news_sentiment_finbert_download_failure_fallback(monkeypatch):
    """Module must degrade cleanly to fallback_lexicon when FinBERT download fails."""
    from ml.stocks import news_sentiment

    news_sentiment._load_finbert_pipeline.cache_clear()

    def _boom():
        raise RuntimeError("Simulated HuggingFace download failure")

    monkeypatch.setattr(news_sentiment, "_load_finbert_pipeline", _boom)
    result = news_sentiment.get_ticker_news_sentiment("RELIANCE.NS")
    assert result["sentiment_source"] == "fallback_lexicon"
    assert -1.0 <= result["average_score"] <= 1.0
    assert result["headline_count"] >= 1
    assert result["label"] in {"bullish", "neutral", "bearish"}

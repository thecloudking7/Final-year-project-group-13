"""Unit tests for the fraud detection routers."""


def test_fraud_predict_router(client, analyst_headers):
    """POST /api/v1/fraud/predict should score transaction and include SHAP + disclaimer."""
    payload = {
        "transaction_id": "TXN-TEST-01",
        "amount": 1850.0,
        "time_seconds": 3600.0,
        "pca_features": {"V14": -3.1, "V17": -2.0, "V12": -1.2},
    }
    response = client.post("/api/v1/fraud/predict", json=payload, headers=analyst_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["transaction_id"] == "TXN-TEST-01"
    assert 0.0 <= body["fraud_probability"] <= 1.0
    assert len(body["top_shap_factors"]) > 0
    assert "informational" in body["disclaimer"].lower()


def test_fraud_score_and_alerts_endpoints(client, analyst_headers, admin_headers):
    """Verify JWT-protected POST /api/fraud/score and GET /api/fraud/alerts."""
    # Unauthenticated request must be rejected
    unauth = client.post(
        "/api/fraud/score",
        json={
            "transaction_id": "TXN-UNAUTH",
            "amount": 2500.0,
            "hour": 2,
            "distance_km": 450.0,
            "txns_24h": 12,
        },
    )
    assert unauth.status_code in (401, 403)

    # High-risk transaction scored by Analyst should be flagged (>65) and persisted
    high_risk_payload = {
        "transaction_id": "TXN-HIGH-99",
        "amount": 2800.0,
        "hour": 2,
        "distance_km": 520.0,
        "txns_24h": 14,
    }
    score_resp = client.post(
        "/api/fraud/score",
        json=high_risk_payload,
        headers=analyst_headers,
    )
    assert score_resp.status_code == 200
    score_body = score_resp.json()
    assert score_body["transaction_id"] == "TXN-HIGH-99"
    assert 0.0 <= score_body["risk_score"] <= 100.0
    assert score_body["risk_score"] > 65.0
    assert score_body["flag"] is True
    assert len(score_body["reason_codes"]) > 0
    assert len(score_body["top_shap_features"]) == 4
    assert score_body["disclaimer"] == "Predictions are informational, not financial advice."

    # Alerts endpoint accessible by Admin/Analyst should return the flagged transaction
    alerts_resp = client.get("/api/fraud/alerts", headers=admin_headers)
    assert alerts_resp.status_code == 200
    alerts_body = alerts_resp.json()
    assert alerts_body["total"] >= 1
    assert any(item["transaction_id"] == "TXN-HIGH-99" for item in alerts_body["alerts"])
    assert alerts_body["disclaimer"] == "Predictions are informational, not financial advice."

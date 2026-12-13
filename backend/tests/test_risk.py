"""Unit tests for the risk assessment routers."""


def test_risk_assess_router(client, analyst_headers):
    """POST /api/v1/risk/assess should preserve v1 fields and disclaimer."""
    payload = {
        "portfolio_name": "Balanced Test Portfolio",
        "portfolio_value_usd": 100000.0,
        "confidence_level": 0.95,
        "debt_to_income_ratio": 0.25,
        "positions": [
            {"ticker": "AAPL", "weight": 0.6, "annual_volatility": 0.25},
            {"ticker": "BND", "weight": 0.4, "annual_volatility": 0.07},
        ],
    }
    response = client.post("/api/v1/risk/assess", json=payload, headers=analyst_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["portfolio_name"] == "Balanced Test Portfolio"
    assert 0.0 <= body["overall_risk_score"] <= 100.0
    assert body["value_at_risk_usd"] > 0.0
    assert body["risk_tier"] in {"low", "moderate", "high"}
    assert body["disclaimer"] == "Predictions are informational, not financial advice."


def test_credit_and_portfolio_risk_endpoints(client, analyst_headers, admin_headers):
    """Verify JWT-protected POST /api/risk/credit and POST /api/risk/portfolio."""
    credit_payload = {
        "applicant_id": "APP-UNIT-01",
        "income": 32000.0,
        "age": 24,
        "debt_ratio": 0.72,
        "credit_history_years": 1.5,
        "late_payments": 4,
    }
    # Unauthenticated request must be rejected
    assert client.post("/api/risk/credit", json=credit_payload).status_code in (401, 403)

    credit_resp = client.post("/api/risk/credit", json=credit_payload, headers=analyst_headers)
    assert credit_resp.status_code == 200
    cbody = credit_resp.json()
    assert cbody["applicant_id"] == "APP-UNIT-01"
    assert 0.0 <= cbody["default_probability"] <= 1.0
    assert cbody["risk_band"] in {"Low", "Medium", "High"}
    assert len(cbody["top_shap_reasons"]) == 5
    assert cbody["model_status"] == "trained_artifact"
    assert cbody["disclaimer"] == "Predictions are informational, not financial advice."

    portfolio_payload = {
        "portfolio_name": "Nifty Leaders",
        "portfolio_value": 100000.0,
        "positions": [
            {"symbol": "RELIANCE.NS", "weight": 0.4},
            {"symbol": "TCS.NS", "weight": 0.35},
            {"symbol": "INFY.NS", "weight": 0.25},
        ],
    }
    assert client.post("/api/risk/portfolio", json=portfolio_payload).status_code in (401, 403)

    port_resp = client.post("/api/risk/portfolio", json=portfolio_payload, headers=admin_headers)
    assert port_resp.status_code == 200
    pbody = port_resp.json()
    assert pbody["annual_volatility_pct"] > 0.0
    assert pbody["var_99"] >= pbody["var_95"] >= 0.0
    assert pbody["cvar_99"] >= pbody["var_99"]
    assert len(pbody["monte_carlo"]) == 31  # Day 0 + 30 days
    assert len(pbody["stress_tests"]) == 4
    assert pbody["disclaimer"] == "Predictions are informational, not financial advice."

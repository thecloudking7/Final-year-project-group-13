"""Unit tests for the business performance analysis routers and analytics."""

import pytest


def test_business_analyze_router(client, analyst_headers):
    """POST /api/v1/business/analyze should preserve v1 KPI fields and disclaimer."""
    payload = {
        "company_name": "Acme FinTech",
        "forecast_periods": 2,
        "records": [
            {"period": "2026-01", "revenue": 100000.0, "operating_cost": 70000.0, "customers": 300},
            {"period": "2026-02", "revenue": 115000.0, "operating_cost": 75000.0, "customers": 340},
            {"period": "2026-03", "revenue": 125000.0, "operating_cost": 78000.0, "customers": 380},
        ],
    }
    response = client.post("/api/v1/business/analyze", json=payload, headers=analyst_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["company_name"] == "Acme FinTech"
    assert body["total_revenue"] == 340000.0
    assert len(body["timeline"]) == 5
    assert any(item["kind"] == "forecast" for item in body["timeline"])
    assert body["disclaimer"] == "Predictions are informational, not financial advice."


def test_business_sample_and_upload_endpoints(client, analyst_headers, admin_headers):
    """Verify JWT-protected GET /api/business/sample and POST /api/business/analyze."""
    assert client.get("/api/business/sample").status_code in (401, 403)
    assert client.post("/api/business/analyze").status_code in (401, 403)

    sample_resp = client.get("/api/business/sample", headers=analyst_headers)
    assert sample_resp.status_code == 200
    assert "text/csv" in sample_resp.headers["content-type"]
    csv_bytes = sample_resp.content

    upload_resp = client.post(
        "/api/business/analyze",
        files={"file": ("sample.csv", csv_bytes, "text/csv")},
        headers=admin_headers,
    )
    assert upload_resp.status_code == 200
    body = upload_resp.json()
    assert 0.0 <= body["financial_health_score"] <= 100.0
    assert len(body["forecast"]) == 6
    assert len(body["anomalies"]) >= 1
    assert 3 <= len(body["insights"]) <= 5
    assert body["disclaimer"] == "Predictions are informational, not financial advice."

    # Missing required columns should return clear 400 error
    bad_csv = b"date,revenue\n2026-01-01,1000\n2026-02-01,1100\n2026-03-01,1200\n"
    bad_resp = client.post(
        "/api/business/analyze",
        files={"file": ("bad.csv", bad_csv, "text/csv")},
        headers=analyst_headers,
    )
    assert bad_resp.status_code == 400
    assert "missing required column" in bad_resp.json()["detail"].lower()


def test_business_analytics_pipeline_and_missing_column_validation():
    """Verify pure-Python CSV analytics, flexible aliases, and validation errors."""
    from ml.business.analytics import (
        generate_sample_financials_csv,
        parse_financial_file,
        run_business_analytics_pipeline,
    )

    sample_csv = generate_sample_financials_csv().encode("utf-8")
    result = run_business_analytics_pipeline(sample_csv, "sample.csv", "Sample Corp")
    assert result["periods_analyzed"] == 18
    assert len([pt for pt in result["timeline"] if pt["kind"] == "forecast"]) == 6
    assert len(result["anomalies"]) >= 1
    assert 0.0 <= result["financial_health_score"] <= 100.0
    assert 3 <= len(result["insights"]) <= 5

    # Flexible alias detection
    aliased_csv = (
        "Month,Sales,Operating Cost,Net Income,Cashflow,Total Assets,Total Debt,"
        "Short Term Assets,Short Term Liabilities\n"
        "2026-01-01,100000,60000,40000,35000,500000,200000,180000,90000\n"
        "2026-02-01,110000,64000,46000,41000,520000,195000,190000,92000\n"
        "2026-03-01,118000,67000,51000,45000,540000,190000,205000,94000\n"
    ).encode("utf-8")
    parsed = parse_financial_file(aliased_csv, "aliased.csv")
    assert len(parsed) == 3

    with pytest.raises(ValueError, match="Missing required column"):
        parse_financial_file(b"date,revenue\n2026-01-01,100\n2026-02-01,200\n2026-03-01,300\n", "bad.csv")

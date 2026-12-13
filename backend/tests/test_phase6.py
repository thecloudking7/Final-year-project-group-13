"""Unit tests for Phase 6 Overall Health Score, Explainability, Reports, Admin RBAC, and OpenAPI."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.database import Base


def test_health_score_explainability_reports_and_admin_rbac(
    client, analyst_headers, admin_headers
):
    """Verify /api/health-score, /api/explainability/summary, /api/reports/export, and Admin RBAC."""
    # 1. Overall Health Score (public)
    hs_resp = client.get("/api/health-score")
    assert hs_resp.status_code == 200
    hs = hs_resp.json()
    assert 0.0 <= hs["overall_score"] <= 100.0
    assert hs["status_band"] in {"Strong", "Moderate", "Elevated Risk"}
    assert len(hs["breakdown"]) == 4
    assert hs["disclaimer"] == "Predictions are informational, not financial advice."

    # 2. Explainability summary (JWT protected)
    assert client.get("/api/explainability/summary").status_code in (401, 403)
    exp_resp = client.get("/api/explainability/summary", headers=analyst_headers)
    assert exp_resp.status_code == 200
    exp = exp_resp.json()
    assert len(exp["fraud_model"]["features"]) == 4
    assert len(exp["credit_risk_model"]["features"]) == 5
    assert exp["disclaimer"] == "Predictions are informational, not financial advice."

    # 3. Reports Export (CSV & PDF)
    report_payload = {
        "module_name": "Risk Assessment",
        "format": "csv",
        "title": "Test Risk Report",
        "summary_metrics": {"Sharpe": 0.81, "VaR95": 1100.82},
        "chart_points": [{"label": "D1", "value": 100.0}, {"label": "D2", "value": 102.5}],
        "notes": ["Strong Sharpe ratio"],
    }
    csv_resp = client.post("/api/reports/export", json=report_payload, headers=analyst_headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert b"Predictions are informational, not financial advice." in csv_resp.content

    report_payload["format"] = "pdf"
    pdf_resp = client.post("/api/reports/export", json=report_payload, headers=analyst_headers)
    assert pdf_resp.status_code == 200
    assert "application/pdf" in pdf_resp.headers["content-type"]
    assert pdf_resp.content.startswith(b"%PDF-")

    # 4. Admin User Management RBAC
    assert client.get("/api/v1/auth/admin/users", headers=analyst_headers).status_code == 403
    users_resp = client.get("/api/v1/auth/admin/users", headers=admin_headers)
    assert users_resp.status_code == 200
    users = users_resp.json()
    assert len(users) >= 2


def test_phase6_services_pure_python():
    """Verify Phase 6 services, PDF chart embedding, and Swagger /docs schema without sockets."""
    from backend.app.main import app
    from backend.app.schemas.phase6 import ReportExportRequest, ReportSeriesPoint
    from backend.app.services.explainability_service import get_explainability_summary
    from backend.app.services.health_score_service import compute_overall_health_score
    from backend.app.services.report_service import generate_csv_report, generate_pdf_report

    # Isolated in-memory SQLite session
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    try:
        hs = compute_overall_health_score(db)
        assert 0.0 <= hs.overall_score <= 100.0
        assert len(hs.breakdown) == 4
        assert hs.disclaimer == "Predictions are informational, not financial advice."
    finally:
        db.close()

    exp = get_explainability_summary()
    assert len(exp.fraud_model.features) == 4
    assert len(exp.credit_risk_model.features) == 5
    assert exp.disclaimer == "Predictions are informational, not financial advice."

    req = ReportExportRequest(
        module_name="Fraud Detection",
        format="pdf",
        title="Pure Python Export Check",
        summary_metrics={"RiskScore": 92.5},
        chart_points=[ReportSeriesPoint(label="distance_km", value=4.5)],
        notes=["HIGH_AMOUNT_OUTLIER"],
    )
    csv_bytes = generate_csv_report(req)
    assert b"Predictions are informational, not financial advice." in csv_bytes

    pdf_bytes = generate_pdf_report(req)
    assert pdf_bytes.startswith(b"%PDF-")
    assert b"/Image" in pdf_bytes
    assert b"Predictions are informational, not financial advice." in pdf_bytes

    # Verify Swagger OpenAPI schema includes all endpoints and example requests
    schema = app.openapi()
    for path in (
        "/health",
        "/api/health-score",
        "/api/market/sentiment",
        "/api/fraud/score",
        "/api/fraud/alerts",
        "/api/stocks/predict",
        "/api/stocks/history",
        "/api/risk/credit",
        "/api/risk/portfolio",
        "/api/business/analyze",
        "/api/business/sample",
        "/api/explainability/summary",
        "/api/reports/export",
        "/api/v1/auth/admin/users",
    ):
        assert path in schema["paths"], f"Missing {path} in OpenAPI schema"

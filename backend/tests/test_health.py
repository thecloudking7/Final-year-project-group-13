"""Unit test for the health-check endpoint."""


def test_health_check_returns_ok(client):
    """GET /health should return 200 with ok status and disclaimer."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app_name"] == "FinSight AI"
    assert body["database"] == "ok"
    assert "not financial" in body["disclaimer"].lower() or "informational" in body["disclaimer"].lower()

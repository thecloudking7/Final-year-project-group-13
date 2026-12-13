"""Unit tests for JWT authentication and Analyst/Admin RBAC."""


def test_login_and_rbac_enforcement(client, analyst_headers, admin_headers):
    """Verify JWT login, /me profile, and Admin-only RBAC protection."""
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@finsight.ai", "password": "AnalystPass123!"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["token_type"] == "bearer"
    assert login_resp.json()["role"] == "analyst"

    me_resp = client.get("/api/v1/auth/me", headers=analyst_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "analyst@finsight.ai"

    # Analyst should be forbidden from Admin-only endpoint
    forbidden_resp = client.get("/api/v1/auth/admin/status", headers=analyst_headers)
    assert forbidden_resp.status_code == 403

    # Admin should succeed
    admin_resp = client.get("/api/v1/auth/admin/status", headers=admin_headers)
    assert admin_resp.status_code == 200
    assert admin_resp.json()["requested_by"] == "admin@finsight.ai"

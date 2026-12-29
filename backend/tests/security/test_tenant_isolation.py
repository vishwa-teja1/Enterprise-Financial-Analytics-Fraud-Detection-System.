import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _register_and_login(prefix: str):
    email = f"{prefix}_{uuid.uuid4().hex[:6]}@efad.io"
    password = "SecurePassword123!"
    client.post("/api/auth/register", json={
        "email": email,
        "full_name": f"User {prefix}",
        "password": password,
    })
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_unauthenticated_and_invalid_token():
    assert client.get("/api/transactions").status_code == 401
    assert client.get("/api/analytics/overview").status_code == 401
    assert client.get("/api/reports").status_code == 401
    assert client.get("/api/audit-logs").status_code == 401

    bad_headers = {"Authorization": "Bearer invalid.jwt.token"}
    assert client.get("/api/transactions", headers=bad_headers).status_code == 401


def test_cross_user_data_isolation():
    headers_a = _register_and_login("user_a")
    headers_b = _register_and_login("user_b")

    # User A creates a transaction
    txn_res = client.post("/api/transactions", headers=headers_a, json={
        "customer_code": "CUST-A-001",
        "amount": 5000.00,
        "transaction_type": "Wire Transfer",
        "timestamp": "2026-12-10T10:00:00Z",
        "sender_account": "ACC-A-1111",
        "receiver_account": "EXT-A-9999",
        "location": "New York US",
        "merchant_category": "Financial Services",
        "payment_method": "Wire",
    })
    assert txn_res.status_code == 201
    txn_id = txn_res.json()["id"]

    # User A generates a report
    rep_res = client.post("/api/reports/generate", headers=headers_a, json={
        "title": "User A Confidential Report",
        "report_format": "CSV",
    })
    assert rep_res.status_code == 200
    a_reports = client.get("/api/reports", headers=headers_a).json()
    assert len(a_reports) >= 1
    rep_id = a_reports[0]["id"]

    # User B must NOT see User A's transaction, analytics, or report
    b_txns = client.get("/api/transactions", headers=headers_b).json()
    assert b_txns["total"] == 0

    assert client.get(f"/api/transactions/{txn_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/transactions/{txn_id}", headers=headers_b).status_code == 404

    b_overview = client.get("/api/analytics/overview", headers=headers_b).json()
    assert b_overview["total_transactions"] == 0

    b_reports = client.get("/api/reports", headers=headers_b).json()
    assert len(b_reports) == 0
    assert client.get(f"/api/reports/{rep_id}/download", headers=headers_b).status_code == 404


def test_sql_injection_in_search():
    headers = _register_and_login("sqli_user")
    res = client.get("/api/transactions?search=' OR '1'='1", headers=headers)
    assert res.status_code == 200
    assert res.json()["total"] == 0

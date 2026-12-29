import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_auth_and_transactions_flow():
    email = "test_analyst@efad.io"
    client.post("/api/auth/register", json={
        "email": email,
        "full_name": "Test Analyst",
        "password": "StrongPassword123!",
        "role": "Analyst",
    })
    login_res = client.post("/api/auth/login", json={
        "email": email,
        "password": "StrongPassword123!",
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    txn_res = client.post("/api/transactions", headers=headers, json={
        "customer_code": "CUST-TEST-01",
        "amount": 250.75,
        "transaction_type": "Purchase",
        "timestamp": "2026-12-01T10:00:00Z",
        "sender_account": "ACC-TEST-1",
        "receiver_account": "MER-TEST-1",
        "location": "New York US",
        "merchant_category": "Retail",
        "payment_method": "Credit Card",
    })
    assert txn_res.status_code == 201

    ov_res = client.get("/api/analytics/overview", headers=headers)
    assert ov_res.status_code == 200
    assert ov_res.json()["total_transactions"] >= 1

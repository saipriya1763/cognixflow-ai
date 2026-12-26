from fastapi.testclient import TestClient
from backend.api.main import app
from backend.models.database import Base, engine
from backend.services.seed import seed
from backend.security.config import API_BEARER_TOKEN

client = TestClient(app)

def setup_module():
    Base.metadata.create_all(bind=engine)
    seed()

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_auth_required():
    res = client.get("/api/v1/transactions/TXN10025")
    assert res.status_code == 401

def test_transaction_and_chat_flow():
    headers = {"Authorization": f"Bearer {API_BEARER_TOKEN}"}

    txn = client.get("/api/v1/transactions/TXN10025", headers=headers)
    assert txn.status_code == 200
    assert txn.json()["eligible_for_dispute"] is True

    chat = client.post(
        "/api/v1/chat/message",
        headers=headers,
        json={
            "customer_id": "CUST101",
            "transaction_id": "TXN10025",
            "message": "My payment of 2500 failed and was deducted",
        },
    )
    assert chat.status_code == 200
    assert chat.json()["intent"] == "FAILED_TRANSACTION_DISPUTE"

    dispute = client.post(
        "/api/v1/disputes",
        headers=headers,
        json={
            "transaction_id": "TXN10025",
            "customer_id": "CUST101",
            "reason": "Failed debit on UPI/IMPS transaction",
        },
    )
    assert dispute.status_code == 201
    assert dispute.json()["status"] == "PENDING_APPROVAL"

    summary = client.get("/api/v1/analytics/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["audit_events"] >= 1

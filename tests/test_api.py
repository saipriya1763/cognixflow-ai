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
    res = client.get('/health')
    assert res.status_code == 200
    assert res.json()['status'] == 'ok'

def test_auth_required():
    res = client.get('/api/v1/transactions/TXN10025')
    assert res.status_code == 401

def test_transaction_chat_idempotent_dispute_and_approval():
    headers = {'Authorization': f'Bearer {API_BEARER_TOKEN}'}
    txn = client.get('/api/v1/transactions/TXN10025', headers=headers)
    assert txn.status_code == 200
    assert txn.json()['eligible_for_dispute'] is True

    chat = client.post('/api/v1/chat/message', headers=headers, json={'customer_id': 'CUST101', 'transaction_id': 'TXN10025', 'message': 'My payment of 2500 failed and was deducted'})
    assert chat.status_code == 200
    assert chat.json()['intent'] == 'FAILED_TRANSACTION_DISPUTE'

    idem_headers = {**headers, 'Idempotency-Key': 'idem-txn10025-1'}
    d1 = client.post('/api/v1/disputes', headers=idem_headers, json={'transaction_id': 'TXN10025', 'customer_id': 'CUST101', 'reason': 'Failed debit on UPI/IMPS'})
    d2 = client.post('/api/v1/disputes', headers=idem_headers, json={'transaction_id': 'TXN10025', 'customer_id': 'CUST101', 'reason': 'Failed debit on UPI/IMPS'})
    assert d1.status_code == 201 and d2.status_code == 201
    assert d1.json()['id'] == d2.json()['id']

    block = client.post('/api/v1/cards/block-request', headers=headers, json={'customer_id': 'CUST101', 'reason': 'Suspected compromise'})
    assert block.status_code == 202
    approval_id = block.json()['approval_id']

    decision = client.post(f'/api/v1/approvals/{approval_id}/decision', headers=headers, json={'decision': 'APPROVED', 'decided_by': 'ops-lead'})
    assert decision.status_code == 200
    assert decision.json()['status'] == 'APPROVED'

def test_knowledge_search():
    headers = {'Authorization': f'Bearer {API_BEARER_TOKEN}'}
    res = client.get('/api/v1/knowledge/search?q=dispute', headers=headers)
    assert res.status_code == 200
    assert len(res.json()['matches']) >= 1

def test_console_route():
    res = client.get("/console")
    assert res.status_code == 200
    assert "CognixFlow AI" in res.text

def test_approval_conflict_and_watsonx_status():
    headers = {'Authorization': f'Bearer {API_BEARER_TOKEN}'}
    block = client.post('/api/v1/cards/block-request', headers=headers, json={'customer_id': 'CUST101', 'reason': 'Conflict check'})
    assert block.status_code == 202
    approval_id = block.json()['approval_id']

    first = client.post(f'/api/v1/approvals/{approval_id}/decision', headers=headers, json={'decision': 'APPROVED', 'decided_by': 'ops-lead'})
    assert first.status_code == 200

    second = client.post(f'/api/v1/approvals/{approval_id}/decision', headers=headers, json={'decision': 'REJECTED', 'decided_by': 'ops-lead'})
    assert second.status_code == 409

    wx = client.get('/api/v1/integrations/watsonx/status', headers=headers)
    assert wx.status_code == 200
    assert 'mode' in wx.json()

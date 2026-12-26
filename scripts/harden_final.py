from pathlib import Path

# A. Add DisputeIdempotency model to backend/models/entities.py
models_path = Path("backend/models/entities.py")
msrc = models_path.read_text(encoding="utf-8")
if "class DisputeIdempotency" not in msrc:
    msrc += """

class DisputeIdempotency(Base):
    __tablename__ = "dispute_idempotency"

    idempotency_key = Column(String, primary_key=True, index=True)
    dispute_id = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
"""
    models_path.write_text(msrc, encoding="utf-8")

# B. Update backend/api/routes.py for SQLite idempotency, 409 approval lock, and watsonx status
routes_path = Path("backend/api/routes.py")
rsrc = routes_path.read_text(encoding="utf-8")

if "DisputeIdempotency" not in rsrc:
    rsrc = rsrc.replace(
        "from backend.models.entities import Customer, Transaction, Dispute, Ticket, Approval, AuditLog",
        "from backend.models.entities import Customer, Transaction, Dispute, Ticket, Approval, AuditLog, DisputeIdempotency",
        1,
    )

old_idem = """    if idempotency_key and idempotency_key in _IDEMPOTENCY_DISPUTES:
        existing = db.query(Dispute).filter_by(id=_IDEMPOTENCY_DISPUTES[idempotency_key]).first()
        if existing:
            return existing"""

new_idem = """    if idempotency_key:
        rec = db.query(DisputeIdempotency).filter_by(idempotency_key=idempotency_key).first()
        if rec:
            existing = db.query(Dispute).filter_by(id=rec.dispute_id).first()
            if existing:
                return existing
        if idempotency_key in _IDEMPOTENCY_DISPUTES:
            existing = db.query(Dispute).filter_by(id=_IDEMPOTENCY_DISPUTES[idempotency_key]).first()
            if existing:
                return existing"""

if old_idem in rsrc:
    rsrc = rsrc.replace(old_idem, new_idem, 1)

old_save = """    if idempotency_key:
        _IDEMPOTENCY_DISPUTES[idempotency_key] = dispute.id"""

new_save = """    if idempotency_key:
        db.add(DisputeIdempotency(idempotency_key=idempotency_key, dispute_id=dispute.id))
        db.commit()
        _IDEMPOTENCY_DISPUTES[idempotency_key] = dispute.id"""

if old_save in rsrc:
    rsrc = rsrc.replace(old_save, new_save, 1)

old_decide = """    approval.status = payload.decision"""
new_decide = """    if approval.status != 'PENDING':
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f'Approval already finalized as {approval.status}',
        )
    approval.status = payload.decision"""

if old_decide in rsrc:
    rsrc = rsrc.replace(old_decide, new_decide, 1)

if "/integrations/watsonx/status" not in rsrc:
    status_route = """@router.get('/integrations/watsonx/status')
def watsonx_status():
    from backend.integrations.watsonx_adapter import get_watsonx_status
    return get_watsonx_status()

"""
    anchor = "@router.get('/analytics/summary')"
    if anchor in rsrc:
        rsrc = rsrc.replace(anchor, status_route + anchor, 1)

routes_path.write_text(rsrc, encoding="utf-8")

# C. Add tests for 409 conflict and watsonx status
tests_path = Path("tests/test_api.py")
tsrc = tests_path.read_text(encoding="utf-8")
if "def test_approval_conflict_and_watsonx_status" not in tsrc:
    tsrc += """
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
"""
    tests_path.write_text(tsrc, encoding="utf-8")

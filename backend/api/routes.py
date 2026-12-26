from datetime import datetime, timezone
from pathlib import Path
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.models.database import get_db
from backend.models.entities import Customer, Transaction, Dispute, Ticket, Approval, AuditLog, DisputeIdempotency
from backend.security.auth import require_bearer_token

router = APIRouter(prefix='/api/v1', dependencies=[Depends(require_bearer_token)])
_IDEMPOTENCY_DISPUTES: dict[str, str] = {}

class ChatRequest(BaseModel):
    customer_id: str = Field(..., min_length=3)
    message: str = Field(..., min_length=3)
    transaction_id: str | None = None

class DisputeCreate(BaseModel):
    transaction_id: str
    customer_id: str
    reason: str = Field(..., min_length=5)

class CardBlockRequest(BaseModel):
    customer_id: str
    reason: str = Field(..., min_length=5)

class TicketCreate(BaseModel):
    customer_id: str
    category: str
    priority: str = 'P2'
    summary: str = Field(..., min_length=5)

class ApprovalCreate(BaseModel):
    action_type: str
    target_id: str
    requested_by: str

class ApprovalDecision(BaseModel):
    decision: str = Field(..., pattern='^(APPROVED|REJECTED)$')
    decided_by: str = Field(..., min_length=2)

def _audit(db: Session, actor: str, action: str, resource_type: str, resource_id: str, details: str):
    db.add(AuditLog(actor=actor, action=action, resource_type=resource_type, resource_id=resource_id, details=details))

@router.post('/chat/message')
def process_chat(payload: ChatRequest, db: Session = Depends(get_db)):
    msg = payload.message.lower()
    if 'deducted' in msg or 'failed' in msg or 'dispute' in msg:
        intent = 'FAILED_TRANSACTION_DISPUTE'
        txn = db.query(Transaction).filter_by(id=payload.transaction_id or 'TXN10025').first()
        eligible = bool(txn and txn.eligible_for_dispute)
        reply = (
            f'Transaction {txn.id} ({txn.currency} {txn.amount}) is {txn.status} and {txn.debit_status}. '
            'It is eligible for dispute—please confirm before I submit.'
            if eligible else 'Unable to confirm dispute eligibility automatically; routing to support.'
        )
        next_action = 'CONFIRM_DISPUTE' if eligible else 'ESCALATE_TICKET'
    elif 'block' in msg or 'card' in msg:
        intent = 'CARD_BLOCK_REQUEST'
        reply = 'Card blocking requires authorization and human approval before taking effect.'
        next_action = 'REQUEST_APPROVAL'
    else:
        intent = 'GENERAL_ENQUIRY'
        reply = 'I can check transaction status, guide disputes, or open a support ticket.'
        next_action = 'NONE'
    _audit(db, 'watsonx-assistant-adapter', 'CHAT_INTENT', 'customer', payload.customer_id, f'intent={intent}')
    db.commit()
    return {'intent': intent, 'reply': reply, 'next_action': next_action}

@router.get('/customers/{customer_id}')
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter_by(id=customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Customer not found')
    return customer

@router.get('/transactions/{txn_id}')
def get_transaction(txn_id: str, db: Session = Depends(get_db)):
    txn = db.query(Transaction).filter_by(id=txn_id).first()
    if not txn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Transaction not found')
    return txn

@router.post('/disputes', status_code=status.HTTP_201_CREATED)
def create_dispute(
    payload: DisputeCreate,
    idempotency_key: str | None = Header(default=None, alias='Idempotency-Key'),
    db: Session = Depends(get_db),
):
    if idempotency_key:
        rec = db.query(DisputeIdempotency).filter_by(idempotency_key=idempotency_key).first()
        if rec:
            existing = db.query(Dispute).filter_by(id=rec.dispute_id).first()
            if existing:
                return existing
        if idempotency_key in _IDEMPOTENCY_DISPUTES:
            existing = db.query(Dispute).filter_by(id=_IDEMPOTENCY_DISPUTES[idempotency_key]).first()
            if existing:
                return existing
    txn = db.query(Transaction).filter_by(id=payload.transaction_id).first()
    if not txn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Transaction not found')
    dispute_id = f'DSP-{int(datetime.now(timezone.utc).timestamp() * 1000)}'
    dispute = Dispute(id=dispute_id, transaction_id=payload.transaction_id, customer_id=payload.customer_id, reason=payload.reason, status='PENDING_APPROVAL')
    db.add(dispute)
    _audit(db, 'orchestrate-agent', 'CREATE_DISPUTE', 'dispute', dispute_id, payload.reason)
    db.commit()
    db.refresh(dispute)
    if idempotency_key:
        db.add(DisputeIdempotency(idempotency_key=idempotency_key, dispute_id=dispute.id))
        db.commit()
        _IDEMPOTENCY_DISPUTES[idempotency_key] = dispute.id
    return dispute

@router.post('/cards/block-request', status_code=status.HTTP_202_ACCEPTED)
def request_card_block(payload: CardBlockRequest, db: Session = Depends(get_db)):
    approval_id = f'APR-{int(datetime.now(timezone.utc).timestamp() * 1000)}'
    db.add(Approval(id=approval_id, action_type='BLOCK_CARD', target_id=payload.customer_id, requested_by='customer-portal', status='PENDING'))
    _audit(db, 'customer-portal', 'CARD_BLOCK_REQUESTED', 'customer', payload.customer_id, payload.reason)
    db.commit()
    return {'approval_id': approval_id, 'status': 'PENDING_HUMAN_APPROVAL'}

@router.post('/tickets', status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    ticket_id = f'TKT-{int(datetime.now(timezone.utc).timestamp() * 1000)}'
    ticket = Ticket(id=ticket_id, customer_id=payload.customer_id, category=payload.category, priority=payload.priority, summary=payload.summary)
    db.add(ticket)
    _audit(db, 'agent-assist', 'CREATE_TICKET', 'ticket', ticket_id, payload.summary)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.get('/tickets/{ticket_id}')
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Ticket not found')
    return ticket

@router.get('/approvals')
def list_approvals(status_filter: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Approval)
    if status_filter:
        q = q.filter_by(status=status_filter)
    return q.order_by(Approval.created_at.desc()).all()

@router.post('/approvals', status_code=status.HTTP_201_CREATED)
def create_approval(payload: ApprovalCreate, db: Session = Depends(get_db)):
    approval_id = f'APR-{int(datetime.now(timezone.utc).timestamp() * 1000)}'
    approval = Approval(id=approval_id, action_type=payload.action_type, target_id=payload.target_id, requested_by=payload.requested_by)
    db.add(approval)
    _audit(db, payload.requested_by, 'SUBMIT_APPROVAL', 'approval', approval_id, payload.action_type)
    db.commit()
    db.refresh(approval)
    return approval

@router.post('/approvals/{approval_id}/decision')
def decide_approval(approval_id: str, payload: ApprovalDecision, db: Session = Depends(get_db)):
    approval = db.query(Approval).filter_by(id=approval_id).first()
    if not approval:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Approval not found')
    if approval.status != 'PENDING':
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f'Approval already finalized as {approval.status}',
        )
    approval.status = payload.decision
    _audit(db, payload.decided_by, f'APPROVAL_{payload.decision}', 'approval', approval_id, f'target={approval.target_id}')
    db.commit()
    db.refresh(approval)
    return approval

@router.get('/audit-logs')
def list_audit_logs(limit: int = 50, db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()

@router.get('/knowledge/search')
def search_knowledge(q: str = '', db: Session = Depends(get_db)):
    policy_path = Path(__file__).resolve().parents[2] / 'knowledge-base' / 'nexabank-policies.md'
    text = policy_path.read_text(encoding='utf-8') if policy_path.exists() else ''
    terms = [t.lower() for t in q.split() if t.strip()]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith('#')]
    matches = [ln for ln in lines if not terms or any(t in ln.lower() for t in terms)]
    _audit(db, 'knowledge-agent', 'KNOWLEDGE_SEARCH', 'policy', 'nexabank-policies.md', f'q={q}')
    db.commit()
    return {'source': 'knowledge-base/nexabank-policies.md', 'query': q, 'matches': matches[:10]}

@router.get('/integrations/watsonx/status')
def watsonx_status():
    from backend.integrations.watsonx_adapter import get_watsonx_status
    return get_watsonx_status()

@router.get('/analytics/summary')
def analytics_summary(db: Session = Depends(get_db)):
    return {
        'customers': db.query(Customer).count(),
        'transactions': db.query(Transaction).count(),
        'disputes': db.query(Dispute).count(),
        'tickets': db.query(Ticket).count(),
        'pending_approvals': db.query(Approval).filter_by(status='PENDING').count(),
        'audit_events': db.query(AuditLog).count(),
    }

from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text
from backend.models.database import Base

class Customer(Base):
    __tablename__ = "customers"
    id = Column(String, primary_key=True)
    full_name = Column(String, nullable=False)
    tier = Column(String, default="STANDARD")
    card_status = Column(String, default="ACTIVE")

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="INR")
    status = Column(String, nullable=False)
    debit_status = Column(String, nullable=False)
    eligible_for_dispute = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Dispute(Base):
    __tablename__ = "disputes"
    id = Column(String, primary_key=True)
    transaction_id = Column(String, ForeignKey("transactions.id"), nullable=False)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, default="PENDING_APPROVAL")
    created_at = Column(DateTime, default=datetime.utcnow)

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False)
    category = Column(String, nullable=False)
    priority = Column(String, default="P2")
    status = Column(String, default="OPEN")
    summary = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Approval(Base):
    __tablename__ = "approvals"
    id = Column(String, primary_key=True)
    action_type = Column(String, nullable=False)
    target_id = Column(String, nullable=False)
    requested_by = Column(String, nullable=False)
    status = Column(String, default="PENDING")
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    actor = Column(String, nullable=False)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class DisputeIdempotency(Base):
    __tablename__ = "dispute_idempotency"

    idempotency_key = Column(String, primary_key=True, index=True)
    dispute_id = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

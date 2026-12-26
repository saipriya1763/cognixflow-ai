from backend.models.database import SessionLocal, engine, Base
from backend.models.entities import Customer, Transaction, AuditLog

def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(Customer).filter_by(id="CUST101").first():
            db.add(Customer(id="CUST101", full_name="Ananya Rao", tier="GOLD", card_status="ACTIVE"))

        if not db.query(Transaction).filter_by(id="TXN10025").first():
            db.add(
                Transaction(
                    id="TXN10025",
                    customer_id="CUST101",
                    amount=2500.0,
                    currency="INR",
                    status="FAILED",
                    debit_status="DEBITED",
                    eligible_for_dispute=True,
                )
            )

        if db.query(AuditLog).count() == 0:
            db.add(
                AuditLog(
                    actor="system-seed",
                    action="SEED_DATA",
                    resource_type="transaction",
                    resource_id="TXN10025",
                    details="Initial synthetic NexaBank test record",
                )
            )
        db.commit()
        print("Seeded NexaBank synthetic records.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()

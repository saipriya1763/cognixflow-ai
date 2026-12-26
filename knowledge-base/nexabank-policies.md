# NexaBank Service Policies (Synthetic Demo Data)

## Failed Debit / Dispute Eligibility
- Failed transactions with DEBITED status on UPI, IMPS, or card rails are eligible for dispute review.
- Dispute creation logs a PENDING_APPROVAL record and requires confirmation before settlement adjustment.

## Card Blocking & Human-in-the-Loop
- Card blocking requests route to the Approval Center and generate an audit trail entry prior to status change.

# OWNER: Shimul  ·  STATUS: stub (Phase 0) — real reasoning lands in Phase 1.
# This is where the 35-pt Evidence Reasoning lives: transaction matching, evidence
# verdict, case classification, department routing, severity, human-review flag.
# Deterministic by design (reliable + fast + free). The stub returns a SAFE default
# so the service is never wrong-but-confident before the real rules exist.
from app.schemas import (
    CaseType,
    Department,
    EvidenceVerdict,
    RuleDecision,
    Severity,
    TicketRequest,
)


def decide(ticket: TicketRequest) -> RuleDecision:
    """Phase 1 TODO (Shimul): implement, in order —
      1. transaction matching (amount / time hint / type / status / counterparty)
      2. evidence_verdict: consistent | inconsistent | insufficient_data
      3. case_type classification from complaint + matched transaction
      4. department + severity routing defaults (Problem Statement §18.2)
      5. human_review_required (disputes, fraud, high-value, ambiguous)
    Until then, escalate everything to a human and claim nothing.
    """
    return RuleDecision(
        relevant_transaction_id=None,
        evidence_verdict=EvidenceVerdict.insufficient_data,
        case_type=CaseType.other,
        severity=Severity.low,
        department=Department.customer_support,
        human_review_required=True,
        confidence=0.5,
        reason_codes=["stub_default"],
        matched_transaction=None,
    )

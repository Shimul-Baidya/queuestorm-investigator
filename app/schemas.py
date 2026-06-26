# OWNER: Shimul  ·  STATUS: FROZEN (Phase 0) — change only with full-team sign-off.
# This file IS the contract. Field names, types, and enum values match the QueueStorm
# Investigator Problem Statement exactly. API Contract & Schema is worth 15 pts and is
# scored for an EXACT match (wrong spelling / plural / case = a schema violation).
from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Allowed INPUT value sets (kept as constants so logic/tests can validate
# softly without rejecting borderline tickets — input is lenient on purpose).
# ---------------------------------------------------------------------------
LANGUAGES = {"en", "bn", "mixed"}
CHANNELS = {"in_app_chat", "call_center", "email", "merchant_portal", "field_agent"}
USER_TYPES = {"customer", "merchant", "agent", "unknown"}
TXN_TYPES = {"transfer", "payment", "cash_in", "cash_out", "settlement", "refund"}
TXN_STATUSES = {"completed", "failed", "pending", "reversed"}


# ---------------------------------------------------------------------------
# OUTPUT enums — STRICT. These are the values the judge harness checks.
# ---------------------------------------------------------------------------
class EvidenceVerdict(str, Enum):
    consistent = "consistent"
    inconsistent = "inconsistent"
    insufficient_data = "insufficient_data"


class CaseType(str, Enum):
    wrong_transfer = "wrong_transfer"
    payment_failed = "payment_failed"
    refund_request = "refund_request"
    duplicate_payment = "duplicate_payment"
    merchant_settlement_delay = "merchant_settlement_delay"
    agent_cash_in_issue = "agent_cash_in_issue"
    phishing_or_social_engineering = "phishing_or_social_engineering"
    other = "other"


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Department(str, Enum):
    customer_support = "customer_support"
    dispute_resolution = "dispute_resolution"
    payments_ops = "payments_ops"
    merchant_operations = "merchant_operations"
    agent_operations = "agent_operations"
    fraud_risk = "fraud_risk"


# ---------------------------------------------------------------------------
# REQUEST schema  (POST /analyze-ticket)  — lenient so malformed/partial input
# never crashes the service. Only ticket_id + complaint are required.
# ---------------------------------------------------------------------------
class TransactionEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    transaction_id: Optional[str] = None
    timestamp: Optional[str] = None       # ISO 8601
    type: Optional[str] = None            # see TXN_TYPES
    amount: Optional[float] = None        # BDT
    counterparty: Optional[str] = None
    status: Optional[str] = None          # see TXN_STATUSES


class TicketRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    ticket_id: str
    complaint: str
    language: Optional[str] = None
    channel: Optional[str] = None
    user_type: Optional[str] = None
    campaign_context: Optional[str] = None
    transaction_history: list[TransactionEntry] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# RESPONSE schema  (POST /analyze-ticket)  — STRICT, exact field names.
# ---------------------------------------------------------------------------
class TicketResponse(BaseModel):
    ticket_id: str
    relevant_transaction_id: Optional[str]          # required, may be null
    evidence_verdict: EvidenceVerdict
    case_type: CaseType
    severity: Severity
    department: Department
    agent_summary: str
    recommended_next_action: str
    customer_reply: str
    human_review_required: bool
    confidence: Optional[float] = None              # optional (0..1)
    reason_codes: list[str] = Field(default_factory=list)  # optional


# ---------------------------------------------------------------------------
# INTERNAL seam types — shared interface between Shimul/Ziad modules.
# Not returned to the client; used to keep module boundaries clean.
# ---------------------------------------------------------------------------
class SafetyVerdict(BaseModel):
    """Returned by safety.check_input / safety.check_output (Ziad)."""
    ok: bool = True                       # False => a safety rule fired
    must_escalate: bool = False           # force human_review_required = True
    reasons: list[str] = Field(default_factory=list)
    redacted_text: Optional[str] = None   # if set, replaces customer_reply


class RuleDecision(BaseModel):
    """Deterministic output of logic.decide() (Shimul) — the auto-scored fields."""
    relevant_transaction_id: Optional[str] = None
    evidence_verdict: EvidenceVerdict
    case_type: CaseType
    severity: Severity
    department: Department
    human_review_required: bool
    confidence: float
    reason_codes: list[str] = Field(default_factory=list)
    matched_transaction: Optional[TransactionEntry] = None  # context for drafting


class RawAnalysis(BaseModel):
    """Everything ai_service.analyze() (Shimul) returns to build a TicketResponse."""
    relevant_transaction_id: Optional[str] = None
    evidence_verdict: EvidenceVerdict
    case_type: CaseType
    severity: Severity
    department: Department
    agent_summary: str
    recommended_next_action: str
    customer_reply: str
    human_review_required: bool
    confidence: Optional[float] = None
    reason_codes: list[str] = Field(default_factory=list)

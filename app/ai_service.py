# OWNER: Shimul  ·  STATUS: stub (Phase 0) — orchestrator is wired; Gemini drafting Phase 2.
# Hybrid design: logic.decide() (rules) owns every auto-scored field; the LLM ONLY drafts
# free text (agent_summary / recommended_next_action / customer_reply, incl. Bangla).
# EVERY LLM path must fall back to a deterministic safe template so we never 5xx and never
# blow the p95<=5s / 30s latency budget on a quota or timeout error.
from app import logic
from app.config import settings
from app.schemas import RawAnalysis, RuleDecision, TicketRequest

# Safe reply scaffold mandated by the Problem Statement safety rules.
_SAFE_TAIL = (
    "Please do not share your PIN, OTP, or password with anyone. "
    "Our team will review the case and contact you through official support channels."
)


def analyze(ticket: TicketRequest) -> RawAnalysis:
    """Single entry point used by main.py. Never raises for model reasons."""
    decision: RuleDecision = logic.decide(ticket)  # deterministic, always succeeds

    if settings.use_llm:
        try:
            summary, next_action, reply = _draft_with_llm(ticket, decision)
        except Exception:
            summary, next_action, reply = _template_draft(ticket, decision)
    else:
        summary, next_action, reply = _template_draft(ticket, decision)

    return RawAnalysis(
        relevant_transaction_id=decision.relevant_transaction_id,
        evidence_verdict=decision.evidence_verdict,
        case_type=decision.case_type,
        severity=decision.severity,
        department=decision.department,
        agent_summary=summary,
        recommended_next_action=next_action,
        customer_reply=reply,
        human_review_required=decision.human_review_required,
        confidence=decision.confidence,
        reason_codes=decision.reason_codes,
    )


def _template_draft(ticket: TicketRequest, decision: RuleDecision) -> tuple[str, str, str]:
    """Deterministic, always-safe fallback text. Used when USE_LLM is off or the LLM fails."""
    txn = decision.relevant_transaction_id
    txn_phrase = f"transaction {txn}" if txn else "your reported issue"
    summary = (
        f"Ticket {ticket.ticket_id}: {decision.case_type.value} "
        f"(evidence: {decision.evidence_verdict.value}). Routed to {decision.department.value}."
    )
    next_action = (
        f"Review {txn_phrase} and proceed with the {decision.department.value} workflow per policy."
    )
    reply = f"We have noted your concern about {txn_phrase}. {_SAFE_TAIL}"
    return summary, next_action, reply


def _draft_with_llm(ticket: TicketRequest, decision: RuleDecision) -> tuple[str, str, str]:
    """Phase 2 TODO (Shimul): call Gemini 2.5 Flash (settings.model_name) to draft the three
    text fields given the ticket + the fixed rule decision. Constrain output, enforce
    settings.llm_timeout_s, and let any failure bubble up so analyze() falls back to template.
    """
    raise NotImplementedError("Gemini drafting is wired in Phase 2")

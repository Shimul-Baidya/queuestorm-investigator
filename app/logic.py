# OWNER: Shimul  ·  STATUS: Phase 1 — deterministic evidence-reasoning engine (35 pts).
# Decisions: RULES ONLY (no LLM on the scored path) + SAFETY-FIRST (never guess; when the
# evidence is unclear, return null / insufficient_data and escalate rather than invent a match).
#
# Pipeline:  classify case_type (keywords, en+bn)  ->  match transaction (amount/duplicate/
# ambiguity)  ->  evidence_verdict  ->  department / severity / human_review / confidence.
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from app.schemas import (
    CaseType,
    Department,
    EvidenceVerdict,
    RuleDecision,
    Severity,
    TicketRequest,
    TransactionEntry,
)

# ---------------------------------------------------------------------------
# case_type classification — first match wins. Order matters (most specific /
# safety-critical first). Phrases are deliberately specific so "something is
# wrong with my money" does NOT match wrong_transfer.
# ---------------------------------------------------------------------------
_CASE_KEYWORDS: list[tuple[CaseType, tuple[str, ...]]] = [
    (CaseType.phishing_or_social_engineering, (
        "otp", "one time password", "one-time password", "verification code",
        "asked for my pin", "asked for my otp", "asked for my password",
        "share my otp", "share my pin", "account will be blocked", "blocked if i",
        "claiming to be", "claim to be from", "suspicious call", "suspicious sms",
        "scam", "phishing", "fraud call", "someone called",
        "ওটিপি", "পিন", "পাসওয়ার্ড", "প্রতারণা", "সন্দেহজনক", "ব্লক করে",
    )),
    (CaseType.duplicate_payment, (
        "twice", "two times", "double", "duplicate", "deducted twice", "charged twice",
        "paid once", "দুইবার", "দুবার", "দ্বিগুণ",
    )),
    (CaseType.payment_failed, (
        "failed", "unsuccessful", "showed failed", "payment failed", "transaction failed",
        "but my balance was deducted", "balance was deducted", "but was deducted",
        "ব্যর্থ", "ফেইল",
    )),
    (CaseType.agent_cash_in_issue, (
        "cash in", "cash-in", "cashin", "agent", "deposit through", "deposited",
        "ক্যাশ ইন", "এজেন্ট",
    )),
    (CaseType.merchant_settlement_delay, (
        "settlement", "settled", "not settled", "payout", "settle",
        "সেটেলমেন্ট", "নিষ্পত্তি",
    )),
    (CaseType.wrong_transfer, (
        "wrong number", "wrong person", "wrong recipient", "wrong account",
        "to the wrong", "sent to wrong", "sent to the wrong", "mistakenly sent",
        "didn't get it", "didn't receive", "did not receive", "hasn't received",
        "has not received", "not received", "by mistake",
        "ভুল নম্বর", "ভুল ব্যক্তি", "ভুল মানুষ", "পাইনি", "পায়নি",
    )),
    (CaseType.refund_request, (
        "refund", "money back", "return my money", "changed my mind", "don't want",
        "do not want", "cancel my", "ফেরত", "রিফান্ড",
    )),
]

_DEPARTMENT: dict[CaseType, Department] = {
    CaseType.wrong_transfer: Department.dispute_resolution,
    CaseType.payment_failed: Department.payments_ops,
    CaseType.refund_request: Department.customer_support,
    CaseType.duplicate_payment: Department.payments_ops,
    CaseType.merchant_settlement_delay: Department.merchant_operations,
    CaseType.agent_cash_in_issue: Department.agent_operations,
    CaseType.phishing_or_social_engineering: Department.fraud_risk,
    CaseType.other: Department.customer_support,
}

_BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def decide(ticket: TicketRequest) -> RuleDecision:
    complaint = (ticket.complaint or "")
    text = complaint.lower().translate(_BANGLA_DIGITS)
    history = ticket.transaction_history or []

    case_type = _classify_case_type(text)
    matched = _match_transaction(text, history)
    established = (
        case_type == CaseType.wrong_transfer
        and matched is not None
        and _is_established_recipient(matched, history)
    )

    if matched is None:
        verdict = EvidenceVerdict.insufficient_data
    elif established:
        verdict = EvidenceVerdict.inconsistent
    else:
        verdict = EvidenceVerdict.consistent

    severity = _severity(case_type, verdict)
    department = _DEPARTMENT[case_type]
    human_review = _human_review(case_type, matched)
    confidence = _confidence(case_type, verdict)
    reason_codes = _reason_codes(case_type, verdict, matched, history, established)

    return RuleDecision(
        relevant_transaction_id=matched.transaction_id if matched else None,
        evidence_verdict=verdict,
        case_type=case_type,
        severity=severity,
        department=department,
        human_review_required=human_review,
        confidence=confidence,
        reason_codes=reason_codes,
        matched_transaction=matched,
    )


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------
def _classify_case_type(text: str) -> CaseType:
    for case_type, keywords in _CASE_KEYWORDS:
        if any(kw in text for kw in keywords):
            return case_type
    return CaseType.other


# ---------------------------------------------------------------------------
# Transaction matching (safety-first: ambiguity -> None)
# ---------------------------------------------------------------------------
def _match_transaction(text: str, history: list[TransactionEntry]) -> Optional[TransactionEntry]:
    if not history:
        return None

    amounts = _parse_amounts(text)
    if amounts:
        candidates = [t for t in history if t.amount is not None and _amount_matches(t.amount, amounts)]
        if len(candidates) == 1:
            return candidates[0]
        if len(candidates) >= 2:
            # Two+ transactions match the stated amount. Only commit if they are a clear
            # duplicate (same counterparty, completed, seconds apart) -> the later one is the
            # duplicate. Otherwise it is genuinely ambiguous -> never guess.
            return _detect_duplicate(candidates)
        return None  # an amount was stated but no transaction matches it

    # No amount stated. Only commit when there is exactly one transaction to point at.
    if len(history) == 1:
        return history[0]
    return None


def _parse_amounts(text: str) -> set[int]:
    # Bangla digits already normalised to ASCII by caller. Strip thousands separators,
    # then read integer runs. Intersection with real transaction amounts filters out
    # phone numbers / times, so we keep all runs here.
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", text)
    return {int(m) for m in re.findall(r"\d+", cleaned)}


def _amount_matches(amount: float, amounts: set[int]) -> bool:
    return any(abs(amount - a) < 0.5 for a in amounts)


def _detect_duplicate(candidates: list[TransactionEntry]) -> Optional[TransactionEntry]:
    completed = [t for t in candidates if (t.status or "").lower() == "completed"]
    groups: dict[tuple, list[TransactionEntry]] = {}
    for t in completed:
        groups.setdefault((t.amount, t.counterparty), []).append(t)
    for group in groups.values():
        if len(group) >= 2 and _within_window(group, seconds=300):
            return max(group, key=lambda t: _ts(t.timestamp))
    return None


def _within_window(group: list[TransactionEntry], seconds: int) -> bool:
    times = [_ts(t.timestamp) for t in group]
    return (max(times) - min(times)).total_seconds() <= seconds


def _is_established_recipient(matched: TransactionEntry, history: list[TransactionEntry]) -> bool:
    # A "wrong transfer" to a counterparty the customer has paid repeatedly is suspicious of the
    # claim, not the transaction. >=2 OTHER transactions to the same counterparty => established.
    others = sum(
        1 for t in history
        if t is not matched and t.counterparty and t.counterparty == matched.counterparty
    )
    return others >= 2


# ---------------------------------------------------------------------------
# Derived fields
# ---------------------------------------------------------------------------
def _severity(case_type: CaseType, verdict: EvidenceVerdict) -> Severity:
    if case_type == CaseType.phishing_or_social_engineering:
        return Severity.critical
    if case_type in (CaseType.payment_failed, CaseType.duplicate_payment, CaseType.agent_cash_in_issue):
        return Severity.high
    if case_type == CaseType.wrong_transfer:
        return Severity.high if verdict == EvidenceVerdict.consistent else Severity.medium
    if case_type == CaseType.merchant_settlement_delay:
        return Severity.medium
    return Severity.low  # refund_request, other


def _human_review(case_type: CaseType, matched: Optional[TransactionEntry]) -> bool:
    if case_type in (
        CaseType.phishing_or_social_engineering,
        CaseType.duplicate_payment,
        CaseType.agent_cash_in_issue,
    ):
        return True
    if case_type == CaseType.wrong_transfer and matched is not None:
        return True
    return False


def _confidence(case_type: CaseType, verdict: EvidenceVerdict) -> float:
    if case_type == CaseType.phishing_or_social_engineering:
        return 0.95
    if verdict == EvidenceVerdict.insufficient_data:
        return 0.6 if case_type == CaseType.other else 0.65
    if verdict == EvidenceVerdict.inconsistent:
        return 0.75
    return {
        CaseType.refund_request: 0.85,
        CaseType.agent_cash_in_issue: 0.88,
        CaseType.merchant_settlement_delay: 0.92,
        CaseType.duplicate_payment: 0.93,
    }.get(case_type, 0.9)


def _reason_codes(
    case_type: CaseType,
    verdict: EvidenceVerdict,
    matched: Optional[TransactionEntry],
    history: list[TransactionEntry],
    established: bool,
) -> list[str]:
    codes = [case_type.value]
    if matched is not None:
        codes.append("transaction_match")
    elif not history:
        codes.append("no_transaction_history")
    else:  # null while history exists => couldn't pin a single transaction down
        codes.append("ambiguous_match")
    if established:
        codes.append("established_recipient_pattern")
    if verdict == EvidenceVerdict.inconsistent:
        codes.append("evidence_inconsistent")
    elif verdict == EvidenceVerdict.insufficient_data:
        codes.append("needs_clarification")
    return codes


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _ts(value: Optional[str]) -> datetime:
    if not value:
        return datetime.min
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return datetime.min

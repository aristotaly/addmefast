from __future__ import annotations

import re
from dataclasses import dataclass


_CHARGEBACK_RE = re.compile(r"\b(chargeback|dispute|bank|credit card|paypal dispute)\b", re.IGNORECASE)
_LEGAL_RE = re.compile(r"\b(lawyer|legal action|sue|lawsuit|attorney|ftc)\b", re.IGNORECASE)
_REFUND_RE = re.compile(r"\b(refund|money back)\b", re.IGNORECASE)
_ABUSE_RE = re.compile(r"\b(fuck|shit|asshole|idiot|stupid)\b", re.IGNORECASE)


@dataclass(frozen=True)
class SafetyDecision:
    allow_auto_send: bool
    reasons: list[str]
    recommended_action: str  # draft_only | escalate | ask_more_info


def evaluate_safety(
    *,
    customer_message: str,
    intent: str,
    confidence: float,
    retrieval_ok: bool,
    order_lookup_succeeded: bool,
    auto_send_enabled: bool,
    min_confidence_autosend: float,
    refund_sensitive_mode: bool,
    always_escalate_intents: list[str],
) -> SafetyDecision:
    reasons: list[str] = []

    if not auto_send_enabled:
        reasons.append("auto_send_disabled")
        return SafetyDecision(False, reasons, "draft_only")

    if intent in set(always_escalate_intents):
        reasons.append(f"intent_always_escalate:{intent}")
        return SafetyDecision(False, reasons, "escalate")

    if confidence < min_confidence_autosend:
        reasons.append("low_confidence")
        return SafetyDecision(False, reasons, "draft_only")

    if not retrieval_ok:
        reasons.append("weak_retrieval")
        return SafetyDecision(False, reasons, "ask_more_info")

    if intent == "order_status" and not order_lookup_succeeded:
        reasons.append("order_lookup_required")
        return SafetyDecision(False, reasons, "ask_more_info")

    msg = customer_message
    if _CHARGEBACK_RE.search(msg):
        reasons.append("chargeback_threat")
    if _LEGAL_RE.search(msg):
        reasons.append("legal_threat")
    if _ABUSE_RE.search(msg):
        reasons.append("abusive_language")
    if _REFUND_RE.search(msg) and refund_sensitive_mode:
        reasons.append("refund_sensitive_mode")

    if reasons:
        # safety triggers => never auto-send
        return SafetyDecision(False, reasons, "escalate" if any(r in reasons for r in ["chargeback_threat", "legal_threat", "abusive_language"]) else "draft_only")

    return SafetyDecision(True, [], "draft_only")


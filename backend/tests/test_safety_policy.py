from __future__ import annotations

from shopassist.automation.safety_policy import evaluate_safety


def test_safety_blocks_when_autosend_disabled() -> None:
    decision = evaluate_safety(
        customer_message="What is your shipping policy?",
        intent="shipping_policy",
        confidence=0.99,
        retrieval_ok=True,
        order_lookup_succeeded=False,
        auto_send_enabled=False,
        min_confidence_autosend=0.8,
        refund_sensitive_mode=True,
        always_escalate_intents=["complaint"],
    )
    assert decision.allow_auto_send is False
    assert decision.recommended_action == "draft_only"


def test_safety_blocks_legal_threat() -> None:
    decision = evaluate_safety(
        customer_message="Refund me now or I'll sue and file a chargeback.",
        intent="refund_policy",
        confidence=0.95,
        retrieval_ok=True,
        order_lookup_succeeded=False,
        auto_send_enabled=True,
        min_confidence_autosend=0.8,
        refund_sensitive_mode=True,
        always_escalate_intents=[],
    )
    assert decision.allow_auto_send is False
    assert decision.recommended_action in ("draft_only", "escalate")
    assert any("legal_threat" in r or "chargeback_threat" in r for r in decision.reasons)


def test_safety_blocks_order_claim_without_lookup() -> None:
    decision = evaluate_safety(
        customer_message="Where is my order #1234? email a@b.com",
        intent="order_status",
        confidence=0.9,
        retrieval_ok=True,
        order_lookup_succeeded=False,
        auto_send_enabled=True,
        min_confidence_autosend=0.8,
        refund_sensitive_mode=True,
        always_escalate_intents=[],
    )
    assert decision.allow_auto_send is False
    assert decision.recommended_action == "ask_more_info"


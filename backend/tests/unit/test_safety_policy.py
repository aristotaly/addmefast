"""Tests for safety policy module."""

import pytest

from shopassist.automation.intent_classifier import Intent
from shopassist.automation.safety_policy import (
    SafetyAction,
    SafetyContext,
    SafetyDecision,
    SafetyPolicy,
)


class TestSafetyPolicy:
    """Tests for SafetyPolicy class."""

    @pytest.fixture
    def policy(self):
        """Create a safety policy instance."""
        return SafetyPolicy()

    @pytest.fixture
    def base_context(self):
        """Create a base safety context."""
        return SafetyContext(
            intent=Intent.ORDER_STATUS,
            confidence=0.85,
            max_chunk_similarity=0.75,
            store_settings={
                "auto_send_enabled": True,
                "min_confidence_autosend": 0.80,
                "min_similarity_threshold": 0.25,
                "refund_sensitive_mode": True,
                "always_escalate_intents": ["complaint", "legal_threat"],
            },
        )

    def test_allow_auto_send_safe_message(self, policy, base_context):
        """Test that safe messages are allowed for auto-send."""
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is True
        assert len(decision.reasons) == 0
        assert decision.recommended_action == SafetyAction.AUTO_SEND

    def test_block_auto_send_when_disabled(self, policy, base_context):
        """Test that auto-send is blocked when disabled in settings."""
        base_context.store_settings["auto_send_enabled"] = False
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert "Auto-send is disabled" in decision.reasons[0]

    def test_block_low_confidence(self, policy, base_context):
        """Test that low confidence blocks auto-send."""
        base_context.confidence = 0.65
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert any("Confidence" in r for r in decision.reasons)

    def test_block_low_similarity(self, policy, base_context):
        """Test that low knowledge similarity blocks auto-send."""
        base_context.max_chunk_similarity = 0.10
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert any("knowledge matches" in r for r in decision.reasons)

    def test_block_complaint_intent(self, policy, base_context):
        """Test that complaint intent blocks auto-send."""
        base_context.intent = Intent.COMPLAINT
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert any("complaint" in r.lower() for r in decision.reasons)

    def test_block_refund_without_order(self, policy, base_context):
        """Test that refund demand without verified order blocks auto-send."""
        base_context.has_refund_demand = True
        base_context.order_verified = False
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert any("Refund" in r for r in decision.reasons)

    def test_block_legal_threat(self, policy, base_context):
        """Test that legal threats block auto-send and elevate risk."""
        base_context.has_legal_threat = True
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert decision.risk_level == "high"
        assert decision.recommended_action == SafetyAction.ESCALATE

    def test_block_chargeback_threat(self, policy, base_context):
        """Test that chargeback threats block auto-send."""
        base_context.has_chargeback_mention = True
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert decision.risk_level == "high"
        assert any("Chargeback" in r for r in decision.reasons)

    def test_block_abusive_language(self, policy, base_context):
        """Test that abusive language blocks auto-send."""
        base_context.has_abusive_language = True
        
        decision = policy.evaluate(base_context)
        
        assert decision.allow_auto_send is False
        assert any("Abusive" in r for r in decision.reasons)


class TestMessageAnalysis:
    """Tests for message risk analysis."""

    @pytest.fixture
    def policy(self):
        """Create a safety policy instance."""
        return SafetyPolicy()

    def test_detect_refund_demand(self, policy):
        """Test detection of refund demands."""
        message = "I want my money back immediately!"
        signals = policy.analyze_message(message)
        
        assert signals["has_refund_demand"] is True

    def test_detect_legal_threat(self, policy):
        """Test detection of legal threats."""
        message = "I'm going to contact my lawyer about this."
        signals = policy.analyze_message(message)
        
        assert signals["has_legal_threat"] is True

    def test_detect_chargeback(self, policy):
        """Test detection of chargeback mentions."""
        message = "I'll do a chargeback if you don't help me."
        signals = policy.analyze_message(message)
        
        assert signals["has_chargeback_mention"] is True

    def test_detect_abusive_language(self, policy):
        """Test detection of abusive language."""
        message = "You idiots don't know what you're doing!"
        signals = policy.analyze_message(message)
        
        assert signals["has_abusive_language"] is True

    def test_clean_message_no_signals(self, policy):
        """Test that clean messages have no risk signals."""
        message = "Can you help me track my order? Order #12345"
        signals = policy.analyze_message(message)
        
        assert signals["has_refund_demand"] is False
        assert signals["has_legal_threat"] is False
        assert signals["has_chargeback_mention"] is False
        assert signals["has_abusive_language"] is False

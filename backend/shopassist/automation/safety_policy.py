"""Safety policy for auto-send decisions."""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from shopassist.automation.intent_classifier import Intent


class SafetyAction(str, Enum):
    """Recommended safety action."""

    AUTO_SEND = "auto_send"
    DRAFT_ONLY = "draft_only"
    ESCALATE = "escalate"
    ASK_MORE_INFO = "ask_more_info"


@dataclass
class SafetyContext:
    """Context for safety evaluation."""

    intent: Intent
    confidence: float
    max_chunk_similarity: float
    has_refund_demand: bool = False
    has_legal_threat: bool = False
    has_chargeback_mention: bool = False
    has_abusive_language: bool = False
    order_verified: bool = False
    customer_message: str = ""
    store_settings: dict[str, Any] = field(default_factory=dict)


@dataclass
class SafetyDecision:
    """Result of safety policy evaluation."""

    allow_auto_send: bool
    reasons: list[str]
    recommended_action: SafetyAction
    risk_level: str = "low"  # low, medium, high, critical


class SafetyPolicy:
    """
    Safety policy evaluator for auto-send decisions.

    Implements multiple safety checks to ensure only safe
    responses are auto-sent without human review.
    """

    # Intents that should never be auto-sent
    NEVER_AUTO_SEND_INTENTS = {
        Intent.COMPLAINT,
    }

    # Keywords indicating refund demands
    REFUND_KEYWORDS = [
        "refund",
        "money back",
        "get my money",
        "want my money",
        "give me a refund",
        "full refund",
        "partial refund",
    ]

    # Keywords indicating legal threats
    LEGAL_KEYWORDS = [
        "lawyer",
        "attorney",
        "lawsuit",
        "sue",
        "legal action",
        "court",
        "bbb",
        "better business bureau",
        "ftc",
        "consumer protection",
        "attorney general",
    ]

    # Keywords indicating chargeback threats
    CHARGEBACK_KEYWORDS = [
        "chargeback",
        "charge back",
        "dispute",
        "credit card company",
        "bank",
        "reverse the charge",
    ]

    # Abusive language patterns
    ABUSIVE_PATTERNS = [
        r"\bf+u+c+k+",
        r"\bs+h+i+t+",
        r"\ba+s+s+h+o+l+e+",
        r"\bi+d+i+o+t+",
        r"\bs+t+u+p+i+d+",
        r"you('re| are) (an? )?(idiot|moron|stupid)",
    ]

    def __init__(self):
        """Initialize the safety policy."""
        self._abusive_regex = re.compile(
            "|".join(self.ABUSIVE_PATTERNS),
            re.IGNORECASE,
        )

    def evaluate(self, context: SafetyContext) -> SafetyDecision:
        """
        Evaluate the safety of auto-sending a response.

        Args:
            context: Safety evaluation context

        Returns:
            SafetyDecision with recommendation
        """
        reasons: list[str] = []
        risk_level = "low"

        # Get store settings with defaults
        auto_send_enabled = context.store_settings.get("auto_send_enabled", False)
        min_confidence = context.store_settings.get("min_confidence_autosend", 0.80)
        min_similarity = context.store_settings.get("min_similarity_threshold", 0.25)
        refund_sensitive = context.store_settings.get("refund_sensitive_mode", True)
        always_escalate = context.store_settings.get(
            "always_escalate_intents", ["complaint", "legal_threat"]
        )

        # Check 1: Auto-send must be enabled
        if not auto_send_enabled:
            reasons.append("Auto-send is disabled for this store")

        # Check 2: Intent safety
        if context.intent in self.NEVER_AUTO_SEND_INTENTS:
            reasons.append(f"Intent '{context.intent.value}' requires human review")
            risk_level = "medium"

        if context.intent.value in always_escalate:
            reasons.append(f"Intent '{context.intent.value}' is configured to always escalate")
            risk_level = "medium"

        # Check 3: Confidence threshold
        if context.confidence < min_confidence:
            reasons.append(
                f"Confidence {context.confidence:.2f} below threshold {min_confidence}"
            )

        # Check 4: Knowledge retrieval quality
        if context.max_chunk_similarity < min_similarity:
            reasons.append(
                f"No high-quality knowledge matches (max similarity: {context.max_chunk_similarity:.2f})"
            )

        # Check 5: Refund demand without verified order
        if context.has_refund_demand:
            if not context.order_verified:
                reasons.append("Refund demanded without verified order")
                risk_level = "medium"
            elif refund_sensitive:
                reasons.append("Refund request requires human review (sensitive mode)")
                risk_level = "medium"

        # Check 6: Legal threats
        if context.has_legal_threat:
            reasons.append("Legal/regulatory threat detected")
            risk_level = "high"

        # Check 7: Chargeback threats
        if context.has_chargeback_mention:
            reasons.append("Chargeback threat detected")
            risk_level = "high"

        # Check 8: Abusive language
        if context.has_abusive_language:
            reasons.append("Abusive language detected")
            risk_level = "medium"

        # Determine recommendation
        if risk_level == "high":
            recommended_action = SafetyAction.ESCALATE
        elif len(reasons) > 0:
            recommended_action = SafetyAction.DRAFT_ONLY
        else:
            recommended_action = SafetyAction.AUTO_SEND

        allow_auto_send = len(reasons) == 0 and auto_send_enabled

        return SafetyDecision(
            allow_auto_send=allow_auto_send,
            reasons=reasons,
            recommended_action=recommended_action,
            risk_level=risk_level,
        )

    def analyze_message(self, message: str) -> dict[str, bool]:
        """
        Analyze a message for risk signals.

        Args:
            message: Customer message to analyze

        Returns:
            Dict with detected risk signals
        """
        message_lower = message.lower()

        return {
            "has_refund_demand": any(
                kw in message_lower for kw in self.REFUND_KEYWORDS
            ),
            "has_legal_threat": any(
                kw in message_lower for kw in self.LEGAL_KEYWORDS
            ),
            "has_chargeback_mention": any(
                kw in message_lower for kw in self.CHARGEBACK_KEYWORDS
            ),
            "has_abusive_language": bool(self._abusive_regex.search(message)),
        }

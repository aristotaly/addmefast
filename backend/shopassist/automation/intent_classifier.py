"""Intent classification for customer messages."""

import json
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from shopassist.core.exceptions import AgentError
from shopassist.integrations.llm.base import LLMProvider


class Intent(str, Enum):
    """Customer message intents."""

    ORDER_STATUS = "order_status"
    RETURNS = "returns"
    SHIPPING_POLICY = "shipping_policy"
    REFUND_POLICY = "refund_policy"
    PRODUCT_QUESTION = "product_question"
    DISCOUNT_REQUEST = "discount_request"
    COMPLAINT = "complaint"
    OTHER = "other"


@dataclass
class IntentResult:
    """Intent classification result."""

    intent: Intent
    confidence: float
    reasoning: str


class IntentClassifier:
    """Classifies customer message intents."""

    # Keywords for rule-based fallback
    INTENT_KEYWORDS = {
        Intent.ORDER_STATUS: [
            "where is my order",
            "track",
            "tracking",
            "delivery",
            "shipped",
            "when will",
            "order status",
            "order #",
            "order number",
        ],
        Intent.RETURNS: [
            "return",
            "exchange",
            "send back",
            "wrong size",
            "doesn't fit",
            "wrong item",
        ],
        Intent.SHIPPING_POLICY: [
            "shipping",
            "delivery time",
            "how long",
            "ship to",
            "international",
            "shipping cost",
        ],
        Intent.REFUND_POLICY: [
            "refund",
            "money back",
            "get my money",
            "reimburse",
        ],
        Intent.PRODUCT_QUESTION: [
            "size",
            "sizing",
            "color",
            "material",
            "dimensions",
            "available",
            "in stock",
        ],
        Intent.DISCOUNT_REQUEST: [
            "discount",
            "promo",
            "coupon",
            "code",
            "sale",
            "price match",
        ],
        Intent.COMPLAINT: [
            "terrible",
            "awful",
            "worst",
            "unacceptable",
            "angry",
            "furious",
            "disappointed",
            "frustrated",
        ],
    }

    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize the intent classifier.

        Args:
            llm_provider: LLM provider for classification
        """
        self.llm = llm_provider
        self._prompt_template = self._load_prompt()

    def _load_prompt(self) -> str:
        """Load the intent classification prompt."""
        prompt_path = Path(__file__).parent.parent.parent.parent / "shared" / "prompts" / "intent_classifier.prompt"
        if prompt_path.exists():
            return prompt_path.read_text()
        
        # Fallback inline prompt
        return """You are an intent classifier. Classify the customer message into one of these intents:
- order_status: Questions about order tracking/delivery
- returns: Return/exchange requests
- shipping_policy: Shipping questions
- refund_policy: Refund questions
- product_question: Product inquiries
- discount_request: Discount/promo requests
- complaint: Complaints/frustration
- other: Anything else

Customer Message: {{message}}

Respond with JSON only:
{"intent": "string", "confidence": 0.0, "reasoning": "string"}"""

    async def classify(
        self,
        message: str,
        context: str = "",
    ) -> IntentResult:
        """
        Classify the intent of a customer message.

        Args:
            message: Customer message
            context: Conversation context

        Returns:
            IntentResult with classified intent
        """
        # Try LLM classification first
        try:
            return await self._llm_classify(message, context)
        except Exception:
            # Fall back to rule-based classification
            return self._rule_based_classify(message)

    async def _llm_classify(
        self,
        message: str,
        context: str,
    ) -> IntentResult:
        """Classify using LLM."""
        prompt = self._prompt_template.replace("{{message}}", message)
        prompt = prompt.replace("{{context}}", context)

        response = await self.llm.complete(
            prompt=prompt,
            temperature=0.1,  # Low temperature for consistent classification
            max_tokens=200,
        )

        # Parse JSON response
        content = response.content.strip()

        # Extract JSON from response
        json_match = re.search(r"\{[^{}]*\}", content, re.DOTALL)
        if not json_match:
            raise AgentError("Failed to parse intent classification response")

        data = json.loads(json_match.group())

        intent_str = data.get("intent", "other").lower()
        try:
            intent = Intent(intent_str)
        except ValueError:
            intent = Intent.OTHER

        return IntentResult(
            intent=intent,
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
        )

    def _rule_based_classify(self, message: str) -> IntentResult:
        """Fallback rule-based classification."""
        message_lower = message.lower()

        best_intent = Intent.OTHER
        best_score = 0
        matched_keywords: list[str] = []

        for intent, keywords in self.INTENT_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                if keyword in message_lower:
                    score += 1
                    matched_keywords.append(keyword)

            if score > best_score:
                best_score = score
                best_intent = intent

        confidence = min(0.8, 0.3 + (best_score * 0.15)) if best_score > 0 else 0.3

        return IntentResult(
            intent=best_intent,
            confidence=confidence,
            reasoning=f"Matched keywords: {', '.join(matched_keywords)}" if matched_keywords else "No keywords matched",
        )

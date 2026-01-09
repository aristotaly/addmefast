"""RAG-based answer generation."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shopassist.core.exceptions import AgentError
from shopassist.integrations.llm.base import LLMProvider
from shopassist.knowledge.retriever import RetrievedChunk


@dataclass
class Citation:
    """Citation for a source used in the response."""

    chunk_id: str
    snippet: str
    source: str


@dataclass
class AgentOutput:
    """Output from the RAG answerer."""

    customer_message: str
    internal_notes: str
    actions_taken: list[dict[str, Any]]
    citations: list[Citation]
    confidence: float
    escalate: bool
    escalate_reason: str | None
    needs_more_info: bool
    info_needed: list[str]


class RAGAnswerer:
    """Generates grounded answers using retrieved knowledge."""

    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize the RAG answerer.

        Args:
            llm_provider: LLM provider for generation
        """
        self.llm = llm_provider
        self._prompt_template = self._load_prompt()

    def _load_prompt(self) -> str:
        """Load the RAG answerer prompt."""
        prompt_path = Path(__file__).parent.parent.parent.parent / "shared" / "prompts" / "rag_answerer.prompt"
        if prompt_path.exists():
            return prompt_path.read_text()
        
        # Fallback inline prompt
        return """You are a helpful customer support agent. Answer using ONLY the provided knowledge.
If the answer is not in the knowledge, say you don't know and offer to escalate.

Knowledge:
{{knowledge_chunks}}

Order Info:
{{order_info}}

Conversation:
{{conversation_history}}

Customer: {{customer_message}}

Intent: {{intent}}

Respond with JSON only:
{
  "customer_message": "response to customer",
  "internal_notes": "notes for agents",
  "actions_taken": [],
  "citations": [{"chunk_id": "", "snippet": "", "source": ""}],
  "confidence": 0.0,
  "escalate": false,
  "escalate_reason": null,
  "needs_more_info": false,
  "info_needed": []
}"""

    async def generate(
        self,
        customer_message: str,
        intent: str,
        retrieved_chunks: list[RetrievedChunk],
        conversation_history: list[dict[str, str]] | None = None,
        order_info: dict[str, Any] | None = None,
    ) -> AgentOutput:
        """
        Generate a grounded response.

        Args:
            customer_message: Current customer message
            intent: Classified intent
            retrieved_chunks: Retrieved knowledge chunks
            conversation_history: Previous messages
            order_info: Order lookup results

        Returns:
            AgentOutput with response and metadata
        """
        # Format knowledge chunks
        knowledge_text = self._format_chunks(retrieved_chunks)

        # Format order info
        order_text = self._format_order_info(order_info) if order_info else "No order information available."

        # Format conversation
        conv_text = self._format_conversation(conversation_history) if conversation_history else "No previous messages."

        # Build prompt
        prompt = self._prompt_template
        prompt = prompt.replace("{{knowledge_chunks}}", knowledge_text)
        prompt = prompt.replace("{{order_info}}", order_text)
        prompt = prompt.replace("{{conversation_history}}", conv_text)
        prompt = prompt.replace("{{customer_message}}", customer_message)
        prompt = prompt.replace("{{intent}}", intent)

        # Generate response
        response = await self.llm.complete(
            prompt=prompt,
            temperature=0.3,  # Lower temperature for factual responses
            max_tokens=1024,
        )

        # Parse response
        return self._parse_response(response.content, retrieved_chunks)

    def _format_chunks(self, chunks: list[RetrievedChunk]) -> str:
        """Format retrieved chunks for the prompt."""
        if not chunks:
            return "No relevant knowledge found."

        formatted = []
        for i, chunk in enumerate(chunks, 1):
            formatted.append(
                f"[{i}] Source: {chunk.source} (similarity: {chunk.similarity:.2f})\n"
                f"Content: {chunk.content}\n"
                f"Chunk ID: {chunk.chunk_id}"
            )

        return "\n\n".join(formatted)

    def _format_order_info(self, order_info: dict[str, Any]) -> str:
        """Format order information for the prompt."""
        lines = [
            f"Order Number: {order_info.get('order_number', 'N/A')}",
            f"Status: {order_info.get('status', 'Unknown')}",
        ]

        if order_info.get("tracking_url"):
            lines.append(f"Tracking: {order_info['tracking_url']}")

        if order_info.get("items"):
            items = order_info["items"]
            lines.append(f"Items: {', '.join(items)}")

        return "\n".join(lines)

    def _format_conversation(self, history: list[dict[str, str]]) -> str:
        """Format conversation history for the prompt."""
        formatted = []
        for msg in history[-5:]:  # Last 5 messages
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            formatted.append(f"{role.capitalize()}: {content}")
        return "\n".join(formatted)

    def _parse_response(
        self,
        content: str,
        retrieved_chunks: list[RetrievedChunk],
    ) -> AgentOutput:
        """Parse LLM response into AgentOutput."""
        content = content.strip()

        # Extract JSON from response
        json_match = re.search(r"\{[\s\S]*\}", content)
        if not json_match:
            # Return fallback response
            return AgentOutput(
                customer_message="I apologize, but I'm having trouble processing your request. Let me connect you with a human agent who can help.",
                internal_notes="Failed to parse LLM response",
                actions_taken=[],
                citations=[],
                confidence=0.0,
                escalate=True,
                escalate_reason="Response parsing failed",
                needs_more_info=False,
                info_needed=[],
            )

        try:
            data = json.loads(json_match.group())
        except json.JSONDecodeError:
            return AgentOutput(
                customer_message="I apologize, but I'm having trouble processing your request. Let me connect you with a human agent who can help.",
                internal_notes="Failed to parse JSON from LLM response",
                actions_taken=[],
                citations=[],
                confidence=0.0,
                escalate=True,
                escalate_reason="JSON parsing failed",
                needs_more_info=False,
                info_needed=[],
            )

        # Parse citations
        citations = []
        for cit in data.get("citations", []):
            citations.append(
                Citation(
                    chunk_id=str(cit.get("chunk_id", "")),
                    snippet=cit.get("snippet", ""),
                    source=cit.get("source", ""),
                )
            )

        return AgentOutput(
            customer_message=data.get("customer_message", ""),
            internal_notes=data.get("internal_notes", ""),
            actions_taken=data.get("actions_taken", []),
            citations=citations,
            confidence=float(data.get("confidence", 0.5)),
            escalate=bool(data.get("escalate", False)),
            escalate_reason=data.get("escalate_reason"),
            needs_more_info=bool(data.get("needs_more_info", False)),
            info_needed=data.get("info_needed", []),
        )

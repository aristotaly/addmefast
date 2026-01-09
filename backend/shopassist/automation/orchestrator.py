"""Agent orchestrator for coordinating AI response generation."""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.automation.intent_classifier import Intent, IntentClassifier, IntentResult
from shopassist.automation.rag_answerer import AgentOutput, RAGAnswerer
from shopassist.automation.safety_policy import SafetyContext, SafetyDecision, SafetyPolicy
from shopassist.db.models import AgentRun, Message, Store, Ticket
from shopassist.integrations.llm.base import LLMProvider
from shopassist.integrations.llm.factory import get_llm_provider
from shopassist.knowledge.retriever import HybridRetriever, RetrievedChunk


@dataclass
class OrchestratorResult:
    """Result from the agent orchestrator."""

    draft_message: str
    internal_notes: str
    citations: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    intent: str
    confidence: float
    allow_auto_send: bool
    safety_reasons: list[str]
    escalate: bool
    escalate_reason: str | None
    agent_run_id: uuid.UUID


class AgentOrchestrator:
    """
    Orchestrates the AI agent workflow.

    Flow:
    1. Classify intent
    2. Execute tools if needed (order lookup, etc.)
    3. Retrieve relevant knowledge
    4. Generate response
    5. Evaluate safety policy
    6. Persist agent run
    """

    def __init__(
        self,
        llm_provider: LLMProvider | None = None,
        retriever: HybridRetriever | None = None,
    ):
        """
        Initialize the orchestrator.

        Args:
            llm_provider: LLM provider for generation
            retriever: Knowledge retriever
        """
        self.llm = llm_provider or get_llm_provider()
        self.retriever = retriever or HybridRetriever()
        self.intent_classifier = IntentClassifier(self.llm)
        self.rag_answerer = RAGAnswerer(self.llm)
        self.safety_policy = SafetyPolicy()

    async def run(
        self,
        db: AsyncSession,
        store: Store,
        ticket: Ticket,
        customer_message: str,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> OrchestratorResult:
        """
        Run the agent orchestration workflow.

        Args:
            db: Database session
            store: Store context
            ticket: Current ticket
            customer_message: Latest customer message
            conversation_history: Previous messages

        Returns:
            OrchestratorResult with draft response and metadata
        """
        tool_calls: list[dict[str, Any]] = []
        order_info: dict[str, Any] | None = None

        # Step 1: Classify intent
        intent_result = await self.intent_classifier.classify(
            message=customer_message,
            context=self._format_context(conversation_history),
        )

        # Step 2: Execute tools based on intent
        if intent_result.intent in {Intent.ORDER_STATUS, Intent.RETURNS}:
            # TODO: Implement Shopify order lookup
            # For now, mark as not verified
            tool_calls.append({
                "tool": "order_lookup",
                "input": {"message": customer_message},
                "result": {"found": False, "reason": "Not implemented yet"},
                "success": False,
            })

        # Step 3: Retrieve relevant knowledge
        retrieved_chunks = await self.retriever.retrieve(
            db=db,
            store_id=store.id,
            query=customer_message,
        )

        # Step 4: Generate response
        agent_output = await self.rag_answerer.generate(
            customer_message=customer_message,
            intent=intent_result.intent.value,
            retrieved_chunks=retrieved_chunks,
            conversation_history=conversation_history,
            order_info=order_info,
        )

        # Step 5: Analyze message for risk signals
        risk_signals = self.safety_policy.analyze_message(customer_message)

        # Step 6: Evaluate safety policy
        max_similarity = max(
            (c.similarity for c in retrieved_chunks),
            default=0.0,
        )

        safety_context = SafetyContext(
            intent=intent_result.intent,
            confidence=agent_output.confidence,
            max_chunk_similarity=max_similarity,
            has_refund_demand=risk_signals["has_refund_demand"],
            has_legal_threat=risk_signals["has_legal_threat"],
            has_chargeback_mention=risk_signals["has_chargeback_mention"],
            has_abusive_language=risk_signals["has_abusive_language"],
            order_verified=order_info is not None and order_info.get("found", False),
            customer_message=customer_message,
            store_settings=store.settings_json or {},
        )

        safety_decision = self.safety_policy.evaluate(safety_context)

        # Step 7: Persist agent run
        agent_run = await self._persist_agent_run(
            db=db,
            store=store,
            ticket=ticket,
            intent_result=intent_result,
            retrieved_chunks=retrieved_chunks,
            tool_calls=tool_calls,
            agent_output=agent_output,
            safety_decision=safety_decision,
        )

        # Build result
        citations = [
            {
                "chunk_id": str(c.chunk_id),
                "snippet": c.snippet,
                "source": c.source,
            }
            for c in agent_output.citations
        ]

        return OrchestratorResult(
            draft_message=agent_output.customer_message,
            internal_notes=agent_output.internal_notes,
            citations=citations,
            tool_calls=tool_calls,
            intent=intent_result.intent.value,
            confidence=agent_output.confidence,
            allow_auto_send=safety_decision.allow_auto_send,
            safety_reasons=safety_decision.reasons,
            escalate=agent_output.escalate or safety_decision.risk_level == "high",
            escalate_reason=agent_output.escalate_reason,
            agent_run_id=agent_run.id,
        )

    async def _persist_agent_run(
        self,
        db: AsyncSession,
        store: Store,
        ticket: Ticket,
        intent_result: IntentResult,
        retrieved_chunks: list[RetrievedChunk],
        tool_calls: list[dict[str, Any]],
        agent_output: AgentOutput,
        safety_decision: SafetyDecision,
    ) -> AgentRun:
        """Persist the agent run for auditing."""
        agent_run = AgentRun(
            store_id=store.id,
            ticket_id=ticket.id,
            model_name=self.llm.model_name,
            intent=intent_result.intent.value,
            confidence=agent_output.confidence,
            escalate=agent_output.escalate,
            escalate_reason=agent_output.escalate_reason,
            safety_decision_json={
                "allow_auto_send": safety_decision.allow_auto_send,
                "reasons": safety_decision.reasons,
                "recommended_action": safety_decision.recommended_action.value,
                "risk_level": safety_decision.risk_level,
            },
            retrieved_chunks_json=[
                {
                    "chunk_id": str(c.chunk_id),
                    "snippet": c.snippet,
                    "source": c.source,
                    "similarity": c.similarity,
                }
                for c in retrieved_chunks
            ],
            tool_calls_json=tool_calls,
            output_json={
                "customer_message": agent_output.customer_message,
                "internal_notes": agent_output.internal_notes,
                "actions_taken": agent_output.actions_taken,
                "citations": [
                    {"chunk_id": c.chunk_id, "snippet": c.snippet, "source": c.source}
                    for c in agent_output.citations
                ],
            },
        )

        db.add(agent_run)
        await db.flush()
        await db.refresh(agent_run)

        return agent_run

    def _format_context(
        self,
        history: list[dict[str, str]] | None,
    ) -> str:
        """Format conversation history as context string."""
        if not history:
            return ""

        formatted = []
        for msg in history[-3:]:  # Last 3 messages
            role = msg.get("role", "user")
            content = msg.get("content", "")
            formatted.append(f"{role}: {content}")

        return "\n".join(formatted)

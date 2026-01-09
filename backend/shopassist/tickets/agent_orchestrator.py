from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.automation.safety_policy import SafetyDecision, evaluate_safety
from shopassist.core.settings import settings
from shopassist.db.models import AgentRun, Message, SenderType, StoreSettings, Ticket
from shopassist.integrations.shopify.order_lookup import lookup_order_status
from shopassist.integrations.llm.factory import get_llm_client
from shopassist.knowledge.retrieval import hybrid_retrieve
from shopassist.utils.prompts import load_prompt, render_prompt


class Citation(BaseModel):
    chunk_id: str
    snippet: str


class AgentOutput(BaseModel):
    customer_message: str
    internal_notes: str
    actions_taken: list[str]
    citations: list[Citation]
    confidence: float = Field(ge=0.0, le=1.0)
    escalate: bool
    escalate_reason: str


class AgentRunResult(BaseModel):
    output: AgentOutput
    safety: SafetyDecision
    retrieved_chunks: list[dict]
    tool_calls: list[dict]
    model_name: str
    intent: str


def _intent_fallback(customer_message: str) -> tuple[str, float]:
    msg = customer_message.lower()
    if "where is my order" in msg or "order status" in msg or "tracking" in msg:
        return "order_status", 0.75
    if "return" in msg:
        return "returns", 0.7
    if "refund" in msg:
        return "refund_policy", 0.7
    if "shipping" in msg or "deliver" in msg:
        return "shipping_policy", 0.6
    if "discount" in msg or "coupon" in msg:
        return "discount_request", 0.6
    if any(w in msg for w in ["angry", "terrible", "chargeback", "sue", "lawyer"]):
        return "complaint", 0.7
    return "other", 0.4


_EMAIL_RE = re.compile(r"([A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,})", re.IGNORECASE)
_ORDER_RE = re.compile(r"(#?\\d{3,})")


async def run_agent_for_ticket(
    session: AsyncSession,
    *,
    ticket_id: uuid.UUID,
    customer_message: str,
) -> AgentRunResult:
    ticket = (await session.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one()
    store_settings = (
        await session.execute(select(StoreSettings).where(StoreSettings.store_id == ticket.store_id))
    ).scalar_one()

    llm = get_llm_client()

    # 1) intent classification
    intent_prompt = render_prompt(
        load_prompt("intent_classifier.prompt"),
        {"customer_message": customer_message},
    )
    intent = None
    intent_conf = None
    intent_notes = ""
    try:
        model_name = settings.openai_model if settings.llm_provider == "openai_compat" else "llama3.1"
        intent_res = await llm.complete_json(prompt=intent_prompt, model=model_name)
        payload = json.loads(intent_res.content)
        intent = payload["intent"]
        intent_conf = float(payload.get("confidence", 0.0))
        intent_notes = str(payload.get("notes", ""))
    except Exception:
        intent, intent_conf = _intent_fallback(customer_message)
        model_name = "fallback_rules"

    tool_calls: list[dict] = []
    tool_results: dict = {}

    # 2) order-specific tool requirement (MVP: ask for info; Shopify tool added in Phase 5)
    order_lookup_succeeded = False
    if intent in ("order_status", "returns"):
        email_match = _EMAIL_RE.search(customer_message)
        order_match = _ORDER_RE.search(customer_message)
        order_number = order_match.group(1) if order_match else None
        customer_email = email_match.group(1) if email_match else None

        if not order_number or not customer_email:
            out = AgentOutput(
                customer_message="To help with that, please share your order number and the email used at checkout.",
                internal_notes="Missing required identifiers for order-specific flow (MVP).",
                actions_taken=["ask_for_order_identifiers"],
                citations=[],
                confidence=0.55,
                escalate=False,
                escalate_reason="",
            )
            safety = evaluate_safety(
                customer_message=customer_message,
                intent=intent,
                confidence=out.confidence,
                retrieval_ok=False,
                order_lookup_succeeded=False,
                auto_send_enabled=store_settings.auto_send_enabled,
                min_confidence_autosend=store_settings.min_confidence_autosend,
                refund_sensitive_mode=store_settings.refund_sensitive_mode,
                always_escalate_intents=store_settings.always_escalate_intents,
            )
            await _persist_agent_run(
                session,
                ticket=ticket,
                model_name=model_name,
                intent=intent,
                confidence=out.confidence,
                escalate=out.escalate,
                safety=safety,
                retrieved_chunks=[],
                tool_calls=tool_calls,
                output=out,
            )
            return AgentRunResult(
                output=out,
                safety=safety,
                retrieved_chunks=[],
                tool_calls=tool_calls,
                model_name=model_name,
                intent=intent,
            )
        # If we have identifiers, attempt Shopify lookup.
        order_status = await lookup_order_status(
            session,
            store_id=ticket.store_id,
            order_number=order_number,
            customer_email=customer_email,
        )
        tool_calls.append(
            {
                "tool": "shopify_order_lookup",
                "input": {"order_number": order_number, "email": "[redacted]"},
                "success": order_status is not None,
            }
        )
        tool_results["order_status"] = order_status
        order_lookup_succeeded = order_status is not None

    # 3) retrieve store knowledge
    retrieved = await hybrid_retrieve(
        session,
        store_id=ticket.store_id,
        query=customer_message,
        top_k=6,
        min_similarity_threshold=store_settings.min_similarity_threshold,
    )
    retrieval_ok = len(retrieved) > 0

    # 4) RAG answer JSON via LLM
    sources_json = json.dumps(
        [{"chunk_id": r["chunk_id"], "content": r["content"][:1200]} for r in retrieved],
        ensure_ascii=False,
    )
    tool_results_json = json.dumps(tool_results, ensure_ascii=False)
    rag_prompt = render_prompt(
        load_prompt("rag_answerer.prompt"),
        {
            "customer_message": customer_message,
            "tool_results_json": tool_results_json,
            "sources_json": sources_json,
        },
    )

    try:
        if model_name == "fallback_rules":
            raise RuntimeError("no llm")
        rag_res = await llm.complete_json(prompt=rag_prompt, model=model_name)
        out = AgentOutput.model_validate_json(rag_res.content)
    except Exception:
        # deterministic grounded fallback: quote top chunk, otherwise escalate
        if not retrieved:
            out = AgentOutput(
                customer_message="I don’t have enough information in the store’s knowledge to answer that accurately. I can escalate this to a human, or you can share more details.",
                internal_notes=f"Retrieval returned 0 chunks. Intent={intent}. Notes={intent_notes}",
                actions_taken=["retrieved_knowledge"],
                citations=[],
                confidence=0.3,
                escalate=True,
                escalate_reason="No relevant knowledge retrieved",
            )
        else:
            top = retrieved[0]
            out = AgentOutput(
                customer_message=(
                    "Here’s what I found in the store policy/FAQ:\n\n"
                    f"{top['content'][:500].strip()}\n\n"
                    "If you can share what you’re trying to do (order status, return, refund, etc.), I can help further."
                ),
                internal_notes="LLM unavailable; returned top retrieved snippet as grounded fallback.",
                actions_taken=["retrieved_knowledge"],
                citations=[Citation(chunk_id=top["chunk_id"], snippet=top["content"][:240])],
                confidence=0.55,
                escalate=False,
                escalate_reason="",
            )

    # 5) validate citations refer to retrieved chunks
    allowed_ids = {r["chunk_id"] for r in retrieved}
    if any(c.chunk_id not in allowed_ids for c in out.citations):
        # hard fail -> escalate
        out = AgentOutput(
            customer_message="I’m not confident I can answer that from the store’s published information. I’m escalating to a human agent.",
            internal_notes="Model returned invalid citations; forced escalation.",
            actions_taken=["retrieved_knowledge", "citation_validation_failed"],
            citations=[],
            confidence=0.2,
            escalate=True,
            escalate_reason="Invalid citations",
        )

    # 6) safety decision
    safety = evaluate_safety(
        customer_message=customer_message,
        intent=intent,
        confidence=out.confidence,
        retrieval_ok=retrieval_ok,
        order_lookup_succeeded=order_lookup_succeeded,
        auto_send_enabled=store_settings.auto_send_enabled,
        min_confidence_autosend=store_settings.min_confidence_autosend,
        refund_sensitive_mode=store_settings.refund_sensitive_mode,
        always_escalate_intents=store_settings.always_escalate_intents,
    )

    # 7) persist agent run + draft agent message
    await _persist_agent_run(
        session,
        ticket=ticket,
        model_name=model_name,
        intent=intent,
        confidence=out.confidence,
        escalate=out.escalate,
        safety=safety,
        retrieved_chunks=retrieved,
        tool_calls=tool_calls,
        output=out,
    )

    return AgentRunResult(
        output=out,
        safety=safety,
        retrieved_chunks=retrieved,
        tool_calls=tool_calls,
        model_name=model_name,
        intent=intent,
    )


async def _persist_agent_run(
    session: AsyncSession,
    *,
    ticket: Ticket,
    model_name: str,
    intent: str,
    confidence: float,
    escalate: bool,
    safety: SafetyDecision,
    retrieved_chunks: list[dict],
    tool_calls: list[dict],
    output: AgentOutput,
) -> None:
    run = AgentRun(
        store_id=ticket.store_id,
        ticket_id=ticket.id,
        model_name=model_name,
        intent=intent,
        confidence=confidence,
        escalate=escalate,
        safety_decision_json=asdict(safety),
        retrieved_chunks_json=retrieved_chunks,
        tool_calls_json=tool_calls,
        output_json=output.model_dump(mode="json"),
    )
    session.add(run)
    session.add(
        Message(
            ticket_id=ticket.id,
            sender_type=SenderType.agent,
            content=output.customer_message,
            metadata_json={
                "agent_run_id": str(run.id),
                "intent": intent,
                "confidence": confidence,
                "safety": asdict(safety),
                "citations": [c.model_dump() for c in output.citations],
            },
        )
    )
    await session.commit()


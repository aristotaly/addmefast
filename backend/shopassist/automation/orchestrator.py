import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pgvector.sqlalchemy import Vector

from shopassist.db.models import KnowledgeChunk, AgentRun
from shopassist.integrations.llm.client import llm_client
from shopassist.knowledge.embeddings import embedding_service
from shopassist.db.models import Ticket
from shopassist.core.config import settings

async def load_prompt(name: str) -> str:
    # In a real app, cache this
    try:
        with open(f"../../shared/prompts/{name}", "r") as f:
            return f.read()
    except FileNotFoundError:
        # Fallback for dev relative paths if running from weird cwd
        with open(f"shared/prompts/{name}", "r") as f:
            return f.read()

class AgentOrchestrator:
    def __init__(self, db: AsyncSession, ticket: Ticket):
        self.db = db
        self.ticket = ticket
        self.store_id = ticket.store_id

    async def run(self, message: str) -> dict:
        # 1. Intent Classification
        intent_res = await self._classify_intent(message)
        
        # 2. Retrieval (RAG)
        context_chunks = await self._retrieve_knowledge(message)
        context_str = "\n".join([f"[{c.id}] {c.content}" for c in context_chunks])
        
        # 3. Tool Lookup (Order) - Stub for now
        order_info = "No order info provided."
        
        # 4. Generate Answer
        answer_res = await self._generate_answer(message, context_str, order_info)
        
        # 5. Safety Check
        safety_res = await self._check_safety(
            intent_res.get("intent"), 
            message, 
            answer_res.get("customer_response"),
            answer_res.get("confidence")
        )
        
        # 6. Persist Run
        run_record = AgentRun(
            store_id=self.store_id,
            ticket_id=self.ticket.id,
            model_name=settings.LLM_PROVIDER,
            intent=intent_res.get("intent", "unknown"),
            confidence=answer_res.get("confidence", 0.0),
            escalate=answer_res.get("escalate", False) or not safety_res.get("allow_auto_send"),
            safety_decision_json=safety_res,
            retrieved_chunks_json=[{"id": c.id, "content": c.content} for c in context_chunks],
            tool_calls_json={},
            output_json=answer_res
        )
        self.db.add(run_record)
        await self.db.commit()
        
        return {
            "response": answer_res.get("customer_response"),
            "draft_mode": not safety_res.get("allow_auto_send"),
            "run_id": run_record.id
        }

    async def _classify_intent(self, message: str) -> dict:
        prompt_tmpl = await load_prompt("intent_classifier.prompt")
        prompt = prompt_tmpl.replace("{{message}}", message)
        
        raw = await llm_client.generate(prompt)
        try:
            return json.loads(raw)
        except:
            return {"intent": "other", "confidence": 0.5}

    async def _retrieve_knowledge(self, query: str, limit: int = 3):
        embedding = await embedding_service.get_embeddings([query])
        vec = embedding[0]
        
        # PGVector search
        stmt = select(KnowledgeChunk).where(KnowledgeChunk.store_id == self.store_id).order_by(KnowledgeChunk.embedding.cosine_distance(vec)).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def _generate_answer(self, message: str, context: str, order_info: str) -> dict:
        prompt_tmpl = await load_prompt("rag_answerer.prompt")
        prompt = prompt_tmpl.replace("{{message}}", message)\
                            .replace("{{context}}", context)\
                            .replace("{{order_info}}", order_info)
        
        raw = await llm_client.generate(prompt)
        try:
            return json.loads(raw)
        except:
             return {
                 "customer_response": "I'm having trouble processing that right now. Let me connect you to a human.",
                 "confidence": 0.0,
                 "escalate": True
             }

    async def _check_safety(self, intent, message, response, confidence) -> dict:
        prompt_tmpl = await load_prompt("risk_detector.prompt")
        prompt = prompt_tmpl.replace("{{intent}}", str(intent))\
                            .replace("{{message}}", message)\
                            .replace("{{response}}", response)\
                            .replace("{{confidence}}", str(confidence))
        
        raw = await llm_client.generate(prompt)
        try:
            return json.loads(raw)
        except:
            return {"allow_auto_send": False, "reason": "Safety check failed parsing"}


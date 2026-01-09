import pytest
from unittest.mock import AsyncMock, MagicMock
from shopassist.automation.orchestrator import AgentOrchestrator
from shopassist.db.models import Ticket

@pytest.mark.asyncio
async def test_agent_orchestrator_run():
    # Mock DB
    mock_db = AsyncMock()
    mock_db.execute = AsyncMock()
    mock_db.commit = AsyncMock()
    
    # Mock Ticket
    mock_ticket = Ticket(id=1, store_id=1)
    
    # Init Orchestrator
    orchestrator = AgentOrchestrator(mock_db, mock_ticket)
    
    # Mock internal methods to avoid actual LLM calls
    orchestrator._classify_intent = AsyncMock(return_value={"intent": "order_status", "confidence": 0.9})
    orchestrator._retrieve_knowledge = AsyncMock(return_value=[])
    orchestrator._generate_answer = AsyncMock(return_value={"customer_response": "Hi", "confidence": 0.9, "escalate": False})
    orchestrator._check_safety = AsyncMock(return_value={"allow_auto_send": True})
    
    # Run
    res = await orchestrator.run("Where is my order?")
    
    assert res["response"] == "Hi"
    assert res["draft_mode"] == False
    assert mock_db.add.called

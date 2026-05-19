import json
from unittest.mock import AsyncMock, patch

import pytest

from agents.base_agent import BaseAgent
from agents.customer_agent import CustomerAgent
from agents.inventory_agent import InventoryAgent
from agents.logistics_agent import LogisticsAgent
from agents.payment_agent import PaymentAgent
from agents.analytics_agent import AnalyticsAgent
from agents.notification_agent import NotificationAgent
from agents.orchestrator import Orchestrator


class DummyAgent(BaseAgent):
    agent_name = "dummy_agent"

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        return "DB CONTEXT"


@pytest.mark.asyncio
async def test_parse_result_valid_json():
    agent = DummyAgent()
    raw = '{"status":"success","action":"ok","details":"done","confidence":0.8}'
    parsed = agent._parse_result(raw)
    assert parsed["status"] == "success"
    assert parsed["action"] == "ok"
    assert parsed["confidence"] == 0.8


@pytest.mark.asyncio
async def test_parse_result_with_markdown_json():
    agent = DummyAgent()
    raw = '```json\n{"status":"success","action":"ok","details":"done","confidence":0.8}\n```'
    parsed = agent._parse_result(raw)
    assert parsed["status"] == "success"


@pytest.mark.asyncio
async def test_parse_result_invalid_json_returns_parse_failed():
    agent = DummyAgent()
    raw = "Not JSON"
    parsed = agent._parse_result(raw)
    assert parsed["action"] == "parse_failed"
    assert "raw" in parsed


def test_agent_build_prompt_includes_agent_name():
    agent = PaymentAgent()
    prompt = agent._build_prompt("Fix payment", "RAG CONTEXT", "DB CONTEXT")
    assert "payment_agent" in prompt
    assert "DATABASE CONTEXT" in prompt or "DB CONTEXT" in prompt


@pytest.mark.asyncio
async def test_tool_invocation_cycle(monkeypatch):
    agent = DummyAgent()
    monkeypatch.setattr("agents.base_agent.retrieve_context", AsyncMock(return_value="rag context"))
    monkeypatch.setattr(
        "agents.base_agent.tool_registry.invoke",
        AsyncMock(return_value={"success": True, "result": {"mock": "ok"}}),
    )
    monkeypatch.setattr(agent, "_log_action", AsyncMock(return_value=1))
    monkeypatch.setattr(agent, "_escalate_to_human", AsyncMock(return_value=None))

    agent._call_llm = AsyncMock(side_effect=[
        json.dumps({
            "status": "success",
            "action": "review",
            "details": "needs tool",
            "confidence": 0.9,
            "tool_call": {"name": "lookup_order", "params": {"order_id": 1}},
        }),
        json.dumps({
            "status": "success",
            "action": "final",
            "details": "done",
            "confidence": 0.9,
        }),
    ])

    result = await agent.run("Check order 1", order_id=1)
    assert result["action"] == "final"
    assert result["tools_used"][0]["name"] == "lookup_order"
    assert result["_log_id"] == 1


@pytest.mark.parametrize(
    "agent_class",
    [
        InventoryAgent,
        PaymentAgent,
        LogisticsAgent,
        CustomerAgent,
        AnalyticsAgent,
        NotificationAgent,
    ],
)
def test_every_agent_build_prompt(agent_class):
    agent = agent_class()
    prompt = agent._build_prompt("Sample task", "RAG context", "DB context")
    assert agent.agent_name in prompt
    assert "RESPONSE FORMAT" in prompt


def test_orchestrator_parse_dispatch_plan():
    orch = Orchestrator()
    raw = '{"reasoning":"plan","tasks":[{"agent":"logistics_agent","task":"Track order","order_id":1}]}'
    parsed = orch._parse_dispatch_plan(raw)
    assert parsed["tasks"][0]["agent"] == "logistics_agent"


def test_orchestrator_parse_dispatch_plan_with_markdown():
    orch = Orchestrator()
    raw = "```json\n{"\"reasoning\":\"plan\",\"tasks\":[{\"agent\":\"inventory_agent\",\"task\":\"Check stock\"}]}\n```"
    parsed = orch._parse_dispatch_plan(raw)
    assert parsed["tasks"][0]["agent"] == "inventory_agent"

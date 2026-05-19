import pytest

from agents.tools import tool_registry
from memory import get_session_memory, save_agent_result


def test_tool_registry_contains_builtin_tools():
    assert tool_registry.get_tool("lookup_order") is not None
    assert tool_registry.get_tool("lookup_product") is not None
    spec = tool_registry.tool_specs()
    assert "lookup_order" in spec
    assert "update_stock" in spec


@pytest.mark.asyncio
async def test_tool_registry_invoke_unknown_tool():
    result = await tool_registry.invoke("unknown_tool", {})
    assert result["success"] is False
    assert "not found" in result["error"]


@pytest.mark.asyncio
async def test_memory_save_and_retrieve(monkeypatch):
    class DummyRedis:
        def __init__(self):
            self.data = {}

        async def rpush(self, key, value):
            self.data.setdefault(key, []).append(value)

        async def expire(self, key, ttl):
            pass

        async def lrange(self, key, start, end):
            return self.data.get(key, [])[start : end + 1]

    dummy_redis = DummyRedis()
    monkeypatch.setattr("memory.redis_client", dummy_redis)

    await save_agent_result("session1", "agent_x", {"action": "ok"})
    memory_text = await get_session_memory("session1")
    assert "agent_x" in memory_text
    assert "ok" in memory_text

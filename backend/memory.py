import json
import redis.asyncio as aioredis
from config import settings

redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
MEMORY_TTL = 3600  # 1 hour


async def save_agent_result(session_id: str, agent_name: str, result: dict):
    if not session_id:
        return
    key = f"agent_memory:{session_id}"
    entry = {"agent": agent_name, "result": result}
    await redis_client.rpush(key, json.dumps(entry))
    await redis_client.expire(key, MEMORY_TTL)


async def get_session_memory(session_id: str) -> str:
    if not session_id:
        return ""
    key = f"agent_memory:{session_id}"
    raw_entries = await redis_client.lrange(key, 0, -1)
    if not raw_entries:
        return ""

    lines = ["Prior Agent Actions in this Session:"]
    for raw in raw_entries:
        try:
            entry = json.loads(raw)
            lines.append(f"- {entry['agent']}: {entry['result'].get('action', 'N/A')}")
        except json.JSONDecodeError:
            pass

    return "\n".join(lines)

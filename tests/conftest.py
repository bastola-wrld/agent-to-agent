import sys
from pathlib import Path
from unittest.mock import AsyncMock

# Ensure backend code is importable from the repository root.
ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


# Use dummy LLM classes so imports never attempt real Ollama traffic.
class DummyOllama:
    def __init__(self, *args, **kwargs):
        pass

    def complete(self, prompt):
        return '{"status":"success","action":"noop","details":"stub response","confidence":0.9}'


class DummyOllamaEmbedding:
    def __init__(self, *args, **kwargs):
        pass


class DummyRedis:
    def __init__(self, *args, **kwargs):
        self.storage = {}

    def pubsub(self):
        return self

    async def subscribe(self, *args, **kwargs):
        return None

    async def publish(self, *args, **kwargs):
        return 1

    async def rpush(self, key, value):
        self.storage.setdefault(key, []).append(value)
        return len(self.storage[key])

    async def expire(self, key, seconds):
        return True

    async def lrange(self, key, start, end):
        return self.storage.get(key, [])[start : end + 1]

    async def listen(self):
        if False:
            yield None


# Patch imported external connectors before any backend module creates them.
try:
    import llama_index.llms.ollama as _ollama_mod

    _ollama_mod.Ollama = DummyOllama
except ModuleNotFoundError:
    pass

try:
    import llama_index.embeddings.ollama as _embed_mod

    _embed_mod.OllamaEmbedding = DummyOllamaEmbedding
except ModuleNotFoundError:
    pass

try:
    import redis.asyncio as aioredis

    aioredis.from_url = lambda *args, **kwargs: DummyRedis()
except ModuleNotFoundError:
    pass


import pytest


@pytest.fixture(autouse=True)
def patch_broadcast_and_cache(monkeypatch):
    """Avoid external Redis and startup side effects during tests."""
    try:
        import main as backend_main
        import websocket.manager as websocket_manager
        import memory as backend_memory
    except ImportError:
        backend_main = None
        websocket_manager = None
        backend_memory = None

    if backend_main:
        monkeypatch.setattr(backend_main, "load_existing_index", lambda: None)
        monkeypatch.setattr(backend_main, "load_all_documents", lambda: [])
        monkeypatch.setattr(backend_main, "FastAPICache", AsyncMock(init=AsyncMock()))
        monkeypatch.setattr(
            backend_main.aioredis, "from_url", lambda *args, **kwargs: DummyRedis()
        )

    if websocket_manager:
        if hasattr(websocket_manager, "manager"):
            websocket_manager.manager.redis = DummyRedis()
            websocket_manager.manager.pubsub = websocket_manager.manager
            websocket_manager.manager.broadcast = AsyncMock()
            websocket_manager.manager.broadcast_agent = AsyncMock()

    if backend_memory:
        if hasattr(backend_memory, "redis_client"):
            backend_memory.redis_client = DummyRedis()

    yield


@pytest.fixture
async def async_client():
    """HTTP client for ASGI tests."""
    import httpx
    from main import app

    async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
        yield client

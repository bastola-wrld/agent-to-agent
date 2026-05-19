"""
A2A E-Commerce Platform — FastAPI Main Application
Entry point: uvicorn main:app --reload
"""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uuid
from llama_index.core import Settings
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from config import LLM_MODEL, OLLAMA_BASE_URL, LLM_TIMEOUT, EMBED_MODEL

# Configure LlamaIndex to use Ollama globally
Settings.llm = Ollama(
    model=LLM_MODEL, base_url=OLLAMA_BASE_URL, request_timeout=LLM_TIMEOUT
)
Settings.embed_model = OllamaEmbedding(model_name=EMBED_MODEL, base_url=OLLAMA_BASE_URL)

from agents.orchestrator import Orchestrator  # noqa: E402

# Database initialization handled via Alembic
from rag.indexer import build_index, load_existing_index  # noqa: E402
from rag.loader import load_all_documents  # noqa: E402
from routers import logs, orders, products, auth  # noqa: E402
from websocket.manager import manager  # noqa: E402
from rate_limit import default_limit, solve_limit  # noqa: E402
from fastapi_cache import FastAPICache  # noqa: E402
from fastapi_cache.backends.redis import RedisBackend  # noqa: E402
from redis import asyncio as aioredis  # noqa: E402


# ─── Startup / Shutdown ────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("\n🚀 A2A E-Commerce Platform starting up...")

    # Try loading existing ChromaDB index first, build if empty
    index = load_existing_index()
    if index is None:
        print("🔨 Building RAG index from DB + policy docs...")
        docs = await load_all_documents()
        build_index(docs)
    else:
        print("✅ Reusing existing ChromaDB index.")

    redis = aioredis.from_url(settings.REDIS_URL)
    FastAPICache.init(RedisBackend(redis), prefix="fastapi-cache")
    print("✅ FastAPI Cache initialized.")

    print("✅ Backend ready.\n")
    yield
    print("👋 A2A Platform shutting down.")


# ─── App ───────────────────────────────────────────────────

app = FastAPI(
    title="A2A E-Commerce Platform",
    description="Multi-agent AI platform for real-time e-commerce problem solving",
    version="1.0.0",
    lifespan=lifespan,
    dependencies=[Depends(default_limit)],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'"

    return response


# ─── Routers ───────────────────────────────────────────────

app.include_router(auth.router)
app.include_router(orders.router)
app.include_router(products.router)
app.include_router(logs.router)


# ─── Models ────────────────────────────────────────────────


class SolveRequest(BaseModel):
    problem: str
    session_id: str = ""


# ─── Endpoints ─────────────────────────────────────────────


@app.get("/")
def root():
    return {
        "name": "A2A E-Commerce Platform",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.post("/solve")
async def solve(request: SolveRequest, _=Depends(solve_limit)):
    """
    Main entry point: receive a problem string, orchestrate agents, return result.
    """
    orchestrator = Orchestrator()
    result = await orchestrator.orchestrate(request.problem, request.session_id)
    return result


@app.post("/reindex-rag")
async def reindex_rag():
    """
    Trigger a full RAG reindex — re-embeds all DB rows and policy docs.
    """
    start = time.time()
    from rag.indexer import rebuild_index
    from rag.retriever import invalidate_query_engine

    docs = await load_all_documents()
    rebuild_index(docs)
    invalidate_query_engine()

    duration_ms = int((time.time() - start) * 1000)
    await manager.broadcast_agent(
        "system", f"RAG reindexed: {len(docs)} documents in {duration_ms}ms", "log"
    )
    return {"indexed": len(docs), "duration_ms": duration_ms}


# ─── WebSocket ─────────────────────────────────────────────


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive — client can send pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text('{"type":"pong"}')
    except WebSocketDisconnect:
        await manager.disconnect(websocket)

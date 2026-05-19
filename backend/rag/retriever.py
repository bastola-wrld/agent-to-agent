"""
RAG Retriever — query engine wrapper that searches ChromaDB
and returns top-k relevant text chunks.
"""

from llama_index.core import VectorStoreIndex
from llama_index.core.query_engine import BaseQueryEngine

from config import RAG_TOP_K
from rag.indexer import get_index

_query_engine: BaseQueryEngine | None = None


def get_query_engine() -> BaseQueryEngine | None:
    """Build or reuse the query engine from the current index."""
    global _query_engine
    index: VectorStoreIndex | None = get_index()
    if index is None:
        return None
    if _query_engine is None:
        from llama_index.llms.ollama import Ollama
        from config import LLM_MODEL, OLLAMA_BASE_URL, LLM_TIMEOUT

        llm = Ollama(
            model=LLM_MODEL, base_url=OLLAMA_BASE_URL, request_timeout=LLM_TIMEOUT
        )
        _query_engine = index.as_query_engine(
            similarity_top_k=RAG_TOP_K,
            response_mode="no_text",  # we only want source nodes, not a generated answer
            llm=llm,
        )
    return _query_engine


def invalidate_query_engine():
    """Call after rebuilding index so the engine is recreated."""
    global _query_engine
    _query_engine = None


import json
from database import AsyncSessionLocal, RagEvalLog


async def retrieve_context(query: str, top_k: int = RAG_TOP_K) -> str:
    """
    Embed the query, search ChromaDB, return top_k chunks as plain text.
    Returns empty string if index isn't ready.
    """
    engine = get_query_engine()
    if engine is None:
        return ""

    try:
        # Update top_k dynamically if different from default
        engine._retriever._similarity_top_k = top_k
        response = engine.query(query)

        # Collect source node texts
        chunks = []
        scores = []
        for node in response.source_nodes:
            chunks.append(node.node.get_content())
            scores.append(node.score if node.score else 0.0)

        # Log retrieval to DB
        async with AsyncSessionLocal() as db:
            log_entry = RagEvalLog(
                query=query,
                retrieved_chunks=json.dumps(chunks),
                confidence_score=sum(scores) / len(scores) if scores else 0.0,
            )
            db.add(log_entry)
            await db.commit()

        return "\n\n---\n\n".join(chunks) if chunks else ""
    except Exception as e:
        print(f"⚠️  RAG retrieval failed for query '{query[:60]}...': {e}")
        return ""

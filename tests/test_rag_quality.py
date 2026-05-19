import os
import pytest

from rag.retriever import retrieve_context

RAG_QUERY_SUITE = [
    {
        "query": "What is the return policy for late deliveries?",
        "expected_keywords": ["return", "late deliveries", "refund"],
    },
    {
        "query": "How do I check stock for a product SKU?",
        "expected_keywords": ["stock", "SKU", "inventory"],
    },
    {
        "query": "When will order 1 be delivered?",
        "expected_keywords": ["order", "delivered", "shipment"],
    },
]


@pytest.mark.skipif(
    os.getenv("RUN_RAG_QUALITY") != "1",
    reason="RAG quality regression requires a live index and should be run after reindex.",
)
@pytest.mark.asyncio
async def test_rag_recall_at_3():
    """Evaluate recall@3 for a fixed query suite against the current RAG index."""
    hits = 0
    for item in RAG_QUERY_SUITE:
        context = await retrieve_context(item["query"], top_k=3)
        text = context.lower()
        if all(keyword.lower() in text for keyword in item["expected_keywords"]):
            hits += 1

    recall = hits / len(RAG_QUERY_SUITE)
    assert recall >= 0.6, f"RAG recall@3 fell below threshold: {recall:.2f}"

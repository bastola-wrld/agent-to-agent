from unittest.mock import MagicMock

import pytest
from llama_index.core import Document

from rag import indexer, retriever, loader


class DummySession:
    def __init__(self):
        self.committed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def add(self, _):
        pass

    async def commit(self):
        self.committed = True


class DummyNode:
    def __init__(self, content, score=1.0):
        self.node = MagicMock(get_content=MagicMock(return_value=content))
        self.score = score


class DummyEngine:
    def __init__(self, nodes):
        self.source_nodes = nodes

    def query(self, query):
        return self


def test_build_index_creates_and_resets_collection(monkeypatch):
    mock_client = MagicMock()
    mock_collection = MagicMock()
    mock_client.get_or_create_collection.return_value = mock_collection
    mock_client.delete_collection = MagicMock()
    monkeypatch.setattr(
        indexer,
        "chromadb",
        MagicMock(PersistentClient=MagicMock(return_value=mock_client)),
    )
    monkeypatch.setattr(
        indexer, "ChromaVectorStore", MagicMock(return_value=MagicMock())
    )
    monkeypatch.setattr(
        indexer,
        "StorageContext",
        MagicMock(from_defaults=MagicMock(return_value="ctx")),
    )
    fake_index = MagicMock()
    monkeypatch.setattr(
        indexer,
        "VectorStoreIndex",
        MagicMock(from_documents=MagicMock(return_value=fake_index)),
    )
    monkeypatch.setattr(indexer, "OllamaEmbedding", MagicMock(return_value=MagicMock()))

    result = indexer.build_index([Document(text="hello")], reset=True)
    assert result is fake_index
    mock_client.delete_collection.assert_called_once()


def test_load_existing_index_returns_none_when_empty(monkeypatch):
    mock_client = MagicMock()
    mock_collection = MagicMock(count=MagicMock(return_value=0))
    mock_client.get_or_create_collection.return_value = mock_collection
    monkeypatch.setattr(
        indexer,
        "chromadb",
        MagicMock(PersistentClient=MagicMock(return_value=mock_client)),
    )
    monkeypatch.setattr(indexer, "ChromaVectorStore", MagicMock())
    monkeypatch.setattr(
        indexer,
        "StorageContext",
        MagicMock(from_defaults=MagicMock(return_value="ctx")),
    )
    monkeypatch.setattr(indexer, "OllamaEmbedding", MagicMock(return_value=MagicMock()))

    assert indexer.load_existing_index() is None


def test_load_existing_index_returns_index(monkeypatch):
    mock_client = MagicMock()
    mock_collection = MagicMock(count=MagicMock(return_value=1))
    mock_client.get_or_create_collection.return_value = mock_collection
    monkeypatch.setattr(
        indexer,
        "chromadb",
        MagicMock(PersistentClient=MagicMock(return_value=mock_client)),
    )
    monkeypatch.setattr(
        indexer, "ChromaVectorStore", MagicMock(return_value=MagicMock())
    )
    monkeypatch.setattr(
        indexer,
        "StorageContext",
        MagicMock(from_defaults=MagicMock(return_value="ctx")),
    )
    fake_index = MagicMock()
    monkeypatch.setattr(
        indexer,
        "VectorStoreIndex",
        MagicMock(from_vector_store=MagicMock(return_value=fake_index)),
    )
    monkeypatch.setattr(indexer, "OllamaEmbedding", MagicMock(return_value=MagicMock()))

    assert indexer.load_existing_index() is fake_index


@pytest.mark.asyncio
async def test_retrieve_context_returns_text_and_commits(monkeypatch):
    fake_nodes = [DummyNode("chunk one"), DummyNode("chunk two")]
    monkeypatch.setattr(retriever, "get_query_engine", lambda: DummyEngine(fake_nodes))
    monkeypatch.setattr(
        retriever, "AsyncSessionLocal", MagicMock(return_value=DummySession())
    )

    text = await retriever.retrieve_context("hello")
    assert "chunk one" in text
    assert "chunk two" in text


def test_load_policy_documents_reads_txt_files(tmp_path, monkeypatch):
    policy_dir = tmp_path / "docs"
    policy_dir.mkdir()
    file_path = policy_dir / "return_policy.txt"
    file_path.write_text("Return policy content")

    monkeypatch.setattr(loader, "POLICY_DOCS_DIR", str(policy_dir))
    docs = loader.load_policy_documents()

    assert len(docs) == 1
    assert docs[0].text == "Return policy content"


import asyncio


def test_load_all_documents_calls_subcomponents(monkeypatch):
    monkeypatch.setattr(
        loader, "load_product_documents", lambda db: [Document(text="p1")]
    )
    monkeypatch.setattr(
        loader, "load_order_documents", lambda db: [Document(text="o1")]
    )
    monkeypatch.setattr(
        loader, "load_policy_documents", lambda: [Document(text="policy")]
    )

    async def run_loader():
        return await loader.load_all_documents()

    docs = asyncio.run(run_loader())
    assert len(docs) == 3

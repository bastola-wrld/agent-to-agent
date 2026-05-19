"""
RAG Indexer — builds and maintains the ChromaDB vector index
using LlamaIndex + Ollama nomic-embed-text embeddings.
"""

import chromadb
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core import Document
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

from config import CHROMA_COLLECTION, CHROMA_PATH, EMBED_MODEL, OLLAMA_BASE_URL

# ─── Shared state ─────────────────────────────────────────
_index: VectorStoreIndex | None = None


def _get_embed_model() -> OllamaEmbedding:
    return OllamaEmbedding(
        model_name=EMBED_MODEL,
        base_url=OLLAMA_BASE_URL,
    )


def _get_chroma_collection(reset: bool = False):
    """Get or create the ChromaDB collection."""
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    if reset:
        try:
            client.delete_collection(CHROMA_COLLECTION)
            print(f"🗑️  Deleted existing ChromaDB collection: {CHROMA_COLLECTION}")
        except Exception:
            pass
    collection = client.get_or_create_collection(CHROMA_COLLECTION)
    return client, collection


def build_index(documents: list[Document], reset: bool = False) -> VectorStoreIndex:
    """
    Build (or rebuild) the ChromaDB vector index from a list of Documents.
    Stores the index in the global _index variable for reuse.
    """
    global _index

    print(f"🔨 Building vector index with {len(documents)} documents...")
    client, collection = _get_chroma_collection(reset=reset)

    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    embed_model = _get_embed_model()

    _index = VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        embed_model=embed_model,
        show_progress=True,
    )
    print(f"✅ Vector index built. {len(documents)} documents embedded in ChromaDB.")
    return _index


def rebuild_index(documents: list[Document]) -> VectorStoreIndex:
    """Full rebuild — clears ChromaDB and reindexes everything."""
    return build_index(documents, reset=True)


def load_existing_index() -> VectorStoreIndex | None:
    """
    Load an existing ChromaDB index without re-embedding.
    Returns None if no index exists.
    """
    global _index
    try:
        client, collection = _get_chroma_collection(reset=False)
        if collection.count() == 0:
            print("⚠️  ChromaDB collection is empty. Run /reindex-rag to build it.")
            return None

        vector_store = ChromaVectorStore(chroma_collection=collection)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        embed_model = _get_embed_model()

        _index = VectorStoreIndex.from_vector_store(
            vector_store,
            storage_context=storage_context,
            embed_model=embed_model,
        )
        print(f"✅ Loaded existing ChromaDB index ({collection.count()} vectors).")
        return _index
    except Exception as e:
        print(f"⚠️  Could not load existing index: {e}")
        return None


def get_index() -> VectorStoreIndex | None:
    """Return the current in-memory index."""
    return _index

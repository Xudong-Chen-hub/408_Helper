"""
ChromaDB client singleton and helper utilities.
"""
from typing import Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings

_client: Optional[chromadb.PersistentClient] = None


def get_chroma_client() -> chromadb.PersistentClient:
    """Return the singleton ChromaDB persistent client."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _client


def get_or_create_collection(collection_name: str):
    """Get an existing collection or create a new one."""
    client = get_chroma_client()
    return client.get_or_create_collection(name=collection_name)


def delete_collection(collection_name: str):
    """Delete a ChromaDB collection by name."""
    client = get_chroma_client()
    try:
        client.delete_collection(name=collection_name)
        return True
    except Exception:
        return False

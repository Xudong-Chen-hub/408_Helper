"""
Embedding wrapper — OpenAI-compatible API.
Works with: OpenAI, DeepSeek, Qwen (DashScope), or any compatible endpoint.
No local model needed — zero torch/scipy dependencies.
"""
from openai import OpenAI
from app.config import settings

_client: OpenAI | None = None


def get_embedding_client() -> OpenAI:
    """Lazy-load the embedding API client (singleton)."""
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.EMBEDDING_API_KEY,
            base_url=settings.EMBEDDING_API_BASE,
        )
    return _client


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings via API for a list of text strings.
    Returns a list of float vectors (dimension depends on the model).
    """
    client = get_embedding_client()
    response = client.embeddings.create(
        model=settings.EMBEDDING_MODEL_NAME,
        input=texts,
    )
    # Sort by index to maintain input order
    sorted_data = sorted(response.data, key=lambda x: x.index)
    return [d.embedding for d in sorted_data]


def embed_query(query: str) -> list[float]:
    """Generate embedding for a single query string."""
    return embed_texts([query])[0]

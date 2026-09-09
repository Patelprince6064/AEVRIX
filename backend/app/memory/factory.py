"""Factory functions for embedding providers, vector stores, and memory managers."""
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.base import EmbeddingProvider, VectorStore
from agent.memory.mock_store import MockEmbeddingProvider
from backend.app.core.config import Settings, get_settings
from backend.app.memory.embeddings import FastEmbedProvider, OpenAIEmbeddingProvider
from backend.app.memory.pgvector_store import PgVectorStore
from backend.app.memory.sqlite_vector_store import SQLiteVectorStore


def create_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider:
    """Create embedding provider based on configuration."""
    settings = settings or get_settings()
    provider = getattr(settings, "EMBEDDING_PROVIDER", "fastembed").lower().strip()

    if provider == "openai" and getattr(settings, "LLM_API_KEY", ""):
        return OpenAIEmbeddingProvider(
            api_key=settings.LLM_API_KEY,
            model_name=getattr(settings, "EMBEDDING_MODEL", "text-embedding-3-small"),
            dimensions=getattr(settings, "EMBEDDING_DIMENSIONS", 1536),
            base_url=getattr(settings, "LLM_BASE_URL", None),
        )
    elif provider == "mock":
        return MockEmbeddingProvider(dimensions=getattr(settings, "EMBEDDING_DIMENSIONS", 384))
    else:
        return FastEmbedProvider(
            model_name=getattr(settings, "EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"),
            dimensions=getattr(settings, "EMBEDDING_DIMENSIONS", 384),
        )


def create_vector_store(session: AsyncSession, settings: Settings | None = None) -> VectorStore:
    """Create appropriate VectorStore implementation depending on DB engine."""
    settings = settings or get_settings()
    if settings.DATABASE_URL.startswith("postgresql"):
        return PgVectorStore(session)
    return SQLiteVectorStore(session)

"""Embedding providers for production (FastEmbed) and testing."""
import asyncio
import logging
from typing import List, Optional

from agent.memory.base import EmbeddingProvider
from agent.memory.mock_store import MockEmbeddingProvider

logger = logging.getLogger("nova.memory.embeddings")


_GLOBAL_FASTEMBED_MODELS: dict = {}


class FastEmbedProvider(EmbeddingProvider):
    """Local ONNX-based embedding provider using fastembed (~80MB, CPU-friendly, no PyTorch)."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5", dimensions: int = 384):
        self._model_name = model_name
        self._dimensions = dimensions

    def _load_model(self):
        global _GLOBAL_FASTEMBED_MODELS
        if self._model_name not in _GLOBAL_FASTEMBED_MODELS:
            try:
                from fastembed import TextEmbedding
                logger.info(f"Loading FastEmbed model: {self._model_name}...")
                _GLOBAL_FASTEMBED_MODELS[self._model_name] = TextEmbedding(model_name=self._model_name)
                logger.info("FastEmbed model loaded successfully.")
            except ImportError:
                logger.warning("fastembed not installed. Falling back to internal mock embedding.")
                _GLOBAL_FASTEMBED_MODELS[self._model_name] = None
        return _GLOBAL_FASTEMBED_MODELS.get(self._model_name)

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def model_name(self) -> str:
        return self._model_name

    def _sync_embed(self, texts: List[str]) -> List[List[float]]:
        model = self._load_model()
        if model is None:
            # Fallback mock embed
            mock = MockEmbeddingProvider(dimensions=self._dimensions)
            return [asyncio.run(mock.embed_one(t)) for t in texts]

        embeddings = list(model.embed(texts))
        return [emb.tolist() for emb in embeddings]

    async def embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._sync_embed, texts)


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI API-based embedding provider (text-embedding-3-small)."""

    def __init__(self, api_key: str, model_name: str = "text-embedding-3-small", dimensions: int = 1536, base_url: str | None = None):
        self._api_key = api_key
        self._model_name = model_name
        self._dimensions = dimensions
        self._base_url = base_url

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def model_name(self) -> str:
        return self._model_name

    async def embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._api_key, base_url=self._base_url)
        response = await client.embeddings.create(
            input=texts,
            model=self._model_name,
        )
        return [item.embedding for item in response.data]

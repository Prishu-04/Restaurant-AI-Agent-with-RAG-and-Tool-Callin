"""Lazy, process-local Sentence Transformers implementation."""

import asyncio
import math
from collections.abc import Sequence
from threading import Lock

from app.application.ports.embedding import EmbeddingProvider


class SentenceTransformerEmbeddings(EmbeddingProvider):
    def __init__(self, model_name: str, dimensions: int = 384) -> None:
        self._model_name = model_name
        self._dimensions = dimensions
        self._model = None
        self._model_lock = Lock()

    @property
    def model_name(self) -> str:
        return self._model_name

    def _load_model(self):
        with self._model_lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self._model_name)
        return self._model

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        return await asyncio.to_thread(self._embed_sync, list(texts))

    def _embed_sync(self, texts: list[str]) -> list[list[float]]:
        vectors = self._load_model().encode(
            texts,
            batch_size=min(32, len(texts)),
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        if len(vectors) != len(texts):
            raise ValueError("embedding model returned the wrong batch size")
        result: list[list[float]] = []
        for vector in vectors:
            values = [float(value) for value in vector.tolist()]
            if len(values) != self._dimensions:
                raise ValueError(f"embedding dimension must be {self._dimensions}")
            if not all(math.isfinite(value) for value in values):
                raise ValueError("embedding values must be finite")
            result.append(values)
        return result

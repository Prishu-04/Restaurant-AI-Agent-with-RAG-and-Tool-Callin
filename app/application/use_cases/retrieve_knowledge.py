"""Top-K evidence retrieval with a configurable sufficiency threshold."""

import logging
import time
from typing import Any

from app.application.knowledge import RetrievalResult
from app.application.ports.embedding import EmbeddingProvider
from app.application.ports.knowledge import KnowledgeUnitOfWorkFactory

logger = logging.getLogger("restaurant_agent.trace")


class RetrieveKnowledge:
    def __init__(
        self,
        embedder: EmbeddingProvider,
        uow_factory: KnowledgeUnitOfWorkFactory,
        top_k: int = 5,
        minimum_score: float = 0.35,
    ) -> None:
        if top_k < 1 or not 0 <= minimum_score <= 1:
            raise ValueError("invalid retrieval top_k or minimum score")
        self._embedder = embedder
        self._uow_factory = uow_factory
        self._top_k = top_k
        self._minimum_score = minimum_score

    async def execute(self, query: str, filters: dict[str, Any] | None = None) -> RetrievalResult:
        total_started = time.perf_counter()
        query = query.strip()
        if not query:
            return RetrievalResult((), False, self._minimum_score)
        started = time.perf_counter()
        vector = (await self._embedder.embed([query]))[0]
        embedding_ms = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        async with self._uow_factory() as uow:
            results = await uow.knowledge.retrieve(vector, self._top_k, filters)
        retrieval_ms = (time.perf_counter() - started) * 1000
        accepted = tuple(item for item in results if item.score >= self._minimum_score)
        total_ms = (time.perf_counter() - total_started) * 1000
        logger.info(
            "retrieval_completed",
            extra={
                "embedding_latency_ms": round(embedding_ms, 3),
                "retrieval_latency_ms": round(retrieval_ms, 3),
                "retrieved_count": len(results),
                "accepted_count": len(accepted),
                "total_retrieval_latency_ms": round(total_ms, 3),
            },
        )
        return RetrievalResult(accepted, bool(accepted), self._minimum_score)

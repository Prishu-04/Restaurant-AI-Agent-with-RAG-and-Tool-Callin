"""Top-K evidence retrieval with a configurable sufficiency threshold."""

from typing import Any

from app.application.knowledge import RetrievalResult
from app.application.ports.embedding import EmbeddingProvider
from app.application.ports.knowledge import KnowledgeUnitOfWorkFactory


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
        query = query.strip()
        if not query:
            return RetrievalResult((), False, self._minimum_score)
        vector = (await self._embedder.embed([query]))[0]
        async with self._uow_factory() as uow:
            results = await uow.knowledge.retrieve(vector, self._top_k, filters)
        accepted = tuple(item for item in results if item.score >= self._minimum_score)
        return RetrievalResult(accepted, bool(accepted), self._minimum_score)

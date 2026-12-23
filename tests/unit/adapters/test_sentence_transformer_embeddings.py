import numpy as np
import pytest

from app.adapters.outbound.embeddings.sentence_transformer import SentenceTransformerEmbeddings


class FakeModel:
    def __init__(self, vector: list[float] | None = None) -> None:
        self.vector = vector or [0.25] * 384
        self.calls = 0

    def encode(self, texts, **kwargs):
        self.calls += 1
        return np.array([self.vector for _ in texts], dtype=float)


async def test_embedding_adapter_batches_and_validates_exact_dimensions() -> None:
    adapter = SentenceTransformerEmbeddings("fake")
    model = FakeModel()
    adapter._model = model
    result = await adapter.embed(["one", "two"])
    assert len(result) == 2 and all(len(vector) == 384 for vector in result)
    assert model.calls == 1


async def test_embedding_adapter_rejects_non_finite_and_wrong_dimension() -> None:
    for values in ([float("nan")] + [0.0] * 383, [0.0] * 383):
        adapter = SentenceTransformerEmbeddings("fake")
        adapter._model = FakeModel(values)
        with pytest.raises(ValueError):
            await adapter.embed(["bad"])

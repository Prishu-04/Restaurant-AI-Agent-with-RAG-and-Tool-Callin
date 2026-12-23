import json
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import scripts.evaluate_retrieval as evaluation


class FakeRetriever:
    async def execute(self, query):
        if query == "supported":
            return SimpleNamespace(
                evidence=[SimpleNamespace(chunk_id=UUID(int=1), score=0.75)], sufficient=True
            )
        return SimpleNamespace(evidence=[], sufficient=False)


class FakeContainer:
    retrieve_knowledge = FakeRetriever()

    async def close(self):
        return None


async def test_evaluation_computes_recall_and_no_answer_abstention(
    tmp_path: Path, monkeypatch
) -> None:
    dataset = tmp_path / "cases.jsonl"
    dataset.write_text(
        json.dumps({"id": "hit", "query": "supported", "relevant_chunk_ids": [str(UUID(int=1))]})
        + "\n"
        + json.dumps({"id": "abstain", "query": "unknown", "relevant_chunk_ids": []})
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(evaluation, "build_container", lambda _settings: FakeContainer())
    report = await evaluation.evaluate(dataset, 5)
    assert report["recall_at_k"] == 1.0
    assert report["no_answer_abstentions"] == 1
    assert report["cases"][0]["top_score"] == 0.75

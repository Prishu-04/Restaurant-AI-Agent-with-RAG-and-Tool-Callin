"""Compute Recall@K and show measured retrieval scores for curated cases."""

import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from app.bootstrap import build_container
from app.core.config import Settings


async def evaluate(dataset: Path, top_k: int) -> dict:
    settings = Settings(retrieval_top_k=top_k)
    container = build_container(settings)
    try:
        cases = [
            json.loads(line)
            for line in dataset.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        rows = []
        hit_count = relevant_count = no_answer_count = no_answer_abstained = 0
        for case in cases:
            expected = {UUID(item) for item in case["relevant_chunk_ids"]}
            result = await container.retrieve_knowledge.execute(case["query"])
            returned = {item.chunk_id for item in result.evidence[:top_k]}
            hit_count += bool(expected & returned)
            relevant_count += bool(expected)
            if not expected:
                no_answer_count += 1
                no_answer_abstained += not result.sufficient
            rows.append(
                {
                    "id": case["id"],
                    "recall_hit": bool(expected & returned) if expected else None,
                    "top_score": result.evidence[0].score if result.evidence else None,
                    "top_chunk_id": str(result.evidence[0].chunk_id) if result.evidence else None,
                    "sufficient": result.sufficient,
                }
            )
        return {
            "model_name": settings.embedding_model,
            "top_k": top_k,
            "recall_at_k": hit_count / relevant_count if relevant_count else 0.0,
            "relevant_cases": relevant_count,
            "no_answer_cases": no_answer_count,
            "no_answer_abstentions": no_answer_abstained,
            "cases": rows,
        }
    finally:
        await container.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path("data/eval/retrieval_cases.jsonl"))
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = asyncio.run(evaluate(args.dataset, args.k))
    output = json.dumps(result, indent=2, ensure_ascii=False)
    print(output)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

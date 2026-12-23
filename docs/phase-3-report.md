# Phase III — Offline ingestion and online retrieval

## Scope

Phase III implements document ingestion and retrieval evidence only. It does not add LLM conversation orchestration or reservation writes.

## Architecture conformance

- Application ports define `DocumentParser`, `EmbeddingProvider`, and `KnowledgeRepository` boundaries.
- Markdown, TXT, CSV, JSON, PDF, and DOCX parsing and Sentence Transformers live in outbound adapters. The Sentence Transformers model is lazy, shared per application container, batch-capable, and validates 384 finite dimensions.
- Chunking, ingestion coordination, retrieval thresholds, result types, and citation formatting live in the application layer. pgvector cosine-distance expressions and SQLAlchemy persistence stay in the outbound persistence adapter.
- Domain entities do not use vector, parser, or embedding SDK types. Import-linter passed all three contracts.
- Retrieved content is returned as evidence data. The adversarial fixture is retrieved like ordinary content; no LLM or prompt layer consumes it in this phase.
- Search uses exact cosine distance. No HNSW or IVFFlat index was added.

## Measured ingestion

On a new PostgreSQL/pgvector database, migration and two seed runs succeeded. A dry run found 7 documents and 22 chunks with no skipped files or errors. Real ingestion wrote 7 active document versions and 22 active chunks. Re-ingestion reported 7 unchanged documents and 0 new chunks; SQL counts remained 7 active documents and 22 active chunks.

The report includes each input content hash, model name, duration, skipped file list, and parse/embedding/store errors. The measured clean ingestion took about 146.12 seconds on CPU, including model loading. The repeat took about 0.11 seconds because unchanged hashes bypass embedding. See [ingestion baseline](/C:/Restaurant-AI-Agent-with-RAG-and-Tool-Callin/data/eval/ingestion-baseline.json).

## Measured retrieval

Using `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, top-K 5, and minimum score 0.35, the clean-database baseline achieved Recall@5 **1.00 (10/10 relevant cases)**. Scores for relevant cases ranged from **0.533 to 0.808**. The set covers exact menu identifiers, menu price, English policy paraphrases, spelling variation, Hindi and cross-language questions, and malicious retrieved text. The no-answer case returned no evidence and was marked insufficient (**1/1 abstained**).

Per-case scores and returned chunk IDs are in [retrieval baseline](/C:/Restaurant-AI-Agent-with-RAG-and-Tool-Callin/data/eval/retrieval-baseline.json). Citations are formatted only from returned source, section, page, and chunk metadata.

## Verification

- Full suite against PostgreSQL + pgvector: **48 passed**.
- Local suite without a host database: **41 passed, 7 skipped**; those seven are database integration tests and all ran in the container suite.
- Ruff check and format check passed; `lint-imports` passed all 3 contracts; `uv lock --check` passed.
- Alembic upgraded a clean database to head. On the migrated Compose database, `alembic check` reported no schema drift.
- Parser tests cover every supported format, including real PDF text/page extraction, plus unsupported and malformed inputs. Chunk boundary, overlap, and atomic row/bullet cases passed.

One upstream Starlette deprecation warning appeared during pytest. No Phase III acceptance item remains open.

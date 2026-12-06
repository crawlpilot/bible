# LLM Applications

> Retrieval and embedding mechanics for applications built on top of models. This folder covers the data layer that makes RAG and semantic search work.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [embedding-strategies.md](embedding-strategies.md) | Embedding model selection, dimensions, normalization, chunking, fine-tuning embeddings, evaluation | The quality ceiling of retrieval is set here; most RAG failures start with bad embeddings or chunking |
| [vector-retrieval-patterns.md](vector-retrieval-patterns.md) | ANN indexes (HNSW/IVF/PQ), hybrid search, reranking, filtering, multi-vector retrieval, evaluation | How to retrieve the right context at scale, with latency and recall trade-offs |

## Reading Order

1. [Embedding strategies](embedding-strategies.md) — how text becomes vectors
2. [Vector retrieval patterns](vector-retrieval-patterns.md) — how vectors become results
3. [RAG HLD](../ai-architecture/rag-system-hld.md) — how retrieval fits into a full system
4. [Context and memory](../ai-engineering/05-context-and-memory-architecture.md) — how results enter the prompt
5. [Vector DB deep dive](../../technologies/vector-db/README.md) — the storage engine

## How to Use This Section

- For a RAG design, state the embedding model, dimension, chunk size, overlap, index type, and recall target.
- Measure retrieval separately from generation: recall@k, MRR, nDCG, and citation accuracy.
- Always compare against a keyword/BM25 baseline; hybrid search usually beats dense-only.
- Use the evaluation section to build a labelled query set before tuning.

## Gap List

- Worked chunking experiments with numbers
- Embedding fine-tuning with a labelled dataset
- Multimodal retrieval (images, tables, PDFs)
- Retrieval evaluation harness with runnable code
- Cost model for embedding 100M documents

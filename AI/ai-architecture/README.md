# AI Architecture

> End-to-end designs for AI-native systems. This folder holds full HLDs and the architectural patterns that recur across RAG, agents, evaluation, and serving.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [rag-system-hld.md](rag-system-hld.md) | Full RESHADED design for a 10M-document, 1M-DAU RAG system: chunking, embeddings, vector storage, retrieval, citations, ingestion, evaluation | The canonical retrieval design; exercises capacity, consistency, and quality trade-offs |

## Related HLDs Elsewhere

| Design | Location | Focus |
|---|---|---|
| LLM serving | [../../HLD/designs/llm-serving-system-chatgpt.md](../../HLD/designs/llm-serving-system-chatgpt.md) | Batching, KV cache, GPU scheduling, multi-region |
| Agent execution platform | [../../HLD/designs/agent-execution-platform.md](../../HLD/designs/agent-execution-platform.md) | Sandboxed tool use, durable sessions, isolation |
| LLM evaluation platform | [../../HLD/designs/llm-evaluation-platform.md](../../HLD/designs/llm-evaluation-platform.md) | Batch evals, grader trust, release gates, monitoring |
| ML platform | [../ml-systems/ml-platform-architecture.md](../ml-systems/ml-platform-architecture.md) | Feature store, training, registry, serving |

## Reading Order

1. [AI engineering stack](../ai-engineering/01-ai-engineering-stack.md) — the layer model
2. [RAG HLD](rag-system-hld.md) — retrieval at scale
3. [Vector retrieval patterns](../llm-applications/vector-retrieval-patterns.md) — retrieval mechanics
4. [Context and memory](../ai-engineering/05-context-and-memory-architecture.md) — what enters the window
5. [Eval-driven development](../ai-engineering/02-eval-driven-development.md) — how to prove the design works

## How to Use This Section

- Reproduce the RAG HLD diagram and capacity math from memory before reading the deep dives.
- For each design, write down the consistency choice, the failure modes, and the cost per query.
- Pair every design with an eval plan: what would you measure to know it works?
- Use the HLDs as templates for your own AI system design interviews.

## Gap List

- **AI-native architecture patterns**: human-in-the-loop workflows, event-driven AI, AI as a control plane
- **Safety classifier serving** in the streaming path
- **GPU fleet scheduling** across multiple models and tenants
- **Training data pipeline** with contamination controls
- **Case study**: a production RAG failure and the fix

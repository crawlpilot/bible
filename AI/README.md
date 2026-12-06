# AI & ML Systems

AI system design is now a first-class principal engineer interview track at every major company. This section covers two related but distinct bodies of knowledge:

- **AI engineering** — building reliable products on top of models you usually do not control: evals, observability, guardrails, context, routing, cost, gateways, and AI-assisted software engineering.
- **ML/LLM engineering** — the model layer itself: transformers, fine-tuning, pre-training, inference, serving, and the ML platform that trains and operates models.

The first is where most product teams live. The second is where infrastructure and research-adjacent roles live. A principal engineer should be able to move between them.

---

## Section Map

| Folder | Contents | Depth |
|---|---|---|
| **[ai-engineering](ai-engineering/README.md)** | **New discipline layer**: AI engineering stack, eval-driven development (with a runnable eval harness), observability, guardrails/security, context & memory, model routing & economics, structured outputs, gateway, AI-assisted SDLC | ★★★★★ |
| [agent-workflows](agent-workflows/README.md) | Agent design patterns, agentic loops, token management, determinism, practical web agent, MCP permissions, agent memory | ★★★★★ |
| [prompt-engineering](prompt-engineering/README.md) | Core prompting, Claude best practices, advanced agentic patterns, production prompting, context engineering | ★★★★★ |
| [llm-engineering](llm-engineering/README.md) | Transformer internals, fine-tuning (LoRA/QLoRA), pre-training, inference (vLLM), production deployment | ★★★★☆ |
| [llm-applications](llm-applications/README.md) | Embedding strategies, vector retrieval patterns | ★★★★☆ |
| [ai-architecture](ai-architecture/README.md) | Production RAG HLD, AI-native architecture patterns | ★★★☆☆ |
| [ml-systems](ml-systems/README.md) | ML platform architecture, ML observability, Ollama/local models and fine-tuning | ★★★★☆ |
| [anthropic-track](anthropic-track/README.md) | Anthropic-specific interview map and RSP/mission preparation | ★★★☆☆ |
| [resources](resources/README.md) | Curated papers, courses, frameworks, benchmarks, blogs | ★★★★☆ |
| [skills](skills/README.md) | Distilled engineering heuristics | ★★★☆☆ |

Depth: ★★★★★ deep and defensible · ★★★☆☆ usable with gaps · ★★☆☆☆ index/stub.

---

## Reading Paths

### Applied AI Engineer (product teams)

Build features on top of models.

1. [AI engineering stack](ai-engineering/01-ai-engineering-stack.md)
2. [Eval-driven development](ai-engineering/02-eval-driven-development.md) + the [runnable eval harness](ai-engineering/labs/eval-harness/README.md)
3. [LLM observability](ai-engineering/03-llm-observability-and-tracing.md)
4. [Guardrails and security](ai-engineering/04-guardrails-and-ai-security.md)
5. [Context and memory](ai-engineering/05-context-and-memory-architecture.md)
6. [Structured outputs and tools](ai-engineering/07-structured-outputs-and-tool-contracts.md)
7. [RAG HLD](ai-architecture/rag-system-hld.md)
8. [Prompt engineering](prompt-engineering/README.md), [agent workflows](agent-workflows/README.md), and the [MCP](agent-workflows/06-mcp-tool-ecosystem.md) / [memory](agent-workflows/07-agent-memory-architecture.md) deep dives

### AI Infrastructure Engineer

Build the platform other teams use.

1. [AI engineering stack](ai-engineering/01-ai-engineering-stack.md)
2. [Model selection and economics](ai-engineering/06-model-selection-routing-and-economics.md)
3. [AI gateway](ai-engineering/08-ai-gateway-and-platform.md)
4. [LLM serving HLD](../HLD/designs/llm-serving-system-chatgpt.md)
5. [Agent execution platform HLD](../HLD/designs/agent-execution-platform.md)
6. [Eval platform HLD](../HLD/designs/llm-evaluation-platform.md)
7. [Inference patterns](llm-engineering/04-inference-patterns.md) and [deployment](llm-engineering/05-deployment-and-production.md)
8. [ML platform](ml-systems/ml-platform-architecture.md)

### LLM / Model Engineer

Work close to the model.

1. [Transformer architecture](llm-engineering/01-transformer-architecture.md)
2. [Fine-tuning](llm-engineering/02-fine-tuning-base-models.md)
3. [Pre-training](llm-engineering/03-pretraining-and-llm-from-scratch.md)
4. [Inference patterns](llm-engineering/04-inference-patterns.md)
5. [Production deployment](llm-engineering/05-deployment-and-production.md)
6. [Vector retrieval](llm-applications/vector-retrieval-patterns.md) and [embeddings](llm-applications/embedding-strategies.md)
7. [Eval-driven development](ai-engineering/02-eval-driven-development.md) — model work is measured by evals too

### 48-Hour AI Interview Sprint

1. [AI engineering stack](ai-engineering/01-ai-engineering-stack.md)
2. [Evals](ai-engineering/02-eval-driven-development.md) + [observability](ai-engineering/03-llm-observability-and-tracing.md)
3. [Guardrails](ai-engineering/04-guardrails-and-ai-security.md)
4. One HLD: [RAG](ai-architecture/rag-system-hld.md) or [serving](../HLD/designs/llm-serving-system-chatgpt.md)
5. [Anthropic track](anthropic-track/README.md) if relevant

---

## The AI Interview Question Map

| Question | Where to prepare |
|---|---|
| "Design a RAG system for 10M documents" | [RAG HLD](ai-architecture/rag-system-hld.md), [vector retrieval](llm-applications/vector-retrieval-patterns.md), [context](ai-engineering/05-context-and-memory-architecture.md) |
| "Design an LLM serving platform" | [LLM serving HLD](../HLD/designs/llm-serving-system-chatgpt.md), [inference](llm-engineering/04-inference-patterns.md) |
| "How do you evaluate an LLM feature?" | [Eval-driven development](ai-engineering/02-eval-driven-development.md), [eval platform HLD](../HLD/designs/llm-evaluation-platform.md) |
| "How do you make an agent reliable?" | [Agent workflows](agent-workflows/README.md), [guardrails](ai-engineering/04-guardrails-and-ai-security.md) |
| "How do you secure MCP tools?" | [MCP tool ecosystem](agent-workflows/06-mcp-tool-ecosystem.md), [guardrails](ai-engineering/04-guardrails-and-ai-security.md) |
| "How do you give an agent memory?" | [Agent memory architecture](agent-workflows/07-agent-memory-architecture.md), [context and memory](ai-engineering/05-context-and-memory-architecture.md) |
| "How do you cut inference cost?" | [Model routing and economics](ai-engineering/06-model-selection-routing-and-economics.md) |
| "How do you secure an agent against prompt injection?" | [Guardrails and security](ai-engineering/04-guardrails-and-ai-security.md) |
| "How do you build an AI gateway?" | [Gateway](ai-engineering/08-ai-gateway-and-platform.md) |
| "How do you fine-tune a model?" | [Fine-tuning](llm-engineering/02-fine-tuning-base-models.md) |
| "How do you serve a model at 100K QPS?" | [Serving HLD](../HLD/designs/llm-serving-system-chatgpt.md), [ML platform](ml-systems/ml-platform-architecture.md) |
| "How do you roll out coding agents?" | [AI-assisted software engineering](ai-engineering/09-ai-assisted-software-engineering.md) |

---

## Core HLDs

| Design | Focus | Scale |
|---|---|---|
| [RAG system](ai-architecture/rag-system-hld.md) | Retrieval, chunking, citations, ingestion | 10M documents, 1M DAU |
| [LLM serving](../HLD/designs/llm-serving-system-chatgpt.md) | Batching, KV cache, GPU scheduling, multi-region | Production chat scale |
| [Agent execution platform](../HLD/designs/agent-execution-platform.md) | Sandboxed tool use, durable sessions, isolation | 5M sessions/day |
| [LLM evaluation platform](../HLD/designs/llm-evaluation-platform.md) | Batch evals, grader trust, release gates, monitoring | 20M samples/week |
| [ML platform](ml-systems/ml-platform-architecture.md) | Feature store, training, registry, serving | 50K QPS |

---

## The Five Things to Get Right

1. **Measure before optimizing.** A golden set and a trace beat a clever prompt.
2. **Constrain the output.** Schemas, tools, and validation turn a probabilistic model into a typed component.
3. **Budget context, tokens, and cost.** Every request has a finite budget; design inside it.
4. **Contain the blast radius.** Least-privilege tools, approval gates, sandboxing, and a kill switch.
5. **Plan for model replacement.** Pin versions, keep adapters thin, and re-run evals on every change.

---

## Gap List

Tracked in [IMPROVEMENT_PLAN.md](../IMPROVEMENT_PLAN.md):

- GPU fleet scheduling HLD (multi-model, multi-tenant, preemption)
- Safety classifier serving in the streaming path
- Training data pipeline with contamination controls
- AI-native architecture patterns (human-in-the-loop, event-driven AI)
- Production case studies (AI incident post-mortems)

---

## Related

- [HLD](../HLD/README.md) — system design frameworks and classic designs
- [technologies/vector-db](../technologies/vector-db/README.md) — vector database internals
- [Architecture/distributed-systems](../Architecture/distributed-systems/README.md) — the distributed systems foundation
- [Development/best-practices](../Development/best-practices/README.md) — engineering standards
- [Security](../Security/README.md) — identity, authorization, threat modeling
- [Leadership](../Leadership/README.md) — technical vision and influence for AI programs

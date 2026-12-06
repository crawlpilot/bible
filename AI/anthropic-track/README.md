# Anthropic Interview Track

> A focused overlay for Anthropic's loop. The FAANG fundamentals (HLD, LLD, behavioral) still apply; this track adds the parts Anthropic weighs differently: practical coding, AI infrastructure design, safety judgment, and mission alignment.

Facts about the process below are **publicly reported and should be verified with your recruiter**. Your views and stories are yours to fill in.

---

## Round Map

| Round (publicly reported) | What it assesses | Prepare with | Status |
|---|---|---|---|
| Recruiter + hiring manager | Motivation, scope, collaboration, mission fit | [why-anthropic.md](why-anthropic.md) | Facts sourced; add your views |
| Coding: practical, multi-level | Clean decomposition, testing, extending a working component | [DSA/practical-coding](../../DSA/practical-coding/README.md): 6 drills with tested solutions | Ready to drill |
| System design: AI infrastructure | Serving, agents, evals, RAG, safety in the request path | [LLM serving](../../HLD/designs/llm-serving-system-chatgpt.md), [agent platform](../../HLD/designs/agent-execution-platform.md), [eval platform](../../HLD/designs/llm-evaluation-platform.md), [RAG](../../AI/ai-architecture/rag-system-hld.md) | Strong |
| System design: classic distributed | Storage, queues, consistency, failure handling | [HLD designs](../../HLD/designs/), [distributed systems](../../Architecture/distributed-systems/README.md) | Content deep; classic prompt set thin |
| Project deep dive | Ownership, trade-offs, impact, what you would do differently | [my stories](../../Leadership/my-stories/README.md) | 2 stories drafted; add more |
| Behavioral / values | Judgment, candor, safety, collaboration, ambiguity | [SSTAR examples](../../Leadership/sstar-examples/README.md), [principal skills](../../Leadership/principal-engineer-skills/README.md) | 6 stories need input |

---

## What Anthropic Weighs Differently

| Theme | What strong looks like | Where to prepare |
|---|---|---|
| **Safety as engineering** | You can discuss concrete safeguards, evals, and failure containment, not slogans | [Guardrails and AI security](../ai-engineering/04-guardrails-and-ai-security.md) |
| **Responsible scaling** | You understand capability thresholds, staged deployment, and the tension between speed and safety | [why-anthropic.md](why-anthropic.md), [eval platform](../../HLD/designs/llm-evaluation-platform.md) |
| **Practical coding** | You build a working component, test it, then extend it under changing requirements | [practical coding](../../DSA/practical-coding/README.md) |
| **AI infra depth** | You can design serving, sandboxing, evals, and retrieval with real numbers | [AI engineering](../ai-engineering/README.md), the four AI HLDs |
| **Candor and calibration** | You say "I don't know" and reason from first principles instead of bluffing | [principal engineer scope](../../Leadership/principal-engineer-skills/05-principal-engineer-scope.md) |
| **Mission alignment** | Your answers connect to beneficial, safe AI without sounding rehearsed | [why-anthropic.md](why-anthropic.md) |

---

## Two-Week Prep Plan

| Day | Focus | Deliverable |
|---|---|---|
| 1 | [AI engineering stack](../ai-engineering/01-ai-engineering-stack.md) + [evals](../ai-engineering/02-eval-driven-development.md) | One-page eval plan for an AI feature |
| 2 | [Observability](../ai-engineering/03-llm-observability-and-tracing.md) + [guardrails](../ai-engineering/04-guardrails-and-ai-security.md) | Threat model for an agent with tools |
| 3 | [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) | Reproduce capacity math from memory |
| 4 | [Agent platform HLD](../../HLD/designs/agent-execution-platform.md) | Whiteboard isolation + durability |
| 5 | [Eval platform HLD](../../HLD/designs/llm-evaluation-platform.md) | Explain grader trust and release gates |
| 6 | [RAG HLD](../../AI/ai-architecture/rag-system-hld.md) + [context](../ai-engineering/05-context-and-memory-architecture.md) | Design RAG for a new domain |
| 7 | Rest + [why-anthropic](why-anthropic.md) | Draft your mission narrative |
| 8 | Practical coding drill 1–2 | Timed, level 4 |
| 9 | Practical coding drill 3–4 | Timed, level 4 |
| 10 | Practical coding drill 5–6 | Timed, level 4 |
| 11 | Project deep dive + 3 SSTAR stories | Quantified, rehearsed out loud |
| 12 | Full mock: coding + AI design | Gap list |
| 13 | Classic distributed design mock | Gap list |
| 14 | Behavioral mock + mission narrative | Final calibration |

---

## The Four HLDs to Know Cold

1. [LLM serving](../../HLD/designs/llm-serving-system-chatgpt.md) — batching, KV cache, GPU scheduling, multi-region, cost.
2. [Agent execution platform](../../HLD/designs/agent-execution-platform.md) — sandbox isolation, durable sessions, tool permissions, cost per session.
3. [LLM evaluation platform](../../HLD/designs/llm-evaluation-platform.md) — batch inference, grader calibration, release gates, production monitoring.
4. [RAG system](../../AI/ai-architecture/rag-system-hld.md) — chunking, embeddings, ANN, citations, ingestion, evaluation.

For each: the key insight, the capacity math, two failure modes, and the consistency choice.

---

## Background Reading Already in the Repo

- [LLM engineering](../llm-engineering/) — transformers, fine-tuning, inference, deployment
- [Agent workflows](../agent-workflows/) — agent loops, token management, reliability
- [Prompt engineering](../prompt-engineering/) — Claude-specific best practices
- [AI engineering](../ai-engineering/) — the discipline layer
- [Anthropic's public research](https://www.anthropic.com/research) — verify current publications before citing

---

## Gap List

- Classic distributed design set for the non-AI design round
- More project deep-dive stories with metrics
- A safety-specific mock: "walk me through a harmful-capability eval"
- A written mission narrative that is specific and honest
- Rehearsed answers for "why Anthropic vs OpenAI/Google"

---

## Honest Note

This track is only as good as your own stories. The repo can give you frameworks, numbers, and practice prompts; it cannot give you your experience. Fill the gaps with real work, and be explicit about what you have not done.

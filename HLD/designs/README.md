# System Design Index

> Every full design in one place. Read the requirements, estimate the numbers yourself, then compare. Each design is calibrated to principal/staff scope.

## Core Designs

| Design | Format | Scale | Hard problem |
|---|---|---|---|
| [Movie booking platform](booking-system/README.md) | Multi-file (00–11) | 75M MAU, 50K concurrent | Zero double-booking under contention |
| [Digital bank KYC](digital-bank-kyc/README.md) | Multi-file (01–06) | Regulated onboarding | Workflow orchestration, compliance, fraud, DR |
| [Collaborative document editing](collaborative-document-editing.md) | Single file | Real-time multi-user | Conflict resolution, presence, persistence |
| [IAM service](iam-service.md) | Single file | Central authorization | Policy consistency, revocation, token lifecycle |
| [Ad click aggregator](ad-click-aggregator.md) | Single file | High-volume events | Exactly-once aggregation, attribution windows |
| [SLO design guide](slo-design-guide.md) | Guide | Reliability targets | SLI/SLO selection, error budgets, burn-rate alerts |

## AI Infrastructure Designs

| Design | Format | Scale | Hard problem |
|---|---|---|---|
| [LLM serving system](llm-serving-system-chatgpt.md) | Single file | Production chat | Continuous batching, KV cache, GPU scheduling, cost |
| [Agent execution platform](agent-execution-platform.md) | Single file | 5M sessions/day | Sandbox isolation, durable sessions, tool permissions |
| [LLM evaluation platform](llm-evaluation-platform.md) | Single file | 20M evals/week | Grader trust, release gates, contamination |
| [RAG system](../../AI/ai-architecture/rag-system-hld.md) | Single file | 10M docs, 1M DAU | Retrieval quality, citations, ingestion |

## Reading Order

1. [SLO design guide](slo-design-guide.md) — set the reliability vocabulary first.
2. [Movie booking platform](booking-system/README.md) — contention and invariants.
3. [Ad click aggregator](ad-click-aggregator.md) — streaming and exactly-once.
4. [IAM service](iam-service.md) — authorization and consistency.
5. [Collaborative document editing](collaborative-document-editing.md) — CRDTs and real-time.
6. [Digital bank KYC](digital-bank-kyc/README.md) — workflow, compliance, DR.
7. AI designs as needed for the role.

## How to Use This Section

- Timebox: 45 minutes to produce requirements, estimates, diagram, and two deep dives.
- Reproduce the invariant proof from memory: no double-booking, no lost event, no unauthorized access.
- For each design, write the consistency choice per operation and the degraded mode.
- Follow with three follow-up questions from the design and answer them aloud.

## Gap List

Priority additions: URL shortener, news feed, chat/messaging, ride matching, notification platform, video streaming, rate limiter HLD. See [IMPROVEMENT_PLAN.md](../../IMPROVEMENT_PLAN.md).

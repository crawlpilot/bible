# System Design Index

> Every full design in one place. Read the requirements, estimate the numbers yourself, then compare. Each design is calibrated to principal/staff scope.

> **Reference implementations:** [URL shortener](url-shortener.md), [News feed](news-feed.md), [Chat / messaging](chat-system.md), [Ride matching](ride-matching.md), [Rate limiter](rate-limiter.md), [Video streaming](video-streaming.md), [Notification platform](notification-platform.md), and [Ad click aggregator](ad-click-aggregator.md) use the three-speed learning format — 60-second summary, visual walkthrough, checkpoints, whiteboard drill, and flashcards. Use them as the model for new designs. See [AGENTS.md](../../AGENTS.md).

## Core Designs

| Design | Format | Scale | Hard problem |
|---|---|---|---|
| [Movie booking platform](booking-system/README.md) | Multi-file (00–11) | 75M MAU, 50K concurrent | Zero double-booking under contention |
| [URL shortener](url-shortener.md) | Single file, learning format | 100M links/day, 10B redirects/day | Collision-free code allocation, 500K rps, hot keys |
| [News feed](news-feed.md) | Single file, learning format | 300M DAU, 3B feed requests/day | Hybrid fanout, ranking latency, stable pagination |
| [Chat / messaging](chat-system.md) | Single file, learning format | 100M DAU, 20B messages/day | Per-conversation ordering, multi-device sync, presence |
| [Ride matching](ride-matching.md) | Single file, learning format | 20M rides/day, 1M drivers | Geospatial index, one-active-ride invariant |
| [Notification platform](notification-platform.md) | Single file, learning format | 1B notifications/day | Preference precedence, dedup, provider failover, priority isolation |
| [Video streaming](video-streaming.md) | Single file, learning format | 10M hours/day, 1.2M concurrent | Transcode pipeline, CDN/ABR, DRM, egress cost |
| [Rate limiter](rate-limiter.md) | Single file, learning format | 1M decisions/s | Local/global accuracy, fail-open policy, hot keys |
| [Digital bank KYC](digital-bank-kyc/README.md) | Multi-file (01–06) | Regulated onboarding | Workflow orchestration, compliance, fraud, DR |
| [Collaborative document editing](collaborative-document-editing.md) | Single file | Real-time multi-user | Conflict resolution, presence, persistence |
| [IAM service](iam-service.md) | Single file | Central authorization | Policy consistency, revocation, token lifecycle |
| [Ad click aggregator](ad-click-aggregator.md) | Single file, learning format | High-volume events | Exactly-once aggregation, tiered rollups, hot partitions |
| [Promotions management](promo-management.md) | Single file, learning format | 400M evaluations/day, $100M/day | Budget exactness, stacking determinism, lifecycle |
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
2. [URL shortener](url-shortener.md) — cache hierarchy, hot-key isolation, and the three-speed learning format.
3. [Movie booking platform](booking-system/README.md) — contention and invariants.
4. [News feed](news-feed.md) — fanout, ranking, pagination, and the three-speed learning format.
5. [Chat / messaging](chat-system.md) — ordering, delivery, multi-device sync, and the three-speed learning format.
6. [Ride matching](ride-matching.md) — geospatial state, assignment consistency, and the interactive learning format.
7. [Ad click aggregator](ad-click-aggregator.md) — streaming, exactly-once, and the three-speed learning format.
8. [Notification platform](notification-platform.md) - policy precedence, dedup, provider failover, and the interactive learning format.
9. [IAM service](iam-service.md) — authorization and consistency.
10. [Rate limiter](rate-limiter.md) — distributed counters, failure semantics, and the interactive learning format.
11. [Video streaming](video-streaming.md) — media pipeline and CDN economics.
12. [Promotions management](promo-management.md) — money as a domain: lifecycle, budget exactness, stacking.
13. [Collaborative document editing](collaborative-document-editing.md) — CRDTs and real-time.
14. [Digital bank KYC](digital-bank-kyc/README.md) — workflow, compliance, DR.
15. AI designs as needed for the role.

## How to Use This Section

- Timebox: 45 minutes to produce requirements, estimates, diagram, and two deep dives.
- Reproduce the invariant proof from memory: no double-booking, no lost event, no unauthorized access, no double-assigned driver.
- For each design, write the consistency choice per operation and the degraded mode.
- Follow with three follow-up questions from the design and answer them aloud.

## Gap List

The Phase 1 priority set (URL shortener, news feed, chat, ride matching, notification, video streaming, rate limiter) is complete. Next highest-value additions:

| Priority | Design | Why |
|---|---|---|
| P1 | Search / typeahead | Trie + inverted index + ranking; extremely common prompt |
| P1 | Payment ledger | Double-entry accounting, idempotency, exactly-once money movement |
| P1 | Web crawler | Politeness, dedup, frontier scheduling, refresh policy |
| P2 | Distributed cache | Consistent hashing, eviction, stampede, coherence |
| P2 | File sync (Dropbox) | Chunking, delta sync, conflict resolution |
| P2 | Metrics / monitoring platform | Time-series ingestion, downsampling, alerting |

See [IMPROVEMENT_PLAN.md](../../IMPROVEMENT_PLAN.md) for the maintained backlog and acceptance criteria.

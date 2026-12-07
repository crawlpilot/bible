# High-Level Design (HLD)

> System design at principal-engineer scale. Every design should follow **RESHADED** — Requirements, Estimation, Storage, High-level design, APIs, Detail deep dive, Evaluate, Distinctive features — and be defensible with numbers, trade-offs, and failure modes.

This section is a practice surface, not a catalog. Pick a design, close the file, and reproduce the capacity math and the three hardest decisions from memory.

> **Start with the model pages:** [URL shortener](designs/url-shortener.md), [News feed](designs/news-feed.md), [Chat / messaging](designs/chat-system.md), [Ride matching](designs/ride-matching.md), [Rate limiter](designs/rate-limiter.md), [Video streaming](designs/video-streaming.md), [Notification platform](designs/notification-platform.md), and [Ad click aggregator](designs/ad-click-aggregator.md) demonstrate the three-speed learning format — 60 seconds, 10 minutes, 45 minutes. New designs should follow [AGENTS.md](../AGENTS.md).

---

## Full Designs

| Design | Scale / focus | What it exercises |
|---|---|---|
| [Movie booking platform](designs/booking-system/README.md) | 75M MAU, 50K concurrent, zero double-booking | Seat locking, Redis + DB atomicity, Saga, caching, search |
| [URL shortener](designs/url-shortener.md) | 100M links/day, 10B redirects/day | Code allocation, 301 vs 302, cache hierarchy, hot keys, abuse; **learning-format reference** |
| [News feed](designs/news-feed.md) | 300M DAU, 3B requests/day | Hybrid fanout, two-stage ranking, deletion, cursor stability; **learning-format reference** |
| [Chat / messaging](designs/chat-system.md) | 100M DAU, 20B messages/day | Per-conversation ordering, delivery, multi-device sync, presence; **learning-format reference** |
| [Ride matching](designs/ride-matching.md) | 20M rides/day, 1M drivers | H3 geo index, assignment invariant, ETA scoring, surge; **learning-format reference** |
| [Notification platform](designs/notification-platform.md) | 1B notifications/day | Policy precedence, dedup, priority isolation, provider failover; **learning-format reference** |
| [Video streaming](designs/video-streaming.md) | 10M hours/day, 1.2M concurrent | Transcode pipeline, CDN/ABR, DRM, storage tiering, cost; **learning-format reference** |
| [Rate limiter](designs/rate-limiter.md) | 1M decisions/s | Token bucket, local/global hybrid, overshoot, failure policy; **learning-format reference** |
| [Digital bank KYC](designs/digital-bank-kyc/README.md) | Regulated onboarding, multi-step workflow | Workflow engine, compliance, fraud, DR |
| [Collaborative document editing](designs/collaborative-document-editing.md) | Real-time multi-user editing | CRDTs, presence, conflict resolution, persistence |
| [IAM service](designs/iam-service.md) | Central authorization at scale | Policy model, token lifecycle, consistency, revocation |
| [Ad click aggregator](designs/ad-click-aggregator.md) | High-volume event ingestion | Streaming aggregation, exactly-once, tiered queries; **reference implementation of the learning format** |
| [Promotions management](designs/promo-management.md) | 400M evaluations/day, $100M/day | Lifecycle, budget exactness, stacking determinism, reconciliation; **learning-format reference** |
| [SLO design guide](designs/slo-design-guide.md) | Reliability targets | SLI/SLO/error budgets, burn-rate alerting |

## AI Infrastructure Designs

| Design | Scale / focus | What it exercises |
|---|---|---|
| [LLM serving system](designs/llm-serving-system-chatgpt.md) | Production chat inference | Continuous batching, KV cache, GPU scheduling, multi-region, cost |
| [Agent execution platform](designs/agent-execution-platform.md) | 5M sessions/day, 200K concurrent | Sandbox isolation, durable sessions, tool permissions, cost per session |
| [LLM evaluation platform](designs/llm-evaluation-platform.md) | 20M sampled evals/week, 1B responses/day monitoring | Batch inference, grader calibration, release gates, contamination |
| [RAG system](../AI/ai-architecture/rag-system-hld.md) | 10M documents, 1M DAU | Chunking, embeddings, ANN, citations, ingestion, evaluation |

## Case Studies

| Case study | Lesson |
|---|---|
| [Discord message storage](case-studies/discord-message-storage.md) | Migrating trillions of messages; hot/cold storage and access patterns |
| [Meta scaling Memcached](case-studies/meta-scaling-memcached.md) | Cache consistency, leases, and thundering herds at massive scale |
| [Netflix chaos engineering](case-studies/netflix-chaos-engineering.md) | Designing for failure; game days and blast-radius control |
| [Stripe idempotency](case-studies/stripe-idempotency.md) | Exactly-once side effects with idempotency keys |
| [Twitter timeline fanout](case-studies/twitter-timeline-fanout.md) | Fanout-on-write vs fanout-on-read; celebrity problem |
| [Uber geospatial H3](case-studies/uber-geospatial-h3.md) | Geospatial indexing, dispatching, and supply/demand matching |

## Trade-Offs

| Analysis | Decision it helps make |
|---|---|
| [SQL vs NoSQL](trade-offs/sql-vs-nosql.md) | Data store selection under consistency, scale, and query needs |
| [Strong vs eventual consistency](trade-offs/strong-vs-eventual-consistency.md) | What the user sees during a partition |
| [Monolith vs microservices](trade-offs/monolith-vs-microservices.md) | Decomposition timing and organizational cost |
| [Sync vs async communication](trade-offs/sync-vs-async-communication.md) | Latency, coupling, and failure propagation |
| [Push vs pull](trade-offs/push-vs-pull-models.md) | Feeds, notifications, and delivery semantics |
| [Batch vs streaming](trade-offs/batch-vs-streaming.md) | Freshness, cost, and operational complexity |

## Cloud Architecture Patterns

| Pattern | Use when |
|---|---|
| [Cell-based architecture](cloud-architecture/cell-based-architecture.md) | Blast-radius isolation for large multi-tenant systems |
| [Event-driven architecture](cloud-architecture/event-driven-architecture.md) | Decoupled, asynchronous workflows |
| [Multi-region active-active](cloud-architecture/multi-region-active-active.md) | Global latency and regional failover |
| [Serverless architecture](cloud-architecture/serverless-architecture.md) | Spiky, event-driven workloads with low ops overhead |
| [Zero-downtime deployments](cloud-architecture/zero-downtime-deployments.md) | Safe continuous delivery |

## Resources

- [HLD engineering resources](resources/hld-engineering-resources.md) — papers, company engineering blogs, books, practice platforms.

---

## How to Use This Section

1. **Read the requirements, then stop.** Estimate QPS, storage, and bandwidth before reading the design's numbers.
2. **Draw the diagram from memory.** Compare against the design; note what you missed.
3. **Defend the hard invariant.** Every design has one: no double-booking, no lost message, no unauthorized access. Be able to prove it.
4. **List three failure modes** and the degraded behaviour for each.
5. **State the trade-off** you would reverse if the requirements changed.

## Naming Convention

```
designs/<system>.md                 # single-file design
designs/<system>/README.md          # multi-file design, numbered chapters
case-studies/<company>-<system>.md  # real-world breakdown
trade-offs/<option-a>-vs-<option-b>.md
```

## Gap List

The Phase 1 classic set is complete. Highest-value additions now:

- Search / typeahead (trie, inverted index, ranking, sharding)
- Payment ledger (double-entry, idempotency, exactly-once money movement)
- Web crawler (politeness, dedup, frontier scheduling, refresh)
- Distributed cache (consistent hashing, eviction, stampede, coherence)
- File sync (chunking, delta sync, conflict resolution)
- Metrics / monitoring platform (time-series ingestion, downsampling, alerting)
- More post-mortem-style case studies with the actual failure timeline

## Template

Use `/hld [system name]` with Claude to generate a full design following RESHADED. The quality bar and template are in [CONTRIBUTING.md](../CONTRIBUTING.md).

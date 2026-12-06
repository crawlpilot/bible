# HLD Trade-offs

> Six decision documents for the choices that dominate high-level design interviews. Each file steelmans both options, compares them on the same dimensions, gives a default recommendation, and states when to reverse it.

## Documents

| File | Decision it helps make | What it covers | Why it matters |
|---|---|---|---|
| [strong-vs-eventual-consistency.md](strong-vs-eventual-consistency.md) | Which consistency model each operation needs | The consistency spectrum, coordination and latency costs, partition behavior, and examples such as inventory and payments. | The foundational choice that constrains every other design decision. |
| [sql-vs-nosql.md](sql-vs-nosql.md) | Which data store family fits the access pattern | Relational versus key-value, document, wide-column, graph, and search stores; transactions, scaling, latency, and cost. | "What database would you use" is asked in nearly every design loop. |
| [sync-vs-async-communication.md](sync-vs-async-communication.md) | How two services should communicate | Request-response versus queues and event streams; coupling, latency, backpressure, ordering, and error handling. | Determines availability and failure propagation across service boundaries. |
| [monolith-vs-microservices.md](monolith-vs-microservices.md) | Where to draw deployment boundaries | Operational simplicity, independent deployability, data ownership, distributed monolith failure, and team topology. | Prevents the default assumption that microservices are always the mature answer. |
| [batch-vs-streaming.md](batch-vs-streaming.md) | How to process analytical data | Batch, stream, Lambda, and Kappa architectures; latency, completeness, state, late data, and cost. | The core decision behind analytics, fraud detection, and recommendation pipelines. |
| [push-vs-pull-models.md](push-vs-pull-models.md) | How to deliver updates to clients | WebSockets and SSE versus polling; fan-out, connection cost, offline behavior, and consistency. | The central decision in feeds, notifications, and live dashboards. |

## Reading Order

1. [strong-vs-eventual-consistency.md](strong-vs-eventual-consistency.md) — start with the guarantee every later choice depends on.
2. [sql-vs-nosql.md](sql-vs-nosql.md) — choose the storage model that can provide that guarantee.
3. [sync-vs-async-communication.md](sync-vs-async-communication.md) — decide how services exchange work.
4. [monolith-vs-microservices.md](monolith-vs-microservices.md) — decide where the service boundaries should be at all.
5. [batch-vs-streaming.md](batch-vs-streaming.md) — decide how data is processed behind those boundaries.
6. [push-vs-pull-models.md](push-vs-pull-models.md) — decide how results reach clients.

## How to Use This Section

- Read the context and steelman sections before the recommendation; the interview tests whether you can argue both sides.
- For a design in progress, write the decision, the two strongest counterarguments, and the metric that would reverse it.
- Attach a number to each side: p99 latency, throughput ceiling, cost per request, or operational headcount.
- Rehearse the reversal condition; "we would move to streaming if freshness moved from hours to seconds" is stronger than a preference.
- Produce a one-page decision record per choice, then reuse it as the trade-off section of the full design.

## Gap List

- No file on REST versus gRPC versus GraphQL, which is the protocol-level companion to the sync/async decision.
- No cache-strategy trade-off covering cache-aside, write-through, write-behind, and refresh-ahead.
- No serverless versus containers or managed versus self-hosted decision, which dominates cloud architecture rounds.
- No cost-model comparison across the options; the files discuss cost qualitatively rather than with a worked monthly estimate.

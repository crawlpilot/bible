# Body of Work

> First-person architecture case studies that connect system design to delivered outcomes. Use them as structural templates for interview narratives and as worked examples of design decisions, migration sequencing, and operational trade-offs.

## Documents

| File | What it covers | How to use it in interviews |
|---|---|---|
| [cloudwatch-to-opentelemetry-migration.md](cloudwatch-to-opentelemetry-migration.md) | Moving 40-plus services across six teams from direct CloudWatch SDKs to an OpenTelemetry Collector pipeline; vendor decoupling, cardinality control, multi-backend fanout, migration phasing, cost results, and interview angles. | A ready structure for an observability migration story and for designing a telemetry pipeline in a system design round. |
| [thanos-global-metrics-platform.md](thanos-global-metrics-platform.md) | A global Prometheus query platform on Thanos: vision, capacity estimation, sidecar/querier/store-gateway/compactor architecture, object-storage retention, phased rollout, failure modes, and what to do differently. | The best example here of principal-level vision plus platform architecture; also a deep read-path scaling case for metrics systems. |
| [maker-checker-temporal-workflow.md](maker-checker-temporal-workflow.md) | A maker-checker product-mapping workflow on Temporal: durable state machine, signals and queries, multi-day timers, activity retries, idempotency, audit history, determinism constraints, and operations. | A concrete alternative to database state machines and sagas for long-running human-in-the-loop processes, useful in both LLD and HLD rounds. |

## Reading Order

1. [cloudwatch-to-opentelemetry-migration.md](cloudwatch-to-opentelemetry-migration.md) — the clearest before-and-after narrative and the easiest to adapt into an SSTAR story.
2. [thanos-global-metrics-platform.md](thanos-global-metrics-platform.md) — extends the same observability domain into a multi-year platform vision and architecture.
3. [maker-checker-temporal-workflow.md](maker-checker-temporal-workflow.md) — shifts from infrastructure to application workflow design and durable execution.

## How to Use This Section

- Map each document to an SSTAR outline: situation and scale, the decision, the alternatives, the rollout, the measured result, and what you would change.
- Extract the numbers into a personal fact sheet, then replace any placeholder or illustrative figure with a value you can defend from your own records.
- Rehearse the design version separately: whiteboard the architecture, the failure modes, and the capacity math without referencing the document.
- Use the "Interview Angles" and "What I'd do differently" sections as follow-up preparation; those are where principal-level probing lands.
- Keep one reusable decision memo per case study: context, options, recommendation, reversal condition, and validation metric.

## Gap List

- The Thanos document explicitly marks scale figures and team sizes as `[CONFIRM]`; those values must be replaced before the document is used as a factual story.
- Only three case studies are present, and all sit in observability or workflow infrastructure; there is no data-platform, security, or consumer-product example.
- No case study documents a migration that failed or was rolled back, which is the strongest evidence of judgment when told well.
- No before-and-after cost or reliability table is verified against production billing or incident data; the results sections need independent checking.

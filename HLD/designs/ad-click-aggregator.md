# HLD: Ad Click Aggregator

> **One click. 20 ms to redirect. 90 seconds to count. Zero lost.**
>
> The redirect path and the counting path have opposite constraints. The design wins by separating them completely.

**Scale:** 10M active ads · 10K clicks/s peak · 100M clicks/day<br>
**Target:** Principal / Staff Engineer — Google, Meta, Amazon<br>
**Framework:** RESHADED · **Scope:** click redirect + analytics<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Kafka](../../technologies/kafka/README.md) · [Flink](../../technologies/flink/README.md) · [ClickHouse](../../technologies/clickhouse/README.md) · [Redis](../../technologies/redis/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the write and read paths |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend the design and survive follow-ups |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Interview simulator
- [ ] Flashcards

> [!TIP]
> The page is layered on purpose. You do not need to read all of it to get value. Start at the speed that matches your time.

---

## The 30-Second Version

**Problem.** A click must redirect in under 20 ms, but the advertiser wants an accurate count within about 90 seconds. A synchronous write on the redirect path would make the user wait for Kafka, Flink, and ClickHouse.

**Solution.** Redirect first. Publish the click asynchronously to Kafka. Deduplicate in three layers. Aggregate in 1-minute event-time windows. Serve queries from pre-aggregated ClickHouse rollups.

**Hardest part.** Exactly-once counting without putting a single synchronous durable write on the redirect path.

**One sentence.** *Make the redirect dumb and fast; make the counting smart and asynchronous.*

> [!IMPORTANT]
> The redirect path has **no synchronous durable writes**. That one decision is the design. Everything else follows from it.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Peak click rate | **10K/s** | Sizes the ingestion fleet and Kafka partitions |
| Raw event size | **360 B** | Drives storage and Kafka retention |
| Raw volume | **36 GB/day** | 13 TB/year before compression |
| Data freshness | **~95 s** | The pipeline budget, not an assertion |
| Query latency | **< 1 s P99** | Achieved by rollups, not by scanning raw clicks |

---

## The Big Picture

```mermaid
flowchart LR
    U[User clicks ad] --> E[Edge + Click Ingestion]
    E -->|302 under 20 ms| A[Advertiser page]
    E -->|async click event| K[(Kafka)]
    K --> F[Flink<br/>dedup + 1-min windows]
    F --> C[(ClickHouse<br/>rollups)]
    C --> Q[Query service]
    Q --> D[Advertiser dashboard]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class U,E,A client
    class K,F write
    class C storage
    class Q,D read
```

**Read it left to right.** The user is redirected before the event is counted. The counting pipeline is asynchronous and replayable.

### Follow One Click

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | User clicks the ad | Browser |
| **T+5 ms** | Edge validates `ad_id`, `click_id`, and the redirect allowlist | CDN / ingestion |
| **T+10 ms** | `302` returned; user is on the advertiser's page | Edge |
| **T+50 ms** | Click event is published to Kafka | Ingestion → Kafka |
| **T+30 s** | Watermark passes; the 1-minute window can close | Flink |
| **T+60 s** | Window closes; aggregate is written to ClickHouse | Flink → ClickHouse |
| **T+65 s** | ClickHouse merge makes the row queryable | ClickHouse |
| **T+95 s** | Advertiser dashboard shows the click | Query service |

> [!TIP]
> If you can narrate this table from memory, you understand the architecture. The 95-second budget is the whole pipeline in one screen.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Double counting** | "Use a Bloom filter" | Three layers: client `click_id`, Redis Bloom gate, Flink state backstop. Each layer has a different failure mode. |
| 2 | **Late and out-of-order events** | "Use processing time" | Event time with a 30-second watermark, a side output for late data, and a documented drop threshold. |
| 3 | **Fast queries over billions of rows** | "Index the raw table" | Pre-aggregated minute/hour/day rollups and query routing by time range. |

> [!NOTE]
> **Interview lens:** The interviewer is not testing whether you know Kafka or Flink. They are testing whether you can separate the **user-facing SLA** (redirect) from the **analytics SLA** (counting), and whether you can prove correctness at the boundary.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why does the redirect not wait for Kafka?</summary>

Because the user-facing SLA is <20 ms P99, while Kafka, Flink, and ClickHouse add tens of seconds. Waiting for them would make the redirect as slow as the analytics pipeline. The event is published asynchronously; the redirect returns as soon as the edge has validated the click.

</details>

<details>
<summary>What are the three deduplication layers, and which one is the correctness backstop?</summary>

1. Client-generated UUIDv7 `click_id` — makes retries idempotent.
2. Redis Bloom filter — a fast probabilistic gate.
3. Flink keyed state with exactly-once checkpointing — the correctness backstop.

The Bloom filter can produce false positives, so it cannot be the only layer.

</details>

<details>
<summary>What is the one number that ties the whole design together?</summary>

**~95 seconds** from click to queryable data. It is the sum of the Kafka publish, the 30-second watermark, the 60-second window, and the ClickHouse write/merge. If you change one stage, you can recompute the freshness budget.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand what is being asked, what it costs, and why the storage layer is split in two.

### 1.1 Requirements: Separate the Two SLAs

| Type | Requirement | Target | Consequence |
|---|---|---|---|
| Functional | Redirect a click | `302` to the advertiser | The redirect path is the product |
| Functional | Query click metrics | 1-minute granularity | The analytics path is the product |
| Non-functional | Peak throughput | 10K clicks/s | Ingestion must scale horizontally |
| Non-functional | Query latency | < 1 s P99 | Raw scans are not acceptable |
| Non-functional | Durability | Zero loss after Kafka | Kafka retention is a correctness control |
| Non-functional | Freshness | 1–2 minutes | Watermark + window + merge budget |
| Non-functional | Idempotency | No double count | Three-layer dedup |

**Out of scope:** ad targeting/serving, fraud detection, cross-device tracking, conversion tracking.

> [!NOTE]
> **Interview lens:** Say explicitly that the redirect SLA and the analytics SLA are different. Candidates who apply one latency target to the whole pipeline either make the redirect too slow or the analytics too lossy.

### 1.2 The Arithmetic in 60 Seconds

| Quantity | Calculation | Result |
|---|---|---:|
| Average clicks/s | 100M / 86,400 | **~1,157/s** |
| Peak clicks/s | 10× average (stated) | **10K/s** |
| Raw event size | 360 B uncompressed | **360 B** |
| Raw storage/day | 100M × 360 B | **36 GB/day** |
| Raw storage/year | 36 GB × 365 | **~13 TB/year** |
| Kafka 7-day retention | 36 GB × 7 | **~252 GB** |
| Aggregated rows/day | ~100M non-zero minute buckets | **100M rows** |
| Aggregated storage/day | 100M × 100 B | **10 GB/day** |
| Aggregated storage/year | 10 GB × 365 | **~3.6 TB/year** |
| Query load | 100K advertisers × 10/day | **~12 QPS avg, ~120 peak** |

<details>
<summary>Show the full payload and storage math</summary>

**Click event payload**

```text
click_id 16 B · ad_id 8 B · user_id 8 B · timestamp 8 B
ip 16 B · user_agent 100 B · referrer 100 B · page_url 100 B
────────────────────────────────────────────────────────
Total ≈ 360 B uncompressed · ≈ 180 B compressed
```

**Raw storage**

```text
100M clicks/day × 360 B = 36 GB/day
36 GB/day × 365       = 13.1 TB/year
Kafka 7-day retention  = 252 GB
S3 Parquet archive     = ~6.6 TB/year at 180 B/event
                         (2–4 TB/year with columnar encoding)
```

**Aggregated storage**

```text
10M active ads × 10 clicks/ad/day = 100M clicks/day
Most ads are sparse at minute granularity, so the row count is
bounded by non-zero (ad_id, minute) buckets: ~100M rows/day.
100M rows × 100 B = 10 GB/day = 3.6 TB/year.
```

</details>

> [!TIP]
> **Anchor:** 100M clicks/day is about **1,157 clicks/s** on average. The stated peak is **10×** that. Every capacity decision should be traced back to one of these two numbers.

### 1.3 Why Two Databases?

Ad click data has two access patterns that pull in opposite directions:

| Access pattern | Shape | Best fit |
|---|---|---|
| Click ingestion | High-volume, append-only, time-ordered | Kafka → append-only log |
| Analytics queries | Aggregations over time ranges, group by `ad_id` | Columnar OLAP store |

A single RDBMS fails at **10K writes/s plus sub-second scans over billions of rows**. The design separates the write path from the read path and connects them with a replayable log.

| Layer | Technology | Why |
|---|---|---|
| Event stream | **Kafka** | Durable, ordered, replayable; decouples ingestion from processing |
| Aggregated store | **ClickHouse** | Columnar OLAP; sub-second aggregations at billions of rows |
| Raw archive | **S3 + Parquet** | Cheap, replayable, auditable |
| Dedup index | **Redis** (Bloom + exact set) | Sub-millisecond membership checks |
| Ad metadata | **PostgreSQL** | Relational, ACID, low cardinality (10M ads) |

> [!WARNING]
> Do not put the click event and the aggregate in the same database just because it is convenient. The write amplification and scan patterns are incompatible at this scale.

### Checkpoint 2 — The Math

<details>
<summary>Why is the aggregated row count ~100M/day rather than 10M ads × 1,440 minutes?</summary>

Because most ads receive no clicks in most minutes. The row count is bounded by **non-zero** `(ad_id, minute)` buckets, which is approximately the number of clicks (100M/day) when clicks are sparse. If a few ads are extremely hot, the row count is lower than the click count because many clicks collapse into the same bucket.

</details>

<details>
<summary>A candidate says "store raw clicks in ClickHouse and query them directly." What is the problem?</summary>

At 100M clicks/day and a 90-day query window, that is 9B rows per scan. Even a columnar store will take seconds to tens of seconds, missing the <1 s P99 target. The fix is pre-aggregation into minute/hour/day rollups and routing queries to the coarsest table that satisfies the requested granularity.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the write path and the read path, and know why each component is there.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Client
        U[User browser/app]
    end

    subgraph Ingestion
        CDN[CDN / GeoDNS]
        CIS[Click Ingestion Service<br/>stateless · 10 instances]
    end

    subgraph Bus
        K[(Kafka<br/>ad-clicks-raw<br/>200 partitions · RF=3 · 7-day retention)]
    end

    subgraph Stream
        F[Flink<br/>dedup + 1-min event-time windows]
        R[(Redis<br/>Bloom + exact dedup)]
    end

    subgraph Storage
        CH[(ClickHouse<br/>minute + hourly + daily rollups)]
        S3[(S3<br/>Parquet archive)]
    end

    subgraph Query
        QS[Query Service<br/>rollup routing + cache]
        RC[(Redis query cache)]
    end

    U -->|click| CDN --> CIS
    CIS -->|302| U
    CIS -->|async event| K
    K --> F
    F <-->|dedup check| R
    F -->|aggregate| CH
    F -->|archive| S3
    CH --> QS
    QS <--> RC
    QS --> D[Advertiser dashboard]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class U,CDN,CIS client
    class K,F write
    class R,CH,S3,RC storage
    class QS,D read
```

**The redirect returns at `CIS → U`; everything below Kafka is asynchronous.** The dashboard reads from ClickHouse through the Query Service.

### 2.2 Write Path: Redirect First, Count Later

| Step | What happens | Why | Latency |
|---|---|---|---|
| 1 | User clicks the ad | — | — |
| 2 | Browser calls `GET /v1/click` at the nearest PoP | Keep the user close | — |
| 3 | Ingestion validates `ad_id`, `click_id`, and the redirect allowlist | Prevent open redirects and bad events | ~2 ms |
| 4 | Ingestion enriches with server timestamp, IP, geohash | Analytics dimensions | ~1 ms |
| 5 | Event is enqueued to a bounded local buffer; a background sender publishes to Kafka | Do not block the redirect on Kafka | ~1 ms |
| 6 | `302` returned to the advertiser URL | The user-facing SLA | **< 20 ms P99** |
| 7 | Kafka persists with RF=3 | Durability and replay | ~50 ms async |
| 8 | Flink dedups and aggregates in 1-minute event-time windows | Correct counting | seconds |
| 9 | ClickHouse stores the aggregate; S3 stores the raw archive | Fast queries + audit | ~5 s |

> [!IMPORTANT]
> The redirect returns after **step 6**. Steps 7–9 are asynchronous. If Kafka is slow, the user still gets their redirect.

### 2.3 Read Path: Route to the Right Rollup

| Query range | Table | Why |
|---|---|---|
| ≤ 3 hours | Minute rollup | Freshness at 1-minute granularity |
| ≤ 7 days | Hourly rollup | 24× fewer rows |
| > 7 days | Daily rollup | 1,440× fewer rows than minute |

The Query Service also caches responses in Redis: **30 seconds** for recent data, **5 minutes** for historical data.

```text
Advertiser → Query Service
  → cache hit? return
  → cache miss? choose rollup by range
  → ClickHouse query
  → cache + return
```

> [!TIP]
> The rollup routing is the difference between **10 ms** and **30 seconds** for a "last 90 days" query. It is the single highest-leverage read-path decision.

### 2.4 APIs

#### Click endpoint

```http
GET /v1/click?ad_id=ad_9023871&click_id=01HX3K...&redirect=https://advertiser.example/landing
```

| Parameter | Required | Purpose |
|---|---|---|
| `ad_id` | Yes | Identifies the ad and its metadata |
| `click_id` | Yes | UUIDv7 for idempotency |
| `user_id` | No | Hashed/anonymized user identifier |
| `redirect` | No | Optional destination hint; must match the ad record's allowlist. The response uses the stored destination. |

**Response:** `302 Found` with `Location: <stored destination>` and `X-Click-ID`.
**Errors:** `400` missing parameters, `422` redirect hint not in the ad's allowlist.

> [!CAUTION]
> Never treat `redirect` as a free parameter. The response destination is looked up from the ad record in PostgreSQL using `ad_id`; the `redirect` hint is only validated, never trusted. A free redirect parameter is an open-redirect vulnerability.

<details>
<summary>Show the full analytics and batch API contracts</summary>

**Analytics**

```http
GET /v1/ads/{ad_id}/metrics?from=2026-06-01T00:00:00Z&to=2026-06-01T01:00:00Z&granularity=1m
```

```json
{
  "ad_id": "ad_9023871",
  "from": "2026-06-01T00:00:00Z",
  "to": "2026-06-01T01:00:00Z",
  "granularity": "1m",
  "data_freshness_seconds": 45,
  "buckets": [
    {
      "timestamp": "2026-06-01T00:00:00Z",
      "click_count": 1420,
      "unique_users_approx": 1389
    }
  ]
}
```

Errors: `400` invalid range, `403` ad not owned by the advertiser, `404` not found, `429` rate limited.

**Batch**

```http
POST /v1/ads/metrics/batch
{
  "ad_ids": ["ad_1", "ad_2"],
  "from": "2026-06-01T00:00:00Z",
  "to": "2026-06-01T01:00:00Z",
  "granularity": "1h"
}
```

Maximum 100 `ad_id`s per request. The response is keyed by `ad_id`.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the write path from memory. Where is the first synchronous write?</summary>

Browser → CDN → Click Ingestion → **302** → (async) Kafka → Flink → ClickHouse → S3.

The first synchronous write is **not** on the redirect path. The redirect enqueues to a local buffer and returns. Kafka is the first durable write, and it happens asynchronously.

</details>

<details>
<summary>Why partition Kafka by <code>ad_id</code>?</summary>

It co-locates all events for one ad on the same partition, which enables ordered per-ad deduplication and simplifies Flink's keyed state. The cost is a hot partition when one ad goes viral; the follow-up section covers salting and backpressure.

</details>

<details>
<summary>Why is the query cache TTL different for recent and historical data?</summary>

Recent data is still changing as late events arrive, so a 30-second TTL bounds staleness. Historical data is stable, so a 5-minute TTL reduces load without a meaningful freshness cost.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is one of the three hard problems, plus the operational questions interviewers ask next.

### 3.1 Idempotency: Three Layers, One Guarantee

```mermaid
flowchart LR
    A[Click] --> B{Client click_id<br/>UUIDv7}
    B -->|retry| B
    B --> C{Redis Bloom<br/>1-hour window}
    C -->|probably duplicate| X[Drop]
    C -->|probably new| D{Flink keyed state<br/>exactly-once}
    D -->|duplicate| X
    D -->|new| E[Aggregate]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A,B client
    class C storage
    class D,E write
    class X risk
```

| Layer | Mechanism | Catches | Cost | Failure mode |
|---|---|---|---|---|
| 1. Client | UUIDv7 `click_id` | Retries, double-submits | ~0 | Client omits or regenerates the ID |
| 2. Redis | Bloom filter, 0.01% FPR | Duplicate storms at the edge | ~86 MB per hour at 10K/s | False positives drop real clicks |
| 3. Flink | Keyed state + checkpointing | Everything the Bloom filter misses | ~1.8 GB per TaskManager per hour | State grows with the dedup window |

**Bloom filter sizing:**

```text
At 0.01% FPR, a Bloom filter needs ~19.2 bits per element.
10K clicks/s × 3,600 s = 36M elements/hour
36M × 19.2 bits ≈ 691 Mbit ≈ 86 MB for the 1-hour window
A full-day window (100M clicks) would need ~240 MB; use it only
if retries can span a day.
```

**Flink state sizing:**

```text
1-hour window at 10K clicks/s = 36M entries
36M × ~50 B = 1.8 GB per TaskManager
RocksDB is disk-backed, so this is manageable; reduce the window
to 10 minutes if state becomes the bottleneck.
```

> [!WARNING]
> A Bloom filter is a **fast gate**, not a correctness mechanism. At 0.01% FPR and 100M clicks/day, it can drop **~10K real clicks/day**. If billing accuracy is non-negotiable, use a lower FPR, an exact set for the billing path, or accept the loss explicitly in the contract.

> [!NOTE]
> **Correctness nuance:** Flink's exactly-once guarantee covers Kafka consumption and Flink state. The ClickHouse sink must still be idempotent. Use a deterministic window ID plus `ReplacingMergeTree`/`FINAL`, or a staging table plus atomic partition swap. Do not assume `AggregatingMergeTree` deduplicates raw inserts for you.

### 3.2 Event Time: Why Processing Time Lies

A click that happened at 12:00:59 but reached Flink at 12:01:03 belongs to the **12:00 minute**, not the 12:01 minute. Processing time would put it in the wrong bucket and make the advertiser's bill wrong.

| Concept | Definition | Why it matters |
|---|---|---|
| Event time | When the click happened | Correct attribution and billing |
| Processing time | When Flink saw the event | Wrong bucket during lag or retries |
| Watermark | A bound on how late events can be | Lets windows close without waiting forever |
| Allowed lateness | 30 seconds | Covers normal network jitter |
| Side output | 30–300 seconds late | Corrected with a compensating upsert |
| Drop threshold | > 300 seconds | Treated as anomaly or attack; archived for audit |

**Flink topology:**

```text
Kafka source
  → keyBy(ad_id)
  → TumblingEventTimeWindow(1 minute)
  → aggregate(count, HyperLogLog for unique users)
  → ClickHouse sink
  → S3 Parquet sink
```

> [!TIP]
> **Mnemonic:** *Event time is when the money was earned. Processing time is when the accountant saw the receipt.* Advertisers pay for the former.

### 3.3 ClickHouse: Why This Store, and How to Query It

| Criterion | ClickHouse | Druid | BigQuery |
|---|---|---|---|
| Ingestion latency | ~1 s | ~1 s | seconds–60 s |
| Query latency (10B rows) | Sub-second | Sub-second | 2–10 s |
| Operational complexity | Medium | High | Low (managed) |
| Cost model | Self-hosted, predictable | Self-hosted, memory-heavy | Per-query, expensive at scale |
| Materialized views | Native, auto-updated | Native | Scheduled |
| **Verdict** | **✅ Best fit** | **⚠️ Second choice** | **❌ Poor fit for the freshness SLA** |

**Schema:**

```sql
CREATE TABLE ad_click_metrics (
    ad_id         UInt64,
    minute_bucket DateTime,
    click_count   SimpleAggregateFunction(sum, UInt64),
    unique_users  AggregateFunction(uniq, UInt64),
    date          Date MATERIALIZED toDate(minute_bucket)
)
ENGINE = AggregatingMergeTree()
PARTITION BY date
ORDER BY (ad_id, minute_bucket);
```

**Query routing:**

```python
def route_query(from_ts, to_ts, granularity):
    hours = (to_ts - from_ts).hours
    if granularity == "1m" or hours <= 3:
        return "ad_click_metrics"            # minute table
    if granularity == "1h" or hours <= 168:  # 7 days
        return "ad_click_metrics_hourly"     # hourly rollup
    return "ad_click_metrics_daily"          # daily rollup
```

A 30-day query for one ad scans **30 rows** in the daily rollup, not 43,200 rows in the minute table.

> [!IMPORTANT]
> The rollup is not an optimization detail. It is the reason the <1 s P99 target is achievable at all.

### 3.4 Freshness: The 95-Second Budget

| Stage | Contribution |
|---|---:|
| Click → Kafka publish | 50 ms |
| Watermark wait | 30 s |
| 1-minute tumbling window | 60 s |
| ClickHouse write + merge | 5 s |
| **Total** | **~95 s** |

To go faster, you must pay one of three costs:

| Option | Freshness | Cost |
|---|---|---|
| Reduce watermark to 5 s | ~70 s | Lose 10–15% of late events |
| Session windows | ~30 s | More complex state and triggering |
| Kafka → ClickHouse directly | ~10 s | Bypass Flink dedup; need another correctness layer |

> [!NOTE]
> **Interview lens:** A 95-second budget is defensible because it captures virtually all late events while staying well inside a 5-minute advertiser expectation. If the interviewer asks for sub-minute freshness, explain the trade rather than asserting a smaller number.

### 3.5 Scaling the Ingestion Service

```text
10,000 clicks/s
Each request: ~5 ms to validate + enrich + enqueue
Per instance: 200 goroutines × (1,000 ms / 5 ms) = ~2,000 req/s
Instances needed: 10,000 / 2,000 = 5
With 2× headroom: 10 instances
```

The service is stateless: all dedup state is in Redis, not in-process. Add instances behind a load balancer.

**When Kafka is slow:**

- The ingestion service uses a bounded in-memory queue (50K events).
- If the queue fills, the redirect still returns `302`; the analytics event is dropped and a counter increments.
- An alert fires at 60% utilization.
- This is a deliberate trade: **redirect latency over analytics completeness** for the overflow case.

> [!WARNING]
> This design is **not zero-loss at the edge**. It is zero-loss after Kafka. If the business requires billing-grade zero loss, replace the in-memory queue with a local WAL or publish synchronously with a bounded timeout — and accept the latency cost.

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why can't the Bloom filter be the only dedup layer?</summary>

Because it has false positives: it can classify a new click as a duplicate and drop it. At 0.01% FPR and 100M clicks/day, that is ~10K real clicks/day. The Flink state layer is the exact backstop; the Bloom filter is only a fast gate.

</details>

<details>
<summary>What happens to a click that arrives 4 minutes late?</summary>

It is beyond the 300-second drop threshold. It is not aggregated; it is written to the S3 dead-letter bucket for audit. The advertiser's count is therefore slightly low, which is an accepted trade-off for bounded state and predictable freshness.

</details>

<details>
<summary>Why does the ClickHouse sink need to be idempotent if Flink is exactly-once?</summary>

Flink's exactly-once guarantee covers its own state and Kafka offsets. A sink write can still be retried after a failure, so the sink must tolerate duplicate writes. A deterministic window ID plus a replacing/merging strategy, or an atomic partition swap, provides that idempotence.

</details>

---

## Failure Modes: What the User Sees

| Failure | Impact | Detection | Recovery | User sees |
|---|---|---|---|---|
| Ingestion instance dies | Partial traffic loss during LB failover (~1 s) | Health check, 504 rate | LB routes to healthy instances | Brief redirect errors |
| Kafka broker dies | No data loss (RF=3); consumers pause | Consumer lag | Leader election <30 s; auto-resume | No visible impact |
| Flink job crashes | Aggregation pauses; no data loss | Job health, lag | Restart from checkpoint (<2 min); replay | Dashboard slightly stale |
| ClickHouse node dies | Read queries degrade | Replica health | Route to replica; replace node | Slower dashboard |
| Redis dies | Bloom dedup disabled | Connection errors | Fall back to Flink state-only dedup | Brief dedup gap |
| S3 unavailable | Raw archive pauses | S3 error rate | Buffer to local disk; retry | No visible impact |
| Kafka retention < checkpoint interval | Replay impossible after a long outage | Retention vs checkpoint age | Restore from S3 archive; rebuild | Potentially lost counts |

**Worst case:** Flink crashes with no usable checkpoint. Kafka retains 7 days. Flink restarts from offset 0 and replays all 7 days, rebuilding aggregates. Recovery takes hours, but **no data is lost** — provided Kafka retention exceeds the checkpoint interval. That invariant is non-negotiable.

> [!WARNING]
> The most dangerous failure is silent: Kafka retention expires before the checkpoint is usable. Then the replay path is gone. Alert on `retention_hours - checkpoint_age_hours < 24`.

---

## At 10× Scale

At 100K clicks/s and 1B clicks/day:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Hot ad partition | One Kafka partition lags; Flink backpressure | Salt the partition key; aggregate in two stages |
| Flink dedup state | RocksDB grows to ~18 GB per TM per hour | Shorten the window; tiered dedup (Bloom + exact for billing only) |
| ClickHouse merges | Write amplification; query latency rises | Shard by `ad_id`; batch inserts; pre-aggregate harder |
| Redis Bloom memory | ~860 MB/hour at 0.01% FPR | Per-minute filters with short TTL; lower FPR only for billing |
| Query service | Hot ads create repeated identical queries | Longer cache TTL for stable ranges; per-ad cache keys |
| Kafka partitions | 200 partitions may not absorb 100K/s | Increase to 1,000–2,000 partitions; scale brokers |

> [!IMPORTANT]
> At 10×, the first bottleneck is **not** ClickHouse. It is the hot ad partition and the Flink dedup state. Principal candidates name the first bottleneck before the interviewer does.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Partition Kafka by `click_id` | Destroys per-ad ordering and dedup locality | Partition by `ad_id` hash; salt only for hot ads |
| Use processing time | Misattributes late clicks to the wrong minute | Event time + watermark + side output |
| Query the minute table for 90 days | Scans billions of rows; misses <1 s | Route to daily rollup |
| One dedup layer | Bloom false positives or unbounded state | Three layers with different failure modes |
| Synchronous Kafka publish | Redirect waits on the bus; P99 blows up | Async enqueue + background sender |
| Trust the `redirect` parameter | Open redirect vulnerability | Look up the destination from the ad record |
| Assume `AggregatingMergeTree` dedups | Duplicate inserts double-count | Idempotent sink: deterministic window ID + replacing/merge |
| Claim zero loss while dropping at the edge | Contradictory SLA | State the boundary: zero loss after Kafka, lossy at the edge unless WAL |

### Spot the Mistake

> A candidate partitions Kafka by `click_id` and uses processing time. What breaks?

<details>
<summary>Answer</summary>

Partitioning by `click_id` destroys per-ad ordering and dedup locality; the hot-ad problem gets worse, and Flink's keyed state no longer aligns with the partition key. Processing time misattributes late clicks to the wrong minute, which corrupts billing. Fix both: partition by `ad_id` (salt only for hot ads) and use event time with a watermark.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Async Kafka publish | Synchronous publish | Protects the <20 ms redirect | Billing requires zero edge loss; add WAL |
| Partition by `ad_id` | Partition by `click_id` | Per-ad ordering and dedup locality | Hot partitions dominate; salt the key |
| Event time + 30 s watermark | Processing time | Correct attribution | Late data is negligible and simplicity wins |
| ClickHouse | Druid / BigQuery | Sub-second queries, native rollups, predictable cost | Managed ops outweigh cost; BigQuery |
| 1-minute windows | 10-second windows | 95 s freshness is enough | Advertiser needs sub-minute pacing |
| Bloom + Flink state | Exact set only | Memory-efficient at 10K/s | Billing accuracy demands exactness |
| 7-day Kafka retention | 24-hour retention | Replay after a long outage | Storage cost dominates; archive to S3 |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and scale | Do you separate redirect and analytics SLAs? |
| 5–10 | Estimate QPS, storage, freshness | Can you do back-of-envelope math? |
| 10–20 | Draw the write path and read path | Is the redirect path synchronous? |
| 20–30 | Deep dive: dedup | Do you know the failure mode of each layer? |
| 30–38 | Deep dive: event time and rollups | Can you handle late data and fast queries? |
| 38–43 | Failure modes and 10× scale | Do you know what breaks first? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric (1–4):**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses scale | States QPS and SLAs | Separates redirect vs analytics, names out-of-scope |
| Design | Boxes without flows | Correct write/read paths | Explains why each component exists |
| Depth | One dedup layer | Three layers | Names each layer's failure mode and cost |
| Communication | Jumps to tools | Structured | Leads with the key insight and returns to it |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "Two SLAs: redirect under 20 ms, analytics ~95 s. I will optimize the redirect first and make counting asynchronous."
2. **Scale:** 100M/day ≈ 1,157/s average, 10K/s peak. 36 GB/day raw, 10 GB/day aggregated.
3. **Write path:** Browser → CDN → ingestion → 302; async Kafka → Flink → ClickHouse → S3.
4. **Read path:** Query service → Redis cache → minute/hour/day rollup by range.
5. **Dedup:** client UUIDv7 → Redis Bloom → Flink state. Name the false-positive and state-size costs.
6. **Event time:** 30 s watermark; 30–300 s side output; >300 s dead-letter.
7. **Failure:** Kafka RF=3; Flink checkpoint; replay from Kafka; retention > checkpoint.
8. **10×:** hot partition, dedup state, ClickHouse merges; fix in that order.
9. **Close:** "Redirect fast, count asynchronously, dedup in layers, query rollups."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer. The goal is not to memorize the text; it is to practice the structure.

### Q1. A viral ad gets 1,000× its normal click rate. What breaks first, and what do you do?

<details>
<summary>Model answer</summary>

The Kafka partition for that `ad_id` becomes hot, and Flink backpressure follows. Short term: salt the partition key (for example, `ad_id + bucket`) so the hot ad spreads across partitions. In Flink, use a two-stage aggregation: key by `(ad_id, salt)` for partial windows, then merge the partials by `ad_id`. Dedup remains keyed by `click_id` in a separate state store. Flink backpressure pauses the source rather than losing data; Kafka buffers the backlog. ClickHouse is not the first bottleneck because `AggregatingMergeTree` absorbs writes and queries are indexed by `(ad_id, minute_bucket)`.

**What earns the point:** naming the hot partition first, not ClickHouse; and knowing that salting the partition key requires a two-stage Flink aggregation, not just a new Kafka key.

</details>

### Q2. An advertiser says their click count is wrong. How do you debug it?

<details>
<summary>Model answer</summary>

Use the three-layer audit trail: (1) count raw events in the Kafka topic for the ad and window; (2) inspect Flink dedup metrics for Bloom drops vs state drops; (3) compare the ClickHouse aggregate to the raw count. If Kafka > ClickHouse, dedup over-dropped (Bloom false positives or bad state). Replay from Kafka, bypass dedup for the affected window, recompute, and correct the aggregate.

**What earns the point:** a bounded audit path, not "add more logs."

</details>

### Q3. How would you extend this for real-time bidding budget pacing?

<details>
<summary>Model answer</summary>

The 95-second pipeline is too slow for a budget that can exhaust in two minutes. Add a separate pacing job that reads the same Kafka topic and maintains per-ad running counters in memory, with sub-second updates. Expose a Budget Check Service backed by Redis counters updated atomically (Lua). The ingestion service checks the budget before accepting a click; if the budget is exhausted, return `204` and drop the click. This subsystem has its own consistency requirement: slight overspend is acceptable in most RTB contracts, so eventual consistency is fine.

**What earns the point:** recognizing that pacing is a separate subsystem with a different SLA, not a tweak to the reporting pipeline.

</details>

### Q4. Why not use a Lambda architecture with a batch correction layer?

<details>
<summary>Model answer</summary>

Lambda doubles operational complexity: two code paths, two schemas, and a reconciliation job. This design avoids it with event-time processing, a 30-second watermark, late-data side outputs, and compact aggregate states in `AggregatingMergeTree`, backed by an idempotent sink. The S3 archive is for audit and replay, not batch correction. If the business requires exact billing, add a batch reconciliation job over S3 as a correctness audit, but do not make it the primary path.

**What earns the point:** knowing when Lambda is justified (exact billing, long lookback) and when it is complexity theatre.

</details>

### Q5. How do you guarantee zero data loss?

<details>
<summary>Model answer</summary>

Define the boundary. After Kafka, zero loss comes from RF=3, 7-day retention, and Flink checkpoints; replay from Kafka rebuilds aggregates. At the edge, the default design is lossy under extreme backpressure because the in-memory queue is bounded and the redirect must stay fast. For billing-grade zero loss, replace the queue with a local WAL or publish synchronously with a timeout, and accept the latency cost. The interviewer should hear that "zero loss" is a boundary statement, not a slogan.

**What earns the point:** refusing to claim zero loss everywhere; naming the exact boundary and the cost of moving it.

</details>

---

## Flashcards

<details>
<summary>Why partition Kafka by <code>ad_id</code>?</summary>

It co-locates all events for an ad on one partition, enabling ordered per-ad dedup and simple Flink keyed state. The cost is hot partitions for viral ads.

</details>

<details>
<summary>Why UUIDv7 for <code>click_id</code>?</summary>

It is time-sortable, which helps Kafka ordering and dedup windows, and it is generated client-side so retries carry the same ID.

</details>

<details>
<summary>What is the Bloom filter's false-positive cost?</summary>

At 0.01% FPR and 100M clicks/day, it can drop ~10K real clicks/day. That is why Flink state is the exact backstop.

</details>

<details>
<summary>Why event time instead of processing time?</summary>

Event time attributes a click to when it happened. Processing time misattributes late or retried clicks to the wrong minute, which corrupts billing.

</details>

<details>
<summary>What happens to a click 4 minutes late?</summary>

It is beyond the 300-second threshold, so it is dropped from aggregation and written to the S3 dead-letter bucket for audit.

</details>

<details>
<summary>Why <code>AggregatingMergeTree</code>?</summary>

It stores and merges aggregate states (counts, HLL sketches) so rollups stay compact and queries are fast. It does not make duplicate raw inserts idempotent; the sink must handle that.

</details>

<details>
<summary>Why route queries to rollups?</summary>

A 90-day query over minute data scans billions of rows. The daily rollup scans 90 rows per ad. That is the difference between seconds and milliseconds.

</details>

<details>
<summary>What is the freshness budget?</summary>

~95 seconds: 50 ms Kafka publish + 30 s watermark + 60 s window + 5 s ClickHouse write/merge.

</details>

<details>
<summary>What breaks if Redis dies?</summary>

The Bloom filter gate is disabled. Flink state-only dedup continues, so correctness is preserved but state size and duplicate-processing cost rise. Accept a brief dedup gap and alert.

</details>

<details>
<summary>What is the worst-case recovery?</summary>

Flink loses its checkpoint. Kafka retains 7 days. Replay from offset 0 and rebuild aggregates. Hours of recovery, zero data loss — provided retention > checkpoint age.

</details>

<details>
<summary>Why not Lambda architecture?</summary>

It doubles code paths and operations. Event time + watermarks + late-data side outputs + `AggregatingMergeTree` provide the same correctness with one path. Keep S3 for audit/replay.

</details>

<details>
<summary>What is the first bottleneck at 10×?</summary>

The hot ad partition, followed by Flink dedup state. ClickHouse is third. Fix the partition key and the state window before adding query capacity.

</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Redirect | CDN → ingestion → `302` | **< 20 ms P99** |
| Transport | Kafka, 200 partitions, RF=3, 7-day retention | **252 GB** |
| Dedup | Client UUIDv7 → Redis Bloom → Flink state | **0.01% FPR; 1.8 GB/TM/hour** |
| Aggregation | Flink event-time 1-minute windows | **30 s watermark** |
| Storage | ClickHouse minute/hour/day rollups + S3 Parquet | **10 GB/day aggregated** |
| Query | Redis cache + rollup routing | **< 1 s P99** |
| Freshness | Publish + watermark + window + merge | **~95 s** |
| Recovery | Replay from Kafka | **7 days** |

**The one sentence:** *Redirect fast, count asynchronously, dedup in layers, query rollups.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Event time** | When the click occurred, from the event timestamp |
| **Processing time** | When the stream processor observed the event |
| **Watermark** | A bound on how late events may arrive before a window closes |
| **Tumbling window** | Fixed, non-overlapping time buckets (here, 1 minute) |
| **HLL** | HyperLogLog, a probabilistic distinct-count sketch |
| **RF** | Replication factor; RF=3 keeps three copies |
| **Bloom filter** | A probabilistic set membership test with false positives, no false negatives |
| **AggregatingMergeTree** | ClickHouse engine that stores and merges aggregate states |
| **Rollup** | A pre-aggregated table at a coarser time granularity |
| **Exactly-once** | A processing guarantee scoped to the system boundary; sinks still need idempotence |

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the flow
- [ ] 3 — I can draw the design
- [ ] 4 — I can defend the trade-offs
- [ ] 5 — I can handle the follow-ups

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the 45-minute drill without notes.

---

## Related

- [URL shortener](url-shortener.md) — the read-heavy counterpart: cache hierarchy, hot keys, redirect semantics
- [Rate limiter](rate-limiter.md) — edge throttling and overload protection
- [Kafka deep dive](../../technologies/kafka/README.md) — partitions, replication, retention, consumer lag
- [Flink deep dive](../../technologies/flink/README.md) — event time, watermarks, checkpoints, state backends
- [ClickHouse deep dive](../../technologies/clickhouse/README.md) — MergeTree, materialized views, query tuning
- [Idempotency and exactly-once](../../Architecture/distributed-systems/idempotency-and-exactly-once.md) — the general correctness model
- [Batch vs streaming](../trade-offs/batch-vs-streaming.md) — when the streaming path is worth the complexity

---

*Calibrated to: Principal Engineer interview at Google / Meta / Amazon — handles 100M+ users, references real failure modes, no single point of failure.*

# HLD: URL Shortener

> **100M new links a day. 10B redirects. 20 ms at the edge.**
>
> The hard part is not the encoding. It is allocating codes without coordination, serving 500K redirects/s, and counting clicks without touching the hot path.

**Scale:** 100M new links/day · 10B redirects/day · 100:1 read/write<br>
**Target:** Principal / Staff Engineer — Google, Meta, Amazon<br>
**Framework:** RESHADED · **Scope:** create, redirect, analytics, abuse<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Redis](../../technologies/redis/README.md) · [DynamoDB](../../technologies/dynamodb/README.md) · [Kafka](../../technologies/kafka/README.md) · [ClickHouse](../../technologies/clickhouse/README.md)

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

**Problem.** A URL shortener is a read-heavy key-value service: 10B redirects/day at a 500K/s peak, with a p99 under 20 ms at the edge. Codes must be unique without a collision retry storm, and click analytics must not add a write to the redirect path.

**Solution.** Generate 7-character base62 codes from a block-leased counter, XOR-masked to prevent enumeration. Serve redirects through CDN → local LRU → Redis → DynamoDB. Publish click events asynchronously to Kafka and aggregate them in ClickHouse.

**Hardest part.** Treating code allocation as a capacity problem, not an algorithm puzzle — and keeping the redirect path free of synchronous writes.

**One sentence.** *Make the redirect a cache lookup and the code allocation a block lease; everything else is analytics.*

> [!IMPORTANT]
> The redirect path almost never touches durable storage. The entire hot working set fits in memory, and that is the design's central lever.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Redirect rate | **10B/day → 500K/s peak** | Sizes the edge, cache, and Redis tier |
| New links | **100M/day → 5K/s peak** | Sizes code allocation and writes |
| Code space | **62^7 ≈ 3.52T** | 96 years at 100M links/day |
| Hot working set | **1.2 GB** | The top 1% of links fit in Redis |
| Redirect latency | **< 20 ms edge** | The user-facing SLA |

---

## The Big Picture

```mermaid
flowchart LR
    U[User] --> E[Edge / CDN]
    E -->|hit: 302| U
    E -->|miss| R[Redirect service]
    R --> C[(Redis)]
    C -->|miss| D[(DynamoDB)]
    R -->|302| U
    R -.->|async click| K[(Kafka)]
    K --> A[(ClickHouse)]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class U,E client
    class R read
    class C,D,K,A storage
```

**This is the redirect path.** The write path (`API → write service → KGS → DynamoDB`) is in [Level 2](#level-2--the-design). The analytics path is asynchronous and never blocks the redirect.

### Follow One Redirect

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | User clicks `https://snip.example/abc123` | Browser |
| **T+2 ms** | GeoDNS routes to the nearest PoP | DNS |
| **T+3 ms** | CDN cache hit → `302` | Edge |
| **T+5 ms** | On a miss, the redirect service checks its local LRU | Redirect service |
| **T+6 ms** | Redis `GET link:abc123` | Redis |
| **T+8 ms** | `302` returned with the destination | Edge |
| **T+12 ms** | On a cache miss, DynamoDB `GetItem` (about 1% of requests) | DynamoDB |
| **T+50 ms** | Click event is batched to Kafka asynchronously | Analytics |
| **T+5 min** | ClickHouse makes the click queryable | Analytics |

> [!TIP]
> If you can narrate this table from memory, you understand the architecture. The redirect is a cache lookup that occasionally falls back to a key-value store.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Unique codes without coordination** | "Generate a random code and retry on collision" | Block-leased counters + base62 + a secret XOR mask; zero collisions, O(1) per code |
| 2 | **500K redirects/s under 20 ms** | "Put Redis in front of the database" | CDN → local LRU → Redis → DynamoDB, plus hot-key replication and single-flight |
| 3 | **Analytics without a hot-path write** | "Write a click row on every redirect" | Async Kafka → Flink → ClickHouse; the redirect never waits |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can separate the **redirect SLA** from the **create SLA** and the **analytics SLA**. A URL shortener looks trivial because the data model is one row; the design is won on code allocation, hot keys, and abuse.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why does the redirect path not write to DynamoDB on every request?</summary>

Because the hot working set fits in memory. The CDN, local LRU, and Redis absorb almost all reads; DynamoDB is the source of truth for the roughly 1% of requests that miss all caches. A synchronous write on every redirect would make the p99 depend on durable storage, not the edge.

</details>

<details>
<summary>What are the three hard problems, and which one is a capacity problem rather than an algorithm problem?</summary>

1. Unique code allocation without coordination.
2. Serving 500K redirects/s under 20 ms with hot keys.
3. Capturing analytics without a synchronous write.

Code allocation is the capacity problem: the algorithm is simple (base62 of a counter), but block leasing, crash waste, counter sharding, and guessability are the real work.

</details>

<details>
<summary>What is the one number that ties the design together?</summary>

**1.2 GB** — the hot working set of the top 1% of links. It fits in Redis, which is why the redirect path can avoid durable storage. If the working set did not fit, the entire cache hierarchy would change.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand what is being asked, what it costs, and why the storage layer is split.

### 1.1 Requirements: Separate the Two SLAs

| Type | Requirement | Target | Consequence |
|---|---|---|---|
| Functional | Create a short link | Optional custom alias | Write path needs uniqueness |
| Functional | Redirect a short code | One HTTP round trip | Read path is the product |
| Functional | Expiry and deletion | Absolute date or TTL | TTL alone is not correctness |
| Functional | Per-link analytics | Clicks, uniques, referrer, country, device | Async pipeline |
| Functional | Manage links | List, disable, inspect | Owner metadata store |
| Functional | Abuse controls | Blocklist, malware scan, rate limits | Quarantine path |
| Non-functional | Redirect latency | p99 < 20 ms edge, < 50 ms origin | Cache hierarchy |
| Non-functional | Redirect availability | 99.99% | Multi-region edge |
| Non-functional | Create availability | 99.95% | Brief degradation acceptable |
| Non-functional | Read/write ratio | ~100:1 | Read-optimized design |
| Non-functional | Durability | A created link is never lost once acknowledged | Conditional write + replication |
| Non-functional | Analytics freshness | < 5 minutes | Kafka + Flink |
| Non-functional | Global | Nearest region for redirects; home region for creates | GeoDNS + regional caches |
| Non-functional | Retention | Links until expiry; analytics 13 months | TTL + ClickHouse TTL |

**Out of scope:** full marketing analytics, billing, link-in-bio pages, QR rendering, advanced bot detection.

> [!NOTE]
> **Interview lens:** Say explicitly that the redirect SLA and the create SLA are different. A create can take 200 ms; a redirect cannot. Candidates who apply one latency target to both either over-engineer writes or under-engineer reads.

### 1.2 The Arithmetic in 60 Seconds

| Quantity | Calculation | Result |
|---|---|---:|
| New links/day | Stated | **100M/day** |
| Average writes/s | 100M / 86,400 | **~1,157/s** |
| Peak writes/s | 4× average | **5,000/s** |
| Redirects/day | Stated | **10B/day** |
| Average reads/s | 10B / 86,400 | **~115,740/s** |
| Peak reads/s | 4.3× average | **500,000/s** |
| Read:write ratio | 10B / 100M | **~100:1** |
| Link record | 450 B raw, ~220 B compressed | **450 B** |
| Link storage/day | 100M × 450 B | **45 GB/day** |
| Link storage/year | 45 GB × 365 | **16.4 TB/year** |
| 5-year corpus | 16.4 TB × 5 | **~82 TB raw, ~40 TB compressed** |
| 7-char base62 | 62^7 | **3.52T codes ≈ 96 years** |
| 8-char base62 | 62^8 | **218T codes ≈ 5,900 years** |
| Hot working set | 10M links × 120 B | **1.2 GB** |
| Redis across regions | 1.2 GB × 2 replicas × 3 regions | **~7 GB** |
| Redirect egress | 10B × 500 B | **5 TB/day ≈ 58 MB/s avg, 290 MB/s peak** |
| Analytics ingest | 10B × 120 B | **1.2 TB/day** |

<details>
<summary>Show the full payload and code-space math</summary>

**Link record**

```text
short_code 8 B · long_url 300 B avg · owner_id 16 B
created_at 8 B · expires_at 8 B · flags 4 B · title 100 B
────────────────────────────────────────────────────────
Total ≈ 450 B raw · ≈ 220 B compressed
```

**Redirect response**

```text
302 + headers ≈ 500 B on the wire
```

**Code space**

```text
Base62 alphabet: a-z, A-Z, 0-9
7 chars: 62^7 = 3.52 × 10^12 codes
At 100M/day: 3.52T / 100M = 35,200 days ≈ 96 years
8 chars: 62^8 = 2.18 × 10^14 codes ≈ 5,900 years
```

**Cache working set**

```text
Top 1% of daily traffic = 10M links
Redis value: code → long_url + flags + expiry ≈ 120 B
10M × 120 B = 1.2 GB
2 replicas per region × 3 regions ≈ 7 GB total
```

</details>

> [!TIP]
> **Anchor:** 10B redirects/day is about **115,740/s** on average. The stated peak is **500K/s**, about 4.3× the average. Every cache and edge decision should be traced back to that peak.

### 1.3 Why This Storage Split?

| Access pattern | Volume | Latency need | Consistency need |
|---|---:|---|---|
| Resolve code → URL | 500K/s peak | < 5 ms | Read-your-writes in the home region; eventual globally |
| Create link | 5K/s peak | < 200 ms | Uniqueness of code/alias |
| List links by owner | Low | < 500 ms | Eventually consistent OK |
| Click events | 500K/s peak | Fire-and-forget | At-least-once |
| Analytics query | Low | < 1 s | Eventual |

| Layer | Technology | Why |
|---|---|---|
| Link mapping | **DynamoDB** (or Cassandra) | 10B+ keys, single-key lookups, predictable p99, managed multi-region |
| Code allocation | **DynamoDB counter + in-memory blocks** | Atomic increment, no coordination per code |
| Owner metadata | **PostgreSQL** | Relational queries, billing, team ownership |
| Hot redirect cache | **Redis Cluster** | Sub-millisecond reads, TTL, Lua for atomic set-if-absent |
| Click stream | **Kafka** | Durable buffer, decouples redirect from analytics |
| Analytics store | **ClickHouse** | Columnar aggregation over billions of events |
| Raw archive | **S3 + Parquet** | Cheap replay and audit |
| Abuse lists | **Redis + PostgreSQL** | Fast membership checks, durable policy records |

**Why not a single relational database?** A 10B-row table is operable with partitioning, but the redirect path needs multi-region active-active reads and predictable single-digit-millisecond p99 at 500K/s. DynamoDB/Cassandra give that with less custom sharding. PostgreSQL still owns the human-facing metadata because joins and transactions matter there.

<details>
<summary>Show the data model</summary>

**DynamoDB: `links`**

```text
PK: code (S)
Attributes:
  long_url        S
  owner_id        S
  created_at      N   (epoch ms)
  expires_at      N   (epoch ms, 0 = never)
  status          S   (active | disabled | quarantined)
  is_custom       BOOL
  safety_verdict  S   (pending | safe | malicious)
GSI: owner_id + created_at  (list links by owner)
TTL attribute: expires_at   (DynamoDB deletes expired items lazily)
```

**DynamoDB: `code_blocks`**

```text
PK: shard_id (S)
Attributes:
  next_start  N
  block_size  N
  leased_to   S   (KGS instance id)
  lease_until N
```

**PostgreSQL: `link_owners` and `custom_aliases`**

```sql
CREATE TABLE link_owners (
    owner_id      UUID PRIMARY KEY,
    email         CITEXT UNIQUE NOT NULL,
    plan          TEXT NOT NULL DEFAULT 'free',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE custom_aliases (
    alias         TEXT PRIMARY KEY,
    owner_id      UUID NOT NULL REFERENCES link_owners(owner_id),
    code          TEXT NOT NULL,
    reserved_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**ClickHouse: `link_clicks`**

```sql
CREATE TABLE link_clicks (
    code         String,
    clicked_at   DateTime64(3),
    country      LowCardinality(String),
    device       LowCardinality(String),
    referrer     String,
    visitor_hash UInt64,
    date         Date MATERIALIZED toDate(clicked_at)
)
ENGINE = MergeTree()
PARTITION BY date
ORDER BY (code, clicked_at)
TTL clicked_at + INTERVAL 13 MONTH;
```

`visitor_hash` is a salted hash of `(IP, user agent, day)`. It rotates daily, so unique counts are approximate but privacy-preserving.

</details>

### Checkpoint 2 — The Math

<details>
<summary>Why is 7 characters enough, and why reserve an 8th?</summary>

62^7 ≈ 3.52T codes, which is about 96 years at 100M links/day. The 8th character is not needed for capacity; it is reserved for a shard or region prefix if the namespace is ever partitioned. Six characters (57B codes) would run out in about 1.6 years at this rate.

</details>

<details>
<summary>Why does the hot working set fit in 1.2 GB when the 5-year corpus is 82 TB?</summary>

Because only the top 1% of links receive most of the traffic. The cache stores the hot set, not the corpus. The long tail lives in DynamoDB and is fetched on a miss. This is the same skew that makes CDN caching effective.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the write path and the read path, and know why each component is there.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Clients
        B[Browser / App]
        API[Developer API client]
    end

    subgraph Edge
        DNS[GeoDNS]
        CDN[CDN / Edge Workers<br/>hot-link cache + rate limit]
    end

    subgraph Write
        WS[Link Write Service<br/>stateless]
        KGS[Key Generation Service<br/>block allocator]
        PG[(PostgreSQL<br/>owners, aliases, billing)]
    end

    subgraph Read
        RS[Redirect Service<br/>stateless]
        RC[(Redis Cluster<br/>code → URL<br/>TTL 24h)]
    end

    subgraph Durable
        DDB[(DynamoDB<br/>links + code_blocks)]
        K[(Kafka<br/>link-clicks)]
    end

    subgraph Analytics
        F[Flink<br/>enrich + dedup]
        CH[(ClickHouse)]
        S3[(S3 Parquet archive)]
    end

    B -->|GET /abc123| DNS --> CDN
    CDN -->|cache miss| RS
    RS --> RC
    RC -->|miss| DDB
    RS -.->|async click event| K
    API -->|POST /v1/links| WS
    WS --> KGS --> DDB
    WS --> PG
    WS --> DDB
    K --> F --> CH
    F --> S3

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class B,API,DNS,CDN client
    class WS,KGS write
    class PG,RC,DDB,K,CH,S3 storage
    class RS,F read
```

**The redirect returns at `CDN → B` or `RS → B`; everything below Kafka is asynchronous.** The write path and the read path share DynamoDB but never share a request.

### 2.2 Write Path: Allocate Once, Write Once

| Step | What happens | Why | Latency |
|---|---|---|---|
| 1 | Client `POST /v1/links` with `long_url`, optional alias and expiry, and `Idempotency-Key` | Safe retries | — |
| 2 | Validate scheme, length ≤ 2,048, no credentials; check blocklist; validate alias regex | Prevent abuse and bad links | ~5 ms |
| 3 | Custom alias: conditional put on `custom_aliases` and `links` | The only strongly consistent uniqueness check | ~10 ms |
| 4 | Generated code: KGS leases a block of 10,000 codes; the instance serves from memory and refills at 20% remaining | Zero collisions, O(1) per code | ~1 ms |
| 5 | Conditional put on `code` in DynamoDB | Durability and uniqueness | ~20 ms |
| 6 | Populate Redis best effort; return `201` with the short URL | Read-your-writes | ~5 ms |
| 7 | Publish `LinkCreated` for cache warmup and abuse scanning | Async side effects | async |

> [!IMPORTANT]
> The write path can afford 200 ms. The redirect path cannot. That is why the two paths share storage but not request handling.

### 2.3 Read Path: The Hot Path

| Step | What happens | Why |
|---|---|---|
| 1 | Browser requests `https://snip.example/abc123` | — |
| 2 | GeoDNS routes to the nearest PoP; CDN checks its cache | Absorb hot links at the edge |
| 3 | CDN hit → `302` directly; no origin request | Lowest latency |
| 4 | CDN miss → Redirect Service in the same region | Regional isolation |
| 5 | Redirect Service checks a process-local LRU (10K entries, 60 s TTL) | Absorb per-instance hot keys |
| 6 | Redis `GET link:abc123`; hit → URL + status | Sub-millisecond shared cache |
| 7 | Redis miss → DynamoDB `GetItem`, then Redis `SETEX` with 24 h TTL plus ±10% jitter | Source of truth + refill |
| 8 | Status not active or expired → `410 Gone` (or `404` for unknown) | Correct semantics |
| 9 | Return `302` with cache headers; emit click to a bounded queue | Never wait for analytics |

**Latency budget (origin, p99):**

| Step | Budget |
|---|---:|
| TLS + HTTP parse | 8 ms |
| Local LRU lookup | < 0.1 ms |
| Redis lookup | 1.5 ms |
| DynamoDB fallback (1% of requests) | 8 ms |
| Response write | 2 ms |
| **Total (cache hit)** | **~12 ms** |
| **Total (cache miss)** | **~20 ms** |

> [!TIP]
> The redirect path is a cache hierarchy, not a database query. If you find yourself adding a synchronous write, you have left the design.

### 2.4 APIs

#### Create link

```http
POST /v1/links
Authorization: Bearer <token>
Idempotency-Key: 018f3c2e-...
Content-Type: application/json

{
  "long_url": "https://example.com/path?utm_source=newsletter",
  "custom_alias": "launch-2026",
  "expires_at": "2027-01-01T00:00:00Z"
}
```

**Response:** `201 Created` with `Location`, `code`, `short_url`, `long_url`, `created_at`, `expires_at`.
**Errors:** `400` invalid URL, `409` alias taken, `422` destination blocked, `429` rate limited.
**Idempotency:** the key is stored for 24 hours with the response; retries return the original result.

#### Redirect

```http
GET /{code}
```

| Status | Meaning |
|---|---|
| `302` | Active link |
| `404` | Code never existed |
| `410` | Link expired, deleted, or disabled |
| `451` | Blocked for legal reasons |
| `429` | Edge rate limit exceeded |

**Why 302, not 301?** See [3.2](#32-301-vs-302-the-analytics-vs-cache-trade-off).

<details>
<summary>Show the manage and analytics API contracts</summary>

**Manage links**

```http
GET    /v1/links?cursor=<opaque>&limit=50
GET    /v1/links/{code}
PATCH  /v1/links/{code}      { "status": "disabled" }
DELETE /v1/links/{code}
```

**Analytics**

```http
GET /v1/links/{code}/stats?from=2026-11-01&to=2026-12-01&granularity=day
```

```json
{
  "code": "launch-2026",
  "totals": { "clicks": 184203, "unique_visitors": 151882 },
  "series": [
    { "date": "2026-11-01", "clicks": 6120, "unique_visitors": 5044 }
  ],
  "top_referrers": [
    { "referrer": "news.ycombinator.com", "clicks": 22104 }
  ],
  "data_freshness_seconds": 42
}
```

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the redirect path from memory. Where is the first durable read?</summary>

Browser → GeoDNS → CDN → (on miss) Redirect Service → local LRU → Redis → (on miss) DynamoDB.

The first durable read is DynamoDB, and it happens only after both the CDN and Redis miss — roughly 1% of requests.

</details>

<details>
<summary>Why is the local LRU in front of Redis if Redis is already fast?</summary>

Redis is a network hop (~1.5 ms) and a shared dependency. A process-local LRU serves the hottest keys in microseconds and absorbs per-instance hot keys, reducing Redis load and tail latency. The LRU is small (10K entries, 60 s TTL) because its job is to catch the head of the distribution, not to replace Redis.

</details>

<details>
<summary>Why does the write path use a conditional put for custom aliases but not for generated codes?</summary>

Generated codes come from a block-leased counter, so they are unique by construction; a conditional put is still a safety check, but collisions are not expected. Custom aliases are user-chosen and can race across users, so a conditional put is the only authoritative way to pick one winner.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is one of the three hard problems, plus abuse and expiry.

### 3.1 Code Generation Without Collisions or a Bottleneck

| Approach | How | Pros | Cons | Verdict |
|---|---|---|---|---|
| Hash long URL | MD5/SHA-256 → base62 prefix | Deterministic; dedupes identical URLs | Collisions require retry; same URL yields same code (privacy leak); no custom expiry semantics | ❌ Reject |
| Random 7-char code + conditional put | Generate, write, retry on conflict | Simple, no coordination | At 42% namespace utilization, retries explode (birthday paradox); p99 write latency unpredictable | ⚠️ Reject at scale |
| **Counter blocks + base62** | Central counter leases blocks of 10K; each service encodes sequentially | Zero collisions, O(1) per code, no coordination per request | Counter is a dependency; codes are guessable/enumerable | **✅ Choose**, with mitigation |

**Counter block design:**

```text
KGS (3 replicas, leader-elected):
  counter row: next_start = 4,200,000,000
  lease: UPDATE counters SET next_start = next_start + 10000,
         leased_to = :instance, lease_until = now() + 5m
         WHERE shard_id = :s AND next_start = :expected
         RETURNING next_start - 10000 AS block_start

Link Service instance:
  local block [4,199,990,000 .. 4,199,999,999]
  next code = base62(block_start + local_offset++)
  refill when 2,000 codes remain (80% consumed)
```

**Failure handling:**

| Failure | Impact | Mitigation |
|---|---|---|
| KGS unavailable | New links stop after block exhaustion | 10K block ≈ 2 s of runway at 5K writes/s; increase to 100K (20 s) and buffer 2 blocks |
| Instance crash | Up to 10K codes wasted | At 100M/day, 0.01% waste is irrelevant |
| Counter row contention | Write hotspot on one row | Shard the counter 16 ways; 16 × 5K/s is far beyond the write rate |
| Guessable codes | Enumeration and privacy risk | XOR with a secret 48-bit mask before base62; rate-limit enumeration; unlisted mode |

**Custom aliases** are the exception: they use a conditional write on the alias row. Two users racing for the same alias produce exactly one winner (`ConditionalCheckFailedException` → `409`). This is the only place where the write path needs a strong uniqueness guarantee.

> [!WARNING]
> Random codes are fine for a side project and wrong at 100M links/day. At 42% namespace utilization, the birthday paradox turns collision retries into a p99 problem.

### 3.2 301 vs 302: The Analytics-vs-Cache Trade-off

| Property | 301 Permanent | 302 Found | 307 Temporary |
|---|---|---|---|
| Browser caching | Aggressive, often permanent | Normally not cached | Not cached |
| Analytics per click | Lost after first visit | Captured | Captured |
| Destination changeable | No (browser may never ask again) | Yes | Yes |
| Origin load | Lowest | Higher | Higher |
| Method preservation | May rewrite POST to GET | May rewrite | Preserves method |

**Recommendation:** default to **302** with `Cache-Control: private, max-age=0`. Reasons:

1. Analytics is a product requirement; a 301 makes repeat clicks invisible.
2. Abuse response requires the ability to revoke a destination immediately.
3. The origin cost is controllable with CDN caching of the *response* (not the browser), keyed by code, with a 60-second TTL. A CDN hit still counts as a click if the edge emits the analytics event.

Offer `301` only for links explicitly marked `permanent=true` and owned by a trusted plan. Even then, require a confirmation because the decision is effectively irreversible in user browsers.

> [!NOTE]
> **Interview lens:** 301 vs 302 is a product decision, not an HTTP trivia question. It trades analytics and revocability against origin load. The right default depends on the business model.

### 3.3 Surviving 500K Redirects/Second

The read path is a cache hierarchy with four levels:

```text
Browser (private cache, seconds)
  → CDN edge (public cache, 60s + SWR)
    → Redis Cluster (24h, jittered)
      → DynamoDB (source of truth)
```

**Sizing the Redis tier:**

```text
Peak 500K reads/s. One Redis node handles ~100K–150K simple GETs/s
at sub-millisecond latency (p99 ~1 ms) with pipelining and 6 threads.
500K / 120K = ~5 nodes minimum; deploy 12 (3 shards × 4 replicas)
for headroom and AZ failure tolerance.
```

**Hot-key problem:** a celebrity posts one short link and 50K users/second hit it. Redis Cluster hashes by key, so all traffic lands on one shard. Mitigations:

1. **CDN absorbs it first.** A 60-second TTL on a link receiving 50K/s means the origin sees ~1 request/second per PoP.
2. **Local LRU in the redirect service.** 10K entries per instance; a hot code is served from process memory after the first miss.
3. **Key replication.** For codes above a threshold, write `link:abc123:r0..r9` and have the client pick a replica at random. This spreads load across shards at the cost of 10× cache writes for hot keys only.
4. **Request coalescing.** Use a per-key single-flight map so 1,000 concurrent misses produce one DynamoDB read, not 1,000.

**Cache stampede after Redis restart:** TTLs include ±10% jitter; refill is single-flighted; DynamoDB is provisioned to absorb a 10× read spike for 60 seconds. Without jitter, a fleet of 10M keys expiring together can take down the origin.

> [!WARNING]
> A single Redis cluster is not a hot-key plan. The CDN, local LRU, key replication, and single-flight are what keep one viral link from melting one shard.

### 3.4 Abuse, Safety, and Link Rot

A shortener is an abuse magnet: phishing, malware, spam, and evasion. Controls, in order of application:

| Control | When | Action |
|---|---|---|
| Scheme/length validation | Create | Reject `javascript:`, `data:`, credentials, > 2,048 chars |
| Blocklist (domains, hashes) | Create | Reject known-malicious destinations |
| Rate limit per account/IP | Create + redirect | 60 creates/min free, 10K/min enterprise |
| Async Safe Browsing lookup | Within 5 min of create | Quarantine (`status=quarantined`) and return `451` |
| Click velocity anomaly | Streaming | Flag links with > 10K clicks/min from one ASN |
| User reports | Continuous | Human review queue, temporary suspension |
| Destination re-check | Daily for top 1% links | Catch domains that turn malicious after creation |

**Quarantine semantics:** a quarantined link returns `451` rather than `404`, so the owner can appeal and the status is auditable. The redirect path checks a `status` byte from cache, so quarantine takes effect within one TTL (≤ 60 seconds at the edge).

**Link rot:** destinations disappear. A daily crawler samples 1% of links older than 30 days and records HTTP status. Owners see a "broken destination" badge. This is a product differentiator and cheap to run.

> [!CAUTION]
> A shortener without quarantine, rate limits, and re-scanning is a phishing platform with a nice API. Abuse is a first-class requirement, not a later hardening pass.

### 3.5 Expiry: TTL Is Storage Hygiene, Not Correctness

DynamoDB TTL deletes expired items lazily — up to 48 hours after the expiry timestamp. If the redirect path trusts TTL alone, an expired link can keep redirecting for two days.

**Correct design:**

1. Store `expires_at` as absolute epoch milliseconds.
2. Check `expires_at` in the redirect service on every cache miss and on every cache fill.
3. Use TTL only to reclaim storage.
4. Allow a 60-second grace window for clock skew; evaluate at the origin, not the edge.

> [!IMPORTANT]
> TTL is storage hygiene. The redirect path is the correctness mechanism. This is the kind of distinction a principal candidate is expected to make.

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why does the counter use blocks instead of incrementing per code?</summary>

A per-code increment makes the counter a synchronous dependency on every create and a throughput bottleneck. A block lease amortizes one counter write over 10,000 codes, so each instance can allocate from memory. The cost is wasted codes on a crash, which is negligible at 100M links/day.

</details>

<details>
<summary>A hot link gets 50K redirects/s. Walk through the four layers that protect the origin.</summary>

1. CDN caches the `302` for 60 seconds, so each PoP makes about one origin request per second.
2. The redirect service's local LRU serves the code from process memory after the first miss.
3. Redis key replication spreads the hot key across shards (`link:abc123:r0..r9`).
4. Single-flight coalesces concurrent misses into one DynamoDB read.

</details>

<details>
<summary>Why is a 301 dangerous for a link shortener?</summary>

A 301 is cached aggressively, often permanently, by browsers. Repeat clicks become invisible to analytics, and the destination cannot be changed or revoked quickly. For a product whose value includes analytics and abuse response, 302 is the safer default.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | CDN/edge | Cost at 10B/day; cache hit ratio | Tiered pricing, 60 s TTL, edge analytics |
| 2 | Redis Cluster | ~120K ops/s per node; hot shards | 12+ nodes, local LRU, key replication |
| 3 | DynamoDB | Partition throughput on hot codes | On-demand capacity, DAX if needed |
| 4 | Kafka | 500K events/s ingress | Batch at the client, compress, 24+ partitions |
| 5 | KGS counter | Single-row write contention | 16 counter shards, 100K blocks |
| 6 | ClickHouse | Merge throughput at 10B rows/day | Hourly/daily rollups, 13-month TTL |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Redis node down | Replica promoted; brief latency spike | Client errors, latency p99 | Failover to replica; circuit breaker; local LRU absorbs hot keys | Slightly slower redirects |
| Redis shard down (all replicas) | ~33% of keys miss cache | Client errors, p99 | Fall back to DynamoDB; shed non-critical traffic | Slower redirects |
| Entire Redis region down | Latency rises to 8–15 ms | Regional health check | Serve from DynamoDB with concurrency limit; shed non-critical traffic | Slower, but working |
| DynamoDB regional outage | Cache misses fail | 5xx rate | Serve cached links; return 503 for uncached; fail over reads to replica region | Some links fail |
| KGS down | New links stop after block exhaustion | Write 5xx | Pre-leased blocks give ~2 s at 10K blocks, ~20 s at 100K; degrade to read-only | Creates fail, redirects work |
| Kafka down | Analytics delayed | Consumer lag | Buffer in memory/disk for 5 min; drop with a counter after that | Analytics stale |
| CDN misconfiguration | Origin sees 10× traffic | Origin QPS spike | Autoscale redirect service; tighten TTLs; serve stale | Slower redirects |
| Alias race | Two owners think they own an alias | 409 rate | Conditional write is authoritative; loser retries | One owner gets 409 |
| Clock skew | Expiry evaluated early/late | Expiry mismatch | Store absolute epoch ms; evaluate at origin; 60 s grace | Rare early/late expiry |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Create → redirect | Read-your-writes in the home region; eventual globally | Write-through to Redis; DynamoDB global tables replicate asynchronously. For global read-your-writes, route the first redirect to the home region or pay for a globally consistent store. |
| Custom alias uniqueness | Linearizable | Conditional write on the alias key |
| Disable/delete | Bounded staleness ≤ 60 s | Edge cache TTL; emergency purge API for abuse |
| Analytics | Eventual, at-least-once | Dedup by event ID in Flink; 0.1% overcount acceptable |
| Owner link list | Eventual | GSI lag; acceptable for dashboards |

### Degraded Modes

1. **Read-only mode:** if writes fail, redirects continue. Creation returns 503 with `Retry-After`.
2. **Analytics-off mode:** if Kafka is unavailable, the redirect path drops events and increments a counter. Never block a redirect on analytics.
3. **Safety-scan backlog:** links stay `pending` but are served for 5 minutes, then quarantined if the scan has not completed. This bounds abuse exposure without making the create path synchronous.

---

## At 10× Scale

At 1B new links/day and 100B redirects/day:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Code space | 7 chars lasts ~9.6 years at 1B/day | Start issuing 8-char codes; keep 7-char resolution |
| Hot working set | 100M hot links × 120 B ≈ 12 GB | Larger Redis tier; regional partitioning; tiered cache |
| CDN egress | 100B × 500 B = 50 TB/day | Negotiate committed spend; optimize response size; edge analytics |
| Kafka ingress | ~1.16M clicks/s | More partitions; compress; sample non-billing events |
| ClickHouse merges | 100B rows/day | Stronger rollups; TTL; separate billing from reporting |
| KGS leases | 50K writes/s | Larger blocks; more counter shards; regional KGS |
| Alias uniqueness | Cross-region races | Home-region ownership per alias namespace |

> [!IMPORTANT]
> At 10×, the first bottleneck is **CDN cost**, not DynamoDB. The second is the hot working set. Principal candidates name the economic bottleneck before the technical one.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Default to 301 | Loses repeat-click analytics and fast revocation | Default to 302; 301 only for trusted permanent links |
| Random 7-char codes | Collision retries explode at scale | Block-leased counters |
| One relational database | 10B rows plus 500K/s reads is the wrong shape | DynamoDB/Cassandra for links; PostgreSQL for metadata |
| Synchronous analytics write | Adds durable storage latency to the redirect | Kafka + Flink + ClickHouse |
| Trusting a custom alias check | Two users can race | Conditional put; one winner |
| Treating TTL as expiry correctness | DynamoDB TTL can lag by 48 hours | Check `expires_at` on the read path |
| One Redis cluster for hot keys | A viral link melts one shard | CDN, local LRU, key replication, single-flight |
| Skipping abuse controls | The product becomes a phishing platform | Quarantine, rate limits, re-scanning |

### Spot the Mistake

> A candidate uses random 7-character codes and retries on collision at 100M links/day. What happens?

<details>
<summary>Answer</summary>

At 42% namespace utilization, the birthday paradox makes collisions common. Retries increase write latency and make p99 unpredictable; at peak, the retry storm becomes a self-inflicted load spike. The fix is a block-leased counter: one counter write per 10,000 codes, zero collisions.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| 7-character codes | 6 or 8 characters | 96 years of headroom; 8th reserved for sharding | Namespace partitioning becomes necessary |
| Block-leased counter | Random code + retry | Zero collisions, O(1) per code | Write volume is tiny and simplicity dominates |
| XOR mask | Plain sequential codes | Prevents trivial enumeration | Links are explicitly public |
| 302 default | 301 permanent | Analytics and revocability | The product does not need click analytics |
| Redis + local LRU | Redis only | Absorbs per-instance hot keys and tail latency | Working set is small and uniform |
| DynamoDB for links | PostgreSQL | Multi-region, predictable p99 at 500K/s | Scale is small and joins matter more |
| Async analytics | Synchronous click write | Protects the redirect SLA | Billing requires synchronous confirmation |
| CDN 60 s TTL | No edge cache | Absorbs hot links and lowers origin load | Revocation must be instant everywhere |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and scale | Do you separate redirect, create, and analytics SLAs? |
| 5–10 | Estimate QPS, storage, code space | Can you do back-of-envelope math? |
| 10–20 | Draw the write and read paths | Is the redirect path synchronous? |
| 20–30 | Deep dive: code allocation | Do you understand block leasing and failure modes? |
| 30–38 | Deep dive: hot keys and caching | Can you protect the origin from one viral link? |
| 38–43 | Failure modes, abuse, expiry | Do you know what the user sees? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses scale | States QPS and SLAs | Separates redirect/create/analytics, names out-of-scope |
| Design | Boxes without flows | Correct write/read paths | Explains why each component exists |
| Depth | Random codes or one cache | Block counter + Redis | Names crash waste, hot keys, stampede, expiry |
| Communication | Jumps to tools | Structured | Leads with the key insight and returns to it |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "Three SLAs: redirect <20 ms, create <200 ms, analytics <5 min. I will optimize the redirect first."
2. **Scale:** 100M writes/day ≈ 1,157/s, 5K/s peak; 10B reads/day ≈ 115,740/s, 500K/s peak.
3. **Codes:** 7-char base62, block-leased counter, XOR mask, custom aliases via conditional put.
4. **Write path:** validate → allocate → conditional put → Redis warmup → 201.
5. **Read path:** GeoDNS → CDN → local LRU → Redis → DynamoDB; 302.
6. **Hot keys:** CDN, local LRU, key replication, single-flight.
7. **Analytics:** async Kafka → Flink → ClickHouse.
8. **Failure:** Redis shard → DynamoDB fallback; KGS down → block runway; TTL is not expiry.
9. **Close:** "Cache the redirect, lease the codes, count asynchronously."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How would you support 10 million custom domains?

<details>
<summary>Model answer</summary>

Add a `domains` table with DNS verification (TXT record), per-domain TLS via ACME/Let's Encrypt, and make the lookup key `(domain_id, code)` instead of `code`. The CDN uses SNI to select the certificate; the redirect service resolves the domain to a tenant before the code lookup. Cache keys become `link:{domain_id}:{code}`. The hard parts are certificate issuance rate limits and domain takeover prevention, not storage.

**What earns the point:** recognizing that the code namespace becomes per-domain, and that TLS/domain verification is the operational bottleneck.

</details>

### Q2. How do you prevent someone from enumerating all links?

<details>
<summary>Model answer</summary>

Three layers: XOR the sequential counter with a secret 48-bit mask before base62 encoding, so codes are non-sequential but still unique; rate-limit redirects per IP/ASN with a token bucket at the edge; and add an unlisted mode where the link requires a signed query parameter. Enumeration is a business risk (competitive intelligence, privacy), not just a security one.

**What earns the point:** the XOR mask preserves uniqueness while removing trivial neighbors; rate limits alone are not enough.

</details>

### Q3. What happens if two regions create the same custom alias at the same time?

<details>
<summary>Model answer</summary>

Custom aliases are owned by a home region determined by the owner's account. Cross-region creation is routed to that region, so there is a single writer per alias namespace. If you insist on active-active writes, use a globally replicated conditional write (DynamoDB global tables do not support this natively) or a consensus layer like Spanner — both add latency. The simpler answer is to partition ownership.

**What earns the point:** choosing single-writer ownership over cross-region consensus when the product allows it.

</details>

### Q4. How would you migrate from 7-character to 8-character codes?

<details>
<summary>Model answer</summary>

Codes are opaque strings, so the resolver does not care about length. Start issuing 8-character codes for new links while continuing to resolve 7-character ones. No migration of existing rows is needed. The only constraint is that a new 8-character code must not collide with an existing 7-character code — impossible if the alphabets are disjoint by length, which they are.

**What earns the point:** no data migration; the namespace is length-aware by construction.

</details>

### Q5. How do you count unique visitors accurately without storing PII?

<details>
<summary>Model answer</summary>

Compute `HMAC(secret_day, IP || user_agent || accept_language)` at the edge, truncate to 64 bits, and send only the hash. Rotate the secret daily so the hash cannot be used to track a user across days. Count distinct hashes per link per day in ClickHouse (`uniqExact` for small cardinalities, HLL for large). This is GDPR-friendly and accurate to within the hash collision rate.

**What earns the point:** rotating the salt daily; without rotation, the hash becomes a stable identifier.

</details>

---

## Flashcards

<details>
<summary>Why 7-character codes?</summary>

62^7 ≈ 3.52T codes, about 96 years at 100M links/day. Six characters would run out in about 1.6 years; eight are unnecessary but reserved for sharding.
</details>

<details>
<summary>Why block-leased counters instead of random codes?</summary>

Random codes collide; at 42% namespace utilization, retries explode. A counter leases 10,000 codes at a time, so each instance allocates from memory with zero collisions and one counter write per block.
</details>

<details>
<summary>Why XOR the counter with a secret mask?</summary>

Sequential codes are trivially enumerable. XOR with a secret 48-bit mask preserves uniqueness but makes neighbors non-sequential. Rate limits and unlisted mode add defense in depth.
</details>

<details>
<summary>Why 302 instead of 301?</summary>

301 is cached aggressively by browsers, so repeat clicks disappear from analytics and the destination cannot be revoked quickly. 302 keeps analytics and revocation; CDN caching controls origin load.
</details>

<details>
<summary>Why a local LRU in front of Redis?</summary>

It serves the hottest keys in microseconds and absorbs per-instance hot keys, reducing Redis load and tail latency. Redis remains the shared cache.
</details>

<details>
<summary>How do you protect against a viral link?</summary>

CDN absorbs it first, the local LRU serves it from process memory, key replication spreads it across Redis shards, and single-flight coalesces concurrent misses into one DynamoDB read.
</details>

<details>
<summary>Why async analytics?</summary>

A synchronous click write would add durable-storage latency to the redirect path. Kafka buffers the event; Flink and ClickHouse process it later. The redirect never waits.
</details>

<details>
<summary>What happens when a Redis shard dies?</summary>

About 8% of redirects miss cache and fall back to DynamoDB. A circuit breaker protects DynamoDB, and the local LRU absorbs hot keys. Users see slightly slower redirects, not errors.
</details>

<details>
<summary>Does DynamoDB TTL enforce expiry?</summary>

No. TTL deletes lazily, up to 48 hours late. The redirect path must check `expires_at` on every miss and cache fill. TTL is storage hygiene, not correctness.
</details>

<details>
<summary>Why does a custom alias need a conditional write?</summary>

Two users can race for the same alias. A conditional put on the alias key produces exactly one winner; the loser gets a 409. Generated codes do not need this because the counter guarantees uniqueness.
</details>

<details>
<summary>How do you prevent link enumeration?</summary>

XOR the counter with a secret mask before base62, rate-limit redirects per IP/ASN, and support unlisted links behind a signed parameter. Enumeration is a business risk, not just a security one.
</details>

<details>
<summary>What breaks first at 10×?</summary>

CDN egress cost, then the hot working set. Code space is still fine at 1B links/day for ~9.6 years, but 8-character codes are the safer choice.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Codes | 7-char base62 from block-leased counters | **3.52T codes ≈ 96 years** |
| Write path | Validate → allocate → conditional put → Redis warmup | **< 200 ms** |
| Read path | GeoDNS → CDN → local LRU → Redis → DynamoDB | **< 20 ms edge** |
| Cache | 1.2 GB hot set; 24 h TTL ±10% jitter | **~7 GB across 3 regions** |
| Hot keys | CDN + local LRU + key replication + single-flight | **50K/s per link** |
| Analytics | Kafka → Flink → ClickHouse | **< 5 min fresh** |
| Expiry | Check `expires_at`; TTL only reclaims storage | **TTL can lag 48 h** |
| Abuse | Quarantine, rate limits, re-scanning | **≤ 60 s to 451** |

**The one sentence:** *Cache the redirect, lease the codes, count asynchronously.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Base62** | Alphabet of `a-z`, `A-Z`, `0-9`; 62 symbols per character |
| **KGS** | Key Generation Service; leases blocks of codes to write instances |
| **LRU** | Least-recently-used cache; here, a small process-local hot-key cache |
| **TTL** | Time to live; a storage expiry hint, not a correctness guarantee |
| **SWR** | `stale-while-revalidate`; serve stale while refreshing in the background |
| **GSI** | DynamoDB global secondary index |
| **Conditional put** | A write that succeeds only if a condition holds; used for alias uniqueness |
| **Hot key** | A key receiving a disproportionate share of traffic |
| **Single-flight** | Coalescing concurrent misses for the same key into one backend read |
| **301 / 302** | Permanent vs temporary redirect; 301 is cached aggressively by browsers |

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

- [Ad click aggregator](ad-click-aggregator.md) — the streaming counterpart: exactly-once counting and rollups
- [Rate limiter](rate-limiter.md) — edge throttling and overload protection
- [Redis deep dive](../../technologies/redis/README.md) — cache semantics, eviction, hot keys, failure modes
- [DynamoDB deep dive](../../technologies/dynamodb/README.md) — partitioning, adaptive capacity, TTL, global tables
- [Kafka deep dive](../../technologies/kafka/README.md) — durable buffering and consumer lag
- [ClickHouse deep dive](../../technologies/clickhouse/README.md) — columnar aggregation and rollups
- [Batch vs streaming](../trade-offs/batch-vs-streaming.md) — when the async pipeline is worth the complexity

---

*Calibrated to: Principal Engineer interview at Google / Meta / Amazon — handles 100M+ users, references real failure modes, no single point of failure.*

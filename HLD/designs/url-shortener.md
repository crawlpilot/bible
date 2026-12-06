# HLD: URL Shortener

**Design Target:** Principal Engineer bar — Google / Meta / Amazon  
**Scale:** 100M new links/day, 10B redirects/day, 100:1 read/write ratio  
**Framework:** RESHADED

---

## Table of Contents

1. [Requirements](#1-requirements)
2. [Estimation](#2-estimation)
3. [Storage Strategy](#3-storage-strategy)
4. [High-Level Design](#4-high-level-design)
5. [API Contracts](#5-api-contracts)
6. [Detail Deep Dives](#6-detail-deep-dives)
7. [Evaluate — Bottlenecks & Failure Modes](#7-evaluate--bottlenecks--failure-modes)
8. [Distinctive Features](#8-distinctive-features)
9. [Follow-Up Interviewer Questions](#9-follow-up-interviewer-questions)
10. [60-Second Summary](#10-60-second-summary)

---

## 1. Requirements

### Functional

| # | Requirement |
|---|-------------|
| F1 | Create a short link from a long URL; optionally supply a custom alias |
| F2 | Redirect a short code to its destination with a single HTTP round trip |
| F3 | Support expiration (absolute date or TTL) and manual deletion |
| F4 | Per-link click analytics: total clicks, unique visitors, referrer, country, device class |
| F5 | Link owners can list, disable, and inspect their links |
| F6 | Abuse controls: blocklist, malware scanning, rate limits, reporting |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Redirect latency | p99 < 20 ms at edge, < 50 ms origin |
| NF2 | Redirect availability | 99.99% (52 min downtime/year) |
| NF3 | Create availability | 99.95%; brief degradation acceptable |
| NF4 | Read/write ratio | ~100:1 |
| NF5 | Durability | A created link is never lost once acknowledged |
| NF6 | Analytics freshness | < 5 minutes, eventual accuracy acceptable |
| NF7 | Global | Redirects served from the nearest region; creates home-region |
| NF8 | Retention | Links retained until expiry; analytics 13 months |

### Out of Scope

- Full marketing analytics (funnels, attribution modelling)
- Billing and subscription management
- Link-in-bio pages and QR-code rendering
- Bot detection beyond basic abuse controls

### The Key Insight

A URL shortener looks trivial because the data model is one row. The interview is won or lost on three things: **how codes are generated without collision or coordination**, **how 500K redirects/second stay under 20 ms**, and **how analytics are captured without putting a write on the redirect hot path**.

---

## 2. Estimation

### Traffic

```
New links:      100M/day  = 1,157 writes/s average; 5,000/s peak (4x)
Redirects:      10B/day   = 115,740 reads/s average; 500,000/s peak (4.3x)
Read:write:     ~100:1
```

### Payload Sizes

```
Link record: short_code 8B, long_url 300B avg, owner_id 16B,
             created_at 8B, expires_at 8B, flags 4B, title 100B
             ≈ 450B raw; ~220B compressed
Redirect response: 302 + headers ≈ 500B on the wire
```

### Storage

```
Link metadata:  100M × 450B           = 45 GB/day
Annual:         45 GB × 365           = 16.4 TB/year
5-year corpus:  ~82 TB (before compression; ~40 TB compressed)
```

At 10B redirects/day, the `short_code` space must not run out:

```
Base62 alphabet (a-z, A-Z, 0-9)
7 chars: 62^7 = 3.52 × 10^12 codes
At 100M/day: 35,000 days ≈ 96 years
8 chars: 2.18 × 10^14 codes ≈ 5,900 years
```

**Decision:** 7-character codes, with an 8th character reserved for shard/region prefixes if the namespace is ever partitioned. Do not use 6 characters (57B codes) for a greenfield service at this scale — the headroom costs nothing.

### Cache Working Set

```
Hot links (top 1% of daily traffic): 10M links
Redis value: code → long_url + flags + expiry ≈ 120B
Working set: 10M × 120B ≈ 1.2 GB
With 2 replicas per region: ~7 GB across 3 regions
```

The entire hot working set fits in memory. This is the design's central lever: **the redirect path should almost never touch durable storage**.

### Bandwidth

```
Redirect egress: 10B × 500B = 5 TB/day ≈ 58 MB/s average, ~290 MB/s peak
Analytics ingest: 10B events × 120B = 1.2 TB/day
```

---

## 3. Storage Strategy

### Access Patterns

| Operation | Volume | Latency Need | Consistency Need |
|---|---:|---|---|
| Resolve code → URL | 500K/s peak | < 5 ms | Read-your-writes after create |
| Create link | 5K/s peak | < 200 ms | Uniqueness of code/alias |
| List links by owner | Low | < 500 ms | Eventually consistent OK |
| Click events | 500K/s peak | Fire-and-forget | At-least-once |
| Analytics query | Low | < 1 s | Eventual |

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Link mapping | DynamoDB (or Cassandra) | 10B+ keys, single-key lookups, predictable p99, managed multi-region |
| Code allocation | DynamoDB counter table + in-memory blocks | Atomic increment, no coordination per code |
| Owner/link metadata | PostgreSQL | Relational queries, billing, team ownership |
| Hot redirect cache | Redis Cluster | Sub-millisecond reads, TTL, Lua for atomic set-if-absent |
| Click stream | Kafka | Durable buffer, decouples redirect from analytics |
| Analytics store | ClickHouse | Columnar aggregation over billions of events |
| Raw archive | S3 + Parquet | Cheap replay and audit |
| Abuse lists | Redis + PostgreSQL | Fast membership checks, durable policy records |

**Why not a single relational database?** A 10B-row table is operable with partitioning, but the redirect path needs multi-region active-active reads and predictable single-digit-millisecond p99 at 500K/s. DynamoDB/Cassandra give that with less custom sharding. PostgreSQL still owns the human-facing metadata because joins and transactions matter there.

### Data Model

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

**PostgreSQL: `link_owners`**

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
    code        String,
    clicked_at  DateTime64(3),
    country     LowCardinality(String),
    device      LowCardinality(String),
    referrer    String,
    visitor_hash UInt64,
    date        Date MATERIALIZED toDate(clicked_at)
)
ENGINE = MergeTree()
PARTITION BY date
ORDER BY (code, clicked_at)
TTL clicked_at + INTERVAL 13 MONTH;
```

`visitor_hash` is a salted hash of (IP, user agent, day). It rotates daily, so unique counts are approximate but privacy-preserving.

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
    subgraph Clients
        B[Browser / App]
        API[Developer API Client]
    end

    subgraph Edge
        DNS[GeoDNS]
        CDN[CDN / Edge Workers<br/>hot-link cache + rate limit]
    end

    subgraph Write Path
        WS[Link Write Service<br/>stateless]
        KGS[Key Generation Service<br/>block allocator]
        PG[(PostgreSQL<br/>owners, aliases, billing)]
    end

    subgraph Read Path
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
```

### Write Flow

```text
1. Client POSTs /v1/links with long_url, optional alias, optional expires_at,
   and an Idempotency-Key header.
2. Write Service validates:
   a. URL scheme is http/https, length ≤ 2,048, no credentials in URL.
   b. Destination is not on the blocklist; submit to Safe Browsing asynchronously.
   c. Custom alias matches [a-zA-Z0-9_-]{4,32} and is not reserved.
3. Code allocation:
   a. If custom alias: conditional put on custom_aliases and links
      (attribute_not_exists) — the only strongly consistent uniqueness check.
   b. Else: KGS hands out a block of 10,000 codes to this instance;
      the instance serves codes from memory and refills at 20% remaining.
4. Write the link row to DynamoDB with a conditional put on code.
5. Populate Redis (best effort) and return 201 with the short URL.
6. Publish a LinkCreated event for cache warmup and abuse scanning.
```

### Read Flow (the hot path)

```text
1. Browser requests https://snip.example/abc123.
2. GeoDNS routes to the nearest PoP. CDN edge checks its cache:
   - Hit (hot links): return 302 directly. No origin request.
   - Miss: forward to Redirect Service in the same region.
3. Redirect Service checks a process-local LRU (10K entries, 60s TTL).
4. On miss, Redis GET link:abc123:
   - Hit: return URL + status.
   - Miss: DynamoDB GetItem, then Redis SETEX with 24h TTL plus ±10% jitter.
5. If status != active or expired: return 410 Gone (or 404 for unknown).
6. Return 302 with Cache-Control: private, max-age=0 for user-specific links;
   public, max-age=60, stale-while-revalidate=300 for anonymous links.
7. Emit a click event to a bounded in-memory queue; a background thread
   batches events to Kafka. The redirect never waits for Kafka.
```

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

---

## 5. API Contracts

### Create Link

```http
POST /v1/links
Authorization: Bearer <token>
Idempotency-Key: 018f3c2e-...
Content-Type: application/json

{
  "long_url": "https://example.com/path?utm_source=newsletter",
  "custom_alias": "launch-2026",        // optional
  "expires_at": "2027-01-01T00:00:00Z"  // optional
}
```

```http
201 Created
Location: https://snip.example/launch-2026

{
  "code": "launch-2026",
  "short_url": "https://snip.example/launch-2026",
  "long_url": "https://example.com/path?utm_source=newsletter",
  "created_at": "2026-12-06T10:00:00Z",
  "expires_at": "2027-01-01T00:00:00Z",
  "qr_url": "https://snip.example/launch-2026.qr"
}
```

Errors: `400` invalid URL, `409` alias taken, `422` destination blocked, `429` rate limited.

**Idempotency:** the `Idempotency-Key` is stored for 24 hours with the response. Retries return the original result instead of creating a second code.

### Redirect

```http
GET /{code}
```

```http
302 Found
Location: https://example.com/path?utm_source=newsletter
Cache-Control: private, max-age=0
X-Link-Status: active
```

| Status | Meaning |
|---|---|
| `302` | Active link |
| `404` | Code never existed |
| `410` | Link expired, deleted, or disabled |
| `451` | Blocked for legal reasons |
| `429` | Edge rate limit exceeded |

**Why 302, not 301?** See §6.2.

### Manage Links

```http
GET    /v1/links?cursor=<opaque>&limit=50
GET    /v1/links/{code}
PATCH  /v1/links/{code}      { "status": "disabled" }
DELETE /v1/links/{code}
```

### Analytics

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
  "top_referrers": [ { "referrer": "news.ycombinator.com", "clicks": 22104 } ],
  "data_freshness_seconds": 42
}
```

---

## 6. Detail Deep Dives

### 6.1 Code Generation Without Collisions or a Bottleneck

Three candidate designs:

| Approach | How | Pros | Cons | Verdict |
|---|---|---|---|---|
| Hash long URL (MD5/SHA-256 → base62 prefix) | Deterministic | Dedupes identical URLs | Collisions require retry; same URL yields same code (privacy leak); no custom expiry semantics | Reject |
| Random 7-char code + conditional put | Generate, write, retry on conflict | Simple, no coordination | At 42% namespace utilization, retries explode (birthday paradox); p99 write latency unpredictable | Reject at scale |
| **Counter blocks + base62** | Central counter leases blocks of 10K; each service encodes sequentially | Zero collisions, O(1) per code, no coordination per request | Counter is a dependency; codes are guessable/enumerable | **Choose**, with mitigation |

**Counter block design:**

```text
KGS (3 replicas, leader-elected):
  counter table row: next_start = 4,200,000,000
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

- KGS unavailable: each instance holds a 10K block, which at 5K writes/s cluster-wide is ~2 seconds of runway. Increase block size to 100K (20 seconds) and keep 2 blocks buffered per instance.
- Instance crash: up to 10K codes are wasted. At 100M/day, wasting 0.01% is irrelevant.
- Counter row contention: shard the counter 16 ways; each shard leases blocks independently. 16 × 5K/s is far beyond the write rate.

**Guessability:** sequential codes let an attacker enumerate links. Mitigations: (a) XOR the counter with a secret 48-bit mask before base62 encoding (reversible only with the secret, preserves uniqueness); (b) rate-limit enumeration per IP and per API key; (c) keep unlisted links behind a `visibility=unlisted` flag and require an additional token. Option (a) is the principal-level answer: it keeps collision-free allocation while removing trivially guessable neighbors.

**Custom aliases** are the exception: they use a conditional write on the alias row. Two users racing for the same alias produce exactly one winner (`ConditionalCheckFailedException` → 409). This is the only place where the write path needs a strong uniqueness guarantee.

### 6.2 301 vs 302: The Analytics-vs-Cache Trade-off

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

### 6.3 Surviving 500K Redirects/Second

The read path is a cache hierarchy with four levels:

```text
Browser (private cache, seconds)
  → CDN edge (public cache, 60s + SWR)
    → Redis Cluster (24h, jittered)
      → DynamoDB (source of truth)
```

Sizing the Redis tier:

```
Peak 500K reads/s. One Redis node handles ~100K–150K simple GETs/s
at sub-millisecond latency (p99 ~1 ms) with pipelining and 6 threads.
500K / 120K = ~5 nodes minimum; deploy 12 (3 shards × 4 replicas)
for headroom and AZ failure tolerance.
```

**Hot-key problem:** a celebrity posts one short link and 50K users/second hit it. Redis Cluster hashes by key, so all traffic lands on one shard. Mitigations:

1. **CDN absorbs it first.** A 60-second TTL on a link receiving 50K/s means the origin sees ~1 request/second per PoP.
2. **Local LRU in the redirect service.** 10K entries per instance; a hot code is served from process memory after the first miss.
3. **Key replication.** For codes above a threshold (detected by a stream-processor watching click counts), write `link:abc123:r0..r9` and have the client pick a replica at random. This spreads load across shards at the cost of 10× cache writes for hot keys only.
4. **Request coalescing.** Use a per-key single-flight map so 1,000 concurrent misses produce one DynamoDB read, not 1,000.

**Cache stampede after Redis restart:** TTLs include ±10% jitter; refill is single-flighted; DynamoDB is provisioned to absorb a 10× read spike for 60 seconds. Without jitter, a fleet of 10M keys expiring together can take down the origin.

### 6.4 Abuse, Safety, and Link Rot

A shortener is an abuse magnet: phishing, malware, spam, and evasion. Controls, in order of application:

| Control | When | Action |
|---|---|---|
| Scheme/length validation | Create | Reject `javascript:`, `data:`, credentials, > 2,048 chars |
| Blocklist (domains, hashes) | Create | Reject known-malicious destinations |
| Rate limit per account/IP | Create + redirect | 60 creates/min free, 10K/min enterprise |
| Async Safe Browsing lookup | Within 5 min of create | Quarantine (`status=quarantined`) and return 451 |
| Click velocity anomaly | Streaming | Flag links with > 10K clicks/min from one ASN |
| User reports | Continuous | Human review queue, temporary suspension |
| Destination re-check | Daily for top 1% links | Catch domains that turn malicious after creation |

**Quarantine semantics:** a quarantined link returns `451` rather than `404`, so the owner can appeal and the status is auditable. The redirect path checks a `status` byte from cache, so quarantine takes effect within one TTL (≤ 60 seconds at the edge).

**Link rot:** destinations disappear. A daily crawler samples 1% of links older than 30 days and records HTTP status. Owners see a "broken destination" badge. This is a product differentiator and cheap to run.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | CDN/edge | Cost at 10B/day; cache hit ratio | Tiered pricing, 60s TTL, edge analytics |
| 2 | Redis Cluster | ~120K ops/s per node; hot shards | 12+ nodes, local LRU, key replication |
| 3 | DynamoDB | Partition throughput on hot codes | On-demand capacity, DAX if needed |
| 4 | Kafka | 500K events/s ingress | Batch at the client, compress, 24 partitions |
| 5 | KGS counter | Single-row write contention | 16 counter shards, 100K blocks |
| 6 | ClickHouse | Merge throughput at 10B rows/day | Hourly/daily rollups, 13-month TTL |

### Failure Modes

| Failure | Impact | Detection | Behavior |
|---|---|---|---|
| Redis shard down | 8% of redirects miss cache | Client errors, latency p99 | Fall back to DynamoDB; circuit breaker; local LRU absorbs hot keys |
| Entire Redis region down | Latency rises to 8–15 ms | Regional health check | Serve from DynamoDB with concurrency limit; shed non-critical traffic |
| DynamoDB regional outage | Cache misses fail | 5xx rate | Serve cached links; return 503 for uncached; fail over reads to replica region |
| KGS down | New links stop after block exhaustion | Write 5xx | Pre-leased blocks give 20s; degrade to read-only mode and alert |
| Kafka down | Analytics delayed | Consumer lag alarm | Buffer in memory/disk for 5 min; drop with a counter after that |
| CDN misconfiguration | Origin sees 10× traffic | Origin QPS spike | Autoscale redirect service; tighten TTLs; serve stale |
| Alias race | Two owners think they own alias | 409 rate | Conditional write is authoritative; loser retries |
| Clock skew | Expiry evaluated early/late | Expiry mismatch | Store absolute epoch ms; evaluate at origin; 60s grace |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Create → redirect | Read-your-writes | Write-through to Redis; if Redis fails, DynamoDB read is strongly consistent |
| Custom alias uniqueness | Linearizable | Conditional write on the alias key |
| Disable/delete | Bounded staleness ≤ 60s | Edge cache TTL; emergency purge API for abuse |
| Analytics | Eventual, at-least-once | Dedup by event_id in Flink; 0.1% overcount acceptable |
| Owner link list | Eventual | GSI lag; acceptable for dashboards |

### Degraded Modes

1. **Read-only mode:** if writes fail, redirects continue. The product remains useful; creation returns 503 with `Retry-After`.
2. **Analytics-off mode:** if Kafka is unavailable, the redirect path drops events and increments a counter. Never block a redirect on analytics.
3. **Safety-scan backlog:** links stay `pending` but are served for 5 minutes, then quarantined if the scan has not completed. This bounds abuse exposure without making the create path synchronous.

---

## 8. Distinctive Features

What separates a principal-level answer from a senior one:

1. **Code allocation as a capacity problem, not an algorithm puzzle.** The candidate who says "base62 of a counter" has the algorithm; the principal candidate explains block leasing, wasted codes on crash, counter sharding, and guessability mitigation.
2. **The redirect path has no synchronous writes.** Analytics, safety scanning, and cache warmup are all asynchronous. This is the difference between 20 ms and 200 ms p99.
3. **301 vs 302 is a product decision.** It trades analytics and revocability against origin load. The right default depends on the business model, and the answer should say so.
4. **Hot keys are handled at three layers.** CDN, local LRU, and replicated cache keys. A single Redis cluster is not a plan.
5. **Abuse is a first-class requirement.** A shortener without quarantine, rate limits, and re-scanning is a phishing platform with a nice API.
6. **Expiry is enforced twice.** DynamoDB TTL deletes lazily (up to 48 hours late), so the redirect path must also check `expires_at`. TTL is storage hygiene, not a correctness mechanism.

---

## 9. Follow-Up Interviewer Questions

**Q1: How would you support 10 million custom domains?**  
Add a `domains` table with DNS verification (TXT record), per-domain TLS via ACME/Let's Encrypt, and make the lookup key `(domain_id, code)` instead of `code`. The CDN uses SNI to select the certificate; the redirect service resolves the domain to a tenant before the code lookup. Cache keys become `link:{domain_id}:{code}`. The hard parts are certificate issuance rate limits and domain takeover prevention, not storage.

**Q2: How do you prevent someone from enumerating all links?**  
Three layers: XOR the sequential counter with a secret 48-bit mask before base62 encoding, so codes are non-sequential but still unique; rate-limit redirects per IP/ASN with a token bucket at the edge; and add an unlisted mode where the link requires a signed query parameter. Enumeration is a business risk (competitive intelligence, privacy), not just a security one.

**Q3: What happens if two regions create the same custom alias at the same time?**  
Custom aliases are owned by a home region determined by the owner's account. Cross-region creation is routed to that region, so there is a single writer per alias namespace. If you insist on active-active writes, use a globally replicated conditional write (DynamoDB global tables do not support this natively) or a consensus layer like Spanner — both add latency. The simpler answer is to partition ownership.

**Q4: How would you migrate from 7-character to 8-character codes?**  
Codes are opaque strings, so the resolver does not care about length. Start issuing 8-character codes for new links while continuing to resolve 7-character ones. No migration of existing rows is needed. The only constraint is that a new 8-character code must not collide with an existing 7-character code — impossible if the alphabets are disjoint by length, which they are.

**Q5: How do you count unique visitors accurately without storing PII?**  
Compute `HMAC(secret_day, IP || user_agent || accept_language)` at the edge, truncate to 64 bits, and send only the hash. Rotate the secret daily so the hash cannot be used to track a user across days. Count distinct hashes per link per day in ClickHouse (`uniqExact` for small cardinalities, HLL for large). This is GDPR-friendly and accurate to within the hash collision rate.

**Q6: The CDN caches a 302 for 60 seconds. How do you delete a link immediately?**  
Use a purge API: on delete/quarantine, call the CDN's purge endpoint for that URL, and publish a `LinkRevoked` event that every redirect service consumes to invalidate its local LRU and Redis entry. The worst-case window is the purge propagation time (typically < 5 seconds). For legal emergencies, switch the code to a `451` response at the edge via a rules API.

---

## 10. 60-Second Summary

> "A URL shortener is a read-heavy key-value service: 100M writes and 10B reads per day. I'd generate codes with a block-leasing counter service — zero collisions, O(1) per code — and XOR the counter with a secret to avoid enumeration. The redirect path is CDN → local LRU → Redis → DynamoDB, with no synchronous writes; click events go to Kafka and are aggregated in ClickHouse. I'd default to 302 over 301 because analytics and revocability matter more than origin savings, and I'd cache the 302 at the edge for 60 seconds. The hard parts are hot-key isolation, alias uniqueness across regions, and abuse quarantine — not the encoding."

---

**Related:** [Ad click aggregator](ad-click-aggregator.md) for the analytics pipeline, [Rate limiter](rate-limiter.md) for edge throttling, [Redis deep dive](../../technologies/redis/README.md) for cache semantics and failure modes.

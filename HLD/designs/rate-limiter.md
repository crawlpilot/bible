# HLD: Distributed Rate Limiter

**Design Target:** Principal Engineer bar — Stripe / Google / Cloudflare  
**Scale:** 1M decisions/s at the edge, 100K+ limit keys, multi-region  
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
| F1 | Limit requests by arbitrary key: IP, user, API key, tenant, route, or composite |
| F2 | Support multiple algorithms: token bucket, sliding window, fixed window |
| F3 | Return standard rate-limit headers and `429` with `Retry-After` |
| F4 | Configure limits per plan/tier; change them without a deploy |
| F5 | Support cost-weighted requests (e.g., a bulk export costs 10 units) |
| F6 | Hierarchical limits: per-user AND per-tenant AND per-route |
| F7 | Quotas (long-term usage) distinct from rate limits (short-term burst) |
| F8 | Observability: allow/deny counts, top limited keys, false-positive review |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Decision latency | p99 < 1 ms at the edge; < 3 ms at the service |
| NF2 | Throughput | 1M decisions/s peak |
| NF3 | Availability | 99.99%; must not take down the API it protects |
| NF4 | Accuracy | Overshoot ≤ 5% under normal operation |
| NF5 | Multi-region | Local decisions; global quotas eventually consistent |
| NF6 | Config propagation | < 10 s globally |
| NF7 | Isolation | One abusive tenant cannot exhaust shared capacity |

### Out of Scope

- DDoS mitigation at L3/L4 (edge network)
- Billing and invoicing
- Bot detection / CAPTCHA
- WAF rules

### The Key Insight

A rate limiter is a **distributed counter with a latency budget of one millisecond**. The hard part is not the algorithm; it is choosing between **local decisions (fast, approximate)** and **global coordination (accurate, slow)**, and deciding what happens when the counter store is unavailable.

---

## 2. Estimation

### Traffic

```
Protected API peak:     1,000,000 requests/s
Rate-limit decisions:   1 per request, sometimes 3 (user + tenant + route)
Decision throughput:    1–3M/s
Unique keys:            100M (IPs + users + API keys), but only 10M active/minute
Active limit configs:   10,000 (per plan, per route, per tenant)
```

### Storage

```
Token bucket state per key: key 40B + tokens 8B + last_refill 8B ≈ 64B
10M active keys × 64B = 640 MB — fits in a Redis Cluster
With replicas and headroom: ~4 GB across the fleet

Quota counters (monthly): 1M tenants × 32B = 32 MB
Audit/deny logs: 1M/s × 200B = 200 MB/s → sample 1% → 2 MB/s to Kafka
```

### Latency Budget (edge)

| Stage | Budget |
|---|---:|
| Parse key + config lookup (local cache) | 50 µs |
| Local token bucket check | 5 µs |
| Redis check (only on sync/shortfall) | 500 µs |
| Response headers | 20 µs |
| **p99 total** | **< 1 ms** |

At 1M/s, a synchronous Redis round trip per request would require ~1M Redis ops/s and add 0.5–2 ms. That is possible with a large cluster but wasteful. The design uses local buckets for the common case and Redis for coordination.

### Overshoot Math

With N edge nodes each holding a local bucket of size `B` and syncing every `T` seconds, the worst-case overshoot is `N × B` in a burst. For a global limit of 10,000/s with 100 nodes, a local bucket of 100 tokens gives a worst-case burst of 10,000 — exactly the global limit, but concentrated in one instant. Choose `B = global_limit / N / 10` to bound overshoot to 10%.

---

## 3. Storage Strategy

### Algorithm Comparison

| Algorithm | Burst behavior | Memory per key | Accuracy | Redis cost | Use |
|---|---|---|---|---|---|
| Fixed window | Allows 2× at boundary | 8B counter | Poor at edges | 1 INCR | Simple quotas |
| Sliding log | Exact | O(requests) — expensive | Exact | ZADD + ZCOUNT | Low-volume, high-value |
| Sliding window counter | Smooths boundary | 16B (two counters) | ~1% error | 2 INCR + read | **Default** |
| Token bucket | Allows configured burst | 24B (tokens + timestamp) | Exact rate, bursty | Lua script | **Bursty APIs** |
| Leaky bucket | Smooth output | 24B | Exact rate, no burst | Lua script | Traffic shaping |
| GCRA | Smooth with tolerance | 16B (TAT) | Exact average | Lua script | High-throughput |

**Decision:** token bucket for most APIs (it matches how product teams think: "100 requests burst, 10/s sustained"), sliding-window counter for simple per-route limits, and GCRA for the edge where memory and CPU are tightest.

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Local bucket state | In-process memory (per edge node) | Microsecond decisions |
| Global coordination | Redis Cluster + Lua | Atomic read-modify-write, sharded by key |
| Config | PostgreSQL + Redis + local cache | Durable config, fast reads, pub/sub invalidation |
| Quotas | Redis + periodic flush to PostgreSQL | Fast increments, durable monthly totals |
| Deny logs | Kafka → ClickHouse | Observability, abuse investigation |
| Config audit | PostgreSQL | Who changed what, when |

### Data Model

**Redis: token bucket**

```text
Key: rl:{scope}:{key_id}:{route}
Hash fields:
  tokens      float   (current tokens, capped at burst)
  last_refill int64   (epoch ms)
TTL: max(2 × refill_period, 60s)
```

**Redis: sliding window counter**

```text
Key: rl:sw:{scope}:{key_id}:{route}:{window_start}
Value: counter
TTL: 2 × window_size
```

**PostgreSQL: `rate_limit_policies`**

```sql
CREATE TABLE rate_limit_policies (
    policy_id     UUID PRIMARY KEY,
    scope         TEXT NOT NULL,      -- ip|user|api_key|tenant|route
    route_pattern TEXT,               -- '/v1/exports/*'
    plan          TEXT,               -- free|pro|enterprise
    algorithm     TEXT NOT NULL,      -- token_bucket|sliding_window|gcra
    rate_per_sec  INT NOT NULL,
    burst         INT NOT NULL,
    cost_per_unit INT NOT NULL DEFAULT 1,
    enabled       BOOLEAN NOT NULL DEFAULT true,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**PostgreSQL: `quota_usage`**

```sql
CREATE TABLE quota_usage (
    tenant_id   UUID NOT NULL,
    period      DATE NOT NULL,        -- first day of month
    units_used  BIGINT NOT NULL DEFAULT 0,
    PRIMARY KEY (tenant_id, period)
);
```

### Key Design

```
rl:{scope}:{identifier}:{route}
Examples:
  rl:ip:203.0.113.42:*
  rl:user:usr_123:/v1/messages
  rl:api_key:key_abc:/v1/search
  rl:tenant:tnt_9:*
```

**Why include the route?** A global per-user limit of 1,000/min is too coarse; a user exporting data should not consume the same budget as a user reading a profile. Route-scoped limits let product teams set `POST /exports` at 1/min and `GET /feed` at 60/min under the same user key.

**Composite keys:** hash the tuple to keep the key short and avoid delimiter injection:
`rl:{scope}:{sha256(identifier + route + plan)}`. Keep a mapping table for debugging.

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
    subgraph Clients
        C[Client]
    end

    subgraph Edge
        CDN[CDN / WAF]
        EL[Edge Limiter<br/>local token bucket]
    end

    subgraph Control Plane
        CFG[Config Service]
        PG[(PostgreSQL<br/>policies)]
        PSC[Pub/Sub<br/>config invalidation]
    end

    subgraph Data Plane
        GW[API Gateway<br/>route + tenant limits]
        LS[Limiter Service<br/>Redis Lua]
        RC[(Redis Cluster<br/>token buckets)]
    end

    subgraph Observability
        K[(Kafka<br/>deny events)]
        CH[(ClickHouse)]
        DASH[Abuse Dashboard]
    end

    C --> CDN --> EL
    EL -->|allowed| GW
    EL -.->|sync every 100ms| LS
    GW --> LS --> RC
    CFG --> PG
    CFG --> PSC --> EL
    CFG --> PSC --> GW
    LS --> K --> CH --> DASH
```

### Request Flow

```text
1. Request arrives at the edge PoP. The edge limiter extracts the key:
   - authenticated: user_id or api_key from the token (verified at the edge)
   - anonymous: IP /24 (not /32, to avoid IPv6 rotation bypass)
2. Local token bucket check:
   - tokens >= cost → allow, decrement, continue.
   - tokens < cost → consult Redis (global bucket) for a refill/loan.
3. If Redis allows, update the local bucket and continue.
   If Redis denies, return 429 with Retry-After and RateLimit-* headers.
4. The API gateway applies the second layer: per-route and per-tenant limits.
5. Deny events (sampled) go to Kafka for dashboards and abuse review.
```

### Local + Global Hybrid

```text
Each edge node:
  local_bucket[key] = {tokens, last_refill}
  every 100 ms (or on 80% consumption):
    background sync: Redis Lua "refill and take N tokens" for hot keys

Redis Lua (atomic):
  local tokens, last = HGET key tokens, last_refill
  elapsed = now - last
  tokens = min(burst, tokens + elapsed * rate)
  if tokens >= cost:
      tokens -= cost
      HSET key tokens, now
      return ALLOW, floor(tokens)
  else:
      return DENY, ceil((cost - tokens) / rate)
```

**Why not Redis on every request?** 1M ops/s is achievable with a 10-shard Redis Cluster (100K ops/s per shard), but it costs ~0.5 ms per request and creates a single dependency for every API call. Local buckets reduce Redis traffic by 95–99% and keep p99 under 1 ms.

**Accuracy trade-off:** local buckets can overshoot globally by up to `nodes × burst`. To bound it:

- Set local burst = `global_burst / node_count / 10`.
- Sync every 100 ms for hot keys; every 1 s for cold keys.
- On sync, the node returns unused tokens to the global bucket (or lets them expire) and takes a fresh allocation.
- For strict limits (billing, security), bypass local buckets and always use Redis.

This is the central trade-off of the design: **strict global accuracy costs a network round trip; local speed costs bounded overshoot.** State it explicitly and choose per route.

### Hierarchical Limits

A request may be subject to several limits:

```text
1. IP:      1,000 req/min (anti-abuse)
2. User:    600 req/min (fair use)
3. Tenant:  50,000 req/min (contract)
4. Route:   POST /exports: 10 req/min (expensive operation)
5. Quota:   1M export units/month (billing)
```

Evaluate in cheapest-first order: IP (local) → user (local) → tenant (Redis) → route (local) → quota (Redis, only for billable routes). If any limit denies, return immediately; do not consume tokens from the others (or use a reservation/rollback protocol if strict fairness matters).

**Failure of one layer:** if the tenant limiter is unavailable, fail open for authenticated paid tenants and fail closed for anonymous traffic. This is a policy decision that should be configurable per plan.

---

## 5. API Contracts

### Check and Consume

```http
POST /v1/limits/check
Authorization: Bearer <service-token>

{
  "keys": [
    { "scope": "user", "id": "usr_123", "route": "/v1/messages", "cost": 1 },
    { "scope": "tenant", "id": "tnt_9", "route": "*", "cost": 1 }
  ]
}
```

```json
200 OK
{
  "allowed": true,
  "limits": [
    { "scope": "user", "limit": 600, "remaining": 421, "reset_at": "2026-12-06T10:01:00Z" },
    { "scope": "tenant", "limit": 50000, "remaining": 38120, "reset_at": "2026-12-06T10:01:00Z" }
  ]
}
```

```json
429 Too Many Requests
Retry-After: 2
RateLimit-Limit: 600
RateLimit-Remaining: 0
RateLimit-Reset: 2
{
  "allowed": false,
  "denied_by": { "scope": "user", "limit": 600, "retry_after_s": 2 }
}
```

### Batch Check

```http
POST /v1/limits/check_batch
{ "requests": [ { "keys": [...] }, ... ] }   // max 100
```

Used by gateways that handle many sub-requests (GraphQL, BFF). All-or-nothing per item.

### Policy Management

```http
GET  /v1/policies?scope=tenant&plan=pro
PUT  /v1/policies/{policy_id}
{
  "algorithm": "token_bucket",
  "rate_per_sec": 100,
  "burst": 200,
  "cost_per_unit": 1,
  "enabled": true
}
```

Changes are validated (burst ≥ rate, rate > 0), written to PostgreSQL, and published to a config channel. Edge nodes apply within 10 seconds; a version number prevents stale config from overwriting a newer one.

### Quota

```http
GET  /v1/quotas/{tenant_id}?period=2026-12
POST /v1/quotas/{tenant_id}/consume   { "units": 10, "idempotency_key": "..." }
```

### Standard Headers

| Header | Meaning |
|---|---|
| `RateLimit-Limit` | Requests allowed in the window |
| `RateLimit-Remaining` | Requests left |
| `RateLimit-Reset` | Seconds until the window resets |
| `Retry-After` | Seconds to wait before retrying (429 only) |
| `X-RateLimit-Policy` | Policy ID, for support/debugging |

Use the IETF `RateLimit-*` draft naming. Do not mix `X-RateLimit-*` and `RateLimit-*` in the same API.

---

## 6. Detail Deep Dives

### 6.1 Token Bucket in Redis Lua

The entire check must be atomic: read tokens, refill, compare, decrement, write. A naive `GET` + `SET` has a race that allows a burst to exceed the limit.

```lua
-- KEYS[1] = bucket key
-- ARGV[1] = now_ms
-- ARGV[2] = rate_per_sec
-- ARGV[3] = burst
-- ARGV[4] = cost
local tokens = tonumber(redis.call('HGET', KEYS[1], 'tokens'))
local last   = tonumber(redis.call('HGET', KEYS[1], 'last_refill'))
local now    = tonumber(ARGV[1])
local rate   = tonumber(ARGV[2])
local burst  = tonumber(ARGV[3])
local cost   = tonumber(ARGV[4])

if tokens == nil then
  tokens = burst
  last = now
end

local elapsed = math.max(0, now - last) / 1000.0
tokens = math.min(burst, tokens + elapsed * rate)

local allowed = 0
local retry_after = 0
if tokens >= cost then
  tokens = tokens - cost
  allowed = 1
else
  retry_after = math.ceil((cost - tokens) / rate)
end

redis.call('HSET', KEYS[1], 'tokens', tokens, 'last_refill', now)
redis.call('PEXPIRE', KEYS[1], math.max(60000, math.ceil((burst / rate) * 2000)))
return { allowed, math.floor(tokens), retry_after }
```

**Why Lua?** Redis executes scripts atomically, so the read-modify-write is serialized per key. At 100K ops/s per shard, a short script (< 50 µs) is fine. Avoid scripts that loop over many keys; they block the shard.

**Clock skew:** use the Redis server's `TIME` command inside the script, not the client's clock, or pass a monotonic timestamp from the edge with a bounded skew check. Client clocks drift; two nodes with 2 seconds of skew can double-refill a bucket. Prefer `redis.call('TIME')` and compute `now` inside Lua.

**Hot key problem:** a single tenant with 50K req/s maps to one Redis key, which lands on one shard. Mitigations:

1. **Key sharding:** split the tenant bucket into `N` sub-buckets (`rl:tenant:tnt_9:{0..15}`), each with `burst/N` and `rate/N`; the client picks a random shard. This increases overshoot slightly but spreads load.
2. **Local aggregation:** edge nodes batch their consumption and sync every 100 ms; the Redis key sees `nodes/10` ops/s, not `requests/s`.
3. **Dedicated shard:** route the largest tenants to a dedicated Redis shard or a separate cluster.

### 6.2 Local Buckets and Bounded Overshoot

```
Global limit: 10,000 req/s, burst 20,000
Edge nodes: 100
Local allocation per node: burst 200, rate 100/s
Sync interval: 100 ms

Worst-case burst before sync: 100 nodes × 200 = 20,000 (the global burst)
Steady-state overshoot: nodes × rate × sync_interval = 100 × 100 × 0.1 = 1,000/s
  → 10% over the global limit for at most 100 ms.
```

**Sync protocol:**

1. Each node consumes from its local bucket.
2. Every 100 ms, it sends `take = consumed_since_last_sync` to Redis.
3. Redis refills the global bucket and, if enough tokens, grants the node a new allocation.
4. If the global bucket is empty, Redis returns a lower allocation; the node throttles locally until the next sync.

**Returning unused tokens:** optional and usually not worth it. Tokens that are not used are lost, which makes the limiter slightly stricter than configured — acceptable and safer than a complex return protocol.

**Cold start:** a new edge node has no allocation. It requests a full local burst from Redis on startup. If Redis is unavailable, it starts with a conservative default (e.g., 10% of the configured rate) and ramps up after the first successful sync.

### 6.3 Failure Semantics: Fail-Open vs Fail-Closed

This is the most important policy question in the interview.

| Scenario | Fail-open | Fail-closed |
|---|---|---|
| Redis unavailable | API stays up; abuse possible | API goes down; abuse blocked |
| Config service down | Use last known config | Reject all traffic |
| Local limiter crash | Bypass limiting | Reject traffic |
| Quota service down | Allow and reconcile later | Block billable requests |

**Recommendation by traffic class:**

| Traffic | Policy | Rationale |
|---|---|---|
| Anonymous / unauthenticated | **Fail-closed** (or strict local fallback) | Abuse risk; no contractual obligation |
| Authenticated free tier | **Fail-open with local cap** | Availability matters; local cap bounds damage |
| Paid / enterprise | **Fail-open** | Contractual availability; bill later |
| Security-sensitive (login, OTP) | **Fail-closed** | Credential stuffing is worse than downtime |
| Billing/quota | **Fail-open, reconcile** | Do not lose revenue or block a paying customer |

**The local fallback:** if Redis is down, each node enforces its local bucket at the configured rate. This is not globally accurate, but it prevents a complete bypass. The limiter degrades from "global 10K/s" to "100 nodes × 100/s = 10K/s" — actually the same aggregate, with more burstiness. That is a good failure mode.

**Never fail closed on the entire API because the limiter is down.** The limiter protects the API; it must not become the API's single point of failure. Separate the limiter's availability from the API's.

### 6.4 Cost-Weighted and Quota Limiting

Not all requests are equal:

```text
GET  /v1/profile       cost 1
GET  /v1/search        cost 5   (expensive query)
POST /v1/exports       cost 50  (bulk job)
POST /v1/ai/completion cost 100 (GPU inference)
```

The token bucket consumes `cost` units. The rate is expressed in units/second, not requests/second. This lets a single limiter protect heterogeneous backends without inventing a new limit for every route.

**Quotas vs rate limits:**

| | Rate limit | Quota |
|---|---|---|
| Window | Seconds/minutes | Day/month |
| Purpose | Protect availability | Enforce plan/billing |
| Burst | Allowed | Not relevant |
| Reset | Rolling | Calendar or billing cycle |
| Storage | Redis bucket | Redis + PostgreSQL |

A request can pass the rate limit and fail the quota. Check the quota first for billable routes (cheap Redis read), then the rate limit. On success, increment both atomically where possible; if the quota increment fails after the request succeeds, reconcile asynchronously and allow a small negative balance.

**Idempotent quota consumption:** `POST /quotas/{id}/consume` takes an idempotency key so a retried request does not double-charge. Store the key for 24 hours. This matters for exports and AI calls, where a retry is common and the unit cost is high.

### 6.5 DDoS vs Rate Limiting

Rate limiting is not DDoS mitigation. The distinction:

| | Rate limiter | DDoS mitigation |
|---|---|---|
| Goal | Fairness, abuse prevention | Absorb or drop volumetric attack |
| Layer | L7 (application) | L3/L4 + L7 |
| Scale | 1M req/s | 100M+ pps |
| Key | User/tenant/IP | ASN, geo, reputation, fingerprint |
| Action | 429 with retry | Drop, challenge, scrub |

A botnet with 1M IPs defeats per-IP limiting. The edge should combine: IP reputation, ASN-level limits, TLS fingerprinting, and a global concurrency cap. The rate limiter handles the "noisy neighbor" and "runaway client" cases; the scrubbing center handles the attack.

**IPv6:** limit by /64 (a single user typically controls a /64), not /128. Otherwise an attacker rotates addresses within their allocation and bypasses the limit.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Redis Cluster | 1M ops/s + hot keys | Local buckets, key sharding, 10+ shards |
| 2 | Edge CPU | 1M checks/s | In-process buckets, no allocations in the hot path |
| 3 | Config propagation | 10K policies × edges | Pub/sub + versioned snapshots, not per-policy messages |
| 4 | Deny logging | 1M/s | Sample 1%, aggregate counters |
| 5 | Quota reconciliation | Monthly rollups | Async flush, idempotent increments |
| 6 | Cross-region accuracy | Global limits | Regional allocation + periodic global sync |

### Failure Modes

| Failure | Impact | Behavior |
|---|---|---|
| Redis shard down | Some buckets unavailable | Local fallback at configured rate; fail-open for paid, closed for anonymous |
| Redis Cluster split-brain | Two nodes grant tokens | Bounded by local allocations; global limit may overshoot temporarily |
| Config service down | Stale limits | Last known config; version check prevents partial updates |
| Clock skew | Wrong refill | Use Redis TIME inside Lua; bound client skew to 100 ms |
| Hot tenant key | One shard saturated | Sub-bucket sharding; dedicated shard; local aggregation |
| Edge node restart | Local bucket reset | Request a fresh allocation; cold-start conservative rate |
| Thundering herd after 429 | Retry storm | `Retry-After` with jitter; clients must respect it; edge sheds excess |
| Policy mistake (limit=0) | API outage for a tenant | Validation, canary config, instant rollback, circuit breaker on deny rate |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Per-request decision | Eventually consistent globally | Local buckets; bounded overshoot |
| Strict/security limits | Linearizable | Always Redis; no local bypass |
| Quota | Strong per tenant per period | Idempotent increments, reconciliation |
| Config | Read-your-writes within 10 s | Versioned snapshots, pub/sub |

### Degraded Modes

1. **Local-only mode:** Redis unavailable; each node enforces its allocation. Aggregate throughput stays near the global limit.
2. **Strict mode:** Redis available; every request checks globally. Higher latency, exact limits. Use for security endpoints.
3. **Observe-only mode:** log what would have been denied but allow the request. Used when rolling out a new limit to measure false positives.
4. **Kill switch:** disable a specific policy globally within 10 seconds if it causes an outage.

---

## 8. Distinctive Features

1. **Local buckets with bounded overshoot** are the core scaling trick; the math is stated, not hand-waved.
2. **Failure policy is per traffic class.** "Fail open" or "fail closed" as a global answer is wrong.
3. **Cost-weighted limits** unify heterogeneous endpoints under one budget.
4. **Rate limits and quotas are different primitives.** Conflating them leads to bad product behavior.
5. **The limiter must never be a single point of failure for the API.** Its availability target is independent.
6. **DDoS is out of scope, and the design says so.** Per-IP limiting does not stop a botnet.

---

## 9. Follow-Up Interviewer Questions

**Q1: How do you enforce a global limit exactly without a round trip per request?**  
You cannot have both exact global enforcement and zero coordination. The practical answer is a hierarchy: local buckets for speed with bounded overshoot, Redis for periodic allocation, and strict Redis checks only for routes where exactness matters (security, billing). State the overshoot bound explicitly.

**Q2: What happens when two edge nodes sync at the same time?**  
Redis Lua serializes the operations. Each sync takes a distinct allocation; the global bucket is decremented atomically. If the bucket is empty, one node gets a smaller allocation or zero, and it throttles locally until the next sync. There is no double-spend because the script is atomic.

**Q3: How do you limit by user when the request is unauthenticated?**  
Use IP /64 for IPv6 and IP /32 for IPv4, plus a device fingerprint or TLS fingerprint as a secondary key. For login endpoints, combine IP + username hash to prevent credential stuffing from a single IP and distributed attacks on one account. Accept that unauthenticated limiting is approximate.

**Q4: How do you roll out a new limit without breaking customers?**  
Observe-only mode first: log would-be denials for a week, compare against actual usage, and set the limit above the 99.9th percentile. Then canary 1% of traffic, monitor 429 rate and support tickets, and roll out gradually. Keep a kill switch and a per-tenant override.

**Q5: How do you handle a tenant that legitimately needs 10× the limit for a batch job?**  
A burst allocation with an expiry: grant extra tokens for a window (e.g., 1 hour), recorded as a policy override with an audit trail. Do not permanently raise the limit; the next batch should request another allocation. This keeps capacity planning honest.

**Q6: How would you test the limiter?**  
Unit tests for each algorithm against a reference implementation; property-based tests for the invariant "allowed count ≤ limit + burst"; concurrency tests with 1,000 goroutines hitting the same key; chaos tests killing Redis mid-traffic; and a load test at 2× peak to verify p99 and overshoot. Measure the deny rate and false positives in production.

---

## 10. 60-Second Summary

> "A rate limiter is a distributed counter with a 1 ms budget. I'd use token buckets locally at the edge, sync to Redis every 100 ms for a global allocation, and bound overshoot to ~10% by sizing local bursts to `global_burst / nodes / 10`. Strict limits for security and billing always go to Redis Lua; everything else tolerates local approximation. Fail-open for paid traffic and anonymous read paths, fail-closed for login/OTP. Quotas are a separate primitive from rate limits, and DDoS is out of scope. The hard parts are hot keys, clock skew, and deciding what happens when Redis is down."

---

**Related:** [URL shortener](url-shortener.md) for edge caching and abuse controls, [Notification platform](notification-platform.md) for per-user rate limiting, [Chat system](chat-system.md) for connection admission control.

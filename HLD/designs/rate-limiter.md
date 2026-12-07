# HLD: Distributed Rate Limiter

> **1M decisions a second. 1 ms budget. One counter that must not take down the API.**
>
> The hard part is not the algorithm. It is choosing between local decisions and global coordination, bounding the overshoot, and deciding what happens when the counter store is unavailable.

**Scale:** 1M requests/s · 1–3M decisions/s · 100M keys · multi-region<br>
**Target:** Principal / Staff Engineer — Stripe, Google, Cloudflare<br>
**Framework:** RESHADED · **Scope:** decide, coordinate, configure, observe<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Redis](../../technologies/redis/README.md) · [Kafka](../../technologies/kafka/README.md) · [PostgreSQL](../../technologies/postgresql/README.md) · [ClickHouse](../../technologies/clickhouse/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the decision path and the coordination path |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend the overshoot bound and the failure policy |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Choose the algorithm
- [ ] Debug the design
- [ ] Interview simulator
- [ ] Flashcards
- [ ] Teach-back challenge

> [!TIP]
> This page is built around decisions, not definitions. Every `Choose`, `Predict`, and `Interrupt` block has a hidden answer. Commit before you open it.

---

## The 30-Second Version

**Problem.** A rate limiter is a distributed counter with a 1 ms latency budget. At 1–3M decisions/s, a synchronous global check per request is too slow and too fragile; a purely local check is fast but can overshoot the global limit.

**Solution.** Token buckets at the edge for the common case, periodic allocation from Redis for global coordination, and strict Redis Lua checks only for security and billing routes. Bound overshoot by sizing local bursts to a fraction of the global burst.

**Hardest part.** Failure policy. The limiter protects the API; it must not become the API's single point of failure. Fail-open and fail-closed are per-traffic-class decisions, not one global switch.

**One sentence.** *Decide locally, coordinate periodically, and fail by traffic class.*

> [!IMPORTANT]
> The limiter's availability must be independent of the API's. A limiter outage should degrade accuracy, not take down the product.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Decisions | **1–3M/s** | Sizes the edge CPU and the Redis coordination path |
| Decision latency | **p99 < 1 ms at the edge** | Forces local buckets for the common case |
| Active bucket state | **10M × 64 B ≈ 640 MB** | Fits in a Redis Cluster with headroom |
| Overshoot | **≤ 5% normal; ~10% local bound** | The price of local decisions |
| Config propagation | **< 10 s globally** | Limits can change without a deploy |

---

## The Big Picture

```mermaid
flowchart LR
    C[Client] --> E[Edge limiter]
    E -->|allowed| G[API gateway]
    E -.->|sync allocation| R[(Redis buckets)]
    G --> L[Limiter service]
    L --> R
    P[Policy service] --> E
    P --> G

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100

    class C,E,G client
    class L,P write
    class R storage
```

**The common path is local: client → edge limiter → API.** Redis is a periodic allocation service, not a per-request dependency. The policy service pushes configuration to both layers.

### Follow One Request

| Time | What happens | Where |
|---|---|---|
| **T+0 µs** | Request arrives at the nearest PoP | Edge |
| **T+50 µs** | Key and policy loaded from a local cache | Edge limiter |
| **T+55 µs** | Local token bucket has enough tokens; decrement and allow | Edge limiter |
| **T+75 µs** | Route and tenant limits checked at the gateway | API gateway |
| **T+100 µs** | Response headers emitted | Edge |
| **T+500 µs** | On a shortfall, Redis Lua grants a refill or denies | Redis |
| **T+1 ms** | p99 budget reached | End to end |
| **T+100 ms** | Background sync reconciles local consumption | Edge → Redis |

> [!TIP]
> The Redis round trip is the exception, not the rule. If every request needs it, you have built a global counter with a 1 ms budget and a single point of failure.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Local speed vs global accuracy** | "Check Redis on every request" | Local buckets plus periodic allocation; strict routes bypass local |
| 2 | **Hot keys** | "One Redis key per tenant" | Sub-bucket sharding, local aggregation, dedicated shards |
| 3 | **Failure policy** | "Always fail open" or "always fail closed" | Per traffic class: paid open, anonymous closed, security closed, billing reconcile |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can state the overshoot bound and defend a failure policy. "It depends" is only acceptable if you name the traffic classes and the cost of each choice.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why not check Redis on every request?</summary>

At 1M requests/s, a synchronous Redis round trip adds 0.5–2 ms and creates a shared dependency for every API call. Local buckets reduce Redis traffic by 95–99% and keep p99 under 1 ms. Redis remains the coordination layer, not the hot path.

</details>

<details>
<summary>What is the cost of local decisions?</summary>

Bounded overshoot. With N nodes each holding a local burst B, the worst-case instantaneous burst is N × B. The design sizes B as a fraction of the global burst so the overshoot stays within the stated tolerance.

</details>

<details>
<summary>What is the one policy question that matters most?</summary>

What happens when the counter store is unavailable. The answer is per traffic class: fail-open for paid and anonymous read traffic, fail-closed for login and OTP, and reconcile billing asynchronously.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand the decision volume, the state size, the latency budget, and the overshoot bound.

### 1.1 Requirements: Separate Fairness, Availability, and Billing

**Functional**

| # | Requirement |
|---|---|
| F1 | Limit requests by arbitrary key: IP, user, API key, tenant, route, or composite |
| F2 | Support token bucket, sliding window, and fixed window |
| F3 | Return standard rate-limit headers and `429` with `Retry-After` |
| F4 | Configure limits per plan and tier without a deploy |
| F5 | Support cost-weighted requests, such as a bulk export costing 10 units |
| F6 | Hierarchical limits: per user, per tenant, and per route |
| F7 | Quotas for long-term usage, distinct from short-term rate limits |
| F8 | Observability: allow/deny counts, top limited keys, false-positive review |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Decision latency | p99 < 1 ms at the edge; < 3 ms at the service |
| NF2 | Throughput | 1M decisions/s peak |
| NF3 | Availability | 99.99%; must not take down the API it protects |
| NF4 | Accuracy | Overshoot ≤ 5% under normal operation |
| NF5 | Multi-region | Local decisions; global quotas eventually consistent |
| NF6 | Config propagation | < 10 s globally |
| NF7 | Isolation | One abusive tenant cannot exhaust shared capacity |

**Out of scope:** DDoS mitigation at L3/L4, billing and invoicing, bot detection and CAPTCHA, and WAF rules. Each has a hook in the design.

> [!NOTE]
> **Interview lens:** Separate the **rate limit** (protect availability, seconds), the **quota** (enforce billing, months), and the **DDoS defense** (absorb an attack, L3/L4). They are different primitives with different failure modes.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| Protected API peak | Stated | **1,000,000 requests/s** |
| Decisions per request | 1, sometimes 3 | **1–3 per request** |
| Decision throughput | 1M × 1–3 | **1–3M/s** |
| Unique keys | IPs + users + API keys | **100M** |
| Active keys/minute | Stated | **10M** |
| Active limit configs | Plan × route × tenant | **10,000** |

**Storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Bucket state per key | key 40 B + tokens 8 B + timestamp 8 B | **~64 B** |
| Active bucket state | 10M × 64 B | **~640 MB** |
| With replicas and headroom | 640 MB × ~6 | **~4 GB** |
| Monthly quota counters | 1M tenants × 32 B | **~32 MB** |
| Deny logs | 1M/s × 200 B | **200 MB/s** |
| Sampled deny logs | 1% of 200 MB/s | **~2 MB/s to Kafka** |

**Latency budget (edge)**

| Stage | Budget |
|---|---:|
| Parse key + config lookup from local cache | 50 µs |
| Local token bucket check | 5 µs |
| Redis check, only on sync or shortfall | 500 µs |
| Response headers | 20 µs |
| **p99 total** | **< 1 ms** |

**Overshoot math**

| Quantity | Calculation | Result |
|---|---|---:|
| Worst-case instantaneous burst | N nodes × local burst B | **N × B** |
| Example: 100 nodes, B = 100 | 100 × 100 | **10,000 = 100% of a 10K/s limit** |
| Burst for a 10% bound | 10,000 / 100 / 10 | **B = 10 tokens** |
| Steady-state overshoot | 100 × 100/s × 0.1 s | **1,000/s = 10% for 100 ms** |

<details>
<summary>Show the overshoot derivation and the sync protocol</summary>

**Why the worst case is N × B**

Each edge node can spend its entire local burst before the next sync. With N nodes, the aggregate burst is N × B. If B is the full global burst divided by N, the aggregate can reach the global burst in one instant — a 100% burst, not a 10% one.

**How to bound it to 10%**

```text
global_limit = 10,000/s
nodes = 100
target_burst = 10% × global_limit = 1,000
B = target_burst / nodes = 10 tokens
```

**Steady-state overshoot**

```text
Each node refills at rate = global_limit / nodes = 100/s
Sync interval = 100 ms
Overshoot per interval = 100 nodes × 100/s × 0.1 s = 1,000/s
That is 10% over the global limit, for at most 100 ms.
```

**Sync protocol**

1. Each node consumes from its local bucket.
2. Every 100 ms, it sends `take = consumed_since_last_sync` to Redis.
3. Redis refills the global bucket and, if enough tokens exist, grants a new allocation.
4. If the global bucket is empty, Redis returns a smaller allocation or zero; the node throttles locally until the next sync.

</details>

> [!TIP]
> **Anchor:** 10M active keys × 64 B is **640 MB**, not terabytes. The state is small; the hard part is coordinating it at 1–3M decisions/s without a round trip per request.

### 1.3 The Key Choice: Algorithm per Route, Local plus Global

| Algorithm | Burst behavior | Memory per key | Accuracy | Redis cost | Use |
|---|---|---|---|---|---|
| Fixed window | Allows 2× at the boundary | 8 B counter | Poor at edges | 1 `INCR` | Simple quotas |
| Sliding log | Exact | O(requests), expensive | Exact | `ZADD` + `ZCOUNT` | Low-volume, high-value |
| Sliding window counter | Smooths the boundary | 16 B, two counters | ~1% error | 2 `INCR` + read | **Default for simple routes** |
| Token bucket | Allows a configured burst | 24 B, tokens + timestamp | Exact rate, bursty | Lua script | **Bursty APIs** |
| Leaky bucket | Smooth output | 24 B | Exact rate, no burst | Lua script | Traffic shaping |
| GCRA | Smooth with tolerance | 16 B, TAT | Exact average | Lua script | High-throughput edge |

**Decision:** token bucket for most APIs because it matches how product teams think: "100 requests burst, 10/s sustained." Sliding-window counter for simple per-route limits, and GCRA for the edge where memory and CPU are tightest.

| Layer | Technology | Why |
|---|---|---|
| Local bucket state | In-process memory per edge node | Microsecond decisions |
| Global coordination | Redis Cluster + Lua | Atomic read-modify-write, sharded by key |
| Config | PostgreSQL + Redis + local cache | Durable config, fast reads, pub/sub invalidation |
| Quotas | Redis + periodic flush to PostgreSQL | Fast increments, durable monthly totals |
| Deny logs | Kafka → ClickHouse | Observability and abuse investigation |
| Config audit | PostgreSQL | Who changed what, when |

<details>
<summary>Show the data model and key design</summary>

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

**Key design**

```text
rl:{scope}:{identifier}:{route}
Examples:
  rl:ip:203.0.113.42:*
  rl:user:usr_123:/v1/messages
  rl:api_key:key_abc:/v1/search
  rl:tenant:tnt_9:*
```

**Why include the route?** A global per-user limit of 1,000/min is too coarse. A user exporting data should not consume the same budget as a user reading a profile. Route-scoped limits let product teams set `POST /exports` at 1/min and `GET /feed` at 60/min under the same user key.

**Composite keys:** hash the tuple to keep the key short and avoid delimiter injection: `rl:{scope}:{sha256(identifier + route + plan)}`. Keep a mapping table for debugging.

</details>

> [!IMPORTANT]
> The algorithm is a per-route product decision, not a religion. Token bucket for bursty APIs, sliding window for simple limits, GCRA where memory and CPU are tightest. State the choice and the reason.

### Predict Before You Scroll

> **Predict:** A team replaces local buckets with a synchronous Redis check on every request to get exact global limits. What happens to p99 and availability?

<details>
<summary>Reveal</summary>

p99 rises by the Redis round trip, typically 0.5–2 ms, which blows the 1 ms edge budget. Availability now depends on Redis for every API call, so a Redis incident becomes an API outage. The exactness is real, but the cost is a shared dependency on the hot path. Strict routes can afford this; most cannot.

</details>

### Checkpoint 2 — The Math

<details>
<summary>Why is 10M active keys only 640 MB?</summary>

Each bucket is about 64 B: a 40 B key, 8 B for tokens, and 8 B for the last refill timestamp. 10M × 64 B is 640 MB. Replication and headroom raise the fleet to about 4 GB, which is small enough for Redis.

</details>

<details>
<summary>What is the difference between the 5% accuracy target and the 10% local bound?</summary>

The 5% target is the normal-operation overshoot with periodic syncs and steady traffic. The 10% bound is the worst-case local allocation design used to size B. The design states both so the reader knows which number applies to which condition.

</details>

<details>
<summary>Why does the sync interval affect overshoot?</summary>

Between syncs, each node can refill at its local rate and spend tokens without global coordination. The longer the interval, the more each node can drift. A 100 ms interval bounds the steady-state overshoot to one interval's worth of local refills.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the decision path and the coordination path, and know which one is on the hot path.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Clients
        C[Client]
    end

    subgraph Edge
        CDN[CDN / WAF]
        EL[Edge Limiter<br/>local token bucket]
    end

    subgraph Control
        CFG[Config Service]
        PG[(PostgreSQL<br/>policies)]
        PSC[Pub/Sub<br/>config invalidation]
    end

    subgraph Data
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

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class C,CDN,EL,GW client
    class CFG,LS write
    class PG,PSC,RC,K,CH storage
    class DASH read
```

**The edge limiter is the hot path; Redis is the coordination path.** The control plane pushes configuration through pub/sub, and the observability path is sampled and asynchronous.

### 2.2 Request Flow and Hierarchical Limits

| Step | What happens | Why |
|---|---|---|
| 1 | Request arrives at the edge PoP | Nearest decision point |
| 2 | Extract the key: user ID or API key if authenticated, IP /24 or /64 if anonymous | Stable identity for limiting |
| 3 | Check the local token bucket | Microsecond common case |
| 4 | If tokens are short, consult Redis for a refill or loan | Global coordination only when needed |
| 5 | If Redis denies, return `429` with `Retry-After` and `RateLimit-*` headers | Clear client behavior |
| 6 | If allowed, the API gateway applies per-route and per-tenant limits | Defense in depth |
| 7 | Sampled deny events go to Kafka for dashboards and abuse review | Observability without hot-path cost |

**Hierarchical limits:**

```text
1. IP:      1,000 req/min (anti-abuse)
2. User:    600 req/min (fair use)
3. Tenant:  50,000 req/min (contract)
4. Route:   POST /exports: 10 req/min (expensive operation)
5. Quota:   1M export units/month (billing)
```

Evaluate in cheapest-first order: IP local → user local → tenant Redis → route local → quota Redis, only for billable routes. If any limit denies, return immediately. Do not consume tokens from the others unless you implement a reservation and rollback protocol for strict fairness.

**Failure of one layer:** if the tenant limiter is unavailable, fail open for authenticated paid tenants and fail closed for anonymous traffic. That is a policy decision, configurable per plan.

> [!IMPORTANT]
> A request can pass the rate limit and fail the quota. Check the quota first for billable routes, then the rate limit. They protect different things: availability and revenue.

### 2.3 APIs

#### Check and consume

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

**Batch check:** `POST /v1/limits/check_batch` with up to 100 requests, used by gateways handling many sub-requests. All-or-nothing per item.

**Policy management:**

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

Changes are validated, written to PostgreSQL, and published to a config channel. Edge nodes apply within 10 seconds; a version number prevents stale config from overwriting a newer one.

**Quota:**

```http
GET  /v1/quotas/{tenant_id}?period=2026-12
POST /v1/quotas/{tenant_id}/consume   { "units": 10, "idempotency_key": "..." }
```

#### Standard headers

| Header | Meaning |
|---|---|
| `RateLimit-Limit` | Requests allowed in the window |
| `RateLimit-Remaining` | Requests left |
| `RateLimit-Reset` | Seconds until the window resets |
| `Retry-After` | Seconds to wait before retrying, `429` only |
| `X-RateLimit-Policy` | Policy ID, for support and debugging |

Use the IETF `RateLimit-*` draft naming. Do not mix `X-RateLimit-*` and `RateLimit-*` in the same API.

<details>
<summary>Show the error and idempotency contract</summary>

| Status / code | Meaning | Client action |
|---|---|---|
| `429 RATE_LIMITED` | A limit denied the request | Honor `Retry-After` with jitter |
| `409 POLICY_CONFLICT` | Concurrent policy update | Re-read and retry |
| `422 INVALID_POLICY` | Burst < rate or rate ≤ 0 | Fix the policy; do not deploy |
| `503 LIMITER_UNAVAILABLE` | Strict route cannot reach Redis | Retry or fail closed per policy |
| `200 allowed=false` | Batch item denied | Inspect `denied_by` |

Quota consumption is idempotent on `idempotency_key`, stored for 24 hours. A retried export or AI call must not double-charge.

</details>

### Choose the Algorithm

> **Question:** You are limiting `POST /v1/exports`, a bulk job that costs 50 units and must allow a small burst but a strict sustained rate. Which algorithm do you choose?

| Option | Choice |
|---|---|
| **A** | Fixed window counter |
| **B** | Sliding log |
| **C** | Token bucket with cost-weighted consumption |
| **D** | Leaky bucket with no burst |

<details>
<summary>Reveal the answer</summary>

**C.** Token bucket matches the product language ("allow 2 exports burst, then 1 per minute"), supports cost-weighted consumption, and is exact at the configured rate. Fixed window allows a 2× boundary burst. Sliding log is exact but memory-heavy at volume. Leaky bucket smooths output but does not allow the intended burst.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the common decision path. Where is Redis?</summary>

Client → CDN/WAF → edge limiter → local token bucket → API gateway → service.

Redis is not on the common path. It is consulted on a local shortfall or a periodic sync. Strict routes opt into a Redis check on every request.

</details>

<details>
<summary>Why evaluate limits cheapest-first?</summary>

The cheapest check that can deny should run first. IP and user limits are local and fast; tenant and quota limits may need Redis. Evaluating in cost order avoids paying for a Redis round trip when a local limit already denies the request.

</details>

<details>
<summary>Why is the limiter's availability target separate from the API's?</summary>

Because the limiter protects the API. If the limiter's availability is coupled to the API's, a limiter outage becomes an API outage. The design degrades to local enforcement instead of failing the product.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is one of the three hard problems, plus quotas and DDoS boundaries.

### 3.1 Token Bucket in Redis Lua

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

**Why Lua?** Redis executes scripts atomically, so the read-modify-write is serialized per key. At 100K ops/s per shard, a short script under 50 µs is fine. Avoid scripts that loop over many keys; they block the shard.

**Clock skew:** use the Redis server's `TIME` command inside the script, not the client's clock, or pass a monotonic timestamp from the edge with a bounded skew check. Client clocks drift; two nodes with 2 seconds of skew can double-refill a bucket. Prefer `redis.call('TIME')` and compute `now` inside Lua.

**Hot key problem:** a single tenant with 50K req/s maps to one Redis key, which lands on one shard. Mitigations:

1. **Key sharding:** split the tenant bucket into N sub-buckets, `rl:tenant:tnt_9:{0..15}`, each with `burst/N` and `rate/N`; the client picks a random shard. This increases overshoot slightly but spreads load.
2. **Local aggregation:** edge nodes batch consumption and sync every 100 ms; the Redis key sees `nodes/10` ops/s, not `requests/s`.
3. **Dedicated shard:** route the largest tenants to a dedicated Redis shard or a separate cluster.

> [!WARNING]
> A `GET` followed by `SET` is not a rate limiter. It is a race with a rate-limit-shaped bug. The read-modify-write must be atomic, either in Lua or in a single server-side operation.

### 3.2 Local Buckets and Bounded Overshoot

```text
Global limit: 10,000 req/s, burst 20,000
Edge nodes: 100
Local allocation per node: burst 200, rate 100/s
Sync interval: 100 ms

Worst-case burst before sync: 100 × 200 = 20,000 (the global burst)
Steady-state overshoot: 100 × 100 × 0.1 = 1,000/s
  → 10% over the global limit for at most 100 ms
```

**Sync protocol:**

1. Each node consumes from its local bucket.
2. Every 100 ms, it sends `take = consumed_since_last_sync` to Redis.
3. Redis refills the global bucket and, if enough tokens exist, grants a new allocation.
4. If the global bucket is empty, Redis returns a lower allocation; the node throttles locally until the next sync.

**Returning unused tokens:** optional and usually not worth it. Tokens that are not used are lost, which makes the limiter slightly stricter than configured — acceptable and safer than a complex return protocol.

**Cold start:** a new edge node has no allocation. It requests a full local burst from Redis on startup. If Redis is unavailable, it starts with a conservative default, such as 10% of the configured rate, and ramps up after the first successful sync.

> [!NOTE]
> **Interview lens:** The overshoot bound is the number that separates a hand-wave from a design. Be ready to derive `N × B` and the steady-state `nodes × rate × interval`.

### 3.3 Failure Semantics: Fail-Open vs Fail-Closed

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
| Anonymous / unauthenticated | **Fail-closed**, or strict local fallback | Abuse risk; no contractual obligation |
| Authenticated free tier | **Fail-open with local cap** | Availability matters; local cap bounds damage |
| Paid / enterprise | **Fail-open** | Contractual availability; bill later |
| Security-sensitive: login, OTP | **Fail-closed** | Credential stuffing is worse than downtime |
| Billing / quota | **Fail-open, reconcile** | Do not lose revenue or block a paying customer |

**The local fallback:** if Redis is down, each node enforces its local bucket at the configured rate. This is not globally accurate, but it prevents a complete bypass. The limiter degrades from "global 10K/s" to "100 nodes × 100/s = 10K/s" — the same aggregate, with more burstiness. That is a good failure mode.

**Never fail closed on the entire API because the limiter is down.** The limiter protects the API; it must not become the API's single point of failure. Separate the limiter's availability from the API's.

> [!CAUTION]
> "Always fail open" is a security incident waiting to happen on login and OTP. "Always fail closed" is an outage waiting to happen on paid traffic. The policy must be per route and per plan.

### Interviewer Interrupt

> **Interviewer:** "Redis is down. Do you fail open or fail closed?"

<details>
<summary>Model answer</summary>

Neither, globally. For paid and authenticated free-tier traffic, fail open with the local bucket enforcing the configured rate, so the aggregate stays near the global limit. For anonymous traffic, fail closed or use a strict local cap. For login and OTP, fail closed because credential stuffing is worse than a short outage. For quotas, allow and reconcile asynchronously. The limiter's availability is independent of the API's.

</details>

### 3.4 Cost-Weighted and Quota Limiting

Not all requests are equal:

```text
GET  /v1/profile        cost 1
GET  /v1/search         cost 5   (expensive query)
POST /v1/exports        cost 50  (bulk job)
POST /v1/ai/completion  cost 100 (GPU inference)
```

The token bucket consumes `cost` units. The rate is expressed in units per second, not requests per second. This lets a single limiter protect heterogeneous backends without inventing a new limit for every route.

**Quotas vs rate limits:**

| | Rate limit | Quota |
|---|---|---|
| Window | Seconds or minutes | Day or month |
| Purpose | Protect availability | Enforce plan or billing |
| Burst | Allowed | Not relevant |
| Reset | Rolling | Calendar or billing cycle |
| Storage | Redis bucket | Redis + PostgreSQL |

A request can pass the rate limit and fail the quota. Check the quota first for billable routes, then the rate limit. On success, increment both atomically where possible; if the quota increment fails after the request succeeds, reconcile asynchronously and allow a small negative balance.

**Idempotent quota consumption:** `POST /quotas/{id}/consume` takes an idempotency key so a retried request does not double-charge. Store the key for 24 hours. This matters for exports and AI calls, where retries are common and unit cost is high.

### Decision Fork: Strict Global or Local Approximate?

> **Choose:** A security team asks for an exact global limit on login attempts. Do you use local buckets or a Redis check per request?

<details>
<summary>Reveal the recommendation</summary>

Use a strict Redis check per request for the login route. The volume is low relative to the API, the security cost of overshoot is high, and the extra 0.5–2 ms is acceptable on that path. Keep local buckets for the high-volume read paths. This is the per-route choice the design is built around.

</details>

### 3.5 DDoS vs Rate Limiting

Rate limiting is not DDoS mitigation. The distinction:

| | Rate limiter | DDoS mitigation |
|---|---|---|
| Goal | Fairness, abuse prevention | Absorb or drop a volumetric attack |
| Layer | L7, application | L3/L4 plus L7 |
| Scale | 1M req/s | 100M+ pps |
| Key | User, tenant, IP | ASN, geo, reputation, fingerprint |
| Action | `429` with retry | Drop, challenge, scrub |

A botnet with 1M IPs defeats per-IP limiting. The edge should combine IP reputation, ASN-level limits, TLS fingerprinting, and a global concurrency cap. The rate limiter handles the noisy neighbor and runaway client cases; the scrubbing center handles the attack.

**IPv6:** limit by /64, because a single user typically controls a /64, not a /128. Otherwise an attacker rotates addresses within their allocation and bypasses the limit.

### Debug the Design

> **Scenario:** A candidate implements a fixed-window counter with `GET`, increments it in application code, then `SET`s it back. They use one Redis key per tenant and check it on every request. What breaks?

<details>
<summary>Reveal the bugs</summary>

Three problems. First, `GET` + `SET` is not atomic, so concurrent requests can both read the same count and exceed the limit. Second, a fixed window allows a 2× burst at the boundary: 100 requests at the end of one window and 100 at the start of the next. Third, one Redis key per tenant is a hot shard at 50K req/s and makes Redis a per-request dependency, blowing the 1 ms budget.

The fix is an atomic token bucket in Lua, local buckets with periodic allocation, and sub-bucket sharding for hot tenants.

</details>

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why must the token bucket check be atomic?</summary>

Read-modify-write across multiple commands has a race: two requests can both read the same token count and both decide to allow, exceeding the limit. Lua serializes the script per key, so the check and decrement are one operation.

</details>

<details>
<summary>Why is a fixed window worse than a sliding window at the boundary?</summary>

A fixed window resets at a boundary, so a client can spend the full limit at the end of one window and again at the start of the next, producing a 2× burst. A sliding window counter smooths the boundary with a weighted previous window.

</details>

<details>
<summary>What does the limiter degrade to when Redis is unavailable?</summary>

Local enforcement at each node's configured allocation. The aggregate stays near the global limit, but burstiness increases and cross-node accuracy is lost. Strict routes fail closed or reject with `503`, depending on policy.

</details>

<details>
<summary>Why is per-IP limiting insufficient against a botnet?</summary>

A botnet can use a million IPs, each staying under the per-IP limit. Per-IP limiting handles a single noisy client, not a distributed attack. DDoS mitigation uses ASN, reputation, fingerprints, and volumetric scrubbing.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Redis Cluster | 1M ops/s plus hot keys | Local buckets, key sharding, 10+ shards |
| 2 | Edge CPU | 1M checks/s | In-process buckets, no allocations in the hot path |
| 3 | Config propagation | 10K policies × edges | Pub/sub plus versioned snapshots, not per-policy messages |
| 4 | Deny logging | 1M/s | Sample 1%, aggregate counters |
| 5 | Quota reconciliation | Monthly rollups | Async flush, idempotent increments |
| 6 | Cross-region accuracy | Global limits | Regional allocation plus periodic global sync |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Redis shard down | Some buckets unavailable | Redis health, error rate | Local fallback at configured rate; fail-open for paid, closed for anonymous | Slightly different limits, API stays up |
| Redis split-brain | Two nodes grant tokens | Cluster health | Bounded by local allocations; temporary global overshoot | No visible outage; possible brief overshoot |
| Config service down | Stale limits | Config version lag | Last known config; version check prevents partial updates | Limits unchanged until recovery |
| Clock skew | Wrong refill | Skew monitoring | Use Redis `TIME` inside Lua; bound client skew to 100 ms | No visible effect |
| Hot tenant key | One shard saturated | Shard latency, hot-key metrics | Sub-bucket sharding, dedicated shard, local aggregation | Slightly higher latency for that tenant |
| Edge node restart | Local bucket reset | Node health | Request a fresh allocation; cold-start conservative rate | Brief stricter limiting |
| Thundering herd after 429 | Retry storm | Retry rate, 429 spike | `Retry-After` with jitter; edge sheds excess | A clear retry time, not a cascade |
| Policy mistake, limit = 0 | API outage for a tenant | Deny rate, config audit | Validation, canary, instant rollback, deny-rate circuit breaker | A blocked tenant, then recovery |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Per-request decision | Eventually consistent globally | Local buckets; bounded overshoot |
| Strict / security limits | Linearizable | Always Redis; no local bypass |
| Quota | Strong per tenant per period | Idempotent increments and reconciliation |
| Config | Read-your-writes within 10 s | Versioned snapshots and pub/sub |

### Degraded Modes

1. **Local-only mode:** Redis unavailable; each node enforces its allocation. Aggregate throughput stays near the global limit.
2. **Strict mode:** Redis available; every request checks globally. Higher latency, exact limits. Use for security endpoints.
3. **Observe-only mode:** log what would have been denied but allow the request. Use when rolling out a new limit to measure false positives.
4. **Kill switch:** disable a specific policy globally within 10 seconds if it causes an outage.

---

## At 10× Scale

At 10M requests/s and 10–30M decisions/s:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Redis coordination | 10M ops/s if global | More shards; larger local allocations; regional buckets |
| Edge CPU | 10M checks/s | In-process buckets; no allocations; SIMD-friendly key hashing |
| Hot tenants | 500K req/s on one key | Sub-bucket sharding; dedicated clusters; local aggregation |
| Config propagation | 100K policies × 1,000 nodes | Versioned snapshots; delta updates; regional control planes |
| Deny logging | 10M/s | Sample 0.1%; aggregate counters; edge-side summaries |
| Cross-region quotas | Global billing | Regional allocation; periodic reconciliation; negative balances |
| Policy mistakes | Larger blast radius | Canary by region; automatic deny-rate circuit breaker |

> [!IMPORTANT]
> At 10×, the first bottleneck is **Redis coordination and hot keys**, not edge CPU. The second is **config propagation**. Principal candidates name the coordination limit before they add shards.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Redis check on every request | Adds 0.5–2 ms and a shared dependency | Local buckets plus periodic allocation |
| `GET` + `SET` for the counter | Race allows overshoot | Atomic Lua script |
| Fixed window only | 2× burst at the boundary | Sliding window or token bucket |
| One key per tenant | Hot shard at high volume | Sub-bucket sharding |
| Always fail open | Abuse during a limiter outage | Fail-closed for anonymous and security routes |
| Always fail closed | Limiter outage becomes API outage | Fail-open for paid traffic with local cap |
| Confuse rate limits and quotas | Wrong reset window and wrong failure behavior | Separate primitives; check quota first for billable routes |
| Per-IP limiting as DDoS defense | Botnet rotates IPs | ASN, reputation, fingerprinting, scrubbing |
| Limit by IPv6 /128 | Attacker rotates within a /64 | Limit by /64 |
| No observe-only rollout | New limit breaks customers | Log would-be denials, then canary |

### Spot the Mistake

> A candidate sets a global limit of 10,000/s, deploys 100 edge nodes with a local burst of 100 tokens each, and claims the worst-case overshoot is 10%. What is wrong?

<details>
<summary>Answer</summary>

The worst-case instantaneous burst is N × B = 100 × 100 = 10,000, which equals the entire global limit — a 100% burst, not 10%. To bound the burst to 10%, the local burst must be `global_limit / nodes / 10 = 10` tokens. The candidate confused the steady-state overshoot with the instantaneous burst bound.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Local buckets plus Redis allocation | Redis per request | Keeps p99 under 1 ms; avoids a shared hot-path dependency | The limit must be exact and the volume is low |
| Token bucket default | Fixed window | Matches product language; supports burst and cost | The route needs exact smoothing |
| Sliding window for simple routes | Token bucket everywhere | Lower memory and simpler semantics | Bursts must be explicitly controlled |
| GCRA at the edge | Token bucket everywhere | Smallest state and CPU at high volume | The team cannot operate GCRA |
| Per-traffic-class failure policy | One global policy | Balances abuse risk and availability | Regulation mandates one behavior |
| Sub-bucket sharding for hot tenants | One key per tenant | Spreads load across shards | Tenant volume is uniform and low |
| Quota check before rate limit for billable routes | Rate limit first | Avoids doing work that cannot be billed | Quota is advisory only |
| Sample deny logs at 1% | Log every denial | 200 MB/s is too much for the hot path | Every denial must be audited |
| 10 s config propagation | Immediate | Versioned snapshots are simpler and safe | Limits must change sub-second |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and traffic classes | Do you separate rate limits, quotas, and DDoS? |
| 5–10 | Estimate decisions, state, latency | Can you do the 1–3M/s and 640 MB math? |
| 10–20 | Draw the local and global paths | Is Redis on the hot path? |
| 20–30 | Deep dive: algorithm and overshoot | Can you derive N × B and choose per route? |
| 30–38 | Deep dive: failure policy and hot keys | Do you fail by traffic class? |
| 38–43 | Quotas, DDoS boundary, config rollout | Do you know what the user sees? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses traffic classes | States QPS and latency | Separates fairness, availability, billing, and DDoS |
| Design | Redis on every request | Local plus global | Explains the sync protocol and overshoot bound |
| Depth | One algorithm | Algorithm per route | Handles hot keys, clock skew, failure policy, quotas |
| Communication | Jumps to Redis | Structured | Leads with "local decisions, global coordination" |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "A rate limiter is a distributed counter with a 1 ms budget. Local for speed, Redis for coordination."
2. **Scale:** 1M req/s, 1–3M decisions/s, 10M active keys, 640 MB state.
3. **Algorithm:** token bucket for bursty APIs; sliding window for simple routes; GCRA at the edge.
4. **Hot path:** local bucket → allow; on shortfall, Redis Lua.
5. **Coordination:** 100 ms sync; local burst = global burst / nodes / 10 for a 10% bound.
6. **Hierarchy:** IP → user → tenant → route → quota, cheapest first.
7. **Failure:** paid open with local cap; anonymous closed; login closed; quota reconcile.
8. **Hot keys:** sub-buckets, local aggregation, dedicated shards.
9. **Boundary:** DDoS is L3/L4 scrubbing, not this limiter.
10. **Close:** "Decide locally, coordinate periodically, fail by traffic class."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you enforce a global limit exactly without a round trip per request?

<details>
<summary>Model answer</summary>

You cannot have both exact global enforcement and zero coordination. The practical answer is a hierarchy: local buckets for speed with bounded overshoot, Redis for periodic allocation, and strict Redis checks only for routes where exactness matters, such as security and billing. State the overshoot bound explicitly.

**What earns the point:** refusing the impossible trade-off and naming the hierarchy.

</details>

### Q2. What happens when two edge nodes sync at the same time?

<details>
<summary>Model answer</summary>

Redis Lua serializes the operations. Each sync takes a distinct allocation; the global bucket is decremented atomically. If the bucket is empty, one node gets a smaller allocation or zero, and it throttles locally until the next sync. There is no double-spend because the script is atomic.

**What earns the point:** atomicity and the behavior when the global bucket is empty.

</details>

### Q3. How do you limit by user when the request is unauthenticated?

<details>
<summary>Model answer</summary>

Use IP /64 for IPv6 and IP /32 for IPv4, plus a device fingerprint or TLS fingerprint as a secondary key. For login endpoints, combine IP and username hash to prevent credential stuffing from a single IP and distributed attacks on one account. Accept that unauthenticated limiting is approximate.

**What earns the point:** naming the IPv6 /64 issue and the login-specific composite key.

</details>

### Q4. How do you roll out a new limit without breaking customers?

<details>
<summary>Model answer</summary>

Observe-only mode first: log would-be denials for a week, compare against actual usage, and set the limit above the 99.9th percentile. Then canary 1% of traffic, monitor the 429 rate and support tickets, and roll out gradually. Keep a kill switch and a per-tenant override.

**What earns the point:** observe-only, percentile-based setting, canary, and kill switch.

</details>

### Q5. How do you handle a tenant that legitimately needs 10× the limit for a batch job?

<details>
<summary>Model answer</summary>

A burst allocation with an expiry: grant extra tokens for a window, such as one hour, recorded as a policy override with an audit trail. Do not permanently raise the limit; the next batch should request another allocation. This keeps capacity planning honest.

**What earns the point:** time-bounded override with an audit trail.

</details>

### Q6. How would you test the limiter?

<details>
<summary>Model answer</summary>

Unit tests for each algorithm against a reference implementation; property-based tests for the invariant "allowed count ≤ limit + burst"; concurrency tests with 1,000 goroutines hitting the same key; chaos tests killing Redis mid-traffic; and a load test at 2× peak to verify p99 and overshoot. Measure the deny rate and false positives in production.

**What earns the point:** property-based tests for the invariant plus chaos tests for Redis failure.

</details>

---

## Flashcards

<details>
<summary>Why local buckets instead of Redis on every request?</summary>

A Redis round trip adds 0.5–2 ms and makes Redis a shared dependency for every API call. Local buckets reduce Redis traffic by 95–99% and keep p99 under 1 ms.
</details>

<details>
<summary>What is the worst-case burst with local buckets?</summary>

N nodes × local burst B. If B equals the global burst divided by N, the aggregate can reach the full global burst in one instant.
</details>

<details>
<summary>How do you bound overshoot to 10%?</summary>

Set the local burst to `global_limit / node_count / 10`. With 100 nodes and a 10K/s limit, that is 10 tokens per node.
</details>

<details>
<summary>Why is `GET` + `SET` not a rate limiter?</summary>

It is not atomic. Concurrent requests can read the same count and both allow, exceeding the limit. Use a Lua script or a single server-side operation.
</details>

<details>
<summary>Why is a fixed window worse than a sliding window?</summary>

A fixed window resets at a boundary, so a client can spend the full limit at the end of one window and again at the start of the next, producing a 2× burst.
</details>

<details>
<summary>What is the difference between a rate limit and a quota?</summary>

A rate limit protects availability over seconds or minutes and allows bursts. A quota enforces plan or billing over days or months and does not care about bursts.
</details>

<details>
<summary>When do you fail closed?</summary>

For anonymous traffic and security-sensitive routes such as login and OTP. Abuse risk or credential stuffing is worse than a short outage.
</details>

<details>
<summary>When do you fail open?</summary>

For paid and authenticated free-tier traffic, with a local cap to bound damage, and for quotas, where you allow and reconcile asynchronously.
</details>

<details>
<summary>Why is one Redis key per tenant a problem?</summary>

A tenant at 50K req/s maps to one shard. Sub-bucket sharding, local aggregation, and dedicated shards spread the load.
</details>

<details>
<summary>Why limit IPv6 by /64?</summary>

A single user typically controls a /64. Limiting by /128 lets an attacker rotate addresses within their allocation and bypass the limit.
</details>

<details>
<summary>Why use Redis `TIME` inside Lua?</summary>

Client clocks drift. Two nodes with seconds of skew can double-refill a bucket. The Redis server's time is the shared reference.
</details>

<details>
<summary>What does observe-only mode do?</summary>

It logs what would have been denied but allows the request. Use it before enforcing a new limit to measure false positives and set the threshold safely.
</details>

<details>
<summary>What breaks first at 10×?</summary>

Redis coordination and hot keys, then config propagation. The edge CPU is fast; the shared counter is the constraint.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Common path | Local token bucket | **p99 < 1 ms** |
| Coordination | Redis Lua every 100 ms | **1–3M decisions/s** |
| State | 10M active keys × 64 B | **~640 MB** |
| Overshoot | N × B worst case | **B = global / nodes / 10** |
| Algorithms | Token bucket, sliding window, GCRA | **Per route** |
| Hierarchy | IP → user → tenant → route → quota | **Cheapest first** |
| Failure | Paid open, anonymous closed, login closed | **Per traffic class** |
| Hot keys | Sub-buckets + local aggregation | **Spread the shard** |
| Quotas | Separate primitive, idempotent | **Reconcile async** |
| 10× | Redis, then config | **Name the order** |

**The one sentence:** *Decide locally, coordinate periodically, and fail by traffic class.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Token bucket** | Bucket of tokens refilled at a rate; each request consumes tokens |
| **Sliding window counter** | Weighted blend of the current and previous fixed windows |
| **GCRA** | Generic Cell Rate Algorithm; smooth rate with a tolerance |
| **Overshoot** | Requests allowed above the configured global limit |
| **Local bucket** | Per-edge-node bucket used for microsecond decisions |
| **Strict mode** | Every request checks Redis for exact global enforcement |
| **Fail-open** | Allow traffic when the limiter is unavailable |
| **Fail-closed** | Deny traffic when the limiter is unavailable |
| **Quota** | Long-term usage budget, distinct from a rate limit |
| **Observe-only** | Log would-be denials without enforcing them |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why local buckets plus Redis instead of one global counter?</summary>

A global counter per request adds latency and a shared dependency. Local buckets keep the common path fast; Redis periodically allocates tokens and keeps the aggregate near the global limit. The cost is bounded overshoot.

</details>

<details>
<summary>2. Derive the overshoot bound.</summary>

Worst-case instantaneous burst is N × B. Steady-state overshoot is nodes × rate × sync_interval. To bound the burst to 10%, set B = global_limit / nodes / 10. To bound the steady state, shorten the sync interval or lower the per-node rate.

</details>

<details>
<summary>3. Why is failure policy per traffic class?</summary>

Paid traffic values availability; anonymous traffic values abuse prevention; login values security; billing values revenue. One global policy either exposes abuse or causes outages. The policy must match the cost of each failure.

</details>

<details>
<summary>4. Why are rate limits and quotas different?</summary>

Rate limits protect availability over short windows and allow bursts. Quotas enforce plan or billing over long windows and do not care about bursts. A request can pass one and fail the other.

</details>

<details>
<summary>5. What breaks first at 10×?</summary>

Redis coordination and hot keys, then config propagation. The edge CPU scales with nodes; the shared counter and the control plane are the constraints.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **1M requests/s**, **1–3M decisions/s**.
2. **p99 < 1 ms** at the edge.
3. **10M active keys × 64 B ≈ 640 MB**.
4. **N × B** worst-case burst; **B = global / nodes / 10** for 10%.
5. **100 ms** sync interval; **10 s** config propagation.
6. **100M** unique keys; **10K** active policies.

</details>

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

- [URL shortener](url-shortener.md) — edge caching and abuse controls
- [Notification platform](notification-platform.md) — per-user rate limiting and delivery
- [Chat system](chat-system.md) — connection admission control and reconnect storms
- [Ride matching](ride-matching.md) — city-level isolation and assignment invariants
- [Redis deep dive](../../technologies/redis/README.md) — Lua, TTLs, and hot keys
- [Kafka deep dive](../../technologies/kafka/README.md) — sampled deny events
- [PostgreSQL deep dive](../../technologies/postgresql/README.md) — policy storage and audit

---

*Calibrated to: Principal Engineer interview at Stripe / Google / Cloudflare — 1M+ decisions/s, real overshoot and failure-policy trade-offs, no single point of failure.*

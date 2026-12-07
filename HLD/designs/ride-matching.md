# HLD: Ride Matching (Ride-Hailing Dispatch)

> **20M rides a day. 1M drivers moving. One driver, one ride, always.**
>
> The hard part is not the map. It is assigning a driver exactly once while 250K location updates per second mutate the index underneath you.

**Scale:** 20M rides/day · 1M concurrent drivers · 250K location updates/s<br>
**Target:** Principal / Staff Engineer — Uber, Lyft, Didi<br>
**Framework:** RESHADED · **Scope:** request, match, assign, track, price<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Redis](../../technologies/redis/README.md) · [Kafka](../../technologies/kafka/README.md) · [PostgreSQL](../../technologies/postgresql/README.md) · [Cassandra](../../technologies/cassandra/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the request and assignment paths |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend the invariant, the index, and the race |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Debug the design
- [ ] Interview simulator
- [ ] Flashcards
- [ ] Teach-back challenge

> [!TIP]
> This page is built to be played, not just read. Every `Predict` and `Choose` block has a hidden answer. Commit to an answer before you open it.

---

## The 30-Second Version

**Problem.** Ride matching is a real-time assignment problem over continuously moving supply. At 1,000 requests/s peak and 500K location updates/s, the system must answer "who is nearby?" in milliseconds while never assigning one driver to two rides.

**Solution.** Shard by city. Keep live driver state in an in-memory H3 index, expand rings until there are enough candidates, score with p90 ETA and acceptance probability, then assign through a conditional write. Protect the invariant with three layers: in-memory CAS, a partial unique index, and fencing tokens.

**Hardest part.** The geo index is eventually consistent, but assignment must be linearizable. Separating those two consistency levels is the whole design.

**One sentence.** *Approximate the map, exact the assignment.*

> [!IMPORTANT]
> A driver has at most one active ride — always. Every other decision is downstream of that invariant. If your design cannot state where it is enforced, you have not designed the system.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Ride requests | **20M/day → 1,000/s peak** | Sizes matching, dispatch, and PostgreSQL writes |
| Drivers | **1M concurrent** | The live index must fit in memory and update fast |
| Location updates | **250K/s avg, 500K/s peak** | The index is a write-heavy, real-time system |
| Single-attempt match | **~350 ms p99 to offer** | The 10 s target is retries, not one dispatch |
| Assignment invariant | **One active ride per driver** | The one thing that must never be approximate |

---

## The Big Picture

```mermaid
flowchart LR
    R[Rider app] --> M[Matching service]
    M --> G[(In-memory geo index<br/>H3 cells)]
    M --> D[Dispatch service]
    D --> P[(PostgreSQL<br/>rides + driver status)]
    D --> V[Driver app]
    V --> L[Location ingest]
    L --> G

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100

    class R,V client
    class M,D,L write
    class G,P storage
```

**The request path is the top row; the location path is the bottom loop.** The geo index is the fast, approximate view. PostgreSQL is the durable, exact record. They meet only at dispatch.

### Follow One Ride Request

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | Rider taps "Request" with an idempotency key | Rider app |
| **T+10 ms** | Auth, validation, and city routing complete | API gateway |
| **T+20 ms** | Ride row created in `requested` | PostgreSQL |
| **T+50 ms** | H3 k-ring expands until 10+ candidates are found | Geo index |
| **T+200 ms** | ETA computed in parallel for the top 20 candidates | ETA service |
| **T+220 ms** | Candidates scored and ranked | Matching service |
| **T+240 ms** | Conditional update leases the top driver | Dispatch |
| **T+340 ms** | Offer pushed to the driver with a 10 s TTL | Driver app |
| **T+10 s** | Driver accepts, declines, or the offer expires | Driver app |
| **T+10.1 s** | Accept transaction sets ride `accepted`, driver `en_route` | PostgreSQL |

> [!TIP]
> The ~350 ms figure is one dispatch attempt. The 10 s p99 target includes declines, timeouts, and re-matching. If you quote 350 ms as the end-to-end SLA, you have misread the design.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Double assignment** | "Check if the driver is free, then assign" | Three layers: in-memory CAS, partial unique index, fencing token |
| 2 | **Real-time geospatial index** | "Use Redis GEO and scan the radius" | City-sharded in-memory H3 index with leader-per-cell writes and replica reads |
| 3 | **Match quality under scarcity** | "Offer to the nearest driver" | p90 ETA, acceptance probability, fairness, and sequential offers with a parallel fallback |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can hold two consistency levels at once. Location is eventually consistent; assignment is linearizable. Candidates who use one model for both either overpay or break the invariant.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is the geo index allowed to be eventually consistent?</summary>

Because it is a candidate generator, not the assignment authority. A location that is 100 ms stale can still produce a good candidate list. The exact decision happens later, against the driver's authoritative state, through a conditional write.

</details>

<details>
<summary>Why does the assignment path need linearizability?</summary>

Because two concurrent riders must not both win the same driver. The winner is determined by a single conditional update on the driver's state; the loser must see a clear failure and be re-matched. Anything weaker allows double assignment.

</details>

<details>
<summary>What is the one sentence that captures the design?</summary>

*Approximate the map, exact the assignment.* The index is fast and stale-tolerant; the assignment is slow and exact.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand what is being asked, what it costs, and why the city is the unit of sharding.

### 1.1 Requirements: Separate Matching, Assignment, and Tracking

**Functional**

| # | Requirement |
|---|---|
| F1 | Rider requests a ride with pickup and drop-off |
| F2 | System matches the rider to the best available nearby driver |
| F3 | Driver receives an offer with ETA and fare estimate; accepts or declines |
| F4 | Real-time location tracking during pickup and trip |
| F5 | Fare calculation, surge pricing, and receipts |
| F6 | Cancellation by rider or driver with policy enforcement |
| F7 | Trip state machine visible to both parties |
| F8 | Driver supply heatmaps and demand forecasting for ops |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Match latency | p50 < 2 s, p99 < 10 s from request to offer |
| NF2 | Location ingest | 250K updates/s average, 500K/s peak |
| NF3 | Assignment correctness | A driver has at most one active ride — always |
| NF4 | Availability | 99.99% for active trips; 99.9% for new requests |
| NF5 | Location freshness | < 5 s for matching; < 2 s for active trip tracking |
| NF6 | Global | City-level isolation; one city's failure must not cascade |
| NF7 | Fairness | Drivers above a utilization floor get proportional offers |

**Out of scope:** payment processing, driver onboarding and background checks, routing engine internals, and fraud detection beyond basic GPS spoof checks.

> [!NOTE]
> **Interview lens:** Separate the **matching SLA** (p99 < 10 s, including retries), the **location freshness SLA** (< 5 s), and the **assignment invariant** (linearizable). They have different failure modes and different fixes.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| Rides/day | Stated | **20M/day** |
| Average requests/s | 20M / 86,400 | **~231/s** |
| Peak requests/s | 4.3× average | **1,000/s** |
| Concurrent drivers | Stated | **1M** |
| Location interval | 4 s moving, 15 s idle | — |
| Location writes/s | 1M / 4 | **250,000/s avg, 500,000/s peak** |
| Trip status events | 20M × 8 / 86,400 | **~1,850/s avg** |

**Storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Latest driver location | 1M × 120 B | **~120 MB — fits in RAM** |
| Location history | 250K/s × 100 B | **25 MB/s = 2.2 TB/day** |
| Location archive | Kafka 24 h + S3 Parquet 90 days | Analytics and disputes |
| Ride records | 20M × 2 KB | **40 GB/day; 14.6 TB/year** |
| Trip events | 20M × 8 × 300 B | **48 GB/day** |
| Driver documents | 5M × 5 MB | **25 TB → S3** |

**Latency budget (single match attempt)**

| Stage | Budget |
|---|---:|
| Request validation + auth | 10 ms |
| Candidate retrieval (H3 ring search) | 30 ms |
| ETA computation (parallel, 20 candidates) | 150 ms |
| Scoring + ranking | 20 ms |
| Assignment (conditional write) | 20 ms |
| Offer push to driver | 100 ms |
| **p99 to offer** | **~350 ms** |

**Matching funnel**

```text
Drivers in 2 km:              50–200
After availability filter:    20–60
After ETA/direction filter:   10–30
Scored and ranked:            10
Offered sequentially:         1 at a time
  or in parallel:             3 when supply is scarce
```

<details>
<summary>Show the location and storage derivations</summary>

**Why 250K location writes/s**

```text
1M drivers, moving update every 4 s:
1M / 4 = 250,000 updates/s average
Peak = 2× average = 500,000/s
```

Idle drivers update every 15 s, which lowers the real average; the 250K/s figure is the conservative sizing number.

**Why location history is 2.2 TB/day**

```text
250,000 updates/s × 100 B = 25 MB/s
25 MB/s × 86,400 s = 2.16 TB/day
```

Keep 24 hours in Kafka for replay and 90 days in S3 Parquet for analytics and dispute resolution.

**Why the live index is only ~120 MB**

```text
1M drivers × 120 B of state = 120 MB
Plus cell sets and replication overhead:
200–300 MB per city cluster
```

The live index is small enough to rebuild from Kafka in under a minute after a restart.

</details>

> [!TIP]
> **Anchor:** 20M rides/day is only **231 requests/s** average, but location ingest is **250K/s**. The read path for matching is small; the write path for locations is the real scale problem.

### 1.3 The Key Choice: City Sharding, H3 Cells, and a Three-Layer Invariant

| Layer | Technology | Why |
|---|---|---|
| Live driver location + status | In-memory geo index, H3 cells | 250K updates/s, millisecond radius queries |
| Location history | Kafka → S3 Parquet | Replay, analytics, dispute resolution |
| Ride/trip state | PostgreSQL (CockroachDB for multi-region) | ACID transitions, strong consistency |
| Trip event log | Kafka → Cassandra | Audit trail, exactly-once side effects |
| Driver/rider profiles | PostgreSQL + Redis cache | Relational data, low-latency reads |
| Surge pricing | Redis + Flink | Per-cell supply/demand counters, 1-minute windows |
| ETA model | Feature store + model server | Real-time traffic and historical travel times |
| Idempotency keys | Redis + PostgreSQL | Duplicate request suppression |

**Why a custom in-memory geo index?** Redis GEO is attractive: `GEOADD` and `GEOSEARCH` work out of the box. At 250K updates/s and 1M drivers, it has two problems. Every update is a write to a sorted set, and hot city cells concentrate load. Radius queries also return every member in the radius; filtering 500 drivers per request in the application is wasteful.

**Design:** a sharded in-memory index per city, keyed by H3 cell.

```text
City shard (e.g., "san-francisco") owns:
  Map<H3Cell, Set<DriverId>>        // resolution 8 (~0.7 km²)
  Map<DriverId, DriverState>        // location, heading, status, last_update
  Ring expansion: cell + k-ring(1), k-ring(2), ... up to 5 km
```

H3 resolution 8 gives ~0.74 km² cells; a 2 km radius touches ~20–30 cells. A k-ring query is O(cells + drivers in cells), typically under 1 ms. The index is replicated across 3 nodes per city with a leader per cell for writes; reads can be served by any replica with a small staleness bound.

**Why per-city sharding?** A city is a natural isolation boundary: supply and demand are local, failures should not cascade, and the working set is small. Route by `city_id`, not by rider geohash, because a rider near a city border should still be served by the city that owns the pickup zone.

<details>
<summary>Show the data model</summary>

**PostgreSQL: `rides`**

```sql
CREATE TABLE rides (
    ride_id         UUID PRIMARY KEY,
    rider_id        UUID NOT NULL,
    driver_id       UUID,
    city_id         TEXT NOT NULL,
    status          TEXT NOT NULL,  -- requested|matching|offered|accepted|
                                    -- arrived|in_progress|completed|cancelled
    pickup_h3       TEXT NOT NULL,
    pickup_lat      DOUBLE PRECISION NOT NULL,
    pickup_lng      DOUBLE PRECISION NOT NULL,
    dropoff_lat     DOUBLE PRECISION NOT NULL,
    dropoff_lng     DOUBLE PRECISION NOT NULL,
    requested_at    TIMESTAMPTZ NOT NULL,
    accepted_at     TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    version         BIGINT NOT NULL DEFAULT 0,
    idempotency_key TEXT UNIQUE
);
CREATE INDEX rides_active_driver ON rides(driver_id)
    WHERE status IN ('accepted','arrived','in_progress');
```

The partial unique index is the database-level guarantee:

```sql
CREATE UNIQUE INDEX one_active_ride_per_driver
    ON rides(driver_id)
    WHERE status IN ('accepted','arrived','in_progress');
```

**PostgreSQL: `driver_status`**

```sql
CREATE TABLE driver_status (
    driver_id   UUID PRIMARY KEY,
    status      TEXT NOT NULL,  -- offline|online|offered|en_route|on_trip
    ride_id     UUID,
    updated_at  TIMESTAMPTZ NOT NULL,
    version     BIGINT NOT NULL
);
```

**Kafka: `driver-locations`**

```json
{
  "driver_id": "drv_123",
  "lat": 37.7749,
  "lng": -122.4194,
  "heading": 270,
  "speed_mps": 8.2,
  "accuracy_m": 5,
  "status": "online",
  "ts": 1733568000123
}
```

Partition by `city_id` so all updates in a city are ordered on one partition set; within a city, key by `driver_id` for per-driver ordering.

</details>

> [!IMPORTANT]
> The partial unique index is not a performance optimization. It is the durable proof of the invariant. The in-memory CAS is the fast path; the index is what remains true after a crash, a partition, or a bug.

### Predict Before You Scroll

> **Predict:** Why shard by `city_id` instead of `driver_id` or a global geohash?

<details>
<summary>Reveal</summary>

Cities are the natural unit of supply, demand, regulation, and failure isolation. A city's working set is small, and a failure there should not cascade globally. Sharding by `driver_id` would scatter a single city's candidate set across the cluster, turning every radius query into a fan-out. A global geohash ignores city boundaries and regulatory ownership.

</details>

### Checkpoint 2 — The Math

<details>
<summary>Why is location ingest the real scale problem, not ride requests?</summary>

Ride requests peak at 1,000/s. Location updates peak at 500K/s — 500× more. The matching read path is small; the write path that keeps the index fresh is the hard part. That is why the index is in memory and sharded by city.

</details>

<details>
<summary>Why does the live index fit in memory when location history is 2.2 TB/day?</summary>

The live index keeps only the latest state per driver: 1M × 120 B ≈ 120 MB. History keeps every update for analytics and disputes. The current state is tiny; the time series is huge.

</details>

<details>
<summary>Why is the single-attempt p99 ~350 ms when the SLA is 10 s?</summary>

The 350 ms is one dispatch attempt: candidate retrieval, ETA, scoring, assignment, and offer push. The 10 s target includes driver declines, 10 s offer timeouts, re-ranking, and up to five candidates. The SLA is end-to-end, not per attempt.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the request path and the assignment path, and know where the invariant is enforced.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Clients
        RA[Rider App]
        DA[Driver App]
    end

    subgraph Edge
        GW[API Gateway<br/>auth, rate limit, city routing]
        WSS[Location WebSocket Ingest]
    end

    subgraph RealTime
        LI[Location Ingest Service]
        GX[(In-Memory Geo Index<br/>per city, H3 cells)]
        MS[Matching Service]
        DS[Dispatch Service<br/>offers + timeouts]
        SS[Surge Service]
    end

    subgraph Durable
        PG[(PostgreSQL<br/>rides, driver_status)]
        K[(Kafka<br/>locations, trip events)]
        C[(Cassandra<br/>trip event log)]
        S3[(S3<br/>location history)]
    end

    subgraph Supporting
        ETA[ETA Service]
        PAY[Payments]
        NOTIF[Notification Service]
    end

    RA --> GW --> MS
    DA -->|location every 4s| WSS --> LI --> GX
    LI --> K --> S3
    MS --> GX
    MS --> ETA
    MS --> DS
    DS -->|offer| DA
    DA -->|accept| GW --> PG
    MS --> PG
    PG --> K --> C
    SS --> MS
    PG --> PAY
    DS --> NOTIF

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class RA,DA,GW,WSS client
    class LI,MS,DS,SS,PAY,NOTIF write
    class GX,PG,K,C,S3 storage
    class ETA read
```

**The real-time path is the left half; the durable path is the right half.** The geo index is the fast candidate view, PostgreSQL is the exact assignment record, and Kafka carries the history that rebuilds the index after a restart.

### 2.2 Ride Request and Assignment Path

| Step | What happens | Why | Latency |
|---|---|---|---|
| 1 | Rider `POST /v1/rides` with pickup, drop-off, product, and idempotency key | Safe retries | — |
| 2 | Gateway routes to the Matching Service for the city | City is the isolation unit | ~10 ms |
| 3 | Create ride row in `requested`, idempotent on the key | Durable request | ~10 ms |
| 4 | H3 k-ring expands until 10+ available drivers within 5 km | Candidate generation | ~30 ms |
| 5 | ETA computed in parallel for the top 20 candidates; filter ETA > 8 min | Quality filter | ~150 ms |
| 6 | Score by ETA, acceptance probability, fairness, direction, surge | Rank candidates | ~20 ms |
| 7 | Conditional update leases the top driver with a 10 s offer TTL | Prevent double offer | ~20 ms |
| 8 | Offer pushed to the driver; decline or timeout re-ranks the next candidate | Sequential dispatch | ~100 ms |
| 9 | Accept transaction sets ride `accepted`, driver `en_route` | Enforce the invariant | ~20 ms |
| 10 | Both apps subscribe to trip updates at 2 s intervals | Live tracking | async |

**Scoring function:**

```text
score = 0.45 · (1 - pickup_eta_p90 / max_eta)
      + 0.20 · acceptance_probability(driver, pickup, hour)
      + 0.15 · direction_match(driver_heading, pickup_bearing)
      + 0.10 · driver_fairness(idle_time, recent_offers)
      + 0.10 · (1 - surge_multiplier / max_surge)
```

**Why p90 ETA, not p50?** Promising the median arrival produces a promise the system misses half the time. Matching uses the 90th-percentile pickup ETA to set expectations the driver can actually meet.

> [!IMPORTANT]
> The dispatch lease and the accept transaction are different steps. The lease prevents two offers from targeting the same driver; the accept transaction is what creates the durable active ride. The invariant is enforced at both.

### 2.3 Trip State Machine

```mermaid
flowchart LR
    R[requested] --> M[matching]
    M --> O[offered]
    O -->|accept| A[accepted]
    O -->|decline / timeout| M
    A --> AR[arrived]
    AR --> IP[in_progress]
    IP --> C[completed]
    R --> X[cancelled]
    M --> X
    A --> X

    classDef state fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef done fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class R,M,O,A,AR,IP state
    class C done
    class X risk
```

Every transition is a compare-and-set on `(ride_id, version)` with an allowed-from check. Invalid transitions return `409 Conflict` and are logged; they signal duplicate clients or a race, not a normal condition.

### 2.4 APIs

#### Request ride

```http
POST /v1/rides
Authorization: Bearer <rider-token>
Idempotency-Key: 018f3c2e-...

{
  "pickup":  { "lat": 37.7749, "lng": -122.4194, "address": "..." },
  "dropoff": { "lat": 37.8044, "lng": -122.2712, "address": "..." },
  "product": "standard",
  "payment_method_id": "pm_123"
}
```

```json
202 Accepted
{
  "ride_id": "ride_01J8...",
  "status": "matching",
  "estimated_pickup_s": 240,
  "fare_estimate": { "min": 14.50, "max": 18.20, "currency": "USD" },
  "surge_multiplier": 1.2
}
```

**Errors:** `400` invalid pickup or drop-off, `401` unauthenticated, `409` idempotency conflict, `429` rate limited, `503` no matching capacity with `Retry-After`.

#### Driver offer

```http
POST /v1/drivers/offers/{offer_id}/accept
POST /v1/drivers/offers/{offer_id}/decline   { "reason": "too_far" }
```

```json
200 OK
{
  "ride_id": "ride_01J8...",
  "status": "accepted",
  "pickup": { "lat": 37.7749, "lng": -122.4194 },
  "rider": { "first_name": "Ada", "rating": 4.9 },
  "eta_s": 240
}
```

**Errors:** `409` offer expired or already taken, `410` ride cancelled, `422` driver not eligible.

#### Location ingest

```http
POST /v1/drivers/location
{
  "lat": 37.7750, "lng": -122.4190, "heading": 270,
  "speed_mps": 8.2, "accuracy_m": 5, "ts": 1733568000123
}
```

Returns `204 No Content`. The path is fire-and-forget; the driver app batches up to five updates when connectivity is poor.

#### Trip status and cancellation

```http
GET  /v1/rides/{ride_id}
POST /v1/rides/{ride_id}/cancel   { "reason": "rider_not_ready" }
```

The status response includes driver, ETA, route polyline, current fare, and `version`. Cancellation returns the fee, if any, and the final state.

<details>
<summary>Show the error and idempotency contract</summary>

| Status | Meaning | Client action |
|---|---|---|
| `409 OFFER_EXPIRED` | The 10 s TTL elapsed | Return to matching; show "finding another driver" |
| `409 OFFER_TAKEN` | Another rider won the driver | Re-match; do not retry the same offer |
| `410 RIDE_CANCELLED` | Rider or driver cancelled | Stop tracking; show the final state |
| `422 DRIVER_NOT_ELIGIBLE` | Vehicle, document, or region mismatch | Remove the offer; alert ops if repeated |
| `503 NO_CAPACITY` | City admission control shed the request | Show ETA and let the rider opt in |

The ride request is idempotent on `Idempotency-Key`. The accept is idempotent on `(ride_id, driver_id)`: a retry returns the existing accepted ride instead of a duplicate error.

</details>

### Choose the Right Consistency

> **Question:** The geo index and the assignment path use different consistency levels. Which statement is correct?

| Option | Claim |
|---|---|
| **A** | Both must be linearizable, because location affects assignment |
| **B** | Both can be eventually consistent, because the rider can retry |
| **C** | The index is eventually consistent; assignment is linearizable |
| **D** | The index is linearizable; assignment is eventually consistent |

<details>
<summary>Reveal the answer</summary>

**C.** The index is a fast, stale-tolerant candidate generator. Assignment is a single conditional write against authoritative state. Making the index linearizable would be expensive and unnecessary; making assignment eventual would allow double assignment.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the request path from memory. Where is the first durable write?</summary>

Rider → API gateway → Matching Service → geo index (candidates) → ETA → score → Dispatch → conditional lease → offer.

The first durable write is the ride row in `requested`, before candidate retrieval. The assignment becomes durable at accept, when the ride and driver state change in one transaction.

</details>

<details>
<summary>Why is the ride row created before a driver is found?</summary>

So the request is durable and idempotent even if matching crashes. The ride can be retried, re-matched, or cancelled without losing the rider's intent. Creating it only after a driver accepts would make the request fragile and hard to audit.

</details>

<details>
<summary>Why does the state machine use compare-and-set instead of last-write-wins?</summary>

Last-write-wins can move a ride backward, for example from `accepted` to `matching` after a stale retry. CAS on `(ride_id, version)` with an allowed-from check rejects invalid transitions and surfaces races as `409` instead of corrupting state.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is one of the three hard problems, plus surge and trust.

### 3.1 Geospatial Index and Candidate Retrieval

**H3 vs S2 vs geohash:**

| Index | Cell shape | Strengths | Weaknesses |
|---|---|---|---|
| Geohash | Rectangle, lat/lon distortion | Simple, string prefix | Uneven cell area, pole distortion |
| S2 | Quadrilateral on a sphere | Uniform-ish, hierarchical, global | Complex API, 64-bit cell IDs |
| **H3** | Hexagon | Uniform neighbor distance, k-ring queries, good for dispatch | Slightly more complex indexing |

**Decision:** H3 at resolution 8, about 0.74 km² per cell. A hexagon has six equidistant neighbors, so ring expansion has no corner bias. That matters when searching "within 2 km" because a square grid over-fetches corners.

**Index structure per city:**

```text
class CityGeoIndex {
  Map<CellId, Set<DriverId>> cellDrivers;
  Map<DriverId, DriverState> drivers;  // lat, lng, heading, status, ts
  // Writes: on location update, remove from old cell set if cell changed,
  //         add to new cell set, update driver state. O(1).
  // Query: for ring r = 0..5, collect drivers in k-ring(pickup, r);
  //        stop when >= 10 available candidates or r = 5.
}
```

**Hot cell problem:** downtown at rush hour has 5,000 drivers in one cell. A naive `Set<DriverId>` scan is 5,000 iterations per request; at 1,000 requests/s that is 5M iterations/s. Mitigations:

1. **Cap the set scan** at 200 drivers per cell, sampled randomly. Matching quality is unaffected because the top 10 are usually within the first 200 by recency.
2. **Sub-cell buckets** at resolution 9, about 0.1 km², for dense areas; query the seven sub-cells around the pickup.
3. **Availability bitmap:** a per-cell roaring bitmap of available drivers; intersect with the cell set before materializing IDs.

**Update throughput:** 250K updates/s across 500 cities is 500 updates/s per city, trivial for one process. The global fleet is sharded by city; each city's index is replicated three times for read scale and failover. The leader handles writes; followers serve reads with replication lag under 100 ms.

**Stale location handling:** every driver state carries `last_update`. Candidates older than 15 seconds are excluded from matching because the driver may have lost connectivity. During an active trip, a 2-second staleness threshold triggers a "GPS signal lost" warning to the rider.

> [!WARNING]
> A global Redis GEO sorted set is the obvious answer and the wrong one at 250K updates/s. The update cost and the post-filtering cost both grow with the city's density. Shard by city and index by cell.

### 3.2 Assignment Consistency: One Driver, One Ride

The central invariant: **a driver must never be assigned to two active rides.** This is a linearizability requirement on the driver's state.

**Three layers of defense:**

1. **In-memory lease (fast path):** Dispatch performs a compare-and-set on the driver's state in the geo index, then mirrors the lease to `driver_status` for audit:
   ```text
   CAS(driver_id, expected_version, {status: OFFERED, ride_id: X, offer_expires: now+10s})
   ```
   Only one offer can win. This is atomic on the city shard's leader.

2. **Database constraint (durable backstop):** the partial unique index `one_active_ride_per_driver` on `rides(driver_id) WHERE status IN (...)` makes a double assignment impossible even if the in-memory state is corrupted or split-brained. The accept transaction updates the ride and `driver_status` atomically; a second accept hits the unique index and fails with `23505`.

3. **Fencing token (split-brain protection):** every driver lease carries a monotonically increasing `fence` value from the city leader. If a leader loses its lease in a network partition and a new leader takes over, the new leader's fence is higher. Any write from the old leader with a lower fence is rejected by the database or the dispatch bus.

**Offer timeout race:** the driver taps "accept" at the same moment the offer expires.

```text
Dispatch: UPDATE driver_status SET status='online', version=version+1
          WHERE driver_id=D AND version=V AND offer_expires < now();
Driver:   UPDATE rides SET status='accepted', driver_id=D, version=version+1
          WHERE ride_id=X AND status='offered' AND version=V;
```

Both are conditional. Exactly one wins; the loser gets a clear error (`OFFER_EXPIRED` or `OFFER_TAKEN`) and the client shows the right message.

**Idempotent accept:** the driver app may retry the accept after a network timeout. The accept endpoint keys on `(ride_id, driver_id)` and returns the existing accepted ride if the state already matches, rather than erroring.

> [!NOTE]
> **Interview lens:** One layer is a hope; three is a proof. The in-memory CAS handles the common race, the unique index handles corruption and failover, and the fence handles split-brain. Be ready to explain what each layer catches that the others do not.

### Debug the Design

> **Scenario:** A candidate uses a single Redis GEO sorted set for driver locations, checks `driver.status == "online"` in the application, then writes `driver_id` to the ride row. They add a unique index on `rides(driver_id)` for active rides. What breaks?

<details>
<summary>Reveal the bugs</summary>

Three problems. First, the check-then-write is not atomic: two matching workers can both read `online` and both write, and the unique index only saves the second one at the database, after the offer was already sent. Second, Redis GEO is a single hot key set at 250K updates/s; the city's load concentrates. Third, the unique index covers only `accepted` rides, not offers, so two riders can hold live offers for the same driver and both experience a confusing failure.

The fix is the three-layer design: an atomic lease in the city index before the offer, a partial unique index as the durable backstop, and a fencing token for split-brain.

</details>

### Interviewer Interrupt

> **Interviewer:** "The driver accepts at the same instant the offer expires. Who wins?"

<details>
<summary>Model answer</summary>

Exactly one conditional write wins. The dispatch expiry updates `driver_status` only if `version = V` and `offer_expires < now()`. The accept updates the ride only if `status = 'offered'` and `version = V`. If expiry wins, the accept gets `OFFER_EXPIRED`; if accept wins, the expiry update affects zero rows. The client shows the matching error and re-matches if needed.

</details>

### 3.3 ETA and Scoring

**ETA service:** a hybrid model.

- **Routing engine** (OSRM, Valhalla, or a commercial provider) gives free-flow travel time.
- **Historical traffic** by road segment and time of day adjusts the baseline.
- **Real-time speed** from aggregated driver GPS on the same segment adjusts further.
- **ML correction** (gradient-boosted trees) on distance, road class, hour, weather, event calendar, and driver speed.

Output: p50 and p90 ETA. Matching uses **p90 pickup ETA** to avoid promising a 2-minute pickup that is actually 6 minutes.

**Scoring:** the weights are tuned per city through offline replay and online A/B tests. **Fairness** matters: if the same 10% of drivers get all offers, supply churns. The fairness term boosts drivers with high idle time and few recent offers, capped so it cannot override a 5-minute ETA difference.

**Acceptance probability:** a logistic model trained on historical offers. Features include distance, ETA, surge, the driver's recent acceptance rate, direction, and time of day. Offering to a driver who is 90% likely to decline wastes 10 seconds; the score should prefer a slightly farther driver who will accept.

### Decision Fork: Sequential or Parallel Offers?

> **Choose:** You are matching in a low-supply cell. Do you offer to one driver at a time or three in parallel?

<details>
<summary>Reveal the recommendation</summary>

Sequential by default. Parallel-3 only when the cell's supply/demand ratio is below 0.5 **and** the rider has already waited more than 20 seconds. Parallel offers are faster but create a winner-take-all race: three drivers may accept, and the losers need compensation and a priority boost on their next offer. The same conditional update resolves the race.

</details>

> [!TIP]
> The scoring function is not the interview. The interview is why p90 beats p50, why acceptance probability matters, and why fairness is a supply-retention mechanism, not charity.

### 3.4 Surge Pricing

Surge is a control loop, not a pricing gimmick. It balances supply and demand in a cell.

```text
Every 60 seconds, per H3 resolution 7 cell (~5 km²):
  demand = ride requests in the last 5 minutes
  supply = available drivers weighted by acceptance rate
  ratio  = demand / max(supply, 1)
  surge  = clamp(1.0, 3.0, f(ratio))   // smooth step, not linear
  publish to Redis with a 2-minute TTL
```

**Smoothing:** a raw ratio oscillates violently. Apply exponential smoothing (`surge_t = 0.7·surge_{t-1} + 0.3·target`) and cap the change per minute at ±20%. Riders should not see 1.2× become 2.8× in 30 seconds.

**Hysteresis:** a cell enters surge at ratio 1.3 but exits at 1.1. Without hysteresis, cells flap around the threshold.

**Fairness and regulation:** some jurisdictions cap surge or require disclosure. The pricing service must be policy-driven per city, with an audit log of every multiplier applied. The algorithm is easy; the governance is not.

> **Predict:** What happens if you remove hysteresis from the surge controller?

<details>
<summary>Reveal</summary>

The cell oscillates around the threshold: surge turns on, demand drops, surge turns off, demand returns. Riders see unstable prices, drivers see unstable incentives, and the control loop amplifies the oscillation instead of damping it. Hysteresis makes the state sticky.

</details>

### 3.5 GPS Spoofing and Trust

A driver can fake GPS to appear in a high-surge cell or to complete trips faster.

| Signal | Detection |
|---|---|
| Teleportation | Implausible speed between consecutive points, over 200 km/h |
| Mock location flag | Android `isFromMockProvider`, iOS motion anomalies |
| Route adherence | GPS path deviates from the road network |
| Device integrity | Root or jailbreak signals, emulator detection |
| Collusion | Rider and driver repeatedly matched with no movement |
| Sensor fusion | Accelerometer and gyroscope disagree with GPS |

Flagged trips go to a review queue; repeat offenders are suspended. Do not auto-cancel on a single anomaly because GPS in dense cities is noisy. Use a risk score and require multiple signals.

> [!CAUTION]
> Auto-cancelling on one GPS anomaly punishes drivers in dense cities and tunnels. Trust is a risk score, not a binary check.

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why three layers for the assignment invariant instead of one strong database constraint?</summary>

The database constraint is durable but late: it fires after the offer and accept, so the loser has already had a bad experience. The in-memory CAS prevents the race before the offer. The unique index survives crashes and split-brain. The fencing token stops an old leader from writing after losing its lease. Each layer catches a different failure.

</details>

<details>
<summary>Why is the H3 cell size 0.74 km² and the surge cell 5 km²?</summary>

Matching needs fine granularity: a 2 km radius touches 20–30 resolution-8 cells, which keeps candidate retrieval fast and local. Surge needs stability: a 5 km² resolution-7 cell aggregates enough demand and supply to avoid noise. Different jobs, different cell sizes.

</details>

<details>
<summary>What does the driver's acceptance probability protect?</summary>

Latency and rider experience. Offering to a driver who is likely to decline burns the 10 s offer TTL and delays the match. A slightly farther driver who will accept is often the better choice. The model is a ranking signal, not a guarantee.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Location ingest | 500K/s peak | Batch on device, compress, partition by city |
| 2 | City geo index leader | Write serialization per city | Shard by H3 cell within a city; 3 replicas |
| 3 | Matching CPU | ETA calls × candidates | Cache ETA per (pickup cell, driver cell); parallel calls |
| 4 | PostgreSQL ride writes | 1,000 requests/s peak | Partition by city; CockroachDB for multi-region |
| 5 | Dispatch / notification | Offer fanout | Batch by gateway; push provider backoff |
| 6 | Surge computation | 500 cities × cells | Flink windows, pre-aggregated counters |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Geo index leader crash | Matching pauses in one city | Leader health, election | Follower election < 5 s; drivers keep sending locations to Kafka; rebuild | A few seconds of "finding a driver" |
| Location ingest backlog | Stale driver positions | Consumer lag, staleness | Exclude drivers with `last_update` > 15 s; widen radius | Longer wait, fewer candidates |
| PostgreSQL primary failover | Ride writes fail briefly | Primary health | 30–60 s failover; clients retry with idempotency keys | A short delay, then the same ride |
| Double assignment | Two riders, one driver | Invariant check | Partial unique index rejects the second; dispatch re-matches | One rider gets a new driver |
| Offer storm / driver app crash | Offer expires | TTL | 10 s TTL; re-match automatically; driver marked `online` | "Finding another driver" |
| Surge service down | No price adjustment | Pricing health | Fall back to last known multiplier; cap at 1.0 if stale > 10 min | A stable or lower price |
| ETA service down | No ranking signal | ETA errors | Haversine distance and average speed; degrade quality, not availability | A less optimal match |
| City network partition | City isolated | Cross-city health | City continues on local replicas; cross-city trips fail fast | Local rides work; cross-city fails clearly |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Driver assignment | Linearizable | One active ride per driver |
| Ride state transition | Strong: CAS plus version | No invalid transitions |
| Location index | Eventual within 100 ms | Freshness matters more than perfect order |
| Surge multiplier | Eventual, 1-minute windows | Pricing can lag demand briefly |
| Fare calculation | Strong at completion | Financial correctness |

### Degraded Modes

1. **Widen and wait:** if no driver is found within 2 km, expand to 5 km, then 10 km; after 60 s, offer a scheduled pickup or a competitor handoff if the product allows.
2. **Manual dispatch:** ops can assign a driver to a ride when automation fails; the same CAS path enforces the invariant.
3. **Read-only trip mode:** during a database failover, active trips continue with in-memory state and event logging; state reconciles when the database returns.
4. **Surge freeze:** if pricing is uncertain, freeze at the last known multiplier rather than charging an uncomputed price.

---

## At 10× Scale

At 200M rides/day and 10M concurrent drivers:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Location ingest | 5M updates/s | Batch harder, compress, regional ingest cells |
| City geo index | 10M drivers, hot cells | Sub-cell sharding, more replicas, per-cell leaders |
| Matching CPU | 10K requests/s × 20 ETA calls | ETA caching, candidate pre-filtering, batch scoring |
| PostgreSQL writes | 10K rides/s | Partition by city and month; regional clusters |
| Dispatch | 10K offers/s | Batch by gateway; edge push |
| Surge | 5,000 cities | Flink windows; pre-aggregated counters |
| Cross-city trips | More boundary cases | Handoff protocol with explicit ownership |

> [!IMPORTANT]
> At 10×, the first bottleneck is **location ingest**, not matching. The second is the **city geo index leader** for the busiest cities. Principal candidates name the write path before the read path.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Check-then-write assignment | Two workers can both see `online` | Atomic CAS lease plus unique index |
| One global Redis GEO index | 250K updates/s concentrates on hot keys | City-sharded in-memory H3 index |
| Geohash rectangles for radius search | Corner over-fetch and distortion | H3 hexagons with k-ring expansion |
| Use p50 ETA for matching | Half the pickups miss the promise | Use p90 pickup ETA |
| Offer to the nearest driver only | High decline rate wastes the TTL | Score acceptance probability and fairness |
| Surge as a raw ratio | Prices oscillate violently | Smoothing, hysteresis, per-minute caps |
| Auto-cancel on one GPS anomaly | Dense cities and tunnels produce false positives | Risk score with multiple signals |
| Global sharding by driver | A city query fans out across the cluster | Shard by city |

### Spot the Mistake

> A candidate stores all driver locations in one Redis GEO sorted set, checks availability in application code, and relies on a unique index on `rides(driver_id)` to prevent double assignment. What breaks at 1,000 requests/s?

<details>
<summary>Answer</summary>

The check-then-write is racy: two workers can both see the driver as free and both send offers. The unique index only rejects the second write after the offer, so the loser has already had a bad experience. The single Redis GEO set also concentrates 250K updates/s and hot-city load. The fix is a city-sharded index with an atomic lease before the offer, a partial unique index as a durable backstop, and fencing for split-brain.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| City-level sharding | Global index or driver sharding | Isolation, locality, small working set | The product becomes one global marketplace |
| H3 resolution 8 | Geohash or S2 | Uniform neighbor distance; k-ring queries | The mapping stack standardizes on S2 |
| In-memory index | Redis GEO | 250K updates/s, post-filtering cost | Update volume drops and Redis GEO suffices |
| Three-layer invariant | One database constraint | Fast path plus durable proof plus split-brain safety | The database supports global linearizable leases |
| Sequential offers | Parallel offers | Clean UX, no compensation | Supply is scarce and riders tolerate races |
| p90 ETA | p50 ETA | Promises must be meetable | The ETA model becomes highly accurate |
| Smoothed surge with hysteresis | Raw demand/supply ratio | Stable prices and incentives | The market needs instant price discovery |
| Risk-score spoof detection | Auto-cancel on anomaly | Avoid false positives in dense cities | Sensors become reliable enough for binary checks |
| 10 s offer TTL | 30 s TTL | Keeps riders moving; enough time to decide | Drivers need more time in low-connectivity areas |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and scale | Do you separate matching, assignment, and tracking? |
| 5–10 | Estimate requests, locations, storage | Can you do the 250K/s location math? |
| 10–20 | Draw the request and assignment paths | Is the invariant enforced before the offer? |
| 20–30 | Deep dive: geo index | Can you defend H3 and city sharding? |
| 30–38 | Deep dive: assignment race and ETA | Do you know the three layers and p90? |
| 38–43 | Failure modes, surge, spoofing | Do you know what the user sees? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses scale | States QPS and SLAs | Separates matching, assignment, and tracking |
| Design | Boxes without flows | Correct request and assignment paths | Explains where the invariant is enforced |
| Depth | Check-then-write | CAS plus unique index | Adds fencing, hot cells, p90 ETA, surge control |
| Communication | Jumps to tools | Structured | Leads with "approximate the map, exact the assignment" |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "Ride matching is real-time assignment over moving supply. The invariant is one active ride per driver."
2. **Scale:** 20M rides/day ≈ 231/s, 1K/s peak; 1M drivers; 250K location updates/s, 500K/s peak.
3. **Isolation:** shard by city; a city is the unit of supply, regulation, and failure.
4. **Index:** in-memory H3 resolution 8; k-ring until 10 candidates; 120 MB of live state.
5. **Score:** p90 ETA, acceptance probability, fairness, direction, surge.
6. **Assign:** CAS lease, 10 s offer TTL, accept transaction, partial unique index, fencing token.
7. **Surge:** per-cell control loop with smoothing, hysteresis, and policy caps.
8. **Failure:** leader crash → election; stale locations → exclude; DB failover → retry; no supply → widen.
9. **Close:** "Approximate the map, exact the assignment."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you handle a driver who accepts but never moves?

<details>
<summary>Model answer</summary>

The trip state machine detects no movement toward pickup within 3 minutes, or a deviation over 500 m, warns the driver, then allows the rider to cancel without a fee and re-match with priority. The driver's acceptance rate and priority are penalized. The system must distinguish "stuck in traffic" from "not coming" using route ETA versus elapsed time, not raw distance.

**What earns the point:** using route ETA, not distance, to distinguish traffic from no-show.

</details>

### Q2. How would you support scheduled rides?

<details>
<summary>Model answer</summary>

Scheduled rides are a separate queue keyed by pickup time. At T-30 minutes, the matching service creates a normal ride request with a "scheduled" flag and a wider radius; at T-10, it escalates to parallel offers. The hard part is supply planning: you need to reserve drivers, which is a forecasting problem, not a matching one.

**What earns the point:** recognizing that scheduled rides are a supply-planning problem.

</details>

### Q3. How do you prevent the matching service from thrashing when supply is low?

<details>
<summary>Model answer</summary>

Add global per-city admission control: if the estimated wait exceeds 15 minutes, stop accepting new standard requests, or show a clear ETA and let the rider opt in. Thrashing comes from accepting requests you cannot serve; the queue must be bounded.

**What earns the point:** bounding the queue instead of retrying forever.

</details>

### Q4. How do you handle cross-city trips?

<details>
<summary>Model answer</summary>

The ride is owned by the pickup city. The drop-off may be outside the city; the trip continues under the pickup city's state machine, and the driver becomes unavailable in the destination city's index until the trip ends. A handoff protocol transfers ownership at the boundary if the destination city must manage the drop-off, for example because of different regulations.

**What earns the point:** explicit ownership and a handoff boundary.

</details>

### Q5. What is the hardest part of this system?

<details>
<summary>Model answer</summary>

The combination of real-time geospatial state and a hard assignment invariant. Location data is inherently eventually consistent, but assignment must be linearizable. The design separates them: the geo index is an approximate, fast candidate generator; the assignment path is a slow, exact, conditional write. Confusing those two consistency levels is the classic failure.

**What earns the point:** naming the two consistency levels and keeping them separate.

</details>

### Q6. How would you test the double-assignment invariant?

<details>
<summary>Model answer</summary>

Property-based tests that generate concurrent accept, decline, and timeout events for the same driver and assert that at most one ride reaches `accepted`. Chaos tests that kill the city leader mid-offer and verify the fencing token prevents the old leader from committing. A production invariant check: a periodic query for drivers with more than one active ride must return zero; alert if not.

**What earns the point:** combining property tests, chaos tests, and a production invariant check.

</details>

---

## Flashcards

<details>
<summary>Why shard by city?</summary>

A city is the natural unit of supply, demand, regulation, and failure isolation. The working set is small, and one city's failure must not cascade. Sharding by driver would scatter a city's candidates across the cluster.
</details>

<details>
<summary>Why H3 instead of geohash?</summary>

H3 hexagons have six equidistant neighbors, so k-ring expansion has no corner bias. Geohash rectangles distort cell area and over-fetch corners for radius queries.
</details>

<details>
<summary>Why is the live driver index only ~120 MB?</summary>

It stores only the latest state per driver: 1M × 120 B ≈ 120 MB. The 2.2 TB/day figure is location history, not current state.
</details>

<details>
<summary>What are the three layers of the assignment invariant?</summary>

In-memory CAS lease before the offer, a partial unique index on active rides as the durable backstop, and a fencing token to reject writes from an old city leader.
</details>

<details>
<summary>Why is the geo index eventually consistent but assignment linearizable?</summary>

The index is a candidate generator; 100 ms of staleness still yields good candidates. Assignment decides who wins the driver, so it must be exact.
</details>

<details>
<summary>What happens when accept and offer expiry race?</summary>

Both are conditional writes. Exactly one wins. The loser gets `OFFER_EXPIRED` or `OFFER_TAKEN`, and the rider is re-matched if needed.
</details>

<details>
<summary>Why use p90 ETA for matching?</summary>

p50 promises an arrival the system misses half the time. p90 sets an expectation the driver can actually meet, at the cost of a slightly more conservative estimate.
</details>

<details>
<summary>Why does acceptance probability matter in scoring?</summary>

Offering to a driver who is likely to decline burns the 10 s TTL and delays the match. A slightly farther driver who will accept is often better.
</details>

<details>
<summary>When do you use parallel offers?</summary>

Only when the cell's supply/demand ratio is below 0.5 and the rider has waited more than 20 seconds. Parallel offers need a winner-take-all race and compensation for losers.
</details>

<details>
<summary>Why smooth surge and add hysteresis?</summary>

A raw ratio oscillates. Exponential smoothing and a per-minute cap stabilize prices; hysteresis prevents the cell from flapping around the surge threshold.
</details>

<details>
<summary>What is the hot cell problem?</summary>

A dense cell can hold thousands of drivers. Scanning the whole set per request is wasteful. Cap the scan, use resolution-9 sub-cells, and intersect with an availability bitmap.
</details>

<details>
<summary>What happens when the geo index leader crashes?</summary>

A follower is elected in under 5 seconds. Drivers keep sending locations to Kafka, and the index rebuilds from the log. Matching pauses briefly in that city only.
</details>

<details>
<summary>What breaks first at 10×?</summary>

Location ingest at 5M updates/s, then the city geo index leader for the busiest cities. Matching is the read path; the write path breaks first.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Isolation | City shard | **1,000 requests/s peak** |
| Index | In-memory H3 resolution 8 | **0.74 km² cells; 20–30 per 2 km** |
| Live state | 1M drivers × 120 B | **~120 MB** |
| Location ingest | Batch, compress, city partition | **250K/s avg, 500K/s peak** |
| Score | p90 ETA + acceptance + fairness | **10 candidates** |
| Assign | CAS + unique index + fence | **One active ride per driver** |
| Offer | 10 s TTL, sequential | **~350 ms per attempt** |
| Surge | 60 s control loop, smoothing | **1.0–3.0×, ±20%/min** |
| Failure | Leader election, widen radius | **< 5 s pause** |
| 10× | Location ingest first | **Name the order** |

**The one sentence:** *Approximate the map, exact the assignment.*

---

## Glossary

| Term | Meaning |
|---|---|
| **H3** | Hexagonal hierarchical geospatial index from Uber |
| **k-ring** | The set of cells within `k` steps of a center cell |
| **CAS** | Compare-and-set; an atomic conditional update |
| **Fencing token** | Monotonically increasing lease value that rejects stale leaders |
| **Partial unique index** | A unique index applied only to rows matching a predicate |
| **p90 ETA** | The 90th-percentile estimated arrival time |
| **Acceptance probability** | Modeled likelihood that a driver accepts an offer |
| **Surge** | Per-cell multiplier balancing supply and demand |
| **Hysteresis** | Different enter and exit thresholds to prevent flapping |
| **Idempotency key** | Client-supplied key that makes a retry safe |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why is the city the unit of sharding?</summary>

Supply, demand, regulation, and failure are local. A city's working set is small, and isolating it prevents cascading failures. Sharding by driver would turn every radius query into a cluster-wide fan-out.

</details>

<details>
<summary>2. Where is the assignment invariant enforced, and why three layers?</summary>

In-memory CAS before the offer, a partial unique index at accept, and a fencing token for split-brain. Each catches a different failure: the race, the crash, and the stale leader.

</details>

<details>
<summary>3. Why is the geo index eventually consistent while assignment is linearizable?</summary>

The index only generates candidates; stale data still produces a good list. Assignment decides the winner, so it must be exact. Mixing the two either overpays for location or breaks the invariant.

</details>

<details>
<summary>4. Why p90 ETA and acceptance probability?</summary>

p90 avoids promising an arrival the system misses half the time. Acceptance probability avoids wasting the offer TTL on a driver who will decline. Both improve the rider's experienced wait, not just the nominal match.

</details>

<details>
<summary>5. What breaks first at 10×?</summary>

Location ingest at 5M updates/s, then the busiest city geo index leaders. The write path breaks before the read path.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **20M rides/day**, ~231 requests/s average, **1,000/s peak**.
2. **1M concurrent drivers**, **250K location updates/s** average, **500K/s peak**.
3. **~120 MB** live driver state; **2.2 TB/day** location history.
4. **~350 ms** single-attempt p99 to offer; **10 s** end-to-end p99.
5. **H3 resolution 8 ≈ 0.74 km²**; a 2 km radius touches **20–30 cells**.
6. **10 s offer TTL**; **5 candidates or 60 s** before widening.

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

- [News feed](news-feed.md) — fanout, ranking, and the three-speed format
- [Chat system](chat-system.md) — real-time delivery and presence
- [Ad click aggregator](ad-click-aggregator.md) — streaming location analytics
- [URL shortener](url-shortener.md) — cache hierarchy and hot keys
- [Redis deep dive](../../technologies/redis/README.md) — TTLs, sorted sets, and hot keys
- [Kafka deep dive](../../technologies/kafka/README.md) — partitioning and consumer lag
- [PostgreSQL deep dive](../../technologies/postgresql/README.md) — transactions, indexes, and failover
- [Cassandra deep dive](../../technologies/cassandra/README.md) — partitions and quorum reads

---

*Calibrated to: Principal Engineer interview at Uber / Lyft / Didi — 20M+ rides/day, real assignment races, no single point of failure.*

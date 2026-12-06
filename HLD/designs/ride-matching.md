# HLD: Ride Matching (Ride-Hailing Dispatch)

**Design Target:** Principal Engineer bar — Uber / Lyft / Didi  
**Scale:** 20M rides/day, 1M concurrent drivers, 250K location updates/s  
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
| F1 | Rider requests a ride with pickup and drop-off |
| F2 | System matches the rider to the best available nearby driver |
| F3 | Driver receives an offer with ETA and fare estimate; accepts or declines |
| F4 | Real-time location tracking during pickup and trip |
| F5 | Fare calculation, surge pricing, and receipts |
| F6 | Cancellation by rider or driver with policy enforcement |
| F7 | Trip state machine visible to both parties |
| F8 | Driver supply heatmaps and demand forecasting (ops tooling) |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Match latency | p50 < 2 s, p99 < 10 s from request to offer |
| NF2 | Location ingest | 250K updates/s average, 500K/s peak |
| NF3 | Assignment correctness | A driver has at most one active ride — always |
| NF4 | Availability | 99.99% for active trips; 99.9% for new requests |
| NF5 | Location freshness | < 5 s for matching; < 2 s for active trip tracking |
| NF6 | Global | City-level isolation; a failure in one city must not cascade |
| NF7 | Fairness | Drivers above a utilization floor get proportional offers |

### Out of Scope

- Payments processing (integration only)
- Driver onboarding and background checks
- Routing engine internals (assume an ETA service)
- Fraud detection beyond basic GPS spoof checks

### The Key Insight

Ride matching is a **real-time assignment problem over a continuously moving supply**. The two hard invariants are: (1) a driver cannot be double-assigned, and (2) the location index must answer "who is within 2 km?" in milliseconds while 250K updates/s mutate it. Everything else — pricing, ETA, notifications — is downstream.

---

## 2. Estimation

### Traffic

```
Rides/day:              20M
Average requests/s:     231
Peak requests/s:        1,000 (4.3x)
Concurrent drivers:     1M
Location update interval: 4 s (moving), 15 s (idle)
Location writes/s:      1M / 4 = 250,000 average; 500,000 peak
Trip status events:     20M × 8 state transitions/day ≈ 1,850/s average
```

### Storage

```
Latest driver location (in-memory): 1M × 120B ≈ 120 MB — fits in RAM
Location history: 250K/s × 100B = 25 MB/s = 2.2 TB/day
  → Kafka (24h) + S3 Parquet (90 days) for analytics and disputes
Ride records: 20M/day × 2 KB = 40 GB/day; 14.6 TB/year
  → PostgreSQL/CockroachDB, partitioned by city and month
Trip events: 20M × 8 × 300B = 48 GB/day → Kafka + Cassandra
Driver documents: 5M drivers × 5 MB = 25 TB → S3
```

### Latency Budget (match)

| Stage | Budget |
|---|---:|
| Request validation + auth | 10 ms |
| Candidate retrieval (H3 ring search) | 30 ms |
| ETA computation (parallel, 20 candidates) | 150 ms |
| Scoring + ranking | 20 ms |
| Assignment (conditional write) | 20 ms |
| Offer push to driver | 100 ms |
| **p99 to offer** | **~350 ms** |

The 10-second p99 target includes retries, driver declines, and re-matching — not a single dispatch attempt.

### Matching Funnel

```
Drivers in 2 km:        50–200
After availability filter: 20–60
After ETA/direction filter: 10–30
Scored and ranked:      10
Offered sequentially:   1 at a time (or 3 in parallel for low-supply zones)
```

---

## 3. Storage Strategy

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Live driver location + status | In-memory geo index (custom, H3 cells) | 250K updates/s, millisecond radius queries |
| Location history | Kafka → S3 Parquet | Replay, analytics, dispute resolution |
| Ride/trip state | PostgreSQL (CockroachDB for multi-region) | ACID state transitions, strong consistency |
| Trip event log | Kafka → Cassandra | Audit trail, exactly-once side effects |
| Driver/rider profiles | PostgreSQL + Redis cache | Relational data, low-latency reads |
| Surge pricing | Redis + Flink | Per-cell supply/demand counters, 1-minute windows |
| ETA model | Feature store + model server | Real-time traffic and historical travel times |
| Idempotency keys | Redis + PostgreSQL | Duplicate request suppression |

### Why a Custom In-Memory Geo Index?

Redis GEO is attractive: `GEOADD` + `GEOSEARCH` gives radius queries out of the box. But at 250K updates/s and 1M drivers, it has two problems:

1. **Update cost:** every location update is a write to a sorted set; at 250K/s, a single Redis Cluster struggles, and hot city cells concentrate load.
2. **Query semantics:** matching needs "available drivers, heading toward pickup, within expanding rings, excluding drivers already offered this ride." Redis GEO returns all members in a radius; filtering 500 drivers per request in the application is wasteful.

**Design:** a sharded in-memory index per city, keyed by H3 cell:

```text
City shard (e.g., "san-francisco") owns:
  Map<H3Cell, Set<DriverId>>        // resolution 8 (~0.7 km²)
  Map<DriverId, DriverState>        // location, heading, status, last_update
  Ring expansion: cell + k-ring(1), k-ring(2), ... up to 5 km
```

H3 resolution 8 gives ~0.74 km² cells; a 2 km radius touches ~20–30 cells. A k-ring query is O(cells + drivers in cells), typically < 1 ms. The index is replicated across 3 nodes per city with a leader per cell for writes; reads can be served by any replica with a small staleness bound.

**Memory:** 1M drivers × ~120B state + cell sets ≈ 200–300 MB per city cluster — trivial. The index is rebuilt from Kafka on restart in under a minute.

### Data Model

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
    status      TEXT NOT NULL,  -- offline|online|en_route|on_trip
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

Partitioned by `city_id` (not driver_id) so all updates in a city are ordered on one partition set; within a city, key by `driver_id` for per-driver ordering.

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
    subgraph Clients
        RA[Rider App]
        DA[Driver App]
    end

    subgraph Edge
        GW[API Gateway<br/>auth, rate limit, city routing]
        WSS[Location WebSocket Ingest]
    end

    subgraph Real-Time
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
```

### Ride Request Flow

```text
1. Rider taps "Request". POST /v1/rides with pickup, dropoff, product type,
   and an Idempotency-Key.
2. API Gateway routes to the Matching Service for the city (consistent hash
   on city_id; a city is the unit of isolation).
3. Matching Service:
   a. Creates a ride row in status `requested` (idempotent on the key).
   b. Queries the geo index: H3 k-ring expansion from pickup until it finds
      ≥ 10 available drivers within 5 km; prefer drivers heading toward pickup.
   c. Calls the ETA Service in parallel for the top 20 candidates (pickup ETA)
      and filters candidates with ETA > 8 minutes.
   d. Scores remaining candidates:
        score = w1·(-pickup_eta) + w2·acceptance_probability
              + w3·driver_fairness + w4·direction_match
              - w5·surge_penalty
   e. Picks the top candidate and calls Dispatch.
4. Dispatch:
   a. Conditional update: driver_status.status = 'offered', ride_id = X
      WHERE driver_id = D AND status = 'online' AND version = V.
      If 0 rows updated, the driver was taken — try the next candidate.
   b. Sends an offer to the driver with a 10-second TTL.
   c. On accept: transition ride to `accepted` in a transaction that sets
      driver_status to `en_route` and enforces the partial unique index.
   d. On decline/timeout: release the driver, add a negative signal,
      re-rank and offer the next candidate. Repeat up to 5 candidates
      or 60 seconds, then widen the radius / raise surge / fail gracefully.
5. Once accepted, both apps subscribe to trip updates via WebSocket;
   location updates during the trip flow at 2-second intervals.
```

### Trip State Machine

```mermaid
stateDiagram-v2
    [*] --> requested
    requested --> matching
    matching --> offered
    offered --> accepted: driver accepts
    offered --> matching: decline / timeout
    accepted --> arrived: driver at pickup
    arrived --> in_progress: rider boards
    in_progress --> completed: drop-off
    requested --> cancelled: rider cancels
    matching --> cancelled: no supply / rider cancels
    accepted --> cancelled: driver/rider cancels (policy)
    completed --> [*]
    cancelled --> [*]
```

Every transition is a compare-and-set on `(ride_id, version)` with an allowed-from check. Invalid transitions return `409 Conflict` and are logged; they are a signal of duplicate clients or a race, not a normal condition.

---

## 5. API Contracts

### Request Ride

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

### Driver Offer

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

Errors: `409` offer expired or already taken, `410` ride cancelled, `422` driver not eligible.

### Location Ingest

```http
POST /v1/drivers/location
{
  "lat": 37.7750, "lng": -122.4190, "heading": 270,
  "speed_mps": 8.2, "accuracy_m": 5, "ts": 1733568000123
}
```

Returns `204 No Content`. The path is fire-and-forget; the driver app batches up to 5 updates when connectivity is poor.

### Trip Status

```http
GET /v1/rides/{ride_id}
```

```json
{
  "ride_id": "ride_01J8...",
  "status": "in_progress",
  "driver": { "id": "drv_1", "name": "Sam", "vehicle": "Toyota Prius · ABC123" },
  "pickup_eta_s": 0,
  "dropoff_eta_s": 420,
  "route_polyline": "...",
  "fare": { "current": 16.40, "currency": "USD" },
  "version": 7
}
```

### Cancellation

```http
POST /v1/rides/{ride_id}/cancel   { "reason": "rider_not_ready" }
```

Returns the cancellation fee (if any) and the final state.

---

## 6. Detail Deep Dives

### 6.1 Geospatial Index and Candidate Retrieval

**H3 vs S2 vs geohash:**

| Index | Cell shape | Strengths | Weaknesses |
|---|---|---|---|
| Geohash | Rectangle (lat/lon distortion) | Simple, string prefix | Uneven cell area, pole distortion |
| S2 | Quadrilateral on a sphere | Uniform-ish, hierarchical, excellent for global | Complex API, 64-bit cell IDs |
| **H3** | Hexagon | Uniform neighbor distance, k-ring queries, good for dispatch | Slightly more complex indexing |

**Decision:** H3 at resolution 8 (~0.74 km² per cell). A hexagon has six equidistant neighbors, so ring expansion has no corner bias; this matters when searching "within 2 km" because a square grid over-fetches corners.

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

**Why per-city sharding?** A city is a natural isolation boundary: supply and demand are local, failures should not cascade, and the working set is small (a few hundred thousand drivers). Route by `city_id`, not by rider geohash, because a rider near a city border should still be served by the city that owns the pickup zone.

**Hot cell problem:** downtown at rush hour has 5,000 drivers in one cell. A naive `Set<DriverId>` scan is 5,000 iterations per request — at 1,000 requests/s, that is 5M iterations/s, still manageable but wasteful. Mitigations:

1. **Cap the set scan** at 200 drivers per cell, sampled randomly; matching quality is unaffected because the top 10 are usually within the first 200 by recency.
2. **Sub-cell buckets** at resolution 9 (~0.1 km²) for dense areas; query the 7 sub-cells around the pickup.
3. **Availability bitmap:** a per-cell roaring bitmap of available drivers; intersect with the cell set before materializing IDs.

**Update throughput:** 250K updates/s across, say, 500 cities is 500 updates/s per city — trivial for one process. The global fleet is sharded by city; each city's index is replicated 3× for read scale and failover. The leader handles writes; followers serve reads with a replication lag < 100 ms.

**Stale location handling:** every driver state carries `last_update`. Candidates older than 15 seconds are excluded from matching (the driver may have lost connectivity). During an active trip, a 2-second staleness threshold triggers a "GPS signal lost" warning to the rider.

### 6.2 Assignment Consistency: One Driver, One Ride

The central invariant: **a driver must never be assigned to two active rides.** This is a linearizability requirement on the driver's state.

**Three layers of defense:**

1. **In-memory lease (fast path):** the Dispatch Service performs a compare-and-set on the driver's state in the geo index:
   ```text
   CAS(driver_id, expected_version, {status: OFFERED, ride_id: X, offer_expires: now+10s})
   ```
   Only one offer can win. This is an atomic operation on the city shard's leader.

2. **Database constraint (durable backstop):** the partial unique index `one_active_ride_per_driver` on `rides(driver_id) WHERE status IN (...)` makes a double assignment impossible even if the in-memory state is corrupted or split-brained. The accept transaction updates the ride and driver_status atomically; a second accept hits the unique index and fails with `23505`.

3. **Fencing token (split-brain protection):** every driver lease carries a monotonically increasing `fence` value from the city leader. If a leader loses its lease (network partition) and a new leader takes over, the new leader's fence is higher. Any write from the old leader with a lower fence is rejected by the database or the dispatch bus. This prevents two matching services from both believing they own the same driver.

**Offer timeout race:** the driver taps "accept" at the same moment the offer expires.

```text
Dispatch: UPDATE driver_status SET status='online', version=version+1
          WHERE driver_id=D AND version=V AND offer_expires < now();
Driver:   UPDATE rides SET status='accepted', driver_id=D, version=version+1
          WHERE ride_id=X AND status='offered' AND version=V;
```

Both are conditional. Exactly one wins; the loser gets a clear error (`OFFER_EXPIRED` or `OFFER_TAKEN`) and the client shows the right message. This is the kind of race an interviewer will probe — draw it explicitly.

**Idempotent accept:** the driver app may retry the accept after a network timeout. The accept endpoint keys on `(ride_id, driver_id)` and returns the existing accepted ride if the state already matches, rather than erroring.

### 6.3 ETA and Scoring

**ETA service:** a hybrid model:

- **Routing engine** (OSRM/Valhalla or a commercial provider) gives free-flow travel time.
- **Historical traffic** by road segment and time-of-day adjusts the baseline.
- **Real-time speed** from aggregated driver GPS on the same segment adjusts further.
- **ML correction** (gradient-boosted trees) on features: distance, road class, hour, weather, event calendar, driver speed.

Output: p50 and p90 ETA. Matching uses **p90 pickup ETA** to avoid promising a 2-minute pickup that is actually 6 minutes.

**Scoring function:**

```text
score = 0.45 · (1 - pickup_eta_p90 / max_eta)
      + 0.20 · acceptance_probability(driver, pickup, hour)
      + 0.15 · direction_match(driver_heading, pickup_bearing)
      + 0.10 · driver_fairness(idle_time, recent_offers)
      + 0.10 · (1 - surge_multiplier / max_surge)
```

Weights are tuned per city via offline replay and online A/B tests. **Fairness** matters: if the same 10% of drivers get all offers, supply churns. The fairness term boosts drivers with high idle time and few recent offers, capped so it cannot override a 5-minute ETA difference.

**Acceptance probability:** a logistic model trained on historical offers: features include distance, ETA, surge, driver's recent acceptance rate, direction, and time of day. Offering to a driver who is 90% likely to decline wastes 10 seconds; the score should prefer a slightly farther driver who will accept.

**Sequential vs parallel offers:**

| Mode | Pros | Cons |
|---|---|---|
| Sequential (1 at a time) | No double-offer confusion; clean UX | Slow in low supply; 10s × 5 candidates = 50s |
| Parallel (3 at a time) | Faster match | 3 drivers may accept simultaneously; requires a winner-take-all race and compensation for losers |
| Hybrid | Sequential in dense areas, parallel when supply is low | More complex |

**Decision:** sequential by default; parallel-3 only when the cell's supply/demand ratio is below 0.5 and the rider has already waited > 20 seconds. The accept race is resolved by the same conditional update; losers get an apology and a priority boost on their next offer.

### 6.4 Surge Pricing

Surge is a control loop, not a pricing gimmick. It balances supply and demand in a cell.

```text
Every 60 seconds, per H3 resolution 7 cell (~5 km²):
  demand = ride requests in the last 5 minutes
  supply = available drivers weighted by acceptance rate
  ratio  = demand / max(supply, 1)
  surge  = clamp(1.0, 3.0, f(ratio))   // smooth step, not linear
  publish to Redis with a 2-minute TTL
```

**Smoothing:** a raw ratio oscillates violently. Apply exponential smoothing (`surge_t = 0.7·surge_{t-1} + 0.3·target`) and cap the change per minute (±20%). Riders should not see 1.2× become 2.8× in 30 seconds.

**Hysteresis:** a cell enters surge at ratio 1.3 but exits at 1.1. Without hysteresis, cells flap around the threshold.

**Fairness and regulation:** some jurisdictions cap surge or require disclosure. The pricing service must be policy-driven per city, with an audit log of every multiplier applied. This is a principal-level concern: the algorithm is easy; the governance is not.

### 6.5 GPS Spoofing and Trust

A driver can fake GPS to appear in a high-surge cell or to complete trips faster.

| Signal | Detection |
|---|---|
| Teleportation | Implausible speed between consecutive points (> 200 km/h) |
| Mock location flag | Android `isFromMockProvider`, iOS motion anomalies |
| Route adherence | GPS path deviates from the road network |
| Device integrity | Root/jailbreak signals, emulator detection |
| Collusion | Rider and driver repeatedly matched with no movement |
| Sensor fusion | Accelerometer/gyroscope disagree with GPS |

Flagged trips go to a review queue; repeat offenders are suspended. Do not auto-cancel on a single anomaly — GPS in dense cities is noisy. Use a risk score and require multiple signals.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Location ingest | 500K/s peak | Batch on device, compress, partition by city |
| 2 | City geo index leader | Write serialization per city | Shard by H3 cell within a city; 3 replicas |
| 3 | Matching CPU | ETA calls × candidates | Cache ETA per (pickup cell, driver cell); parallel calls |
| 4 | PostgreSQL ride writes | 1,000 requests/s peak | Partition by city; CockroachDB for multi-region |
| 5 | Dispatch/notification | Offer fanout | Batch by gateway; push provider backoff |
| 6 | Surge computation | 500 cities × cells | Flink windows, pre-aggregated counters |

### Failure Modes

| Failure | Impact | Behavior |
|---|---|---|
| Geo index leader crash | Matching pauses in one city | Follower election < 5 s; drivers keep sending locations to Kafka and rebuild |
| Location ingest backlog | Stale driver positions | Matching excludes drivers with `last_update` > 15 s; widen radius |
| PostgreSQL primary failover | Ride state writes fail briefly | 30–60 s failover; clients retry with idempotency keys |
| Double assignment | Two riders, one driver | Partial unique index rejects the second; dispatch compensates with a new match |
| Offer storm / driver app crash | Offer expires | 10 s TTL; re-match automatically; driver marked `online` |
| Surge service down | No price adjustment | Fall back to last known multiplier; cap at 1.0 if stale > 10 min |
| ETA service down | No ranking signal | Use haversine distance / average speed; degrade matching quality, not availability |
| City network partition | City isolated | City continues with local replicas; cross-city trips fail fast; no global cascade |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Driver assignment | Linearizable | One active ride per driver |
| Ride state transition | Strong (CAS + version) | No invalid transitions |
| Location index | Eventual within 100 ms | Freshness matters more than perfect order |
| Surge multiplier | Eventual (1-min windows) | Pricing can lag demand briefly |
| Fare calculation | Strong at completion | Financial correctness |

### Degraded Modes

1. **Widen and wait:** if no driver is found in 2 km, expand to 5 km, then 10 km; after 60 s, offer a scheduled pickup or a competitor handoff (if the product allows).
2. **Manual dispatch:** ops can assign a driver to a ride when automation fails; the same CAS path enforces the invariant.
3. **Read-only trip mode:** during a database failover, active trips continue with in-memory state and event logging; state is reconciled when the database returns.
4. **Surge freeze:** if pricing is uncertain, freeze at the last known multiplier rather than charging an uncomputed price.

---

## 8. Distinctive Features

1. **City as the unit of sharding and failure isolation.** This is the most important architectural decision and it falls out of the business domain.
2. **The assignment invariant is enforced three ways:** in-memory CAS, a partial unique index, and fencing tokens. One layer is a hope; three is a proof.
3. **H3 hexagons, not geohash rectangles.** Equal neighbor distance matters for radius search.
4. **Sequential offers by default, parallel only under scarcity.** The trade-off is latency vs double-offer compensation.
5. **ETA uses p90, not p50, for matching.** Promising the median arrival is how you get angry riders.
6. **Surge is a smoothed control loop with hysteresis and policy caps,** not a raw demand/supply ratio.

---

## 9. Follow-Up Interviewer Questions

**Q1: How do you handle a driver who accepts but never moves?**  
The trip state machine detects no movement toward pickup within 3 minutes (or a deviation > 500 m), warns the driver, then allows the rider to cancel without a fee and re-match with priority. The driver's acceptance rate and priority are penalized. The system must distinguish "stuck in traffic" from "not coming" using route ETA vs elapsed time, not raw distance.

**Q2: How would you support scheduled rides?**  
Scheduled rides are a separate queue keyed by pickup time. At T-30 minutes, the matching service creates a normal ride request with a "scheduled" flag and a wider radius; at T-10, it escalates to parallel offers. The hard part is supply planning: you need to reserve drivers, which is a forecasting problem, not a matching one.

**Q3: How do you prevent the matching service from thrashing when supply is low?**  
Add a global per-city admission control: if the estimated wait exceeds 15 minutes, stop accepting new standard requests (or show a clear ETA and let the rider opt in). Thrashing comes from accepting requests you cannot serve; the queue must be bounded.

**Q4: How do you handle cross-city trips?**  
The ride is owned by the pickup city. The drop-off may be outside the city; the trip continues under the pickup city's state machine, and the driver becomes unavailable in the destination city's index until the trip ends. A handoff protocol transfers ownership at the boundary if the destination city must manage the drop-off (e.g., different regulations).

**Q5: What is the hardest part of this system?**  
The combination of real-time geospatial state and a hard assignment invariant. Location data is inherently eventually consistent, but assignment must be linearizable. The design separates them: the geo index is an approximate, fast candidate generator; the assignment path is a slow, exact, conditional write. Confusing those two consistency levels is the classic failure.

**Q6: How would you test the double-assignment invariant?**  
Property-based tests that generate concurrent accept/decline/timeout events for the same driver and assert that at most one ride reaches `accepted`. Chaos tests that kill the city leader mid-offer and verify the fencing token prevents the old leader from committing. And a production invariant check: a periodic query for drivers with more than one active ride must return zero; alert if not.

---

## 10. 60-Second Summary

> "Ride matching is a real-time assignment problem over moving supply. I'd shard by city, keep live driver locations in an in-memory H3 index at ~0.7 km² cells, and expand rings until I have enough candidates. ETA and acceptance probability drive the score; offers are sequential with a 10-second TTL. The invariant is one active ride per driver, enforced by an in-memory CAS, a partial unique index, and fencing tokens. Surge is a smoothed per-cell control loop with hysteresis. The hard parts are the assignment race and stale location data, not the map rendering."

---

**Related:** [News feed](news-feed.md) for fanout and ranking, [Chat system](chat-system.md) for real-time delivery and presence, [Ad click aggregator](ad-click-aggregator.md) for streaming location analytics.

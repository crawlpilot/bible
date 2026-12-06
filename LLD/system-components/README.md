# LLD: System Components

> Class-level designs for the infrastructure components that appear repeatedly in low-level design interviews and in production architecture reviews. Each file covers the problem, interface contracts, implementation choices, failure modes, and SOLID notes.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [load-balancer.md](load-balancer.md) | L4 versus L7 balancing, round-robin, least-connections, consistent-hash and IP-hash algorithms, health checks, and a Python interface. | Usually the first component in an LLD answer; algorithm choice determines hotspots and cache locality. |
| [service-discovery.md](service-discovery.md) | Client-side versus server-side discovery, registry and health-check design, and how Consul, Eureka, Kubernetes, and Envoy xDS fit. | Explains how services find each other when instances move, which is assumed by every microservice design. |
| [circuit-breaker.md](circuit-breaker.md) | The CLOSED/OPEN/HALF-OPEN state machine, failure-rate windows, probe behavior, fallbacks, and an interface contract. | The canonical resilience pattern for stopping cascading failure, and a common "design it in code" prompt. |
| [rate-limiters.md](rate-limiters.md) | Seven algorithms including token bucket, leaky bucket, fixed and sliding windows, concurrency limits, and adaptive limiting, with Java implementations. | Rate limiting is asked in almost every HLD and LLD loop; the algorithm choice is the differentiator. |
| [distributed-cache.md](distributed-cache.md) | Cache-aside, write-through, write-behind, and refresh-ahead policies; LRU/LFU/TTL eviction; invalidation, stampede, and consistency. | Caching is where most read-path latency and most stale-data bugs come from. |
| [idempotency-keys.md](idempotency-keys.md) | Request-key lifecycle (PENDING, COMPLETED, FAILED), request hashing, TTL and retention, concurrent retries, and a Stripe-style API contract. | The implementation behind safe retries and exactly-once effects in payment and order APIs. |
| [iam-rbac.md](iam-rbac.md) | RBAC entity model, policy evaluation engine, ARN/glob matching, STS assume-role, authorization caching, policy simulation, and Java sealed interfaces. | The full LLD behind an IAM service, including the authorization hot path and its failure modes. |
| [job-scheduler.md](job-scheduler.md) | A clustered cron/interval/ad-hoc scheduler with Quartz-derived abstractions, JobStore design, misfire handling, concurrency control, REST API, and recovery. | A realistic long-form LLD that exercises state machines, persistence, clustering, and extension points. |

## Reading Order

1. [load-balancer.md](load-balancer.md) — start with the request entry point and the cost of each routing algorithm.
2. [service-discovery.md](service-discovery.md) — explain how the balancer's backend list stays correct.
3. [circuit-breaker.md](circuit-breaker.md) — add failure isolation between callers and dependencies.
4. [rate-limiters.md](rate-limiters.md) — protect the same path from overload, including distributed counting.
5. [distributed-cache.md](distributed-cache.md) — move to the read path and its consistency traps.
6. [idempotency-keys.md](idempotency-keys.md) — make the write path safe under retry.
7. [iam-rbac.md](iam-rbac.md) — study a domain-heavy component with a policy engine and hot-path caching.
8. [job-scheduler.md](job-scheduler.md) — finish with the longest design, which combines persistence, clustering, and scheduling semantics.

## How to Use This Section

- For each component, write the interface first, then the state machine or data model, then the failure modes; do not start with a class diagram.
- Time yourself: 20 minutes to sketch the classes and contracts for one component, then 10 minutes to defend two trade-offs.
- Reuse the patterns across components: strategy for algorithms, state for breakers, observer for scheduler listeners, decorator for caching.
- Produce a short design note per component listing invariants, concurrency assumptions, and what happens when the backing store is unavailable.
- In interviews, connect the component to a concrete system (rate limiter for an API gateway, circuit breaker for checkout) rather than presenting it abstractly.

## Gap List

- No LLD for a message queue or event bus, despite messaging appearing in most of the HLD designs.
- No API gateway design that composes authentication, rate limiting, routing, and request transformation into one component.
- No backpressure or bulkhead pattern file, which are the natural companions to the circuit breaker.
- No worked concurrency analysis for the cache and rate limiter under multiple threads or nodes; the files describe the designs but not a step-by-step race review.

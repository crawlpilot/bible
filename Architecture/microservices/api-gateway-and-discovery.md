# API Gateway and Service Discovery

> **Every request meets every policy at the gateway. That is why it is the best place to add a control — and the fastest way to take the whole product down.**
>
> North-south traffic and east-west traffic are different problems. Most gateway outages come from treating them as the same one.

**Scale of the worked example:** 40 services · 50K RPS · 200 routes · 3 regions · 5 ms policy chain<br>
**Target:** Principal / Staff Engineer — edge architecture, platform ownership, multi-team routing<br>
**Decision:** what belongs at the gateway, how discovery works, and where the failure domain ends<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Sidecar pattern](sidecar-pattern-envoy-otel-consul.md) · [Service decomposition](service-decomposition.md) · [Contract testing](contract-testing.md) · [Network components](../distributed-systems/network-components-deep-dive.md)

> [!NOTE]
> **How to read the numbers.** The rate, route count, and policy latency are **stated assumptions** for a mid-size platform. Gateway CPU cost varies enormously with TLS, body inspection, and language; measure the filter chain on your own configuration.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Separate north-south from east-west |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-four-layers) + [Level 2](#level-2--discovery) | Choose a gateway shape and a discovery model |
| **🧠 45 minutes** | The full page + [the shared-fate problem](#31-the-shared-fate-problem) | Defend the failure domain and the policy chain |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The four layers
- [ ] What belongs at the gateway
- [ ] Discovery models
- [ ] Staleness and health checks
- [ ] The shared-fate problem
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A platform has 40 services and one public edge. Every service needs TLS, authentication, rate limiting, routing, and observability. Implementing those 40 times is impossible; implementing them once creates a shared dependency whose failure is total. Service discovery has the mirror problem: every client needs to find healthy endpoints, and every discovery mechanism is eventually consistent.

**Solution.** A gateway for **north-south** traffic: TLS, authentication, coarse authorization, rate limiting, routing, and request shaping. A mesh or platform DNS for **east-west** traffic: service identity, retries, and load balancing close to the caller. Discovery is a cache, so every client must tolerate a stale endpoint with retries, hedging, and outlier detection.

**Hardest part.** The blast radius. The gateway sees every request, so a bad config push, a slow auth filter, or a rate-limit state store outage is a total outage. The data plane must be horizontally scaled and independently deployable from the control plane.

**One sentence.** *The gateway is a policy chokepoint, not a business-logic layer, and every chokepoint is a single point of failure until it is scaled and isolated.*

> [!IMPORTANT]
> Do not put business logic in the gateway. Routing, identity, quotas, and coarse policy are stable and cross-cutting. Pricing, eligibility, and orchestration change weekly and belong in a service. A gateway that knows the domain becomes a distributed monolith with a Kubernetes deployment.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Requests per second | **50K** | The policy chain cost multiplies by this |
| Policy chain latency | **5 ms** | 50K × 5 ms = 250 cores of work per second |
| Routes | **200** | Config surface and review burden |
| DNS TTL | **30 s** | The stale-endpoint window after a deploy |
| Gateway availability | **99.99%** | 52.6 min/year, and a total outage when shared |

---

## The Big Picture

```mermaid
flowchart LR
    C[Client] --> G[Gateway<br/>TLS, authn, quota]
    G --> S1[Service A]
    G --> S2[Service B]
    S1 -->|east-west| S2
    S1 --> M[Mesh sidecar<br/>retry, mTLS]
    M --> S2
    G --> D[(Discovery<br/>registry / DNS)]
    S1 --> D

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class C client
    class G,M write
    class D storage
    class S1,S2 read
```

**What to notice:** the gateway handles the client edge; the sidecar handles the service-to-service hop. Discovery feeds both. Putting east-west retries and mTLS at the gateway would route internal traffic through the edge, which turns a regional dependency into a global one.

### Follow One Request

| Time | What happens | Where |
|---|---|---|
| **T+0** | Client opens TLS to the gateway | Edge |
| **T+3 ms** | TLS terminates; the request is parsed | Gateway |
| **T+5 ms** | JWT validated against cached JWKS | Gateway |
| **T+7 ms** | Per-key rate limit checked in a local bucket | Gateway |
| **T+8 ms** | Route matched to service B | Gateway |
| **T+9 ms** | Gateway resolves B's endpoints from its cache | Discovery |
| **T+10 ms** | Request forwarded over mTLS | Mesh |
| **T+40 ms** | Service B calls service A; the sidecar retries once | East-west |
| **T+90 ms** | Response returns through the gateway | Edge |

**What to notice:** the gateway added 9 ms and four policies. The east-west retry happened at the sidecar, not the gateway, and the discovery lookup was a cache read, not a registry call.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **What belongs at the edge?** | Every cross-cutting concern | Stable, coarse, request-scoped policy only |
| 2 | **How do clients find services?** | "DNS handles it" | A cache with health checks and stale-endpoint tolerance |
| 3 | **What happens when the gateway fails?** | "It is load balanced" | Data plane scaled independently, control plane isolated, static fallback routes |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can separate **north-south** (client to platform) from **east-west** (service to service), and whether you know that a gateway is a shared failure domain. The signal is a failure story, not a feature list.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is a gateway a single point of failure even when it is load balanced?</summary>

Because a shared **control plane** or config can fail all instances at once. A bad route push, a bad auth policy, or a shared rate-limit store outage affects every replica. Load balancing protects against instance failure, not against a configuration or dependency failure that is common to all instances.

</details>

<details>
<summary>What is the difference between a gateway and a service mesh?</summary>

A gateway handles north-south traffic: clients entering the platform. A mesh handles east-west traffic: service-to-service calls inside the platform. They share concepts — routing, mTLS, retries — but different failure domains and different ownership. Using the gateway for east-west traffic routes internal calls through the edge.

</details>

<details>
<summary>What is the one-sentence test for a gateway feature?</summary>

Does it depend on the domain or on the request envelope? Identity, quotas, and routing depend on the envelope; pricing and eligibility depend on the domain and belong in a service.

</details>

---

## Level 1 — The Four Layers

### 1.1 The Taxonomy

| Layer | Traffic | What it does | Typical technology |
|---|---|---|---|
| **Edge / WAF** | North-south | DDoS, TLS, WAF, bot detection | CDN, Cloudflare, AWS WAF |
| **API gateway** | North-south | Routing, authn, quotas, shaping | Kong, Envoy Gateway, API Gateway, Apigee |
| **BFF** | North-south | Aggregation for one client type | A service, often per platform |
| **Service mesh** | East-west | mTLS, retries, load balancing, telemetry | Envoy, Linkerd, Istio |
| **Discovery** | Both | Endpoint registry and health | DNS, Consul, Kubernetes Services |

The layers are often collapsed into one product, but the **decisions** are separate: what to enforce at the edge, what to enforce per caller, and what to enforce between services.

### 1.2 What Belongs at the Gateway

| Concern | Gateway? | Why |
|---|---|---|
| TLS termination | Yes | One certificate and cipher policy |
| Authentication (JWT, API key) | Yes | Uniform identity before routing |
| Coarse authorization (scope, tenant) | Yes | Cheap and request-scoped |
| Rate limiting and quotas | Yes | Protect the platform at admission |
| Routing and canary splits | Yes | Traffic management is the gateway's job |
| Request size and timeout limits | Yes | Protect services from abuse |
| Response caching | Sometimes | Only for public, non-personalised data |
| **Pricing and eligibility** | **No** | Domain logic, changes weekly |
| **Workflow orchestration** | **No** | A saga belongs in a service |
| **Data transformation per client** | **No** | Belongs in a BFF or the service |
| **Heavy body inspection** | Rarely | CPU cost multiplies by RPS |

### 1.3 The Policy Chain Arithmetic

```text
Requests per second          = 50,000
Policy chain latency         = 5 ms
Work per second              = 50,000 x 5 ms = 250,000 ms = 250 s
Cores required (1 core = 1 s/s) = 250 cores

Add a 2 ms body-inspection filter:
  50,000 x 2 ms = 100 s = 100 more cores

TLS handshakes at 1% new connections:
  500/s x 2 ms = 1 s = 1 core
```

The gateway's CPU is the sum of its filters multiplied by the request rate. A 1 ms filter at 50K RPS is 50 cores. That is why "just add a plugin" is a capacity decision, not a configuration change.

### 1.4 Managed or Self-Hosted

| Factor | Managed gateway | Self-hosted |
|---|---|---|
| Time to first route | Hours | Days to weeks |
| Cost at 50K RPS | Per-request pricing | Node and engineering cost |
| Custom policy | Constrained | Full control |
| Failure domain | Shared with the provider | Yours |
| Upgrade | Provider | You |
| Debugging | Limited visibility | Full |
| Lock-in | High | Low |

**The decision rule:** managed until the per-request cost or a missing policy dominates, then self-hosted for the routes that need it. A hybrid — managed edge, self-hosted internal gateway — is common and defensible.

### Checkpoint 2 — The Arithmetic

<details>
<summary>Why does a 5 ms auth filter need 250 cores at 50K RPS?</summary>

Because 50,000 requests/s × 0.005 s = 250 seconds of CPU work per second, and one core provides one second of work per second. The filter runs on every request, so its cost scales linearly with traffic. This is why caching the JWKS and keeping the filter simple matters more than the gateway's headline throughput.

</details>

<details>
<summary>Why is response caching at the gateway usually a bad idea for personalised data?</summary>

Because the cache key must include every dimension that changes the response — user, tenant, locale, entitlements, experiment bucket — and the gateway usually does not know all of them. A missing dimension leaks one user's data to another. Cache only public, non-personalised responses, or push caching into the service that understands the key.

</details>

---

## Level 2 — Discovery

### 2.1 The Models

| Model | How the client finds endpoints | Staleness | Use for |
|---|---|---|---|
| **DNS (ClusterIP)** | A stable name resolves to a virtual IP; kube-proxy routes | Seconds to minutes | Kubernetes services |
| **DNS (headless / SRV)** | The name returns pod IPs | TTL plus propagation | Clients that load balance themselves |
| **Client-side registry** | The client watches a registry (Consul, Eureka) | Watch latency | Polyglot, non-Kubernetes |
| **Server-side proxy** | The client calls a proxy that picks the endpoint | Proxy cache | Mesh, managed load balancers |
| **Service mesh** | The sidecar watches the control plane | Watch latency | mTLS and retries close to the caller |

**The key insight:** every model is a cache. The question is not "is it consistent" but "how stale can it be, and what does the client do with a stale endpoint".

### 2.2 Health Checks

| Check | What it answers | Failure behaviour |
|---|---|---|
| **Liveness** | Is the process alive? | Restart it |
| **Readiness** | Can it serve traffic now? | Remove from endpoints |
| **Deep health** | Are its dependencies healthy? | Ambiguous; can cause mass removal |

A deep health check that fails when a shared dependency is down removes **every** instance at once, turning a dependency degradation into a total outage. Readiness should reflect the instance's ability to serve, not the health of the world.

### 2.3 The Stale-Endpoint Window

```text
DNS TTL                         = 30 s
Resolver cache                  = up to TTL
kube-proxy / endpoint sync      = seconds
Client connection reuse         = until the connection closes
Deploy of a removed instance    = in-flight requests drain

Worst-case stale window         = TTL + sync + connection lifetime
Typical                         = 30-90 s
```

During that window, a client can send a request to an instance that no longer exists or is shutting down. The client must handle connection refused, reset, and timeout with a retry to a different endpoint — and the retry must be idempotent.

### 2.4 Outlier Detection

```text
Envoy outlier detection:
  consecutive 5xx         = 5
  ejection time           = 30 s
  max ejection percent    = 50%

Effect: a failing endpoint is removed from the local load balancer
        before the global registry notices.
```

Outlier detection is local and fast; the registry is global and slow. The combination is what makes discovery usable: the registry handles planned changes, and the client handles unplanned failures.

### Checkpoint 3 — The Design

<details>
<summary>Why is a deep health check dangerous during a shared dependency outage?</summary>

Because every instance reports unhealthy at the same time. The load balancer removes all of them and the service has zero endpoints, even though the instances could still serve cached or degraded responses. Readiness should test the instance's own ability to accept traffic, with dependency health handled by circuit breakers and degradation.

</details>

<details>
<summary>Why does client-side outlier detection matter if the registry has health checks?</summary>

Because the registry's health check interval and propagation delay are seconds to tens of seconds, and a failing endpoint can receive many requests in that window. Outlier detection ejects it locally after a few failures, which is faster than any global control plane. The registry handles planned changes; the client handles the fast failure.

</details>

---

## Level 3 — The Deep Dives

### 3.1 The Shared-Fate Problem

The gateway is on every request path, so its failure modes are total.

| Failure | Blast radius | Mitigation |
|---|---|---|
| Bad route config pushed | All routes, all regions | Canary the control plane; validate config; keep the last known good |
| Auth provider down | Every authenticated request | JWKS cache; local validation; fail-open for read-only if acceptable |
| Rate-limit store down | Every limited route | Local token buckets with periodic sync; fail-open with a local cap |
| Gateway CPU saturation | Every request | Horizontal scale; filter budget; separate pools per route class |
| DNS failure | New connections | Connection reuse; cached IPs; multiple resolvers |
| Control plane outage | No new config, existing data plane continues | Separate control and data plane; static bootstrap config |

**The design rule:** the data plane must keep serving with the control plane down. A gateway that fetches its routes from a control plane on every request has turned the control plane into a runtime dependency.

### 3.2 North-South Versus East-West

| Aspect | North-south (gateway) | East-west (mesh) |
|---|---|---|
| Caller | External client | Another service |
| Identity | User or API key | Service identity (mTLS, SPIFFE) |
| Policy | Authn, quota, WAF | Retries, timeouts, circuit breaking |
| Failure domain | The product edge | One service graph |
| Scaling | By request rate | By service and call graph |
| Ownership | Platform team | Service teams, platform provides the mesh |

Routing east-west traffic through the gateway is a common mistake. It centralises retries and mTLS at the edge, which adds a hop to every internal call and makes the edge a dependency of internal communication.

### 3.3 The Retry Budget at the Edge

```text
Client retries            = 2
Gateway retries           = 1
Service retries           = 2
Total attempts            = 3 x 2 x 3 = 18

At 50K RPS and a 10% failure:
  retried requests        = 5,000/s
  total attempts          = up to 90,000/s
```

Retries multiply across layers. The fix is a **retry budget**: a single layer owns retries, or each layer caps its retry rate as a share of traffic, and retries are only on idempotent operations.

### 3.4 The Gateway as a Product

A platform gateway serves many teams. The operating model matters as much as the technology.

| Model | How teams use it | Trade-off |
|---|---|---|
| **Central** | Platform team owns all routes | Consistent, slow |
| **Federated** | Teams own route fragments, platform owns the core | Fast, variable quality |
| **Self-service** | Teams deploy their own gateway instances | Independent, fragmented |
| **Hybrid** | Central edge, per-team internal gateways | Balanced, more surface |

The federated model usually wins at scale: the platform owns TLS, authn, and quotas; teams own their route and canary configuration, with policy validation in CI.

### 3.5 What to Monitor

| Metric | Why | Alert |
|---|---|---|
| Request rate by route | Capacity and anomalies | Sudden drop or spike |
| 4xx vs 5xx by route | Client error vs platform error | 5xx > 1% |
| Policy latency p99 | The filter chain cost | > 10 ms |
| Upstream latency p99 | Service health through the gateway | Route SLO |
| Rate-limit rejections | Quota pressure | > 5% of a tenant |
| Config push latency | Control plane health | > 60 s |
| Endpoint churn | Discovery instability | > 10% per minute |
| Retry rate | Amplification | > 10% of requests |

### Checkpoint 4 — The Deep Dive

<details>
<summary>Why must the data plane survive a control-plane outage?</summary>

Because the control plane is a management system, not a request-path dependency. If the gateway must fetch routes or keys on every request, a control-plane outage stops all traffic. The data plane should bootstrap with a last-known-good config and continue serving while the control plane recovers.

</details>

<details>
<summary>What is wrong with three layers each retrying twice?</summary>

The attempts multiply: 3 × 2 × 3 = 18 attempts per original request. Under partial failure, the retries become the load that prevents recovery. Retries should be owned by one layer, or each layer should cap retries as a share of its traffic, and only idempotent operations should retry.

</details>

<details>
<summary>How do you migrate from a central gateway to a federated model?</summary>

Move route configuration first, not the data plane. Give teams a validated route fragment in their repo, review it in CI against the platform's policy schema, and have the central controller merge the fragments. Keep TLS, authn, and quotas central. The data plane stays one system; the ownership of routes decentralises.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Bad config push** | Every route 404 or 502 | Error spike after deploy | Roll back config | Canary, validation, last-known-good |
| **Auth provider down** | All logins fail | Auth error rate | Cached JWKS; fail-open for read-only | Local validation, cache TTL |
| **Rate-limit store down** | Requests rejected or unlimited | Limiter errors | Local buckets with a cap | Fail-open with a local budget |
| **Discovery stale** | Connection refused after deploy | 502s by endpoint | Retry with outlier detection | TTL tuning, readiness draining |
| **Deep health mass removal** | Zero endpoints | Endpoint count | Fix the check, restart | Readiness tests the instance, not the world |
| **Retry storm** | Load rises as capacity falls | Retry rate | Disable retries, shed | One retry owner, budget |
| **Gateway CPU saturation** | p99 climbs for all routes | CPU and filter latency | Scale out, shed | Filter budget, separate pools |

**The pattern:** gateway failures are sudden and total. The user sees every page fail at once, and the cause is often a config change or a shared dependency, not a single service.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Filter chain CPU** (first) | Gateway CPU saturates before services do | Remove filters; cache auth; separate heavy routes |
| Config propagation | A route change takes minutes | Incremental config, control-plane sharding |
| Rate-limit state | Contention on a global store | Local buckets, periodic sync, per-shard limits |
| Discovery churn | Endpoint updates flood clients | Coarser watches, jitter, push not poll |
| Connection pools | Upstream connection limits | Pool per route class; keep-alive tuning |
| TLS handshakes | CPU spikes on new connections | Session resumption, connection reuse |

**The first bottleneck is the filter chain.** Every millisecond of policy multiplies by the request rate; at 10× traffic, the gateway needs 10× the cores unless the chain is shortened.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Business logic in the gateway | Weekly domain changes need a platform deploy | Move to a service or BFF |
| Routing east-west through the edge | Internal calls depend on the edge | Mesh or direct service routing |
| Deep health checks | Mass endpoint removal during a dependency outage | Readiness tests the instance |
| Retries at every layer | Attempts multiply | One retry owner, budget |
| Control plane as a runtime dependency | Control-plane outage is a total outage | Bootstrap with last-known-good |
| Caching personalised responses | Data leaks across users | Cache only public data |
| No config validation | A typo takes down all routes | Schema validation and canary |

### Spot the Mistake

> A candidate puts JWT validation, pricing, A/B assignment, and response aggregation in the gateway "to keep services simple". What breaks?

<details>
<summary>Answer</summary>

Pricing and A/B assignment are domain logic that changes weekly; each change becomes a platform deploy and a potential total outage. Response aggregation makes the gateway a BFF for every client, so it needs to know each client's shape. The gateway becomes a distributed monolith, and its blast radius now includes every business change. JWT validation belongs at the gateway; the rest belongs in a service or a dedicated BFF.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Gateway scope | TLS, authn, quota, routing | Business logic | Never |
| East-west | Mesh sidecars | Gateway | No mesh and few services |
| Discovery | Kubernetes DNS plus mesh watch | Central registry | Polyglot outside Kubernetes |
| Health check | Readiness tests the instance | Deep dependency check | Never; deep checks cause mass removal |
| Retry owner | Mesh at the caller, gateway for idempotent GETs | Every layer | The mesh is absent |
| Operating model | Federated routes, central core | Central all routes | Fewer than five teams |

**The one-way door:** putting domain logic in the gateway. Once other teams depend on it, removing it is a cross-team migration.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | List the policies and where they run | A table |
| 5–15 | Compute the filter CPU cost | One number |
| 15–25 | Choose the discovery model and the stale window | Two numbers |
| 25–35 | Write the gateway failure story | Six sentences |
| 35–45 | Write the retry budget | One policy |

**Rubric:** 1 — separates north-south and east-west. 2 — places the policies. 3 — sizes the filter chain. 4 — handles discovery staleness. 5 — defends the failure domain.

<details>
<summary>Model outline</summary>

Policies: TLS, JWT, tenant scope, quota, routing at the gateway; pricing and eligibility in services; retries and mTLS at the mesh. Filter cost: 5 ms × 50K RPS = 250 cores; adding body inspection is +100 cores. Discovery: Kubernetes DNS with a 30 s TTL plus Envoy outlier detection; stale window 30–90 s. Failure story: a bad route push 404s every request; canary and last-known-good config; rollback in 60 s. Retry budget: mesh owns retries, one attempt, 10% cap, idempotent only.

</details>

---

## Interview Simulator

### Q1. "What belongs in an API gateway?"

<details>
<summary>Model answer</summary>

Stable, cross-cutting, request-scoped policy: TLS, authentication, coarse authorization, rate limiting, routing, canary splits, and request size and timeout limits. It should not contain domain logic such as pricing, eligibility, or orchestration, because those change weekly and would turn every business change into a platform deploy with a total blast radius.

</details>

**What earns the point:** the envelope-versus-domain distinction.

### Q2. "How does service discovery work, and what can go wrong?"

<details>
<summary>Model answer</summary>

Clients resolve a name through DNS, a registry watch, or a sidecar that watches the control plane. Every model is a cache, so an endpoint can be stale for the TTL plus propagation plus connection lifetime — typically 30 to 90 seconds. During that window a client can hit a dead instance, so it needs retries, connection draining, and local outlier detection. The registry handles planned changes; the client handles fast failures.

</details>

**What earns the point:** "discovery is a cache" and the stale window.

### Q3. "Why not route service-to-service traffic through the gateway?"

<details>
<summary>Model answer</summary>

Because it adds a hop to every internal call and makes the edge a dependency of internal communication. East-west traffic needs service identity, retries, and load balancing close to the caller, which is what a mesh sidecar provides. The gateway is sized and owned for north-south traffic; mixing the two couples internal latency to the edge's capacity and config.

</details>

**What earns the point:** the failure-domain argument, not just "it is slower".

### Q4. "The gateway is at 90% CPU. What do you do?"

<details>
<summary>Model answer</summary>

First measure the filter chain: which filter costs the most per request, and does it scale with RPS. Cache the JWKS if auth is the cost; remove body inspection from routes that do not need it; move heavy transformation to a BFF. Then scale horizontally if the cost is legitimate. I would not add replicas first, because at 50K RPS a 1 ms filter is 50 cores, and the chain will consume the new capacity quickly.

</details>

**What earns the point:** filter accounting before horizontal scaling.

### Q5. "How do you roll out a route change safely?"

<details>
<summary>Model answer</summary>

Validate the config against a schema in CI, canary it to one region or one percent of traffic, and keep the last known good config so rollback is a pointer swap. The control plane push should be incremental and observable, and the data plane should keep serving the old config if the push fails. A route change is a production change and deserves the same canary discipline as code.

</details>

**What earns the point:** canary, validation, and last-known-good.

### Interviewer Interrupt

> **Interviewer:** "Our auth service is down and every request is failing at the gateway. What should have been different?"

<details>
<summary>Model answer</summary>

The gateway should validate tokens locally against a cached JWKS, so an auth-service outage does not stop authentication until the cache expires. For read-only routes, I would consider failing open with a local policy check; for writes, fail closed. The deeper fix is that the auth service's availability should not be on the request path at all — token validation is a local operation with a periodic key refresh.

</details>

---

## Flashcards

<details>
<summary>What is the difference between north-south and east-west traffic?</summary>

North-south is client-to-platform traffic through the edge; east-west is service-to-service traffic inside the platform.
</details>

<details>
<summary>What belongs at the gateway?</summary>

TLS, authentication, coarse authorization, rate limiting, routing, canary splits, and request limits.
</details>

<details>
<summary>What does not belong at the gateway?</summary>

Domain logic: pricing, eligibility, orchestration, and per-client response aggregation.
</details>

<details>
<summary>How much CPU does a 5 ms filter need at 50K RPS?</summary>

250 cores, because 50,000 × 0.005 s = 250 seconds of work per second.
</details>

<details>
<summary>Why is discovery a cache?</summary>

Because every model — DNS, registry, sidecar — propagates changes with a delay, so an endpoint can be stale.
</details>

<details>
<summary>What is the stale-endpoint window?</summary>

DNS TTL plus propagation plus connection lifetime, typically 30–90 seconds.
</details>

<details>
<summary>What is outlier detection?</summary>

A local load-balancer feature that ejects an endpoint after consecutive failures, faster than the global registry.
</details>

<details>
<summary>Why are deep health checks dangerous?</summary>

They can remove every instance at once when a shared dependency fails, turning degradation into a total outage.
</details>

<details>
<summary>Why must the data plane survive a control-plane outage?</summary>

Because the control plane is management, not a request-path dependency. The gateway should run on last-known-good config.
</details>

<details>
<summary>What is the retry multiplication problem?</summary>

Three layers each retrying twice produce up to 18 attempts per request, and the retries become the load that prevents recovery.
</details>

<details>
<summary>When should a gateway cache responses?</summary>

Only for public, non-personalised data, because the cache key must include every dimension that changes the response.
</details>

<details>
<summary>What is the first bottleneck at 10× traffic?</summary>

The filter chain CPU, because every millisecond multiplies by the request rate.
</details>

---

## One-Screen Cheat Card

```text
LAYERS
  edge/WAF     north-south, DDoS, TLS
  gateway      north-south, authn, quota, routing
  BFF          north-south, per-client aggregation
  mesh         east-west, mTLS, retries
  discovery    both, endpoint registry

GATEWAY YES
  TLS, JWT, scopes, quotas, routing, canary, limits

GATEWAY NO
  pricing, eligibility, orchestration, per-client shaping

CPU MATH
  50K RPS x 5 ms = 250 cores
  +2 ms body inspection = +100 cores

DISCOVERY
  every model is a cache
  stale window = TTL + propagation + connection
  ~30-90 s
  registry for planned, outlier detection for unplanned

FAILURE
  bad config = total outage
  canary + validate + last-known-good
  data plane survives control plane

RETRIES
  3 layers x 2 retries = 18 attempts
  one owner, budget, idempotent only
```

---

## Glossary

| Term | Meaning |
|---|---|
| **North-south traffic** | Traffic entering or leaving the platform from clients |
| **East-west traffic** | Service-to-service traffic inside the platform |
| **API gateway** | The edge component that applies policy and routes requests |
| **BFF** | Backend for frontend; aggregates responses for one client type |
| **Service mesh** | Sidecar-based infrastructure for east-west traffic |
| **Outlier detection** | Ejecting a failing endpoint locally after consecutive errors |
| **Readiness probe** | A signal that an instance can serve traffic now |
| **Control plane** | The management system that distributes config and policy |
| **Data plane** | The request-handling path that serves traffic |
| **Stale endpoint** | An endpoint that has been removed but is still in a client cache |

---

## One-Minute Recall

1. What is the gateway's job?
2. What does not belong there?
3. How many cores does a 5 ms filter need at 50K RPS?
4. What is the stale-endpoint window?
5. Why are deep health checks dangerous?
6. What is the retry multiplication?

<details>
<summary>Answers</summary>

1. TLS, authn, coarse authz, quotas, routing, and limits. 2. Domain logic such as pricing and orchestration. 3. 250 cores. 4. About 30–90 seconds. 5. They can remove every instance when a shared dependency fails. 6. Three layers each retrying twice produce up to 18 attempts.

</details>

### Teach-Back Challenge

Explain to a product manager, without notes, why the gateway is both the best place to add a feature and the most dangerous place to deploy one.

<details>
<summary>Model answer</summary>

Every request passes through the gateway, so a policy added there applies everywhere at once. That is efficient: we implement authentication or a rate limit once instead of in forty services. It is also dangerous: a mistake in that one place affects every request, and a config change can take the whole product down in seconds. It is also expensive, because the gateway does that work on every request — a five-millisecond check at fifty thousand requests a second is two hundred and fifty cores. So we keep the gateway for things that are the same for everyone and rarely change, and we put business rules in the services, where a mistake affects one feature and can be rolled back without touching the edge.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can separate the layers
- [ ] 3 — I can place policies correctly
- [ ] 4 — I can defend the failure domain
- [ ] 5 — I can handle discovery and retries

---

## Related

- [Sidecar pattern](sidecar-pattern-envoy-otel-consul.md) — the east-west infrastructure
- [Service decomposition](service-decomposition.md) — what the gateway routes to
- [Contract testing](contract-testing.md) — the interface the gateway exposes
- [Service consolidation](service-consolidation.md) — when fewer services is better
- [Network components](../distributed-systems/network-components-deep-dive.md) — load balancers and proxies
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — retry storms and cascading failure
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks for the blast radius

---

*Calibrated to: Principal Engineer edge-architecture interviews — north-south versus east-west, the filter budget, discovery as a cache, and the config change that takes everything down.*

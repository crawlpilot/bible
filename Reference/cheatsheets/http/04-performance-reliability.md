# HTTP — Performance and Reliability

Latency is a distribution, not a number. Design for **p99**, not the average: one slow dependency can dominate the user experience even when p50 looks healthy.

---

## Latency Budget

```text
End-to-end p99 target: 300 ms
  ├── DNS + TLS + connection: 40 ms (amortized with keep-alive)
  ├── edge/CDN: 10 ms
  ├── API gateway: 15 ms
  ├── service A: 100 ms
  │     ├── service B: 40 ms
  │     └── database: 50 ms
  └── network/queueing: 30 ms
```

**Every hop needs a timeout smaller than its parent's budget.** If the client times out at 300 ms and service A waits 500 ms on service B, A keeps working after the client is gone, wasting capacity.

| Budget rule | Example |
|---|---|
| Parent timeout > child timeout + retries | 300 ms parent, 100 ms child, 1 retry |
| Leave headroom | 20–30% for queueing/GC |
| Fail fast on overload | `503` + `Retry-After` |

---

## Connection Management

```http
Connection: keep-alive
Keep-Alive: timeout=5, max=1000
```

| Concept | Guidance |
|---|---|
| Keep-alive | Reuse connections; avoid TCP/TLS handshake per request |
| Pool size | `concurrency × avg latency / target utilization` |
| Idle timeout | Slightly below the load balancer's idle timeout |
| Max connections | Bound per host and per client |
| Connection reuse | HTTP/2 multiplexes; HTTP/1.1 needs a pool |

**Pool sizing example:** 50 concurrent requests, 100 ms average latency, 70% target utilization → `50 × 0.1 / 0.7 ≈ 8` connections. Too few connections queue; too many exhaust the server and add memory.

**Idle timeout mismatch** causes `connection reset` errors: the load balancer closes at 60s, the client pool keeps the connection for 90s, and the next request uses a dead socket. Set the client idle timeout below the server's.

---

## HTTP/1.1 vs HTTP/2 vs HTTP/3

| Property | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Connections | 6–8 per origin (browser) | 1 per origin | 1 per origin |
| Multiplexing | No | Yes | Yes |
| Head-of-line blocking | Application-level | TCP-level | Per-stream |
| Header compression | No | HPACK | QPACK |
| TLS | Optional | Required (browsers) | Required |
| 0-RTT | No | No | Yes (QUIC) |
| Connection migration | No | No | Yes (QUIC) |

**HTTP/2 stream limits matter.** Servers advertise `SETTINGS_MAX_CONCURRENT_STREAMS`; exceeding it queues requests. A single connection can become a bottleneck under high concurrency; some clients open multiple connections.

**HTTP/2 `GOAWAY`** tells the client to stop using the connection. Handle it gracefully: drain in-flight requests, reconnect, retry idempotent requests.

**HTTP/3 is UDP-based.** Some corporate networks block UDP/443; fall back to HTTP/2. QUIC's 0-RTT can replay non-idempotent requests; only use it for safe methods.

---

## Timeouts

```python
# Pseudocode: every network call gets a deadline
response = client.get(
    url,
    connect_timeout=1.0,   # TCP + TLS
    read_timeout=2.0,      # time to first byte / body
    total_timeout=3.0,     # overall budget
)
```

| Timeout | Meaning | Typical |
|---|---|---|
| Connect | TCP handshake | 1s |
| TLS handshake | Certificate + key exchange | 1–2s |
| Request/read | Time to response | 2–10s |
| Write | Upload body | 5–30s |
| Idle | Pooled connection reuse | 30–90s |
| Total/deadline | End-to-end budget | Derived from SLO |

**Never use an infinite timeout.** A hung dependency without a timeout exhausts threads/connections and turns a partial outage into a full one.

**Deadline propagation:** pass the remaining budget downstream (gRPC `grpc-timeout`, or a custom header). If the client has 50 ms left, the downstream should not start a 2s query.

---

## Retries

```text
Retry only if:
  1. The operation is idempotent (or has an idempotency key).
  2. The error is transient (timeout, 502/503/504, connection reset).
  3. The retry budget is not exhausted.
  4. Backoff includes jitter.
```

```python
delay = min(base * 2**attempt, max_delay)
delay = random.uniform(0, delay)  # full jitter
```

| Strategy | Behavior | Risk |
|---|---|---|
| No retry | Fail fast | Transient errors surface |
| Fixed retry | Same delay | Thundering herd |
| Exponential backoff | Growing delay | Long tail |
| Exponential + jitter | Randomized | Best default |
| Retry budget | Cap retries as % of traffic | Prevents retry storms |
| Hedged requests | Send to multiple replicas | Cost; duplicate work |

**Retry amplification:** if every layer retries 3 times, one user request can become 3^N requests. Set a retry budget (e.g., 10% of successful traffic) and retry at one layer, not every layer.

**Do not retry `POST` without an idempotency key.** A timeout does not mean the server did not commit the write.

---

## Circuit Breaking and Load Shedding

```text
Closed → failures exceed threshold → Open (fail fast)
Open → after cooldown → Half-Open (probe)
Half-Open → success → Closed; failure → Open
```

| Control | Purpose |
|---|---|
| Circuit breaker | Stop calling a failing dependency |
| Bulkhead | Isolate pools per dependency/tenant |
| Concurrency limit | Bound in-flight requests |
| Queue limit | Reject when the queue is full |
| Load shedding | Return `503` early under overload |
| Adaptive concurrency | Adjust limits from latency |

**Fail fast beats queueing.** A request that waits 30s and then fails has consumed resources and worsened the overload. Return `503` with `Retry-After` when saturated.

---

## Load Balancing

| Layer | Sees | Algorithms |
|---|---|---|
| L4 (TCP) | IP/port | Round robin, least connections, hash |
| L7 (HTTP) | Path/headers | Weighted, consistent hash, header-based |

| Algorithm | Use | Caveat |
|---|---|---|
| Round robin | Homogeneous replicas | Ignores load |
| Least connections | Variable request cost | Requires state |
| Least response time | Latency-sensitive | Noisy neighbor |
| Consistent hash | Cache affinity, sticky sessions | Hot keys |
| Random | Simple, scalable | Uneven at small N |

**Outlier detection** ejects unhealthy hosts from the pool. **Slow start** gradually ramps traffic to a new pod. **Zone-aware routing** keeps traffic in the same AZ to cut latency and cross-AZ cost.

---

## Backpressure

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 5
```

```http
HTTP/1.1 503 Service Unavailable
Retry-After: 10
```

| Signal | Meaning |
|---|---|
| `429` | Client exceeded a quota |
| `503` | Server overloaded or maintenance |
| `Retry-After` | When to try again |
| `RateLimit-*` | Remaining quota |

**Backpressure must reach the caller.** An unbounded queue hides overload until memory exhaustion. Bound every queue, reject when full, and propagate `429`/`503` upstream.

---

## Streaming

| Mechanism | Direction | Use |
|---|---|---|
| Chunked transfer | Server → client | Unknown-length responses |
| SSE (`text/event-stream`) | Server → client | Live updates, LLM tokens |
| WebSocket | Bidirectional | Chat, collaborative editing |
| gRPC streaming | Bidirectional | Service-to-service, typed |
| Long polling | Client → server | Legacy fallback |

```http
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive

event: token
data: {"text":"Hello"}

```

**SSE is one-way and works over HTTP/2.** It reconnects automatically (`Last-Event-ID`), but each connection holds a server slot. Bound concurrent streams per user.

**WebSockets bypass HTTP semantics** after the upgrade: no status codes, no caching, no standard retries. You own heartbeats, reconnect, and backpressure.

---

## Payload and Compression

| Technique | Saving | Cost |
|---|---|---|
| gzip/br/zstd | 60–90% for text | CPU |
| Field selection (`fields=`) | 50–90% | API complexity |
| Pagination | Bounded response | More requests |
| Binary formats (Protobuf) | 30–70% vs JSON | Schema/tooling |
| CDN caching | Origin offload | Invalidation |

**Compress responses over ~1 KB.** Below that, headers and CPU dominate. Do not compress already-compressed media.

**Bound response size.** A `GET /orders` that returns 1M rows will exhaust memory on both sides. Enforce a maximum page size and reject unbounded queries.

---

## Caching Layers

```text
Browser → CDN → API gateway → service local cache → Redis → database
```

| Layer | TTL | Invalidation |
|---|---|---|
| Browser | Minutes–year (immutable assets) | URL versioning |
| CDN | Seconds–days | Purge/tag |
| Gateway | Seconds | TTL |
| Local | Milliseconds–seconds | TTL + event |
| Redis | Minutes–hours | TTL + delete on write |
| Database | Query plan/cache | Engine-managed |

**Cache-aside is the default:** read cache, miss → read DB → populate. On write, update DB then delete cache (not update), to avoid stale writes.

**Stampede protection:** when a hot key expires, many requests hit the DB. Use a lock/single-flight, probabilistic early expiration, or stale-while-revalidate.

---

## Observability

| Signal | What to measure |
|---|---|
| Latency | p50/p95/p99 per endpoint and dependency |
| Traffic | Requests/s, bytes/s, active connections |
| Errors | 4xx/5xx rate, error budget burn |
| Saturation | CPU, memory, connection pool, queue depth |
| Tracing | `traceparent` across every hop |
| Logs | Request ID, status, duration, error class |

```http
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

**RED method:** Rate, Errors, Duration. **USE method:** Utilization, Saturation, Errors. Use RED for services, USE for resources.

**SLO example:** 99.9% of `GET /v1/orders/{id}` succeed under 300 ms over 30 days. The error budget is ~43 minutes/month; burn rate alerts fire before the budget is gone.

---

## gRPC vs REST

| Property | REST/JSON | gRPC |
|---|---|---|
| Schema | OpenAPI (optional) | Protobuf (required) |
| Payload | Text, larger | Binary, smaller |
| Streaming | SSE/WebSocket | Native bidirectional |
| Browser support | Native | gRPC-Web/proxy |
| Caching | HTTP-native | Limited |
| Debugging | curl-friendly | Tooling required |
| Deadlines | Manual | Built-in |
| Codegen | Optional | First-class |

**Use gRPC for internal service-to-service** with strict contracts and streaming. **Use REST/JSON for public APIs** where cacheability, curl, and broad client support matter.

---

## Performance Checklist

```text
1. Define p99 SLO and a per-hop latency budget.
2. Set connect/read/total timeouts on every client.
3. Pool connections; align idle timeouts with the LB.
4. Compress text; bound payload size.
5. Cache at the edge and in the service; protect against stampedes.
6. Retry only idempotent operations, with jitter and a budget.
7. Add circuit breakers and concurrency limits.
8. Propagate deadlines and trace context.
9. Load-shed with 429/503 before queues explode.
10. Load-test at 2× peak and inject dependency failures.
```

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| No timeout | Thread/connection exhaustion | Explicit timeouts |
| Retrying every layer | Retry storm | One retry layer + budget |
| Retrying `POST` | Duplicate writes | Idempotency key |
| Pool too small | Queueing latency | Size from concurrency |
| Idle timeout mismatch | Connection resets | Client < server idle |
| Unbounded response | Memory exhaustion | Pagination + max size |
| No backpressure | Queue collapse | Bounded queues, 503 |
| Ignoring p99 | Tail latency | SLO + per-hop budgets |
| No trace propagation | Blind debugging | `traceparent` |
| Compression for secrets | BREACH | Disable/mask |

---

## Related

- [Methods and status](01-methods-status.md)
- [Headers and caching](02-headers-caching.md)
- [Auth and security](03-auth-security.md)
- [API design](05-api-design.md)

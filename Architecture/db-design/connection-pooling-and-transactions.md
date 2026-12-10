# Connection Pooling and Transaction Lifetime

> **The pool is not a queue. It is a budget, and every long transaction spends it.**
>
> A database that is 20% idle on CPU can still time out every request, because the bottleneck is not compute — it is the 25 connections that are all held by transactions waiting on something else.

**Scale of the worked example:** 1,000 tx/s · 5 ms median · 1% slow path at 2 s · 50 app instances<br>
**Target:** Principal / Staff Engineer — database-backed services, poolers, serverless, incidents<br>
**Decision:** pool size, pooler mode, transaction boundary, and backpressure policy<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Isolation levels and write skew](isolation-levels-and-write-skew.md) · [Pessimistic locking](pessimistic-locking.md) · [Schema and index design](schema-and-index-design.md) · [Failure scenarios](../distributed-systems/failure-scenarios.md)

> [!NOTE]
> **How to read the numbers.** The rates and connection counts are **stated assumptions** for a service on PostgreSQL. Per-connection memory and setup costs vary by engine and configuration; measure them on your version rather than quoting these figures as constants.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain why a healthy database times out |
| **⏱️ 10 minutes** | [Level 1](#level-1--littles-law-and-the-pool) + [Level 2](#level-2--the-pooler) | Size a pool and choose a pooler mode |
| **🧠 45 minutes** | The full page + [the exhaustion incident](#34-the-exhaustion-incident) | Diagnose and prevent pool starvation |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Little's Law and the pool
- [ ] The multiplication trap
- [ ] Session vs transaction pooling
- [ ] Transaction lifetime
- [ ] The exhaustion incident
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Every request needs a database connection for the duration of its transaction. The pool is sized for the median, traffic arrives with a tail, and a few slow transactions hold connections long enough to starve everyone else. The database looks healthy — low CPU, no locks, no replication lag — while every request waits for a connection.

**Solution.** Size the pool with Little's Law, including the slow path. Keep transactions short and free of external calls. Put a pooler in front when the number of app instances multiplies the pool. Add backpressure so a full pool rejects work instead of queueing it until every request times out.

**Hardest part.** The multiplication. A pool of 25 per instance is reasonable; 50 instances × 25 is 1,250 connections, which is more than the database will accept and more memory than it can spare. The pool size is a property of the **fleet**, not the process.

**One sentence.** *Connections are held for the length of a transaction, so transaction lifetime is the real capacity limit.*

> [!IMPORTANT]
> `max_connections` is not a target. Each PostgreSQL connection costs several megabytes of memory and a backend process, and context switching degrades throughput above a few hundred. A pooler that multiplexes many clients onto a few server connections is usually cheaper than raising the limit.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Baseline concurrency | **5 connections** | 1,000 tx/s × 5 ms, by Little's Law |
| Slow-path concurrency | **20 connections** | 1% × 2 s × 1,000 tx/s |
| Pool per instance | **25** | Baseline plus slow path, with no headroom |
| Fleet connections | **1,250** | 50 instances × 25, before a pooler |
| Per-connection memory | **5–10 MB** | 1,250 connections is 6–12 GB before any query runs |

---

## The Big Picture

```mermaid
flowchart LR
    A[App instances<br/>50 x pool 25] --> P{Pooler<br/>transaction mode}
    P -->|20 server conns| D[(Database<br/>max 500)]
    A -->|slow tx holds conn| W[Wait queue]
    W -->|timeout| E[500s]
    D -->|idle in transaction| H[Held connection]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class P write
    class D,H storage
    class W,E risk
```

**What to notice:** the pooler decouples client connections from server connections. Without it, the fleet's connection count is the product of instances and pool size, and the database's limit becomes a deployment constraint rather than a capacity plan.

### Follow One Pool Exhaustion

| Time | What happens | Where |
|---|---|---|
| **T+0** | A downstream service slows; 1% of requests now wait 2 s inside their transaction | App |
| **T+2 s** | Those transactions hold 20 of the 25 connections | Pool |
| **T+2 s** | New requests queue for a connection | Pool |
| **T+4 s** | The queue exceeds the request timeout; clients retry | Client |
| **T+4 s** | Retries add load; the pool queue grows | App |
| **T+10 s** | All requests time out; the database reports 8% CPU | Dashboard |
| **T+12 s** | On-call restarts the app; connections reset, load returns, the cycle repeats | On-call |

**What to notice:** the database was never the problem. The transaction held a connection while waiting on something else, and the pool converted a downstream slowdown into a total outage.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Pool size** | "Bigger pool, more concurrency" | Little's Law plus the fleet multiplication and the database limit |
| 2 | **Long transactions** | "The query is fast" | The transaction includes the network call, the ORM, and the retry |
| 3 | **Overload** | "Queue it" | Fail fast with backpressure; a queue converts overload into timeout |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you know that connection count is a **concurrency** limit, not a throughput limit. Throughput is transactions per second; concurrency is transactions in flight. Little's Law connects them, and the pool is the bound on concurrency.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why can a database at 8% CPU be unavailable?</summary>

Because the bottleneck is connections, not CPU. Every request holds a connection for its transaction duration. When slow transactions consume the pool, new requests wait for a connection and time out even though the database has spare compute.

</details>

<details>
<summary>What does Little's Law say here?</summary>

Concurrency equals throughput times time in the system: `L = λW`. At 1,000 transactions/s and 5 ms each, five transactions are in flight on average. The pool must cover the average plus the tail, not just the average.

</details>

<details>
<summary>What is the one-sentence test for a healthy transaction?</summary>

Does it do only database work, for a bounded time, with no network call, human wait, or retry loop inside it? If not, it is holding a connection for something that is not the database.

</details>

---

## Level 1 — Little's Law and the Pool

### 1.1 The Formula

```text
L = λ x W

L = average number in the system (concurrent transactions)
λ = arrival rate (transactions per second)
W = time in the system (seconds per transaction)
```

| Scenario | λ | W | L |
|---|---:|---:|---:|
| Baseline | 1,000/s | 5 ms | 5 |
| 1% slow path | 10/s | 2,000 ms | 20 |
| Combined | 1,000/s | mixed | ~25 |
| 20% slow path | 200/s | 2,000 ms | 400 |
| 50% slow path | 500/s | 2,000 ms | 1,000 |

The last two rows are the failure. When a large share of traffic takes the slow path, concurrency explodes and no reasonable pool covers it. The fix is not a bigger pool; it is removing the thing that makes the slow path slow.

### 1.2 The Fleet Multiplication

```text
Per-instance pool              = 25
Instances                      = 50
Fleet connections              = 1,250

Database max_connections       = 500
Oversubscription               = 2.5x

Per-connection memory          = 5-10 MB
1,250 connections              = 6.25-12.5 GB
Backend processes              = 1,250
```

Three problems arrive together: the database refuses connections, memory is consumed before any query runs, and context switching reduces throughput. The pool size must be divided by the number of instances, or the fleet must go through a pooler.

### 1.3 Sizing Rules

| Rule | Value | Why |
|---|---|---|
| Pool covers p99 concurrency, not average | ~2–3× average | The tail is where connections go |
| Fleet total below 70% of `max_connections` | 350 of 500 | Headroom for migrations, admin, replicas |
| Pool per instance = fleet budget / instances | 350 / 50 = 7 | A pool of 7, not 25 |
| Minimum pool | 2–4 | One for requests, one for health checks |
| Queue bound | 2–4× pool | Beyond that, fail fast |

The surprising conclusion: at 50 instances, a pool of 7 is correct and a pool of 25 is an outage waiting for traffic. The pool is not a per-process entitlement.

> [!WARNING]
> Autoscaling multiplies the pool. A service that scales from 10 to 100 instances with a fixed pool of 25 goes from 250 to 2,500 connections in minutes. The database limit must be part of the autoscaling policy, or the pooler must own the connection budget.

### 1.4 Pool Sizing by Workload

| Workload | Typical pool per instance | Reason |
|---|---|---|
| HTTP API, short queries | 5–10 | Milliseconds per transaction |
| Background workers | 2–5 | Long transactions, low concurrency |
| Batch jobs | 1–4 | Deliberately serialized |
| Serverless functions | 0 direct; use a pooler | Unbounded instance count |
| Analytics | 1–2 on a replica | Long scans, separate capacity |

### Checkpoint 2 — The Arithmetic

<details>
<summary>At 50 instances and a 500-connection limit, what pool size leaves 30% headroom?</summary>

`500 × 0.7 = 350` server connections, divided by 50 instances is 7 per instance. A pool of 7 covers the average plus a modest tail; if the tail needs more, the answer is a pooler, not a bigger pool.

</details>

<details>
<summary>Why does a 20% slow path break the pool even if the median is fast?</summary>

Because concurrency is the product of rate and time. 200 requests/s × 2 s = 400 concurrent transactions, 16× the baseline. No pool sized for the median covers that, and adding connections moves the bottleneck to the database's CPU and memory.

</details>

---

## Level 2 — The Pooler

### 2.1 The Three Modes

| Mode | What is shared | Breaks | Use for |
|---|---|---|---|
| **Session pooling** | A server connection for the client session | Nothing; least multiplexing | Long-lived sessions, legacy drivers |
| **Transaction pooling** | A server connection per transaction | Session state: `SET`, temp tables, advisory locks, prepared statements, `LISTEN` | Most request/response services |
| **Statement pooling** | A server connection per statement | Multi-statement transactions | Rare; read-only autocommit traffic |

Transaction pooling is the default choice for a service that runs one transaction per request. It multiplexes aggressively — hundreds of client connections onto tens of server connections — and it breaks anything that assumes session affinity.

### 2.2 What Transaction Pooling Breaks

| Feature | Why it breaks | Workaround |
|---|---|---|
| `SET search_path` | Applies to a server connection, not the client | Set it in the connection string or per query |
| Temporary tables | Tied to the server connection | Avoid, or use session pooling for that path |
| Advisory locks | Session-scoped | Use transaction-scoped advisory locks |
| Prepared statements | Named statements live on the server connection | Use protocol-level unnamed statements, or a pooler that tracks them |
| `LISTEN` / `NOTIFY` | Session-scoped | A dedicated connection outside the pooler |
| Cursors with `HOLD` | Outlive the transaction | Avoid, or session pooling |

### 2.3 The Setup

```text
Clients (1,250)  ->  PgBouncer (transaction mode)  ->  PostgreSQL (100 server conns)

pgbouncer.ini:
  pool_mode = transaction
  max_client_conn = 2000
  default_pool_size = 20
  reserve_pool_size = 5
  server_idle_timeout = 60
```

The pooler's server pool is the real capacity limit. Size it with Little's Law against the database, and let the client limit be larger because most clients are idle between requests.

### 2.4 Serverless and Connection Explosion

A function-per-request platform creates a connection per invocation and scales to hundreds of instances.

| Approach | Mechanism | Trade-off |
|---|---|---|
| **External pooler** | A managed proxy holds the server pool | One more hop; connection limits per tier |
| **Data API** | HTTP instead of a driver | Latency; feature gaps |
| **Per-function pool of 1** | Each instance holds one connection | Still multiplies with concurrency |
| **Queue + workers** | Bounded worker pool | Adds latency; smooths load |

The rule: serverless functions should not own database connections directly. The instance count is not bounded by anything the database can see.

### Checkpoint 3 — The Design

<details>
<summary>Why does transaction pooling break `SET search_path`?</summary>

Because `SET` applies to the server connection, and the next transaction may get a different server connection. The setting silently does not apply, or leaks into another client's transaction. Put it in the connection string or qualify the schema in the query.

</details>

<details>
<summary>Why is a pooler not just a bigger `max_connections`?</summary>

Because `max_connections` creates a backend process and memory per connection for the life of the connection. A pooler keeps a small number of server connections busy and multiplexes idle clients onto them. It converts connection count from a memory cost into a queueing policy.

</details>

---

## Level 3 — The Deep Dives

### 3.1 Transaction Lifetime Is the Real Limit

```text
Transaction starts
  -> SELECT to validate the request        2 ms
  -> HTTP call to the pricing service    180 ms   <-- connection held
  -> INSERT the order                      3 ms
  -> publish to Kafka                      8 ms    <-- connection held
  -> COMMIT                                2 ms
Total hold time                          195 ms
```

At 1,000 tx/s and 195 ms, concurrency is 195 transactions. At 5 ms of actual database work, the same throughput needs 5. The connection is held for 97% of the time by things that are not the database.

| Anti-pattern | Hold time added | Fix |
|---|---|---|
| HTTP call inside the transaction | 10–2,000 ms | Call before `BEGIN`, or use an outbox |
| Publish to a broker inside the transaction | 5–50 ms | Transactional outbox |
| Human approval | Minutes | Durable workflow |
| ORM lazy loading | N × query time | Eager load or explicit queries |
| Retry inside the transaction | Multiplies hold time | Roll back and retry outside |
| `SELECT ... FOR UPDATE` then sleep | Lock + connection | Never sleep while holding a lock |
| Large result streaming | Proportional to size | Paginate; stream outside the transaction |

### 3.2 Idle in Transaction

A transaction that has done its work but has not committed still holds its snapshot, its locks, and its connection.

```sql
-- Find the offenders
SELECT pid, state, now() - state_change AS idle_for, query
FROM pg_stat_activity
WHERE state = 'idle in transaction'
ORDER BY idle_for DESC;
```

| Cause | Consequence | Fix |
|---|---|---|
| Application code between statements | Locks held, vacuum blocked | Keep the block tight |
| Awaiting a network response | Long hold, pool starvation | Move the call out |
| Debugger or breakpoint | Minutes of hold | Statement timeout |
| ORM session left open | Bloat, lock waits | Explicit transaction scope |

Set `idle_in_transaction_session_timeout` to a value that is longer than any legitimate transaction and shorter than an outage.

### 3.3 Backpressure

A full pool must reject work, not queue it.

```text
Pool size           = 25
Queue bound         = 50
Acquire timeout     = 250 ms

If no connection in 250 ms:
  -> return 503 with Retry-After
  -> do not queue indefinitely
```

| Policy | Behaviour | Use for |
|---|---|---|
| **Fail fast** | Reject when the pool is full | User-facing APIs |
| **Bounded queue** | Wait up to a timeout, then reject | Moderate burst tolerance |
| **Load shedding** | Drop low-priority work first | Mixed criticality |
| **Rate limit** | Cap admission before the pool | Predictable overload |

An unbounded queue is the worst option: it converts a capacity problem into a latency problem, then into a timeout problem, and finally into a retry storm.

### 3.4 The Exhaustion Incident

**Symptoms.** p99 latency climbs to the request timeout; error rate rises; database CPU is low; `pg_stat_activity` shows `idle in transaction`; the pool wait metric is saturated.

**Diagnosis, in order:**

1. Count active versus idle connections. If active is low and idle-in-transaction is high, the problem is transaction lifetime.
2. Find the longest `idle in transaction` query and the code path that owns it.
3. Check whether a downstream dependency slowed down at the same time.
4. Check the pool queue depth and the acquire timeout.
5. Check whether autoscaling increased the instance count and multiplied the pool.

**Mitigation:**

| Action | Effect | Risk |
|---|---|---|
| Kill idle-in-transaction sessions | Frees connections immediately | Rolls back in-flight work |
| Reduce the pool per instance | Cuts fleet connections | Lower per-instance concurrency |
| Enable the pooler | Decouples clients from servers | Setup and a new hop |
| Shed low-priority traffic | Protects the critical path | Feature degradation |
| Roll back the downstream change | Removes the slow path | Depends on the cause |

**The systemic fix:** move external calls out of the transaction, add `idle_in_transaction_session_timeout`, bound the pool queue, and put the fleet connection count on a dashboard with an alert at 70% of `max_connections`.

### 3.5 Metrics That Predict the Incident

| Metric | Why | Alert |
|---|---|---|
| Pool in use / pool size | Utilisation | > 80% for 5 min |
| Pool wait time p99 | The queue forming | > 50 ms |
| Acquire timeout rate | Requests failing to get a connection | > 0.1% |
| Active vs idle-in-transaction | Where the connections are | Idle > 20% of pool |
| Fleet connections / `max_connections` | The multiplication trap | > 70% |
| Transaction duration p99 | The hold time | > 100 ms |
| Downstream latency | The thing that makes transactions slow | Any correlated rise |

### Checkpoint 4 — The Deep Dive

<details>
<summary>A service has a pool of 20, 30 instances, and a 400-connection limit. Is it safe?</summary>

No. 30 × 20 = 600 connections, 1.5× the limit. Under full load the last 200 connection attempts fail, and the failure looks like random errors rather than a capacity problem. The pool should be 400 × 0.7 / 30 ≈ 9 per instance, or the fleet needs a pooler.

</details>

<details>
<summary>Why is a long queue worse than a fast rejection?</summary>

Because a queued request still consumes a client, a timeout budget, and often a retry budget. When the queue length exceeds the timeout, every request in it is already doomed, and the retries add load. A fast 503 with `Retry-After` preserves capacity for requests that can succeed.

</details>

<details>
<summary>What is the first metric you would add to prevent this?</summary>

Pool wait time at p99, not utilisation. Utilisation tells you the pool is busy; wait time tells you requests are actually queuing. A pool at 95% with 1 ms waits is healthy; a pool at 60% with 200 ms waits is not.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Pool exhaustion** | Timeouts across all endpoints | Pool wait p99 | Kill idle transactions, shed load | Short transactions, backpressure |
| **Fleet oversubscription** | Random connection refused | Fleet count vs limit | Reduce pool, add pooler | Pool = budget / instances |
| **Idle in transaction** | Slow requests, vacuum lag | `pg_stat_activity` | Kill sessions | Timeout, move calls out |
| **Pooler mode mismatch** | `SET` ignored, temp table missing | Feature bugs after rollout | Session pooling for that path | Audit session state |
| **Autoscale connection storm** | Errors during scale-out | Connections per minute | Cap autoscaling by connection budget | Pooler, admission control |
| **Retry storm** | Load rises as capacity falls | Retry rate | Disable retries, shed | Idempotency and budget |
| **Connection leak** | Pool slowly drains | In-use count grows | Restart, fix the leak | `finally` close, leak detection |

**The pattern:** pool failures look like application timeouts, not database errors. The database is the last place the team looks, and the first place the answer is.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Fleet connections** (first) | `too many connections` during scale-out | Pooler; pool = budget / instances |
| Transaction hold time | Pool util rises while CPU is flat | Move external calls out; outbox |
| Server connection memory | OOM or swap on the database | Fewer server connections; pooler |
| Pooler throughput | The pooler becomes the bottleneck | Multiple poolers; shard by service |
| Lock waits | Transactions hold connections while waiting | Lock timeout; shorter transactions |
| Cross-region latency | Hold time grows with RTT | Keep transactions regional |

**The first bottleneck is the fleet connection count.** At 10× instances, a fixed per-instance pool multiplies past the database limit before CPU becomes interesting.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Sizing the pool for the average | The tail starves everyone | Size for p99 concurrency |
| Pool per instance without the fleet math | Multiplies past the limit | Budget / instances |
| HTTP call inside the transaction | Holds a connection for the call | Move it out, or outbox |
| Unbounded queue | Converts overload into timeouts | Bounded queue, fail fast |
| Raising `max_connections` | Memory and context switching | Pooler |
| Transaction pooling with session state | Silent bugs | Audit `SET`, temp tables, advisory locks |
| No idle-in-transaction timeout | Locks and connections held for minutes | Set the timeout |

### Spot the Mistake

> A candidate fixes pool exhaustion by doubling the pool from 25 to 50 on 40 instances. The database has a 500-connection limit. What happens?

<details>
<summary>Answer</summary>

The fleet goes from 1,000 to 2,000 connection attempts against a 500 limit, so 1,500 fail immediately. The failure moves from "slow timeouts" to "connection refused", and the database may also hit memory pressure from the connections it did accept. The correct fix is to reduce the per-instance pool to 500 × 0.7 / 40 ≈ 8, or to add a pooler. Doubling a pool that is already over the fleet budget makes the outage faster, not better.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Pool sizing | Little's Law plus fleet budget | Fixed 25 per instance | Instance count is stable and small |
| Pooler | Transaction mode | Session mode | A path needs session state |
| Queue policy | Bounded, 250 ms timeout | Unbounded queue | Batch workloads with SLA slack |
| Transaction scope | Database work only | HTTP calls inside | The call must be atomic with the write |
| Serverless | External pooler | Direct connections | Function concurrency is bounded and low |
| Fleet alert | 70% of `max_connections` | 90% | Never; 90% leaves no room for failover |

**The one-way door:** the pooler mode. Moving from session to transaction pooling requires auditing every use of session state, and moving back is a compatibility change.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | Compute baseline and tail concurrency | Two numbers |
| 5–15 | Size the pool for the fleet | Pool per instance |
| 15–25 | Choose the pooler mode | One decision, with the broken features listed |
| 25–35 | Write the backpressure policy | Queue bound and timeout |
| 35–45 | Write the exhaustion incident timeline | Six rows |

**Rubric:** 1 — knows Little's Law. 2 — sizes the fleet. 3 — chooses the pooler mode. 4 — designs backpressure. 5 — diagnoses the incident from metrics.

<details>
<summary>Model outline</summary>

Baseline: 5 connections. Tail: 20. Pool per instance: 7 at 50 instances and a 500 limit. Pooler: transaction mode, 20 server connections, `SET` moved to the connection string. Backpressure: 250 ms acquire timeout, 503 with `Retry-After`, low-priority shedding. Incident: downstream slowdown, 20 connections held, queue grows, retries, total timeout, database at 8% CPU; fix is outbox plus idle timeout plus the pool budget alert.

</details>

---

## Interview Simulator

### Q1. "How do you size a connection pool?"

<details>
<summary>Model answer</summary>

Little's Law: concurrency equals throughput times hold time. At 1,000 transactions/s and 5 ms, that is five connections; the 1% path that takes 2 seconds adds twenty. Then I divide the fleet budget by the number of instances, because the pool is shared across the fleet through the database's connection limit. A pool of seven per instance at fifty instances is often right, and a pool of twenty-five is an outage waiting for traffic.

</details>

**What earns the point:** the tail and the fleet multiplication, not just a formula.

### Q2. "Why is a long transaction worse than a slow query?"

<details>
<summary>Model answer</summary>

A slow query holds a connection for its duration. A long transaction holds a connection **and** a snapshot, locks, and possibly a pool slot across multiple statements and external calls. It blocks vacuum, increases bloat, and multiplies the concurrency the pool must cover. The query time is visible in a slow log; the transaction time often is not.

</details>

**What earns the point:** the snapshot, locks, and pool slot, not just duration.

### Q3. "When would you use session pooling instead of transaction pooling?"

<details>
<summary>Model answer</summary>

When the application depends on session state: `SET` that must persist, temporary tables, session-scoped advisory locks, `LISTEN`, or cursors with `HOLD`. Transaction pooling breaks those silently. I would keep a dedicated session-pooled path for the feature that needs it and transaction pooling for the rest, rather than giving up multiplexing everywhere.

</details>

**What earns the point:** the specific features and a split, not a blanket choice.

### Q4. "The pool is full and requests are timing out. What do you do in the first five minutes?"

<details>
<summary>Model answer</summary>

Check whether connections are active or idle in transaction. If idle, find the longest one and kill it; that frees the pool immediately. Then check for a downstream slowdown that made transactions long, and shed low-priority traffic. I would not raise the pool first, because that moves the problem to the database and can make it worse. The durable fix is moving external calls out of the transaction and adding a timeout.

</details>

**What earns the point:** diagnose before resize, and the idle-in-transaction check.

### Q5. "How does serverless change the answer?"

<details>
<summary>Model answer</summary>

It removes the bound on instance count, so a per-function pool multiplies without limit. The function should not own a database connection; it should go through an external pooler or a data API. The pooler's server pool is sized against the database, and the function concurrency is bounded by the pooler, not by the database's `max_connections`.

</details>

**What earns the point:** unbounded instances and the pooler as the budget owner.

### Interviewer Interrupt

> **Interviewer:** "Our pool is only 60% utilised and requests still wait 200 ms. How?"

<details>
<summary>Model answer</summary>

Utilisation averaged over a minute hides bursts. Requests may be arriving in a spike that consumes the pool for a few hundred milliseconds, or a few long transactions may hold connections while the average looks low. I would look at pool wait time p99 and the in-use count at second granularity, plus idle-in-transaction. A 60% average with a 200 ms p99 wait is a burst or a hold-time problem, not a capacity problem.

</details>

---

## Flashcards

<details>
<summary>What is Little's Law for a connection pool?</summary>

Concurrency equals throughput times hold time: `L = λW`. At 1,000 tx/s and 5 ms, five connections are in flight.
</details>

<details>
<summary>Why is the pool a fleet budget, not a per-instance setting?</summary>

Because every instance opens its own pool, and the database limit is shared. 50 instances × 25 = 1,250 connections against a 500 limit.
</details>

<details>
<summary>What does transaction pooling break?</summary>

Session state: `SET`, temporary tables, session advisory locks, `LISTEN`, and named prepared statements.
</details>

<details>
<summary>What is idle in transaction?</summary>

A session that has an open transaction but is not executing a statement. It holds a connection, a snapshot, and locks.
</details>

<details>
<summary>Why is an unbounded queue dangerous?</summary>

It converts overload into latency, then timeouts, then retries. A bounded queue with fast rejection preserves capacity.
</details>

<details>
<summary>What is the first metric to watch for pool exhaustion?</summary>

Pool wait time at p99, not utilisation. It shows requests actually queuing.
</details>

<details>
<summary>How much memory does a PostgreSQL connection cost?</summary>

Several megabytes per backend, commonly 5–10 MB, plus a process. 1,000 connections can consume gigabytes before any query runs.
</details>

<details>
<summary>Why move HTTP calls out of a transaction?</summary>

The connection is held for the call, which can be 10–2,000 ms. The transaction holds a snapshot and locks for the same time.
</details>

<details>
<summary>What is the fix for a transaction that must publish an event?</summary>

The transactional outbox: write the event to a table in the same transaction, and publish asynchronously.
</details>

<details>
<summary>What is the safe fleet connection target?</summary>

About 70% of `max_connections`, leaving headroom for migrations, admin sessions, and failover.
</details>

<details>
<summary>Why should serverless functions not connect directly?</summary>

Because the instance count is unbounded, so the connection count multiplies without limit. Use an external pooler.
</details>

<details>
<summary>At 20% slow path, what happens to concurrency?</summary>

200 requests/s × 2 s = 400 concurrent transactions, 16× the baseline. No median-sized pool covers it.
</details>

---

## One-Screen Cheat Card

```text
LITTLE'S LAW
  L = throughput x hold time
  1,000 tx/s x 5 ms = 5
  1% x 2 s          = 20
  pool              = 25

FLEET
  50 instances x 25 = 1,250
  max_connections   = 500  -> 2.5x over
  target            = 70% of max / instances
  50 x 7            = 350  (safe)

POOLER
  session      no multiplexing, session state safe
  transaction  multiplexes, breaks SET/temp/advisory/LISTEN
  statement    single statements only

HOLD TIME
  HTTP call inside tx      180 ms
  publish inside tx          8 ms
  actual DB work             5 ms

BACKPRESSURE
  bounded queue, 250 ms acquire timeout
  503 + Retry-After
  never unbounded

INCIDENT
  low CPU + idle in transaction + pool wait p99
  kill idle sessions, shed load, fix the slow path
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Little's Law** | `L = λW`: concurrency equals throughput times time in system |
| **Pool** | A bounded set of reusable database connections |
| **Pooler** | A proxy that multiplexes client connections onto fewer server connections |
| **Transaction pooling** | A server connection is assigned per transaction |
| **Session pooling** | A server connection is assigned per client session |
| **Idle in transaction** | An open transaction with no statement currently executing |
| **Backpressure** | Rejecting or slowing work when capacity is exhausted |
| **Acquire timeout** | How long a request waits for a connection before failing |
| **Connection leak** | A connection that is checked out and never returned |

---

## One-Minute Recall

1. What are the baseline and tail concurrency for 1,000 tx/s?
2. What is the fleet connection count at 50 × 25?
3. What does transaction pooling break?
4. What is the first metric for exhaustion?
5. What is the safe fleet target?
6. What is the fix for an event publish inside a transaction?

<details>
<summary>Answers</summary>

1. Five baseline and twenty on the slow path. 2. 1,250, against a 500 limit. 3. Session state: `SET`, temp tables, advisory locks, `LISTEN`, prepared statements. 4. Pool wait time p99. 5. About 70% of `max_connections`. 6. The transactional outbox.

</details>

### Teach-Back Challenge

Explain to a product manager, without notes, why the database can be mostly idle and the product still times out.

<details>
<summary>Model answer</summary>

Each request borrows one of a small number of database connections and keeps it until it finishes. If a request waits two seconds on another service, it keeps the connection for those two seconds without doing any database work. When enough requests do that at once, every connection is held by a request that is waiting, and new requests have nowhere to go. The database itself is barely working, which is why the graphs look fine while the product is down. The fix is to stop holding the connection while waiting, and to reject work quickly when the connections are all busy instead of letting everyone wait until they time out.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain Little's Law
- [ ] 3 — I can size a pool for a fleet
- [ ] 4 — I can defend the pooler mode and backpressure
- [ ] 5 — I can diagnose an exhaustion incident

---

## Related

- [Isolation levels and write skew](isolation-levels-and-write-skew.md) — what a transaction holds
- [Pessimistic locking](pessimistic-locking.md) — locks that extend hold time
- [Row-level locking](row-level-locking.md) — what the transaction actually locks
- [Schema and index design](schema-and-index-design.md) — query cost inside the transaction
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — the outbox pattern
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — retry storms and cascading failure
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks for the pool math

---

*Calibrated to: Principal Engineer database-reliability interviews — Little's Law, the fleet budget, the pooler mode, and the transaction that holds a connection for something else.*

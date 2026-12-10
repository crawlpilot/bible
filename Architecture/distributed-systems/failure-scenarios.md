# Distributed Systems — Five Worked Failure Scenarios

> Each scenario is a complete failure path: trigger, timeline, detection, blast radius, mitigation, recovery, and the trade-off that made the failure possible. The goal is to practice the answer an interviewer actually wants — **detection time, degraded behavior, and recovery**, not "we have replicas."

---

## How to Read These

Every scenario follows the same structure:

```text
System → Invariant → Trigger → Timeline → Detection → Blast radius
       → Immediate mitigation → Recovery → Prevention → Interview framing
```

The numbers are illustrative but realistic. Substitute your own system's numbers when you practice.

---

## Scenario 1 — Duplicate Charge During Primary Failover

**System:** Payment API → payment service → PostgreSQL primary + synchronous replica, with a client that retries on timeout.

**Invariant:** A customer is charged at most once per order.

### Trigger

The primary database crashes at 10:00:00. The failover promotes the replica in ~20 seconds. The client has a 3-second timeout and retries the `POST /payments` request.

### Timeline

| Time | Event |
|---|---|
| T+0.0s | Primary crashes mid-transaction; connection resets |
| T+0.1s | Client receives a connection error; retry logic fires |
| T+0.2s | Retry hits the old primary (still in DNS) and fails again |
| T+3.0s | Client times out; retry #2 |
| T+20s | Replica promoted; new primary accepts writes |
| T+21s | Retry #2 succeeds; charge committed |
| T+22s | Retry #1 (delayed in a queue) also reaches the new primary |
| T+23s | **Two charges for one order** |

The first attempt may have committed on the old primary before it crashed. With asynchronous replication, that write may be lost; with synchronous replication, it is on the replica. Either way, the retry can create a second charge because the API has no idempotency key.

### Detection

| Signal | Value |
|---|---|
| Duplicate charge alert | `count(distinct charge_id) > 1 per order_id` |
| Payment provider reconciliation | Mismatch between ledger and provider |
| Customer support tickets | "Charged twice" |
| Database failover event | Primary election at T+20s |

**Detection time matters more than the root cause.** If reconciliation runs nightly, the duplicate is found 12 hours later. If the payment service writes an idempotency record and alerts on conflicts, it is found in seconds.

### Blast radius

At 10K payment requests/s and a 3-second timeout, roughly 0.1–0.5% of in-flight requests are affected during a 20-second failover: **20–100 requests**, of which some are duplicates. The blast radius is small but the severity is high (money movement, regulatory exposure).

### Immediate mitigation

```sql
-- Idempotency table with a unique constraint
CREATE TABLE payment_idempotency (
    idempotency_key UUID PRIMARY KEY,
    request_hash    TEXT NOT NULL,
    response_body   JSONB,
    status          TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Claim the key atomically; the second request loses
INSERT INTO payment_idempotency (idempotency_key, request_hash, status)
VALUES ($1, $2, 'in_progress')
ON CONFLICT (idempotency_key) DO NOTHING
RETURNING idempotency_key;
```

If the insert returns a row, this request owns the operation. If it returns nothing, read the stored response (or wait for `in_progress` to finish) and return it. A different `request_hash` with the same key is a client bug: return `409`.

### Recovery

1. Identify duplicate charges by `order_id` and provider transaction ID.
2. Refund the duplicate (or void the authorization).
3. Reconcile the ledger against the provider.
4. Mark affected orders and notify support.
5. Replay any lost writes from the WAL/outbox.

### Prevention

| Control | Effect |
|---|---|
| Idempotency key on every unsafe retry | Duplicate requests return the original result |
| Unique constraint on `(order_id, charge_attempt)` | Database-level guard |
| Transactional outbox for provider calls | No dual-write gap |
| Synchronous replication + `synchronous_commit=on` | RPO = 0 for committed writes |
| Retry only on idempotent operations | Prevents blind duplication |
| Reconciliation job every 5 minutes | Detects provider drift early |

**Trade-off:** synchronous replication adds ~1–5 ms per commit and fails writes if the replica is unavailable. Asynchronous replication is faster but has RPO > 0. For payments, RPO = 0 is usually worth the latency.

### Interview framing

> "A failover does not create duplicates by itself; retries do. The fix is an idempotency key with a unique constraint and a stored response, plus an outbox so the provider call and the database commit cannot diverge. I would also reconcile with the provider every few minutes, because the database is not the only source of truth for money."

---

## Scenario 2 — Multi-Region Active-Active Oversell

**System:** Inventory service active in `us-east` and `eu-west`, both accepting writes, with asynchronous cross-region replication (lag ~200 ms).

**Invariant:** Never sell more units than exist.

### Trigger

One unit of a popular SKU remains. A buyer in the US and a buyer in Europe both purchase at the same time.

### Timeline

| Time | Event |
|---|---|
| T+0ms | US reads stock = 1 |
| T+50ms | EU reads stock = 1 (replication lag) |
| T+100ms | US writes stock = 0, order confirmed |
| T+150ms | EU writes stock = 0, order confirmed |
| T+200ms | Replication converges; both regions see 0 |
| T+201ms | **Two orders, one unit** |

Both writes are "last write wins" on the same key. The conflict is detected only when the replication stream arrives.

### Detection

| Signal | Value |
|---|---|
| Oversell counter | `sold > on_hand` |
| Reconciliation job | Mismatch between orders and inventory |
| Customer complaint | "Order cancelled after payment" |
| Replication lag metric | 200 ms p99 |

### Blast radius

For a flash sale at 50K orders/s, a 200 ms replication window can produce hundreds of oversells on hot SKUs. The blast radius is concentrated on high-demand items, exactly when the system is most loaded.

### Immediate mitigation

Pick one of three correctness models:

| Model | Mechanism | Cost |
|---|---|---|
| **Single-writer per SKU** | Route all writes for a SKU to a home region | Cross-region latency for remote buyers |
| **Quorum write** | Write to a majority of replicas before confirming | Higher latency; unavailable without quorum |
| **Reservation + compensation** | Reserve locally, confirm globally; cancel one order on conflict | Customer-visible cancellation |

```sql
-- Conditional write: only decrement if stock is sufficient
UPDATE inventory
SET on_hand = on_hand - 1, version = version + 1
WHERE sku = 'ABC' AND on_hand >= 1 AND version = $expected_version
RETURNING on_hand, version;
```

If zero rows are updated, the reservation failed; do not confirm the order. This works within one region. Across regions, it needs a single writer or a consensus round.

### Recovery

1. Detect oversells by comparing orders to stock.
2. Cancel the later order (or the lower-priority customer) and refund.
3. Adjust inventory and notify support.
4. If the SKU is hot, switch it to single-writer mode until the sale ends.

### Prevention

| Control | Effect |
|---|---|
| Home-region ownership per SKU | Eliminates concurrent writes |
| Quorum writes for inventory | Linearizable decrement |
| Reservation TTL + confirmation | Bounds the conflict window |
| Hot-SKU detection | Route to a single partition/region |
| Load shedding on flash sales | Protects the invariant under overload |

**Trade-off (PACELC):** during a partition, choose **latency** (accept local writes, reconcile later) or **consistency** (require quorum, reject writes in the minority). For inventory, consistency usually wins; for a social "like" counter, latency can win.

### Interview framing

> "Active-active is a latency decision, not a consistency decision. If both regions can write the same inventory row, you have a conflict by construction. I would either make the SKU single-writer, use a quorum write, or reserve and compensate. The choice depends on whether overselling or a cross-region write delay is worse for the business."

---

## Scenario 3 — Poison Message Stalls a Kafka Partition

**System:** 12-partition `orders.events` topic, 50K messages/s ingress, a consumer group with 12 consumers, at-least-once processing.

**Invariant:** Every order event is processed exactly once in effect, and lag stays under 60 seconds.

### Trigger

A producer deploys a schema change that makes one event's `items` field a string instead of an array. The consumer throws a `ClassCastException` on that record and retries the batch forever.

### Timeline

| Time | Event |
|---|---|
| T+0s | Bad record at offset 1,500,000 on partition 7 |
| T+1s | Consumer throws; retries the same batch |
| T+30s | Batch fails again; consumer commits nothing |
| T+5min | `max.poll.interval.ms` (300s) exceeded; consumer evicted |
| T+5min | Rebalance; partition 7 reassigned; new consumer hits the same record |
| T+10min | Rebalance loop; partition 7 lag grows |
| T+30min | Lag on partition 7 = 2M records; other partitions normal |
| T+31min | **Consumer group is unstable; order processing for one shard is hours behind** |

### Detection

| Signal | Value |
|---|---|
| Consumer lag by partition | Partition 7: 2M; others: < 1K |
| Rebalance rate | > 10/hour (normally < 1/day) |
| Error logs | Same offset, same exception, repeated |
| `max.poll.interval` evictions | Increasing |

**Lag is per partition.** A single poison record can stall one shard while the aggregate lag looks moderate.

### Blast radius

One partition out of 12 = ~8% of orders delayed. If the partition key is `customer_id`, a subset of customers is affected; if it is `order_id`, the delay is spread but the lag is still concentrated.

### Immediate mitigation

```text
1. Stop the consumer group (or pause partition 7).
2. Inspect the record at the failing offset.
3. Move the record to a DLQ with headers: original topic, partition, offset, error, attempt.
4. Reset the consumer to offset + 1.
5. Resume; monitor lag.
```

```bash
# Inspect the record
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --partition 7 --offset 1500000 --max-messages 1

# Reset the group for one partition (group must be inactive)
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --group orders-consumer --topic orders.events:7 \
  --reset-offsets --to-offset 1500001 --execute
```

### Recovery

1. Fix the schema or the consumer's deserialization.
2. Replay the DLQ record through the fixed consumer.
3. Verify the order state and emit any missing downstream events.
4. Backfill the affected time window if downstream systems missed updates.

### Prevention

| Control | Effect |
|---|---|
| Schema registry + compatibility check | Catches the producer change in CI |
| Retry topics with bounded attempts | Does not block the main partition |
| DLQ with alerting and ownership | Failures are visible, not silent |
| Error classification | Permanent errors go to DLQ; transient retry |
| Idempotent consumer | Safe replay after a fix |
| Per-partition lag alerts | Detects a single stalled shard |

**Trade-off:** moving a record to a DLQ preserves partition progress but breaks strict ordering for that key. For order events, process the DLQ record before subsequent events for the same key, or accept a temporary ordering gap and reconcile.

### Interview framing

> "A poison message is not a throughput problem; it is a progress problem. The consumer retries forever because the error is deterministic. I would classify the error, bound retries, route to a DLQ with the original coordinates, and reset past the record. The schema registry check prevents the class of bug, and the DLQ gives me a replay path after the fix."

---

## Scenario 4 — Redis Lock Expires During a GC Pause

**System:** Two workers coordinate a nightly settlement job using `SET lock:settlement <id> NX PX 30000`. The job takes 10–60 seconds.

**Invariant:** Only one worker runs settlement at a time.

### Trigger

Worker A acquires the lock with a 30-second TTL. A 45-second stop-the-world GC pause freezes it. The lock expires. Worker B acquires it and starts settlement. Worker A wakes up and continues, believing it still holds the lock.

### Timeline

| Time | Event |
|---|---|
| T+0s | Worker A: `SET lock NX PX 30000` → OK |
| T+5s | Worker A starts settlement |
| T+10s | GC pause begins (45s) |
| T+30s | Lock TTL expires |
| T+31s | Worker B acquires the lock |
| T+32s | Worker B starts settlement |
| T+55s | Worker A resumes, still inside its critical section |
| T+56s | **Both workers write settlement records** |

### Detection

| Signal | Value |
|---|---|
| Duplicate settlement rows | Two records for the same period |
| Ledger mismatch | Double-counted payouts |
| Lock metrics | Lock acquired twice within TTL window |
| GC pause metric | 45s pause (normally < 200ms) |

### Blast radius

Settlement is a batch job, so the blast radius is the entire payout batch: potentially thousands of accounts and a large financial exposure. The failure is silent until reconciliation.

### Immediate mitigation

**Fencing token.** The lock service returns a monotonically increasing token; the storage layer rejects writes with a token lower than the last seen.

```text
Worker A: acquire lock → token 41
Worker B: acquire lock → token 42
Worker A: write with token 41 → rejected (stale)
Worker B: write with token 42 → accepted
```

```sql
-- Storage enforces the fence
UPDATE settlement_run
SET last_token = $token, status = 'running'
WHERE period = $period AND last_token < $token
RETURNING *;
```

If zero rows are updated, the worker has been fenced; it must stop and exit.

### Recovery

1. Identify duplicate settlement rows.
2. Reconcile against the ledger; reverse the duplicate payout.
3. Re-run the settlement for the affected period with a single worker.
4. Notify finance and support.

### Prevention

| Control | Effect |
|---|---|
| Fencing token | Makes stale lock holders harmless |
| Lease renewal with watchdog | Extends TTL while the process is alive |
| Short GC pauses | Reduce the chance of expiry |
| Database conditional write | Correctness does not depend on the lock |
| Idempotent settlement keyed by period | Duplicate runs are safe |

**Do not use a Redis lock as the only correctness mechanism.** A lock is an optimization to avoid duplicate work; the storage layer must enforce the invariant. Redlock does not fix GC pauses or clock skew.

### Interview framing

> "A lock with a TTL is a lease, not a mutex. If the holder pauses longer than the TTL, another holder can acquire it. The fix is fencing: the lock returns a monotonically increasing token, and the resource rejects writes from an older token. I would also make the job idempotent per period, so a duplicate run is harmless."

---

## Scenario 5 — Retry Storm Causes a Cascading Outage

**System:** Service A calls service B with 3 retries and no retry budget. B's p99 rises from 200 ms to 5 seconds because of a slow database.

**Invariant:** A slowdown in one dependency must not take down the caller or the whole tier.

### Trigger

A database index is dropped during a migration. B's queries slow down. A's retries multiply load on B, which is already saturated.

### Timeline

| Time | Event |
|---|---|
| T+0s | B p99 rises from 200 ms to 5s |
| T+1s | A's 2s timeout fires; A retries |
| T+2s | Retry load = 2× normal; B's queue grows |
| T+5s | Retry load = 3×; B's thread pool exhausted |
| T+10s | B returns 503; A retries 503s |
| T+15s | A's own thread pool fills; A's health check fails |
| T+20s | Load balancer removes A instances; error rate spikes |
| T+30s | **A and B are both down; the outage is now user-visible** |

### Detection

| Signal | Value |
|---|---|
| Retry rate | 3× baseline |
| B queue depth | Unbounded growth |
| B p99 | 5s → 30s |
| A error rate | 1% → 40% |
| A health check | Failing |

**The first signal is latency, not errors.** By the time errors spike, the retry storm is already amplifying load.

### Blast radius

A single slow dependency takes down every caller that retries aggressively. If A is shared across products, the outage spreads horizontally.

### Immediate mitigation

```text
1. Disable retries at the edge (feature flag).
2. Shed load at A: return 503 with Retry-After for excess traffic.
3. Increase B capacity if the bottleneck is CPU, not the database.
4. Fix the database: restore the index, kill long queries, add a read replica.
5. Drain queues; do not replay blindly until B is healthy.
```

### Recovery

1. Restore the missing index (or revert the migration).
2. Verify B's p99 and queue depth are back to baseline.
3. Re-enable retries gradually with a budget.
4. Replay failed work idempotently.
5. Post-incident: add a retry budget and circuit breaker.

### Prevention

| Control | Effect |
|---|---|
| Timeouts on every hop | Bounds the damage of a slow dependency |
| Retry budget (e.g., 10%) | Prevents amplification |
| Exponential backoff + jitter | Avoids synchronized retries |
| Circuit breaker | Stops calling a failing dependency |
| Bounded queues + load shedding | Rejects excess early |
| Health check grace period | Avoids removing all instances at once |
| Migration safety | Index changes tested and reversible |

**Trade-off:** retries improve availability for transient failures but amplify load during overload. The correct posture is **retry only idempotent operations, with a budget, and fail fast when the dependency is saturated.**

### Interview framing

> "Retries are a load multiplier. If a dependency is slow, retrying makes it slower. I would cap retries with a budget, add jitter, put a circuit breaker in front, and shed load at the caller. The database migration that dropped the index is the root cause, but the outage is a resilience-design failure: no timeout budget, no backpressure, and no retry cap."

---

## Cross-Scenario Comparison

| Scenario | Core failure | Detection | Key control | Trade-off |
|---|---|---|---|---|
| 1. Duplicate charge | Retry after ambiguous commit | Reconciliation, conflict alert | Idempotency key + unique constraint | Sync replication latency vs RPO |
| 2. Oversell | Concurrent writes across regions | Oversell reconciliation | Single writer or quorum | Latency vs consistency (PACELC) |
| 3. Poison message | Deterministic error blocks partition | Per-partition lag | DLQ + bounded retries | Ordering vs progress |
| 4. Expired lock | Lease expires during pause | Duplicate settlement | Fencing token | Lock TTL vs availability |
| 5. Retry storm | Retries amplify overload | Latency before errors | Retry budget + circuit breaker | Availability vs load protection |

---

## The Failure-Analysis Template

Use this in an interview or a design review:

```text
1. Invariant: what must never happen?
2. Trigger: what changes (crash, latency, partition, deploy, traffic spike)?
3. Timeline: what happens at T+0, T+1s, T+1min, T+1h?
4. Detection: which metric/log/alert fires, and how fast?
5. Blast radius: how many users/requests/tenants are affected?
6. Degraded behavior: what still works? What is rejected?
7. Mitigation: what stops the bleeding now?
8. Recovery: how do we restore correctness and replay work?
9. Prevention: which control makes this class of failure impossible or cheap?
10. Trade-off: what did we choose to give up?
```

---

## FAANG Interview Callout

**What the interviewer is testing:**

1. **Can you distinguish a crash from a slow node?** Partial failure is the default.
2. **Do you know where correctness lives?** Idempotency, fencing, quorum, or a single writer.
3. **Can you bound the blast radius?** Timeouts, budgets, queues, circuit breakers.
4. **Can you detect it?** Per-partition lag, reconciliation, p99, conflict counts.
5. **Can you recover?** Replay, compensate, reconcile, and verify.
6. **Do you name the trade-off?** Every control costs latency, availability, or complexity.

**30-second answer:**

> "I start with the invariant and the failure timeline. Then I ask where correctness is enforced: an idempotency key, a fencing token, a quorum, or a single writer. I bound the blast radius with timeouts, retry budgets, and load shedding, and I make detection per-shard rather than aggregate. Recovery is replay plus reconciliation, and every control has an explicit cost."

---

## Checkpoint — The Failure Test

<details>
<summary>Why is a duplicate charge worse than a failed charge?</summary>

Because a failed charge is visible and recoverable: the user retries, or the system retries safely. A duplicate charge is invisible until reconciliation, damages trust, and costs a refund plus support. The asymmetry is why payment paths pay for idempotency and reconciliation even when the failure is rare.

</details>

<details>
<summary>What makes the expired-lock scenario possible?</summary>

A holder that pauses past its lease and resumes believing it still owns the resource. The lock service is working correctly; the failure is that the resource cannot tell a stale holder from the current one. Fencing tokens are the fix.

</details>

<details>
<summary>What is the first move in a retry storm?</summary>

Stop the retries. Then shed load and reduce concurrency, because the retries are now the load that prevents recovery. Only after the system is stable do you investigate the original trigger.

</details>

---

## Interview Simulator

### Q1. "Which of the five scenarios is the most expensive, and why?"

<details>
<summary>Model answer</summary>

The duplicate charge, because it is a correctness failure with a financial and trust cost, and it is invisible until reconciliation. The oversell is also expensive but often reversible with a refund. The poison message and the retry storm are availability failures that recover when the load stops. The duplicate charge requires idempotency and a reconciliation process, and the user remembers it.

</details>

**What earns the point:** the invisibility and the trust cost.

### Q2. "How do you detect a duplicate charge?"

<details>
<summary>Model answer</summary>

At the payment boundary: an idempotency key per intent, a unique constraint on the provider's charge ID, and a reconciliation job that compares the ledger to the provider's settlement report. The job is the backstop, because the idempotency layer can still miss a case where the client generated a new key.

</details>

**What earns the point:** the key, the constraint, and reconciliation.

### Q3. "What is the systemic fix for a poison message?"

<details>
<summary>Model answer</summary>

A dead-letter queue with a bounded retry count, a poison-message detector, and an owner who can inspect and replay. The consumer must not retry forever, because a single malformed message becomes a partition stall and a lag incident. The fix is not "handle the bad message"; it is "make the bad message leave the hot path and become visible".

</details>

**What earns the point:** the DLQ, the bound, and the owner.

### Q4. "How does a retry storm start?"

<details>
<summary>Model answer</summary>

A dependency slows down, so requests time out, so clients retry, so the dependency receives more load and slows further. The amplification comes from retries at multiple layers and from synchronized retry timers. The fix is a retry budget, jitter, circuit breaking, and load shedding — and removing retries from the layers that do not own them.

</details>

**What earns the point:** the feedback loop and the amplification.

### Q5. "What is common across all five scenarios?"

<details>
<summary>Model answer</summary>

Each one is a correctness or availability failure caused by a missing boundary: a missing idempotency key, a missing fencing token, a missing quorum rule, a missing dead-letter path, a missing retry budget. The failure is not the bug; it is the absence of the mechanism that would have contained it. That is why the fix is systemic, not a patch.

</details>

**What earns the point:** the missing containment mechanism.

---

## Flashcards

<details>
<summary>What causes a duplicate charge on failover?</summary>

A write acknowledged by a primary that fails before replicating, followed by a client retry without an idempotency key.
</details>

<details>
<summary>How do you prevent a duplicate charge?</summary>

An idempotency key per payment intent, a unique constraint on the charge ID, and reconciliation against the provider.
</details>

<details>
<summary>What causes a multi-region oversell?</summary>

Two regions accept reservations against the same stock without a global invariant or a reservation protocol.
</details>

<details>
<summary>What is a poison message?</summary>

A message the consumer cannot process, which blocks the partition if retried forever.
</details>

<details>
<summary>What is the fix for a poison message?</summary>

A dead-letter queue with bounded retries, a detector, and an owner who can replay.
</details>

<details>
<summary>What is a retry storm?</summary>

A feedback loop where timeouts cause retries, retries add load, and the added load causes more timeouts.
</details>

<details>
<summary>What stops a retry storm?</summary>

A retry budget, jitter, circuit breaking, and load shedding — plus removing duplicate retry layers.
</details>

<details>
<summary>What makes an expired lock dangerous?</summary>

The old holder resumes after the lease expires and writes alongside the new holder.
</details>

<details>
<summary>What is the systemic fix for an expired lock?</summary>

A fencing token checked at the storage layer.
</details>

<details>
<summary>What do all five scenarios have in common?</summary>

A missing containment mechanism: idempotency, fencing, quorum, dead-letter, or a retry budget.
</details>

---

## One-Minute Recall

1. What prevents a duplicate charge?
2. What prevents a multi-region oversell?
3. What contains a poison message?
4. What stops a retry storm?

<details>
<summary>Answers</summary>

1. An idempotency key, a unique constraint, and reconciliation. 2. A global invariant or a reservation protocol. 3. A dead-letter queue with bounded retries. 4. A retry budget, jitter, circuit breaking, and load shedding.

</details>

---

## Related

- [Consistency models](consistency-models.md)
- [Replication patterns](replication-patterns.md)
- [Idempotency and exactly-once](idempotency-and-exactly-once.md)
- [Failure detection and recovery](failure-detection-and-recovery.md)
- [Distributed locking](distributed-locking-and-coordination.md)
- [Distributed transactions](distributed-transactions.md)
- [Multi-region distribution](multi-region-distribution.md)

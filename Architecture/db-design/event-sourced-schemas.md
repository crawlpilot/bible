# Event-Sourced and Append-Only Schemas

> **The log is the schema. Every other table is a cache with a rebuild time.**
>
> Event sourcing is not "Kafka plus a database". It is a decision that the facts are immutable, the current state is derived, and every read model can be thrown away and rebuilt.

**Scale of the worked example:** 6M events/day · 40 event types · 12 aggregates · 2.19B events/year<br>
**Target:** Principal / Staff Engineer — audit-heavy domains, ledgers, workflow, CQRS<br>
**Decision:** whether to event-source, how to version events, and how to rebuild projections<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Schema and index design](schema-and-index-design.md) · [Isolation levels](isolation-levels-and-write-skew.md) · [Idempotency and exactly-once](../distributed-systems/idempotency-and-exactly-once.md) · [Distributed transactions](../distributed-systems/distributed-transactions.md)

> [!NOTE]
> **How to read the numbers.** The event volume and storage figures are **stated assumptions** for a commerce ledger. Rebuild times depend on projection complexity and storage throughput; measure them on your workload rather than treating these as constants.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Decide whether event sourcing fits |
| **⏱️ 10 minutes** | [Level 1](#level-1--when-the-log-beats-the-row) + [Level 2](#level-2--the-schema) | Design the envelope and the projections |
| **🧠 45 minutes** | The full page + [schema evolution](#33-schema-evolution) | Defend versioning, rebuild, and erasure |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] When the log beats the row
- [ ] The envelope and the aggregate
- [ ] Projections and checkpoints
- [ ] Schema evolution
- [ ] PII erasure
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A mutable row stores the current state and forgets how it got there. When the business asks "why was this order refunded twice", "what did the price look like last Tuesday", or "rebuild the search index with a new field", the row cannot answer. Audit tables and triggers are added later, partially, and inconsistently.

**Solution.** Store the **events** — the facts that happened, in order — as the source of truth. Current state is a fold over the events. Read models are projections with a checkpoint, and they can be rebuilt from zero. Writes append; nothing is updated in place.

**Hardest part.** Living with an append-only schema. Events are written once and read forever, so a field name, a type, or a missing attribute is a decade-long commitment. Versioning and upcasting are not optional polish; they are the schema discipline.

**One sentence.** *Event sourcing trades update simplicity for history, replay, and a schema you can never take back.*

> [!IMPORTANT]
> Event sourcing is not the same as event-driven architecture. You can publish events without storing them as the source of truth, and you can event-source without a message broker. Choose event sourcing for the **write model's history**, not because the team wants a Kafka topic.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Events per day | **6M** | 69/s average, ~500/s peak |
| Events per year | **2.19B** | The log grows forever; retention is a design choice |
| Storage per year | **876 GB** | At ~400 B per event, before indexes and replicas |
| Snapshot interval | **100 events** | Average replay of 50 events per aggregate load |
| Full rebuild | **~30 hours** | 2.19B events at 20K events/s, per projection |

---

## The Big Picture

```mermaid
flowchart LR
    C[Command] --> A[Aggregate<br/>load + validate]
    A --> E[(Event log<br/>append only)]
    E --> P[Projection<br/>checkpoint]
    P --> R[(Read model)]
    Q[Query] --> R
    E -.->|replay| P2[New projection]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class C,Q client
    class A,E write
    class P,P2 storage
    class R read
```

**What to notice:** the query never reads the event log. It reads a projection. The log is the source of truth, but it is not the read path — which is why a slow projection does not slow writes, and a broken projection does not lose data.

### Follow One Refund

| Time | What happens | Where |
|---|---|---|
| **T+0** | Refund command arrives for order `ord_42` | API |
| **T+5 ms** | Aggregate loads 47 events, replays to current state | Write model |
| **T+6 ms** | Invariant check: refundable balance is 120.00 | Aggregate |
| **T+7 ms** | Append `OrderRefunded` at version 48 | Event log |
| **T+8 ms** | Commit; the write is durable | Database |
| **T+40 ms** | Projection consumes the event, updates the refunds read model | Projection |
| **T+41 ms** | Projection checkpoint advances to event 48 | Projection |
| **T+60 ms** | Customer's refund page reflects the new status | Read model |

**What to notice:** the write path validated against history, not against a mutable status column. The read path caught up 33 ms later, and the checkpoint is what makes a rebuild resumable.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Event schema** | Change the payload and migrate | Version the event, upcast on read, never mutate history |
| 2 | **Projection rebuild** | Drop the table and replay | Checkpointed replay, idempotent handlers, a rebuild budget |
| 3 | **PII erasure** | Delete the event | Crypto-shredding or a PII reference, because the log is immutable |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can name what event sourcing **costs** — schema commitment, eventual consistency on reads, rebuild time, and erasure. A candidate who lists only the benefits has not operated one.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>When does event sourcing beat a mutable row?</summary>

When the history is a product requirement or an audit obligation, when new read models are expected, when the same facts feed multiple consumers, or when a hot aggregate needs append-only writes instead of contended updates. It loses when the domain is simple CRUD and nobody will ever ask how the state was reached.

</details>

<details>
<summary>Why is the event log not the read model?</summary>

Because queries need shapes the log does not have: joins, aggregates, indexes for access patterns. A projection builds those shapes and can be rebuilt. Reading the log directly means replaying on every query, which is both slow and coupled to the event schema.

</details>

<details>
<summary>What is the one-sentence test for readiness?</summary>

Can the team name the aggregate boundaries, tolerate a read model that lags by seconds, and commit to versioning events for years? If any answer is no, start with an audit table, not event sourcing.

</details>

---

## Level 1 — When the Log Beats the Row

### 1.1 The Two Models

| Aspect | Mutable row | Event log |
|---|---|---|
| Source of truth | Current state | The sequence of facts |
| Update | `UPDATE` in place | `INSERT` a new event |
| History | Audit table, if added | By construction |
| Read | Direct query | Projection, possibly lagging |
| Concurrency | Row lock or version check | Aggregate version append |
| Schema change | Migrate rows | Version and upcast events |
| Delete | `DELETE` | Tombstone or crypto-shred |
| Debugging | Current state only | Full reconstruction |

### 1.2 The Fit Test

| Signal | Points toward events | Points toward rows |
|---|---|---|
| Audit or regulatory history | Strong | Weak |
| "Why is it in this state?" | Strong | Weak |
| Multiple read models from one write | Strong | Weak |
| Temporal queries ("as of last Tuesday") | Strong | Weak |
| Simple CRUD with no history need | Weak | Strong |
| Ad-hoc reporting across entities | Medium | Strong |
| Small team, first product | Weak | Strong |
| Hot aggregate with contention | Strong | Medium |

**The honest default:** most systems should use mutable rows plus an audit log, not full event sourcing. Event sourcing is justified when the history is used, not merely retained.

### 1.3 The Arithmetic

```text
Events per day              = 6,000,000
Average rate                = 6,000,000 / 86,400 = 69.4/s
Peak rate (7x average)      = ~486/s
Bytes per event             = 400 B
Storage per day             = 2.4 GB
Storage per year            = 876 GB
Three years                 = 2.63 TB

Aggregate load:
  average events per aggregate = 2.19B / 12 aggregates / 365 days ... not meaningful
  choose snapshot interval     = 100 events
  average replay on load       = 50 events
  at 10 microseconds per event = 0.5 ms
```

The snapshot interval is the lever. Replaying 50 events is fast; replaying 50,000 is not. Snapshots cap the load time at the cost of a second store and a consistency rule.

### 1.4 What Event Sourcing Does Not Give You

| Expectation | Reality |
|---|---|
| "Free audit" | You get history, but you still need access control and retention |
| "Easy debugging" | You can reconstruct, but you need tooling to do it |
| "No schema migrations" | You trade migrations for event versioning, which is harder |
| "Exactly-once" | You get at-least-once delivery plus idempotent handlers |
| "Eventually consistent is fine" | Only if the product tolerates it; some reads must be immediate |

### Checkpoint 2 — The Choice

<details>
<summary>Why is event versioning harder than a table migration?</summary>

A table migration changes rows in place and the old shape disappears. An event written in 2024 may be read in 2034 by a projection that expects the current shape, so the old event must remain readable forever. That means versioned event types, upcasters, or a weak schema that tolerates missing and extra fields — and tests for every historical version you still replay.

</details>

<details>
<summary>What is a snapshot, and what does it not replace?</summary>

A snapshot is the aggregate state at a version, stored to avoid replaying the full history. It does not replace the events: the log remains the source of truth, and a snapshot can be deleted and rebuilt. It is a cache with a version, not a second source of truth.

</details>

---

## Level 2 — The Schema

### 2.1 The Envelope

```sql
CREATE TABLE events (
  event_id       uuid        PRIMARY KEY,
  aggregate_type text        NOT NULL,
  aggregate_id   uuid        NOT NULL,
  version        bigint      NOT NULL,
  event_type     text        NOT NULL,
  event_version  int         NOT NULL DEFAULT 1,
  occurred_at    timestamptz NOT NULL,
  recorded_at    timestamptz NOT NULL DEFAULT now(),
  payload        jsonb       NOT NULL,
  metadata       jsonb       NOT NULL DEFAULT '{}',
  causation_id   uuid,
  correlation_id uuid,
  UNIQUE (aggregate_id, version)
);
```

| Field | Why it exists |
|---|---|
| `event_id` | Idempotency key for projections and consumers |
| `aggregate_type` / `aggregate_id` | The stream the event belongs to |
| `version` | Optimistic concurrency and ordering within the stream |
| `event_type` | The fact, in past tense |
| `event_version` | The schema version of the payload |
| `occurred_at` | Domain time, when it happened |
| `recorded_at` | System time, when it was stored |
| `payload` | The fact's data |
| `metadata` | Actor, trace, tenant, request ID |
| `causation_id` | The command or event that caused this one |
| `correlation_id` | The workflow this event belongs to |

The unique constraint on `(aggregate_id, version)` is the concurrency control. Two writers appending version 48 produce one success and one unique violation, which the command handler retries after reloading.

### 2.2 Event Naming

| Bad | Good | Why |
|---|---|---|
| `OrderUpdated` | `OrderShipped` | An update hides the fact |
| `Refund` | `RefundIssued` | Past tense states what happened |
| `SetStatus` | `OrderCancelled` | A setter is a command, not an event |
| `Order` | `OrderPlaced` | A noun is a state, not a fact |

An event is a fact that cannot be argued with. If the name needs a verb in the imperative, it is a command.

### 2.3 Projections

```sql
CREATE TABLE projection_checkpoints (
  projection   text PRIMARY KEY,
  last_event   bigint NOT NULL,
  updated_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE refunds_read_model (
  order_id     uuid PRIMARY KEY,
  refunded     numeric(12,2) NOT NULL,
  last_event   uuid NOT NULL,
  updated_at   timestamptz NOT NULL
);
```

```text
for each event after the checkpoint:
  if event_id already applied to this projection: skip
  apply the handler
  update the checkpoint in the same transaction
```

| Property | Why |
|---|---|
| Checkpoint in the same transaction as the read model | Exactly-once effect on the projection |
| `event_id` unique per projection | Idempotency across retries |
| Handler is pure and deterministic | Rebuild produces the same result |
| Rebuild writes to a new table, then swaps | No window where the read model is empty |

### 2.4 Snapshots

```sql
CREATE TABLE snapshots (
  aggregate_id uuid NOT NULL,
  version      bigint NOT NULL,
  state        jsonb NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (aggregate_id, version)
);
```

Load: read the latest snapshot, then replay events after its version. Write a new snapshot every N events, asynchronously — a snapshot write must not block the command.

### Checkpoint 3 — The Design

<details>
<summary>Why is the checkpoint update in the same transaction as the read model?</summary>

Because otherwise a crash between the two either loses an event (checkpoint advanced, read model not updated) or double-applies it (read model updated, checkpoint not advanced). The unique `event_id` makes the double-apply safe, but the same transaction makes the common case exact.

</details>

<details>
<summary>Why rebuild into a new table and swap, rather than truncate and replay?</summary>

Because truncating causes a window where queries see an empty or partial read model. A new table builds in the background, catches up to the live tail, and then a view or rename swaps it in atomically. The old table stays as a rollback until the new one is verified.

</details>

---

## Level 3 — The Deep Dives

### 3.1 Rebuild Time Is a Product Constraint

```text
Events to replay         = 2,190,000,000
Replay rate              = 20,000 events/s
Rebuild time             = 109,500 s = 30.4 hours

At 50,000 events/s       = 43,800 s = 12.2 hours
With 8 parallel partitions = 3.8 hours
```

A 30-hour rebuild is not an operational detail; it is a constraint on when you can change a projection. If the business needs a new read model for a launch, the rebuild must finish before the launch, and a bug in the handler restarts the clock.

| Mitigation | Effect | Cost |
|---|---|---|
| Parallel replay by aggregate | Linear speedup | Ordering constraints per aggregate |
| Snapshot the projection periodically | Resume, not restart | Extra storage |
| Rebuild only the affected range | Minutes instead of days | Requires a time-bounded projection |
| Keep the old projection during rebuild | No downtime | Double storage |
| Precompute in a warehouse | Offload replay | Another system |

### 3.2 Ordering and Idempotency

Events are ordered **within an aggregate**, not globally. A projection that needs global order must derive it from a log position or a timestamp with a tiebreaker.

| Requirement | Mechanism |
|---|---|
| Per-aggregate order | `version` and a single writer per stream |
| Global order | A single log partition, or a sequence number |
| Idempotent apply | Unique `(projection, event_id)` |
| Duplicate detection | Consumer offset plus the unique key |
| Out-of-order tolerance | Version check; buffer or reject older versions |

A projection that assumes global order across partitions will produce a read model that depends on scheduling. Test it by replaying partitions in reverse.

### 3.3 Schema Evolution

| Change | Allowed? | How |
|---|---|---|
| Add an optional field | Yes | Old events lack it; handler defaults |
| Add a required field | No, not to old events | New event version with an upcaster |
| Rename a field | No | Add the new name; read both |
| Change a type | No | New version; upcast on read |
| Remove a field | Never from history | Stop reading it; keep the data |
| Change semantics | New event type | `OrderCancelled` vs `OrderVoided` are different facts |

```text
Upcaster:
  v1 payload { "amount": "12.34" }
  v2 payload { "amount": { "value": 12.34, "currency": "USD" } }

  read v1 -> transform to v2 in memory -> hand to the handler
  never rewrite the stored event
```

| Versioning strategy | How it works | Trade-off |
|---|---|---|
| **Versioned event types** | `OrderPlacedV2` alongside `OrderPlaced` | Explicit; many types |
| **Weak schema** | JSON with optional fields; handler tolerates absence | Flexible; easy to drift |
| **Upcasters** | Transform old versions on read | One place to maintain; must cover every version |
| **Schema registry** | Avro/Protobuf with compatibility rules | Strong typing; tooling required |

### 3.4 PII and Erasure

An immutable log and a right-to-erasure requirement are in direct tension. Deleting an event breaks the stream's history and the projections that depend on it.

| Approach | Mechanism | Residual risk |
|---|---|---|
| **Crypto-shredding** | Encrypt PII with a per-subject key; delete the key | Ciphertext remains; unreadable |
| **PII reference** | Store a token in the event; PII lives in a mutable store | The store must be deleted too |
| **Tombstone event** | Append `PersonalDataErased`; projections redact | Original payload remains |
| **Selective redaction** | Rewrite the event payload, keep the fact | Breaks immutability and audit |

Crypto-shredding is the usual answer for event-sourced systems: the event keeps its shape, the PII becomes unreadable, and the audit trail of the fact remains. It requires key management to be part of the design from day one, not retrofitted.

### 3.5 The Operational View

| Signal | Why | Alert |
|---|---|---|
| Projection lag (events) | Reads are stale | > 10,000 events |
| Checkpoint age | A projection is stuck | > 5 minutes |
| Replay rate | Rebuild progress | Below target |
| Event log growth | Storage and vacuum | Above the retention plan |
| Snapshot hit rate | Load time | Below 90% |
| Duplicate apply rate | Idempotency working | Any sustained rise |
| Poison event retries | A handler cannot process an event | > 3 attempts |

### Checkpoint 4 — The Deep Dive

<details>
<summary>Why can a projection rebuild produce a different result than the live projection?</summary>

Because the handler depends on something outside the event: the current time, a random value, an external API, or the order of concurrent events. A rebuild replays the same events with a different environment. Handlers must be deterministic functions of the event and their own state; anything else makes the read model unreproducible.

</details>

<details>
<summary>What breaks if the event log uses Kafka log compaction?</summary>

Compaction keeps only the latest record per key, which deletes earlier events in the stream. For an event-sourced aggregate, that destroys the history the state is derived from. Event topics need delete-based retention, or the events must be stored in a database that does not compact.

</details>

<details>
<summary>How do you delete a customer's data from an immutable log?</summary>

Crypto-shredding is the usual approach: PII is encrypted with a per-subject key, and erasure deletes the key. The event remains, the ciphertext remains, and the data is unreadable. A tombstone event records the erasure for projections. Rewriting history is the last resort and breaks the audit guarantee.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Projection lag** | Stale read model | Lag metric | Scale consumers, replay | Lag SLO |
| **Stuck checkpoint** | A page never updates | Checkpoint age | Restart, fix the poison event | Dead-letter and retry |
| **Duplicate apply** | Double-counted refund | Reconciliation | Rebuild the projection | Unique `event_id` |
| **Rebuild overrun** | Launch blocked | Replay rate | Parallelize, narrow the range | Rebuild budget |
| **Schema drift** | Handler crashes on old events | Replay failure | Upcaster, versioned type | Contract tests per version |
| **PII erasure failure** | A deleted user still visible | Erasure audit | Crypto-shred, rebuild | Key-per-subject from day one |
| **Log growth** | Disk full, slow queries | Storage trend | Archive, partition, retention | Partition by time |

**The pattern:** event-sourced failures are read-side and time-shaped. Writes keep succeeding while the read model is wrong or late.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Projection replay** (first) | Rebuild exceeds the maintenance window | Parallel replay by aggregate; incremental projections |
| Event log size | Query and vacuum cost | Partition by time; archive cold events |
| Aggregate load | Slow commands | Snapshots; smaller aggregates |
| Consumer throughput | Lag grows | Partition by aggregate ID; batch handlers |
| Schema versions | Upcaster complexity | Retire old versions only after the retention window |
| Snapshot storage | Cost | Snapshot less often; compress |

**The first bottleneck is projection replay.** At 10× events, a 30-hour rebuild becomes 300 hours unless the replay is parallel and incremental.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Event sourcing a CRUD app | Cost without a use for history | Audit table first |
| Events named as commands | The log records intent, not facts | Past-tense fact names |
| Mutating stored events | Destroys the audit guarantee | Upcast on read |
| Global ordering assumption | Projections depend on scheduling | Order per aggregate; use a log position for global |
| Non-deterministic handlers | Rebuild differs from live | Pure functions of event and state |
| No snapshot | Load time grows with history | Snapshot every N events |
| Kafka compaction on an event topic | History deleted | Delete retention |

### Spot the Mistake

> A team stores events in Kafka with compaction enabled, replays into a Postgres read model, and updates the read model before committing the consumer offset. What breaks?

<details>
<summary>Answer</summary>

Three things. Compaction deletes earlier events for the same key, so the aggregate's history is incomplete and a rebuild cannot reconstruct state. The offset commit after the read-model update means a crash between them re-applies the event, which is only safe if the handler is idempotent. And if the read model is updated in a different transaction from the offset, there is no exactly-once effect. The fixes are delete retention, a unique `event_id` per projection, and a checkpoint stored with the read model.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Source of truth | Event log for the ledger | Mutable balance row | Audit need disappears (never) |
| Event schema | Versioned types plus upcasters | Rewrite history | Never |
| Projection consistency | Checkpoint in the same transaction | At-least-once only | The handler is naturally idempotent |
| Snapshot interval | Every 100 events | Every event | Load time exceeds the budget |
| PII | Crypto-shredding | Payload deletion | Erasure is not a requirement |
| Event storage | Postgres partitioned by time | Kafka with compaction | Global ordering requires a log |

**The one-way door:** the event schema. Once events are written, every future reader must understand them.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | Name the aggregate and the facts | Three event names |
| 5–15 | Write the envelope and the unique constraint | DDL |
| 15–25 | Design one projection and its checkpoint | DDL plus handler rules |
| 25–35 | Compute the rebuild time | One number |
| 35–45 | Write the schema-evolution rule for one field | An upcaster |

**Rubric:** 1 — knows the difference from event-driven. 2 — names the events. 3 — designs the projection and checkpoint. 4 — sizes the rebuild. 5 — handles versioning and erasure.

<details>
<summary>Model outline</summary>

Aggregate: order. Events: `OrderPlaced`, `OrderPaid`, `OrderRefunded`. Envelope with `(aggregate_id, version)` unique. Projection `refunds_read_model` with a checkpoint in the same transaction and a unique `event_id`. Rebuild: 2.19B events at 20K/s is 30 hours; parallelize by aggregate to 4 hours. Evolution: `OrderPlacedV2` adds `currency`; an upcaster defaults it to USD for v1 events. PII: customer email encrypted with a per-customer key; erasure deletes the key.

</details>

---

## Interview Simulator

### Q1. "When would you not use event sourcing?"

<details>
<summary>Model answer</summary>

When the history is not a product requirement and the team is small. A CRUD app with an audit table gets most of the compliance value at a fraction of the cost: no event versioning, no projection lag, no rebuild budget. I would also avoid it when ad-hoc reporting across entities is the primary read pattern, because projections multiply. Event sourcing is justified when the log is queried, replayed, or fanned out — not because it sounds more advanced.

</details>

**What earns the point:** naming the cost and a concrete alternative.

### Q2. "How do you handle a schema change to an event?"

<details>
<summary>Model answer</summary>

Never rewrite stored events. Add a new event version with the new shape, or add an optional field that old events lack, and upcast old versions on read. Every version that can still be replayed needs a test. If the change is semantic — a different fact, not a different shape — add a new event type, because `OrderCancelled` and `OrderVoided` are not the same event with a renamed field.

</details>

**What earns the point:** upcasting, no rewriting, and the semantic distinction.

### Q3. "A projection is wrong and needs a rebuild. What is the plan?"

<details>
<summary>Model answer</summary>

Build into a new table, not a truncate. Replay from the earliest checkpoint in parallel by aggregate, keep the live tail applied, and swap with a view or rename when caught up. The rebuild time is 2.19B events at the measured replay rate — about 30 hours single-threaded, so parallelize. Keep the old table as a rollback. If the handler is non-deterministic, fix that first or the rebuild reproduces a different wrong answer.

</details>

**What earns the point:** no truncate, parallel replay, and determinism.

### Q4. "How do you delete a user from an immutable log?"

<details>
<summary>Model answer</summary>

Crypto-shredding. PII is encrypted with a per-subject key; erasure deletes the key, leaving the event structure and the audit trail intact but the data unreadable. A tombstone event records the erasure so projections redact it. Rewriting the event breaks immutability; deleting the event breaks the stream. If the PII is in a separate mutable store, delete it there and keep only a token in the event.

</details>

**What earns the point:** crypto-shredding and the tension, not "just delete it".

### Q5. "What is the difference between event sourcing and event-driven architecture?"

<details>
<summary>Model answer</summary>

Event sourcing makes the event log the source of truth for the write model; state is derived by replay. Event-driven architecture is about how components communicate — publishing events so others can react. You can publish integration events from a mutable database, and you can event-source without a broker. The confusion leads teams to adopt Kafka and assume they have event sourcing, when they have a message bus and a mutable table.

</details>

**What earns the point:** source of truth versus integration.

### Interviewer Interrupt

> **Interviewer:** "Our read model is 30 seconds behind. Is that acceptable?"

<details>
<summary>Model answer</summary>

It depends on the read. For a refunds dashboard, 30 seconds is fine and I would state it as an SLO. For a page the customer sees immediately after writing, it is not — that read needs read-your-writes, either by reading the write model for that request or by waiting on the projection checkpoint. The answer is per read path, not per system. I would measure the lag distribution, not the average, because the tail is what users notice.

</details>

---

## Flashcards

<details>
<summary>What is event sourcing?</summary>

Storing the sequence of facts as the source of truth and deriving current state by replaying them.
</details>

<details>
<summary>What is the difference between event sourcing and event-driven architecture?</summary>

Event sourcing is about the write model's source of truth; event-driven architecture is about integration between components. They are independent.
</details>

<details>
<summary>What enforces concurrency in an event store?</summary>

A unique constraint on `(aggregate_id, version)`. Two writers appending the same version produce one conflict.
</details>

<details>
<summary>What is a projection checkpoint?</summary>

The position in the event log that a projection has processed. It makes replay resumable.
</details>

<details>
<summary>Why store the checkpoint with the read model?</summary>

So the read-model update and the checkpoint commit atomically, preventing lost or double-applied events.
</details>

<details>
<summary>What is a snapshot?</summary>

A stored aggregate state at a version, used to avoid replaying the full history. It is a cache, not the source of truth.
</details>

<details>
<summary>What is an upcaster?</summary>

A function that transforms an old event version into the current shape at read time, without rewriting stored events.
</details>

<details>
<summary>Why can a rebuild produce a different result?</summary>

Because the handler is non-deterministic: it depends on time, randomness, an external call, or concurrency. Handlers must be pure functions of the event and their state.
</details>

<details>
<summary>Why does Kafka compaction break event sourcing?</summary>

It keeps only the latest record per key, deleting earlier events that the state depends on.
</details>

<details>
<summary>How do you erase PII from an immutable log?</summary>

Crypto-shredding: encrypt with a per-subject key and delete the key. The event remains, the data is unreadable.
</details>

<details>
<summary>What is the rebuild cost at 2.19B events and 20K events/s?</summary>

About 30 hours single-threaded; parallel replay by aggregate reduces it.
</details>

<details>
<summary>What is the honest default for most systems?</summary>

Mutable rows plus an audit log. Event sourcing is justified when the history is actually used.
</details>

---

## One-Screen Cheat Card

```text
EVENT SOURCING
  facts are the source of truth
  state = fold(events)
  reads come from projections

USE WHEN
  audit is a product requirement
  temporal queries
  multiple read models
  append-only write contention

AVOID WHEN
  simple CRUD
  ad-hoc reporting
  small team, first product

SCHEMA
  (aggregate_id, version) UNIQUE  -> concurrency
  event_id                        -> idempotency
  occurred_at vs recorded_at      -> domain vs system time
  past-tense fact names

PROJECTION
  checkpoint in the same transaction
  unique (projection, event_id)
  pure, deterministic handlers
  rebuild into a new table, then swap

EVOLUTION
  add optional fields
  new version + upcaster
  never rewrite history
  new event type for new meaning

ERASURE
  crypto-shred per-subject key
  tombstone event for projections

NUMBERS
  6M/day = 69/s avg, ~500/s peak
  2.19B/year, 876 GB/year
  rebuild 2.19B at 20K/s = 30 h
  snapshot every 100 events = 50 replay
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Event** | An immutable record of a fact that happened, in past tense |
| **Aggregate** | A consistency boundary that validates commands and emits events |
| **Projection** | A read model built by applying events in order |
| **Checkpoint** | The log position a projection has processed |
| **Snapshot** | A stored aggregate state at a version |
| **Upcaster** | A read-time transform from an old event version to the current one |
| **Crypto-shredding** | Deleting the encryption key to make immutable data unreadable |
| **CQRS** | Command-query responsibility segregation; separate write and read models |
| **Log compaction** | Keeping only the latest record per key; incompatible with event history |
| **Rebuild** | Replaying the log to reconstruct a projection |

---

## One-Minute Recall

1. What enforces concurrency in the event store?
2. Where is the checkpoint stored?
3. What does a snapshot replace?
4. What is the rebuild time for 2.19B events at 20K/s?
5. How do you erase PII?
6. What is the difference from event-driven architecture?

<details>
<summary>Answers</summary>

1. A unique `(aggregate_id, version)` constraint. 2. In the same transaction as the read model. 3. Replaying the full history — not the events themselves. 4. About 30 hours single-threaded. 5. Crypto-shredding, plus a tombstone event. 6. Event sourcing is the write model's source of truth; event-driven is integration.

</details>

### Teach-Back Challenge

Explain to a product manager, without notes, why the history is stored instead of just the current state, and what that costs.

<details>
<summary>Model answer</summary>

The current state tells you what is true now, but not how it got there. If a customer disputes a refund or an auditor asks why an order was cancelled, the current row cannot answer; the history can. Storing every change as an immutable fact means we can rebuild any view of the data, including new ones we have not thought of yet, and we can prove what happened. The cost is that every fact is written once and read for years, so changing its shape later is hard — we have to keep old versions readable — and the views are built separately, so they can lag by seconds. We also have to design deletion carefully, because the log is meant to be permanent.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the model
- [ ] 3 — I can design the envelope and projection
- [ ] 4 — I can defend versioning and rebuild
- [ ] 5 — I can handle erasure and ordering

---

## Related

- [Schema and index design](schema-and-index-design.md) — the mutable-row alternative
- [Isolation levels and write skew](isolation-levels-and-write-skew.md) — invariants across aggregates
- [Migration runbook](migration-runbook.md) — changing the event store safely
- [Idempotency and exactly-once](../distributed-systems/idempotency-and-exactly-once.md) — at-least-once delivery
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — the outbox and the log
- [Saga orchestration vs choreography](../microservices/saga-orchestration-vs-choreography.md) — workflows over events
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks for the rebuild time

---

*Calibrated to: Principal Engineer data-modeling interviews — the log as truth, the projection as cache, and the schema commitment that never expires.*

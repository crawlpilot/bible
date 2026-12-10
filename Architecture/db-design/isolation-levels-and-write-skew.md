# Isolation Levels and Write Skew

> **Two transactions touch different rows. Neither blocks. Both commit. The invariant is broken.**
>
> Every locking diagram you have seen says these transactions do not conflict. That is exactly why write skew survives code review and shows up as a pager alert at 03:00.

**Scale of the worked example:** 5 doctors · 2 on call minimum · 40 shift changes/day<br>
**Target:** Principal / Staff Engineer — payments, inventory, scheduling, any invariant that spans rows<br>
**Decision:** isolation level per transaction, how to materialize the conflict, and the retry budget<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Optimistic locking](optimistic-locking.md) · [Pessimistic locking](pessimistic-locking.md) · [Consistency models](../distributed-systems/consistency-models.md) · [Schema and index design](schema-and-index-design.md)

> [!NOTE]
> **How to read the numbers.** The rota, inventory, and balance examples are **stated illustrations** with round numbers, chosen so the arithmetic is checkable. Engine behaviour is described from documented semantics for PostgreSQL, MySQL/InnoDB, SQL Server, Oracle, CockroachDB, and Spanner; verify against the version you run before relying on it.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain write skew without a diagram |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-ladder-and-what-it-actually-buys) + [Level 2](#level-2--how-each-engine-implements-it) | Pick the level and the engine-specific fix |
| **🧠 45 minutes** | The full page + [the retry budget](#35-the-retry-budget) | Defend the abort rate and the retry policy |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The anomaly ladder
- [ ] What each engine actually does
- [ ] The three shapes of write skew
- [ ] The four fixes
- [ ] The retry budget
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Snapshot isolation gives every transaction a consistent view and detects conflicts only when two transactions write the **same row**. Many invariants span rows: at least two doctors on call, stock never negative, balance never overdrawn. Two transactions can each read the rows that satisfy the invariant, each write a different row, and both commit into a state that violates it.

**Solution.** Either buy serializability (which costs aborts), or **materialize the conflict** so the database can see it: write a version row, a reservation row, or a counter row that both transactions must touch. The third option is an atomic conditional write that re-checks the invariant in the `WHERE` clause.

**Hardest part.** Knowing which transactions need which treatment. Serializable everywhere at 5,000 transactions/s is an abort budget nobody signed up for. Read Committed everywhere is a correctness bug waiting for a quiet Tuesday.

**One sentence.** *If two transactions can both be right and still break the rule, the rule is not in the database yet.*

> [!IMPORTANT]
> The default isolation level of every major database is weaker than the level most engineers assume they have. PostgreSQL, Oracle, and SQL Server default to Read Committed; MySQL defaults to Repeatable Read, which is snapshot isolation and still permits write skew. Only Serializable prevents it, and only if you retry.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Doctors on call | **2 of 5 minimum** | The invariant that no single row owns |
| Rows written by each transaction | **1** | No write-write conflict, so snapshot isolation sees nothing |
| Invariant after both commit | **1 on call** | The failure the user experiences: no one answers |
| Serializable abort rate at moderate contention | **0.5–5%** | The price of correctness; it is a capacity input |
| Abort probability after 4 attempts at 5% | **0.0006%** | Why a bounded retry loop turns serializability into an SLO |

---

## The Big Picture

```mermaid
flowchart LR
    A[Tx A reads<br/>3 on call] --> B[Decides:<br/>I can leave]
    C[Tx B reads<br/>3 on call] --> D[Decides:<br/>I can leave]
    B --> E[Writes row A]
    D --> F[Writes row B]
    E --> G{Commit check}
    F --> G
    G -->|different rows| H[Both commit]
    H --> I[Invariant broken<br/>1 on call]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100

    class A,C client
    class B,D,E,F write
    class G storage
    class H,I risk
```

**What to notice:** the conflict is in the **read set**, not the write set. Row-level conflict detection only compares writes, so it cannot see that each transaction's decision depended on the row the other one changed.

### Follow One Broken Rota

| Time | What happens | Where |
|---|---|---|
| **T+0** | Alice opens the rota; reads 5 rows, 3 marked on call | App |
| **T+4 ms** | Bob opens the same rota; reads the same 5 rows | App |
| **T+10 ms** | Alice concludes "two others remain" and sets her own row to off-call | App |
| **T+14 ms** | Bob reaches the same conclusion and sets his own row to off-call | App |
| **T+20 ms** | Alice commits; one row updated, no conflict | DB |
| **T+24 ms** | Bob commits; a different row, no conflict | DB |
| **T+2 s** | Page fires; Carol is the only doctor on call | On-call |

**What to notice:** every read was consistent, every write was valid, and both commits were legal under snapshot isolation. The bug is the gap between *reading three* and *writing one*.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **The invariant spans rows** | "Add a unique constraint" | Materialize it: one row or counter that every writer must touch |
| 2 | **Serializable is slow** | "Use Read Committed and be careful" | Measure the abort rate; retry with a budget; narrow serializable to the invariant's transactions |
| 3 | **The ORM hides the read** | `obj.count = obj.count - 1; save()` | Conditional `UPDATE ... WHERE` or a version check the ORM cannot skip |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you know that *conflict* is a property of the read-write dependency graph, not of two writes landing on the same row. If you can draw the two-transaction interleaving and name the anomaly, you are already ahead of most candidates.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why does a row-level lock not prevent write skew?</summary>

Because the two transactions write different rows. There is no lock to contend on. Preventing write skew requires tracking what each transaction read, or forcing every transaction to write a common row — which is what materializing the conflict does.

</details>

<details>
<summary>Is Repeatable Read in MySQL the same as Serializable?</summary>

No. InnoDB's Repeatable Read gives each transaction a consistent snapshot and uses next-key locks for locking reads, but it does not detect read-write dependencies. Plain `SELECT` reads the snapshot, so two transactions can still read overlapping data and write disjoint rows. Serializable in MySQL promotes plain reads to shared locking reads, which does prevent it.

</details>

<details>
<summary>What is the one-sentence test for write skew?</summary>

If you delete one transaction's write and the other transaction's write is still correct, but keeping both breaks an invariant, you have write skew.

</details>

---

## Level 1 — The Ladder and What It Actually Buys

### 1.1 The Anomaly Ladder

Isolation levels are defined by the anomalies they forbid, and the definitions are not standardized across engines. This is the practical ladder.

| Anomaly | What happens | Prevented by |
|---|---|---|
| **Dirty write** | Tx B overwrites a row Tx A has written but not committed | Every level in every major engine |
| **Dirty read** | Tx B reads Tx A's uncommitted value | Read Committed and above |
| **Lost update** | Two transactions read the same value and both write a derived value | Repeatable Read with first-updater-wins, or an atomic `UPDATE` |
| **Read skew** | A transaction sees one table before a transfer and another after | Repeatable Read / snapshot isolation |
| **Phantom read** | A range query returns different rows on re-execution | Serializable, or locking reads with range locks |
| **Write skew** | Two transactions read overlapping rows, write disjoint rows, break an invariant | Serializable only |
| **Serialization anomaly** | Any result not explainable by some serial order | Serializable only |

> [!WARNING]
> "Repeatable Read" is not portable. PostgreSQL's Repeatable Read is snapshot isolation, which prevents lost updates but allows write skew. MySQL's Repeatable Read also uses a snapshot for plain reads but takes next-key locks for `SELECT ... FOR UPDATE`. SQL Server's Repeatable Read is a locking level, not a snapshot. The name is the same; the guarantees are not.

### 1.2 The Level-to-Anomaly Matrix

| Level | Lost update | Read skew | Phantom | Write skew | Cost |
|---|---|---|---|---|---|
| **Read Uncommitted** | Possible | Possible | Possible | Possible | None; rarely implemented as advertised |
| **Read Committed** | Possible | Possible | Possible | Possible | Default in PostgreSQL, Oracle, SQL Server |
| **Repeatable Read** | Prevented (same-row) | Prevented | Possible | **Possible** | Snapshot per transaction; bloat risk |
| **Snapshot Isolation** | Prevented (same-row) | Prevented | Prevented | **Possible** | Same as above; the common default in distributed SQL |
| **Serializable** | Prevented | Prevented | Prevented | **Prevented** | Aborts, predicate tracking, or range locks |

**The row that matters is the last column of Repeatable Read.** The level name promises that reads repeat. It does not promise that the combination of your reads is serializable.

### 1.3 The Arithmetic of the Invariant

For the rota example:

```text
Doctors total                        = 5
Invariant                           = on_call >= 2 at all times
On call before the change            = 3   (Alice, Bob, Carol)
Rows read by each transaction        = 5
Rows written by Alice                = 1   (Alice -> off)
Rows written by Bob                  = 1   (Bob -> off)
Rows written by both                 = 0
On call after both commit            = 1   (Carol)
Invariant margin                     = 3 - 2 = 1 remaining slot
```

The margin is the bug. Each transaction consumes the **same** one slot of slack, because each read the same pre-state. This is why write skew appears exactly when the invariant has slack of one: with slack of two, both writes would still leave two on call and nobody would notice until the next incident.

> **Rule of thumb:** if an invariant is checked as "count ≥ N" or "sum ≤ N", assume write skew until you have proved otherwise. Range invariants with a single unit of slack are the most dangerous shape.

### 1.4 The Three Decisions

| Decision | Default | Reverse when |
|---|---|---|
| **Isolation level** | Read Committed plus conditional writes | The invariant spans rows and cannot be materialized |
| **Conflict materialization** | One version or reservation row per invariant | The write volume on that row exceeds ~1,000/s; shard the counter |
| **Retry policy** | 3 attempts, exponential backoff with jitter, only on serialization errors | Abort rate above 5%; reduce contention or narrow the serializable scope |

### Checkpoint 2 — The Math

<details>
<summary>Why does a slack of one make write skew more likely, not less?</summary>

With slack of one, a single additional writer violates the invariant, so any two concurrent writers that each consume that slack will break it. With more slack, the same interleaving is still wrong in principle but often produces a state that is still valid — which is worse, because the bug stays hidden until traffic grows.

</details>

<details>
<summary>At 5,000 transactions/s, what does a 2% serialization abort rate cost?</summary>

About 100 aborted transactions per second, each of which re-runs its reads and writes. If an average transaction costs 2 ms of database CPU, the retries add roughly 0.2 core-seconds per second — small. The real cost is tail latency: every retry adds a full round trip, so p99 grows by one transaction duration per attempt, and the retry storm risk grows when the cause is contention rather than a random conflict.

</details>

---

## Level 2 — How Each Engine Implements It

### 2.1 MVCC in One Paragraph

Most engines implement snapshot isolation with multi-version concurrency control: an update writes a new row version and marks the old one with the writer's transaction ID; readers follow a snapshot and visibility rules to decide which version they may see. Readers never block writers and writers never block readers, which is why snapshot isolation is fast. The catch is that the engine only detects conflicts at **write** time, on the **same row**, unless it also tracks reads.

### 2.2 Engine Behaviour

| Engine | Default | `REPEATABLE READ` means | Prevents write skew? | Mechanism |
|---|---|---|---|---|
| **PostgreSQL** | Read Committed | Snapshot isolation | No under RR; yes under Serializable | SSI with read-write dependency tracking |
| **MySQL / InnoDB** | Repeatable Read | Snapshot for plain reads, next-key locks for locking reads | No for plain reads; yes if every read is `FOR UPDATE` or the level is Serializable | Gap and next-key locks; no SSI |
| **SQL Server** | Read Committed | A locking level, not a snapshot | No under `SNAPSHOT`; yes under Serializable | Key-range locks |
| **Oracle** | Read Committed | Snapshot isolation (`SERIALIZABLE`) | No | Documented as permitting write skew |
| **CockroachDB** | Serializable | Serializable | Yes | Timestamp ordering; `40001` retries |
| **Spanner** | Serializable (external consistency) | Serializable | Yes | Two-phase locking plus TrueTime commit-wait |

> [!WARNING]
> **Oracle's `SERIALIZABLE` does not prevent write skew.** It is snapshot isolation with first-updater-wins, and Oracle's own documentation says applications must use `SELECT ... FOR UPDATE` or a materialized conflict for invariants that span rows. Assuming the word "serializable" delivers serializability is a production incident with a vendor manual as the postmortem.

### 2.3 PostgreSQL: First-Updater-Wins and SSI

Under `REPEATABLE READ`, PostgreSQL aborts a transaction that tries to update a row changed by a transaction that committed after its snapshot:

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT on_call FROM rota WHERE doctor_id = 'alice';   -- snapshot taken
UPDATE rota SET on_call = false WHERE doctor_id = 'alice';
-- if another transaction updated this row after the snapshot:
-- ERROR: could not serialize access due to concurrent update (SQLSTATE 40001)
```

That protects the **same row**. For different rows, PostgreSQL needs `SERIALIZABLE`, which adds Serializable Snapshot Isolation. SSI tracks read-write antidependencies: "T1 read a value that T2 later overwrote". It aborts when it finds a **dangerous structure** — two consecutive rw-antidependencies, T1 →rw T2 →rw T3, where T3 commits first relative to T1. The middle transaction is the pivot.

```text
T1 reads all rota rows          (predicate read)
T2 writes Alice's row           (rw edge T1 -> T2)
T2 reads all rota rows          (predicate read)
T3 writes Bob's row             (rw edge T2 -> T3)
=> T1 -> T2 -> T3 is dangerous; one transaction aborts with 40001
```

SSI is **pessimistic in memory, optimistic in locking**: it does not block, it records, and it aborts at commit. Its cost is false positives — predicate locks are tracked at page and tuple granularity, controlled by `max_pred_locks_per_transaction`, `max_pred_locks_per_relation`, and `max_pred_locks_per_page`.

### 2.4 MySQL: Gap Locks Are Not a Guarantee

InnoDB's next-key locking locks the gaps between index entries, which prevents phantoms for **locking reads**. That gives you a way to serialize the invariant, but only if every reader uses `SELECT ... FOR UPDATE`:

```sql
BEGIN;
SELECT COUNT(*) FROM rota WHERE on_call = true FOR UPDATE;  -- next-key locks
-- count is 3; proceed
UPDATE rota SET on_call = false WHERE doctor_id = 'alice';
COMMIT;
```

The plain `SELECT COUNT(*)` version takes no locks and reads the snapshot. In a codebase with an ORM, most reads are plain, so the guarantee is partial and inconsistent — which is more dangerous than no guarantee, because the team believes it is covered.

### 2.5 The Four Fixes, Ranked

| Fix | What it does | Cost | When to use |
|---|---|---|---|
| **1. Conditional write** | Re-checks the invariant in the `WHERE` clause, atomically | One statement; no extra read | The invariant is expressible on one row |
| **2. Materialize the conflict** | Every writer updates a shared version or reservation row | Contention on one row | The invariant spans rows and traffic is moderate |
| **3. Serializable** | Engine detects the dependency and aborts | Abort rate, retry loop | Complex predicates, moderate contention, retries safe |
| **4. Partition the invariant** | Shard the counter so each shard has its own slack | Complexity, cross-shard checks | Write volume on the shared row exceeds capacity |

#### Fix 1 — the conditional write

```sql
-- Safe under Read Committed: the predicate is re-evaluated on the current row
UPDATE inventory
SET reserved = reserved + 60
WHERE sku = 'ABC' AND total - reserved >= 60;

-- 0 rows affected means the reservation failed; no retry needed
```

PostgreSQL re-checks the `WHERE` clause against the updated row version when a concurrent update is detected (`EvalPlanQual`). If the first transaction consumed the stock, the second update matches zero rows. This is the cheapest correct fix and the one to reach for first.

#### Fix 2 — materialize the conflict

```sql
CREATE TABLE rota_version (
  team_id     text PRIMARY KEY,
  version     bigint NOT NULL DEFAULT 0
);

BEGIN;
UPDATE rota_version SET version = version + 1
WHERE team_id = 'cardiology' AND version = 42;   -- must touch this row
-- 0 rows means someone else changed the rota; retry from the read
UPDATE rota SET on_call = false WHERE doctor_id = 'alice';
COMMIT;
```

Now both transactions contend on one row. Snapshot isolation detects the conflict, and the loser retries with a fresh read. The cost is that every rota change serializes on one row — acceptable at 40 changes/day, not at 40,000/s.

#### Fix 3 — serializable

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT count(*) FROM rota WHERE on_call = true;
-- application decides
UPDATE rota SET on_call = false WHERE doctor_id = 'alice';
COMMIT;   -- may fail with 40001; retry the whole transaction
```

The whole transaction must be retried, including the read. Side effects must be idempotent or deferred until after commit.

#### Fix 4 — partition

For a counter with a hard write ceiling, split it into N shards and check the sum. The check becomes approximate unless you reserve a share of the budget per shard, and the failure mode changes from "invariant violated" to "one shard exhausted while others have capacity". Use it only when fix 1 and fix 2 have both hit a measured limit.

### Checkpoint 3 — The Design

<details>
<summary>Why is Fix 1 unsafe if the application reads the stock first and then writes an absolute value?</summary>

Because the read and the write are separate statements with separate visibility. The read can return 100, another transaction can consume 60, and the absolute write of 40 still succeeds. The safety in Fix 1 comes from the predicate being evaluated **inside** the update, against the current row version — not from the pre-read.

</details>

<details>
<summary>You set Serializable for every transaction and p99 latency doubles. What are the three candidate causes?</summary>

First, aborts: retries add a full transaction duration to the tail. Second, predicate tracking overhead: SSI's SIREAD locks consume memory and can trigger false-positive aborts under wide range scans. Third, lock contention if the engine implements serializability with range locks rather than SSI. Measure the 40001 rate before changing anything; if it is below 1%, the latency is probably not the isolation level.

</details>

---

## Level 3 — The Deep Dives

### 3.1 Three Shapes of Write Skew

**Shape 1 — the quorum invariant.** "At least N of these M rows must be true." Scheduling, replicas, approvers, on-call. Every writer reads the count and turns its own row off.

**Shape 2 — the budget invariant.** "The sum of these rows must not exceed N." Inventory reservations, seat maps, ad budgets, rate-limit quotas. Every writer inserts its own row after reading the sum.

**Shape 3 — the balance invariant.** "This value must not go below zero." Two withdrawals each read the balance and write an absolute new balance. This is the shape most often misdiagnosed as a lost update; the distinction matters because lost update is fixed by a row lock, and write skew is not.

> **The diagnostic question:** does the transaction read an **aggregate** or a **range**, then write a row that is not in it? If yes, it is write skew and row locks will not save you.

### 3.2 Why the Balance Example Is Subtle

```sql
-- UNSAFE: read, decide in the app, write an absolute value
SELECT balance FROM accounts WHERE id = 1;         -- 1000
-- app checks 1000 - 600 >= 0
UPDATE accounts SET balance = 400 WHERE id = 1;

-- SAFE under Read Committed: the check is in the predicate
UPDATE accounts
SET balance = balance - 600
WHERE id = 1 AND balance >= 600;
```

The second statement is a **conditional write**. Two concurrent withdrawals of 600 from 1,000 result in one update matching and the other matching zero rows, because the predicate is re-evaluated on the current version. The first form loses 200: both read 1,000, both write 400, and 1,200 was withdrawn.

The lesson generalizes: **move the invariant into the `WHERE` clause whenever the engine will evaluate it atomically.** Write skew is often a symptom of an invariant that lives only in application code.

### 3.3 The Cross-Service Version

Two services, one invariant, no shared transaction:

```text
Orders service:  reserve 60 units   -> writes its own DB
Stock service:   decrement 60 units -> writes its own DB
```

No isolation level helps, because the transaction boundary ends before the other service's write. The fixes are different:

| Approach | Mechanism | Failure mode |
|---|---|---|
| **Reservation with expiry** | Stock service atomically reserves; the order confirms or expires | Expired reservations temporarily reduce availability |
| **Single writer** | One service owns stock; the other asks it | The owner becomes a dependency and a bottleneck |
| **Saga with compensation** | Confirm both, compensate on failure | Compensation can fail; needs idempotency |
| **Reserve a share** | Partition stock by region or seller | Cross-partition oversell unless shares are enforced |

The important point for an interview: **write skew is the single-database form of a distributed consistency problem.** Once the invariant crosses a service boundary, you are choosing between reservation, ownership, and compensation — not between isolation levels.

### 3.4 Transaction Lifetime and the Connection Pool

A transaction that makes an HTTP call, waits on a human, or streams a large result holds a connection and a snapshot. Connection demand follows Little's Law:

```text
Concurrent connections = throughput x hold time

Baseline:   1,000 tx/s x 5 ms                  = 5 connections
Slow 1%:    1,000 tx/s x 1% x 2,000 ms         = 20 connections
Total:      5 + 20                             = 25 connections
```

A pool of 25 is enough for the average and the slow path. A pool of 5 is enough only for the average, and the 1% path starves every other request. This is why "the pool is sized for average QPS" is a common outage: the tail is where connections go to die.

| Anti-pattern | What it does | Fix |
|---|---|---|
| External call inside a transaction | Holds locks and a connection for the call duration | Move the call outside; use an outbox |
| Human approval inside a transaction | Holds a snapshot for minutes | Durable workflow, not a database transaction |
| `SELECT *` for one field | Wastes buffer cache and network | Select the columns you use |
| Long-running report on the primary | Bloat, vacuum pressure, replica lag | Replica or analytics store |
| Retry loop inside the transaction | Multiplies lock hold time | Retry the whole transaction outside |

> [!WARNING]
> A retry loop **inside** an open transaction is worse than no retry. The transaction keeps its snapshot and its locks while it retries, so the contention that caused the abort is amplified. Always roll back, then retry the whole unit of work.

### 3.5 The Retry Budget

Serializable turns a correctness problem into a capacity problem. Make the budget explicit.

```text
Attempts             = 4
Backoff              = 10 ms, 40 ms, 160 ms (x4), full jitter
Retry on             = SQLSTATE 40001 (serialization), 40P01 (deadlock)
Never retry on       = constraint violation, application validation, timeout with unknown outcome

Failure probability:
  conflict 1%   -> 0.01^4  = 1e-8      (negligible)
  conflict 5%   -> 0.05^4  = 6.25e-6   (0.0006%)
  conflict 20%  -> 0.20^4  = 1.6e-3    (0.16%, visible in daily volume)
  conflict 50%  -> 0.50^4  = 6.25e-2   (6%, an outage)
```

| Metric | Why | Alert threshold |
|---|---|---|
| Serialization aborts / total transactions | The direct cost of serializability | > 5% sustained |
| Retries per request (p99) | Tail amplification | > 2 |
| Retry exhaustion rate | Correctness-adjacent failures | > 0.1% |
| Transaction duration p99 | Pool sizing input | > 200 ms |
| Idle-in-transaction sessions | Human or HTTP call inside a transaction | Any sustained |

**The unknown-outcome rule.** A timeout is not a serialization failure. Retrying a transaction whose commit may have succeeded is how you double-charge. The retry must be idempotent (idempotency key, unique constraint, or outbox), or it must not happen.

### 3.6 What to Instrument

| Signal | Query | Why |
|---|---|---|
| Abort cause | Application counter by SQLSTATE | `xact_rollback` mixes application rollbacks with serialization aborts |
| Predicate-lock pressure | `pg_locks` where `mode` is `SIReadLock` | SSI false positives show up here |
| Long transactions | `pg_stat_activity` where `state = 'idle in transaction'` | Pool starvation before it pages |
| Deadlocks | `pg_stat_database.deadlocks` | Lock-ordering bugs, separate from write skew |
| Constraint hits | Constraint violation counters | A materialized conflict that fires often is a design smell |

### Checkpoint 4 — The Deep Dive

<details>
<summary>A team says "we use Serializable, so the invariant is safe." What three things do you check?</summary>

First, whether the claim is true for their engine — Oracle's and SQL Server's snapshot modes do not prevent write skew. Second, whether every write path actually runs at that level, including batch jobs, admin tools, and migrations. Third, whether the retry loop is correct: whole-transaction retry, only on serialization errors, idempotent side effects. An isolation level that is bypassed by one script is not a guarantee.

</details>

<details>
<summary>Why is a unique constraint sometimes the best materialization?</summary>

Because it turns the invariant into a write-write conflict the engine already detects. "Only one active reservation per seat" becomes a unique index on `(seat_id) WHERE status = 'active'`. The second writer gets a constraint violation, not a silent success. The cost is that the constraint must express the invariant exactly; a partial invariant gives partial protection.

</details>

<details>
<summary>How does write skew differ from a lost update in an interview answer?</summary>

A lost update is two transactions writing the **same** row, with the second overwriting the first's value. Write skew is two transactions writing **different** rows while their reads jointly break an invariant. The fix for a lost update is a row lock or an atomic increment; the fix for write skew is serializability or a materialized conflict. Naming the difference is the signal.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Write skew on rota** | No doctor answers the page | Invariant monitor on `count(on_call)` | Escalate to the backup rota | Materialize the version row |
| **Oversold inventory** | Order confirmed, then cancelled | Negative stock or oversell report | Refund and compensate | Conditional `UPDATE ... WHERE` |
| **Overdrawn balance** | Negative balance or rejected withdrawal later | Balance invariant alert | Freeze account, reconcile | Predicate in the update |
| **Abort storm** | Elevated latency, 500s under load | 40001 rate and retry p99 | Shed load, widen backoff | Retry budget and contention reduction |
| **Pool starvation** | Timeouts across unrelated endpoints | `idle in transaction` count | Kill long transactions, raise pool | Move external calls out |
| **Stale snapshot decision** | Approval made on data that changed | Audit trail mismatch | Manual review | Version check on approval |

**The pattern:** write skew fails silently at write time and loudly at read time. The monitor must check the invariant directly, not the transactions.

---

## At 10x Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Conflict rate** (first) | Abort rate rises faster than traffic | Narrow serializable scope; materialize; shard the invariant |
| Predicate-lock memory | SSI false positives, memory growth | Raise `max_pred_locks_*`; reduce range scans |
| Materialized row contention | One hot row, lock waits | Partition the counter; batch reservations |
| Retry amplification | p99 grows with load, then collapses | Retry budget, jitter, load shedding |
| Connection pool | Timeouts at constant CPU | Little's Law sizing; move slow work out |
| Cross-service invariant | Oversell despite per-service correctness | Reservation with expiry, or single writer |

**The first bottleneck is the conflict rate.** At 10x traffic, twice as many transactions overlap in time, so the probability that two of them read the same invariant rises roughly quadratically until contention dominates. The abort rate is the leading indicator; watch it before latency.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Assuming Read Committed is serializable | It permits write skew and phantoms | Know the default; use conditional writes |
| Trusting the level name across engines | Oracle's `SERIALIZABLE` is snapshot isolation | Verify semantics for your engine and version |
| Adding a lock but keeping the pre-read | The lock is on a row the other transaction does not touch | Materialize the conflict |
| Retrying inside the transaction | Holds locks and snapshot while retrying | Roll back, then retry the whole unit |
| Retrying a timeout | The first commit may have succeeded | Idempotency key or outbox |
| Checking the invariant in a nightly job | The bad state was served all day | Check at write time; monitor continuously |

### Spot the Mistake

> A candidate fixes an oversell bug by wrapping the reservation in `BEGIN ISOLATION LEVEL REPEATABLE READ`, reading `SUM(reserved)`, checking it in the application, and inserting a new reservation row. What still breaks?

<details>
<summary>Answer</summary>

Nothing changed. The read is an aggregate over rows the transaction does not write, and the insert is a new row, so there is no write-write conflict. PostgreSQL's Repeatable Read permits write skew, MySQL's permits it for plain reads, and Oracle's `SERIALIZABLE` permits it too. The fix is a conditional update on a stock row, a materialized version row, or true serializability with a retry loop.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Default isolation | Read Committed | Serializable everywhere | Invariant spans rows and cannot be materialized |
| Oversell prevention | Conditional `UPDATE ... WHERE` | Application-level check | The invariant spans more rows than one statement can see |
| Rota invariant | Version row per team | Serializable on every rota read | Version row contention exceeds ~100 writes/s |
| Retry policy | 4 attempts, jittered, 40001 only | Unlimited retry | Abort rate above 5% — fix contention first |
| Cross-service stock | Reservation with expiry | Distributed transaction | Reservation expiry causes visible availability loss |

**The one-way door:** the isolation level of a hot path. Changing it later means re-testing every transaction under a new anomaly model, so pick it with the invariant in hand.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | List every invariant the system enforces | Three to five statements with a number |
| 5–15 | Classify each: single row, range, aggregate, cross-service | A table |
| 15–25 | Choose the fix per invariant: conditional, materialized, serializable, reservation | One line each |
| 25–35 | Compute the abort rate and the pool size | Two numbers |
| 35–45 | Write the failure story for the worst invariant | Six sentences |

**Rubric:** 1 — names the anomaly. 2 — picks a level. 3 — materializes the conflict. 4 — sizes the retry budget and the pool. 5 — explains the cross-service version and the reversal condition.

<details>
<summary>Model outline</summary>

Invariants: on-call ≥ 2 per team; stock ≥ 0 per SKU; balance ≥ 0 per account; one active reservation per seat. Single row: balance and seat reservation — conditional write or unique index. Aggregate: stock — conditional update on the stock row, reservation row for multi-item orders. Cross-service: order plus stock — reservation with a 15-minute expiry. Abort budget: 3% at peak, four attempts, jittered, 40001 only. Pool: 25 connections at 1,000 tx/s and 5 ms median. Worst failure: oversell of a limited edition, 300 orders, 120 refunds, a reservation row and an expiry sweeper as the systemic fix.

</details>

---

## Interview Simulator

### Q1. "Two transactions update different rows and both commit. How can that be a bug?"

<details>
<summary>Model answer</summary>

Because the invariant lived in the read, not in the rows. I would draw the interleaving: both read the same three-row state, both conclude there is one slot of slack, both write their own row, both commit. Row-level conflict detection compares writes, and there is no shared write. The fix is to materialize the conflict — a version row both transactions must update — or to run at Serializable and retry.

</details>

**What earns the point:** naming that conflict is about the read-write dependency graph, and giving a concrete fix.

### Q2. "Why not just use Serializable everywhere?"

<details>
<summary>Model answer</summary>

Because it converts correctness into capacity. At 5,000 transactions/s with a 2% conflict rate, that is 100 retries per second, each re-running its reads and writes. At 20% conflict the retry tail becomes visible. I use Serializable where the invariant is complex and the transaction rate is moderate, and conditional writes or materialized conflicts on the hot paths. The decision is per invariant, not per database.

</details>

**What earns the point:** the abort arithmetic, and a per-invariant decision rather than a global slogan.

### Q3. "You are on PostgreSQL. What exactly happens under Repeatable Read when two transactions update the same row?"

<details>
<summary>Model answer</summary>

The first updater wins. The second transaction blocks on the row lock, and when the first commits, the second gets `could not serialize access due to concurrent update` with SQLSTATE 40001. Its snapshot is stale, so PostgreSQL refuses rather than overwrite. The application must roll back and retry the whole transaction. That protects the same row but does nothing for write skew across different rows.

</details>

**What earns the point:** first-updater-wins, the SQLSTATE, and the limit.

### Q4. "How do you prevent oversell across two services?"

<details>
<summary>Model answer</summary>

No isolation level reaches across the boundary, so the mechanism changes. I would give stock a single owner and use an atomic reservation with an expiry: the order service reserves, the stock service decrements atomically, and an expiry sweeper releases abandoned reservations. Confirmation is idempotent. The alternative is a saga with compensation, which I would avoid for a hot limited-stock path because compensation failures are user-visible.

</details>

**What earns the point:** recognizing the boundary ends transaction semantics, and choosing reservation over distributed locking.

### Q5. "What would make you abandon Serializable on this path?"

<details>
<summary>Model answer</summary>

A sustained abort rate above roughly 5%, or predicate-lock memory pressure from wide range scans. Either means the contention is structural, not incidental, and retries are buying less than they cost. I would narrow the serializable scope to the invariant's transactions, materialize the conflict, or partition the invariant. I would not lower the isolation level without a replacement guarantee.

</details>

**What earns the point:** a measured threshold and a replacement, not a retreat.

### Interviewer Interrupt

> **Interviewer:** "Our ORM saves the whole object. Does that change the answer?"

<details>
<summary>Model answer</summary>

Yes, and usually for the worse. An ORM that writes all columns turns a targeted conditional update into a blind overwrite, so it can clobber a concurrent change to a column it did not intend to touch. I would force a version check into the `UPDATE ... WHERE version = ?`, or use a targeted update statement for the invariant-bearing columns. If the ORM cannot express the predicate, the invariant needs a materialized row.

</details>

---

## Flashcards

<details>
<summary>What is write skew in one sentence?</summary>

Two transactions read overlapping data, write disjoint rows, and the combination violates an invariant that neither transaction violated alone.
</details>

<details>
<summary>Which isolation level prevents write skew?</summary>

Serializable only. Snapshot isolation and Repeatable Read prevent lost updates on the same row but not write skew across rows.
</details>

<details>
<summary>What is the default isolation level in PostgreSQL, Oracle, and SQL Server?</summary>

Read Committed. MySQL/InnoDB defaults to Repeatable Read, which is snapshot isolation for plain reads.
</details>

<details>
<summary>What does "first-updater-wins" mean?</summary>

When two transactions update the same row, the second one aborts with a serialization error rather than overwriting the first.
</details>

<details>
<summary>What is the dangerous structure in SSI?</summary>

Two consecutive read-write antidependencies, T1 →rw T2 →rw T3, where T3 commits first. The pivot transaction is aborted.
</details>

<details>
<summary>What SQLSTATE means serialization failure?</summary>

40001. Deadlock is 40P01. Retry both; never retry a constraint violation.
</details>

<details>
<summary>Why is Oracle's SERIALIZABLE not serializable for write skew?</summary>

It is snapshot isolation with first-updater-wins. It detects conflicts on the same row but does not track read-write dependencies across rows.
</details>

<details>
<summary>What is the cheapest fix for an oversell invariant?</summary>

A conditional update: `UPDATE stock SET reserved = reserved + n WHERE total - reserved >= n`. Zero rows affected means the reservation failed.
</details>

<details>
<summary>How do you materialize a conflict?</summary>

Add a row that every writer must update — a version row, reservation row, or counter — so the engine sees a write-write conflict.
</details>

<details>
<summary>How many connections does 1,000 tx/s at 5 ms need?</summary>

Five, by Little's Law. If 1% of transactions hold a connection for 2 seconds, add 20, for 25 total.
</details>

<details>
<summary>Why is a retry loop inside a transaction wrong?</summary>

It holds the snapshot and locks while retrying, amplifying the contention that caused the abort. Roll back, then retry the whole unit of work.
</details>

<details>
<summary>What is the unknown-outcome rule?</summary>

A timeout is not a serialization failure. Retrying a commit that may have succeeded requires an idempotency key, a unique constraint, or an outbox.
</details>

---

## One-Screen Cheat Card

```text
WRITE SKEW
  Two txs, different rows, one invariant, both commit.
  Row locks do not help. Conflict is in the read set.

LADDER
  RC        lost update, read skew, phantom, write skew
  RR / SI   no lost update (same row), no read skew, write skew STILL possible
  SERIAL    none, at the cost of aborts

ENGINES
  PostgreSQL   RR = SI; SERIALIZABLE = SSI; 40001 on abort
  MySQL        RR = snapshot + gap locks; plain reads still allow skew
  SQL Server   SNAPSHOT allows skew; SERIALIZABLE = key-range locks
  Oracle       SERIALIZABLE = SI; does NOT prevent write skew
  CockroachDB  SERIALIZABLE default; 40001 retry
  Spanner      serializable; TrueTime commit-wait

FOUR FIXES
  1 conditional UPDATE ... WHERE invariant
  2 materialize a version/reservation row
  3 SERIALIZABLE + whole-transaction retry
  4 partition the invariant

RETRY
  4 attempts, 10/40/160 ms, full jitter
  40001 and 40P01 only
  5% conflict -> 0.0006% exhaustion

POOL
  connections = throughput x hold time
  1,000 tx/s x 5 ms = 5; plus 1% x 2 s = 20; total 25

INVARIANTS THAT BITE
  count >= N    (rota, replicas, approvers)
  sum <= N      (stock, budget, seats)
  value >= 0    (balance, quota)
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Write skew** | A serialization anomaly where two transactions write disjoint rows and jointly violate an invariant |
| **Snapshot isolation** | Each transaction reads a consistent snapshot; conflicts are detected only on the same row at write time |
| **SSI** | Serializable Snapshot Isolation; PostgreSQL's approach, tracking read-write antidependencies and aborting dangerous structures |
| **SIREAD lock** | SSI's record of what a transaction read, used to detect rw-antidependencies; can cause false positives |
| **Next-key lock** | InnoDB's lock on an index entry and the gap before it, used to prevent phantoms for locking reads |
| **First-updater-wins** | The second writer of a row aborts instead of overwriting |
| **EvalPlanQual** | PostgreSQL's re-evaluation of a `WHERE` clause against the updated row version after a concurrent update |
| **Dangerous structure** | Two consecutive rw-antidependencies; the condition SSI aborts on |
| **Abort rate** | Share of transactions that fail with a serialization error; the capacity cost of serializability |
| **Idempotency key** | A client-supplied identifier that makes a retried write safe |

---

## One-Minute Recall

1. How many rows did each transaction write in the rota example?
2. Which isolation level prevents write skew?
3. What is PostgreSQL's default isolation level?
4. What SQLSTATE is a serialization failure?
5. How many connections does 1,000 tx/s at 5 ms need?
6. What is the abort probability after four attempts at 5% conflict?

<details>
<summary>Answers</summary>

1. One each, and zero shared. 2. Serializable. 3. Read Committed. 4. 40001. 5. Five, plus the slow-path hold time. 6. 0.0006%.

</details>

### Teach-Back Challenge

Explain to a new engineer, without notes, why adding `SELECT ... FOR UPDATE` to the read is not enough when the invariant spans rows.

<details>
<summary>Model answer</summary>

Because the lock must cover the predicate, not just the rows you happened to read. If you lock the three rows that are currently on call and then insert or update a different row, another transaction can read the same three rows, see the same slack, and write its own row — the locks never intersect. MySQL's next-key locks can cover a range if the query and the index support it, but a plain snapshot read covers nothing. You need either a range lock, a serializable engine that tracks predicate reads, or a shared row that both writers must update.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the anomaly
- [ ] 3 — I can pick the isolation level
- [ ] 4 — I can defend the fix and the retry budget
- [ ] 5 — I can handle the cross-service follow-up

---

## Related

- [Optimistic locking](optimistic-locking.md) — version checks and retry loops
- [Pessimistic locking](pessimistic-locking.md) — `SELECT FOR UPDATE`, deadlocks, lock ordering
- [Row-level locking](row-level-locking.md) — gap locks and engine internals
- [Schema and index design](schema-and-index-design.md) — constraints as materialized invariants
- [Consistency models](../distributed-systems/consistency-models.md) — where serializability sits in the spectrum
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — when the invariant crosses a service
- [Distributed locking](../distributed-systems/distributed-locking-and-coordination.md) — leases and fencing tokens
- [Architecture review playbook](../architecture-review-playbook.md) — the questions this page answers

---

*Calibrated to: Principal Engineer data-correctness interviews — name the anomaly, pick the level, materialize the conflict, and size the retry budget.*

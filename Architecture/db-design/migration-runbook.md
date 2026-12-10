# The Migration Runbook

> **Every migration has a moment when the old schema and the new schema are both live. That moment is the migration.**
>
> The DDL is the easy part. The hard part is a backfill that takes days, a replica that falls behind, and a rollback that is not "undo".

**Scale of the worked example:** 2.19B-row table · 900 GB heap · 525 GB indexes · 6M inserts/day<br>
**Target:** Principal / Staff Engineer — schema changes on a live primary with an SLO<br>
**Decision:** the migration sequence, the lock budget, the throttling signal, and the abort criteria<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Schema and index design](schema-and-index-design.md) · [Optimistic locking](optimistic-locking.md) · [Write-ahead log](../distributed-systems/write-ahead-log-and-storage-internals.md) · [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md)

> [!NOTE]
> **How to read the numbers.** The table size, row count, and rates are **stated assumptions** for a commerce orders table, chosen so the arithmetic is checkable. PostgreSQL behaviour is described for versions 12 and later; MySQL and managed services differ in the details, so confirm the lock semantics on your version.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain why a migration is a sequence, not a statement |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-lock-budget) + [Level 2](#level-2--the-six-phases) | Run the six phases and size the backfill |
| **🧠 45 minutes** | The full page + [failed-backfill recovery](#34-failed-backfill-recovery) | Recover a partially applied backfill |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The lock budget
- [ ] The six phases
- [ ] Backfill arithmetic
- [ ] Failed-backfill recovery
- [ ] Rollback matrix
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A schema change on a live table is not one operation. It is a sequence that must keep the old code and the new code working at the same time, on the same data, while traffic continues. The dangerous parts are not the `ALTER` statements; they are the backfill that runs for days, the replica that lags behind it, and the rollback that must not lose the writes that happened during the attempt.

**Solution.** Expand-contract. Add the new shape as nullable and backward-compatible, dual-write both shapes, backfill in resumable batches throttled by **replica lag** rather than a fixed sleep, verify with counts and checksums, switch reads, then remove the old shape in a later deploy. Every phase is independently deployable and independently reversible.

**Hardest part.** A backfill that fails halfway. The table is now partially migrated, the old code still reads the old column, the new code reads both, and "rollback" means either finishing the backfill or compensating the rows already changed. The runbook must state which one, and how to tell.

**One sentence.** *A migration is safe when every intermediate state is a valid state for both versions of the code.*

> [!IMPORTANT]
> The rollback of a data migration is not the inverse of the forward step. Once rows have been rewritten, reverting the DDL leaves the data in the new shape. Design the migration so the old column stays valid until the new one is verified, and rollback is a code change, not a data restore.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Rows to migrate | **2.19B** | At 10K rows/batch, 219,000 batches |
| Backfill time | **~7.6 days** | 2 s per batch plus 1 s throttle, if nothing goes wrong |
| Index footprint | **525 GB** | Every new index is another write on the backfill path |
| Lock budget | **50 ms** | Above this, p99 latency moves; above 2 s, requests time out |
| Replica lag limit | **10 s** | The throttle signal, not a fixed sleep |

---

## The Big Picture

```mermaid
flowchart LR
    E[Expand<br/>add nullable] --> D[Dual-write<br/>old + new]
    D --> B[Backfill<br/>batched, resumable]
    B --> V[Verify<br/>counts + checksums]
    V --> S[Switch reads]
    S --> C[Contract<br/>drop old]
    B -.->|lag > 10 s| B
    V -.->|mismatch| B

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class E client
    class D,B write
    class V,C storage
    class S read
```

**What to notice:** there is no arrow that goes backward to the old shape. Rollback is handled by the fact that the old shape is still valid at every step until contract — which is why contract is a separate deploy, days later.

### Follow One Bad Batch

| Time | What happens | Where |
|---|---|---|
| **T+0** | Backfill batch 118,402 updates 10,000 rows | Worker |
| **T+1.2 s** | A row violates the new `NOT NULL` check | Database |
| **T+1.2 s** | The batch transaction aborts; 9,999 updates roll back | Database |
| **T+1.3 s** | The worker retries the same batch and fails again | Worker |
| **T+10 min** | Retry loop saturates the primary; replica lag hits 40 s | Replica |
| **T+12 min** | The throttle pauses the backfill, but the retries continue | Worker |
| **T+15 min** | On-call stops the worker; the table is partially migrated | On-call |
| **T+20 min** | The runbook says: stop, identify the bad rows, fix, resume from the cursor | Runbook |

**What to notice:** the failure was not the constraint. It was the **retry loop** turning one bad row into a load event. A backfill needs a poison-row strategy before it needs a throttle.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Locking** | Run the `ALTER` during a quiet window | Budget the lock, set `lock_timeout`, use concurrent DDL |
| 2 | **Backfill duration** | One `UPDATE` over the table | Batched, resumable, throttled by replica lag |
| 3 | **Rollback** | Restore from backup | Keep the old shape valid; roll back the code, not the data |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you know that a schema change is a **compatibility problem across deploys**, not a DDL problem. The signal is a sequence with an old-code state, a dual state, and a new-code state — plus the abort criteria.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is "run it during a maintenance window" not a plan?</summary>

Because the table is 900 GB and the backfill takes days, not minutes. A maintenance window only covers the DDL. The backfill runs during traffic, so it needs throttling, resumability, and a rollback path that works while the system is live. A window also does not help if the deployment is continuous.

</details>

<details>
<summary>Why is a single UPDATE over 2.19B rows dangerous beyond its runtime?</summary>

It holds one transaction open for hours, which blocks vacuum, bloats the table, generates a huge WAL stream, and can fill the disk. It also cannot be paused or resumed cleanly. Batching turns one atomic failure into a resumable sequence.

</details>

<details>
<summary>What is the one-sentence test for a safe migration step?</summary>

Can the old code and the new code both run correctly against the database after this step, with no deploy in between? If not, the step is not safe.

</details>

---

## Level 1 — The Lock Budget

### 1.1 Lock Levels That Matter

| Operation | Lock | Blocks | Notes |
|---|---|---|---|
| `ADD COLUMN ... NULL` | `ACCESS EXCLUSIVE` | Everything | Metadata-only in PostgreSQL 11+, but still takes the lock briefly |
| `ADD COLUMN ... DEFAULT` | `ACCESS EXCLUSIVE` | Everything | Metadata-only since PostgreSQL 11; rewrote the table before |
| `SET DEFAULT` / `DROP DEFAULT` | `ACCESS EXCLUSIVE` | Everything | Metadata-only |
| `SET NOT NULL` | `ACCESS EXCLUSIVE` | Everything | Scans the table unless a validated `CHECK` exists |
| `CREATE INDEX` | `SHARE` | Writes | Blocks all writes for the build |
| `CREATE INDEX CONCURRENTLY` | `SHARE UPDATE EXCLUSIVE` | Vacuum, some DDL | Does not block reads or writes; can fail leaving an invalid index |
| `DROP INDEX CONCURRENTLY` | `SHARE UPDATE EXCLUSIVE` | Vacuum | Safer than `DROP INDEX` on a hot table |
| `ALTER TYPE` | `ACCESS EXCLUSIVE` | Everything | Usually rewrites the table |

**The lock budget:** `ALTER TABLE ... SET lock_timeout = '2s'` before every DDL. If the lock cannot be acquired in 2 seconds, the statement fails and the deployment retries later. A failed DDL is cheap; a DDL queued behind a long transaction and blocking every subsequent query is an outage.

> [!WARNING]
> A DDL waiting for a lock joins the lock queue ahead of later queries. One long-running transaction plus one `ALTER TABLE` can block the entire table behind a request that has not even started. Always set `lock_timeout`, and check `pg_stat_activity` for long transactions before the deploy.

### 1.2 The Backfill Arithmetic

```text
Rows to migrate              = 2,190,000,000
Batch size                   = 10,000 rows
Batches                      = 219,000
Time per batch (update)      = 2 s
Throttle sleep per batch     = 1 s
Wall-clock per batch         = 3 s
Total backfill               = 219,000 x 3 s = 657,000 s
                             = 182.5 hours = 7.6 days

At 5,000 rows/s effective    = 2,190,000,000 / 5,000 = 438,000 s = 121.7 hours
```

A week of backfill is normal for a table this size. The design question is not "how do we make it instant" — it is "how do we run it for a week without hurting the SLO".

### 1.3 Throttle on the Right Signal

| Signal | Why it is the wrong throttle | What to use instead |
|---|---|---|
| Fixed sleep | Traffic varies; the same sleep is too slow at night and too fast at peak | Replica lag |
| CPU on the primary | Backfill is I/O and WAL heavy; CPU may look fine while replicas fall behind | Replica lag and WAL generation |
| Rows per second | Ignores the cost per row and the index count | Lag plus batch duration |
| Time of day | A proxy for load, not the load itself | Lag |

```sql
-- The throttle condition, checked between batches
SELECT EXTRACT(EPOCH FROM (now() - pg_last_xact_replay_timestamp())) AS replica_lag_s;
-- if lag > 10 s: sleep 5 s and re-check
```

The backfill should also cap batch duration. If a batch takes longer than the p99 request budget, the batch size is too large or the index set makes each row too expensive.

### 1.4 The One-Way Doors

| Decision | Why it is hard to reverse | Mitigation |
|---|---|---|
| Column type | Rewrites the table, changes every reader | New column plus backfill plus swap |
| Primary key | Every secondary index includes it | Plan before the table is large |
| Partition key | Rows must physically move | Choose with the access pattern |
| `NOT NULL` | A scan and an exclusive lock | Validated `CHECK` first |
| Rename | Breaks old code instantly | Keep both names behind a view |

### Checkpoint 2 — The Arithmetic

<details>
<summary>Why does the backfill take 7.6 days rather than 2.19B divided by the update rate?</summary>

Because the per-batch update time is not the only cost. Each batch also commits, waits for WAL flush, and sleeps to protect the replicas. At 10,000 rows per 3 seconds, the effective rate is 3,333 rows/s, not the 5,000 rows/s the update statement alone could achieve. The throttle is part of the design, not overhead.

</details>

<details>
<summary>At 6M inserts/day, how many rows does the backfill fall behind per hour?</summary>

6M / 24 = 250,000 inserts per hour, or about 69 rows/s. The backfill at 3,333 rows/s is 48× faster than the insert rate, so it catches up even while new rows arrive — provided the new rows are dual-written and the backfill predicate excludes them. If it does not exclude them, it will re-scan rows forever.

</details>

---

## Level 2 — The Six Phases

### 2.1 Phase 0 — Preconditions

- [ ] The new shape is nullable or has a safe default.
- [ ] Old code works without the new column.
- [ ] New code works with the column absent.
- [ ] The backfill predicate is indexed and selective.
- [ ] A cursor or watermark exists to resume from.
- [ ] `lock_timeout` is set for every DDL.
- [ ] Replica lag and WAL generation are on a dashboard.
- [ ] The abort owner and the abort threshold are named.

### 2.2 Phase 1 — Expand

```sql
-- Metadata-only in PostgreSQL 11+; brief ACCESS EXCLUSIVE lock
ALTER TABLE orders
  ADD COLUMN amount_decimal numeric(12,2);
```

The column is nullable. Every existing row is `NULL`, which is a valid state for both old and new code. The new code must treat `NULL` as "not yet migrated" and fall back to the old column.

### 2.3 Phase 2 — Dual-Write

```sql
-- New writes populate both shapes
INSERT INTO orders (..., amount, amount_decimal)
VALUES (..., $1, $1);

UPDATE orders SET amount = $1, amount_decimal = $1 WHERE id = $2;
```

Dual-write is a deployment, not a trigger. A trigger is invisible to the application, runs inside the transaction, and adds write amplification — useful as a belt-and-braces guard, dangerous as the only mechanism because it hides the cost.

### 2.4 Phase 3 — Backfill

```sql
-- Resumable: only rows not yet migrated
WITH batch AS (
  SELECT id FROM orders
  WHERE amount_decimal IS NULL
  ORDER BY id
  LIMIT 10000
  FOR UPDATE SKIP LOCKED
)
UPDATE orders o
SET amount_decimal = o.amount
FROM batch
WHERE o.id = batch.id
RETURNING o.id;
```

| Property | Why it matters |
|---|---|
| `amount_decimal IS NULL` predicate | The batch is idempotent; a retry does no work |
| `ORDER BY id` | A stable cursor for progress and resumption |
| `FOR UPDATE SKIP LOCKED` | Does not wait on rows locked by live transactions |
| Batch size 10,000 | Bounded lock and WAL per transaction |
| Commit per batch | Releases locks and lets vacuum proceed |

### 2.5 Phase 4 — Verify

| Check | Method | Pass condition |
|---|---|---|
| Coverage | `COUNT(*) WHERE amount_decimal IS NULL` | 0, or only rows created after the cutoff |
| Equality | Sampled join on old and new | 100% of the sample |
| Sum | `SUM(amount)` vs `SUM(amount_decimal)` per day | Equal within numeric tolerance |
| New writes | Count of dual-written rows since deploy | Matches insert rate |
| Replica | Lag after the final batch | Back under 2 s |

Checksums are cheap and catch truncation, encoding, and rounding bugs that a count cannot.

### 2.6 Phase 5 — Switch Reads

```sql
-- Behind a feature flag, per cohort
SELECT COALESCE(amount_decimal, amount) AS amount FROM orders WHERE ...;
```

The `COALESCE` lets the new code read the new column when present and fall back when not. Switch by cohort, watch error rates and the null count, then switch the default.

### 2.7 Phase 6 — Contract

```sql
-- A later deploy, after the old code is gone
ALTER TABLE orders DROP COLUMN amount;
```

Contract is a separate change with its own verification. Dropping the old column while any instance still reads it is a rollback that cannot happen.

### Checkpoint 3 — The Design

<details>
<summary>Why is `FOR UPDATE SKIP LOCKED` used in the backfill?</summary>

Because live transactions may be updating the same rows. Without it, the batch waits on those locks and can deadlock with the application. With it, the batch skips locked rows and picks them up on a later pass, which keeps the backfill moving without blocking traffic.

</details>

<details>
<summary>Why is `COALESCE(amount_decimal, amount)` better than switching reads at once?</summary>

Because it makes the read path correct during the transition, including for rows the backfill has not reached. A hard switch assumes the backfill is complete, and any missed row becomes a null in production. The fallback turns an incomplete migration into a slower read instead of a wrong one.

</details>

---

## Level 3 — The Deep Dives

### 3.1 Concurrent Index Builds

```sql
CREATE INDEX CONCURRENTLY idx_orders_customer_created
  ON orders (customer_id, created_at DESC);
```

`CONCURRENTLY` does not block reads or writes, but it has three sharp edges:

1. It cannot run inside a transaction block.
2. It does two passes over the table and waits for transactions that started before it.
3. If it fails, it leaves an **invalid** index that still consumes writes and disk. It must be dropped with `DROP INDEX CONCURRENTLY` before retrying.

```sql
-- Detect an invalid index
SELECT indexrelid::regclass
FROM pg_index
WHERE NOT indisvalid;
```

### 3.2 Adding NOT NULL Without a Long Lock

```sql
-- 1. Add a check constraint without scanning (brief lock)
ALTER TABLE orders
  ADD CONSTRAINT orders_amount_decimal_not_null
  CHECK (amount_decimal IS NOT NULL) NOT VALID;

-- 2. Validate without blocking writes (ShareUpdateExclusive)
ALTER TABLE orders VALIDATE CONSTRAINT orders_amount_decimal_not_null;

-- 3. Set NOT NULL, which can use the validated check instead of a scan
ALTER TABLE orders ALTER COLUMN amount_decimal SET NOT NULL;
```

On PostgreSQL 12 and later, the planner uses the validated `CHECK` to skip the full-table scan in step 3. The lock is still `ACCESS EXCLUSIVE` but held briefly. On older versions, step 3 scans the table and should be scheduled accordingly.

### 3.3 The Replica Lag Feedback Loop

```text
Backfill batch commits
  -> WAL stream to replicas
  -> replica applies
  -> lag metric rises

If lag > 10 s:
  -> sleep, do not start the next batch
  -> if lag keeps rising, halve the batch size

If lag > 60 s:
  -> stop the worker
  -> page the on-call
```

A fixed sleep cannot know that a replica is struggling. The lag signal can. The same loop should watch WAL generation: a sudden increase usually means an index or trigger is amplifying the backfill.

### 3.4 Failed-Backfill Recovery

The scenario: the worker stopped at batch 118,402. The table is partially migrated. The new code reads `COALESCE(amount_decimal, amount)`. The old code reads `amount`. What now?

**Step 1 — Classify the failure.**

| Symptom | Likely cause | Action |
|---|---|---|
| Constraint violation on one row | Bad data, not a migration bug | Fix the row, resume |
| Deadlocks with application traffic | Batch too large or wrong order | Halve the batch, resume |
| Replica lag climbing | Backfill too aggressive | Stop, wait for lag, halve |
| WAL or disk growth | Index or trigger amplification | Stop, inspect, remove the trigger |
| Duplicate key on the new column | The backfill predicate is not idempotent | Fix the predicate, re-run |

**Step 2 — Decide: finish or revert.**

```text
Can the bad rows be fixed without a schema change?
  yes -> fix, resume from the cursor
  no  -> revert the code to the old read path, leave the column in place,
         and schedule a new attempt with a corrected design
```

The key insight: **you rarely revert the data**. The expanded column is harmless when it is partially populated, because the old code ignores it and the new code falls back. Stopping the backfill is itself a valid end state. Reverting the DDL is only necessary when the column itself is wrong.

**Step 3 — Resume safely.**

```sql
-- Confirm the cursor and the remaining work
SELECT COUNT(*) FROM orders WHERE amount_decimal IS NULL;
SELECT MIN(id), MAX(id) FROM orders WHERE amount_decimal IS NULL;
```

Resume with a smaller batch and a stricter throttle. Log the batch ID and the row range for every attempt, so a second failure is diagnosable.

**Step 4 — Write the postmortem question that matters.**

> Why did one bad row become a retry loop that saturated the primary?

The answer is usually missing poison-row handling. A backfill should quarantine a failing batch and continue with the next one, then report the quarantined rows. A worker that stops on the first error and retries forever is a load generator with a migration attached.

### 3.5 The Rollback Matrix

| Phase reached | Rollback action | Data loss | Time to recover |
|---|---|---|---|
| Expand only | Drop the column | None | Minutes |
| Dual-write | Revert code; column stays | None | One deploy |
| Backfill partial | Revert code; column stays | None | One deploy |
| Reads switched | Revert the flag | None | Seconds |
| Contract done | Restore from backup or re-expand | Writes after the drop | Hours |

The matrix is the argument for delaying contract by days. Every phase before it is reversible in one deploy; the last one is not.

### 3.6 MySQL and Managed Services

| Engine | Mechanism | Lock behaviour |
|---|---|---|
| **MySQL 8** | `ALGORITHM=INPLACE, LOCK=NONE` | Online for many operations; not all |
| **MySQL (external)** | `pt-online-schema-change`, `gh-ost` | Copy table, swap with triggers or binlog |
| **PostgreSQL** | `CONCURRENTLY`, `NOT VALID` checks | Online for index and constraint builds |
| **Aurora** | Native online DDL for some operations | Depends on the operation and version |
| **Spanner** | Schema changes are online | Different lock model; no `CONCURRENTLY` |

The phases are the same. The mechanism changes with the engine.

### Checkpoint 4 — The Deep Dive

<details>
<summary>A backfill fails at 60% and the team wants to restore from last night's backup. What do you ask?</summary>

What writes happened after the backup, and can they be replayed? Restoring loses every write since the snapshot and takes hours for a 900 GB database. A partially populated nullable column is a valid state; reverting the code is a one-deploy rollback with no data loss. Restore is the last resort for corruption, not for an interrupted backfill.

</details>

<details>
<summary>Why quarantine a bad batch instead of stopping the worker?</summary>

Because stopping converts one bad row into a full backfill halt, and a retry loop converts it into a load event. Quarantining records the batch, continues with the next range, and leaves a bounded list to fix. The migration finishes; the bad rows get a separate, small repair.

</details>

<details>
<summary>What makes a backfill resumable?</summary>

An idempotent predicate that identifies unfinished rows, a deterministic order, and a recorded cursor. `WHERE new_column IS NULL ORDER BY id LIMIT n` satisfies all three: a retry does no work on completed rows, the order is stable, and the last processed `id` is the cursor.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Lock queue stall** | All queries on the table time out | Lock wait spike | Cancel the DDL, kill the long transaction | `lock_timeout` |
| **Replica lag** | Stale reads, read timeouts | Lag metric | Pause the backfill | Lag-based throttle |
| **Disk full from WAL** | Writes fail | Disk and WAL metrics | Stop the backfill, archive WAL | Batch size and WAL budget |
| **Invalid index** | Slower writes, wasted disk | `indisvalid = false` | `DROP INDEX CONCURRENTLY`, retry | Check after every build |
| **Partial migration** | Some rows null in the new column | Null count | Resume or revert code | Idempotent predicate |
| **Retry storm** | Latency spike, saturation | Batch failure rate | Stop the worker | Poison-row quarantine |
| **Contract too early** | Errors from old instances | Error rate by version | Re-add the column | Contract in a later deploy |

**The pattern:** migrations fail as load events, not as data corruption. The user sees latency and timeouts while the data is still correct.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Backfill throughput** (first) | A week becomes ten weeks | Partition-aware backfill; parallel workers per partition |
| Replica lag | Throttle dominates | Dedicated replica for backfill reads; smaller batches |
| WAL volume | Disk and network saturation | Fewer indexes during the backfill; add them after |
| Lock contention | DDL waits behind long transactions | `lock_timeout`; deploy in a quiet window for DDL only |
| Verification cost | Checksums take hours | Sample-based verification; per-partition sums |
| Rollback window | Contract is irreversible | Delay contract; keep the old shape for a release |

**The first bottleneck is backfill throughput.** At 22B rows, one worker cannot finish in a reasonable window. Partition the table, run one worker per partition with independent throttles, and verify per partition.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| One `UPDATE` for the whole table | Long transaction, bloat, no resume | Batched, resumable backfill |
| Fixed sleep instead of lag | Too slow or too fast | Throttle on replica lag |
| `ALTER TABLE` without `lock_timeout` | Queues behind a long transaction and blocks the table | Set the budget |
| Dropping the old column in the same deploy | Old instances still read it | Contract in a later release |
| Assuming rollback means undo | Data already rewritten | Keep both shapes valid |
| No poison-row handling | One bad row stops everything | Quarantine and continue |
| Verifying by row count only | Misses truncation and rounding | Checksums and sampled joins |

### Spot the Mistake

> A candidate proposes: add the new column with `NOT NULL DEFAULT 0`, backfill with one `UPDATE`, switch reads, drop the old column — all in one deploy. What breaks?

<details>
<summary>Answer</summary>

Five things. The `NOT NULL DEFAULT` is metadata-only on modern PostgreSQL but still takes an exclusive lock, and on older versions it rewrites the table. One `UPDATE` over 2.19B rows runs for hours, bloats the table, and cannot resume. Switching reads in the same deploy means some instances read the new column before the backfill finishes. Dropping the old column removes the fallback. And there is no dual-write window, so writes during the backfill can diverge. The fix is six phases across at least two deploys.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Pattern | Expand-contract | Big-bang migration | A downtime window is acceptable and the table is small |
| Backfill | Batched, resumable, lag-throttled | Single update | Table under 1M rows |
| Throttle | Replica lag | Fixed sleep | No replicas and a dedicated maintenance window |
| New column type | Nullable plus backfill | `NOT NULL DEFAULT` | The table is small enough to rewrite |
| Contract timing | Later release, after verification | Same deploy | Never in one deploy |
| Failure handling | Quarantine and continue | Stop on first error | The migration is short enough to restart cleanly |

**The one-way door:** the contract step. Everything before it is reversible in one deploy; dropping the old column is a restore.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | State the change and the compatibility requirement | Two sentences |
| 5–15 | Write the six phases with the code state at each | A table |
| 15–25 | Compute the backfill time and the lock budget | Two numbers |
| 25–35 | Write the failed-backfill decision tree | Three branches |
| 35–45 | Write the rollback matrix | Five rows |

**Rubric:** 1 — knows expand-contract. 2 — writes the phases. 3 — sizes the backfill and the lock. 4 — handles a failed backfill without a restore. 5 — prices the contract step and the rollback window.

<details>
<summary>Model outline</summary>

Change `amount` from a float to a decimal string. Expand: add `amount_decimal numeric(12,2) NULL`. Dual-write both. Backfill in 10K batches with `FOR UPDATE SKIP LOCKED`, resume on `IS NULL`, throttle on replica lag above 10 s. Verify with counts, per-day sums, and a 1% sampled join. Switch reads with `COALESCE`. Contract after two weeks. Failure: a bad row violates the check; quarantine the batch, fix the row, resume from the cursor. Rollback before contract is a code revert; after contract it is a backup restore.

</details>

---

## Interview Simulator

### Q1. "How do you add a NOT NULL column to a 2B-row table without downtime?"

<details>
<summary>Model answer</summary>

I do not add it as `NOT NULL` directly. I add it nullable, dual-write, backfill in batches, verify, then add a `CHECK ... NOT VALID`, validate it, and `SET NOT NULL` using the validated check so the final step does not scan. Every DDL has a `lock_timeout`, and the backfill is throttled by replica lag. The old column stays until the new one is verified and the old code is gone.

</details>

**What earns the point:** the nullable-first sequence and the validated check.

### Q2. "The backfill will take a week. What do you do about the replicas?"

<details>
<summary>Model answer</summary>

Throttle on replica lag, not a fixed sleep. Between batches I check `pg_last_xact_replay_timestamp()`; above 10 seconds I pause, and above 60 I stop and page. I cap the batch duration and the batch size, and I watch WAL generation because a new index or trigger can amplify each row. If a week is too long, I partition the backfill and run one worker per partition with independent throttles.

</details>

**What earns the point:** the lag signal and the WAL amplification check.

### Q3. "The backfill failed at 60%. Walk me through recovery."

<details>
<summary>Model answer</summary>

First classify: bad row, deadlock, lag, disk, or duplicate key. Then decide whether the bad data can be fixed without a schema change. If yes, fix the rows and resume from the cursor with a smaller batch; the predicate is idempotent, so completed rows are skipped. If no, revert the code to the old read path and leave the expanded column in place — a partially populated nullable column is valid, and reverting the data is unnecessary. I would not restore from backup; that loses writes and takes hours.

</details>

**What earns the point:** classify, resume, and the insight that partial state is valid.

### Q4. "Why not drop the old column in the same deploy?"

<details>
<summary>Model answer</summary>

Because deploys are not atomic across instances. During a rolling deploy, old instances still read the old column while new instances write the new one. Dropping it removes the fallback and breaks the old instances. Contract is a separate release after the old code is fully gone, and after verification shows the new column is complete.

</details>

**What earns the point:** rolling-deploy compatibility, not just "be careful".

### Q5. "What would make you choose a maintenance window instead?"

<details>
<summary>Model answer</summary>

A small table where the whole migration fits in a short window, a product with a real off-peak period, and no continuous deployment. The window removes the need for dual-write and a resumable backfill. I would still set `lock_timeout` and have a rollback, because a window does not protect against a lock queue or a failed DDL.

</details>

**What earns the point:** the conditions and the retained safety measures.

### Interviewer Interrupt

> **Interviewer:** "The migration is behind schedule and the team wants to skip verification."

<details>
<summary>Model answer</summary>

Verification is the only step that tells us the fallback can be removed. Skipping it moves the risk from a bounded check to the contract deploy, where a mismatch becomes production nulls with no old column to fall back to. If the schedule is the problem, I would reduce the scope — migrate one partition or one tenant, verify that, and sequence the rest — rather than remove the check. I would also ask what "behind" means: the backfill duration is a capacity decision, not a deadline.

</details>

---

## Flashcards

<details>
<summary>What is expand-contract?</summary>

Add the new shape alongside the old, migrate and verify, switch reads, then remove the old shape in a later deploy. Every intermediate state works for both code versions.
</details>

<details>
<summary>Why add the column as nullable first?</summary>

Because `NOT NULL` requires a scan or a validated check, and a nullable column is a valid state for old and new code. It lets the backfill run incrementally.
</details>

<details>
<summary>What lock does CREATE INDEX take, and what does CONCURRENTLY change?</summary>

Plain `CREATE INDEX` takes a `SHARE` lock and blocks writes. `CONCURRENTLY` takes `SHARE UPDATE EXCLUSIVE`, does not block reads or writes, and can leave an invalid index on failure.
</details>

<details>
<summary>How do you add NOT NULL without a long lock?</summary>

Add `CHECK (col IS NOT NULL) NOT VALID`, `VALIDATE CONSTRAINT`, then `SET NOT NULL`. PostgreSQL 12+ uses the validated check to skip the scan.
</details>

<details>
<summary>What is the right throttle signal for a backfill?</summary>

Replica lag, plus WAL generation and batch duration. A fixed sleep cannot adapt to traffic.
</details>

<details>
<summary>Why is `FOR UPDATE SKIP LOCKED` used in a backfill?</summary>

To avoid waiting on rows locked by live transactions and to avoid deadlocks. Locked rows are picked up on a later pass.
</details>

<details>
<summary>Why does a failed backfill not require a restore?</summary>

Because a partially populated nullable column is a valid state. The old code ignores it and the new code falls back. Reverting the code is a one-deploy rollback with no data loss.
</details>

<details>
<summary>What is a poison-row strategy?</summary>

Quarantine the failing batch, continue with the next range, and report the quarantined rows for a small repair. It prevents one bad row from stopping the migration or causing a retry loop.
</details>

<details>
<summary>When is a migration rollback no longer free?</summary>

After the contract step, when the old column is dropped. Before that, rollback is a code change; after, it is a restore.
</details>

<details>
<summary>Why set lock_timeout before DDL?</summary>

A DDL waiting for a lock joins the queue ahead of later queries and can block the whole table. A 2-second timeout fails the DDL cheaply instead.
</details>

<details>
<summary>How do you verify a backfill beyond row counts?</summary>

Per-day sums, checksums, and a sampled join between old and new columns. Counts miss truncation and rounding.
</details>

<details>
<summary>What is the first bottleneck at 10× table size?</summary>

Backfill throughput. Partition the table and run independent throttled workers per partition.
</details>

---

## One-Screen Cheat Card

```text
SIX PHASES
  0 preconditions
  1 expand    add nullable
  2 dual-write
  3 backfill  batched, resumable, lag-throttled
  4 verify    counts + sums + sample
  5 switch    COALESCE fallback
  6 contract  later deploy

LOCKS
  ADD COLUMN NULL      metadata-only (PG 11+)
  CREATE INDEX         SHARE, blocks writes
  CONCURRENTLY         no write block, can leave invalid
  SET NOT NULL         scan unless validated CHECK
  every DDL            lock_timeout 2s

BACKFILL
  2.19B rows / 10K = 219K batches
  2 s update + 1 s sleep = 3 s
  total 657K s = 7.6 days
  throttle on replica lag > 10 s

RESUMABLE
  WHERE new_col IS NULL ORDER BY id LIMIT 10000
  FOR UPDATE SKIP LOCKED

FAILED BACKFILL
  classify -> fix rows -> resume cursor
  or revert code, leave column
  never restore for a partial backfill

ROLLBACK
  before contract = code revert
  after contract  = backup restore
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Expand-contract** | Add the new shape, migrate, switch, remove the old shape |
| **Dual-write** | Writing both the old and new shapes during the transition |
| **Backfill** | Populating the new shape for existing rows |
| **Watermark / cursor** | The position the backfill resumes from |
| **Poison row** | A row that causes every batch containing it to fail |
| **Lock queue** | The ordered list of sessions waiting for a lock; a DDL can block later queries |
| **Invalid index** | A failed `CREATE INDEX CONCURRENTLY` remnant that still consumes writes |
| **Contract** | The final phase that removes the old shape |
| **Online DDL** | A schema change that does not block reads or writes |

---

## One-Minute Recall

1. How many phases does the migration have?
2. How long is the backfill at 10K rows per batch?
3. What is the throttle signal?
4. What lock does `CREATE INDEX` take?
5. Why does a failed backfill not need a restore?
6. When does rollback stop being free?

<details>
<summary>Answers</summary>

1. Six, from expand to contract. 2. About 7.6 days. 3. Replica lag, plus WAL and batch duration. 4. `SHARE`, which blocks writes. 5. A partially populated nullable column is a valid state. 6. After the contract step, when the old column is dropped.

</details>

### Teach-Back Challenge

Explain to a product manager, without notes, why a schema change takes a week and cannot be done in a maintenance window.

<details>
<summary>Model answer</summary>

The database has 2.19 billion rows, and changing how one field is stored means copying every row into the new format. Copying at a rate that does not slow down the site takes about a week, because each batch has to be small enough that the replicas can keep up. A maintenance window only covers the moment we change the structure; it cannot cover copying two billion rows without taking the site down for days. So we do it in the background: add the new field, write both, copy in batches, check, switch, and only later remove the old field. At every point the site works, and if something goes wrong we can switch back with a deploy instead of a restore.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain expand-contract
- [ ] 3 — I can write the phases and the backfill
- [ ] 4 — I can defend the lock budget and the throttle
- [ ] 5 — I can recover a failed backfill

---

## Related

- [Schema and index design](schema-and-index-design.md) — the physical cost of the change
- [Optimistic locking](optimistic-locking.md) — concurrent writes during the backfill
- [Row-level locking](row-level-locking.md) — what the batch locks
- [Write-ahead log](../distributed-systems/write-ahead-log-and-storage-internals.md) — why a batch costs WAL
- [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md) — the deployment side
- [Contract testing](../microservices/contract-testing.md) — the same expand-contract idea for APIs
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks for the rollback

---

*Calibrated to: Principal Engineer data-migration interviews — six phases, a lock budget, a lag-throttled backfill, and a recovery that does not begin with "restore".*

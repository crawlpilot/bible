# SQL — Transactions, Isolation, and Locking

---

## ACID, Precisely

| Property | Guarantee | Mechanism |
|---|---|---|
| **Atomicity** | All statements commit or none do | WAL + transaction log |
| **Consistency** | Constraints hold before and after | Constraints, triggers, application logic |
| **Isolation** | Concurrent transactions do not corrupt each other | MVCC + locks |
| **Durability** | Committed data survives a crash | WAL fsync, replication |

**Consistency is partly your job.** The database enforces declared constraints; it cannot enforce invariants you never declared. A transfer that debits one row and credits another needs both statements in one transaction and a constraint or trigger that checks the sum.

---

## Isolation Levels

```sql
BEGIN;
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
-- or: REPEATABLE READ, SERIALIZABLE
COMMIT;
```

| Level | Dirty read | Non-repeatable read | Phantom read | Write skew | PostgreSQL behavior |
|---|---|---|---|---|---|
| Read Uncommitted | Allowed | Allowed | Allowed | Allowed | Treated as Read Committed |
| Read Committed | No | Allowed | Allowed | Allowed | **Default** |
| Repeatable Read | No | No | No* | Allowed | Snapshot isolation; no phantom reads |
| Serializable | No | No | No | No | SSI; may abort with 40001 |

\* PostgreSQL's Repeatable Read is stronger than the SQL standard: it prevents phantom reads via a snapshot. It does **not** prevent write skew.

### Anomalies

| Anomaly | Example | Prevented by |
|---|---|---|
| **Dirty read** | Read uncommitted data | Read Committed+ |
| **Non-repeatable read** | Same row changes between reads | Repeatable Read+ |
| **Phantom read** | New rows appear in a range | Repeatable Read (PG) / Serializable |
| **Lost update** | Two transactions overwrite each other | `SELECT FOR UPDATE`, atomic update, or Serializable |
| **Write skew** | Two transactions read the same set, write disjoint rows, break an invariant | Serializable (SSI) or explicit locking |

### Write skew example

```sql
-- Constraint: at least one doctor must remain on call.
-- T1 and T2 each see two doctors on call, each takes one off call.
-- Both commit under Repeatable Read; the invariant is broken.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM doctors WHERE on_call = true; -- both see 2
UPDATE doctors SET on_call = false WHERE id = 1;
COMMIT;
```

Serializable detects the dangerous structure and aborts one transaction with `SQLSTATE 40001` (`serialization_failure`). The application must retry.

---

## MVCC in One Page

```text
Row version: xmin (creating txn), xmax (deleting txn), ctid (physical location)

UPDATE = mark old version deleted + insert new version
DELETE = mark version deleted
SELECT = follow a snapshot; see versions visible at snapshot time
```

| Consequence | Meaning |
|---|---|
| Readers do not block writers | Reads use a snapshot, not locks |
| Writers do not block readers | Old versions remain until vacuum |
| `UPDATE` creates dead tuples | Bloat grows without vacuum |
| Long transactions delay vacuum | Old snapshots keep dead tuples alive |
| `VACUUM` reclaims space | Does not return it to the OS (usually) |

**Transaction ID wraparound** is a real operational failure. Monitor `age(datfrozenxid)` and keep autovacuum healthy. A database that reaches 2 billion transactions without freezing stops accepting writes.

---

## Row Locks

```sql
-- Exclusive row lock; blocks other writers and FOR UPDATE/SHARE
SELECT * FROM orders WHERE order_id = 42 FOR UPDATE;

-- Lock the row but allow foreign-key references (weaker than FOR UPDATE)
SELECT * FROM orders WHERE order_id = 42 FOR NO KEY UPDATE;

-- Shared lock; blocks writers, allows other FOR SHARE
SELECT * FROM orders WHERE order_id = 42 FOR SHARE;

-- Shared lock compatible with FOR NO KEY UPDATE (FK checks)
SELECT * FROM orders WHERE order_id = 42 FOR KEY SHARE;

-- Do not wait; fail immediately if locked
SELECT * FROM orders WHERE order_id = 42 FOR UPDATE NOWAIT;

-- Skip locked rows (queue pattern)
SELECT * FROM jobs
WHERE status = 'pending'
ORDER BY created_at
LIMIT 10
FOR UPDATE SKIP LOCKED;
```

| Clause | Blocks | Compatible with |
|---|---|---|
| `FOR UPDATE` | All row locks | Nothing |
| `FOR NO KEY UPDATE` | `FOR UPDATE`, `FOR NO KEY UPDATE` | `FOR KEY SHARE` |
| `FOR SHARE` | `FOR UPDATE`, `FOR NO KEY UPDATE` | `FOR SHARE`, `FOR KEY SHARE` |
| `FOR KEY SHARE` | `FOR UPDATE` | `FOR NO KEY UPDATE`, `FOR SHARE`, `FOR KEY SHARE` |

**`FOR UPDATE` on a join locks rows from all tables in the join.** Use `OF table_name` to restrict:

```sql
SELECT o.*, u.email
FROM orders o JOIN users u ON u.user_id = o.user_id
WHERE o.order_id = 42
FOR UPDATE OF o;
```

---

## Table Locks

| Lock | Acquired by | Conflicts with |
|---|---|---|
| `ACCESS SHARE` | `SELECT` | `ACCESS EXCLUSIVE` |
| `ROW SHARE` | `SELECT FOR UPDATE/SHARE` | `EXCLUSIVE`, `ACCESS EXCLUSIVE` |
| `ROW EXCLUSIVE` | `INSERT`, `UPDATE`, `DELETE` | `SHARE`, `SHARE ROW EXCLUSIVE`, `EXCLUSIVE`, `ACCESS EXCLUSIVE` |
| `SHARE UPDATE EXCLUSIVE` | `VACUUM`, `CREATE INDEX CONCURRENTLY` | Same + `SHARE`, `EXCLUSIVE`, `ACCESS EXCLUSIVE` |
| `SHARE` | `CREATE INDEX` (non-concurrent) | `ROW EXCLUSIVE`, `SHARE UPDATE EXCLUSIVE`, ... |
| `SHARE ROW EXCLUSIVE` | `CREATE TRIGGER` | Most writes |
| `EXCLUSIVE` | `REFRESH MATERIALIZED VIEW CONCURRENTLY` (brief) | Most |
| `ACCESS EXCLUSIVE` | `ALTER TABLE`, `DROP TABLE`, `TRUNCATE` | Everything |

**`ALTER TABLE` takes `ACCESS EXCLUSIVE`.** On a busy table, it queues behind existing queries and blocks every new query behind it. Use `lock_timeout` and retry, or online schema-change tools.

```sql
SET lock_timeout = '2s';
ALTER TABLE orders ADD COLUMN channel TEXT;
```

---

## Deadlocks

```text
T1: UPDATE accounts SET ... WHERE id = 1;  -- locks row 1
T2: UPDATE accounts SET ... WHERE id = 2;  -- locks row 2
T1: UPDATE accounts SET ... WHERE id = 2;  -- waits for T2
T2: UPDATE accounts SET ... WHERE id = 1;  -- waits for T1  → deadlock
```

PostgreSQL detects the cycle after `deadlock_timeout` (default 1s) and aborts one transaction with `SQLSTATE 40P01` (`deadlock_detected`).

**Prevention:**

1. **Lock rows in a consistent order** (e.g., ascending `account_id`).
2. **Keep transactions short**; do not hold locks across network calls.
3. **Use one statement** for multi-row updates where possible.
4. **Retry on deadlock** with exponential backoff and jitter.
5. **Avoid `FOR UPDATE`** when an atomic `UPDATE ... WHERE` suffices.

```sql
-- Atomic decrement: no read-modify-write race
UPDATE inventory
SET available = available - 1
WHERE sku = 'ABC' AND available >= 1
RETURNING available;
```

If this returns zero rows, the item is out of stock. No explicit lock needed.

---

## Queue Pattern with SKIP LOCKED

```sql
-- Worker: claim up to 10 jobs atomically
WITH claimed AS (
    SELECT job_id
    FROM jobs
    WHERE status = 'pending'
      AND run_at <= now()
    ORDER BY priority DESC, created_at
    LIMIT 10
    FOR UPDATE SKIP LOCKED
)
UPDATE jobs j
SET status = 'running',
    worker_id = $1,
    started_at = now()
FROM claimed c
WHERE j.job_id = c.job_id
RETURNING j.job_id, j.payload;
```

| Property | Why it works |
|---|---|
| `FOR UPDATE` | Locks selected rows |
| `SKIP LOCKED` | Other workers skip locked rows instead of waiting |
| `UPDATE ... FROM` | Claims and updates in one statement |
| `status` + `run_at` | Visibility timeout / delayed jobs |
| Index on `(status, run_at, priority)` | Keeps claim query fast |

**Add a visibility timeout.** A crashed worker leaves rows in `running`. A reaper moves rows older than `started_at + timeout` back to `pending`. Track attempts and move poisoned jobs to a dead-letter state.

---

## Advisory Locks

Advisory locks are application-defined locks with no relation to table rows. Useful for singleton jobs, migrations, and per-tenant serialization.

```sql
-- Session-level: held until unlock or session end
SELECT pg_advisory_lock(12345);
SELECT pg_advisory_unlock(12345);

-- Transaction-level: released at commit/rollback
SELECT pg_advisory_xact_lock(12345);

-- Non-blocking
SELECT pg_try_advisory_lock(12345);        -- true/false
SELECT pg_try_advisory_xact_lock(12345);   -- true/false

-- Two-key form (namespace, id)
SELECT pg_advisory_lock(hashtext('billing'), 42);
```

**Always use the try variant for request-path work.** A blocking advisory lock can pin a connection indefinitely.

**Advisory locks are per database and per session.** They are not cluster-wide across databases, and they do not survive connection loss (which is usually what you want).

---

## Savepoints

```sql
BEGIN;

INSERT INTO orders (user_id, status, total_cents) VALUES (1, 'pending', 1999);

SAVEPOINT before_items;
INSERT INTO order_items (order_id, sku, qty) VALUES (currval('orders_order_id_seq'), 'ABC', 1);
-- Item insert fails (e.g., FK violation)
ROLLBACK TO SAVEPOINT before_items;

-- Continue with a different item
INSERT INTO order_items (order_id, sku, qty) VALUES (currval('orders_order_id_seq'), 'DEF', 1);

COMMIT;
```

Savepoints are useful for partial recovery inside a transaction. They are not free: each savepoint adds overhead and holds resources until released.

---

## Monitoring Locks and Blocking

```sql
-- Blocked and blocking sessions
SELECT
    blocked.pid AS blocked_pid,
    blocked.query AS blocked_query,
    blocking.pid AS blocking_pid,
    blocking.query AS blocking_query,
    now() - blocked.query_start AS blocked_duration
FROM pg_stat_activity blocked
JOIN pg_stat_activity blocking
  ON blocking.pid = ANY(pg_blocking_pids(blocked.pid))
WHERE cardinality(pg_blocking_pids(blocked.pid)) > 0;

-- All ungranted locks
SELECT locktype, relation::regclass, mode, pid, granted
FROM pg_locks
WHERE NOT granted;

-- Long-running transactions
SELECT pid, state, now() - xact_start AS xact_age, left(query, 100)
FROM pg_stat_activity
WHERE xact_start IS NOT NULL
ORDER BY xact_age DESC;

-- Idle in transaction: the silent blocker
SELECT pid, now() - state_change AS idle_age, left(query, 100)
FROM pg_stat_activity
WHERE state = 'idle in transaction'
ORDER BY idle_age DESC;
```

```sql
-- Kill a session (last resort)
SELECT pg_terminate_backend(pid);
-- Cancel the current query, keep the connection
SELECT pg_cancel_backend(pid);
```

**`idle in transaction` is worse than a long query.** It holds locks and a snapshot while doing nothing. Set `idle_in_transaction_session_timeout` (e.g., 30s) and fix the application.

---

## Serializable Retries

```java
// Pseudocode: retry on serialization failure or deadlock
for (int attempt = 0; attempt < 5; attempt++) {
    try {
        return transactionTemplate.execute(status -> doWork());
    } catch (DataAccessException e) {
        String sqlState = extractSqlState(e);
        if (!"40001".equals(sqlState) && !"40P01".equals(sqlState)) throw e;
        sleepWithJitter(attempt);
    }
}
throw new RetryExhaustedException();
```

| SQLSTATE | Meaning | Retry? |
|---|---|---|
| `40001` | Serialization failure | Yes |
| `40P01` | Deadlock detected | Yes |
| `23505` | Unique violation | Usually no; handle idempotently |
| `55P03` | Lock not available (`NOWAIT`) | Maybe; backoff |
| `57014` | Query canceled | Depends on cause |

**Retries must be idempotent.** A retried transaction may have partially succeeded before the failure; the database rolls it back, but external side effects (email, payment) need their own idempotency keys.

---

## Isolation Level Selection

| Workload | Level | Why |
|---|---|---|
| OLTP CRUD, independent rows | Read Committed | Default; lowest abort rate |
| Reports, multi-query consistency | Repeatable Read | Stable snapshot |
| Financial invariants, write skew risk | Serializable | Correctness over throughput |
| Queue claim | Read Committed + `SKIP LOCKED` | Lock-based coordination |
| Bulk load | Read Committed | Fewer conflicts |

**Do not raise isolation globally.** Serializable aborts increase under contention; apply it to the specific transactions that need it.

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Long transaction around HTTP calls | Locks held for seconds/minutes | Move I/O outside the transaction |
| `idle in transaction` | Vacuum blocked, locks held | Set timeout; fix connection handling |
| Read-modify-write without lock | Lost update | Atomic `UPDATE` or `FOR UPDATE` |
| `FOR UPDATE` on a join | Locks more rows than intended | `FOR UPDATE OF table` |
| Assuming Repeatable Read prevents write skew | Invariant violated | Serializable or explicit lock |
| Retrying without backoff | Thundering herd | Exponential backoff + jitter |
| `ALTER TABLE` without `lock_timeout` | Blocks all queries behind it | `lock_timeout`, retry, online DDL |
| `VACUUM FULL` in production | Table rewrite and exclusive lock | `VACUUM`, `pg_repack` |
| Ignoring `age(datfrozenxid)` | Wraparound shutdown | Monitor and tune autovacuum |
| No deadlock retry | User-facing errors | Retry 40001/40P01 |

---

## Related

- [Query patterns](01-query-patterns.md)
- [Window functions](02-window-functions.md)
- [EXPLAIN and indexes](03-explain-and-indexes.md)
- [PostgreSQL deep dive](../../../technologies/postgresql/README.md)

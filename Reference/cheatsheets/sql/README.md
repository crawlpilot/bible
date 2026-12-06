# SQL — Quick Reference

**Primary dialect:** PostgreSQL 16. MySQL 8 differences are called out where they matter. The concepts — joins, window functions, indexes, MVCC — transfer; the syntax sometimes does not.

SQL is declarative: you describe the result, the planner chooses the algorithm. That is why **reading query plans is a core skill**, not an optimization afterthought.

---

## File Index

| File | Contents |
|---|---|
| [01-query-patterns.md](01-query-patterns.md) | Joins, aggregation, CTEs, recursive queries, upserts, pagination, NULLs |
| [02-window-functions.md](02-window-functions.md) | Ranking, running totals, frames, lag/lead, gaps and islands, dedup |
| [03-explain-and-indexes.md](03-explain-and-indexes.md) | `EXPLAIN ANALYZE`, scan/join types, index selection, statistics, bloat |
| [04-transactions-and-locking.md](04-transactions-and-locking.md) | Isolation levels, MVCC, row locks, deadlocks, queues, monitoring |

---

## psql Essentials

```bash
# Connect
psql "postgresql://user:pass@host:5432/db?sslmode=require"
psql -h host -p 5432 -U user -d db

# One-off query, no interactive session
psql "$DATABASE_URL" -c "select now();"

# Run a file, stop on error
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migration.sql
```

```text
\l                 list databases
\c dbname          connect
\dt                list tables
\dt+               tables with size
\d table           describe table, indexes, constraints
\di                list indexes
\dn                list schemas
\df                list functions
\du                list roles
\x                 toggle expanded output
\timing            toggle query timing
\e                 edit query in $EDITOR
\copy              client-side bulk copy
\watch 5           re-run query every 5 seconds
\q                 quit
```

```sql
-- Session settings worth knowing
SET statement_timeout = '5s';
SET lock_timeout = '2s';
SET idle_in_transaction_session_timeout = '30s';
SET search_path = app, public;
SHOW max_connections;
```

---

## Query Evaluation Order

```text
FROM / JOIN
  → WHERE
  → GROUP BY
  → HAVING
  → SELECT (expressions, window functions)
  → DISTINCT
  → ORDER BY
  → LIMIT / OFFSET
```

**Consequences:**

- `WHERE` cannot reference `SELECT` aliases in standard SQL (PostgreSQL allows it in `GROUP BY`/`ORDER BY`, not `WHERE`).
- Window functions run after `WHERE` and `GROUP BY`; you cannot filter them in `WHERE`. Use a CTE or subquery.
- `LIMIT` applies after sorting; a large `OFFSET` still scans and discards rows.

---

## Key Rules

1. **`NULL` is not a value.** `NULL = NULL` is `NULL`, not true. Use `IS NULL`, `IS NOT DISTINCT FROM`, or `COALESCE`.
2. **`NOT IN` with NULLs returns no rows.** Prefer `NOT EXISTS` or filter nulls explicitly.
3. **Indexes are only useful if the predicate is sargable.** `WHERE date(created_at) = ...` usually cannot use a plain index on `created_at`.
4. **Composite index order matters.** Equality columns first, then range/sort columns.
5. **`EXPLAIN` estimates; `EXPLAIN ANALYZE` measures.** Always check estimated vs actual rows.
6. **Transactions hold locks until commit.** A long `idle in transaction` session blocks vacuum and locks.
7. **`SELECT *` is a contract.** It breaks on schema changes and prevents index-only scans.
8. **Batch writes.** 10,000 individual inserts are 10,000 round trips; `COPY` or multi-row `INSERT` is orders of magnitude faster.
9. **Pagination by `OFFSET` degrades.** Use keyset pagination on an indexed, unique sort key.
10. **Measure at production scale.** A plan that is fast on 1,000 rows can be catastrophic on 100M.

---

## Type and Syntax Notes

| Topic | PostgreSQL | MySQL 8 |
|---|---|---|
| Auto-increment | `GENERATED ALWAYS AS IDENTITY` | `AUTO_INCREMENT` |
| Upsert | `INSERT ... ON CONFLICT ... DO UPDATE` | `INSERT ... ON DUPLICATE KEY UPDATE` |
| Returning | `RETURNING *` | `RETURNING` (8.0.19+, limited) |
| String concat | `||` | `CONCAT()` |
| Boolean | native `boolean` | `TINYINT(1)` |
| JSON | `jsonb` (indexed, binary) | `JSON` |
| Case-insensitive | `ILIKE` | collation-dependent `LIKE` |
| Limit/offset | `LIMIT n OFFSET m` | `LIMIT m, n` |
| Date trunc | `date_trunc('day', ts)` | `DATE(ts)` |

---

## Related

- [PostgreSQL deep dive](../../../technologies/postgresql/README.md) — MVCC, vacuum, indexes, replication, tuning
- [Redis reference](../redis/README.md) — caching layer in front of SQL
- [Rate limiter LLD](../../../LLD/system-components/README.md) — SQL-backed counters and idempotency

# SQL — Query Patterns

Examples use PostgreSQL 16 unless noted. Assume:

```sql
CREATE TABLE users (
    user_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      TEXT NOT NULL UNIQUE,
    country    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE orders (
    order_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    BIGINT NOT NULL REFERENCES users(user_id),
    status     TEXT NOT NULL,
    total_cents BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX orders_user_created ON orders (user_id, created_at DESC);
CREATE INDEX orders_status_created ON orders (status, created_at DESC);
```

---

## Joins

```sql
-- Inner join: only matching rows
SELECT o.order_id, u.email, o.total_cents
FROM orders o
JOIN users u ON u.user_id = o.user_id
WHERE o.status = 'paid';

-- Left join: keep all orders, NULL user if missing
SELECT o.order_id, u.email
FROM orders o
LEFT JOIN users u ON u.user_id = o.user_id;

-- Anti-join: users with no orders (NOT EXISTS is usually safest)
SELECT u.user_id, u.email
FROM users u
WHERE NOT EXISTS (
    SELECT 1 FROM orders o WHERE o.user_id = u.user_id
);

-- Semi-join: users who have at least one paid order
SELECT u.user_id, u.email
FROM users u
WHERE EXISTS (
    SELECT 1 FROM orders o
    WHERE o.user_id = u.user_id AND o.status = 'paid'
);

-- Self-join: pairs of users in the same country
SELECT a.user_id AS user_a, b.user_id AS user_b, a.country
FROM users a
JOIN users b ON b.country = a.country AND b.user_id > a.user_id;

-- Full outer join: both sides, NULLs where unmatched
SELECT u.user_id, o.order_id
FROM users u
FULL OUTER JOIN orders o ON o.user_id = u.user_id;
```

| Join | Keeps | Use when |
|---|---|---|
| `INNER JOIN` | Matches only | You need both sides |
| `LEFT JOIN` | All left rows | Optional relationship |
| `RIGHT JOIN` | All right rows | Rare; rewrite as `LEFT JOIN` |
| `FULL OUTER JOIN` | All rows from both | Reconciliation, diffing |
| `CROSS JOIN` | Cartesian product | Generating combinations |
| `LATERAL` | Correlated subquery per row | Top-N per group |

### `EXISTS` vs `IN` vs `JOIN`

| Pattern | Behavior with NULLs | Duplicates | Typical plan |
|---|---|---|---|
| `EXISTS` | Safe | None | Semi-join / hash semi-join |
| `IN (subquery)` | `NOT IN` breaks on NULL | None | Semi-join, or hashed subplan |
| `JOIN` | Drops non-matches | Can multiply rows | Hash/merge/nested loop |
| `NOT EXISTS` | Safe | None | Anti-join |
| `NOT IN` | Returns nothing if NULL present | None | Anti-join, but semantics trap |

**Rule:** use `EXISTS`/`NOT EXISTS` for existence checks. Use `JOIN` when you need columns from both tables. Use `IN` for small literal lists.

---

## Aggregation

```sql
-- Basic group-by
SELECT country, count(*) AS users
FROM users
GROUP BY country
ORDER BY users DESC;

-- HAVING filters groups, WHERE filters rows
SELECT user_id, count(*) AS paid_orders, sum(total_cents) AS revenue
FROM orders
WHERE status = 'paid'
GROUP BY user_id
HAVING sum(total_cents) > 100000
ORDER BY revenue DESC
LIMIT 20;

-- Conditional aggregation (pivot without CASE explosion)
SELECT
    date_trunc('day', created_at) AS day,
    count(*) FILTER (WHERE status = 'paid')     AS paid,
    count(*) FILTER (WHERE status = 'refunded') AS refunded,
    count(*) FILTER (WHERE status = 'failed')   AS failed
FROM orders
GROUP BY 1
ORDER BY 1;

-- Distinct counts
SELECT count(DISTINCT user_id) AS buyers
FROM orders
WHERE created_at >= now() - interval '30 days';

-- Approximate distinct count (fast on large data, ~2% error)
SELECT approx_count_distinct(user_id) FROM orders; -- not PostgreSQL core
-- PostgreSQL: use HyperLogLog extension or exact count for correctness

-- Percentiles
SELECT
    percentile_cont(0.50) WITHIN GROUP (ORDER BY total_cents) AS p50,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY total_cents) AS p95,
    percentile_cont(0.99) WITHIN GROUP (ORDER BY total_cents) AS p99
FROM orders
WHERE status = 'paid';
```

**`count(*)` vs `count(col)`:** `count(*)` counts rows; `count(col)` skips NULLs. `count(DISTINCT col)` is exact but expensive; on 100M+ rows consider pre-aggregation or an approximate sketch.

**Grouping sets / rollup / cube:**

```sql
SELECT country, status, count(*)
FROM users u JOIN orders o USING (user_id)
GROUP BY ROLLUP (country, status);
```

---

## CTEs and Recursive Queries

```sql
-- CTE for readability; PostgreSQL 12+ inlines unless MATERIALIZED
WITH paid AS (
    SELECT user_id, sum(total_cents) AS revenue
    FROM orders
    WHERE status = 'paid'
    GROUP BY user_id
)
SELECT u.email, p.revenue
FROM paid p
JOIN users u USING (user_id)
WHERE p.revenue > 50000;

-- Force materialization when the CTE is expensive and reused
WITH expensive AS MATERIALIZED (
    SELECT user_id, count(*) AS n
    FROM orders
    GROUP BY user_id
)
SELECT * FROM expensive WHERE n > 10;
```

```sql
-- Recursive: org chart
WITH RECURSIVE reports AS (
    SELECT employee_id, manager_id, 1 AS depth
    FROM employees
    WHERE manager_id IS NULL

    UNION ALL

    SELECT e.employee_id, e.manager_id, r.depth + 1
    FROM employees e
    JOIN reports r ON e.manager_id = r.employee_id
    WHERE r.depth < 10
)
SELECT * FROM reports ORDER BY depth, employee_id;
```

**Always bound recursion.** A cycle in the data causes infinite recursion. PostgreSQL 14+ supports `CYCLE ... SET ... USING ...`; otherwise track a visited array.

```sql
-- Generate a date series (fills gaps in reports)
SELECT d::date AS day
FROM generate_series(
    date '2026-01-01',
    date '2026-01-31',
    interval '1 day'
) AS d;
```

---

## Upserts

```sql
-- PostgreSQL: insert or update on conflict
INSERT INTO users (email, country)
VALUES ('a@example.com', 'US')
ON CONFLICT (email)
DO UPDATE SET country = EXCLUDED.country
RETURNING user_id, (xmax = 0) AS inserted;
```

```sql
-- Do nothing on conflict (idempotent ingestion)
INSERT INTO processed_events (event_id, consumer)
VALUES ($1, 'orders')
ON CONFLICT (event_id) DO NOTHING;
```

```sql
-- MySQL 8 equivalent
INSERT INTO users (email, country)
VALUES ('a@example.com', 'US')
ON DUPLICATE KEY UPDATE country = VALUES(country);
```

**`ON CONFLICT` needs a unique index or constraint** on the conflict target. Without it, PostgreSQL raises an error rather than silently ignoring duplicates.

**Race safety:** `ON CONFLICT DO NOTHING` is atomic. A `SELECT` then `INSERT` is not; two concurrent requests can both see "not found" and one fails with a unique violation.

---

## Pagination

```sql
-- Offset pagination: simple, but O(offset) and unstable under inserts
SELECT order_id, created_at
FROM orders
ORDER BY created_at DESC, order_id DESC
LIMIT 20 OFFSET 100000;

-- Keyset pagination: stable and index-friendly
SELECT order_id, created_at
FROM orders
WHERE (created_at, order_id) < ($last_created_at, $last_order_id)
ORDER BY created_at DESC, order_id DESC
LIMIT 20;
```

| Pagination | Cost at page N | Stable under writes | Use |
|---|---|---|---|
| `OFFSET` | O(N) scan/discard | No; rows shift | Small datasets, admin UIs |
| Keyset | O(log N + page) | Yes, with a unique tiebreaker | Feeds, APIs, large tables |

**Keyset requires a deterministic total order.** Add the primary key as a tiebreaker when the sort column is not unique.

---

## NULL Semantics

```sql
SELECT NULL = NULL;              -- NULL (not true)
SELECT NULL IS NULL;             -- true
SELECT NULL IS DISTINCT FROM NULL; -- false
SELECT 1 IS DISTINCT FROM NULL;  -- true

-- COALESCE returns the first non-null
SELECT COALESCE(phone, email, 'unknown') FROM users;

-- NULLIF avoids division by zero
SELECT total_cents / NULLIF(quantity, 0) FROM order_items;

-- NOT IN with NULLs returns no rows
SELECT * FROM users WHERE user_id NOT IN (SELECT user_id FROM orders);
-- If any orders.user_id is NULL, this returns zero rows.

-- Safe anti-join
SELECT * FROM users u
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.user_id);
```

**Aggregates ignore NULLs** (`sum`, `avg`, `count(col)`), except `count(*)`. `avg` of an empty set is NULL, not 0.

---

## LATERAL Joins (Top-N per Group)

```sql
-- Latest 3 orders per user
SELECT u.user_id, o.order_id, o.created_at, o.total_cents
FROM users u
JOIN LATERAL (
    SELECT order_id, created_at, total_cents
    FROM orders
    WHERE user_id = u.user_id
    ORDER BY created_at DESC
    LIMIT 3
) o ON true;
```

`LATERAL` is a correlated subquery that can reference columns from preceding `FROM` items. It is the clean way to do "top N per group" without window functions, and it can use an index on `(user_id, created_at DESC)`.

---

## Bulk Writes

```sql
-- Multi-row insert: one round trip
INSERT INTO orders (user_id, status, total_cents)
VALUES
    (1, 'paid', 1999),
    (2, 'paid', 4999),
    (3, 'pending', 999);

-- COPY is the fastest bulk load path
\copy orders (user_id, status, total_cents) FROM 'orders.csv' WITH (FORMAT csv, HEADER true)

-- Server-side COPY (file must be on the DB host)
COPY orders (user_id, status, total_cents) FROM '/data/orders.csv' WITH (FORMAT csv, HEADER true);
```

| Method | Relative speed | Use |
|---|---|---|
| Row-by-row `INSERT` | 1× | Interactive writes |
| Multi-row `INSERT` | 10–50× | Batches of 100–1,000 |
| `COPY` | 100×+ | Bulk ingestion, migrations |
| `COPY FREEZE` (new table) | Faster again | Initial load of a new table |

**Batch size:** 500–5,000 rows per statement is a common sweet spot. Too large increases lock time and memory; too small wastes round trips.

---

## JSONB Queries

```sql
-- Containment
SELECT * FROM events WHERE payload @> '{"type":"order.created"}';

-- Key access
SELECT payload->>'order_id' AS order_id,
       (payload->'total')::numeric AS total
FROM events;

-- Existence
SELECT * FROM events WHERE payload ? 'refund_id';

-- Path query
SELECT * FROM events WHERE payload #>> '{user,id}' = '42';

-- Index for containment
CREATE INDEX events_payload_gin ON events USING gin (payload jsonb_path_ops);
```

`jsonb` is binary, indexable, and supports containment. `json` preserves whitespace/key order but is not indexable. Use `jsonb` unless you need exact textual preservation.

---

## Set Operations

```sql
SELECT email FROM users
UNION            -- deduplicates
SELECT email FROM newsletter_subscribers;

SELECT email FROM users
UNION ALL        -- keeps duplicates, faster
SELECT email FROM newsletter_subscribers;

SELECT user_id FROM orders
INTERSECT
SELECT user_id FROM refunds;

SELECT user_id FROM orders
EXCEPT
SELECT user_id FROM refunds;
```

`UNION ALL` is almost always faster. Use `UNION` only when deduplication is required.

---

## Common Mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| `NOT IN` with nullable subquery | Zero rows | `NOT EXISTS` |
| `WHERE date(col) = ...` | Full scan | Range predicate on raw column |
| `SELECT *` in production | Breaks on schema change | Explicit columns |
| `OFFSET 1000000` | Slow page | Keyset pagination |
| `COUNT(DISTINCT ...)` on huge table | Minutes of CPU | Pre-aggregate or sketch |
| N+1 queries in app code | Hundreds of round trips | Join or `WHERE id = ANY($1)` |
| Implicit cast on indexed column | Index unused | Match types; cast the parameter |
| Long transaction | Bloat, locks, vacuum delay | Keep transactions short |

---

## Related

- [Window functions](02-window-functions.md)
- [EXPLAIN and indexes](03-explain-and-indexes.md)
- [Transactions and locking](04-transactions-and-locking.md)
- [PostgreSQL deep dive](../../../technologies/postgresql/README.md)

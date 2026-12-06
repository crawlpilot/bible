# SQL — Window Functions

A window function computes across a set of rows related to the current row **without collapsing them**. `GROUP BY` returns one row per group; a window function returns one row per input row with an extra column.

```sql
function_name(...) OVER (
    [PARTITION BY ...]
    [ORDER BY ...]
    [frame_clause]
)
```

---

## Syntax and Execution

```sql
SELECT
    user_id,
    order_id,
    total_cents,
    row_number() OVER (PARTITION BY user_id ORDER BY created_at DESC) AS recency_rank,
    sum(total_cents) OVER (PARTITION BY user_id) AS user_lifetime_value,
    sum(total_cents) OVER (
        PARTITION BY user_id
        ORDER BY created_at
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_total
FROM orders
WHERE status = 'paid';
```

**Evaluation order:** window functions run after `WHERE`, `GROUP BY`, and `HAVING`, but before `ORDER BY` and `LIMIT`. You cannot filter on a window result in `WHERE`; wrap it in a CTE or subquery.

```sql
-- Wrong: window functions are not allowed in WHERE
SELECT *, row_number() OVER (PARTITION BY user_id ORDER BY created_at DESC) AS rn
FROM orders
WHERE rn = 1;

-- Right
WITH ranked AS (
    SELECT *, row_number() OVER (PARTITION BY user_id ORDER BY created_at DESC) AS rn
    FROM orders
)
SELECT * FROM ranked WHERE rn = 1;
```

PostgreSQL does not support `QUALIFY` (as of 16). Use a CTE. Snowflake and BigQuery do support it.

---

## Ranking Functions

| Function | Ties | Gaps | Example result |
|---|---|---|---|
| `row_number()` | Arbitrary distinct numbers | None | 1, 2, 3, 4 |
| `rank()` | Same rank | Yes | 1, 1, 3, 4 |
| `dense_rank()` | Same rank | No | 1, 1, 2, 3 |
| `ntile(n)` | Splits into n buckets | — | 1, 1, 2, 2, 3, 3 |
| `percent_rank()` | `(rank-1)/(rows-1)` | — | 0, 0, 0.67, 1 |
| `cume_dist()` | Cumulative distribution | — | 0.5, 0.5, 1, 1 |

```sql
SELECT
    user_id,
    total_cents,
    row_number()  OVER (ORDER BY total_cents DESC) AS row_num,
    rank()        OVER (ORDER BY total_cents DESC) AS rank,
    dense_rank()  OVER (ORDER BY total_cents DESC) AS dense_rank,
    ntile(4)      OVER (ORDER BY total_cents DESC) AS quartile,
    percent_rank() OVER (ORDER BY total_cents DESC) AS pct_rank
FROM orders
WHERE status = 'paid';
```

**`row_number()` is non-deterministic for ties** unless the `ORDER BY` includes a unique tiebreaker. Add `order_id` to make it reproducible.

---

## Aggregate Windows

```sql
SELECT
    user_id,
    order_id,
    created_at,
    total_cents,
    sum(total_cents)   OVER (PARTITION BY user_id) AS lifetime_value,
    avg(total_cents)   OVER (PARTITION BY user_id) AS avg_order_value,
    count(*)           OVER (PARTITION BY user_id) AS order_count,
    max(created_at)    OVER (PARTITION BY user_id) AS last_order_at,
    total_cents / sum(total_cents) OVER (PARTITION BY user_id) AS share_of_user_spend
FROM orders
WHERE status = 'paid';
```

**No `ORDER BY` in the window** means the frame is the entire partition. Adding `ORDER BY` changes the default frame to `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which is a running aggregate.

---

## Frames

```sql
-- Running total (default frame with ORDER BY)
sum(amount) OVER (
    PARTITION BY account_id
    ORDER BY created_at
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
)

-- 7-row moving average (current + 6 preceding)
avg(amount) OVER (
    PARTITION BY account_id
    ORDER BY created_at
    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
)

-- Centered 3-row average
avg(amount) OVER (
    ORDER BY created_at
    ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING
)

-- Full partition
sum(amount) OVER (PARTITION BY account_id)

-- Running total including peers (RANGE uses value, not row count)
sum(amount) OVER (
    ORDER BY created_at
    RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
)

-- Time-based window: last 7 days
sum(amount) OVER (
    ORDER BY created_at
    RANGE BETWEEN interval '7 days' PRECEDING AND CURRENT ROW
)
```

| Frame mode | Unit | Requires | Use |
|---|---|---|---|
| `ROWS` | Physical rows | — | Moving averages by count |
| `RANGE` | Value distance | One `ORDER BY` column | Time windows, peer groups |
| `GROUPS` | Peer groups | `ORDER BY` | Rank-based windows |

**`RANGE` with an offset requires exactly one `ORDER BY` column** of a type that supports addition/subtraction (numeric, date, timestamp, interval).

**`EXCLUDE`:**

```sql
avg(amount) OVER (
    ORDER BY created_at
    ROWS BETWEEN 3 PRECEDING AND 3 FOLLOWING
    EXCLUDE CURRENT ROW
)
```

`EXCLUDE CURRENT ROW`, `EXCLUDE GROUP`, `EXCLUDE TIES`, `EXCLUDE NO OTHERS`.

---

## lag / lead / first_value / last_value

```sql
SELECT
    user_id,
    created_at,
    total_cents,
    lag(total_cents)  OVER (PARTITION BY user_id ORDER BY created_at) AS prev_amount,
    lead(total_cents) OVER (PARTITION BY user_id ORDER BY created_at) AS next_amount,
    total_cents - lag(total_cents) OVER (PARTITION BY user_id ORDER BY created_at) AS delta,
    first_value(total_cents) OVER (
        PARTITION BY user_id ORDER BY created_at
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS first_amount,
    last_value(total_cents) OVER (
        PARTITION BY user_id ORDER BY created_at
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS last_amount
FROM orders
WHERE status = 'paid';
```

**`last_value` trap:** with the default frame (`UNBOUNDED PRECEDING` to `CURRENT ROW`), `last_value` returns the current row, not the partition's last row. Use `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` or `first_value` with a reversed `ORDER BY`.

**`lag`/`lead` defaults:** `lag(col, offset, default)`. Without a default, the first/last row returns NULL.

---

## Deduplicate: Latest Row per Group

```sql
WITH ranked AS (
    SELECT
        o.*,
        row_number() OVER (
            PARTITION BY user_id
            ORDER BY created_at DESC, order_id DESC
        ) AS rn
    FROM orders o
)
SELECT * FROM ranked WHERE rn = 1;
```

This is the canonical "latest row per group" query. The index `(user_id, created_at DESC, order_id DESC)` makes it fast. `DISTINCT ON` is a PostgreSQL-specific alternative:

```sql
SELECT DISTINCT ON (user_id) *
FROM orders
ORDER BY user_id, created_at DESC, order_id DESC;
```

| Approach | Portability | Performance |
|---|---|---|
| `row_number()` CTE | Standard SQL | Good with the right index |
| `DISTINCT ON` | PostgreSQL only | Often faster, simpler |
| Correlated `LATERAL` | PostgreSQL/MySQL 8 | Good for small N per group |
| `GROUP BY` + `max()` join | Standard | Two scans; slower |

---

## Top-N per Group

```sql
WITH ranked AS (
    SELECT
        user_id,
        order_id,
        total_cents,
        row_number() OVER (
            PARTITION BY user_id
            ORDER BY total_cents DESC, order_id
        ) AS rn
    FROM orders
    WHERE status = 'paid'
)
SELECT * FROM ranked WHERE rn <= 3;
```

For a small N and an indexed `(user_id, total_cents DESC)`, `LATERAL` can be faster because it stops after N rows per user.

---

## Running Totals and Moving Averages

```sql
-- Daily revenue and cumulative revenue
SELECT
    date_trunc('day', created_at)::date AS day,
    sum(total_cents) AS daily_revenue,
    sum(sum(total_cents)) OVER (ORDER BY date_trunc('day', created_at)) AS cumulative_revenue
FROM orders
WHERE status = 'paid'
GROUP BY 1
ORDER BY 1;
```

**Aggregate then window:** `sum(sum(...)) OVER (...)` is valid because the inner `sum` is the group aggregate and the outer `sum` is the window aggregate.

```sql
-- 7-day moving average of daily revenue
WITH daily AS (
    SELECT date_trunc('day', created_at)::date AS day, sum(total_cents) AS revenue
    FROM orders
    WHERE status = 'paid'
    GROUP BY 1
)
SELECT
    day,
    revenue,
    avg(revenue) OVER (
        ORDER BY day
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS ma_7d
FROM daily
ORDER BY day;
```

Use `ROWS` for "last 7 observations" and `RANGE` for "last 7 calendar days." They differ when days are missing.

---

## Percent of Total and Ratio

```sql
SELECT
    country,
    count(*) AS users,
    count(*)::numeric / sum(count(*)) OVER () AS share
FROM users
GROUP BY country
ORDER BY users DESC;
```

```sql
-- Each order's share of the user's lifetime spend
SELECT
    user_id,
    order_id,
    total_cents,
    total_cents::numeric / sum(total_cents) OVER (PARTITION BY user_id) AS share
FROM orders
WHERE status = 'paid';
```

**Cast to `numeric` before division.** Integer division truncates in PostgreSQL (`1/2 = 0`).

---

## Year-over-Year and Period Comparisons

```sql
WITH monthly AS (
    SELECT
        date_trunc('month', created_at)::date AS month,
        sum(total_cents) AS revenue
    FROM orders
    WHERE status = 'paid'
    GROUP BY 1
)
SELECT
    month,
    revenue,
    lag(revenue, 12) OVER (ORDER BY month) AS revenue_last_year,
    revenue - lag(revenue, 12) OVER (ORDER BY month) AS yoy_delta,
    (revenue - lag(revenue, 12) OVER (ORDER BY month))::numeric
        / nullif(lag(revenue, 12) OVER (ORDER BY month), 0) AS yoy_pct
FROM monthly
ORDER BY month;
```

`lag(..., 12)` assumes one row per month with no gaps. If months are missing, generate a calendar spine first with `generate_series` and left join.

---

## Gaps and Islands

Find consecutive runs (islands) in a sequence:

```sql
WITH numbered AS (
    SELECT
        user_id,
        login_date,
        login_date - (row_number() OVER (PARTITION BY user_id ORDER BY login_date))::int AS grp
    FROM (SELECT DISTINCT user_id, login_date FROM logins) d
)
SELECT
    user_id,
    min(login_date) AS streak_start,
    max(login_date) AS streak_end,
    count(*) AS streak_days
FROM numbered
GROUP BY user_id, grp
ORDER BY user_id, streak_start;
```

The trick: subtracting a row number from a consecutive date produces a constant "group key" within each island.

Find missing dates:

```sql
WITH calendar AS (
    SELECT d::date AS day
    FROM generate_series(date '2026-01-01', date '2026-01-31', interval '1 day') d
)
SELECT c.day
FROM calendar c
LEFT JOIN daily_metrics m ON m.day = c.day
WHERE m.day IS NULL;
```

---

## Sessionization

Group events into sessions with a 30-minute inactivity gap:

```sql
WITH marked AS (
    SELECT
        user_id,
        event_at,
        CASE
            WHEN event_at - lag(event_at) OVER (
                PARTITION BY user_id ORDER BY event_at
            ) > interval '30 minutes'
            OR lag(event_at) OVER (PARTITION BY user_id ORDER BY event_at) IS NULL
            THEN 1 ELSE 0
        END AS is_new_session
    FROM events
),
sessions AS (
    SELECT
        user_id,
        event_at,
        sum(is_new_session) OVER (
            PARTITION BY user_id ORDER BY event_at
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS session_id
    FROM marked
)
SELECT
    user_id,
    session_id,
    min(event_at) AS session_start,
    max(event_at) AS session_end,
    count(*) AS events
FROM sessions
GROUP BY user_id, session_id;
```

---

## Named Windows

```sql
SELECT
    user_id,
    created_at,
    sum(total_cents) OVER w AS running_total,
    avg(total_cents) OVER w AS running_avg,
    row_number() OVER w AS seq
FROM orders
WINDOW w AS (
    PARTITION BY user_id
    ORDER BY created_at
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
);
```

Named windows reduce duplication and make the frame explicit. A named window can be extended: `OVER (w ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`.

---

## Performance Notes

| Issue | Effect | Fix |
|---|---|---|
| Sort per partition | CPU and memory | Index on `(partition, order)` |
| Large partition | Spills to disk | Filter earlier; reduce partition size |
| Multiple windows with different sorts | Multiple sorts | Reuse a named window where possible |
| Window over 100M rows | Slow | Pre-aggregate, then window |
| `row_number()` with ties | Non-deterministic | Add a unique tiebreaker |

**Indexes help window functions only when they provide the required order.** An index on `(user_id, created_at)` lets PostgreSQL scan partitions in order and avoid a sort for `PARTITION BY user_id ORDER BY created_at`.

---

## Common Mistakes

1. **Filtering a window result in `WHERE`.** Use a CTE.
2. **Assuming `last_value` returns the partition's last row.** Fix the frame.
3. **Forgetting the default frame changes with `ORDER BY`.** Explicit frames prevent surprises.
4. **Using `RANGE` with multiple `ORDER BY` columns and an offset.** PostgreSQL rejects it.
5. **Integer division in ratios.** Cast to `numeric`.
6. **Non-deterministic `row_number()`.** Add a unique tiebreaker.
7. **Window over unaggregated raw events when a pre-aggregation would do.** Aggregate first.
8. **Ignoring NULLs in `lag`/`lead`.** They propagate; use `COALESCE` or filter.

---

## Related

- [Query patterns](01-query-patterns.md)
- [EXPLAIN and indexes](03-explain-and-indexes.md)
- [PostgreSQL deep dive](../../../technologies/postgresql/README.md)

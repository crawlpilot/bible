# Sorting & Searching — Supplementary Patterns

> Binary search is not just "search a sorted array." The valuable form is **binary search on the answer**: a monotone feasibility predicate over a value space. These files cover that plus external sorting for data that does not fit in memory.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [binary-search-patterns.md](binary-search-patterns.md) | Universal template, lower/upper bound, search on answer, rotated arrays, peak element, complexity | The pattern most often implemented with an off-by-one bug |
| [external-sorting.md](external-sorting.md) | External merge sort, k-way merge, I/O complexity, optimizations | Appears in database, log-processing, and large-data design rounds |

## Reading Order

1. [binary-search-patterns.md](binary-search-patterns.md) — master the template and the answer-space variant.
2. [external-sorting.md](external-sorting.md) — apply merge and heap reasoning to data larger than memory.

## How to Use This Section

- Write the predicate before the loop: `feasible(x)` must be monotone.
- Always test the boundaries: empty array, single element, target below/above range, duplicates.
- For external sorting, state the memory budget, block size, fan-in, and number of passes.
- Connect to production: index lookups, rate-limit thresholds, capacity search, log compaction.

## Gap List

- A worked search-on-answer problem with a proof of monotonicity
- External sort with skewed keys and a hot partition
- Binary search over a distributed index with stale replicas

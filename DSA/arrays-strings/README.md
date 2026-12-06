# Arrays & Strings — Supplementary Patterns

> Deeper treatments of the array/string patterns that appear most often in system-design-adjacent coding rounds. The core playbooks live in `sliding-window/`, `two-pointers/`, and `prefix-sum/`; these files go further on intervals and 2D prefix math.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [two-pointer-and-sliding-window.md](two-pointer-and-sliding-window.md) | Opposite-end and same-direction pointers, fixed and variable windows, monotone-deque window, decision tree | The highest-frequency pattern family; covers the variants that trip candidates |
| [prefix-sum-and-difference-arrays.md](prefix-sum-and-difference-arrays.md) | 1D/2D prefix sums, difference arrays, subarray-sum patterns, Fenwick/segment-tree decision | Turns range queries into O(1) and range updates into O(1) |
| [interval-problems.md](interval-problems.md) | Merge, insert, intersection, meeting rooms, greedy removal, sweep line | Scheduling, booking, and resource-allocation rounds |

## Reading Order

1. [two-pointer-and-sliding-window.md](two-pointer-and-sliding-window.md) — recognition and templates.
2. [prefix-sum-and-difference-arrays.md](prefix-sum-and-difference-arrays.md) — range queries and updates.
3. [interval-problems.md](interval-problems.md) — sorting plus sweep-line reasoning.

## How to Use This Section

- After each file, solve two untimed problems, then one timed problem without notes.
- State the invariant before coding: what does the window contain, what does the prefix represent?
- Re-derive the overlap condition for intervals instead of memorizing it.
- Connect each pattern to a production use: rate limiting, booking, analytics windows.

## Gap List

- A worked 2D difference-array problem
- Interval scheduling with weighted jobs (DP)
- A combined drill that uses prefix sums plus a sliding window

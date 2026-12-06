# Trees & Graphs — Supplementary Patterns

> Graph problems are decided by the shape of the graph and the question: traversal, shortest path, ordering, or connectivity. These files cover the variants that show up in both coding and system-design rounds.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [dfs-bfs-traversal-variants.md](dfs-bfs-traversal-variants.md) | DFS vs BFS decision, level-order, connected components, cycle detection, grid traversal | The base layer for almost every graph problem |
| [shortest-path-algorithms.md](shortest-path-algorithms.md) | Dijkstra, Bellman-Ford, Floyd-Warshall, A*, grid variants, negative weights | Choosing the right algorithm and defending the complexity |
| [topological-sort.md](topological-sort.md) | Kahn's algorithm, DFS post-order, parallel levels, topo sort + DP | Dependency ordering, build systems, schedulers, course planning |

## Reading Order

1. [dfs-bfs-traversal-variants.md](dfs-bfs-traversal-variants.md) — traversal and component reasoning.
2. [topological-sort.md](topological-sort.md) — ordering with dependencies and cycle detection.
3. [shortest-path-algorithms.md](shortest-path-algorithms.md) — weighted paths and the algorithm-selection table.

## How to Use This Section

- Classify first: unweighted vs weighted, DAG vs general, single-source vs all-pairs, negative edges?
- State the graph representation and its memory cost before coding.
- For topological sort, produce the order and the cycle when one exists.
- Connect to production: build systems, job schedulers, service dependency graphs, routing.

## Gap List

- Minimum spanning tree (Kruskal/Prim) with union-find
- Bipartite matching and max-flow basics
- A worked distributed graph problem (service dependency failure propagation)

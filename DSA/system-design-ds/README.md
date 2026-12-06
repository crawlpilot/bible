# Data Structures for System Design

> The data structures that show up inside real systems rather than in algorithm puzzles, with the production system where each one runs. Read the storage structures first, then the probabilistic and distribution structures, and always connect a structure to a design prompt.

## Documents

| File | Structure | What it covers | Production system |
|---|---|---|---|
| [b-plus-tree.md](b-plus-tree.md) | Disk-backed balanced tree | Page-sized nodes, fanout math, split and merge, clustered versus secondary indexes, and range scans. | MySQL InnoDB, PostgreSQL, SQLite |
| [lsm-tree.md](lsm-tree.md) | Write-optimized storage engine | WAL, MemTable, SSTable flush, compaction strategies, and read versus write amplification. | Cassandra, RocksDB, HBase, LevelDB |
| [consistent-hashing.md](consistent-hashing.md) | Distributed key placement | Hash ring, virtual nodes, minimal remapping on membership change, hotspots, and replication. | Amazon Dynamo, Cassandra, CDN and load-balancer routing |
| [bloom-filter.md](bloom-filter.md) | Probabilistic membership | Bit array with k hash functions, false-positive sizing, no false negatives, and deletion limits. | Cassandra and HBase SSTable lookups |
| [hyperloglog.md](hyperloglog.md) | Cardinality estimation | Leading-zero estimator, register array, harmonic mean, merge, and error bounds. | Redis PFCOUNT, BigQuery, Redshift |
| [count-min-sketch.md](count-min-sketch.md) | Frequency estimation | d by w counter array, point queries, additive error bounds, and top-K extraction. | Twitter and Facebook trends, Cloudflare DDoS, Spark and Flink |
| [t-digest.md](t-digest.md) | Percentile sketch | Centroids, compression, tail accuracy for p99 and p999, and merge across instances. | Netflix Atlas, Elasticsearch percentiles, Prometheus summaries |
| [skip-list.md](skip-list.md) | Ordered set | Multi-level linked lists, randomized promotion, search/insert/delete, and lock-free variants. | Redis sorted sets, LevelDB and RocksDB MemTables, Lucene posting lists |
| [inverted-index.md](inverted-index.md) | Text search index | Term dictionary, posting lists, boolean and phrase queries, compression, and ranking. | Elasticsearch and Lucene, Google Search, LinkedIn, Slack |
| [trie.md](trie.md) | Prefix tree | Character nodes, prefix search, radix compression, and longest-prefix match. | Google typeahead, Linux FIB routing, DNS, Lucene FST |
| [roaring-bitmap.md](roaring-bitmap.md) | Compressed integer set | 16-bit chunking, array/bitmap/run containers, and fast AND/OR/NOT. | Druid, ClickHouse, Elasticsearch, Lucene, LinkedIn |
| [segment-fenwick-tree.md](segment-fenwick-tree.md) | Range query structures | Fenwick lowbit and prefix sums, segment trees, and lazy propagation for range updates. | Druid and ClickHouse aggregation, leaderboards, ad pacing, Redis rank (span-count equivalent) |
| [merkle-tree.md](merkle-tree.md) | Integrity and anti-entropy | Hash tree construction, root comparison, divergence isolation, and subtree repair. | Cassandra repair, DynamoDB and S3 anti-entropy, Git |
| [vector-clock.md](vector-clock.md) | Causality tracking | Lamport timestamps, vector comparison, concurrent versus causally ordered events, and pruning. | DynamoDB and Riak sibling detection, CRDTs |
| [snowflake-id.md](snowflake-id.md) | Distributed ID generation | 41-bit timestamp, 10-bit machine ID, 12-bit sequence, clock rollback handling, and deployment. | Twitter, Discord, Instagram, Uber, Shopify |
| [timing-wheel.md](timing-wheel.md) | Timer management | Circular buckets, hierarchical overflow wheels, and O(1) insert, cancel, and fire. | Kafka, Netty, Linux kernel timers, TCP retransmission |
| [ring-buffer.md](ring-buffer.md) | Fixed-size queue | Head and tail cursors, wrap-around, lock-free producer/consumer designs, and backpressure. | Kafka log segments, LMAX Disruptor, io_uring, Netty |
| [geohash-quadtree.md](geohash-quadtree.md) | Spatial index | Base32 geohash cells, quadtree subdivision, neighbor search, and boundary handling. | Uber, Lyft, Yelp, Google Maps proximity search |

## Reading Order

1. [b-plus-tree.md](b-plus-tree.md) — the default index for read-heavy relational workloads.
2. [lsm-tree.md](lsm-tree.md) — the write-heavy counterpart and why Cassandra writes fast.
3. [consistent-hashing.md](consistent-hashing.md) — how those stores place data across nodes.
4. [bloom-filter.md](bloom-filter.md) — the first probabilistic structure, used to avoid disk reads.
5. [hyperloglog.md](hyperloglog.md) — count distinct without storing every key.
6. [count-min-sketch.md](count-min-sketch.md) — count frequencies and find heavy hitters.
7. [t-digest.md](t-digest.md) — estimate percentiles, especially the tail.
8. [skip-list.md](skip-list.md) — ordered sets inside Redis and LSM MemTables.
9. [inverted-index.md](inverted-index.md) — move from storage to search.
10. [trie.md](trie.md) — prefix lookup and longest-prefix routing.
11. [roaring-bitmap.md](roaring-bitmap.md) — compressed set operations for analytics.
12. [segment-fenwick-tree.md](segment-fenwick-tree.md) — mutable range aggregation.
13. [merkle-tree.md](merkle-tree.md) — compare replicas without shipping all data.
14. [vector-clock.md](vector-clock.md) — order events when clocks cannot be trusted.
15. [snowflake-id.md](snowflake-id.md) — generate sortable unique IDs without coordination.
16. [timing-wheel.md](timing-wheel.md) — manage millions of timeouts efficiently.
17. [ring-buffer.md](ring-buffer.md) — bounded, allocation-free queues.
18. [geohash-quadtree.md](geohash-quadtree.md) — finish with spatial proximity queries.

## How to Use This Section

- For each structure, write the one-sentence problem it solves and the operation it makes cheap; if you cannot, you do not know it yet.
- Memorize the complexity table and one production deployment, including the failure mode that deployment accepts.
- Practice the mapping in reverse: given "design a leaderboard", "detect trending topics", or "find nearby drivers", pick the structure and defend it.
- Estimate memory before coding: state the key count, bytes per key, acceptable error, and resulting footprint.
- In interviews, name the alternative you rejected and the condition that would make you switch.

## Gap List

- No cross-structure decision table that maps a question type (membership, cardinality, frequency, percentile, rank, proximity) to the recommended structure and its error budget.
- No worked end-to-end design that combines several of these structures in one system, such as a metrics platform or a ride-hailing matcher.
- No coverage of concurrent and persistent variants, such as on-disk HLL or concurrent skip-list implementation details.
- No exercises or self-test prompts; the files explain each structure but do not quiz recall.

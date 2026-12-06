# HLD: News Feed

**Design Target:** Principal Engineer bar — Meta / Twitter / LinkedIn  
**Scale:** 300M DAU, 3B feed requests/day, 100M posts/day, 100M-follower celebrities  
**Framework:** RESHADED

---

## Table of Contents

1. [Requirements](#1-requirements)
2. [Estimation](#2-estimation)
3. [Storage Strategy](#3-storage-strategy)
4. [High-Level Design](#4-high-level-design)
5. [API Contracts](#5-api-contracts)
6. [Detail Deep Dives](#6-detail-deep-dives)
7. [Evaluate — Bottlenecks & Failure Modes](#7-evaluate--bottlenecks--failure-modes)
8. [Distinctive Features](#8-distinctive-features)
9. [Follow-Up Interviewer Questions](#9-follow-up-interviewer-questions)
10. [60-Second Summary](#10-60-second-summary)

---

## 1. Requirements

### Functional

| # | Requirement |
|---|-------------|
| F1 | A user sees a ranked feed of posts from accounts they follow, plus recommended content |
| F2 | Feed supports cursor pagination with stable ordering within a session |
| F3 | New posts appear for followers within seconds (author: immediately) |
| F4 | Users can like, comment, share, and hide posts; hidden content disappears |
| F5 | Deleted or moderated posts disappear from all feeds |
| F6 | Feed mixes content types: text, image, video, long-form, ads |
| F7 | "Why am I seeing this?" explanations for ranking signals |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Feed latency | p99 < 200 ms server time; < 1 s end-to-end |
| NF2 | Availability | 99.99% read; 99.95% write |
| NF3 | Freshness | Followee post visible within 5 s (p99) |
| NF4 | Scale | 300M DAU, 150K feed requests/s peak |
| NF5 | Consistency | Eventual for feeds; read-your-writes for the author |
| NF6 | Cost | Feed serving cost per 1,000 requests < $0.05 |
| NF7 | Fairness | No single creator can monopolize a feed |

### Out of Scope

- Ad targeting and auction mechanics (separate system)
- Direct messaging
- Live video
- Full content moderation policy (only the hook points)

### The Key Insight

The feed is not a database query. It is a **precomputed, ranked, and cached materialized view per user**, with a pull-based fallback for high-fanout accounts. Every design decision follows from that: fanout cost, ranking latency, and cache hit ratio.

---

## 2. Estimation

### Traffic

```
DAU:                 300M
Feed requests/day:   10 per DAU = 3B/day
Average QPS:         34,700
Peak QPS:            150,000 (4.3x)
Posts/day:           100M (1,157/s average, 5,000/s peak)
Read:write:          ~30:1 on feed requests vs posts
```

### Fanout Volume

```
Average follows per user: 200
Feed writes/day (push model): 100M posts × 200 followers = 20B entries/day
Average fanout rate: 231,000 entries/s
Peak fanout rate: ~1M entries/s

With hybrid fanout (celebrities pulled):
  Assume 1% of posts are from accounts > 100K followers, carrying 60% of fanout.
  Push fanout drops to ~8B/day ≈ 93K/s average, ~400K/s peak.
```

### Storage

```
Post body:       100M/day × 1 KB avg = 100 GB/day (text + metadata)
Media:           100M × 400 KB avg = 40 TB/day → S3 + CDN, not in DB
Feed entries:    8B/day × 16B (post_id + score) = 128 GB/day
30-day timeline: ~3.8 TB (Cassandra, RF=3 → 11.4 TB raw)
Redis feed cache: 50M active users × 300 entries × 24B ≈ 360 GB
Social graph:    300M users × 200 follows × 16B ≈ 960 GB
```

### Latency Budget

| Stage | Budget |
|---|---:|
| Auth + request parse | 5 ms |
| Timeline read (Redis) | 5 ms |
| Candidate hydration (500 posts) | 40 ms |
| Feature fetch (parallel) | 30 ms |
| Ranking model inference | 25 ms |
| Response assembly + serialization | 15 ms |
| Network | 50 ms |
| **Server p99** | **~170 ms** |

### Ranking Funnel

```
Candidate generation: 1,000 posts (followees + recommended)
  → light ranker:      300 posts (cheap features, < 5 ms)
    → heavy ranker:    50 posts (full model, ~20 ms)
      → diversity:     20 posts returned per page
```

---

## 3. Storage Strategy

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Posts | Cassandra / DynamoDB | Write-heavy, keyed by post_id, time-ordered per author |
| Media | S3 + CDN | Large objects, immutable, edge-delivered |
| Feed timeline (durable) | Cassandra | Per-user partition, 30-day TTL, high write throughput |
| Feed cache | Redis Cluster | Sorted sets, sub-ms reads, 360 GB working set |
| Social graph | TAO-style graph store (MySQL + Redis) | Follow edges, low-latency neighbor queries |
| Ranking features | Feature store (Redis + offline warehouse) | Online/offline parity |
| Counters (likes, comments) | Redis + Kafka → Cassandra | Approximate is acceptable; exact reconciliation later |
| Search / recommendations | Elasticsearch + vector index | Candidate generation for out-of-network content |

### Data Model

**Cassandra: `posts_by_id`**

```text
PK: post_id (uuid)
Columns: author_id, created_at, text, media_refs, visibility,
         like_count, comment_count, share_count, moderation_state
```

**Cassandra: `posts_by_author`**

```text
PK: (author_id, bucket)      bucket = YYYY-MM of created_at
CK: created_at DESC, post_id
```

Used for profile pages and for the pull path (fetch recent posts from celebrities).

**Cassandra: `feed_timeline`**

```text
PK: user_id
CK: score DESC, post_id
Columns: inserted_at, source (push | pull | recommended)
TTL: 30 days
```

`score` is a time-ordered 64-bit value: `(created_at_ms << 16) | tiebreaker`. It preserves chronological ordering for the unranked fallback and supports stable cursors.

**Redis: `feed:{user_id}`**

```text
ZSET of post_id → score, capped at 300 entries
TTL: 24h, refreshed on read
```

**Redis: `feed_meta:{user_id}`**

```text
Hash: last_fanout_at, last_pull_at, version, muted_authors (bloom filter)
```

### Why Not Only Fanout-on-Write?

| Model | Read cost | Write cost | Freshness | Celebrity behavior |
|---|---|---|---|---|
| Fanout on write (push) | O(page size) | O(followers) per post | Immediate | Write amplification disaster |
| Fanout on read (pull) | O(followees × posts) | O(1) | On request | Fine |
| **Hybrid** | O(page size) + merge | O(followers) for normal users | Seconds | Pull for high-fanout |

At 200 average follows, pure pull means merging 200 timelines per request — 300M × 10 × 200 = 600B lookups/day. Pure push means 20B writes/day and a 100M-follower account generates 100M writes for one post. The hybrid is the only viable answer.

**Celebrity threshold:** accounts with > 100K followers are excluded from push fanout. The threshold is dynamic: it is set so that the largest push fanout is bounded by the fanout worker's per-post budget (100K entries at ~50K/s per worker ≈ 2 seconds). The reader merges pushed entries with a pull of recent posts from followed celebrities.

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
    subgraph Clients
        APP[Mobile / Web]
    end

    subgraph Edge
        GW[API Gateway<br/>auth, rate limit]
        FD[Feed Service<br/>stateless]
    end

    subgraph Write Path
        PS[Post Service]
        K[(Kafka<br/>posts)]
        FW[Fanout Workers]
        SG[(Social Graph<br/>followers)]
        FT[(Cassandra<br/>feed_timeline)]
    end

    subgraph Read Path
        FC[(Redis<br/>feed cache)]
        HY[Hydration Service<br/>posts + media + counters]
        RK[Ranking Service<br/>feature store + model]
        REC[Recommendation Service]
    end

    subgraph Storage
        PDB[(Cassandra<br/>posts)]
        S3[(S3 + CDN<br/>media)]
        FS[(Feature Store)]
    end

    APP --> GW --> FD
    FD --> FC
    FC -->|miss| FT
    FD --> HY --> PDB
    FD --> RK --> FS
    FD --> REC
    FD --> S3
    PS --> PDB
    PS --> K
    K --> FW
    FW --> SG
    FW --> FT
    FW --> FC
```

### Write Flow

```text
1. Author POSTs /v1/posts. Post Service:
   a. Validates text/media, scans media asynchronously, assigns post_id (UUIDv7).
   b. Writes to posts_by_id and posts_by_author.
   c. Publishes {post_id, author_id, created_at} to Kafka `posts`.
   d. Returns 201 immediately (p99 < 150 ms).
2. Fanout worker consumes `posts`:
   a. Looks up author's follower count in the social graph.
   b. If followers ≤ 100K: stream follower IDs in pages of 1,000;
      for each page, batch-write feed_timeline rows and pipeline ZADD
      into Redis for online users only.
   c. If followers > 100K: skip push; mark the author as "pull-eligible"
      in a celebrity cache. Readers merge on demand.
3. Timeline write is idempotent: (user_id, post_id) is the key, so Kafka
   redelivery overwrites the same row.
```

### Read Flow

```text
1. GET /v1/feed?cursor=...&limit=20
2. Feed Service tries Redis ZSET feed:{user_id}:
   - Enough entries (≥ 200) and fresh (< 5 min): use them.
   - Otherwise rebuild from Cassandra feed_timeline (last 300) and
     merge pull-eligible authors' recent posts.
3. Candidate generation: take top 1,000 by score, plus 200 recommended
   candidates from the recommendation service.
4. Hydration: batch-get posts, author profiles, media URLs, counters.
   Parallel fan-out with a 40 ms deadline; missing posts are dropped.
5. Ranking: light ranker reduces 1,200 → 300; heavy ranker scores 300 → 50.
6. Diversity and policy: cap 2 posts per author, inject ads, apply blocks,
   remove moderated/deleted posts.
7. Return 20 items + opaque cursor containing the last score and filters.
```

### Ranking Pipeline

```mermaid
graph LR
    CG[Candidate Generation<br/>1,000 followee + 200 recommended]
    L1[Light Ranker<br/>GBDT, 40 features<br/>< 5 ms]
    L2[Heavy Ranker<br/>DNN, 200 features<br/>~20 ms]
    DV[Diversity + Policy]
    OUT[20 items]

    CG --> L1 --> L2 --> DV --> OUT
```

**Feature families:**

| Family | Examples | Source |
|---|---|---|
| Affinity | Past likes/comments/DMs with author | Feature store, 30-day window |
| Recency | Age of post, decayed score | Computed at request time |
| Engagement velocity | Likes/minute, comments/minute | Streaming counters |
| Content | Media type, length, topic embeddings | Post metadata |
| Author quality | Report rate, follower ratio | Offline aggregates |
| Viewer context | Time of day, device, session depth | Request context |

**Why two rankers:** the heavy model at 1,200 candidates would cost ~60 ms and blow the budget. The light ranker uses cheap features available in a single Redis pipeline; the heavy ranker only sees 300. This is the standard industrial funnel and should be stated explicitly.

---

## 5. API Contracts

### Create Post

```http
POST /v1/posts
Authorization: Bearer <token>
Content-Type: application/json

{
  "text": "Ship notes for the ranking migration",
  "media_ids": ["med_01HX..."],
  "visibility": "followers",
  "reply_to": null
}
```

```json
201 Created
{
  "post_id": "01J8Z4...",
  "author_id": "usr_123",
  "created_at": "2026-12-06T10:00:00.123Z",
  "permalink": "https://social.example/p/01J8Z4"
}
```

### Read Feed

```http
GET /v1/feed?limit=20&cursor=eyJzIjoxNzM...
```

```json
{
  "items": [
    {
      "post_id": "01J8Z4...",
      "author": { "id": "usr_123", "name": "Ada", "avatar_url": "..." },
      "text": "Ship notes...",
      "media": [ { "type": "image", "url": "https://cdn...", "w": 1200, "h": 800 } ],
      "counts": { "likes": 42, "comments": 7, "shares": 3 },
      "ranking": { "score": 0.87, "reason": "followed_recently" },
      "created_at": "2026-12-06T10:00:00Z"
    }
  ],
  "next_cursor": "eyJzIjoxNzM...",
  "refresh_after_ms": 30000
}
```

Errors: `401`, `429`, `503` with `Retry-After` when the ranking service is degraded.

### Mutations

```http
POST   /v1/posts/{post_id}/like
DELETE /v1/posts/{post_id}/like
POST   /v1/posts/{post_id}/hide
DELETE /v1/posts/{post_id}
```

**Cursor design:** the cursor encodes `(last_score, last_post_id, ranking_model_version, muted_authors_hash)`. If the model version changes mid-session, the server falls back to chronological ordering for the remainder of the session rather than mixing incomparable scores.

---

## 6. Detail Deep Dives

### 6.1 Fanout: The Hybrid Model in Detail

**Push path (accounts ≤ 100K followers):**

```text
Kafka topic `posts`, 48 partitions, key = author_id (preserves per-author order)
  → Fanout worker pool (200 workers)
    → Social graph: get_followers(author_id, page_token)
    → filter: inactive > 30 days, blocked, muted
    → batch write 1,000 rows per Cassandra UNLOGGED BATCH
    → Redis pipeline: ZADD feed:{follower} score post_id for online users
    → checkpoint offset every 10 seconds
```

**Fanout cost control:**

| Control | Effect |
|---|---|
| Skip users inactive > 30 days | Removes 40–60% of writes; they rebuild on return |
| Skip users whose cache is cold | Write Cassandra only; Redis fills on next read |
| Cap timeline at 300 entries | Bounds storage; older entries are recomputed on scroll |
| Per-author rate limit | A burst poster is throttled to 1 post/s of fanout; excess queued |
| Backpressure | If Kafka lag > 5 min, drop to "pull for everyone" mode for new posts |

**Celebrity/pull path:**

- A `celebrity:{author_id}` Redis set holds authors above the threshold.
- On read, the Feed Service fetches the last 20 posts from each followed celebrity (batched multi-get), merges by score, and deduplicates against pushed entries.
- A user following 50 celebrities costs 50 multi-gets; batching across users in the same request cohort makes this a single Redis pipeline.
- **Cache the merged result** for 30 seconds keyed by `(user_id, celebrity_set_version)`. A celebrity's new post invalidates only the celebrity's version counter.

**Why not fanout to lists?** Twitter's approach groups followers into lists and fans out to lists, reducing per-follower writes. It helps at extreme scale but adds a layer of indirection and staleness. At 100M posts/day, per-follower writes are affordable; mention list-based fanout as a scaling option if asked about 10× growth.

### 6.2 Ranking: From 1,200 Candidates to 20 Slots

**Candidate generation:**

1. **In-network:** top 1,000 timeline entries by recency and affinity.
2. **Out-of-network:** 200 candidates from two sources — (a) collaborative filtering ("users like you engaged with this"), (b) embedding ANN over post content ("semantic neighbors of your recent likes").
3. **Dedup:** by post_id and by near-duplicate content hash (reposts).
4. **Eligibility:** remove blocked authors, moderated posts, already-seen posts, and expired content.

**Light ranker features (40):** author affinity, recency decay, media type, historical CTR for this viewer×author pair, post length, language match, device. A gradient-boosted tree with 40 features scores 1,200 rows in ~4 ms on a single core. Batch inference across requests to fill CPU.

**Heavy ranker features (200):** adds sequence features (last 20 interactions), topic embeddings, engagement velocity at 1/5/60 minutes, social proof (friends who liked), and content-quality classifiers. A small DNN (~10M parameters) scores 300 rows in ~20 ms on CPU with int8 quantization; GPU is not needed at this scale and adds cost.

**Diversity and policy:**

- Max 2 posts per author per page.
- Max 1 ad per 5 organic posts.
- Deduplicate topics: if 3 posts are about the same event, keep the highest-scoring 2.
- Apply a "seen" filter with a 7-day per-user Bloom filter (sizing in the note below).
- Explanation strings are generated from the top positive feature: `followed_recently`, `popular_in_network`, `similar_to_your_interests`.

> **Sizing note:** a 1% false-positive Bloom filter for 500 seen posts needs ~4.8 bits per item, so ~2.4 Kb ≈ 300 bytes per user. For 300M users that is ~90 GB in Redis — acceptable only for active users. Use a 30-day TTL and allocate to the 50M most active users (15 GB).

**Model freshness:** the heavy ranker is retrained daily, validated on a held-out 1% traffic slice, and deployed behind a kill switch. A model rollback must not invalidate cursors — hence the `model_version` in the cursor.

### 6.3 Cache, Pagination, and Deletion Semantics

**Cache hierarchy:**

```text
Feed Service local LRU (per instance, 10K users, 30s)
  → Redis ZSET feed:{user_id} (300 entries, 24h TTL)
    → Cassandra feed_timeline (30-day TTL)
      → rebuild from posts_by_author for followees
```

**Pagination consistency:** the cursor is a snapshot, not a live query. If new posts arrive between page 1 and page 2, they are not injected above the cursor — this prevents duplicate items and jarring reordering. The client pulls to refresh for new content. `refresh_after_ms` tells the client when a refresh is worthwhile.

**Deletion and moderation:**

| Event | Action |
|---|---|
| Author deletes post | Tombstone in `posts_by_id`; async fanout deletion job removes from Cassandra timelines and Redis for followers |
| Moderator removes post | Same, with higher priority queue and a legal hold flag |
| Author blocked by viewer | Viewer's `muted_authors` Bloom filter updated; filtered at read time (no fanout deletion) |
| Post expires (ephemeral) | TTL on post row; timeline entries filtered by hydration miss |

**The deletion lag problem:** removing a post from 100M timelines is expensive. The pragmatic answer is **read-time filtering**: hydration checks the post's `moderation_state` and drops it. The async deletion job is a storage optimization, not a correctness requirement. This bounds removal latency to one hydration round trip (< 50 ms), which is what users and regulators actually care about.

### 6.4 Read-Your-Writes for the Author

An author who posts expects to see the post at the top of their own feed immediately. Fanout to 200 followers takes seconds; fanout to the author should be synchronous.

**Design:** the Post Service writes a `self_timeline` entry for the author in the same request, before returning 201. The Feed Service merges `self_timeline` at read time with the highest score. If the author's feed is cached, the write-through updates the Redis ZSET directly (and bumps a version to defeat stale local caches).

**Why not rely on fanout?** The author is one of the followers, but the fanout worker may be lagging by minutes under load. The explicit self-write makes the product feel correct without weakening the overall eventual model.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Fanout workers | 400K writes/s peak | Partition by author, autoscale on Kafka lag, pull mode under backlog |
| 2 | Ranking inference | 25 ms × 150K QPS = 3,750 cores | Quantized models, batching, cache scores for 60s |
| 3 | Redis feed cache | 360 GB, hot shards | Shard by user_id, local LRU, cap 300 entries |
| 4 | Hydration | 500 posts × 150K QPS = 75M reads/s | Batch multi-get, request coalescing, CDN for media |
| 5 | Cassandra timeline writes | 8B rows/day | Time-windowed partitions, TTL, compaction tuning |
| 6 | Social graph | Follower pages for 100K accounts | Precomputed follower lists, TAO-style cache |

### Failure Modes

| Failure | Impact | Behavior |
|---|---|---|
| Kafka lag > 5 min | New posts missing from feeds | Switch new posts to pull mode; surface "new posts" banner |
| Ranking service down | No personalized order | Fall back to chronological timeline; log and alert |
| Feature store down | Heavy ranker unavailable | Light ranker only; still serve a reasonable feed |
| Redis cluster loss | Feed reads hit Cassandra | Latency rises from 5 ms to 30 ms; autoscale; rebuild caches gradually |
| Cassandra node loss | Some timelines unavailable | RF=3 quorum reads; hinted handoff; degraded but correct |
| Celebrity post storm | Pull path thundering herd | 30s merged-result cache; per-celebrity request coalescing |
| Moderation backlog | Harmful content remains visible | Read-time filter on `moderation_state`; emergency blocklist |
| Fanout duplicate | Same post twice in feed | Idempotent `(user_id, post_id)` key; dedup at hydration |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Author sees own post | Read-your-writes (synchronous) | Product expectation |
| Follower sees post | Eventual ≤ 5 s | Fanout is async |
| Like count | Eventual, approximate | Redis counter + async reconciliation |
| Delete/moderation | Read-time filter < 50 ms | Correctness at hydration |
| Feed pagination | Snapshot per cursor | Stable UX |

### Degraded Modes

1. **Chronological mode:** if ranking is unavailable, serve the timeline by score. The product still works; engagement drops but availability holds.
2. **In-network only:** if recommendations are down, skip out-of-network candidates. The feed is smaller but valid.
3. **Pull-only mode:** if fanout lags, stop pushing and merge on read for all accounts. Higher read cost, bounded staleness.
4. **Static fallback:** if all personalization fails, serve a cached "top posts in your network" page for 30 seconds. Never return an empty feed to a user with follows.

---

## 8. Distinctive Features

1. **The feed is a materialized view, not a query.** This framing justifies precomputation, caching, and the hybrid fanout.
2. **Fanout threshold is derived from a per-post budget,** not copied from a blog. 100K followers × 50K writes/s/worker ≈ 2 s is the constraint.
3. **Two-stage ranking is a latency budget decision.** The light ranker exists to protect the heavy ranker's p99, not because it is more accurate.
4. **Deletion is enforced at read time.** The asynchronous cleanup is an optimization; correctness lives in hydration.
5. **Cursors are snapshots with a model version.** This prevents the classic "page 2 repeats page 1" bug when the model or timeline changes mid-session.
6. **Inactive users are not fanned out to.** This is the single largest fanout cost reduction and is invisible to users until they return.

---

## 9. Follow-Up Interviewer Questions

**Q1: How would you support 10× the traffic?**  
Three levers, in order: (1) increase the celebrity threshold and push more accounts to pull, trading read cost for write cost; (2) cache rendered feed pages at the edge for logged-out and low-personalization users; (3) shard the fanout pipeline by author and the timeline store by user, then add regions. Ranking is the CPU bottleneck, so quantize and batch before adding GPUs.

**Q2: How do you avoid showing the same post twice across pages?**  
The cursor carries the last `(score, post_id)` and the server filters `score < cursor.score OR (score = cursor.score AND post_id < cursor.post_id)`. New posts above the cursor are intentionally excluded until refresh. Seen-posts Bloom filters are a second layer, not the primary mechanism, because they have false positives.

**Q3: How do you rank a brand-new post with no engagement?**  
Use author-level and content-level priors: historical engagement rate for that author, topic affinity for the viewer, media quality, and an exploration bonus (Thompson sampling). New posts get a small traffic allocation to collect early signals; the heavy ranker's engagement-velocity features take over after ~5 minutes.

**Q4: What is the hardest part of this system?**  
Fanout amplification combined with deletion. A single post can create 100M timeline entries, and a delete must undo them. The answer is to bound fanout (celebrity pull), make writes idempotent, and enforce deletion at read time rather than trying to chase every copy.

**Q5: How do you measure feed quality?**  
Offline: AUC/log-loss on engagement prediction, diversity metrics, and counterfactual evaluation. Online: A/B tests on session time, meaningful interactions (comments, shares), hide/report rate, and unsubscribe rate. Guardrail metrics: p99 latency, error rate, and creator concentration. A ranking change that raises clicks but also raises reports is a regression.

**Q6: How would you handle a national election or breaking news event?**  
Detect velocity spikes in the streaming layer and switch to an event mode: increase the weight of authoritative sources, deduplicate near-identical posts, cap breaking-news posts per feed, and inject a verified information panel. The system must also shed load gracefully — during a spike, serve cached ranked pages and disable expensive out-of-network candidates.

---

## 10. 60-Second Summary

> "A news feed is a per-user materialized view. I'd push fanout for accounts under 100K followers and pull for celebrities, because pure push melts on a 100M-follower post and pure pull means merging 200 timelines per request. The timeline lives in Cassandra with a 30-day TTL and a Redis ZSET for the hot 300 entries. Reads go through a two-stage ranker: 1,200 candidates → 300 with a cheap model → 50 with the heavy model → 20 after diversity. Deletes are enforced at hydration time, not by chasing 100M timeline copies. The hard parts are fanout amplification, ranking latency, and stable pagination — not the schema."

---

**Related:** [URL shortener](url-shortener.md) for cache hierarchy and hot keys, [Ad click aggregator](ad-click-aggregator.md) for streaming counters, [RAG system HLD](../../AI/ai-architecture/rag-system-hld.md) for embedding-based candidate generation.

# HLD: News Feed

> **300M people open the app. Each expects a different feed in 200 ms. One post can touch 100M timelines.**
>
> The hard part is not storing posts. It is fanning them out, ranking 1,200 candidates inside the latency budget, and making a delete visible everywhere without chasing 100M copies.

**Scale:** 300M DAU · 3B feed requests/day · 100M posts/day · 100M-follower celebrities<br>
**Target:** Principal / Staff Engineer — Meta, Twitter, LinkedIn<br>
**Framework:** RESHADED · **Scope:** publish, fanout, rank, paginate, delete<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Cassandra](../../technologies/cassandra/README.md) · [Redis](../../technologies/redis/README.md) · [Kafka](../../technologies/kafka/README.md) · [Elasticsearch](../../technologies/elasticsearch/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the write and read paths |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend fanout, ranking, and deletion under follow-ups |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Interview simulator
- [ ] Flashcards

> [!TIP]
> The page is layered on purpose. You do not need to read all of it to get value. Start at the speed that matches your time.

---

## The 30-Second Version

**Problem.** A feed is a per-user, ranked, paginated view over a constantly changing graph. At 300M DAU and 150K requests/s peak, you cannot merge 200 followee timelines per request, and you cannot push one celebrity post to 100M followers.

**Solution.** Treat the feed as a **materialized view**. Push fanout for normal accounts, pull recent posts for celebrities, cache the hot 300 entries per user in Redis, and rank through a two-stage funnel: 1,200 candidates → 300 → 50 → 20.

**Hardest part.** Deletion and moderation. A single post can create 100M timeline entries; removing it from every copy is the wrong correctness mechanism.

**One sentence.** *Precompute the feed, hybridize the fanout, rank in stages, and enforce deletion at read time.*

> [!IMPORTANT]
> The feed is not a database query. It is a precomputed, ranked, and cached materialized view per user, with a pull-based fallback for high-fanout accounts. Every decision follows from that.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Feed requests | **3B/day → 150K/s peak** | Sizes the read path, cache, and ranking fleet |
| Posts | **100M/day → 5K/s peak** | Sizes post storage and fanout ingress |
| Push fanout | **8B entries/day ≈ 93K/s avg, 400K/s peak** | The write-amplification budget after hybrid fanout |
| Redis feed cache | **360 GB** for 50M active users | The hot working set that keeps reads off Cassandra |
| Server p99 | **~170 ms** | The budget that forces the two-stage ranker |

---

## The Big Picture

```mermaid
flowchart LR
    U[Client] --> F[Feed service]
    F --> R[(Redis<br/>hot 300)]
    R -->|miss| T[(Cassandra<br/>timeline)]
    F --> K[Ranking service]
    P[Post service<br/>+ Kafka] --> W[Fanout workers]
    W --> T
    W -.->|warm| R

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class U client
    class P,W write
    class R,T storage
    class F,K read
```

**Reads flow left to right through the cache; writes flow through Kafka and fanout.** The two paths meet only at the timeline store. The fanout workers warm Redis for online users but never block the author's publish.

### Follow One Feed Request

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | Client calls `GET /v1/feed?limit=20` | Mobile / web |
| **T+5 ms** | Auth and request parse complete | API gateway |
| **T+10 ms** | Read the top 300 entries from `feed:{user_id}` | Redis |
| **T+15 ms** | Candidate generation: 1,000 in-network + 200 recommended | Feed service |
| **T+55 ms** | Hydrate 500 posts, authors, media, counters in parallel | Hydration service |
| **T+60 ms** | Light ranker scores 1,200 → 300 in under 5 ms | Ranking service |
| **T+90 ms** | Fetch 200 features for 300 candidates | Feature store |
| **T+115 ms** | Heavy ranker scores 300 → 50 in about 25 ms | Ranking service |
| **T+125 ms** | Diversity and policy reduce 50 → 20 | Feed service |
| **T+140 ms** | Assemble and serialize the response | Feed service |
| **T+170 ms** | p99 server time reached; network adds up to 50 ms | Edge |

> [!TIP]
> If you can narrate this table from memory, you understand the architecture. The feed is a cache read followed by a funnel, not a query over the social graph.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Fanout amplification** | "Push every post to every follower" | Hybrid fanout: push below 100K followers, pull above; threshold derived from a 2-second per-post budget |
| 2 | **Ranking inside 200 ms** | "Score 1,200 candidates with the heavy model" | Two-stage funnel: cheap GBDT on 1,200, heavy DNN on 300, diversity on 50 |
| 3 | **Deletion across 100M timelines** | "Delete the post from every copy" | Read-time filter at hydration; asynchronous cleanup is a storage optimization, not correctness |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can separate the **publish SLA** (author sees own post immediately), the **fanout SLA** (followers see it within 5 seconds), and the **read SLA** (p99 < 200 ms). Candidates who use one consistency model for all three either overpay or break the product.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is pure fanout-on-write wrong at this scale?</summary>

A 100M-follower account generates 100M timeline writes for one post. At 100M posts/day and 200 average followers, pure push is 20B entries/day, with a peak near 1M entries/s. The write amplification melts the fanout tier and makes a celebrity post a self-inflicted outage.

</details>

<details>
<summary>Why is pure fanout-on-read wrong?</summary>

It requires merging about 200 followee timelines per request. At 3B feed requests/day, that is roughly 600B lookups/day. The read path becomes a distributed merge over the social graph, and the p99 depends on the slowest followee shard.

</details>

<details>
<summary>What is the one framing that unlocks the design?</summary>

**The feed is a materialized view.** Once you accept that, precomputation, caching, hybrid fanout, and read-time deletion all become consequences rather than separate tricks.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand what is being asked, what it costs, and why the storage layer is split.

### 1.1 Requirements: Separate the Read and Write SLAs

**Functional**

| # | Requirement |
|---|---|
| F1 | A user sees a ranked feed of posts from accounts they follow, plus recommended content |
| F2 | Feed supports cursor pagination with stable ordering within a session |
| F3 | New posts appear for followers within seconds; the author sees them immediately |
| F4 | Users can like, comment, share, and hide posts; hidden content disappears |
| F5 | Deleted or moderated posts disappear from all feeds |
| F6 | Feed mixes text, image, video, long-form, and ads |
| F7 | "Why am I seeing this?" explanations for ranking signals |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Feed latency | p99 < 200 ms server; < 1 s end-to-end |
| NF2 | Availability | 99.99% read; 99.95% write |
| NF3 | Freshness | Followee post visible within 5 s (p99) |
| NF4 | Scale | 300M DAU, 150K feed requests/s peak |
| NF5 | Consistency | Eventual for feeds; read-your-writes for the author |
| NF6 | Cost | Serving cost per 1,000 requests < $0.05 |
| NF7 | Fairness | No single creator can monopolize a feed |

**Out of scope:** ad targeting and auction mechanics, direct messaging, live video, and full moderation policy. The design keeps hook points for each.

> [!NOTE]
> **Interview lens:** Say explicitly that the author's read-your-writes is synchronous, the follower's freshness is asynchronous, and the ranking model may change mid-session. These are three different consistency contracts.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| Feed requests/day | 300M DAU × 10 | **3B/day** |
| Average feed QPS | 3B / 86,400 | **~34,700/s** |
| Peak feed QPS | 4.3× average | **150,000/s** |
| Posts/day | Stated | **100M/day** |
| Average post rate | 100M / 86,400 | **~1,157/s** |
| Peak post rate | 4.3× average | **5,000/s** |
| Read:write ratio | 3B / 100M | **~30:1** |

**Fanout**

| Quantity | Calculation | Result |
|---|---|---:|
| Average follows | Stated | **200** |
| Pure-push entries/day | 100M × 200 | **20B/day** |
| Pure-push average rate | 20B / 86,400 | **~231,000/s** |
| Pure-push peak | 4.3× average | **~1M/s** |
| Hybrid push entries/day | 20B × 40% | **8B/day** |
| Hybrid average rate | 8B / 86,400 | **~93,000/s** |
| Hybrid peak | 4.3× average | **~400,000/s** |

**Storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Post bodies | 100M × 1 KB | **100 GB/day** |
| Media | 100M × 400 KB | **40 TB/day** → S3 + CDN |
| Feed entries | 8B × 16 B | **128 GB/day** |
| 30-day timeline | 128 GB × 30 | **~3.8 TB** |
| Cassandra raw (RF=3) | 3.8 TB × 3 | **~11.4 TB** |
| Redis feed cache | 50M × 300 × 24 B | **~360 GB** |
| Social graph | 300M × 200 × 16 B | **~960 GB** |

**Latency budget**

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

**Ranking funnel**

```text
Candidate generation: 1,000 posts (followees + recommended)
  → light ranker:      300 posts (cheap features, < 5 ms)
    → heavy ranker:    50 posts (full model, ~20 ms)
      → diversity:     20 posts returned per page
```

<details>
<summary>Show the fanout and storage derivations</summary>

**Why hybrid fanout saves 60% of writes**

```text
Assume 1% of posts come from accounts above 100K followers.
Those posts carry 60% of all fanout.
Pure push:  20B entries/day
Hybrid:     20B × (1 - 0.60) = 8B entries/day
Average:    8B / 86,400 ≈ 92,600/s
Peak:       4.3× average ≈ 400,000/s
```

**Why the timeline is 3.8 TB, not 20B entries × 16 B**

The 20B/day figure is the pure-push write rate before hybrid fanout. After hybrid fanout, the durable timeline receives about 8B entries/day. Each entry is a post ID plus a 64-bit score, about 16 B before Cassandra overhead.

```text
8B × 16 B = 128 GB/day
128 GB × 30 days = 3.84 TB logical
3.84 TB × 3 replicas = 11.5 TB raw
```

**Why Redis holds 360 GB, not 3.8 TB**

Only the 50M most active users get a warm Redis ZSET. Each ZSET is capped at 300 entries.

```text
50M users × 300 entries × 24 B ≈ 360 GB
```

The remaining users rebuild from Cassandra on demand.

</details>

> [!TIP]
> **Anchor:** 3B feed requests/day is about **34,700/s** average and **150K/s** peak. Every cache, ranking, and fanout decision should be traced back to that peak.

### 1.3 The Key Choice: Hybrid Fanout and Split Storage

| Model | Read cost | Write cost | Freshness | Celebrity behavior |
|---|---|---|---|---|
| Fanout on write (push) | O(page size) | O(followers) per post | Immediate | Write-amplification disaster |
| Fanout on read (pull) | O(followees × posts) | O(1) | On request | Fine |
| **Hybrid** | O(page size) + merge | O(followers) for normal users | Seconds | Pull for high-fanout |

At 200 average follows, pure pull means merging 200 timelines per request — about 600B lookups/day. Pure push means 20B writes/day and a 100M-follower account generates 100M writes for one post. The hybrid is the only viable answer.

**Celebrity threshold:** accounts above **100K followers** are excluded from push fanout. The threshold is derived, not copied: 100K entries at ~50K writes/s per worker is about **2 seconds** per post. The reader merges pushed entries with a pull of recent posts from followed celebrities.

| Layer | Technology | Why |
|---|---|---|
| Posts | Cassandra / DynamoDB | Write-heavy, keyed by `post_id`, time-ordered per author |
| Media | S3 + CDN | Large immutable objects, edge-delivered |
| Feed timeline (durable) | Cassandra | Per-user partition, 30-day TTL, high write throughput |
| Feed cache | Redis Cluster | Sorted sets, sub-millisecond reads, 360 GB working set |
| Social graph | TAO-style graph store (MySQL + Redis) | Follow edges, low-latency neighbor queries |
| Ranking features | Feature store (Redis + offline warehouse) | Online/offline parity |
| Counters | Redis + Kafka → Cassandra | Approximate is acceptable; reconcile later |
| Search / recommendations | Elasticsearch + vector index | Out-of-network candidate generation |

<details>
<summary>Show the data model</summary>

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

Used for profile pages and for the pull path that fetches recent posts from celebrities.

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

</details>

> [!IMPORTANT]
> The threshold is a **capacity decision**, not a product rule. If the fanout worker budget changes, the threshold moves. That is why the design states the derivation instead of treating 100K as a magic number.

### Checkpoint 2 — The Math

<details>
<summary>Why does hybrid fanout cut writes by 60% while only excluding 1% of posts?</summary>

Because fanout is heavy-tailed. A small number of high-follower accounts generate most of the timeline writes. Excluding the top 1% of posts by fanout removes about 60% of the entries, dropping pure push from 20B/day to 8B/day.

</details>

<details>
<summary>Why is the 30-day timeline only 3.8 TB when the daily fanout is 8B entries?</summary>

Each timeline entry is compact: a post ID plus a 64-bit score, about 16 B before overhead. 8B × 16 B is 128 GB/day, and 30 days is 3.8 TB logical. Cassandra replication raises the raw footprint to about 11.4 TB.

</details>

<details>
<summary>Why does the latency budget force a two-stage ranker?</summary>

The heavy model at 1,200 candidates would cost about 60 ms, which alone consumes more than a third of the 170 ms server budget and leaves no room for hydration, features, or assembly. The light ranker reduces the heavy model's input to 300 for under 5 ms.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the write path and the read path, and know why each component is there.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Clients
        APP[Mobile / Web]
    end

    subgraph Edge
        GW[API Gateway<br/>auth, rate limit]
        FD[Feed Service<br/>stateless]
    end

    subgraph Write
        PS[Post Service]
        K[(Kafka<br/>posts)]
        FW[Fanout Workers]
        SG[(Social Graph<br/>followers)]
        FT[(Cassandra<br/>feed_timeline)]
    end

    subgraph Read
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

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class APP,GW client
    class PS,K,FW write
    class SG,FT,FC,PDB,S3,FS storage
    class FD,HY,RK,REC read
```

**The write path is the bottom-left loop; the read path is the top-right funnel.** They share Cassandra but never share a request. The fanout workers are asynchronous, so a slow follower lookup cannot delay the author's `201`.

### 2.2 Write Path: Post Once, Fan Out Asynchronously

| Step | What happens | Why | Latency |
|---|---|---|---|
| 1 | Author `POST /v1/posts` with text, media IDs, visibility | — | — |
| 2 | Validate text and media; assign `post_id` (UUIDv7) | Time-ordered IDs improve locality | ~5 ms |
| 3 | Write `posts_by_id` and `posts_by_author` | Durable source of truth | ~20 ms |
| 4 | Write a synchronous `self_timeline` entry for the author | Read-your-writes | ~5 ms |
| 5 | Publish `{post_id, author_id, created_at}` to Kafka `posts` | Decouple fanout from publish | ~5 ms |
| 6 | Return `201` immediately | The author should not wait for 200 followers | p99 < 150 ms |
| 7 | Fanout worker looks up follower count | Decide push vs pull | async |
| 8 | If followers ≤ 100K: stream follower pages, batch-write timelines, warm Redis for online users | Bounded fanout | async |
| 9 | If followers > 100K: skip push; mark author pull-eligible | Avoid 100M writes | async |

> [!IMPORTANT]
> The publish path and the fanout path have different SLAs. The author gets a `201` in under 150 ms; followers get the post within 5 seconds. Conflating the two makes every publish wait on the slowest follower shard.

### 2.3 Read Path: 1,200 Candidates to 20 Slots

| Step | What happens | Why |
|---|---|---|
| 1 | `GET /v1/feed?cursor=...&limit=20` | — |
| 2 | Read Redis `feed:{user_id}` | Sub-millisecond hot path |
| 3 | If fewer than 200 entries or older than 5 min: rebuild last 300 from Cassandra and merge pull-eligible authors | Keep the cache warm and fresh |
| 4 | Candidate generation: top 1,000 by score + 200 recommended | Mix in-network and out-of-network |
| 5 | Hydrate posts, authors, media, counters in parallel with a 40 ms deadline | Missing posts are dropped, not retried |
| 6 | Light ranker: 1,200 → 300 | Protect the heavy ranker's p99 |
| 7 | Heavy ranker: 300 → 50 | Personalized ordering |
| 8 | Diversity and policy: max 2 posts per author, 1 ad per 5 organic, remove blocked or moderated | Protect the user experience |
| 9 | Return 20 items plus an opaque cursor | Stable pagination |

**Ranking pipeline**

```mermaid
flowchart LR
    CG[Candidate generation<br/>1,000 followee + 200 recommended]
    L1[Light ranker<br/>GBDT, 40 features<br/>< 5 ms]
    L2[Heavy ranker<br/>DNN, 200 features<br/>~20 ms]
    DV[Diversity + policy]
    OUT[20 items]

    CG --> L1 --> L2 --> DV --> OUT

    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1

    class CG,L1,L2,DV read
    class OUT client
```

> [!TIP]
> The light ranker exists to protect the heavy ranker's latency, not because it is more accurate. If you can say that sentence, you understand the funnel.

### 2.4 APIs

#### Create post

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

**Response:** `201 Created` with `post_id`, `author_id`, `created_at`, and `permalink`.
**Errors:** `400` invalid text or media, `401` unauthenticated, `413` payload too large, `429` rate limited, `503` with `Retry-After` when the post store is degraded.

#### Read feed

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

**Errors:** `401`, `429`, and `503` with `Retry-After` when the ranking service is degraded. A degraded feed falls back to chronological order rather than returning an empty page.

#### Mutations

```http
POST   /v1/posts/{post_id}/like
DELETE /v1/posts/{post_id}/like
POST   /v1/posts/{post_id}/hide
DELETE /v1/posts/{post_id}
```

**Cursor design:** the cursor encodes `(last_score, last_post_id, ranking_model_version, muted_authors_hash)`. If the model version changes mid-session, the server falls back to chronological ordering for the remainder of the session rather than mixing incomparable scores.

<details>
<summary>Show the cursor and pagination contract</summary>

```text
cursor = base64url({
  "s": 1733486400123,          // last score
  "p": "01J8Z4...",            // last post_id, tiebreaker
  "m": "rank-2026-12-06",      // model version
  "h": "a1b2c3",               // muted-authors hash
  "f": ["seen:7d"]             // active filters
})
```

The server returns items with `score < s OR (score = s AND post_id < p)`. New posts above the cursor are intentionally excluded until the client refreshes. This prevents duplicates and jarring reordering.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the write path from memory. Where does the author's read-your-writes come from?</summary>

Author → Post Service → `posts_by_id` + `posts_by_author` + synchronous `self_timeline` → Kafka → fanout workers → follower timelines.

The author's read-your-writes comes from the synchronous `self_timeline` write, not from waiting for fanout. The Feed Service merges `self_timeline` at read time with the highest score.

</details>

<details>
<summary>Why does the read path hydrate only 500 posts when candidate generation produces 1,200?</summary>

The 1,200 candidates are IDs. Hydrating every post body, author, media manifest, and counter would blow the 40 ms hydration budget. The service hydrates the top 500 by timeline score, enough to feed the light ranker's 300 survivors and the heavy ranker's 50, and drops candidates that miss the deadline.

</details>

<details>
<summary>Why does the feed fall back to chronological order when ranking is down?</summary>

Because availability is more important than personalization. A chronological timeline is still a valid product; an empty or erroring feed is not. The fallback uses the 64-bit `score` already stored in the timeline, so it adds no new dependency.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is one of the three hard problems, plus caching, pagination, and deletion.

### 3.1 Hybrid Fanout: Push, Pull, and the 100K Threshold

**Push path (accounts ≤ 100K followers):**

```text
Kafka topic `posts`, 48 partitions, key = author_id (preserves per-author order)
  → Fanout worker pool (200 workers)
    → Social graph: get_followers(author_id, page_token)
    → Filter: inactive > 30 days, blocked, muted
    → Batch write 1,000 rows per Cassandra UNLOGGED BATCH
    → Redis pipeline: ZADD feed:{follower} score post_id for online users
    → Checkpoint offset every 10 seconds
```

**Fanout cost controls:**

| Control | Effect |
|---|---|
| Skip users inactive > 30 days | Removes 40–60% of writes; they rebuild on return |
| Skip users whose cache is cold | Write Cassandra only; Redis fills on next read |
| Cap timeline at 300 entries | Bounds storage; older entries are recomputed on scroll |
| Per-author rate limit | A burst poster is throttled to 1 post/s of fanout; excess queued |
| Backpressure | If Kafka lag > 5 min, switch new posts to pull-for-everyone mode |

**Celebrity pull path:**

- A `celebrity:{author_id}` Redis set holds authors above the threshold.
- On read, the Feed Service fetches the last 20 posts from each followed celebrity, merges by score, and deduplicates against pushed entries.
- A user following 50 celebrities costs 50 multi-gets; batching across users in the same request cohort turns this into one Redis pipeline.
- **Cache the merged result for 30 seconds** keyed by `(user_id, celebrity_set_version)`. A celebrity's new post invalidates only that celebrity's version counter.

**Why not fanout to lists?** Twitter's approach groups followers into lists and fans out to lists, reducing per-follower writes. It helps at extreme scale but adds indirection and staleness. At 100M posts/day, per-follower writes are affordable; mention list-based fanout as a 10× option if asked.

> [!WARNING]
> Salting the fanout key is not a fix for a celebrity post. The write amplification is per follower, not per partition. The only real fixes are pull for high-fanout accounts, list-based fanout, or bounding the audience.

### 3.2 Ranking: From 1,200 Candidates to 20 Slots

**Candidate generation:**

1. **In-network:** top 1,000 timeline entries by recency and affinity.
2. **Out-of-network:** 200 candidates from collaborative filtering and embedding ANN over post content.
3. **Dedup:** by `post_id` and by near-duplicate content hash for reposts.
4. **Eligibility:** remove blocked authors, moderated posts, already-seen posts, and expired content.

**Feature families:**

| Family | Examples | Source |
|---|---|---|
| Affinity | Past likes, comments, DMs with author | Feature store, 30-day window |
| Recency | Age of post, decayed score | Computed at request time |
| Engagement velocity | Likes/minute, comments/minute | Streaming counters |
| Content | Media type, length, topic embeddings | Post metadata |
| Author quality | Report rate, follower ratio | Offline aggregates |
| Viewer context | Time of day, device, session depth | Request context |

**Light ranker (40 features):** author affinity, recency decay, media type, historical CTR for this viewer × author pair, post length, language match, and device. A gradient-boosted tree scores 1,200 rows in about 4 ms on a single core. Batch inference across requests fills the CPU.

**Heavy ranker (200 features):** adds sequence features (last 20 interactions), topic embeddings, engagement velocity at 1/5/60 minutes, social proof (friends who liked), and content-quality classifiers. A small DNN (~10M parameters) scores 300 rows in about 20 ms on CPU with int8 quantization. GPU is not needed at this scale and adds cost.

**Diversity and policy:**

- Max 2 posts per author per page.
- Max 1 ad per 5 organic posts.
- Deduplicate topics: if 3 posts cover the same event, keep the highest-scoring 2.
- Apply a seen filter with a 7-day per-user Bloom filter.
- Explanation strings come from the top positive feature: `followed_recently`, `popular_in_network`, `similar_to_your_interests`.

> **Sizing note:** a 1% false-positive Bloom filter for 500 seen posts needs ~4.8 bits per item, so ~2.4 Kb ≈ 300 bytes per user. For 300M users that is ~90 GB in Redis — acceptable only for active users. Use a 30-day TTL and allocate to the 50M most active users (15 GB).

**Model freshness:** the heavy ranker is retrained daily, validated on a held-out 1% traffic slice, and deployed behind a kill switch. A model rollback must not invalidate cursors, hence the `model_version` in the cursor.

> [!NOTE]
> **Interview lens:** The two-stage ranker is a latency-budget decision. If the interviewer asks why not use the heavy model everywhere, the answer is 60 ms versus 25 ms on 1,200 versus 300 candidates, not "the light model is good enough."

### 3.3 Cache, Pagination, and Deletion

**Cache hierarchy:**

```text
Feed Service local LRU (per instance, 10K users, 30 s)
  → Redis ZSET feed:{user_id} (300 entries, 24 h TTL)
    → Cassandra feed_timeline (30-day TTL)
      → rebuild from posts_by_author for followees
```

**Pagination consistency:** the cursor is a snapshot, not a live query. If new posts arrive between page 1 and page 2, they are not injected above the cursor. This prevents duplicate items and jarring reordering. The client pulls to refresh for new content, and `refresh_after_ms` tells it when a refresh is worthwhile.

**Deletion and moderation:**

| Event | Action |
|---|---|
| Author deletes post | Tombstone in `posts_by_id`; async fanout deletion removes it from Cassandra timelines and Redis |
| Moderator removes post | Same, with a higher-priority queue and a legal hold flag |
| Author blocked by viewer | Viewer's `muted_authors` Bloom filter updated; filtered at read time, no fanout deletion |
| Post expires (ephemeral) | TTL on the post row; timeline entries filtered by a hydration miss |

**The deletion lag problem:** removing a post from 100M timelines is expensive. The pragmatic answer is **read-time filtering**: hydration checks the post's `moderation_state` and drops it. The async deletion job is a storage optimization, not a correctness requirement. This bounds removal latency to one hydration round trip (< 50 ms), which is what users and regulators actually care about.

> [!IMPORTANT]
> Do not promise "delete from every timeline in 5 seconds." Promise "invisible at read time in under 50 ms, physically removed asynchronously." The first is achievable; the second is not at this fanout.

### 3.4 Read-Your-Writes for the Author

An author who posts expects to see the post at the top of their own feed immediately. Fanout to 200 followers takes seconds; fanout to the author should be synchronous.

**Design:** the Post Service writes a `self_timeline` entry for the author in the same request, before returning `201`. The Feed Service merges `self_timeline` at read time with the highest score. If the author's feed is cached, the write-through updates the Redis ZSET directly and bumps a version to defeat stale local caches.

**Why not rely on fanout?** The author is one of the followers, but the fanout worker may be lagging by minutes under load. The explicit self-write makes the product feel correct without weakening the overall eventual model.

### 3.5 Breaking News and Event Mode

A national election or a breaking-news event produces a velocity spike that looks like an attack: many authors post near-identical content, and every feed wants it at once.

**Event mode:**

1. Detect the spike in the streaming layer by post velocity and duplicate-content rate.
2. Increase the weight of authoritative sources and verified accounts.
3. Deduplicate near-identical posts by content hash and topic embedding.
4. Cap breaking-news posts per feed, and inject a verified information panel.
5. Shed load gracefully: serve cached ranked pages and disable expensive out-of-network candidates.

> [!CAUTION]
> Without event mode, the recommendation system amplifies the loudest content and the ranking fleet melts at exactly the moment users need it most. The degraded mode must be designed before the event, not during it.

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why is 100K followers the push/pull boundary?</summary>

It is derived from the fanout worker budget: 100K entries at ~50K writes/s per worker is about 2 seconds per post. Above that, a single post occupies a worker long enough to threaten the freshness SLA, so those authors move to the pull path. The threshold moves if the worker budget changes.

</details>

<details>
<summary>A celebrity with 50M followers posts. Walk through what happens.</summary>

The Post Service writes the post and publishes to Kafka. The fanout worker sees the follower count above 100K and skips push, marking the author pull-eligible in the celebrity cache. On each reader's next feed request, the Feed Service fetches the last 20 posts from that celebrity, merges them with the pushed timeline by score, deduplicates, and caches the merged result for 30 seconds. The celebrity's new post invalidates only that celebrity's version counter.

</details>

<details>
<summary>Why is read-time deletion the correct mechanism, not asynchronous cleanup?</summary>

Asynchronous cleanup cannot bound the visibility window when a post is replicated into 100M timelines; it can only reduce storage over time. Read-time filtering at hydration checks `moderation_state` on the source post and drops it in under 50 ms. The cleanup job remains useful, but it is an optimization.

</details>

<details>
<summary>How does the cursor prevent duplicate posts across pages?</summary>

The cursor carries the last `(score, post_id)` and the server returns only items ordered after it. New posts above the cursor are intentionally excluded until the client refreshes. Seen-post Bloom filters are a second layer, not the primary mechanism, because they have false positives.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Fanout workers | 400K writes/s peak | Partition by author, autoscale on Kafka lag, pull mode under backlog |
| 2 | Ranking inference | 25 ms × 150K QPS = 3,750 cores | Quantized models, batching, cache scores for 60 s |
| 3 | Redis feed cache | 360 GB, hot shards | Shard by `user_id`, local LRU, cap 300 entries |
| 4 | Hydration | 500 posts × 150K QPS = 75M reads/s | Batch multi-get, request coalescing, CDN for media |
| 5 | Cassandra timeline writes | 8B rows/day | Time-windowed partitions, TTL, compaction tuning |
| 6 | Social graph | Follower pages for 100K accounts | Precomputed follower lists, TAO-style cache |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Kafka lag > 5 min | New posts missing from feeds | Consumer lag | Switch new posts to pull mode; surface a "new posts" banner | A banner, not a broken feed |
| Ranking service down | No personalized order | 5xx / latency | Fall back to chronological timeline; alert | A valid but less relevant feed |
| Feature store down | Heavy ranker unavailable | Feature fetch errors | Light ranker only | Less personalized, still working |
| Redis cluster loss | Feed reads hit Cassandra | Cache miss rate | Latency rises from 5 ms to 30 ms; autoscale; rebuild gradually | Slower feed |
| Cassandra node loss | Some timelines unavailable | Read timeouts | RF=3 quorum reads; hinted handoff | Degraded but correct |
| Celebrity post storm | Pull path thundering herd | Per-celebrity QPS | 30 s merged-result cache; request coalescing | A short delay, no outage |
| Moderation backlog | Harmful content remains visible | Queue depth | Read-time filter on `moderation_state`; emergency blocklist | Less harmful content, not perfect |
| Fanout duplicate | Same post twice in feed | Duplicate rate | Idempotent `(user_id, post_id)` key; dedup at hydration | No visible duplicate |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Author sees own post | Read-your-writes (synchronous) | Product expectation |
| Follower sees post | Eventual ≤ 5 s | Fanout is asynchronous |
| Like count | Eventual, approximate | Redis counter plus async reconciliation |
| Delete / moderation | Read-time filter < 50 ms | Correctness at hydration |
| Feed pagination | Snapshot per cursor | Stable user experience |

### Degraded Modes

1. **Chronological mode:** if ranking is unavailable, serve the timeline by score. Engagement drops; availability holds.
2. **In-network only:** if recommendations are down, skip out-of-network candidates. The feed is smaller but valid.
3. **Pull-only mode:** if fanout lags, stop pushing and merge on read for all accounts. Higher read cost, bounded staleness.
4. **Static fallback:** if all personalization fails, serve a cached "top posts in your network" page for 30 seconds. Never return an empty feed to a user with follows.

---

## At 10× Scale

At 3B DAU and 30B feed requests/day:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Fanout workers | 80B entries/day, ~4M/s peak | Raise the celebrity threshold; list-based fanout; regional cells |
| Ranking CPU | 25 ms × 1.5M QPS ≈ 37,500 cores | Quantize harder, batch across requests, cache scores for 60 s |
| Redis feed cache | 3.6 TB working set | Shard by region and user cohort; tiered cache |
| Cassandra timelines | 80B rows/day | Time-windowed partitions, aggressive TTL, colder storage |
| Hydration | 750M reads/s | Request coalescing, local post cache, CDN for media |
| Social graph | 9.6 TB | Precomputed follower lists; regional graph replicas |
| Event spikes | Ranking and fanout saturate together | Event mode, cached ranked pages, load shedding |

> [!IMPORTANT]
> At 10×, the first bottleneck is **fanout write amplification**, not storage. The second is **ranking CPU**. Principal candidates name the write-amplification limit before they add machines.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Pure fanout-on-write | A celebrity post creates 100M writes | Hybrid fanout with a derived threshold |
| Pure fanout-on-read | 200 timeline merges per request | Precompute the timeline; pull only celebrities |
| One ranking model for all candidates | 60 ms on 1,200 candidates blows the budget | Two-stage funnel |
| Delete from every timeline synchronously | 100M copies, unbounded latency | Read-time filter; async cleanup |
| Trust the cursor as a live query | Page 2 repeats or skips items | Snapshot cursor with score, post ID, and model version |
| Cache every user's feed | 300M × 300 entries is too large | Cache the 50M most active; rebuild the rest |
| Rely on fanout for the author's own post | Fanout lag makes the product feel broken | Synchronous `self_timeline` write |
| Ignore inactive users | 40–60% of fanout writes are wasted | Skip users inactive > 30 days |

### Spot the Mistake

> A candidate stores the feed as a live query over `posts_by_author` for every followee and adds Redis in front of it. What breaks at 150K QPS?

<details>
<summary>Answer</summary>

The query still merges about 200 followee timelines per request. Redis only caches the result; it does not remove the fan-in cost on a miss or a cold user. At 150K QPS and 3B requests/day, the tail of cold users produces a read amplification that Cassandra cannot absorb. The fix is to materialize the timeline on write and reserve pull for high-fanout accounts.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Hybrid fanout | Pure push or pure pull | Bounds both write amplification and read fan-in | The graph becomes uniform and small |
| 100K follower threshold | Fixed blog number | Derived from a 2-second per-post worker budget | Worker throughput or freshness SLA changes |
| Cassandra for timelines | Redis only | Durable, 30-day TTL, high write throughput | The entire corpus fits in memory |
| Two-stage ranking | Heavy model on all candidates | Protects the 170 ms p99 | The heavy model gets 10× cheaper |
| Read-time deletion | Synchronous fanout deletion | Bounds visibility to < 50 ms | Regulatory rules require physical erasure immediately |
| Cursor snapshot + model version | Offset pagination | Stable UX across model changes | The feed becomes chronological only |
| Synchronous `self_timeline` | Wait for fanout | Author read-your-writes | Fanout becomes sub-second everywhere |
| 30 s merged celebrity cache | No cache | Prevents thundering herd on a viral post | Freshness for celebrities must be < 1 s |
| Skip inactive users | Fan out to everyone | Removes 40–60% of writes | Storage becomes free |
| Bloom filter for seen posts | Exact set per user | 300 bytes/user vs kilobytes | False positives become unacceptable |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and scale | Do you separate publish, fanout, and read SLAs? |
| 5–10 | Estimate QPS, fanout, storage | Can you do the 20B → 8B fanout math? |
| 10–20 | Draw the write and read paths | Is fanout asynchronous? Is the author's post synchronous? |
| 20–30 | Deep dive: hybrid fanout | Do you derive the celebrity threshold? |
| 30–38 | Deep dive: ranking and pagination | Can you defend the funnel and the cursor? |
| 38–43 | Failure modes, deletion, event mode | Do you know what the user sees? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses scale | States QPS and SLAs | Separates publish, fanout, read, and deletion |
| Design | Boxes without flows | Correct write/read paths | Explains why each component exists |
| Depth | Pure push or pull | Hybrid fanout | Derives the threshold, handles deletion and events |
| Communication | Jumps to tools | Structured | Leads with "materialized view" and returns to it |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "The feed is a per-user materialized view. Three SLAs: author < 150 ms, follower < 5 s, read < 200 ms."
2. **Scale:** 300M DAU, 3B requests/day ≈ 34,700/s, 150K/s peak; 100M posts/day ≈ 1,157/s, 5K/s peak.
3. **Fanout:** 20B entries/day pure push. Hybrid removes 60% → 8B/day, ~400K/s peak.
4. **Threshold:** 100K followers at ~50K writes/s per worker ≈ 2 s per post.
5. **Storage:** Cassandra timeline 30-day TTL; Redis ZSET 300 entries; 360 GB for 50M active users.
6. **Ranking:** 1,200 → 300 light → 50 heavy → 20 diverse, inside a 170 ms server budget.
7. **Deletion:** read-time filter at hydration < 50 ms; async cleanup is storage hygiene.
8. **Pagination:** cursor snapshot with score, post ID, and model version.
9. **Failure:** ranking down → chronological; Kafka lag → pull mode; Redis loss → Cassandra.
10. **Close:** "Precompute the feed, hybridize the fanout, rank in stages, delete at read time."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How would you support 10× the traffic?

<details>
<summary>Model answer</summary>

Three levers, in order. First, raise the celebrity threshold and push more accounts to pull, trading read cost for write cost. Second, cache rendered feed pages at the edge for logged-out and low-personalization users. Third, shard the fanout pipeline by author and the timeline store by user, then add regional cells. Ranking is the CPU bottleneck, so quantize and batch before adding GPUs.

**What earns the point:** naming fanout amplification first, then ranking CPU, and giving a lever for each.

</details>

### Q2. How do you avoid showing the same post twice across pages?

<details>
<summary>Model answer</summary>

The cursor carries the last `(score, post_id)` and the server filters `score < cursor.score OR (score = cursor.score AND post_id < cursor.post_id)`. New posts above the cursor are intentionally excluded until refresh. Seen-post Bloom filters are a second layer, not the primary mechanism, because they have false positives.

**What earns the point:** explaining that the cursor is a snapshot, not a live query.

</details>

### Q3. How do you rank a brand-new post with no engagement?

<details>
<summary>Model answer</summary>

Use author-level and content-level priors: historical engagement rate for that author, topic affinity for the viewer, media quality, and an exploration bonus such as Thompson sampling. New posts get a small traffic allocation to collect early signals; the heavy ranker's engagement-velocity features take over after about 5 minutes.

**What earns the point:** separating cold-start priors from the steady-state model, and naming exploration.

</details>

### Q4. What is the hardest part of this system?

<details>
<summary>Model answer</summary>

Fanout amplification combined with deletion. A single post can create 100M timeline entries, and a delete must undo them. The answer is to bound fanout with celebrity pull, make writes idempotent, and enforce deletion at read time rather than chasing every copy.

**What earns the point:** connecting the write-amplification problem to the deletion problem instead of treating them separately.

</details>

### Q5. How do you measure feed quality?

<details>
<summary>Model answer</summary>

Offline: AUC and log-loss on engagement prediction, diversity metrics, and counterfactual evaluation. Online: A/B tests on session time, meaningful interactions (comments, shares), hide/report rate, and unsubscribe rate. Guardrail metrics: p99 latency, error rate, and creator concentration. A ranking change that raises clicks but also raises reports is a regression.

**What earns the point:** naming guardrail metrics and the clicks-versus-reports trade-off.

</details>

### Q6. How would you handle a national election or breaking news event?

<details>
<summary>Model answer</summary>

Detect velocity spikes in the streaming layer and switch to event mode: increase the weight of authoritative sources, deduplicate near-identical posts, cap breaking-news posts per feed, and inject a verified information panel. Shed load gracefully by serving cached ranked pages and disabling expensive out-of-network candidates.

**What earns the point:** treating the event as both a relevance problem and a capacity problem.

</details>

---

## Flashcards

<details>
<summary>Why not pure fanout-on-write?</summary>

A 100M-follower account creates 100M timeline writes for one post. At 100M posts/day, pure push is 20B entries/day with a peak near 1M/s. The write amplification is the outage.
</details>

<details>
<summary>Why not pure fanout-on-read?</summary>

It merges about 200 followee timelines per request. At 3B requests/day that is roughly 600B lookups/day, and the p99 depends on the slowest followee shard.
</details>

<details>
<summary>What is the feed, in one sentence?</summary>

A per-user, precomputed, ranked, cached materialized view, with a pull-based fallback for high-fanout accounts.
</details>

<details>
<summary>How is the 100K celebrity threshold derived?</summary>

100K followers at ~50K writes/s per fanout worker is about 2 seconds per post. Above that, one post threatens the freshness SLA, so the author moves to the pull path.
</details>

<details>
<summary>What is the ranking funnel?</summary>

1,200 candidates → light ranker 300 (< 5 ms) → heavy ranker 50 (~20 ms) → diversity 20. The light ranker protects the heavy ranker's p99.
</details>

<details>
<summary>Why two rankers instead of one?</summary>

The heavy model on 1,200 candidates costs about 60 ms and blows the 170 ms server budget. The light ranker reduces the input to 300 for under 5 ms.
</details>

<details>
<summary>How is deletion enforced?</summary>

At read time: hydration checks the post's `moderation_state` and drops it in under 50 ms. Asynchronous fanout deletion is a storage optimization, not correctness.
</details>

<details>
<summary>How does the author see their own post immediately?</summary>

The Post Service writes a synchronous `self_timeline` entry before returning 201. The Feed Service merges it at read time with the highest score, independent of fanout lag.
</details>

<details>
<summary>What does the cursor contain?</summary>

The last `(score, post_id)`, the ranking model version, and a muted-authors hash. It is a snapshot, so new posts are not injected above it until refresh.
</details>

<details>
<summary>What is the cache hierarchy?</summary>

Local LRU (10K users, 30 s) → Redis ZSET (300 entries, 24 h) → Cassandra timeline (30 days) → rebuild from `posts_by_author`.
</details>

<details>
<summary>How large is the seen-posts Bloom filter?</summary>

About 4.8 bits per item at 1% false positive, so ~300 bytes for 500 seen posts. For 50M active users that is ~15 GB; for all 300M it is ~90 GB.
</details>

<details>
<summary>What breaks first at 10×?</summary>

Fanout write amplification, then ranking CPU. At 30B feed requests/day, ranking alone needs ~37,500 cores at 25 ms per request.
</details>

<details>
<summary>What is event mode?</summary>

A breaking-news mode that boosts authoritative sources, deduplicates near-identical posts, caps event posts per feed, injects a verified panel, and sheds expensive candidates to protect latency.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Framing | Per-user materialized view | **Not a live query** |
| Fanout | Hybrid push/pull | **100K threshold, 8B entries/day** |
| Timeline | Cassandra 30-day TTL | **3.8 TB logical, 11.4 TB raw** |
| Cache | Redis ZSET, 300 entries | **360 GB for 50M users** |
| Ranking | 1,200 → 300 → 50 → 20 | **~170 ms p99** |
| Publish | Synchronous self-timeline | **201 in < 150 ms** |
| Follower freshness | Async fanout | **≤ 5 s** |
| Deletion | Read-time filter | **< 50 ms visibility** |
| Pagination | Cursor snapshot + model version | **No duplicates** |
| 10× | Fanout, then ranking CPU | **Name the order** |

**The one sentence:** *Precompute the feed, hybridize the fanout, rank in stages, and delete at read time.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Fanout** | Writing a post into followers' timelines, or merging followee timelines at read time |
| **Materialized view** | A precomputed result stored per user rather than computed on every request |
| **Hybrid fanout** | Push for normal accounts, pull for high-fanout accounts |
| **Celebrity threshold** | Follower count above which an author is served by the pull path |
| **Light ranker** | Cheap model that reduces candidates before the heavy model |
| **Heavy ranker** | Expensive personalized model that orders the final candidates |
| **Hydration** | Fetching post bodies, authors, media, and counters for candidate IDs |
| **Cursor** | Opaque pagination token encoding the last score, post ID, and model version |
| **TAO** | Facebook's graph store pattern: MySQL for edges, Redis for caching |
| **Read-your-writes** | A user immediately sees their own write, even when others see it later |

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the flow
- [ ] 3 — I can draw the design
- [ ] 4 — I can defend the trade-offs
- [ ] 5 — I can handle the follow-ups

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the 45-minute drill without notes.

---

## Related

- [URL shortener](url-shortener.md) — cache hierarchy, hot keys, and the same three-speed format
- [Ad click aggregator](ad-click-aggregator.md) — streaming counters and exactly-once aggregation
- [Chat system](chat-system.md) — real-time delivery, presence, and fanout
- [Notification platform](notification-platform.md) — large-audience fanout and delivery
- [RAG system HLD](../../AI/ai-architecture/rag-system-hld.md) — embedding-based candidate generation
- [Cassandra deep dive](../../technologies/cassandra/README.md) — partitions, compaction, and quorum reads
- [Redis deep dive](../../technologies/redis/README.md) — sorted sets, eviction, and hot keys
- [Kafka deep dive](../../technologies/kafka/README.md) — durable buffering and consumer lag
- [Batch vs streaming](../trade-offs/batch-vs-streaming.md) — when the async pipeline is worth it

---

*Calibrated to: Principal Engineer interview at Meta / Twitter / LinkedIn — 300M+ DAU, real fanout and deletion failure modes, no single point of failure.*

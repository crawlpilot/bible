# HLD: Chat / Messaging System

> **20B messages a day. 30M live sockets. One order per conversation.**
>
> The hard part is not storing messages. It is assigning a single sequence, delivering at-least-once without visible duplicates, and syncing devices that have been offline for weeks.

**Scale:** 100M DAU · 20B messages/day · 30M concurrent WebSocket connections<br>
**Target:** Principal / Staff Engineer — WhatsApp, Messenger, Slack<br>
**Framework:** RESHADED · **Scope:** send, order, deliver, sync, presence<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Cassandra](../../technologies/cassandra/README.md) · [Redis](../../technologies/redis/README.md) · [Kafka](../../technologies/kafka/README.md) · [PostgreSQL](../../technologies/postgresql/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the send and sync paths |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend ordering, dedup, sync, and presence |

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

**Problem.** Chat is a stateful connection problem wrapped around an append-only log per conversation. At 1M messages/s peak and 30M sockets, the hard parts are total ordering, duplicate suppression, and multi-device catch-up.

**Solution.** A per-conversation sequencer assigns `seq`; Cassandra stores messages by `(conversation_id, seq)`; delivery is at-least-once with client-side dedup; each device keeps a cursor over a 30-day delta log; presence is lazy and coalesced.

**Hardest part.** The sequencer is a single-writer dependency. If it restarts, it must never reissue a sequence that already exists, and the recovery path must not create visible duplicates or permanent gaps.

**One sentence.** *Sequence once per conversation, store append-only, deliver at-least-once, dedup everywhere, and sync by cursor.*

> [!IMPORTANT]
> The sequencer is the core primitive. Ordering, sync, dedup, gap detection, and receipts all follow from a per-conversation monotonic sequence.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Messages | **20B/day → 1M/s peak** | Sizes the sequencer, storage, and fanout |
| Connections | **30M sockets** | Sizes the gateway fleet and reconnect plan |
| Message size | **~300 B → 6 TB/day** | Text is cheap; media is the storage problem |
| History reads | **25B/day → 1.2M/s peak** | Sync and history are a separate read path |
| Delivery target | **p99 < 100 ms in-region** | Forces a single-writer order and async fanout |

---

## The Big Picture

```mermaid
flowchart LR
    U[Device] --> G[WebSocket gateway]
    G --> C[Chat service]
    C --> S[Sequencer]
    C --> M[(Cassandra<br/>messages)]
    C --> K[(Kafka)]
    K --> F[Fanout / delivery]
    F --> G

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100

    class U,G client
    class C,S,F write
    class M,K storage
```

**The send path is the top loop; the delivery path returns through Kafka and fanout.** The gateway holds the connection, the sequencer holds the order, and Cassandra holds the truth. Presence and session routing are omitted here and covered in Level 3.

### Follow One Message

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | Sender emits a `SEND` frame with `client_msg_id` | Device |
| **T+5 ms** | Gateway authenticates the socket and forwards the frame | Gateway |
| **T+10 ms** | Chat Service checks membership and cached ACL | Chat service |
| **T+15 ms** | Sequencer assigns the next `seq` for the conversation | Sequencer |
| **T+25 ms** | Cassandra commits `(conversation_id, seq)` at quorum | Cassandra |
| **T+30 ms** | `MessageCommitted` is published to Kafka | Kafka |
| **T+35 ms** | Fanout consumer looks up online members | Session registry |
| **T+40 ms** | Message is routed to the recipient's gateway | Internal RPC |
| **T+45 ms** | Gateway writes a `DELIVER` frame to each device | Gateway |
| **T+50 ms** | Recipient ACKs; sender gets a delivery receipt | Chat service |
| **T+100 ms** | p99 in-region delivery target reached | End to end |

> [!TIP]
> If you can narrate this table from memory, you understand the architecture. The message is ordered once, stored once, and delivered many times.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Total order per conversation** | "Use a global auto-increment ID" | Per-conversation sequencer; recover `MAX(seq)` plus a safety gap after failure |
| 2 | **At-least-once without visible duplicates** | "Exactly-once delivery over the network" | Idempotent send by `client_msg_id`, conditional write by `(conversation_id, seq)`, client dedup by `msg_id` |
| 3 | **Multi-device sync after long offline windows** | "Reload the whole history on every connect" | Per-device cursors over a 30-day delta log; `reset=true` only when the gap exceeds retention |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can separate **ordering** (linearizable per conversation), **durability** (quorum write before ack), and **delivery** (at-least-once). Candidates who say "exactly-once" without qualification lose credibility.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why not a global auto-increment for message IDs?</summary>

A global sequence makes every send depend on one writer and turns the entire system into a single-throughput bottleneck. It also destroys locality: conversations no longer own their order. A per-conversation sequencer gives a total order with a single writer per key, which is the smallest unit that needs serialization.

</details>

<details>
<summary>What does "exactly-once" mean in this design?</summary>

It means an exactly-once **user experience**, not an exactly-once network primitive. The system provides at-least-once delivery plus idempotent dedup by `client_msg_id` on send and `msg_id` on receive. The user never sees a duplicate, even though the network may deliver one.

</details>

<details>
<summary>Why order by `seq` instead of `created_at`?</summary>

Device clocks are untrusted and can skew by minutes. `created_at` is display metadata; `seq` is the truth. A message sent later can arrive earlier and receive a lower sequence, and every device must converge on the same order.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand what is being asked, what it costs, and why the storage layer is split.

### 1.1 Requirements: Separate Ordering, Durability, and Delivery

**Functional**

| # | Requirement |
|---|---|
| F1 | One-to-one and group messaging up to 1,000 members |
| F2 | Real-time delivery when online; push notification when offline |
| F3 | Per-conversation total ordering; no duplicates or gaps visible to users |
| F4 | Multi-device sync: phone, tablet, desktop see the same history |
| F5 | Delivery and read receipts, typing indicators, presence |
| F6 | Message edit, delete-for-me, delete-for-everyone |
| F7 | Media attachments up to 100 MB |
| F8 | Optional end-to-end encryption for 1:1 and group chats |
| F9 | Offline send queue with retry and deduplication |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Send → delivery | p99 < 100 ms in-region, < 300 ms cross-region |
| NF2 | Availability | 99.99% messaging; 99.9% presence |
| NF3 | Durability | No acknowledged message is lost |
| NF4 | Ordering | Total order per conversation, consistent across devices |
| NF5 | Scale | 1M messages/s peak, 30M concurrent connections |
| NF6 | History | 5 years hot, 10 years archive |
| NF7 | Security | E2EE optional; TLS everywhere; media encrypted at rest |

**Out of scope:** voice and video calling, spam classification policy, federation across providers, and enterprise compliance archiving. Each has a hook in the design.

> [!NOTE]
> **Interview lens:** Say explicitly that ordering is per conversation, not global; durability is quorum, not single-node; and delivery is at-least-once. These are three different guarantees with three different costs.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| DAU | Stated | **100M** |
| Messages/day | 100M × 200 | **20B/day** |
| Average message rate | 20B / 86,400 | **~231,000/s** |
| Peak message rate | 4.3× average | **1,000,000/s** |
| Concurrent connections | 20M online × 1.5 devices | **30M** |
| Gateway nodes | 30M / 150K sockets | **~200** |

**Payload and storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Metadata per message | IDs, seq, type, timestamps | **~100 B** |
| Text body | Average, E2EE adds ~50 B | **~200 B** |
| Per message | Metadata + body | **~300 B** |
| Messages/day | 20B × 300 B | **6 TB/day** |
| Annual | 6 TB × 365 | **~2.2 PB/year** |
| 5-year hot | 2.2 PB × 5 | **~11 PB; ~4–5 PB compressed** |
| Media/day | 20% × 200 KB × 20B | **~800 TB/day → S3** |

**Connections**

| Quantity | Calculation | Result |
|---|---|---:|
| Sockets per node | Stated | **100K–200K** |
| Nodes at 150K | 30M / 150K | **200** |
| Kernel buffers per node | 150K × 10 KB | **~1.5 GB** |
| Gateway fleet memory | 200 × 8 GB | **~1.6 TB** |
| Heartbeats | 30M / 30 s | **~1M/s** |

**History reads**

| Quantity | Calculation | Result |
|---|---|---:|
| History reads/day | 100M × 5 opens × 50 messages | **25B/day** |
| Average | 25B / 86,400 | **~289,000/s** |
| Peak | 4.15× average | **~1.2M/s** |
| Read:write | 25B / 20B | **~1.2:1** |

<details>
<summary>Show the storage and connection derivations</summary>

**Why text is 6 TB/day but media is 800 TB/day**

```text
Text:  20B messages × 300 B = 6 TB/day
Media: 20% of 20B = 4B media messages
       4B × 200 KB = 800 TB/day
```

Media must go to S3 with a lifecycle policy. The message row stores only a `media_id` and key material.

**Why 200 gateway nodes, not 30M**

```text
30M sockets / 150K sockets per node = 200 nodes
Each node: 150K × 10 KB kernel buffers ≈ 1.5 GB
Plus JVM/heap overhead: budget ~8 GB per node
Fleet: 200 × 8 GB ≈ 1.6 TB
```

**Why heartbeats do not go through Kafka**

At 30M connections and a 30-second heartbeat, the system sees about 1M heartbeats/s. That is control-plane traffic with no durability requirement. Route it through the gateway and Redis TTLs, not the message log.

</details>

> [!TIP]
> **Anchor:** 20B messages/day is about **231,000/s** average and **1M/s** peak. The sequencer and Cassandra write path must be sized for the peak, not the average.

### 1.3 The Key Choice: Per-Conversation Order and Split Storage

| Layer | Technology | Why |
|---|---|---|
| Message log | Cassandra / ScyllaDB | Partition by conversation, cluster by `seq`, high write throughput |
| Conversation metadata | PostgreSQL / DynamoDB | Membership, roles, settings; transactional changes |
| Per-user inbox | Cassandra | `(user_id, conversation_id)` → `last_seq`, unread count |
| Per-device sync | Cassandra + Redis | Device cursor, gap detection |
| Session registry | Redis | `user:device → gateway_id`, TTL heartbeat |
| Presence | Redis + pub/sub | Ephemeral, loss-tolerant |
| Media | S3 + CDN | Large immutable objects |
| Event stream | Kafka | Decouples send, fanout, push, receipts |
| Search | Elasticsearch (opt-in) | Message search; E2EE chats excluded |
| Push | APNs / FCM / WebPush | Offline delivery |

**Why Cassandra for messages?** The workload is write-heavy, append-only, and always queried by `partition key + range on clustering key`. That is the ideal Cassandra shape. It scales writes linearly and replicates multi-DC with `LOCAL_QUORUM`. PostgreSQL is viable below ~50K writes/s, but at 20B messages/day it needs sharding and vacuum management.

<details>
<summary>Show the data model</summary>

**Cassandra: `messages_by_conversation`**

```text
PK: conversation_id
CK: seq (bigint, monotonically increasing per conversation)
Columns: msg_id (uuid), sender_id, type, ciphertext (blob, ≤ 4 KB),
         media_id, created_at, edited_at, deleted_at, client_msg_id
```

A busy group can produce 10K messages/day; a 5-year partition would be 18M rows, which is too large. Use a time bucket in the partition key:

```text
PK: (conversation_id, bucket)   bucket = floor(seq / 1_000_000)
CK: seq
```

One million messages per partition is a safe target, typically under 100 MB.

**Cassandra: `conversation_inbox`**

```text
PK: user_id
CK: conversation_id
Columns: last_seq, last_read_seq, unread_count, muted_until, updated_at
```

This is the user's view of "which conversations have what." It is small: 100M users × 50 conversations × 100 B ≈ 500 GB.

**Cassandra: `device_sync`**

```text
PK: (user_id, device_id)
Columns: last_delivered_seq per conversation (map), last_sync_at, app_version
```

A map is acceptable for ≤ 200 conversations; for power users, store one row per `(device_id, conversation_id)`.

**Redis: `session:{user_id}:{device_id}`**

```text
Value: {gateway_id, connected_at, last_heartbeat}
TTL: 90s (3 missed heartbeats at 30s)
```

**Redis: `presence:{user_id}`**

```text
Value: online | away | offline
TTL: 60s
```

</details>

> [!IMPORTANT]
> The message log is the source of truth; the inbox and device sync tables are **derived views**. They can be rebuilt from the log and must never be the only copy of an acknowledged message.

### Checkpoint 2 — The Math

<details>
<summary>Why does a 5-year conversation partition need bucketing?</summary>

A busy group producing 10K messages/day accumulates 18M rows over 5 years. That partition is too large for efficient compaction and repair. Bucketing by `floor(seq / 1,000,000)` keeps each partition near 1M rows, typically under 100 MB, while preserving seq range queries.

</details>

<details>
<summary>Why is media stored in S3 instead of Cassandra?</summary>

At 20% of 20B messages and 200 KB average, media is about 800 TB/day. Storing that in the message database would dominate cost and compaction. S3 provides cheap durable object storage; the message row keeps only a `media_id` and key material, and the CDN handles delivery.

</details>

<details>
<summary>Why is the read:write ratio only 1.2:1, yet the system feels read-heavy?</summary>

History reads are 25B/day against 20B messages/day, so the ratio is close to 1:1. The system feels read-heavy because receipts, presence, typing, and sync add 3–5× more events per user action. Those events are small, ephemeral, and must not be stored in the message log.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the send path and the sync path, and know why each component is there.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Clients
        M1[Phone]
        M2[Desktop]
    end

    subgraph Edge
        LB[L7 Load Balancer<br/>sticky by connection]
        GW[WebSocket Gateway Fleet<br/>200 nodes × 150K sockets]
    end

    subgraph Core
        CS[Chat Service<br/>send, fanout, receipts]
        SEQ[Sequencer<br/>per-conversation order]
        SR[(Redis<br/>session registry)]
        PR[(Redis<br/>presence)]
    end

    subgraph Storage
        MSG[(Cassandra<br/>messages)]
        INB[(Cassandra<br/>inbox + device sync)]
        PG[(PostgreSQL<br/>conversations, members)]
        S3[(S3 + CDN<br/>media)]
    end

    subgraph Async
        K[(Kafka<br/>message events)]
        PN[Push Service<br/>APNs / FCM]
        SRCH[Search Indexer]
    end

    M1 -->|WSS| LB --> GW
    M2 -->|WSS| LB
    GW <--> CS
    CS --> SEQ
    CS --> MSG
    CS --> INB
    CS --> PG
    CS --> S3
    CS --> K
    K --> PN
    K --> SRCH
    CS <--> SR
    CS <--> PR
    GW -->|deliver| M1
    GW -->|deliver| M2

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class M1,M2,LB,GW client
    class CS,SEQ,K,PN,SRCH write
    class SR,PR,MSG,INB,PG,S3 storage
```

**The gateway is stateful; everything behind it is stateless or partitioned.** The sequencer is the only component that serializes a conversation. The async branch carries push, search, and receipts, so none of them can delay the send ack.

### 2.2 Send Path: Order Once, Store Once, Deliver Many

| Step | What happens | Why | Latency |
|---|---|---|---|
| 1 | Device sends `SEND` with `client_msg_id`, `conversation_id`, ciphertext | Client-generated ID enables safe retries | — |
| 2 | Gateway authenticates the socket and forwards with an idempotency key | Auth is validated at connect | ~5 ms |
| 3 | Chat Service checks membership and sender permissions against a cached ACL | Prevent unauthorized writes | ~5 ms |
| 4 | Sequencer assigns the next `seq` for the conversation | Single writer per key | ~5 ms |
| 5 | Cassandra conditional write on `(conversation_id, seq)` | Exactly-once effect in storage | ~10 ms |
| 6 | Inbox rows update asynchronously | The send does not wait on every member | async |
| 7 | `MessageCommitted` publishes to Kafka, keyed by `conversation_id` | Preserve per-conversation order | ~5 ms |
| 8 | Fanout looks up online members and routes to their gateways | Deliver in real time | async |
| 9 | Offline members get a collapsed push notification | Reach devices without sockets | async |
| 10 | Recipient ACKs; sender receives a delivery receipt | Close the loop | async |

> [!IMPORTANT]
> The sender's ack means "durably committed," not "delivered to every device." Delivery is a separate, asynchronous guarantee. Conflating the two makes the p99 depend on the slowest recipient.

### 2.3 Read Path: History and Multi-Device Sync

| Step | What happens | Why |
|---|---|---|
| 1 | Device calls `GET /v1/conversations/{id}/messages?before_seq=...` | Backward pagination for history |
| 2 | Or calls `GET /v1/sync?device_id=...&cursors={...}` | Catch up after offline |
| 3 | Server computes the delta per conversation after the cursor | Only send what the device missed |
| 4 | Cap at 500 messages per conversation and 5,000 total | Bound response size and memory |
| 5 | If the cursor is older than retained delta, return `reset=true` | Force a clean full reload |
| 6 | Device applies messages in `seq` order and updates its cursor | Converge on the same order |
| 7 | Edits and deletes arrive as events in the same `seq` space | One ordering mechanism for all mutations |
| 8 | Device ACKs; receipts update monotonically | Idempotent read state |

**Delivery semantics**

| Layer | Guarantee | Mechanism |
|---|---|---|
| Client → server | At-most-once per frame, retried by client | `client_msg_id` dedup |
| Server → storage | Exactly-once effect | Conditional write on `(conversation_id, seq)` |
| Server → recipient | At-least-once | ACK + retry with backoff |
| Recipient → UI | Effectively-once | Client dedup by `msg_id` |
| Receipts | At-least-once, idempotent | Monotonic `max(seq)` updates |

**The honest answer:** end-to-end exactly-once is not achievable over unreliable networks. The system provides at-least-once delivery plus idempotent dedup, which is indistinguishable from exactly-once to the user.

> [!TIP]
> If an interviewer asks "how do you get exactly-once?", answer with the layers: idempotent send, conditional storage write, at-least-once delivery, client dedup. Never claim a single mechanism.

### 2.4 APIs

#### WebSocket protocol

```text
Connect:  wss://chat.example/ws?token=<jwt>&device_id=<id>
Server:   {"type":"hello","user_id":"...","server_time":...,"heartbeat_s":30}

Client → Server frames:
  {"type":"send","client_msg_id":"uuid","conversation_id":"...",
   "ciphertext":"base64...","msg_type":"text","sent_at":...}
  {"type":"ack","msg_id":"...","seq":123}
  {"type":"read","conversation_id":"...","seq":123}
  {"type":"typing","conversation_id":"...","state":"start|stop"}
  {"type":"subscribe_presence","user_ids":["..."]}

Server → Client frames:
  {"type":"deliver","msg_id":"...","conversation_id":"...","seq":123,
   "sender_id":"...","ciphertext":"...","created_at":...}
  {"type":"send_ack","client_msg_id":"uuid","msg_id":"...","seq":123}
  {"type":"receipt","conversation_id":"...","user_id":"...","seq":123,"kind":"delivered|read"}
  {"type":"presence","user_id":"...","state":"online","last_seen":...}
  {"type":"error","code":"RATE_LIMITED","retry_after_ms":1000}
```

**Backpressure:** the server tracks per-connection outbound queue depth. Above 1,000 pending frames or 5 MB, it drops typing and presence frames first, then stops reading from Kafka for that connection and sends a `SYNC_REQUIRED` hint. Messages are never silently dropped; the client resyncs by `seq`.

**Error codes:** `AUTH_EXPIRED`, `NOT_A_MEMBER`, `RATE_LIMITED`, `PAYLOAD_TOO_LARGE`, `SEQ_GAP`, `SYNC_REQUIRED`. A `SEQ_GAP` tells the client to fetch the missing range before rendering.

#### REST: history and sync

```http
GET /v1/conversations/{id}/messages?before_seq=1000&limit=50
GET /v1/conversations/{id}/messages?after_seq=1000&limit=200
GET /v1/sync?device_id=...&cursors={"conv_1":1000,"conv_2":50}
```

```json
{
  "conversation_id": "conv_1",
  "messages": [
    { "msg_id": "...", "seq": 1001, "sender_id": "...", "ciphertext": "...",
      "created_at": "2026-12-06T10:00:00Z", "edited_at": null }
  ],
  "has_more": true,
  "next_before_seq": 951
}
```

```json
GET /v1/sync
{
  "conversations": [
    { "id": "conv_1", "last_seq": 1200, "messages": [ ... ] },
    { "id": "conv_2", "last_seq": 50, "messages": [], "reset": false }
  ],
  "server_time": "2026-12-06T10:00:00Z"
}
```

**Sync rules:** the client sends its per-conversation cursor. The server returns messages after the cursor, capped at 500 per conversation and 5,000 total. If the gap exceeds the retention of the delta log, the server sets `reset: true` and the client performs a full history reload for that conversation.

#### Conversation management

```http
POST   /v1/conversations                    { "type": "group", "member_ids": [...] }
POST   /v1/conversations/{id}/members       { "user_ids": [...] }
DELETE /v1/conversations/{id}/members/{uid}
PATCH  /v1/conversations/{id}               { "muted_until": "...", "title": "..." }
```

<details>
<summary>Show the error contract</summary>

| Status / code | Meaning | Client action |
|---|---|---|
| `401 AUTH_EXPIRED` | Token expired | Refresh token, reconnect |
| `403 NOT_A_MEMBER` | Sender lost membership | Remove the conversation from the local view |
| `409 SEQ_GAP` | Missing range detected | Fetch `after_seq` before rendering |
| `413 PAYLOAD_TOO_LARGE` | Message or media over limit | Compress or upload media separately |
| `429 RATE_LIMITED` | Send rate exceeded | Back off with jitter, retry |
| `503 SYNC_REQUIRED` | Gateway shed the connection | Reconnect and sync from cursor |

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the send path from memory. Where is the single writer?</summary>

Device → gateway → Chat Service → Sequencer → Cassandra → Kafka → fanout → recipient gateway.

The sequencer is the single writer per conversation. Everything after the Cassandra commit is asynchronous and can be retried without changing the order.

</details>

<details>
<summary>What does the sender's `send_ack` guarantee?</summary>

It guarantees the message was durably committed at quorum and assigned a `seq`. It does not guarantee delivery to any recipient. Delivery receipts are a separate, asynchronous signal.

</details>

<details>
<summary>Why is the sync response capped at 500 messages per conversation and 5,000 total?</summary>

A device that has been offline for weeks could otherwise request an unbounded delta. The caps bound response size and server memory. If the gap exceeds the retained delta, the server returns `reset=true` and the client does a full reload.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is one of the three hard problems, plus presence, E2EE, and group fanout.

### 3.1 Ordering and Idempotency

**The problem:** two users send at the same time; three devices retry; the network reorders frames. Every device must converge on the same sequence.

**Design:**

1. **Client-generated `client_msg_id` (UUIDv7).** The client retries with the same ID until it receives `send_ack`. The server stores `(sender_id, client_msg_id) → msg_id, seq` for 24 hours in Redis with a durable fallback in Cassandra. A retry returns the original ack instead of creating a second message.
2. **Server-assigned `seq` per conversation.** The sequencer is the single writer for that conversation. Messages are committed in seq order.
3. **Optimistic UI.** The client displays a "sending" message keyed by `client_msg_id`. When `send_ack` arrives, it reconciles to the server `msg_id` and `seq`. If the ack never arrives, it retries; the server dedups.
4. **Recipients order by `seq`, not `created_at`.** Device clocks are untrusted. `created_at` is display metadata; `seq` is the truth.
5. **Gap detection.** If a device receives seq 105 but its cursor is 100, it calls `/messages?after_seq=100` before rendering 105. A dropped frame must not create a permanent hole.

**Sequencer options:**

| Option | How | Pros | Cons |
|---|---|---|---|
| **Kafka partition + in-memory counter** | Partition is the single writer; counter recovers from the last committed message | High throughput, ordered, replayable | Recovery needs care; partition count bounds parallelism |
| Redis `INCR` + checkpoint | Atomic counter with periodic durable checkpoint | Simple, fast | Redis loss can rewind the counter and create duplicates |
| Database sequence per conversation | Row-level sequence in the database | Correct, easy to reason about | Adds a write per message; poor fit at 1M/s |

**Failure recovery:** if the sequencer loses state, it must never reissue a `seq` that already exists. Recover from `MAX(seq)` in the message table, then add a safety gap (for example, +1,000,000) so stale in-flight messages cannot collide. Gaps are safe: recipients detect them and fetch the range; an empty gap is skipped.

**Clock skew:** server timestamps come from NTP plus monotonic clocks, but ordering never depends on them. A message sent at 10:00:00.900 can receive a lower seq than one sent at 10:00:00.800 if it arrives first. The UI shows server receive time, not device send time, for ordering.

**Duplicate suppression at scale:** the dedup key is `(sender_id, client_msg_id)`. A Bloom filter in front of Redis reduces lookups for the common case, but the authoritative check is the Redis key with a 24-hour TTL. After 24 hours, a retry is treated as a new message — acceptable because clients give up long before that.

> [!WARNING]
> A global sequence or a client timestamp is not an ordering strategy. The first is a throughput bottleneck; the second is a correctness bug under clock skew.

### 3.2 Multi-Device Sync

A user may have a phone that was offline for two weeks, a desktop online now, and a tablet that only opens on weekends. Each device has an independent cursor.

**Sync protocol:**

```text
1. Device connects and sends its cursor map: {conv_id: last_seq}.
2. Server computes the delta per conversation:
   - If last_seq ≥ first retained seq: return messages after last_seq (≤ 500).
   - If last_seq < first retained seq: return reset=true; client wipes local
     history for that conversation and fetches the latest page.
3. Device applies messages in seq order, updates its cursor, and ACKs.
4. Edits and deletes are delivered as events with the same seq space:
   {type:"edit", seq:1201, target_seq:1100, ciphertext:"..."}
   {type:"delete", seq:1202, target_seq:1100, scope:"everyone"}
```

**Delta retention:** keep a per-conversation event log for 30 days in Cassandra `conversation_events` with a TTL. Beyond 30 days, a device must do a full reload. This bounds storage while covering realistic offline windows.

**Conflict rules:**

- **Edit vs delete:** delete wins; an edit after delete is rejected.
- **Concurrent edits:** last-writer-wins by `seq`, with the previous version retained for audit in non-E2EE chats.
- **Membership change:** a new member sees history from the join seq unless the group policy allows full history. Store `join_seq` per member; the history query clamps to it.
- **Device removal:** revoke the device's token, delete its sync row, and invalidate its session in Redis. E2EE devices also need key rotation.

> [!NOTE]
> **Interview lens:** The delta log is not the message log. The message log is retained for years; the delta log is a 30-day convenience for device catch-up. Separating them is what makes the retention numbers coherent.

### 3.3 Presence at 30M Connections

Presence is deceptively expensive: it is a fan-out problem with a tiny payload and a huge multiplier.

**Naive design:** every user subscribes to all friends' presence; every heartbeat publishes to all subscribers. At 30M connections and 50 friends each, that is 1.5B presence events per heartbeat interval — impossible.

**Design:**

1. **Heartbeat every 30 seconds** over the existing WebSocket. The gateway updates `presence:{user_id}` with a 60-second TTL. No Kafka, no fan-out.
2. **Lazy subscription:** a client subscribes only to users visible in the current conversation list or chat window, typically 10–50 users, not all friends.
3. **Read-through on open:** when a chat opens, the client fetches presence for the participants in one `MGET`, then relies on push updates.
4. **Pub/sub per gateway, not per user:** the presence service publishes to a Redis channel keyed by gateway node (`presence:gw:{id}`), and the gateway fans out only to sockets subscribed to that user. This reduces cross-node messages by the subscription ratio.
5. **Coalescing:** debounce presence changes for 2 seconds; a user flapping between online and away produces one update per window.
6. **Privacy:** presence visibility is a per-user setting. "Last seen" is rounded, for example within an hour, for users who hide exact timestamps.

**Reconnect storm:** after a gateway failure, 150K clients reconnect within seconds. Mitigations: exponential backoff with jitter (1–30 s), load balancer slow-start, connection admission control per node, and a token bucket that accepts 5K new connections/s per node. The session registry is updated on connect; stale entries expire via TTL.

> [!CAUTION]
> Fanning out presence to all friends is the classic mistake. At 30M connections it produces billions of events per heartbeat. Presence must be lazy, coalesced, and scoped to what the user can see.

### 3.4 End-to-End Encryption (Optional Mode)

E2EE changes the server's role from "holder of plaintext" to "blind relay plus ciphertext store."

| Concern | Design |
|---|---|
| 1:1 key exchange | X3DH using long-term identity keys, signed prekeys, and one-time prekeys |
| Message encryption | Double Ratchet; per-message keys; forward secrecy and post-compromise security |
| Group encryption | Sender Keys: each member distributes a sender key; one ciphertext per sender per message |
| Multi-device | Each device is a separate E2EE endpoint; the sender encrypts once per recipient device |
| Server storage | Ciphertext only; no search indexing; no server-side moderation |
| Backups | Client-side encrypted backup with a user-held key or HSM-backed escrow (policy choice) |
| Metadata | Server still sees the conversation graph, timestamps, and sizes; use sealed sender where possible |

**The cost:** group messages require one encryption per recipient device for sender-key distribution, and membership changes trigger key rotation. For a 1,000-member group with 2 devices each, a new member causes 2,000 key distributions. That is why large groups are capped and why E2EE group chat is operationally heavier than plaintext.

**Interview framing:** do not claim E2EE is free. State that it removes server-side search, moderation, and spam detection, and that key management becomes the hard problem. If the product requires those features, use plaintext with TLS or confidential computing instead.

### 3.5 Group Fanout and the 1,000-Member Ceiling

For a 1,000-member group, a single message becomes 1,000 deliveries. The fanout consumer:

```text
MessageCommitted(conversation_id, seq)
  → load member list (cached, 5 min)
  → partition members into online (session registry) and offline
  → online: group by gateway node, send one RPC per node with a member list
  → offline: enqueue one push per user, collapsed by conversation
  → update inbox rows in batches of 100
```

**Hot group problem:** a 1,000-member group with 100 messages/minute generates 100K deliveries/minute. That is fine. The pathological case is a broadcast channel with 1M members; that is a different product, fanout-on-read like a news feed, and the design should say so rather than pretending the chat fanout model scales to it.

> [!IMPORTANT]
> Group chat fanout and broadcast fanout are different systems. Chat fanout is per-member delivery; broadcast is per-post storage with pull on open. Naming the boundary is a principal-level answer.

### Checkpoint 4 — The Deep Dives

<details>
<summary>What happens if the sequencer assigns seq 100 but the Cassandra write fails?</summary>

The message is not acknowledged to the sender. The sequencer can reuse seq 100 if it knows the write failed, or leave a gap. Gaps are safe: recipients detect them and fetch the range; an empty gap is skipped. The sender retries with the same `client_msg_id`, and dedup prevents a duplicate if the original write succeeded but the ack was lost.

</details>

<details>
<summary>Why is presence not stored in Kafka?</summary>

Presence is ephemeral control-plane state with a 60-second TTL and no durability requirement. At 1M heartbeats/s, putting it in Kafka would add cost and lag for data that is obsolete almost immediately. Redis TTLs plus gateway-local subscriptions are the right shape.

</details>

<details>
<summary>What does E2EE cost in a 1,000-member group?</summary>

Each member device is a separate encryption endpoint. A membership change requires distributing a new sender key to every device: 1,000 members × 2 devices = 2,000 key distributions. That cost, plus the loss of server-side search and moderation, is why large E2EE groups are capped.

</details>

<details>
<summary>How would you support a 1M-member broadcast channel?</summary>

Do not use chat fanout. Treat the channel as a feed: store the post once, and let subscribers pull on open with a cursor. Online delivery becomes a best-effort notification, not a per-member message write. This is the same push-versus-pull trade-off as a news feed.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | WebSocket gateways | 30M sockets, reconnect storms | 200 nodes, admission control, backoff jitter |
| 2 | Sequencer | Per-conversation write serialization | Kafka partition per conversation; batch commits |
| 3 | Cassandra message writes | 1M/s peak | Partition by conversation, RF=3, `LOCAL_QUORUM` |
| 4 | Fanout consumers | 1M deliveries/s | Batch by gateway, compress, parallel by conversation |
| 5 | Push providers | APNs/FCM rate limits | Collapse notifications, backoff, multi-provider |
| 6 | Redis session registry | 30M keys, 1M heartbeats/s | Shard by `user_id`, local gateway cache |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Gateway node crash | 150K sockets drop | Health checks, socket count | Clients reconnect to another node; session TTL expires stale entries | A brief reconnect, no message loss |
| Session registry down | Cannot route to online users | Registry errors | Fall back to push notification; clients resync on reconnect | Delayed delivery |
| Sequencer restart | Potential seq gap or duplicate | Commit lag, gap checks | Recover `MAX(seq)`, add safety gap; dedup on `(conversation_id, seq)` | No visible duplicate |
| Cassandra node loss | Some conversations unavailable | Read/write timeouts | RF=3 quorum, hinted handoff, retry with backoff | Slower, sometimes retried |
| Kafka hot partition | One busy group lags | Consumer lag | Key by conversation; isolate large groups to dedicated topics | Messages arrive late |
| APNs/FCM outage | Offline users get no push | Provider errors | Queue with TTL; fall back to SMS/email for critical; in-app badge on next open | Notification arrives late |
| Duplicate delivery | Same message twice | Duplicate rate | Client dedup by `msg_id`; idempotent receipts | No visible duplicate |
| Clock skew | Wrong displayed order | Sequence vs timestamp mismatch | Order by `seq`; server timestamps only for display | Correct order |
| E2EE key loss | Device cannot decrypt history | Decrypt failures | Re-pair device; encrypted backup; no server recovery by design | Lost history on that device |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Message ordering | Linearizable per conversation | Single sequencer per conversation |
| Message durability | Strong: quorum write before ack | No acknowledged message may be lost |
| Delivery | At-least-once | ACK plus retry |
| Read receipts | Eventual, monotonic | `max(seq)` updates |
| Presence | Eventual, loss-tolerant | TTL plus heartbeat |
| Conversation membership | Strong | Transactional in PostgreSQL |

### Degraded Modes

1. **Push-only mode:** if gateways are overwhelmed, new connections are rejected with `Retry-After`, and existing users continue; offline users get push.
2. **Chronological-only mode:** if edit and delete events lag, clients still render messages by `seq`; edits reconcile later.
3. **Reduced presence:** disable presence fanout globally, fall back to on-demand `MGET` when a chat opens. Messaging is unaffected.
4. **Regional failover:** sessions are region-local; on region failure, clients reconnect to the next region and resync from their cursors. Messages replicate multi-DC with `LOCAL_QUORUM` writes and async cross-region replication; the RPO is seconds, and the client cursor detects gaps.

---

## At 10× Scale

At 1B DAU and 200B messages/day:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Gateway fleet | 300M sockets, reconnect storms | 2,000 nodes; edge termination; regional cells |
| Sequencer | 10M messages/s | Shard conversations across partitions; batch commits; isolate hot groups |
| Cassandra writes | 60 TB/day of messages | More partitions, compression, tiered storage |
| Fanout | 10M deliveries/s | Batch by gateway; dedicated topics for large groups |
| Presence | 10M heartbeats/s | Local gateway caches; coalescing; disable global presence |
| Push providers | Rate limits and cost | Collapse by conversation; multi-provider; critical-only SMS |
| History sync | 12M reads/s | CDN-like edge cache for recent history; cursor compaction |

> [!IMPORTANT]
> At 10×, the first bottleneck is the **gateway fleet and reconnect behavior**, not Cassandra. The second is the **sequencer**. Principal candidates name connection state before they add database partitions.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Global auto-increment for `seq` | One writer for the whole system | Per-conversation sequencer |
| Order by client `created_at` | Clock skew produces divergent order | Order by server-assigned `seq` |
| Claim exactly-once delivery | The network cannot provide it | At-least-once plus idempotent dedup |
| Store media in the message DB | 800 TB/day dominates storage | S3 plus `media_id` in the message row |
| Fan out presence to all friends | Billions of events per heartbeat | Lazy, scoped, coalesced presence |
| Reload full history on every connect | 25B reads/day becomes much worse | Per-device cursors and a delta log |
| No delta retention or reset path | Offline devices create unbounded reads | 30-day delta log; `reset=true` |
| Use chat fanout for 1M broadcast | Per-member writes explode | Feed model: store once, pull on open |
| Claim E2EE is free | Loses search, moderation, backup | State the costs and the key-management burden |

### Spot the Mistake

> A candidate orders messages by `created_at` and uses a global auto-increment for `seq`. What breaks at 1M messages/s?

<details>
<summary>Answer</summary>

The global counter becomes a single-writer bottleneck and a cross-region latency dependency. Ordering by `created_at` diverges across devices because clocks skew; two users can see different histories. The fix is a per-conversation sequencer and ordering by `seq`, with `created_at` used only for display.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Per-conversation sequencer | Global auto-increment | Single writer per key, locality, linear scalability | The product needs a global total order |
| Cassandra for messages | PostgreSQL | Write-heavy, append-only, partition + range queries | Volume drops below ~50K writes/s |
| At-least-once + dedup | Exactly-once delivery | The network cannot guarantee exactly-once | The transport becomes reliable and ordered end to end |
| 30-day delta log | Keep deltas forever | Bounds storage; covers realistic offline windows | Devices routinely go offline for months |
| Lazy presence | Subscribe to all friends | Avoids billions of events per heartbeat | The product requires always-on presence for everyone |
| E2EE as an optional mode | E2EE everywhere | Preserves search, moderation, and backup where needed | Regulation or product requires E2EE by default |
| Group cap at 1,000 | Scale chat fanout to millions | Per-member delivery does not scale to broadcast | The product separates broadcast into a feed |
| Session TTL 90 s | Long-lived sessions | Three missed heartbeats; bounds stale routing | Heartbeat interval or failure detection changes |
| Time-bucket by `seq / 1M` | One partition per conversation | Keeps partitions under ~100 MB | Message volume per conversation is tiny |
| Collapse push per conversation | One push per message | Avoids notification storms | Every message is urgent |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and scale | Do you separate ordering, durability, and delivery? |
| 5–10 | Estimate messages, storage, connections | Can you do the 20B/day and 30M socket math? |
| 10–20 | Draw the send and sync paths | Is the sequencer per conversation? Is fanout async? |
| 20–30 | Deep dive: ordering and idempotency | Can you recover a sequencer without duplicates? |
| 30–38 | Deep dive: multi-device sync and presence | Do you understand cursors, delta retention, and lazy presence? |
| 38–43 | Failure modes, E2EE, group fanout | Do you know what the user sees? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses scale | States QPS and SLAs | Separates ordering, durability, delivery, and sync |
| Design | Boxes without flows | Correct send and sync paths | Explains why the sequencer and delta log exist |
| Depth | Global counter or timestamps | Per-conversation seq | Handles recovery, dedup, presence, E2EE, and broadcast |
| Communication | Jumps to tools | Structured | Leads with "append-only log plus sequencer" and returns to it |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "Chat is an append-only log per conversation behind a stateful WebSocket fleet. Three guarantees: order, durability, delivery."
2. **Scale:** 100M DAU, 20B messages/day ≈ 231K/s, 1M/s peak; 30M sockets; ~300 B/message = 6 TB/day.
3. **Order:** per-conversation sequencer; Kafka partition plus in-memory counter; recover `MAX(seq)` plus a safety gap.
4. **Store:** Cassandra `(conversation_id, bucket, seq)`; RF=3, `LOCAL_QUORUM`; media in S3.
5. **Deliver:** at-least-once; `client_msg_id` dedup; conditional write; client dedup by `msg_id`.
6. **Sync:** per-device cursor map; 30-day delta log; `reset=true` on gap.
7. **Presence:** lazy, heartbeat, coalesced; never fan out to all friends.
8. **E2EE:** optional mode; no server search or moderation; key distribution cost.
9. **Group:** 1,000-member cap; 1M broadcast becomes a feed.
10. **Close:** "Sequence once, store once, deliver many, dedup everywhere."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you guarantee messages are not lost if the recipient is offline for a month?

<details>
<summary>Model answer</summary>

Messages are durably stored in Cassandra per conversation, independent of recipient state. The inbox row tracks `last_seq`; the device sync endpoint returns everything after its cursor, up to retention. After 30 days, the delta log expires, so the device performs a full history reload. The message itself is retained for 5 years; only the per-device delta is bounded.

**What earns the point:** separating message retention from delta retention.

</details>

### Q2. What happens if the sequencer assigns seq 100 but the Cassandra write fails?

<details>
<summary>Model answer</summary>

The message is not acknowledged to the sender. The sequencer can reuse seq 100 if it knows the write failed, or leave a gap. Gaps are safe: recipients detect them and fetch the range; an empty gap is skipped. The sender retries with the same `client_msg_id`, and dedup prevents a duplicate if the original write succeeded but the ack was lost.

**What earns the point:** explaining why a gap is safe and how dedup closes the ambiguous-write case.

</details>

### Q3. How would you support 1M-member broadcast channels?

<details>
<summary>Model answer</summary>

Do not use chat fanout. Treat the channel as a feed: store the post once, and let subscribers pull on open with a cursor. Online delivery becomes a best-effort notification, not a per-member message write. This is the same push-versus-pull trade-off as a news feed.

**What earns the point:** recognizing that broadcast is a different product with a different fanout model.

</details>

### Q4. How do you handle message edits and deletes in E2EE groups?

<details>
<summary>Model answer</summary>

Edits are new encrypted versions referencing `target_seq`; deletes are encrypted control messages. The server cannot verify content, only that the sender is a member. A malicious member could send a delete for someone else's message, so clients must verify the sender against the original message author before applying the delete. This is a protocol-level check, not a server-side one.

**What earns the point:** acknowledging that the server is blind and the client must enforce authorship.

</details>

### Q5. How do you prevent a reconnect storm from taking down the fleet?

<details>
<summary>Model answer</summary>

Three layers: exponential backoff with full jitter on the client; admission control at the load balancer with a token bucket per node; and a connection budget per node with a queue. The gateway also supports fail-fast: above 90% of its socket budget, it returns 503 with `Retry-After` so the client tries another node instead of queuing.

**What earns the point:** naming client-side jitter and server-side admission control as separate defenses.

</details>

### Q6. How would you add message search without breaking E2EE?

<details>
<summary>Model answer</summary>

For plaintext chats, index asynchronously in Elasticsearch. For E2EE, search must happen on-device: the client maintains a local encrypted index, such as SQLite FTS or a local vector index, built from decrypted messages. The server can provide searchable encryption, but that leaks access patterns and is usually rejected. State the trade-off explicitly.

**What earns the point:** not pretending server-side search and E2EE can coexist without leakage.

</details>

---

## Flashcards

<details>
<summary>Why a per-conversation sequencer instead of a global counter?</summary>

A global counter makes every send depend on one writer and becomes a throughput bottleneck. A per-conversation sequencer gives a total order with one writer per key, which is the smallest unit that needs serialization.
</details>

<details>
<summary>What happens if the sequencer loses state?</summary>

Recover `MAX(seq)` from the message table and add a safety gap, for example +1,000,000, so stale in-flight messages cannot collide. Gaps are safe; recipients detect and skip them.
</details>

<details>
<summary>How is a duplicate send prevented?</summary>

The client retries with the same `client_msg_id`. The server stores `(sender_id, client_msg_id) → msg_id, seq` for 24 hours and returns the original ack instead of creating a second message.
</details>

<details>
<summary>Why order by `seq` and not `created_at`?</summary>

Device clocks skew and cannot be trusted. `seq` is the server-assigned truth; `created_at` is display metadata. Ordering by time would let devices diverge.
</details>

<details>
<summary>What does the sender's ack guarantee?</summary>

Durable quorum commit and an assigned `seq`. It does not guarantee delivery to any recipient; delivery is a separate at-least-once guarantee.
</details>

<details>
<summary>How does multi-device sync work?</summary>

Each device sends a per-conversation cursor. The server returns messages after the cursor, capped at 500 per conversation and 5,000 total. If the cursor predates the retained delta, the server returns `reset=true` for a full reload.
</details>

<details>
<summary>What is the difference between the message log and the delta log?</summary>

The message log is the durable 5-year history. The delta log is a 30-day per-conversation event stream used for device catch-up. Bounding the delta protects storage without losing messages.
</details>

<details>
<summary>Why is presence lazy?</summary>

Fanning out presence to all friends at 30M connections creates billions of events per heartbeat. Lazy subscription, gateway-local pub/sub, and 2-second coalescing make it tractable.
</details>

<details>
<summary>What does E2EE cost?</summary>

No server-side search, moderation, or plaintext backup; key management becomes the hard problem. A 1,000-member group with 2 devices per member needs 2,000 key distributions on membership change.
</details>

<details>
<summary>Why is group chat capped at 1,000 members?</summary>

Chat fanout is per-member delivery. A 1M-member broadcast would require 1M writes per message. That is a feed problem: store once, pull on open.
</details>

<details>
<summary>What happens when a gateway node crashes?</summary>

About 150K sockets drop. Clients reconnect to another node with backoff and jitter; stale session entries expire via TTL. No acknowledged message is lost.
</details>

<details>
<summary>How do you avoid a reconnect storm?</summary>

Exponential backoff with full jitter on the client, admission control at the load balancer, a per-node connection budget, and fail-fast 503 with `Retry-After` above 90% utilization.
</details>

<details>
<summary>What breaks first at 10×?</summary>

The gateway fleet and reconnect behavior, then the sequencer. At 300M sockets and 10M messages/s, connection state and per-conversation serialization dominate.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Order | Per-conversation sequencer | **1M/s peak** |
| Store | Cassandra `(conversation_id, bucket, seq)` | **6 TB/day text** |
| Delivery | At-least-once + dedup | **p99 < 100 ms** |
| Send dedup | `(sender_id, client_msg_id)` 24 h | **No visible duplicate** |
| Sync | Per-device cursor + 30-day delta | **500/conv, 5,000 total** |
| Presence | Lazy, heartbeat, coalesced | **1M heartbeats/s** |
| Connections | 200 gateways × 150K sockets | **30M sockets** |
| Media | S3 + CDN, `media_id` in row | **800 TB/day** |
| E2EE | Optional mode, explicit costs | **No server search** |
| 10× | Gateways, then sequencer | **Name the order** |

**The one sentence:** *Sequence once per conversation, store append-only, deliver at-least-once, dedup everywhere, and sync by cursor.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Sequencer** | Single writer that assigns the next `seq` for a conversation |
| **`seq`** | Monotonically increasing per-conversation sequence number; the ordering truth |
| **`client_msg_id`** | Client-generated idempotency key for a send attempt |
| **Delta log** | Per-conversation event stream retained for 30 days for device catch-up |
| **Cursor** | Per-device `last_seq` per conversation |
| **Presence** | Ephemeral online/away/offline state with a short TTL |
| **E2EE** | End-to-end encryption; the server sees ciphertext only |
| **X3DH** | Signal's extended triple Diffie-Hellman key agreement |
| **Double Ratchet** | Per-message key evolution providing forward secrecy |
| **Sender Keys** | Group E2EE scheme with one sender key per member |
| **`LOCAL_QUORUM`** | Cassandra quorum read/write within the local datacenter |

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

- [News feed](news-feed.md) — fanout, pull-based broadcast, and the three-speed format
- [URL shortener](url-shortener.md) — cache hierarchy and hot keys
- [Collaborative document editing](collaborative-document-editing.md) — real-time ordering and CRDTs
- [Notification platform](notification-platform.md) — push delivery and provider failover
- [Cassandra deep dive](../../technologies/cassandra/README.md) — partitions, compaction, quorum reads
- [Redis deep dive](../../technologies/redis/README.md) — TTLs, pub/sub, and session state
- [Kafka deep dive](../../technologies/kafka/README.md) — partitioning and consumer lag

---

*Calibrated to: Principal Engineer interview at WhatsApp / Messenger / Slack — 100M+ DAU, real ordering and delivery failure modes, no single point of failure.*

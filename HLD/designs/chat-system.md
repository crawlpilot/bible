# HLD: Chat / Messaging System

**Design Target:** Principal Engineer bar — WhatsApp / Messenger / Slack  
**Scale:** 100M DAU, 20B messages/day, 30M concurrent WebSocket connections  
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
| F1 | One-to-one and group messaging (up to 1,000 members) |
| F2 | Real-time delivery when online; push notification when offline |
| F3 | Per-conversation total ordering; no duplicates or gaps visible to users |
| F4 | Multi-device sync: phone, tablet, desktop see the same history |
| F5 | Delivery and read receipts, typing indicators, presence |
| F6 | Message edit, delete-for-me, delete-for-everyone |
| F7 | Media attachments (images, video, files) up to 100 MB |
| F8 | Optional end-to-end encryption for 1:1 and group chats |
| F9 | Offline send queue with retry and deduplication |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Message send → delivery | p99 < 100 ms in-region, < 300 ms cross-region |
| NF2 | Availability | 99.99% messaging; 99.9% presence |
| NF3 | Durability | No acknowledged message is lost |
| NF4 | Ordering | Total order per conversation, consistent across devices |
| NF5 | Scale | 1M messages/s peak, 30M concurrent connections |
| NF6 | History | 5 years hot, 10 years archive |
| NF7 | Security | E2EE optional; TLS everywhere; media encrypted at rest |

### Out of Scope

- Voice/video calling (separate real-time media stack)
- Spam classification policy (only hooks)
- Federation across providers
- Compliance archiving for enterprise (mention as a variant)

### The Key Insight

Chat is a **stateful connection problem wrapped around an append-only log per conversation**. The hard parts are not storing messages; they are **assigning a single order**, **delivering at-least-once without visible duplicates**, and **synchronizing an arbitrary number of devices that may be offline for weeks**.

---

## 2. Estimation

### Traffic

```
DAU:                    100M
Messages/day:           20B  (200 per DAU)
Average message rate:   231,000/s
Peak message rate:      1,000,000/s (4.3x)
Concurrent connections: 30M (20M online users × 1.5 devices)
```

> The concurrency figure is deliberately conservative: 20M online users × 1.5 devices = 30M sockets. A gateway node holds 100K–200K idle sockets (epoll/kqueue), so 150–300 gateway nodes cover peak.

### Payload and Storage

```
Message metadata: msg_id 16B, conversation_id 16B, sender_id 16B,
                  seq 8B, type 1B, created_at 8B, ciphertext_ref 32B
                  ≈ 100B overhead
Text body:        200B average (E2EE ciphertext adds ~50B)
Per message:      ~300B

Messages:         20B × 300B = 6 TB/day
Annual:           2.2 PB/year (before compression)
5-year hot:       ~11 PB; compressed ~4–5 PB
Media:            20% of messages × 200 KB = 800 TB/day → S3 lifecycle
```

Media dominates storage and must not be stored in the message database. Only a `media_id` and key material are stored with the message.

### Connection Math

```
30M sockets / 150K per node = 200 gateway nodes
Each node: 150K × 10 KB kernel buffers ≈ 1.5 GB + JVM/heap overhead
Gateway fleet memory: ~200 × 8 GB = 1.6 TB
Heartbeat traffic: 30M / 30s = 1M heartbeats/s — do not put these in Kafka
```

### Read Patterns

```
History load: 100M users × 5 opens/day × 50 messages = 25B message reads/day
Average: 289K reads/s; peak 1.2M/s
Read:write ≈ 1.2:1 for history, but receipts and presence add 3–5x events
```

---

## 3. Storage Strategy

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Message log | Cassandra (or ScyllaDB) | Partition by conversation, clustering by seq; high write throughput |
| Conversation metadata | PostgreSQL / DynamoDB | Membership, roles, settings; transactional changes |
| Per-user inbox | Cassandra | `(user_id, conversation_id)` → last_seq, unread count |
| Per-device sync | Cassandra + Redis | Device cursor, gap detection |
| Session registry | Redis | `user:device → gateway_id`, TTL heartbeat |
| Presence | Redis + pub/sub | Ephemeral, loss-tolerant |
| Media | S3 + CDN | Large immutable objects |
| Event stream | Kafka | Decouples send, fanout, push, receipts |
| Search | Elasticsearch (opt-in) | Message search; E2EE chats excluded |
| Push | APNs / FCM / WebPush | Offline delivery |

### Data Model

**Cassandra: `messages_by_conversation`**

```text
PK: conversation_id
CK: seq (bigint, monotonically increasing per conversation)
Columns: msg_id (uuid), sender_id, type, ciphertext (blob, ≤ 4 KB),
         media_id, created_at, edited_at, deleted_at, client_msg_id
```

Partition size control: a busy group can produce 10K messages/day; a 5-year partition is 18M rows — too large. Use a **time bucket** in the partition key:

```text
PK: (conversation_id, bucket)   bucket = floor(seq / 1_000_000)
CK: seq
```

One million messages per partition is a safe target (typically < 100 MB). The client fetches by seq range and the query planner resolves the bucket.

**Cassandra: `conversation_inbox`**

```text
PK: user_id
CK: conversation_id
Columns: last_seq, last_read_seq, unread_count, muted_until, updated_at
```

This is the user's view of "which conversations have what." It is small: 100M users × 50 conversations × 100B ≈ 500 GB.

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

### Why Cassandra for Messages?

- Write-heavy, append-only, immutable (edits are new versions or tombstones).
- Query pattern is always `partition key + range on clustering key` — the ideal Cassandra shape.
- Linear write scalability; multi-DC replication with `LOCAL_QUORUM`.
- The alternative, PostgreSQL, is viable below ~50K writes/s but requires sharding and vacuum management at 20B messages/day. State the crossover explicitly.

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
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
```

### Send Flow (Online Recipient)

```text
1. Sender device sends SEND frame over its WebSocket:
   {client_msg_id, conversation_id, ciphertext, type, sent_at}
2. Gateway authenticates the connection (token validated at connect),
   attaches user_id/device_id, forwards to Chat Service with an idempotency key.
3. Chat Service:
   a. Checks membership and sender permissions (cached conversation ACL).
   b. Calls Sequencer.assign(conversation_id) → seq.
      - Sequencer is a per-conversation actor: a single writer for that key.
      - Implemented as Kafka partition + in-memory counter, or Redis INCR
        with a durable checkpoint.
   c. Writes the message to Cassandra with (conversation_id, seq).
   d. Writes to each member's inbox (last_seq, unread_count) asynchronously.
   e. Publishes a MessageCommitted event to Kafka (key = conversation_id).
4. Fanout consumer:
   a. Looks up online members in the session registry.
   b. Routes the message to each member's gateway via an internal RPC bus.
   c. Gateway writes a DELIVER frame to every connected device of that user.
   d. Offline members get a push notification (collapsed per conversation).
5. Recipient device sends ACK; Chat Service marks delivered_at and forwards
   a DELIVERY_RECEIPT to the sender.
6. On read, device sends READ(seq); the inbox is updated and a read receipt
   is fanned out.
```

**Why a sequencer per conversation?** Two messages sent concurrently by different members must get a deterministic order. A database auto-increment is global and becomes a bottleneck; a per-conversation counter gives a total order with locality. The sequencer can be:

- **Kafka partition + in-memory counter** (preferred): the partition is the single writer; the counter is recovered from the last committed message on restart.
- **Redis INCR + periodic checkpoint**: simpler, but Redis loss can rewind the counter and create duplicates; use a durable epoch prefix to detect it.
- **Database sequence per conversation**: correct but adds a write per message; acceptable at low volume.

The failure mode to discuss: if the sequencer loses its state, it must never reissue a seq that already exists. Recover from `MAX(seq)` in the message table, then add a safety gap (e.g., +1,000,000) so stale in-flight messages cannot collide.

### Delivery Semantics

| Layer | Guarantee | Mechanism |
|---|---|---|
| Client → server | At-most-once per frame, retried by client | `client_msg_id` dedup |
| Server → storage | Exactly-once effect | Conditional write on `(conversation_id, seq)` |
| Server → recipient | At-least-once | ACK + retry with backoff |
| Recipient → UI | Effectively-once | Client dedup by `msg_id` |
| Receipts | At-least-once, idempotent | Monotonic `max(seq)` updates |

**The honest answer:** end-to-end exactly-once is not achievable over unreliable networks. The system provides **at-least-once delivery plus idempotent dedup**, which is indistinguishable from exactly-once to the user.

---

## 5. API Contracts

### WebSocket Protocol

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

**Backpressure:** the server tracks per-connection outbound queue depth. Above 1,000 pending frames or 5 MB, it drops typing/presence frames first, then stops reading from Kafka for that connection and sends a `SYNC_REQUIRED` hint. Messages are never silently dropped; the client resyncs by seq.

### REST: History and Sync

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

### Conversation Management

```http
POST   /v1/conversations                    { "type": "group", "member_ids": [...] }
POST   /v1/conversations/{id}/members       { "user_ids": [...] }
DELETE /v1/conversations/{id}/members/{uid}
PATCH  /v1/conversations/{id}               { "muted_until": "...", "title": "..." }
```

---

## 6. Detail Deep Dives

### 6.1 Ordering and Idempotency

**The problem:** two users send at the same time; three devices retry; the network reorders frames. Every device must converge on the same sequence.

**Design:**

1. **Client-generated `client_msg_id` (UUIDv7).** The client retries with the same ID until it receives `send_ack`. The server stores `(sender_id, client_msg_id) → msg_id, seq` for 24 hours in Redis with a durable fallback in Cassandra. A retry returns the original ack instead of creating a second message.
2. **Server-assigned `seq` per conversation.** The sequencer is the single writer for that conversation. Messages are committed in seq order.
3. **Client displays optimistic messages** with a "sending" state, keyed by `client_msg_id`. When `send_ack` arrives, it reconciles to the server `msg_id` and `seq`. If the ack never arrives, the client retries; the server dedups.
4. **Recipients order by `seq`, not by `created_at`.** Device clocks are untrusted. `created_at` is display metadata; `seq` is the truth.
5. **Gap detection.** If a device receives seq 105 but its cursor is 100, it calls `/messages?after_seq=100` before rendering 105. This prevents a dropped frame from creating a permanent hole.

**Clock skew:** server timestamps come from a synchronized time source (NTP + monotonic clocks), but ordering never depends on them. A message sent at 10:00:00.900 can receive a lower seq than one sent at 10:00:00.800 if it arrives first; the UI shows server receive time, not device send time, for ordering.

**Duplicate suppression at scale:** the dedup key is `(sender_id, client_msg_id)`. A Bloom filter in front of Redis reduces lookups for the common case, but the authoritative check is the Redis key with a 24-hour TTL. After 24 hours, a retry is treated as a new message — acceptable because clients give up long before that.

### 6.2 Multi-Device Sync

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

**Delta retention:** keep a per-conversation event log for 30 days (Cassandra table `conversation_events` with TTL). Beyond 30 days, a device must do a full reload. This bounds storage while covering realistic offline windows.

**Conflict rules:**

- **Edit vs delete:** delete wins; an edit after delete is rejected.
- **Concurrent edits:** last-writer-wins by seq, with the previous version retained for audit (non-E2EE only).
- **Membership change:** a new member sees history from the join seq unless the group policy allows full history. Store `join_seq` per member; the history query clamps to it.
- **Device removal:** revoke the device's token, delete its sync row, and invalidate its session in Redis. E2EE devices also need key rotation (see §6.4).

### 6.3 Presence at 30M Connections

Presence is deceptively expensive: it is a fan-out problem with a tiny payload and a huge multiplier.

**Naive design:** every user subscribes to all friends' presence; every heartbeat publishes to all subscribers. At 30M connections and 50 friends each, that is 1.5B presence events per heartbeat interval — impossible.

**Design:**

1. **Heartbeat every 30 seconds** over the existing WebSocket. The gateway updates `presence:{user_id}` with a 60-second TTL. No Kafka, no fan-out.
2. **Lazy subscription:** a client subscribes only to the presence of users visible in the current conversation list or chat window (typically 10–50 users), not all friends.
3. **Read-through on open:** when a chat opens, the client fetches presence for the participants in one `MGET`. It then relies on push updates for changes.
4. **Pub/sub per gateway, not per user:** the presence service publishes to a Redis channel keyed by gateway node (`presence:gw:{id}`), and the gateway fans out only to sockets that subscribed to that user. This reduces cross-node messages by the subscription ratio.
5. **Coalescing:** presence changes are debounced for 2 seconds; a user flapping between online/away produces one update per window.
6. **Privacy:** presence visibility is a per-user setting. "Last seen" is rounded (e.g., within 1 hour) for users who hide exact timestamps.

**Reconnect storm:** after a gateway failure, 150K clients reconnect within seconds. Mitigations: exponential backoff with jitter (1–30 s), load balancer slow-start, connection admission control per node, and a "thundering herd" token bucket that accepts 5K new connections/s per node. The session registry is updated on connect; stale entries expire via TTL.

### 6.4 End-to-End Encryption (Optional Mode)

E2EE changes the server's role from "holder of plaintext" to "blind relay + ciphertext store."

| Concern | Design |
|---|---|
| 1:1 key exchange | X3DH (Signal) using long-term identity keys + signed prekeys + one-time prekeys |
| Message encryption | Double Ratchet; per-message keys; forward secrecy and post-compromise security |
| Group encryption | Sender Keys: each member distributes a sender key to the group; one ciphertext per sender per message |
| Multi-device | Each device is a separate E2EE endpoint; the sender encrypts once per recipient device |
| Server storage | Ciphertext only; no search indexing; no server-side moderation |
| Backups | Client-side encrypted backup with a user-held key or HSM-backed key escrow (policy choice) |
| Metadata | Server still sees conversation graph, timestamps, sizes — protect with sealed sender where possible |

**The cost:** group messages require one encryption per recipient device for sender-key distribution, and membership changes trigger key rotation. For a 1,000-member group with 2 devices each, a new member causes 2,000 key distributions. This is why large groups are capped and why E2EE group chat is operationally heavier than plaintext.

**Interview framing:** do not claim E2EE is free. State that it removes server-side search, moderation, and spam detection, and that key management becomes the hard problem. If the product requires those features, use plaintext with TLS or confidential computing instead.

### 6.5 Group Fanout

For a 1,000-member group, a single message becomes 1,000 deliveries. The fanout consumer:

```text
MessageCommitted(conversation_id, seq)
  → load member list (cached, 5 min)
  → partition members into online (session registry) and offline
  → online: group by gateway node, send one RPC per node with a member list
  → offline: enqueue one push per user, collapsed by conversation
  → update inbox rows in batches of 100
```

**Hot group problem:** a 1,000-member group with 100 messages/minute generates 100K deliveries/minute. This is fine. The pathological case is a broadcast channel with 1M members; that is a different product (fanout-on-read, like a news feed), and the design should say so rather than pretending the chat fanout model scales to it.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | WebSocket gateways | 30M sockets, reconnect storms | 200 nodes, admission control, backoff jitter |
| 2 | Sequencer | Per-conversation write serialization | Kafka partition per conversation; batch commits |
| 3 | Cassandra message writes | 1M/s peak | Partition by conversation, RF=3, LOCAL_QUORUM |
| 4 | Fanout consumers | 1M deliveries/s | Batch by gateway, compress, parallel by conversation |
| 5 | Push providers | APNs/FCM rate limits | Collapse notifications, backoff, multi-provider |
| 6 | Redis session registry | 30M keys + 1M heartbeats/s | Shard by user_id, local gateway cache |

### Failure Modes

| Failure | Impact | Behavior |
|---|---|---|
| Gateway node crash | 150K sockets drop | Clients reconnect to another node; session registry TTL expires stale entries; no message loss |
| Redis session registry down | Cannot route to online users | Fall back to push notification; clients resync on reconnect |
| Sequencer restart | Potential seq gap/duplicate | Recover `MAX(seq)`, add safety gap; dedup on `(conversation_id, seq)` |
| Cassandra node loss | Some conversations unavailable | RF=3 quorum; hinted handoff; retry with backoff |
| Kafka partition hot spot | One busy group lags | Key by conversation; isolate large groups to dedicated topics |
| APNs/FCM outage | Offline users get no push | Queue with TTL; fall back to SMS/email for critical; in-app badge on next open |
| Duplicate delivery | Same message twice | Client dedup by `msg_id`; idempotent receipts |
| Clock skew | Wrong displayed order | Order by seq; server timestamps only for display |
| E2EE key loss | Device cannot decrypt history | Re-pair device; encrypted backup; no server recovery by design |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Message ordering | Linearizable per conversation | Single sequencer per conversation |
| Message durability | Strong (quorum write before ack) | No acknowledged message may be lost |
| Delivery | At-least-once | ACK + retry |
| Read receipts | Eventual, monotonic | `max(seq)` updates |
| Presence | Eventual, loss-tolerant | TTL + heartbeat |
| Conversation membership | Strong | Transactional in PostgreSQL |

### Degraded Modes

1. **Push-only mode:** if gateways are overwhelmed, new connections are rejected with `Retry-After`, and existing users continue; offline users get push.
2. **Chronological-only mode:** if edits/deletes events lag, clients still render messages by seq; edits reconcile later.
3. **Reduced presence:** disable presence fanout globally, fall back to on-demand `MGET` when a chat opens. Messaging is unaffected.
4. **Regional failover:** sessions are region-local; on region failure, clients reconnect to the next region and resync from their cursors. Messages are replicated multi-DC with `LOCAL_QUORUM` writes and async cross-region replication; the RPO is seconds, and the client's cursor detects gaps.

---

## 8. Distinctive Features

1. **The sequencer is the core primitive.** Everything else — ordering, sync, dedup, gap detection — follows from a per-conversation monotonic sequence.
2. **At-least-once + idempotency, not exactly-once.** The design is honest about the network and still delivers an exactly-once *user experience*.
3. **Device cursors are first-class.** Multi-device sync is not an afterthought; it drives the data model (`device_sync`, delta retention, reset semantics).
4. **Presence is lazy and coalesced.** Subscribing to all friends is the naive answer that collapses at 30M connections.
5. **E2EE is a mode with explicit costs.** The design states what is lost (search, moderation, server backup) instead of pretending encryption is free.
6. **Group fanout has a documented ceiling.** Beyond ~1,000 members, the product should switch to a broadcast/feed model, not scale the chat fanout.

---

## 9. Follow-Up Interviewer Questions

**Q1: How do you guarantee messages are not lost if the recipient is offline for a month?**  
Messages are durably stored in Cassandra per conversation, independent of recipient state. The inbox row tracks `last_seq`; the device sync endpoint returns everything after its cursor, up to retention. After 30 days, the delta log expires, so the device performs a full history reload. The message itself is retained for 5 years; only the per-device delta is bounded.

**Q2: What happens if the sequencer assigns seq 100 but the Cassandra write fails?**  
The message is not acknowledged to the sender. The sequencer can either reuse seq 100 (if it knows the write failed) or leave a gap. Gaps are safe: recipients detect them and fetch the range; an empty gap is skipped. The sender retries with the same `client_msg_id`, and dedup prevents a duplicate if the original write actually succeeded but the ack was lost.

**Q3: How would you support 1M-member broadcast channels?**  
Do not use chat fanout. Treat the channel as a feed: store the post once, and let subscribers pull on open with a cursor. Online delivery becomes a best-effort notification, not a per-member message write. This is the same push-vs-pull trade-off as a news feed.

**Q4: How do you handle message edits and deletes in E2EE groups?**  
Edits are new encrypted versions referencing `target_seq`; deletes are encrypted control messages. The server cannot verify content, only that the sender is a member. A malicious member could send a delete for someone else's message, so clients must verify the sender against the original message author before applying the delete. This is a protocol-level check, not a server-side one.

**Q5: How do you prevent a reconnect storm from taking down the fleet?**  
Three layers: exponential backoff with full jitter on the client; admission control at the load balancer (token bucket per node); and a connection budget per node with a queue. The gateway also supports "fail fast" — if the node is above 90% of its socket budget, it returns 503 with `Retry-After` so the client tries another node instead of queuing.

**Q6: How would you add message search without breaking E2EE?**  
For plaintext chats, index asynchronously in Elasticsearch. For E2EE, search must happen on-device: the client maintains a local encrypted index (SQLite FTS or a local vector index) built from decrypted messages. The server can provide a searchable-encryption scheme, but that leaks access patterns and is usually rejected. State the trade-off explicitly.

---

## 10. 60-Second Summary

> "Chat is an append-only log per conversation behind a stateful WebSocket fleet. A per-conversation sequencer assigns a total order; messages are stored in Cassandra keyed by conversation and seq, and delivered at-least-once with client-side dedup by message ID. Multi-device sync uses per-device cursors over a 30-day delta log, with full reload on gap. Presence is lazy, heartbeat-based, and coalesced — never fan out to all friends. E2EE is a mode with real costs: no server search, no moderation, and hard key management. The bottlenecks are the gateway fleet, the sequencer, and fanout; the failure modes are reconnect storms and duplicate delivery, both handled with backoff, admission control, and idempotency."

---

**Related:** [News feed](news-feed.md) for fanout and pull-based broadcast, [URL shortener](url-shortener.md) for cache and hot keys, [Collaborative document editing](collaborative-document-editing.md) for real-time ordering and CRDTs.

# HLD: Notification Platform

**Design Target:** Principal Engineer bar — Meta / Amazon / Uber  
**Scale:** 1B notifications/day across push, email, SMS, and in-app  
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
| F1 | Send notifications over push (APNs/FCM/WebPush), email, SMS, and in-app |
| F2 | Template rendering with localization and user-specific variables |
| F3 | Per-user, per-channel, per-category preferences and quiet hours |
| F4 | Deduplication: the same event must not notify a user twice |
| F5 | Rate limiting per user, per campaign, and per provider |
| F6 | Scheduled and timezone-aware delivery |
| F7 | Delivery receipts, bounce handling, and opt-out compliance |
| F8 | Campaign/batch send to audience segments (up to 100M users) |
| F9 | Fallback across channels when a provider fails |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Throughput | 1B/day average, 50K/s peak |
| NF2 | Send latency | p99 < 5 s from event to provider handoff (push) |
| NF3 | Availability | 99.99% ingest; 99.9% delivery |
| NF4 | Duplicate rate | < 0.01% (dedup window 24h) |
| NF5 | Opt-out latency | < 60 s globally (legal requirement) |
| NF6 | Isolation | A campaign cannot starve transactional notifications |
| NF7 | Observability | Per-provider, per-channel, per-category delivery metrics |

### Out of Scope

- Marketing audience segmentation and attribution
- In-app inbox UI (only the delivery API)
- Voice calls
- Full CRM

### The Key Insight

A notification platform is a **fan-out pipeline with a policy layer**. The hard parts are not sending the message; they are **deciding whether to send it** (preferences, quiet hours, rate limits), **not sending it twice** (idempotency), and **still delivering it when the primary provider is down** (failover).

---

## 2. Estimation

### Traffic

```
Notifications/day:   1B
Average/s:           11,574
Peak/s:              50,000 (4.3x)
Channel mix:         push 70%, email 20%, SMS 8%, in-app 2%
Push:                700M/day  = 8,100/s avg, 35K/s peak
Email:               200M/day  = 2,300/s avg, 10K/s peak
SMS:                 80M/day   = 926/s avg, 4K/s peak
In-app:              20M/day   = 231/s avg, 1K/s peak
```

### Storage

```
Notification record: ~1 KB (template id, variables, status, timestamps)
Raw:                 1B × 1 KB = 1 TB/day
30-day hot:          30 TB (Cassandra, RF=3 → 90 TB raw)
Receipts:            1B × 200B = 200 GB/day
Template store:      < 10 GB (PostgreSQL)
Preference store:    500M users × 500B = 250 GB (PostgreSQL + Redis)
Dedup keys:          1B/day × 24h × 100B ≈ 100 GB (Redis)
```

### Fanout Multiplier

A campaign to a 100M-user segment creates 100M notification records. At 50K/s, that is 2,000 seconds (33 minutes) of sustained work. Campaigns must be rate-shaped and isolated from transactional traffic:

```
Priority classes:
  P0 transactional (OTP, security, ride status): 60% capacity reserved
  P1 user-initiated (friend request, comment):   25%
  P2 campaign/marketing:                         15%, preemptible
```

### Latency Budget (push)

| Stage | Budget |
|---|---:|
| Ingest + validation | 20 ms |
| Preference evaluation | 10 ms (Redis) |
| Dedup check | 5 ms (Redis) |
| Rate limit check | 5 ms (Redis Lua) |
| Template render | 15 ms |
| Provider handoff (APNs/FCM) | 200 ms p99 |
| **Total** | **~255 ms** |

The 5-second p99 target covers queueing under load, not the happy path.

---

## 3. Storage Strategy

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Ingest buffer | Kafka | Durable, decoupled, replayable, priority topics |
| Notification state | Cassandra | 1B rows/day, keyed by notification_id, TTL |
| Preferences | PostgreSQL + Redis | Durable source of truth + sub-ms reads |
| Templates | PostgreSQL + S3 | Versioned templates, localized variants, assets |
| Dedup keys | Redis | 24h TTL, atomic SET NX, sharded |
| Rate limit counters | Redis + Lua | Atomic token bucket per key |
| Delivery receipts | Kafka → ClickHouse | Analytics, bounce/complaint tracking |
| Suppression list | Redis + PostgreSQL | Bounced, complained, opted-out addresses |
| Campaign metadata | PostgreSQL | Audience definition, schedule, status |
| Audit log | S3 + Parquet | Compliance, immutable |

### Data Model

**Cassandra: `notifications`**

```text
PK: notification_id (uuid)
Columns: user_id, channel, category, template_id, template_version,
         variables (map), priority, status, scheduled_at, sent_at,
         provider, provider_message_id, error_code, dedup_key
TTL: 90 days
```

**Cassandra: `notifications_by_user`**

```text
PK: (user_id, bucket)      bucket = YYYY-MM
CK: created_at DESC, notification_id
```

Used for the in-app inbox and support queries.

**PostgreSQL: `preferences`**

```sql
CREATE TABLE preferences (
    user_id       UUID NOT NULL,
    category      TEXT NOT NULL,   -- 'security','social','marketing',...
    channel       TEXT NOT NULL,   -- 'push','email','sms','in_app'
    enabled       BOOLEAN NOT NULL DEFAULT true,
    quiet_hours   JSONB,           -- {"start":"22:00","end":"08:00","tz":"America/Los_Angeles"}
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, category, channel)
);
```

**PostgreSQL: `suppression_list`**

```sql
CREATE TABLE suppression_list (
    channel       TEXT NOT NULL,
    address_hash  TEXT NOT NULL,   -- hash of email/phone/token
    reason        TEXT NOT NULL,   -- hard_bounce|complaint|opt_out|invalid_token
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (channel, address_hash)
);
```

**Redis keys:**

```text
dedup:{event_id}:{user_id}:{channel}   → "1", TTL 24h, SET NX
rl:{user_id}:{channel}:{minute}        → counter, TTL 2 min
rl:{campaign_id}:{provider}            → counter, TTL 1 min
pref:{user_id}                         → hash of category:channel:enabled, TTL 1h
suppress:{channel}:{address_hash}      → "1", TTL 1h (backed by PG)
```

### Why Cassandra for Notification State?

1B writes/day with a simple key lookup and a 90-day TTL is a classic Cassandra shape. The alternative — PostgreSQL — would need heavy partitioning and vacuum management. Preferences stay in PostgreSQL because they are small, relational, and require transactional updates (a user toggling settings must see the change immediately).

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
    subgraph Producers
        SVC[Product Services<br/>OTP, ride, social]
        CAMP[Campaign Service]
        SCH[Scheduler]
    end

    subgraph Ingest
        API[Notification API<br/>validate, idempotency]
        K[(Kafka<br/>notifications-p0/p1/p2)]
    end

    subgraph Policy
        ORCH[Orchestrator]
        PREF[Preference Service<br/>+ Redis cache]
        DEDUP[Dedup Service<br/>Redis SET NX]
        RL[Rate Limiter<br/>Redis Lua]
        QH[Quiet Hours<br/>timezone eval]
        SUPP[Suppression Check]
    end

    subgraph Rendering
        TPL[Template Service<br/>localization, variables]
        REN[Renderer<br/>HTML/text/push payload]
    end

    subgraph Channels
        PUSH[Push Router<br/>APNs / FCM / WebPush]
        EMAIL[Email Router<br/>SES / SendGrid]
        SMS[SMS Router<br/>Twilio / SNS]
        INAPP[In-App Router]
    end

    subgraph Feedback
        RCPT[Receipt Processor]
        CH[(ClickHouse<br/>delivery metrics)]
        S3[(S3<br/>audit + raw)]
    end

    SVC --> API
    CAMP --> API
    SCH --> API
    API --> K
    K --> ORCH
    ORCH --> PREF
    ORCH --> DEDUP
    ORCH --> RL
    ORCH --> QH
    ORCH --> SUPP
    ORCH --> TPL --> REN
    REN --> PUSH
    REN --> EMAIL
    REN --> SMS
    REN --> INAPP
    PUSH --> RCPT
    EMAIL --> RCPT
    SMS --> RCPT
    RCPT --> CH
    RCPT --> S3
```

### Send Flow

```text
1. Producer POSTs /v1/notifications with:
   {event_id, user_id, category, template_id, variables, channels, priority}
2. API validates schema, resolves the user's addresses (device tokens, email,
   phone) from the profile service, and writes one Kafka message per
   (user, channel) with a deterministic notification_id.
3. Orchestrator (consumer group per priority):
   a. Suppression check: is the address on a hard-bounce/opt-out list?
   b. Preference check: is this category enabled on this channel?
   c. Quiet hours: if the user's local time is inside quiet hours and the
      notification is not P0, defer to the next allowed window.
   d. Dedup: SET NX dedup:{event_id}:{user_id}:{channel} with 24h TTL.
      If it already exists, ACK and stop.
   e. Rate limit: token bucket per (user, channel, category). If exceeded,
      either drop (marketing) or defer (transactional digest).
   f. Render the template with variables and locale.
   g. Hand off to the channel router.
4. Channel router selects a provider (primary/fallback), calls the provider
   API with a timeout and idempotency key, and records the provider message id.
5. Receipt processor consumes provider webhooks (delivered, bounced, opened,
   complained, opted out) and updates state + suppression lists.
```

### Priority and Isolation

Kafka topics are separated by priority (`notifications-p0`, `p1`, `p2`), each with its own consumer pool and provider quota. A marketing campaign cannot consume P0 capacity because:

- P0 consumers have reserved concurrency and separate provider credentials/quotas.
- The orchestrator's rate limiter reserves 60% of provider throughput for P0.
- If P0 lag exceeds 30 seconds, P2 consumers are paused automatically.

This is the single most important reliability decision in the platform. Without it, a Black Friday campaign delays password-reset emails.

---

## 5. API Contracts

### Send Notification

```http
POST /v1/notifications
Authorization: Bearer <service-token>
Idempotency-Key: <event_id>:<user_id>

{
  "event_id": "evt_01J8...",
  "user_id": "usr_123",
  "category": "security",
  "template_id": "password_reset_v3",
  "variables": { "reset_link": "https://...", "expires_min": 15 },
  "channels": ["email", "push"],
  "priority": "p0",
  "scheduled_at": null
}
```

```json
202 Accepted
{
  "notification_ids": {
    "email": "ntf_01J8a...",
    "push": "ntf_01J8b..."
  },
  "status": "queued"
}
```

Errors: `400` invalid template/variables, `404` user not found, `409` duplicate event (returns existing ids), `422` unsupported channel, `429` producer rate limited.

### Batch / Campaign

```http
POST /v1/campaigns
{
  "name": "December product update",
  "audience": { "segment_id": "seg_42" },
  "template_id": "product_update_v1",
  "channels": ["email", "in_app"],
  "priority": "p2",
  "schedule_at": "2026-12-07T17:00:00Z",
  "rate_limit_per_second": 20000
}
```

The campaign service materializes the audience into a Kafka topic in pages of 10K, respecting the configured rate. It never holds 100M user IDs in memory.

### Preferences

```http
GET  /v1/users/{user_id}/preferences
PUT  /v1/users/{user_id}/preferences
```

```json
{
  "preferences": [
    { "category": "marketing", "channel": "email", "enabled": false },
    { "category": "social", "channel": "push", "enabled": true },
    { "category": "security", "channel": "sms", "enabled": true }
  ],
  "quiet_hours": { "start": "22:00", "end": "08:00", "tz": "America/Los_Angeles" }
}
```

**P0 exception:** security and transactional categories bypass quiet hours and marketing opt-outs, but never bypass a hard bounce, a legal opt-out, or a channel-level disable.

### Receipts Webhook

```http
POST /internal/receipts/{provider}
{
  "provider_message_id": "abc123",
  "event": "bounced",
  "bounce_type": "permanent",
  "timestamp": "2026-12-06T10:00:00Z"
}
```

---

## 6. Detail Deep Dives

### 6.1 Idempotency and Deduplication

**The problem:** producers retry on timeout; Kafka delivers at-least-once; a campaign may be resumed after a crash. Users must not receive the same notification twice.

**Three layers:**

1. **Producer idempotency:** the API accepts an `Idempotency-Key` and stores `key → notification_ids` for 24 hours in Redis + PostgreSQL. A retry returns the original response.
2. **Pipeline dedup:** the orchestrator performs `SET NX dedup:{event_id}:{user_id}:{channel}` with a 24-hour TTL. This catches duplicate Kafka messages and overlapping campaigns.
3. **Provider idempotency:** where supported, pass a deterministic idempotency key (e.g., `notification_id`) to the provider. APNs and FCM do not offer true idempotency, so the first two layers are the real protection.

**Dedup key design:**

```text
event_id  = stable ID of the business event (e.g., order shipped, comment created)
user_id   = recipient
channel   = push/email/sms/in_app
```

Do **not** use a random notification_id as the dedup key — a retry generates a new one and defeats the purpose. The event_id must be generated by the producer before the first attempt.

**Digest semantics:** some categories (e.g., "3 friends liked your post") should coalesce rather than dedup. The orchestrator supports a `digest_key` that accumulates events for a window (e.g., 15 minutes) and renders one notification. This is a product feature, not a correctness mechanism.

**Failure window:** if Redis loses the dedup key, a duplicate is possible. Mitigation: Cassandra stores `dedup_key` with a unique constraint per day partition, checked on the final write. This is slower but only on the write path after rendering, and it closes the Redis-loss gap.

### 6.2 Preference Evaluation at Scale

Preferences are read on every notification (1B/day), so the hot path must be memory-bound.

**Cache design:**

- `pref:{user_id}` is a Redis hash of `category:channel → 0/1`, plus quiet hours, with a 1-hour TTL.
- On a cache miss, load all rows for the user from PostgreSQL (typically < 50 rows) and populate the hash.
- Preference updates write PostgreSQL, then delete the Redis key (write-through invalidate). The next read repopulates.
- **Opt-outs are different:** an unsubscribe must take effect globally within 60 seconds, including in-flight campaigns. The suppression list is checked separately in Redis with a 1-hour TTL, and unsubscribe events publish to a fan-out channel that invalidates all campaign workers' local caches.

**Quiet hours evaluation:**

```text
user tz = from profile (IANA zone)
local_now = UTC now converted to user tz
if quiet_hours and local_now in [start, end):
    if priority == p0: send
    else: schedule at end of window + random jitter (0–15 min)
```

**DST edge cases:** quiet hours are wall-clock times. On DST transition days, a window can be 23 or 25 hours; use the IANA database and evaluate in local time, not fixed UTC offsets. A 22:00–08:00 window on a "spring forward" day is 9 hours, not 10.

**Precedence rules (must be explicit):**

```
1. Legal suppression (opt-out, hard bounce, invalid token) → never send
2. Channel disabled at account level → never send
3. Category disabled by user → do not send (except P0)
4. Quiet hours → defer (except P0)
5. Rate limit → drop or defer by priority
6. Dedup → drop duplicate
7. Otherwise send
```

Ordering matters: a user who opted out of marketing must not receive a marketing message even if the category flag is stale; legal suppression wins.

### 6.3 Provider Failover and Deliverability

**Push:**

| Provider | Role | Failover |
|---|---|---|
| APNs | iOS primary | No alternative for iOS; retry with backoff, collapse by `apns-collapse-id` |
| FCM | Android primary | No alternative; retry, use topic messaging for campaigns |
| WebPush | Browser | Standard endpoint; retry |

Push has no second provider per platform, so the failure strategy is **queue + backoff + collapse**, not failover. If APNs is down, hold messages for up to 30 minutes, then drop non-critical ones and surface an in-app badge on next open.

**Email:** use two providers (e.g., SES primary, SendGrid secondary) behind a router.

```text
send():
  try primary with 2s timeout
  on 5xx/timeout:
    if circuit breaker for primary is open → secondary
    else retry primary once with jitter, then secondary
  record provider + latency + result
```

Circuit breaker: 50% error rate over 30 seconds opens the breaker for 60 seconds, with a half-open probe. Per-provider, per-region.

**SMS:** two aggregators, with per-country routing. Some countries require local sender IDs; the router picks a provider that supports the destination and the sender ID.

**Deliverability (email):**

- Authenticate every sending domain with SPF, DKIM, and DMARC.
- Separate IP pools for transactional vs marketing; warm up new IPs gradually.
- Monitor bounce rate (hard > 2% is a problem), complaint rate (> 0.1% is a problem), and inbox placement.
- Process bounces and complaints within minutes; add hard bounces and complainers to the suppression list permanently.
- Honor `List-Unsubscribe` headers and one-click unsubscribe (Gmail/Yahoo requirements).

**Token hygiene (push):** device tokens rotate when apps are reinstalled or restored. On `UNREGISTERED`/`BadDeviceToken`, remove the token immediately and mark the device as needing re-registration. A stale token list inflates send volume and hurts provider reputation.

### 6.4 Campaign Fanout Without Melting the Platform

A 100M-user campaign is a different workload from transactional notifications.

**Design:**

1. **Audience materialization:** the segmentation service writes user IDs to a partitioned S3 file or a Kafka topic, not to the campaign service's memory.
2. **Rate-shaped fanout:** a campaign worker reads the audience in pages of 10K and publishes to the P2 topic at a configured rate (e.g., 20K/s). It uses a token bucket and respects provider quotas.
3. **Idempotent progress:** each page carries a `campaign_id + page_offset`; on restart, the worker resumes from the last committed offset. Dedup keys prevent re-sends if a page is replayed.
4. **Preemption:** P2 consumers yield to P0/P1. If P0 lag > 30 s, P2 is paused. Campaigns are explicitly preemptible.
5. **Kill switch:** a campaign can be paused or cancelled; workers check a Redis flag every page and stop within 10 seconds.
6. **Forecasting:** before launch, estimate provider quota usage and delivery time. If the campaign would exceed the daily email quota, split it across days or reduce the audience.

**The failure to avoid:** a campaign that saturates the orchestrator and delays password resets. Isolation by topic, consumer pool, and provider quota is the answer.

### 6.5 Exactly-Once vs At-Least-Once: The Honest Contract

The platform guarantees **at-least-once handoff to the provider with deduplication**, not end-to-end exactly-once. Reasons:

- APNs/FCM do not support idempotency keys.
- A timeout after the provider accepted the message is indistinguishable from a failure.
- Email/SMS providers may retry internally.

The practical contract:

| Stage | Guarantee |
|---|---|
| Producer → API | Idempotent via key (24h) |
| API → Kafka | At-least-once |
| Kafka → orchestrator | At-least-once, deduped |
| Orchestrator → provider | At-least-once, provider idempotency where available |
| Provider → user | Best effort, governed by provider |

Measure the duplicate rate: `duplicate_receipts / total_receipts`. Target < 0.01%. If it rises, inspect the dedup TTL, Redis eviction policy, and campaign replay logic.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Provider quotas | APNs/FCM/email/SMS rate limits | Priority reservation, backoff, multi-provider for email/SMS |
| 2 | Orchestrator CPU | Template rendering at 50K/s | Cache compiled templates, pool renderers, pre-render static parts |
| 3 | Redis dedup/rate limit | 50K ops/s × 4 checks | Pipeline checks, local counters for rate limits, shard by user |
| 4 | Preference cache | 1B reads/day | 1h TTL, local cache per orchestrator, invalidate on update |
| 5 | Cassandra writes | 1B rows/day | Partition by notification_id, TTL, async receipt updates |
| 6 | Campaign fanout | 100M recipients | Page from S3/Kafka, rate shape, preemptible P2 |

### Failure Modes

| Failure | Impact | Behavior |
|---|---|---|
| APNs/FCM outage | iOS/Android push delayed | Queue up to 30 min, collapse, fall back to in-app badge/email for P0 |
| Email provider outage | Email delayed | Circuit breaker → secondary provider; queue overflow to S3 |
| Redis down | Dedup/rate limit unavailable | Fail closed for marketing (drop), fail open for P0 with local dedup; alert |
| Preference service down | Cannot evaluate preferences | Serve stale cache up to 1h; block marketing if cache is cold; P0 uses defaults |
| Kafka backlog | Delays across priorities | P0 reserved consumers; autoscale; pause P2; shed low-priority load |
| Duplicate campaign replay | Users get repeats | Campaign offset checkpoint + dedup keys + kill switch |
| Stale push tokens | Wasted sends, provider penalties | Prune on UNREGISTERED; re-register prompt in app |
| Template bug | Wrong/missing variables | Schema validation at publish time; canary 1% of traffic; instant rollback |
| Opt-out not propagated | Legal/compliance risk | Suppression check is first and cached with short TTL; unsubscribe event invalidates caches |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Preference update | Read-your-writes | User expects the toggle to work immediately |
| Opt-out | Global within 60 s | Legal requirement |
| Dedup | Best effort, 24h window | Duplicate rate target |
| Delivery receipt | Eventual | Provider webhooks are delayed |
| Campaign audience | Snapshot at launch | Deterministic, resumable |

### Degraded Modes

1. **Transactional-only mode:** pause all P1/P2 traffic, keep P0. This is the default under provider stress.
2. **Email-only mode:** if push is down, send P0 notifications by email (if the user has an address and the category allows it).
3. **Digest mode:** if rate limits are exceeded, coalesce non-urgent notifications into a single digest rather than dropping them.
4. **Local dedup:** if Redis is unavailable, use an in-process LRU with a 10-minute window; accept a small duplicate risk rather than blocking P0.

---

## 8. Distinctive Features

1. **Policy before delivery.** The orchestrator evaluates suppression, preferences, quiet hours, dedup, and rate limits in a defined order. Most candidates jump straight to "send."
2. **Priority isolation is physical** — separate topics, consumer pools, and provider quotas, not just a priority field.
3. **The dedup key is the business event,** not the notification ID. This is the difference between real idempotency and wishful thinking.
4. **Opt-out latency is a first-class SLO** because it is a legal requirement, not a nice-to-have.
5. **Campaigns are preemptible and resumable.** They page from durable storage, checkpoint offsets, and stop on a kill switch.
6. **The platform is honest about at-least-once.** It measures duplicates instead of claiming exactly-once.

---

## 9. Follow-Up Interviewer Questions

**Q1: How do you prevent a marketing campaign from delaying password reset emails?**  
Physical isolation: separate Kafka topics, consumer pools, and provider credentials/quotas. P0 has reserved concurrency (60% of provider throughput); P2 is paused automatically when P0 lag exceeds 30 seconds. A priority field alone is not isolation.

**Q2: A user unsubscribes while a 100M-recipient campaign is running. How fast does it take effect?**  
The unsubscribe writes to the suppression list (PostgreSQL), deletes the Redis cache, and publishes an invalidation event. Campaign workers check the suppression list per message (Redis, 1-hour TTL but invalidated immediately) and also check a campaign-level opt-out set refreshed every 30 seconds. Worst case is under 60 seconds; the target is 10.

**Q3: How do you handle a provider that accepts the request but never sends a receipt?**  
Treat "accepted but no receipt" as unknown, not delivered. After a timeout (e.g., 5 minutes for push, 24 hours for email), mark the notification `unknown` and, for P0, attempt a fallback channel. Do not retry indefinitely — that causes duplicates and provider penalties.

**Q4: How would you support 10× the volume?**  
Partition Kafka by user_id, scale orchestrators horizontally, shard Redis by user_id, and negotiate provider quota increases. The binding constraint is almost always provider throughput, not the platform's compute. Add providers for email/SMS; push has no alternative per platform, so invest in collapse/digest.

**Q5: How do you test the preference precedence rules?**  
A decision table with all combinations of suppression, channel disable, category disable, quiet hours, rate limit, dedup, and priority. Property-based tests assert invariants: a suppressed address is never sent; P0 bypasses quiet hours but not suppression; dedup always wins over a second send. Run the table as a unit test and as a pre-deploy gate.

**Q6: How do you measure notification quality?**  
Delivery rate, bounce/complaint rate per provider and domain, click-through and conversion per category, unsubscribe rate, and duplicate rate. Guardrails: P0 latency, provider error rate, and opt-out processing time. A campaign that raises clicks but also raises complaints is a regression.

---

## 10. 60-Second Summary

> "A notification platform is fan-out plus policy. Producers publish events to priority-separated Kafka topics; the orchestrator checks suppression, preferences, quiet hours, dedup, and rate limits in that order, renders a localized template, and hands off to a channel router. Email and SMS have two providers behind a circuit breaker; push has one per platform, so the strategy is queue, backoff, and collapse. Dedup keys are business event IDs with a 24-hour window, and the platform measures its duplicate rate instead of claiming exactly-once. Campaigns are preemptible, resumable, and physically isolated from transactional traffic. The hard parts are preference precedence, opt-out latency, and provider failure — not the send API."

---

**Related:** [News feed](news-feed.md) for large-audience fanout, [Chat system](chat-system.md) for push and presence, [Rate limiter](rate-limiter.md) for token-bucket design.

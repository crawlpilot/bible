# HLD: Notification Platform

> **1B notifications a day. Four channels. The message is the easy part.**
>
> The hard part is deciding whether to send, guaranteeing you do not send twice, and still delivering when the provider is down.

**Scale:** 1B/day · 50K/s peak · 500M users · 4 channels<br>
**Target:** Principal / Staff Engineer — Meta, Amazon, Uber<br>
**Framework:** RESHADED · **Scope:** ingest, policy, render, deliver, confirm<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Kafka](../../technologies/kafka/README.md) · [Redis](../../technologies/redis/README.md) · [PostgreSQL](../../technologies/postgresql/README.md) · [ClickHouse](../../technologies/clickhouse/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure · ⬜ external provider

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the policy gate and the delivery path |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend the precedence order and the delivery contract |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Choose the channel
- [ ] Debug the design
- [ ] Interview simulator
- [ ] Flashcards
- [ ] Teach-back challenge

> [!TIP]
> This page is built around a **policy gate**, not an API. Every `Choose`, `Predict`, and `Interrupt` block has a hidden answer. Commit before you open it.

---

## The 30-Second Version

**Problem.** A notification platform is a fan-out pipeline with a policy layer. At 1B/day across four channels, sending is cheap and deciding is expensive: preferences, quiet hours, rate limits, deduplication, and legal suppression all sit between the event and the send.

**Solution.** Priority-separated Kafka topics feed an orchestrator that runs a fixed precedence ladder — suppression, channel disable, category, quiet hours, rate limit, dedup — then renders a localized template and hands off to a channel router with a circuit breaker.

**Hardest part.** Idempotency. Providers offer collapse keys, not exactly-once. The platform must dedup on the business event, accept at-least-once handoff, and measure the duplicate rate instead of claiming a guarantee it cannot keep.

**One sentence.** *Policy before delivery, dedup on the event, isolate the urgency, and measure the duplicates.*

> [!IMPORTANT]
> The platform is a policy engine that happens to send messages. The order of the policy checks is the design, and legal suppression always wins.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Volume | **1B/day → 11.6K/s avg, 50K/s peak** | Sizes Kafka, orchestrators, and provider contracts |
| Send latency | **p99 < 5 s event → provider handoff** | The SLO includes queueing, not just the happy path |
| Duplicate rate | **< 0.01%, 24 h dedup window** | The honest replacement for exactly-once |
| Opt-out latency | **< 60 s globally** | A legal requirement, not a preference |
| Priority split | **60 / 25 / 15 capacity** | P0 gets six times its volume share |

---

## The Big Picture

```mermaid
flowchart LR
    P[Producer] --> A[Notification API]
    A --> K[(Kafka<br/>P0 / P1 / P2)]
    K --> O[Orchestrator<br/>policy gate]
    O --> R[Renderer]
    R --> C[Channel router]
    C --> X[Provider<br/>APNs / FCM / SES]
    X -.->|receipts| O

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef external fill:#ECEFF1,stroke:#546E7A,color:#263238

    class P,A client
    class O,R,C write
    class K storage
    class X external
```

**Producers never talk to a provider; providers never talk to producers.** Kafka absorbs the burst and the retries. The orchestrator is where every policy decision happens, and the receipt loop is what turns "accepted" into "delivered".

### Follow One Notification

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | Producer publishes an event with a stable `event_id` | Product service |
| **T+8 ms** | One Kafka record per `(user, channel)` is written | Kafka P0 |
| **T+20 ms** | Ingest validation and address resolution complete | Notification API |
| **T+30 ms** | Suppression and preference checks pass | Policy |
| **T+35 ms** | Dedup `SET NX` wins; a 24 h window opens | Redis |
| **T+55 ms** | Template rendered and handed off with an idempotency key | Renderer → router |
| **T+255 ms** | Provider accepts at p99 | APNs / SES |
| **T+2 s** | Delivery receipt arrives and status is updated | Receipt processor |

> [!TIP]
> Notice what is missing: no synchronous fan-out to 100M users, no provider call from the API, and no retry inside the request. The producer's request ends at Kafka.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Policy precedence** | "Check the user's preferences" | An ordered ladder where legal suppression beats everything; P0 bypasses quiet hours but never suppression |
| 2 | **Exactly-once delivery** | "Pass an idempotency key to APNs" | At-least-once handoff plus dedup on the business event, a durable backstop, and a measured duplicate rate |
| 3 | **Provider failure** | "Retry until it works" | Priority isolation, collapse, circuit breakers, and a fallback channel for P0 |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can name the order of the checks and the failure behavior of each. "Send the notification" is the answer to a different, easier question.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is the platform described as a policy engine rather than a delivery service?</summary>

Because at 1B/day, delivery is a solved commodity through APNs, FCM, SES, and Twilio. The value and the risk are in the decisions: who should receive this, on which channel, at what time, and whether it was already sent. A delivery service that ignores policy sends duplicates, violates opt-outs, and wakes people at 3 a.m.

</details>

<details>
<summary>Why does dedup key on the event rather than the notification?</summary>

A retry generates a new notification ID, so keying on it guarantees the duplicate. The business event — "order shipped for order 123" — is stable across retries, replays, and overlapping campaigns.

</details>

<details>
<summary>What is the one sentence that captures the design?</summary>

*Policy before delivery, dedup on the event, isolate the urgency, and measure the duplicates.*

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand the volume, the state, the fan-out multiplier, and why priority isolation is a capacity decision rather than a flag.

### 1.1 Requirements: Separate Transactional, Social, and Marketing

**Functional**

| # | Requirement |
|---|---|
| F1 | Send over push (APNs/FCM/WebPush), email, SMS, and in-app |
| F2 | Template rendering with localization and per-user variables |
| F3 | Per-user, per-channel, per-category preferences and quiet hours |
| F4 | Deduplication: the same event must not notify a user twice |
| F5 | Rate limiting per user, per campaign, and per provider |
| F6 | Scheduled and timezone-aware delivery |
| F7 | Delivery receipts, bounce handling, and opt-out compliance |
| F8 | Campaign send to audience segments of up to 100M users |
| F9 | Fallback across channels when a provider fails |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Throughput | 1B/day average, 50K/s peak |
| NF2 | Send latency | p99 < 5 s event to provider handoff (push) |
| NF3 | Availability | 99.99% ingest; 99.9% delivery |
| NF4 | Duplicate rate | < 0.01%, 24 h dedup window |
| NF5 | Opt-out latency | < 60 s globally |
| NF6 | Isolation | A campaign cannot starve transactional traffic |
| NF7 | Observability | Per-provider, per-channel, per-category delivery metrics |

**Out of scope:** audience segmentation and attribution, the in-app inbox UI, voice calls, and full CRM.

> [!NOTE]
> **Interview lens:** Separate the **transactional path** (OTP, security, ride status), the **social path** (comments, follows), and the **marketing path** (campaigns). They share infrastructure but not SLOs, not capacity, and not failure policy.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| Notifications/day | Stated | **1B** |
| Average rate | 1B / 86,400 s | **11,574/s** |
| Peak rate | 4.3× average | **50,000/s** |
| Push | 70% | **700M/day, 35K/s peak** |
| Email | 20% | **200M/day, 10K/s peak** |
| SMS | 8% | **80M/day, 4K/s peak** |
| In-app | 2% | **20M/day, 1K/s peak** |

**Storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Notification record | Template id, variables, status, timestamps | **~1 KB** |
| Raw records | 1B × 1 KB | **1 TB/day** |
| 30-day hot set | 30 × 1 TB | **30 TB** |
| With RF=3 | 30 TB × 3 | **90 TB** |
| Receipts | 1B × 200 B | **200 GB/day** |
| Dedup keys | 1B × 100 B, 24 h | **~100 GB** |
| Preferences | 500M users × 500 B | **250 GB** |

**Priority capacity**

| Class | Assumed volume share | Reserved capacity | Example |
|---|---:|---:|---|
| P0 transactional | 10% | **60% → 30K/s** | OTP, security alert, ride status |
| P1 user-initiated | 40% | **25% → 12.5K/s** | comment, follow, DM |
| P2 campaign | 50% | **15% → 7.5K/s**, preemptible | product update, weekly digest |

**Latency budget (push, happy path)**

| Stage | Budget |
|---|---:|
| Ingest and validation | 20 ms |
| Preference evaluation | 10 ms |
| Dedup check | 5 ms |
| Rate limit check | 5 ms |
| Template render | 15 ms |
| Provider handoff p99 | 200 ms |
| **Total** | **255 ms** |

<details>
<summary>Show the derivations and the fan-out correction</summary>

**Why 11,574/s average**

```text
1,000,000,000 / 86,400 s = 11,574/s
Peak = 4.3 × average = 49,800/s ≈ 50K/s
```

The 4.3× peak-to-average ratio comes from timezone stacking: 8 a.m. in Europe, noon in the US, and 8 p.m. in Asia do not align, but marketing sends and morning digests do.

**Why P0 gets 60% of capacity for 10% of volume**

```text
P0 volume:    100M/day  = 1,160/s average, ~10K/s peak
P0 capacity:  60% × 50K/s = 30K/s
Headroom:     3× the P0 peak
```

The reservation is not sized to average volume; it is sized to the worst plausible security event. A credential-stuffing wave or a payment outage can triple OTP volume in minutes, and those messages cannot queue behind a promotion.

**The campaign time nobody quotes**

```text
100M-recipient campaign at full platform capacity:
  100M / 50K/s = 2,000 s = 33 minutes

The same campaign at its actual P2 share:
  100M / (15% × 50K/s) = 100M / 7,500/s = 13,333 s = 3.7 hours

The same campaign if email-only at the email provider's 10K/s peak:
  100M / 10K/s = 10,000 s = 2.8 hours
```

A campaign never gets the whole platform. The honest answer is hours, not minutes, and provider quota can bind before platform capacity. That is why campaigns are scheduled and rate-shaped, not fired.

**Why the dedup set is only ~100 GB**

```text
1B keys/day × 100 B = 100 GB
Retention is 24 h, so the steady-state set is one day of keys
```

The set is large in operations but small in bytes. The hard part is the 50K/s `SET NX` rate, not the memory.

</details>

> [!TIP]
> **Anchor:** 1B/day is **11.6K/s average and 50K/s peak**, and a 100M campaign takes **3.7 hours at its reserved share**, not 33 minutes. If a design decision does not protect the P0 path or reduce duplicate sends, it is not a principal-level notification decision.

### 1.3 The Key Choice: Priority Isolation and a Fixed Precedence Ladder

| Layer | Technology | Why |
|---|---|---|
| Ingest buffer | Kafka, one topic per priority | Durable, replayable, physically isolated |
| Notification state | Cassandra, TTL 90 days | 1B writes/day, key lookup, cheap expiry |
| Preferences | PostgreSQL + Redis | Durable truth, sub-millisecond reads |
| Templates | PostgreSQL + S3 | Versioned, localized, asset storage |
| Dedup keys | Redis, 24 h TTL | Atomic `SET NX`, sharded by user |
| Rate limits | Redis + Lua | Atomic token bucket per key |
| Receipts | Kafka → ClickHouse | Bounce and complaint analytics |
| Suppression | Redis + PostgreSQL | Legal list, fast check, durable |
| Campaign state | PostgreSQL + S3 | Audience snapshot, resumable offsets |

**Why Cassandra for notification state?** 1B writes/day with a single-key lookup and a 90-day TTL is its natural shape. PostgreSQL would need heavy partitioning and vacuum management for the same volume. Preferences stay relational because they are small and a toggle must be durable immediately.

**Why separate topics per priority?** A priority field inside one topic still shares a consumer pool, a retry budget, and a provider quota. Isolation has to be physical: separate topics, separate consumer groups, separate provider credentials. This is the single most important reliability decision on the page.

| Decision | Rejected alternative | Why |
|---|---|---|
| One topic per priority | One topic with a `priority` header | A header does not reserve capacity or stop head-of-line blocking |
| Dedup on `event_id` | Dedup on `notification_id` | Retries create new notification IDs and defeat the check |
| At-least-once plus measurement | Claim exactly-once | Providers cannot honor it; a false claim hides duplicates |
| Redis for preferences with 1 h TTL | Read PostgreSQL per send | 1B reads/day against PostgreSQL is a self-inflicted outage |

### Predict Before You Scroll

> **Predict:** Why not put every notification on one Kafka topic and sort by priority inside the consumer?

<details>
<summary>Reveal</summary>

Because a shared consumer pool and a shared provider quota are the actual constraints. A P2 backlog would occupy consumer threads and provider connections; a `priority` field cannot preempt work already in flight. Separate topics give separate consumer groups, separate autoscaling, and separate provider credentials, which is the only way to guarantee that a campaign cannot delay a password reset.

</details>

### Checkpoint 2 — The Math

<details>
<summary>Why is a 100M campaign 3.7 hours, not 33 minutes?</summary>

33 minutes assumes the campaign gets all 50K/s. It gets 15% of capacity as P2, which is 7,500/s, so 100M recipients take 13,333 s ≈ 3.7 hours. Provider quota can make it longer. The number that matters for planning is the reserved share, not the platform total.

</details>

<details>
<summary>Why does P0 get 60% of capacity for 10% of volume?</summary>

Because the reservation is sized to the worst plausible security event, not to average volume. A payment outage or credential-stuffing wave can triple OTP volume in minutes, and those messages have the tightest latency SLO and the highest cost of failure.

</details>

<details>
<summary>Why is the dedup set only 100 GB at 1B notifications a day?</summary>

Each key is about 100 bytes and the TTL is 24 hours, so the steady-state set is one day of keys: 1B × 100 B = 100 GB. The memory is manageable; the 50K/s atomic write rate is the real constraint.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the policy gate and the channel router, and know which state is cached, which is durable, and which is legal.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Producers
        SVC[Product services<br/>OTP, ride, social]
        CAMP[Campaign service]
        SCH[Scheduler]
    end

    subgraph Ingest
        API[Notification API<br/>validate, idempotency]
        K[(Kafka<br/>p0 / p1 / p2)]
    end

    subgraph Policy
        ORCH[Orchestrator]
        PREF[Preference service<br/>Redis cache]
        DEDUP[Dedup<br/>SET NX]
        RL[Rate limiter<br/>Redis Lua]
        QH[Quiet hours<br/>timezone eval]
        SUPP[Suppression check]
    end

    subgraph Render
        TPL[Template service]
        REN[Renderer<br/>HTML / push payload]
    end

    subgraph Delivery
        PUSH[Push router]
        EMAIL[Email router]
        SMS[SMS router]
        INAPP[In-app router]
    end

    subgraph Feedback
        RCPT[Receipt processor]
        CH[(ClickHouse)]
        AUD[(S3 audit)]
    end

    SVC --> API
    CAMP --> API
    SCH --> API
    API --> K --> ORCH
    ORCH --> SUPP
    ORCH --> PREF
    ORCH --> QH
    ORCH --> DEDUP
    ORCH --> RL
    ORCH --> TPL --> REN
    REN --> PUSH
    REN --> EMAIL
    REN --> SMS
    REN --> INAPP
    PUSH --> RCPT
    EMAIL --> RCPT
    SMS --> RCPT
    RCPT --> CH
    RCPT --> AUD
    RCPT -.->|suppression, status| ORCH

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class SVC,CAMP,SCH,API client
    class ORCH,PREF,DEDUP,RL,QH,SUPP,TPL,REN,PUSH,EMAIL,SMS,INAPP,RCPT write
    class K,AUD storage
    class CH read
```

**Every gate is a separate service but a single ordered ladder.** The orchestrator calls them in a fixed sequence and short-circuits on the first denial. The receipt loop is the only path back into policy, and it exists to update suppression and status.

### 2.2 Send Flow and the Precedence Ladder

| Step | What happens | Why |
|---|---|---|
| 1 | Producer posts the event with a stable `event_id` | One identity for every retry |
| 2 | API validates the schema and resolves addresses | Fail early, before Kafka |
| 3 | API writes one Kafka record per `(user, channel)` | Fan-out happens once, durably |
| 4 | Orchestrator consumes by priority class | Isolation is physical |
| 5 | Suppression check on the address | Legal and deliverability gate |
| 6 | Preference check from the Redis hash | Sub-millisecond policy |
| 7 | Quiet hours in the user's IANA timezone | Wall-clock, not UTC offset |
| 8 | Dedup `SET NX` with a 24 h TTL | The duplicate gate |
| 9 | Rate limit with a token bucket | Protects the user and the provider |
| 10 | Render the template in the user's locale | Personalization after policy |
| 11 | Hand off through the channel router | Provider selection and failover |
| 12 | Record status and await the receipt | Delivered is not sent |

**The precedence ladder, in order:**

| # | Gate | On failure | P0 bypass? |
|---|---|---|---|
| 1 | **Legal suppression**: opt-out, hard bounce, invalid token | Never send | **No** |
| 2 | **Channel disabled** at the account level | Never send | **No** |
| 3 | **Category disabled** by the user | Do not send | Yes, for security categories |
| 4 | **Quiet hours** | Defer to the window end plus jitter | Yes |
| 5 | **Rate limit** | Drop for marketing, defer for transactional | Partly, via reserved capacity |
| 6 | **Dedup** | Drop the duplicate | **No** |
| 7 | Otherwise | Send | — |

The ordering is not cosmetic. A stale category flag must never override a legal opt-out, and no priority level unlocks a suppressed address.

> [!IMPORTANT]
> Legal suppression is checked first and can never be bypassed. Priority changes the timing and the channel; it does not change consent.

### 2.3 APIs

#### Send a notification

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

#### Campaign

```http
POST /v1/campaigns
{
  "name": "December product update",
  "audience": { "segment_id": "seg_42" },
  "template_id": "product_update_v1",
  "channels": ["email", "in_app"],
  "priority": "p2",
  "schedule_at": "2026-12-07T17:00:00Z",
  "rate_limit_per_second": 7500
}
```

The campaign service materializes the audience into S3 or Kafka in pages of 10K. It never holds 100M user IDs in memory, and it never sets its rate above the P2 share.

#### Preferences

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

#### Receipt webhook

```http
POST /internal/receipts/{provider}
{
  "provider_message_id": "abc123",
  "event": "bounced",
  "bounce_type": "permanent",
  "timestamp": "2026-12-07T10:00:00Z"
}
```

<details>
<summary>Show the error and idempotency contract</summary>

| Status | Meaning | Client action |
|---|---|---|
| `400 INVALID_TEMPLATE` | Template or variables fail schema | Fix before retry; retrying unchanged is pointless |
| `404 USER_NOT_FOUND` | Unknown user | Do not retry |
| `409 DUPLICATE_EVENT` | The event was already accepted | Reuse the returned `notification_ids` |
| `422 UNSUPPORTED_CHANNEL` | Channel not available for this user | Drop the channel, keep the rest |
| `429 PRODUCER_LIMITED` | The producer exceeded its quota | Back off with jitter |

The `Idempotency-Key` is stored as `key → notification_ids` for 24 hours in Redis with a PostgreSQL backstop. A retry returns the original response instead of creating new records, which is what makes producer retries safe.

</details>

### Choose the Channel

> **Question:** A P0 security alert must reach a user whose push token was just rejected as `UNREGISTERED`. Email is on file and the user has not opted out of security mail. What do you do?

| Option | Action |
|---|---|
| **A** | Retry push with exponential backoff until the token works |
| **B** | Fall back to email and in-app, remove the token, and prompt re-registration on next open |
| **C** | Send SMS only, because it is the most reliable channel |
| **D** | Drop the notification; the token is invalid |

<details>
<summary>Reveal the answer</summary>

**B.** A rejected token is permanent for that token; retrying wastes provider calls and hurts reputation. Email is a legitimate second channel for a security event, and the in-app badge catches the user when they next open the app. The platform should also emit a token-refresh signal so the app re-registers on launch.

C is tempting but wrong by default: SMS costs orders of magnitude more per message and may not be consented. Reserve SMS for cases where the user chose it or where email and push are both unavailable.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the send path from memory. Where does the producer stop waiting?</summary>

Producer → API (validate, resolve addresses) → Kafka (one record per user-channel) → orchestrator (suppression → preference → quiet hours → dedup → rate limit) → renderer → channel router → provider → receipt processor.

The producer stops waiting at the `202`. Everything after Kafka is asynchronous, and the 5 s p99 target is measured from the event to provider handoff, not to delivery.

</details>

<details>
<summary>Why does rendering happen after the policy gate?</summary>

Rendering is the expensive CPU step, and there is no reason to render a message that will be suppressed, deduped, or deferred. Running policy first also means the renderer receives only sendable messages, which keeps the render fleet small and the queue latency predictable.

</details>

<details>
<summary>Why is quiet hours checked before dedup?</summary>

Because a deferred message has not been sent yet. If dedup ran first, the key would be consumed by a notification that is then deferred, and the retry at the end of the quiet window would be dropped as a duplicate. Dedup must be the last gate before rendering so its 24 h window starts when a send is actually attempted.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-ups. Each subsection is a correctness or capacity decision, not a provider API tour.

### 3.1 Idempotency and Deduplication

Three failure sources create duplicates: producers retry on timeout, Kafka delivers at-least-once, and campaigns resume after a crash. The platform defends in layers.

| Layer | Mechanism | Window | Catches |
|---|---|---|---|
| Producer idempotency | `Idempotency-Key → notification_ids` | 24 h | Client and SDK retries |
| Pipeline dedup | `SET NX dedup:{event}:{user}:{channel}` | 24 h | Kafka redelivery, overlapping campaigns |
| Durable backstop | Cassandra `dedup_key` check before the final status write | 90 days | Redis loss or eviction |
| Provider idempotency | Where the provider supports it | Provider-defined | Provider-side retry |

**The key is the event, not the notification.** A retry creates a new `notification_id`; the business event — "order 4471 shipped" — is stable across every attempt.

```text
event_id  = stable ID of the business event
user_id   = recipient
channel   = push | email | sms | in_app
```

**Digest is not dedup.** "Three friends liked your post" should coalesce, not disappear. The orchestrator supports a `digest_key` that accumulates events for a window, such as 15 minutes, and renders one message. That is a product feature with its own state; it does not replace the correctness gate.

> [!WARNING]
> Deduping on `notification_id` looks correct in a unit test and fails in production. The retry path is exactly the path where the ID changes, so the check protects every case except the one that matters.

### 3.2 Preference Evaluation at Scale

Preferences are read on every notification, so the hot path must be memory-bound.

**Cache design:**

1. `pref:{user_id}` is a Redis hash of `category:channel → 0/1` plus quiet hours, with a 1-hour TTL.
2. On a miss, load the user's rows from PostgreSQL — typically fewer than 50 — and populate the hash.
3. A preference update writes PostgreSQL, then deletes the Redis key. The next read repopulates.
4. Orchestrators also keep a small in-process cache with a 60-second TTL to cut Redis traffic during a spike.

**Quiet hours:**

```text
tz         = user's IANA zone from the profile
local_now  = UTC now converted to tz
if quiet_hours and local_now in [start, end):
    if priority == p0: send
    else: schedule at end of window + jitter(0..15 min)
```

**DST is the classic bug.** Quiet hours are wall-clock times. On a spring-forward day a 22:00–08:00 window is 9 hours, not 10; on a fall-back day it is 11. Evaluate in local time using the IANA database, never with a fixed UTC offset.

**Opt-out is a different class of update.** It is not a preference; it is a legal instruction. It writes the suppression list in PostgreSQL, invalidates the Redis cache, and publishes an invalidation event so every orchestrator and campaign worker drops its local copy. The target is under 60 seconds end to end, and the design measures it.

> [!NOTE]
> **Interview lens:** The strong answer distinguishes **preference** (user choice, 1-hour cache is fine), **suppression** (legal instruction, seconds), and **channel disable** (account state, immediate). Treating all three as one preference row is how platforms send mail to people who reported them as spam.

### Interviewer Interrupt

> **Interviewer:** "A user unsubscribes while a 100M-recipient campaign is running. How fast does it take effect?"

<details>
<summary>Model answer</summary>

Under 60 seconds, and the target is 10. The unsubscribe writes to the suppression list in PostgreSQL, deletes the Redis key, and publishes an invalidation event. Campaign workers check the suppression list per message from Redis, which is invalidated immediately, and they also refresh a campaign-scoped opt-out set every 30 seconds. Because dedup happens after suppression, an in-flight message that has not yet been deduped is dropped at the gate.

The honest caveat: messages already handed to the provider cannot be recalled. That is why the suppression check must be early and the cache TTL short, not why it can be late.

</details>

### 3.3 Provider Failover and Deliverability

**Push has no second provider per platform.**

| Provider | Role | Failure strategy |
|---|---|---|
| APNs | iOS | No alternative; hold, backoff, collapse by `apns-collapse-id` |
| FCM | Android | No alternative; retry and use topic messaging for campaigns |
| WebPush | Browser | Standard endpoint; retry with backoff |

So the push strategy is **queue, collapse, and degrade**, not failover. If APNs is down, hold for up to 30 minutes, drop non-critical messages after that, and surface an in-app badge on the next open.

**Email and SMS do have alternatives:**

```text
send():
  try primary with a 2 s timeout
  on 5xx or timeout:
    if the primary circuit breaker is open -> secondary
    else retry primary once with jitter, then secondary
  record provider, latency, outcome
```

The circuit breaker opens at a 50% error rate over 30 seconds, stays open for 60 seconds, and then half-opens with a single probe. It is scoped per provider and per region so a US-East incident does not shut off EU sending.

**Deliverability is part of the design:**

- Authenticate every sending domain with SPF, DKIM, and DMARC.
- Separate IP pools for transactional and marketing; warm new IPs gradually.
- Watch hard-bounce rate (above 2% is a problem) and complaint rate (above 0.1% is a problem).
- Process bounces and complaints within minutes; suppress hard bounces permanently.
- Honor `List-Unsubscribe` and one-click unsubscribe, which major mailbox providers now require for bulk senders.

**Token hygiene:** device tokens rotate on reinstall and restore. On `UNREGISTERED` or `BadDeviceToken`, delete the token immediately and flag the device for re-registration. A stale token list inflates volume and hurts sender reputation.

### 3.4 Campaign Fanout Without Melting the Platform

A 100M-recipient campaign is a different workload from an OTP.

| Concern | Transactional | Campaign |
|---|---|---|
| Trigger | Event, immediate | Schedule, rate-shaped |
| Audience | One user | Up to 100M |
| Priority | P0 | P2, preemptible |
| Failure | Retry, fall back | Resume from checkpoint, or cancel |
| Success metric | Latency | Delivery within the window |

**The design:**

1. **Materialize the audience** into S3 or a Kafka topic; never into the campaign service's memory.
2. **Rate-shape the fan-out** at the P2 share, in pages of 10K, respecting provider quota.
3. **Checkpoint progress** as `campaign_id + page_offset`; on restart, resume from the last committed offset.
4. **Preempt** P2 when P0 lag exceeds 30 seconds; campaigns are explicitly interruptible.
5. **Kill switch:** workers check a Redis flag every page and stop within 10 seconds.
6. **Forecast before launch:** if the campaign would exceed the daily provider quota, split it across days or shrink the audience.

> [!CAUTION]
> A campaign that shares a provider account with transactional mail will eventually delay a password reset. Separate credentials, separate quotas, and separate topics are the only isolation that survives a Black Friday.

### 3.5 The Honest Delivery Contract

The platform guarantees **at-least-once handoff with deduplication**, not end-to-end exactly-once.

| Stage | Guarantee |
|---|---|
| Producer → API | Idempotent by key, 24 h |
| API → Kafka | At-least-once |
| Kafka → orchestrator | At-least-once, deduped |
| Orchestrator → provider | At-least-once; provider idempotency where it exists |
| Provider → user | Best effort, governed by the provider |

Three facts force this:

1. APNs and FCM offer collapse keys, not idempotency keys.
2. A timeout after the provider accepted the message is indistinguishable from a failure.
3. Email and SMS providers retry internally, outside your control.

So the platform **measures** the duplicate rate — `duplicate_receipts / total_receipts` — against a 0.01% target. When it rises, the causes are predictable: dedup TTL too short, Redis eviction under memory pressure, or campaign replay without offset checks.

> [!IMPORTANT]
> Do not claim exactly-once delivery in an interview. Claim at-least-once handoff, name the dedup layers, and state the duplicate rate you measure. That answer is stronger because it is true.

### Decision Fork: Fail Open or Fail Closed When Redis Is Down?

> **Choose:** Redis holds dedup and rate limiting. It is unavailable. What is the policy?

<details>
<summary>Reveal the recommendation</summary>

Per priority class, never global.

- **P0:** fail open with an in-process LRU dedup for 10 minutes and a conservative local rate limit. A duplicate security alert is better than a missing one.
- **P1:** defer. Hold messages for up to 10 minutes and retry the gate.
- **P2:** fail closed. Drop the batch, log it, and let the campaign resume from its checkpoint. Marketing duplicates and unbounded sends are worse than a delay.

The local rate limit matters because failing open without any cap turns a Redis outage into a provider-quota incident.

</details>

### Debug the Design

> **Scenario:** A candidate builds one Kafka topic for all traffic, dedups on `notification_id`, retries the provider five times with no timeout, shares one email account between OTP and marketing, and has the campaign worker hold the 100M-user audience in memory. Find the bugs.

<details>
<summary>Reveal the bugs</summary>

Five problems:

1. **One topic** means a campaign backlog blocks OTP in the shared consumer pool. Priority must be physical.
2. **Dedup on `notification_id`** fails on exactly the retry path it is meant to protect.
3. **Five retries with no timeout** multiply load during a provider incident and produce duplicates the provider will not dedup.
4. **A shared sending account** lets marketing consume the transactional quota; separate IP pools and credentials are required for deliverability and isolation.
5. **Holding 100M IDs in memory** makes the campaign unresumable and will OOM. Materialize to S3, page, and checkpoint.

The fixes are priority topics, event-based dedup with a durable backstop, bounded retries with a circuit breaker, separate provider accounts, and a checkpointed fan-out.

</details>

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why is dedup the last gate before rendering?</summary>

Because it must only fire when a send is actually attempted. If dedup ran before quiet hours, a deferred message would consume its key and the retry at the end of the window would be dropped as a duplicate.

</details>

<details>
<summary>Why do push failures use hold-and-collapse instead of failover?</summary>

There is no second push provider for iOS or Android. The available levers are time (hold up to 30 minutes), aggregation (collapse to the latest message per thread), and channel fallback (email or in-app badge for P0). Retrying harder only adds load during an outage.

</details>

<details>
<summary>What does the platform guarantee, precisely?</summary>

At-least-once handoff to the provider with deduplication at the producer and pipeline layers, plus a durable backstop. Delivery to the device is best effort and governed by the provider. The platform publishes a measured duplicate rate rather than claiming exactly-once.

</details>

<details>
<summary>What makes opt-out latency a design constraint rather than a feature?</summary>

It is a legal requirement with a 60-second target, and it must reach in-flight campaigns. That forces a separate suppression path with short cache TTLs, an invalidation fan-out, and a per-message check — none of which a 1-hour preference cache provides.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Provider quotas | APNs, FCM, SES, SMS throughput | Priority reservation, separate accounts, multi-provider for email and SMS |
| 2 | Orchestrator CPU | Rendering at 50K/s | Compiled template cache, renderer pool, pre-render static parts |
| 3 | Redis dedup and limits | 50K/s × 4 checks | Pipeline calls, local counters, shard by user |
| 4 | Preference cache | 1B reads/day | 1 h TTL, in-process cache, invalidate on update |
| 5 | Cassandra writes | 1B rows/day | Partition by `notification_id`, TTL, async receipt updates |
| 6 | Campaign fan-out | 100M recipients | Page from S3, rate shape, preemptible P2 |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| APNs or FCM outage | iOS or Android push delayed | Provider error rate, receipt gap | Hold up to 30 min, collapse, in-app badge for P0 | A late notification, or a badge on next open |
| Email provider outage | Email delayed | Circuit breaker state | Fail over to secondary; queue overflow to S3 | Email minutes later, or a resend |
| Redis down | Dedup and rate limits unavailable | Redis health, error rate | P0 open with local dedup; P1 defer; P2 closed | Possibly one duplicate P0; marketing pauses |
| Preference service down | Cannot evaluate preferences | Cache hit rate, errors | Serve stale cache up to 1 h; block marketing on a cold cache | No change for most users; marketing delayed |
| Kafka backlog | Cross-priority delay | Consumer lag per topic | P0 reserved consumers; autoscale; pause P2 | P0 on time, promotions late |
| Campaign replay | Users receive repeats | Duplicate rate, campaign offset | Checkpoint plus dedup keys; kill switch | A duplicate campaign message |
| Stale push tokens | Wasted sends, reputation damage | `UNREGISTERED` rate | Prune immediately; prompt re-registration | Missing push until the app is reopened |
| Template bug | Wrong or missing variables | Publish-time schema, canary | Canary 1%, roll back, re-render | A malformed message, then a corrected one |
| Opt-out not propagated | Legal and trust damage | Opt-out latency metric | Suppression first, short TTL, invalidation fan-out | They still receive mail after unsubscribing |
| Provider accepts, no receipt | Status unknown | Receipt timeout | Mark `unknown` after 5 min push / 24 h email; fall back for P0 | A duplicate on the fallback channel |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Preference update | Read-your-writes | The toggle must appear to work immediately |
| Opt-out | Global within 60 s | Legal requirement |
| Dedup | Best effort within a 24 h window | Matches the duplicate-rate target |
| Delivery receipt | Eventual | Provider webhooks are delayed by seconds to hours |
| Campaign audience | Snapshot at launch | Deterministic and resumable |

### Degraded Modes

1. **Transactional-only:** pause P1 and P2, keep P0. The default under provider stress.
2. **Email fallback:** if push is down, send P0 by email where the category allows it.
3. **Digest mode:** when rate limits bite, coalesce non-urgent messages instead of dropping them.
4. **Local dedup:** an in-process LRU with a 10-minute window when Redis is unavailable; accepts a small duplicate risk to keep P0 flowing.

---

## At 10× Scale

At 10B/day, roughly 116K/s average and 500K/s peak:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Provider quota | Cannot buy enough push or email capacity | Multi-provider for email and SMS; collapse and digest on push; negotiate committed volume |
| Redis dedup | 500K `SET NX`/s | Shard by user; batch checks; local negative cache |
| Orchestrator CPU | Render at 500K/s | Pre-render static parts; cache compiled templates; split render into its own fleet |
| Preference reads | 10B reads/day | Larger in-process caches; regional read replicas |
| Cassandra writes | 10B rows/day | More partitions; shorter TTL; move receipts to a columnar store |
| Campaign fan-out | 1B-recipient campaigns | Page from object storage; dedicated campaign fleet; multi-day windows |

> [!IMPORTANT]
> At 10×, the first bottleneck is **provider quota**, not the platform. The second is **Redis dedup throughput**. Principal candidates name the external constraint first, because no amount of internal scaling fixes a provider that will not accept more messages.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| One topic with a priority field | Shared consumer pool and quota | Separate topics, consumer groups, credentials |
| Dedup on `notification_id` | Retries create new IDs | Dedup on the business `event_id` |
| Claim exactly-once delivery | Providers cannot honor it | At-least-once plus measured duplicate rate |
| Preference check after rendering | Wasted CPU on suppressed messages | Policy before render |
| One-hour cache for opt-outs | Legal breach after an unsubscribe | Separate suppression path with seconds-level invalidation |
| Retry provider calls without a timeout | Amplifies an outage, creates duplicates | Timeout, bounded retry, circuit breaker |
| Shared provider account for marketing and OTP | Campaign starves transactional mail | Separate accounts, IP pools, quotas |
| Hold 100M IDs in campaign memory | OOM and no resume | Materialize to S3, page, checkpoint |
| Quiet hours in fixed UTC offsets | Wrong by an hour around DST | IANA zone, local wall-clock evaluation |
| Treat SMS as the universal fallback | Cost and consent problems | Fall back per user consent and cost |

### Spot the Mistake

> A candidate says a 100M-recipient campaign will finish in 33 minutes because the platform handles 50K/s. What is wrong?

<details>
<summary>Answer</summary>

The campaign does not get 50K/s. P2 is capped at 15% of capacity — 7,500/s — so 100M recipients take 13,333 seconds, about 3.7 hours. If the campaign is email-only, the provider's 10K/s peak caps it at 2.8 hours even if the platform could go faster.

The mistake is planning against total platform capacity instead of the reserved share and the external quota. Both are lower, and the campaign schedule must be built from the smaller number.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Physical priority isolation | Priority header | Head-of-line blocking and shared quotas | Traffic is uniform and latency is loose |
| Dedup on `event_id` | Dedup on `notification_id` | Survives retries and replays | Never |
| At-least-once plus measurement | Claim exactly-once | Providers cannot honor it | A provider offers true idempotency |
| Policy before render | Render then filter | Saves CPU and keeps queues short | Rendering is cheaper than a policy call |
| Redis preference cache, 1 h TTL | Read PostgreSQL per send | 1B reads/day would crush PostgreSQL | Preferences change constantly |
| Separate suppression path | Reuse the preference row | Legal latency is seconds, not an hour | Never |
| Hold and collapse for push | Retry aggressively | No second provider; retries worsen outages | A second push provider appears per platform |
| Circuit breaker on email and SMS | Retry until success | Protects reputation and quota | Provider guarantees no rate limits |
| Campaign P2 preemptible | Equal priority | Transactional traffic must not queue | Campaigns are the only traffic |
| In-app badge as P0 fallback | SMS for everyone | Cost and consent | Users have consented to SMS and email is unavailable |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify channels, volume, and priority classes | Do you separate transactional, social, and marketing? |
| 5–10 | Estimate volume, state, fan-out | Can you do the 1B/day and 100 GB dedup math? |
| 10–20 | Draw the pipeline and the policy gate | Is the gate ordered? Is fan-out asynchronous? |
| 20–30 | Deep dive: idempotency and dedup | Do you key on the event and name the backstop? |
| 30–38 | Deep dive: precedence, quiet hours, opt-out | Do you know which gates P0 can bypass? |
| 38–43 | Provider failure, campaign isolation, receipts | Do you know what the user sees? |
| 43–45 | Summarize and state the contract | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | "Send notifications" | Channels, volume, latency | Separates P0/P1/P2 and legal latency |
| Design | API calls providers directly | Kafka plus orchestrator | Ordered policy gate with physical isolation |
| Depth | Dedup on notification ID | Redis `SET NX` | Event key, durable backstop, measured duplicate rate |
| Communication | Jumps to APNs | Structured | Leads with "policy before delivery" |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "A notification platform is a policy engine with a delivery fan-out. The message is the easy part."
2. **Scale:** 1B/day, 11.6K/s average, 50K/s peak, 500M users.
3. **Ingest:** API validates and writes one Kafka record per `(user, channel)`, priority topics.
4. **Policy:** suppression → channel disable → category → quiet hours → rate limit → dedup.
5. **Render:** localized template, after policy, on a separate fleet.
6. **Delivery:** channel routers; email and SMS have two providers; push has one per platform.
7. **Idempotency:** event-keyed dedup, 24 h TTL, Cassandra backstop, measured duplicates.
8. **Campaigns:** S3 audience, 10K pages, checkpoints, P2 preemptible, kill switch.
9. **Failure:** hold and collapse for push; circuit breaker for email; local dedup for P0.
10. **Close:** "Policy before delivery, dedup on the event, isolate the urgency, measure the duplicates."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you stop a marketing campaign from delaying password resets?

<details>
<summary>Model answer</summary>

Physical isolation: separate Kafka topics, separate consumer pools, and separate provider credentials with reserved quota. P0 holds 60% of capacity for about 10% of volume, and P2 is paused automatically when P0 lag exceeds 30 seconds. A priority field inside one topic is not isolation, because the consumer pool and the provider account are still shared.

**What earns the point:** saying "physical" and naming the three things that must be separate.

</details>

### Q2. A user unsubscribes while a 100M campaign is running. How fast does it take effect?

<details>
<summary>Model answer</summary>

Under 60 seconds, targeting 10. The unsubscribe writes the suppression list, invalidates Redis, and publishes an invalidation event; campaign workers check suppression per message and refresh a campaign opt-out set every 30 seconds. Messages already handed to the provider cannot be recalled, which is why the check is early and the TTL is short.

**What earns the point:** the mechanism plus the honest caveat about in-flight messages.

</details>

### Q3. How do you handle a provider that accepts the request but never sends a receipt?

<details>
<summary>Model answer</summary>

Treat it as unknown, not delivered. After a timeout — 5 minutes for push, 24 hours for email — mark the notification `unknown`, and for P0 attempt a fallback channel. Do not retry indefinitely, because that produces duplicates and provider penalties. Track the unknown rate per provider; a rising rate is an early signal of an integration problem.

**What earns the point:** the state machine and the refusal to retry forever.

</details>

### Q4. How would you support 10× the volume?

<details>
<summary>Model answer</summary>

The binding constraint is provider throughput, not platform compute. Negotiate quota, add providers for email and SMS, and use collapse and digest to reduce push volume. Internally: shard Redis by user, split the render fleet, add Cassandra partitions, and give campaigns a dedicated fleet with multi-day windows.

**What earns the point:** naming the external constraint before the internal one.

</details>

### Q5. How do you test the precedence rules?

<details>
<summary>Model answer</summary>

A decision table over suppression, channel disable, category, quiet hours, rate limit, dedup, and priority. Property-based tests assert the invariants: a suppressed address is never sent; P0 bypasses quiet hours but never suppression; dedup always beats a second send; a deferred message does not consume its dedup key. Run the table as a unit test and as a pre-deploy gate.

**What earns the point:** invariants rather than example cases, especially the deferred-message case.

</details>

### Q6. How do you measure notification quality?

<details>
<summary>Model answer</summary>

Delivery rate, bounce and complaint rate per provider and domain, click-through per category, unsubscribe rate, and duplicate rate. Guardrails are P0 latency, provider error rate, and opt-out processing time. A campaign that raises clicks while raising complaints is a regression, not a win.

**What earns the point:** pairing growth metrics with guardrails that can veto them.

</details>

---

## Flashcards

<details>
<summary>Why is the platform a policy engine?</summary>

Because delivery is a commodity through APNs, FCM, SES, and Twilio. The value and the risk are in deciding who receives what, on which channel, at what time, and whether it was already sent.
</details>

<details>
<summary>Why dedup on the event rather than the notification?</summary>

A retry creates a new notification ID, so keying on it guarantees the duplicate. The business event is stable across retries, replays, and overlapping campaigns.
</details>

<details>
<summary>What are the three dedup layers?</summary>

Producer idempotency (`Idempotency-Key`, 24 h), pipeline `SET NX` on `event:user:channel` (24 h), and a Cassandra `dedup_key` backstop before the final status write.
</details>

<details>
<summary>What is the precedence order?</summary>

Legal suppression, channel disable, category, quiet hours, rate limit, dedup, send. Legal suppression is first and cannot be bypassed by priority.
</details>

<details>
<summary>What can P0 bypass?</summary>

Quiet hours and category opt-outs for security categories. It cannot bypass legal suppression, a hard bounce, an invalid token, or a channel-level disable.
</details>

<details>
<summary>Why does rendering happen after the policy gate?</summary>

There is no reason to render a message that will be suppressed, deduped, or deferred. Policy first keeps the render fleet small and queue latency predictable.
</details>

<details>
<summary>Why is dedup the last gate before rendering?</summary>

So the 24-hour window starts only when a send is actually attempted. If dedup ran before quiet hours, a deferred message would consume its key and be dropped on retry.
</details>

<details>
<summary>How do you handle quiet hours across DST?</summary>

Evaluate in the user's IANA timezone using local wall-clock time. A 22:00–08:00 window is 9 hours on a spring-forward day and 11 on a fall-back day; fixed UTC offsets are wrong twice a year.
</details>

<details>
<summary>Why does push use hold-and-collapse instead of failover?</summary>

There is no second push provider per platform. The levers are time (hold up to 30 minutes), aggregation (collapse to the latest per thread), and channel fallback for P0.
</details>

<details>
<summary>What guarantee does the platform actually provide?</summary>

At-least-once handoff to the provider with deduplication, plus a durable backstop. Delivery to the device is best effort. The platform publishes a measured duplicate rate below 0.01%.
</details>

<details>
<summary>Why is opt-out latency 60 seconds?</summary>

It is a legal requirement and must reach in-flight campaigns, which forces a separate suppression path with short TTLs and an invalidation fan-out rather than the 1-hour preference cache.
</details>

<details>
<summary>How long does a 100M campaign take?</summary>

About 3.7 hours at the P2 share of 7,500/s, or 2.8 hours if email-only at a 10K/s provider peak. The 33-minute figure assumes the campaign gets the entire platform, which it never does.
</details>

<details>
<summary>What breaks first at 10×?</summary>

Provider quota, then Redis dedup throughput. The platform can add orchestrators; it cannot make a provider accept more messages than its contract allows.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Volume | 1B/day, 4.3× peak | **50K/s peak** |
| Isolation | One Kafka topic per priority | **60 / 25 / 15** |
| Policy order | Suppression first, dedup last | **P0 bypasses timing only** |
| Dedup | `event:user:channel`, `SET NX` | **24 h, < 0.01%** |
| State | Cassandra, TTL 90 days | **1 TB/day, 100 GB dedup** |
| Preference | Redis hash, 1 h TTL | **< 50 rows per user** |
| Opt-out | Separate suppression path | **< 60 s globally** |
| Push failure | Hold, collapse, badge | **30 min hold** |
| Email failure | Two providers, circuit breaker | **50% / 30 s opens 60 s** |
| Campaign | S3 pages, checkpoint, P2 | **3.7 h for 100M** |

**The one sentence:** *Policy before delivery, dedup on the event, isolate the urgency, and measure the duplicates.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Transactional (P0)** | Messages whose delay breaks a user action: OTP, security, ride status |
| **Suppression list** | Addresses that must never be sent to: opt-outs, hard bounces, complaints |
| **Dedup key** | The business event identity used to reject duplicate sends |
| **Quiet hours** | A user-configured wall-clock window with no non-urgent delivery |
| **Collapse key** | A provider hint that replaces an undelivered message with a newer one |
| **Circuit breaker** | A per-provider switch that stops calls after a sustained error rate |
| **Hard bounce** | A permanent delivery failure, such as an unknown mailbox |
| **Complaint** | A user marking a message as spam, which must suppress the address |
| **Preemptible** | Work that can be paused or cancelled to protect higher priority traffic |
| **Sender reputation** | Provider and mailbox scoring that determines inbox placement |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why is the precedence order part of the architecture?</summary>

Because the gates answer different questions with different legal weight. Suppression is consent, channel disable is account state, category is preference, quiet hours is timing, rate limit is fairness, dedup is correctness. Running them in the wrong order lets a stale preference override a legal opt-out, or consumes a dedup key on a message that is deferred.

</details>

<details>
<summary>2. Why can the platform not promise exactly-once?</summary>

Providers do not offer idempotency keys, a timeout after acceptance is indistinguishable from a failure, and providers retry internally. The platform can guarantee at-least-once handoff with deduplication and must measure the residual duplicate rate.

</details>

<details>
<summary>3. Why is priority isolation physical?</summary>

A priority field shares a consumer pool, a retry budget, and a provider quota. Physical isolation means separate topics, consumer groups, and credentials, so a campaign backlog cannot occupy the threads or quota that transactional mail needs.

</details>

<details>
<summary>4. Why is opt-out latency measured separately from preference latency?</summary>

Opt-out is a legal instruction that must reach in-flight campaigns within 60 seconds. Preferences are a user convenience that can tolerate a one-hour cache. Mixing them means either an expensive preference path or a non-compliant opt-out path.

</details>

<details>
<summary>5. What breaks first at 10×?</summary>

Provider quota, then Redis dedup throughput. Every internal component can be scaled horizontally; the provider contract cannot.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **1B/day**, **11.6K/s average**, **50K/s peak**.
2. **p99 < 5 s** from event to provider handoff.
3. **Duplicate rate < 0.01%** with a **24 h** dedup window.
4. **Opt-out < 60 s** globally.
5. **60 / 25 / 15** capacity split across P0 / P1 / P2.
6. **90 TB** of hot state with RF=3; **100 GB** of dedup keys.

</details>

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

- [News feed](news-feed.md) — large-audience fan-out and ranking
- [Chat system](chat-system.md) — push, presence, and multi-device sync
- [Rate limiter](rate-limiter.md) — token buckets and failure policy
- [Video streaming](video-streaming.md) — egress cost and multi-CDN delivery
- [Kafka deep dive](../../technologies/kafka/README.md) — priority topics and consumer groups
- [Redis deep dive](../../technologies/redis/README.md) — `SET NX`, TTLs, and hot keys
- [PostgreSQL deep dive](../../technologies/postgresql/README.md) — preferences and suppression

---

*Calibrated to: Principal Engineer interview at Meta / Amazon / Uber — 1B+ notifications/day, real policy precedence and provider-quota trade-offs, no single point of failure.*

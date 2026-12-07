# HLD: Promotions Management System

> **$100M of discounts a day. One mispriced rule spends a year's budget in a minute.**
>
> The hard part is not the discount math. It is authoring money safely, enforcing budgets under concurrency, and keeping the price the customer saw consistent all the way to the receipt.

**Scale:** 50K active promotions · 400M evaluations/day · 25M redemptions/day · $100M/day<br>
**Target:** Principal / Staff Engineer — Amazon, Walmart, Shopify, Stripe, DoorDash<br>
**Framework:** Lifecycle-first · **Scope:** author → approve → publish → evaluate → redeem → settle → retire<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Redis](../../technologies/redis/README.md) · [Kafka](../../technologies/kafka/README.md) · [PostgreSQL](../../technologies/postgresql/README.md) · [LLD companion](../../LLD/ood-solutions/18-promo-engine.md)

> **Color key:** 🟦 client / edge · 🟩 write / control plane · 🟧 storage · 🟪 read / evaluation · 🟥 failure · ⬜ external

> [!NOTE]
> Every number is a stated assumption chosen to make the trade-offs concrete. The discount spend figure is the one that drives the design: promotions are a payments-adjacent system, and their failures are financial.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the control-plane / data-plane split |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the lifecycle and the redemption path |
| **🧠 45 minutes** | The full page + [LLD companion](#lld-companion) + [interview simulator](#interview-simulator) | Defend budget exactness and stacking determinism |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Lifecycle walkthrough
- [ ] Choose the redemption model
- [ ] Debug the design
- [ ] LLD companion
- [ ] Interview simulator
- [ ] Flashcards
- [ ] Teach-back challenge

> [!TIP]
> This page follows the **lifecycle**, not the request path. A promotion is money with a start date, an approver, a budget, and an audit trail. Every `Choose`, `Predict`, and `Interrupt` block has a hidden answer. Commit before you open it.

---

## The 30-Second Version

**Problem.** A promotion is a promise to lose money on purpose. At 25M redemptions a day, the system must decide eligibility in milliseconds, never exceed a budget, never apply a discount twice, and keep the price the customer saw identical to the price on the receipt. Every one of those is a correctness property with a financial cost.

**Solution.** Split the system into a low-volume **control plane** that authors, approves, compiles, and publishes versioned rule artifacts, and a high-volume **data plane** that evaluates pre-compiled rules in memory. Money moves through an explicit **reserve → commit → release** protocol, keyed by order ID, backed by an atomic counter store and a double-entry ledger.

**Hardest part.** Exactness under concurrency. A budget check followed by a decrement is a race; a coupon check followed by a redemption is a race. Both must be single atomic operations, and both must be idempotent on retry.

**One sentence.** *Author money carefully, compile it once, reserve it atomically, and reconcile it forever.*

> [!IMPORTANT]
> A promotion engine is a financial system with a marketing UI. Treat budget and coupon state with the same rigor as a payment ledger, because that is what it is.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Active promotions | **50K, ~1M rules** | Authorship is low volume and must be safe, not fast |
| Evaluations | **400M/day → 20K/s peak** | The data plane must be stateless and in-memory |
| Redemptions | **25M/day → 1.2K/s peak** | Every redemption is a money movement and must be idempotent |
| Discount spend | **$100M/day ≈ $36.5B/year** | A rule bug is a financial incident, not a UI bug |
| Enforcement latency | **< 1 s to stop spend** | Kill switch and budget caps must be faster than abuse |

---

## The Big Picture

```mermaid
flowchart LR
    M[Marketer] --> A[Authoring]
    A --> AP[Approval]
    AP --> C[Rule compiler]
    C --> R[(Versioned<br/>rule artifacts)]
    R --> E[Evaluators]
    CO[Checkout] --> E
    E --> B[(Budget<br/>counters)]
    E --> L[(Redemption<br/>ledger)]
    L --> S[Settlement]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class M,CO client
    class A,AP,C,S write
    class R,B,L storage
    class E read
```

**The top row is the control plane; the bottom row is the data plane.** Authoring, approval, and compilation happen a few hundred times a day. Evaluation happens twenty thousand times a second. They share only an immutable artifact and an event stream, which is why a control-plane outage cannot stop checkout.

### Follow One Checkout

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | Checkout calls `POST /v1/promotions/quote` with the cart and customer | Ordering |
| **T+5 ms** | The evaluator loads the active artifact version from memory | Evaluator |
| **T+20 ms** | Scope and eligibility filters reduce 8 candidates to 3 | Evaluator |
| **T+45 ms** | Stacking resolves the best combination | Evaluator |
| **T+65 ms** | Quote returned with `quote_id`, `expires_at`, and applied rules | Evaluator |
| **T+90 ms** | `POST /internal/redemptions/reserve` atomically holds budget and usage | Budget service |
| **T+900 ms** | Payment authorized; the order is confirmed | Payments |
| **T+920 ms** | Reservation committed; the ledger entry is immutable | Redemption service |
| **T+1 day** | Settlement reconciles redemptions against order discounts | Batch |

> [!TIP]
> Notice that evaluation never writes. It produces a **quote**; the reservation is a separate, explicit money operation. That separation is what lets the cart display a discount without spending budget.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Budget exactness** | Read budget, then decrement | Atomic reserve → commit → release, idempotent on order ID, with sharded counters for hot promotions |
| 2 | **Stacking determinism** | Apply every eligible promotion in list order | Exclusivity groups, bounded combination search, deterministic tie-break, margin-aware choice |
| 3 | **Journey consistency** | Recompute the discount at each step | A quote with a TTL, checkout as the authority, and an immutable order snapshot |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you treat campaigns as data or as money. Candidates who stop at "apply the discount" miss budget races, double redemption, refund clawbacks, and the receipt mismatch that generates support tickets.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is evaluation separate from redemption?</summary>

Because they have opposite requirements. Evaluation runs 400M times a day, must be read-only and stateless, and can be slightly stale. Redemption runs 25M times a day, must be atomic and durable, and must be exactly right. Merging them either makes the read path transactional or makes the money path approximate.

</details>

<details>
<summary>Why does a control-plane outage not stop checkout?</summary>

Evaluators hold a compiled artifact in memory and keep serving the last known good version. Publishing is a version flip, not a database dependency on the request path. The control plane can be down for an hour without losing a single sale.

</details>

<details>
<summary>What is the one sentence that captures the design?</summary>

*Author money carefully, compile it once, reserve it atomically, and reconcile it forever.*

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand the money at stake, the read/write asymmetry, and why the budget counter is the hardest object in the system.

### 1.1 Requirements by Lifecycle Stage

**Functional**

| Stage | Requirement |
|---|---|
| **Author** | Compose a promotion: type, scope, conditions, benefit, budget, schedule, stacking policy, audience |
| **Approve** | Four-eyes approval; finance sign-off above a budget threshold; full change history |
| **Publish** | Validate and compile to a versioned artifact; activate within 2 seconds of the schedule |
| **Evaluate** | Return eligible promotions and a discount quote for a cart in under 50 ms p99 |
| **Redeem** | Reserve, commit, and release budget and usage; never double-apply or overspend |
| **Monitor** | Real-time spend, redemption rate, cap utilization, abuse signals, alerting |
| **Expire** | Stop at the end time, budget exhaustion, or manual kill within 1 second |
| **Settle** | Reconcile discounts against orders, handle refunds, produce finance-grade reporting |
| **Retire** | Immutable audit trail; no hard deletes; replayable history |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Quote latency | p99 < 50 ms |
| NF2 | Checkout computation | p99 < 100 ms |
| NF3 | Budget reservation | p99 < 20 ms |
| NF4 | Publish to active | < 2 s globally |
| NF5 | Kill switch | < 1 s to stop new redemptions |
| NF6 | Overspend | **Zero** above the configured budget |
| NF7 | Duplicate redemption | **Zero** per `(promotion, order)` |
| NF8 | Settlement lag | < 15 min streaming, daily close |
| NF9 | Availability | 99.99% evaluation, 99.95% redemption |
| NF10 | Audit | Every state change attributable and immutable |

**Out of scope:** ad auction bidding, affiliate attribution, and loyalty point accrual. Each is a separate domain with its own ledger.

> [!NOTE]
> **Interview lens:** Separate the **marketing lifecycle** (author, approve, retire) from the **transaction lifecycle** (quote, reserve, commit, refund). They have different owners, different SLAs, and different failure costs. Most candidates design only the second.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| Evaluations | Stated | **400M/day → 4,630/s avg** |
| Peak evaluations | 4.3× average | **20K/s** |
| Redemptions | Stated | **25M/day → 289/s avg** |
| Peak redemptions | 4.2× average | **1,200/s** |
| Hot promotion | Flash sale, one rule | **20K reserve attempts/s** |
| Active promotions | Stated | **50K** |
| Rules | 50K × 20 | **~1M** |
| Compiled artifact | 50K × 4 KB | **~200 MB** |

**Money and storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Average discount | Stated | **$4.00** |
| Daily spend | 25M × $4 | **$100M/day** |
| Annual spend | $100M × 365 | **~$36.5B/year** |
| Redemption records | 25M × 500 B | **12.5 GB/day** |
| Three-year ledger | 12.5 GB × 365 × 3 | **~13.7 TB** |
| With RF=3 | 13.7 TB × 3 | **~41 TB** |
| Promo definitions | 50K × 50 KB | **2.5 GB** |

**Budget contention**

```text
Normal redemption rate:   1,200/s across 50K promotions
Hot promotion:           20,000 reserve attempts/s on one rule
Single Redis key:        ~100 µs per atomic script
Utilization:             20,000 × 100 µs = 2.0 s of work per second
Result:                  the key is 200% utilized and queues
```

<details>
<summary>Show the latency budget, the shard math, and the spend-rate bound</summary>

**Quote latency budget**

| Stage | Budget |
|---|---:|
| Load artifact pointer, resolve context | 5 ms |
| Scope filter (product, category, seller) | 10 ms |
| Eligibility (customer, channel, time, audience) | 15 ms |
| Benefit computation for survivors | 10 ms |
| Stacking resolution | 8 ms |
| Serialize quote | 2 ms |
| **Total p99** | **50 ms** |

**Why the hot key must be sharded**

```text
20,000 reserve attempts/s
16 shards → 1,250/s per shard → 12.5% utilization per shard
64 shards →   312/s per shard →  3.1% utilization per shard
```

Sharding the budget trades exactness for throughput: each shard has its own slice of the budget, so one shard can exhaust while another still has money. The overshoot is bounded by the number of shards times the slice, and a rebalancer moves budget between shards when utilization is skewed.

**Why a broken rule is an incident, not a bug**

```text
A rule that grants 90% off instead of 10% on a $50 cart
  grants $45 instead of $5, losing $40 extra per redemption
At 1,200 redemptions/s peak
  = $48,000/s
  = $2.9M/minute
The daily budget cap stops it in under a second only if the cap is enforced
on the reservation path, not in a nightly report.
```

That is the number that justifies the entire control plane: approval, simulation, canary, and a kill switch that takes effect in under a second.

</details>

> [!TIP]
> **Anchor:** 400M evaluations against 25M redemptions is a **16:1 evaluation-to-redemption ratio**. Evaluation can be approximate and cached; redemption cannot. Design the two paths separately and never let a cached answer authorize a payment.

### 1.3 The Key Choice: Control Plane, Data Plane, and a Money Protocol

| Decision | Rejected alternative | Why |
|---|---|---|
| Pre-compiled rule artifacts | Query PostgreSQL per evaluation | 20K/s × joins is an outage; artifacts are immutable and fast |
| Stateless evaluators with in-memory rules | Central rules service per request | Adds a network hop and a shared dependency to checkout |
| Reserve → commit → release | Check then decrement | The check and the decrement must be one atomic operation |
| Sharded budget counters | One counter per promotion | A hot promotion serializes on one key |
| Append-only redemption ledger | Mutable `redemption_count` | Audit, replay, and refund reconciliation need history |
| Order snapshot of applied rules | Recompute at display time | The receipt must not change when the rule changes |

**Why the artifact is compiled, not interpreted.** A rule in JSON with nested conditions is convenient to author and expensive to evaluate: parsing, type checks, and interpretation on every one of 20K requests per second. Compilation validates once, produces a compact structure with resolved references, and lets the evaluator walk a typed tree with no parsing. It also makes publishing atomic: a version either loads completely or not at all.

**Why the ledger is append-only.** A counter tells you how much was spent; a ledger tells you who spent it, on which order, under which rule version, and what happened after the refund. Finance close, abuse review, and incident forensics all need the second one.

### Predict Before You Scroll

> **Predict:** A team caches "customer is eligible for promo X" in Redis for 10 minutes to cut evaluation cost. What goes wrong?

<details>
<summary>Reveal</summary>

Three things. First, eligibility depends on cart contents and time, so a cached yes can authorize a discount on a cart that no longer qualifies. Second, a kill switch or budget exhaustion must invalidate the cache, and a 10-minute TTL means up to 10 minutes of redemptions on a stopped promotion. Third, per-customer eligibility cache keys explode in number and become a second source of truth.

Cache the **compiled artifact** and coarse signals, not the decision. The decision is cheap once the rules are in memory; the expensive part was the database lookup you already removed.

</details>

### Checkpoint 2 — The Math

<details>
<summary>Why is the evaluation-to-redemption ratio important?</summary>

It tells you where exactness is required. Evaluation happens 16 times for every redemption, mostly on carts that are never purchased. It can be read-only, cached, and slightly stale. Redemption happens once and moves money, so it must be atomic, durable, and idempotent. Designing both paths for the stricter requirement wastes money; designing both for the looser one loses it.

</details>

<details>
<summary>Why does sharding the budget not give exactness for free?</summary>

Each shard owns a slice of the budget, so a shard can run out while others still have funds. The promotion stops accepting redemptions earlier than necessary, stranding budget. The design bounds the skew with rebalancing and accepts a small stranded amount; strict global exactness at 20K/s would require a single serialized counter, which is the bottleneck sharding was meant to remove.

</details>

<details>
<summary>What makes a promotion rule "money" rather than configuration?</summary>

It authorizes a discount without a per-transaction human review. The rule's version, approval, budget, and redemption history are financial records. A configuration bug is a UI defect; a rule bug is an unauthorized transfer of value.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the control plane, the data plane, and the lifecycle, and know which one a request touches.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
    subgraph Control
        UI[Authoring UI / API]
        VAL[Validator<br/>schema, limits, conflicts]
        WF[Approval workflow]
        CMP[Rule compiler]
        ART[(Artifact store<br/>S3 + manifest)]
        PG[(PostgreSQL<br/>definitions, approvals)]
    end

    subgraph Data
        EV[Evaluator fleet<br/>in-memory rules]
        Q[Quote service]
        RS[Redemption service]
        BUD[(Budget counters<br/>Redis shards)]
        LED[(Ledger<br/>PostgreSQL / Cassandra)]
        CPN[(Coupon store<br/>Redis + PG)]
    end

    subgraph Feedback
        K[(Kafka<br/>redemption events)]
        CH[(ClickHouse<br/>spend, abuse)]
        SET[Settlement job]
        ALERT[Alerts + kill switch]
    end

    UI --> VAL --> WF --> CMP --> ART
    UI --> PG
    WF --> PG
    ART -.->|version pull| EV
    Q --> EV
    EV --> CPN
    Q --> RS
    RS --> BUD
    RS --> LED
    RS --> K
    K --> CH
    K --> SET
    CH --> ALERT
    ALERT -.->|disable| ART

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class UI,Q client
    class VAL,WF,CMP,EV,RS,SET write
    class ART,PG,BUD,LED,CPN,K,CH storage
    class ALERT risk
```

**The only synchronous path is quote → reserve → commit.** Everything else is asynchronous. The kill switch is a control-plane write that flips the manifest; evaluators observe it within one second because they poll the manifest with a short TTL and subscribe to a change topic.

### 2.2 The Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> PendingApproval: submit
    PendingApproval --> Approved: approve
    PendingApproval --> Rejected: reject
    Rejected --> Draft: revise
    Approved --> Scheduled: schedule
    Approved --> Active: start now
    Scheduled --> Active: start time reached
    Active --> Paused: manual pause or risk alert
    Paused --> Active: resume
    Active --> Ended: end time or budget exhausted
    Active --> Ended: kill switch
    Scheduled --> Cancelled: cancel
    Ended --> Settled: finance close
    Settled --> Archived: retention
    Cancelled --> [*]
    Archived --> [*]
```

| Transition | Guard | Side effect |
|---|---|---|
| Draft → PendingApproval | Validation passes | Snapshot the version for review |
| PendingApproval → Approved | Approver ≠ author; budget sign-off if above threshold | Record approval with identity and timestamp |
| Approved → Scheduled | Start time in the future | Register a timer |
| Approved → Active | Start time now or past | Compile, publish artifact, bump manifest |
| Active → Paused | Manual or automatic risk trigger | Publish a disabled version within 1 s |
| Active → Ended | End time, budget exhausted, kill switch | Stop new reservations; keep commits working |
| Ended → Settled | All in-flight reservations resolved | Reconcile and freeze the ledger |
| Settled → Archived | Retention period | Move to cold storage; keep the audit index |

> [!IMPORTANT]
> Ending a promotion stops **new** reservations; it does not invalidate reservations already made. A customer who reserved a discount before the end time must still get it at commit.

### 2.3 APIs

**Author and publish**

```http
POST /v1/promotions
{
  "name": "December electronics",
  "type": "PERCENTAGE",
  "scope": { "categories": ["electronics"], "sellers": ["*"] },
  "audience": { "segment": "all", "first_purchase_only": false },
  "conditions": { "min_cart_minor": 5000, "max_uses_per_user": 1 },
  "benefit": { "percent_off": 15, "max_discount_minor": 5000 },
  "budget": { "total_minor": 100000000, "per_day_minor": 10000000 },
  "schedule": { "start": "2026-12-10T00:00:00Z", "end": "2026-12-15T23:59:59Z" },
  "stacking": { "group": "category_sale", "stackable": false, "priority": 100 },
  "approval": { "required": true }
}
```

```json
202 Accepted
{ "promotion_id": "prm_01J8...", "version": 3, "status": "PENDING_APPROVAL" }
```

**Quote**

```http
POST /v1/promotions/quote
{
  "cart": {
    "customer_id": "usr_123",
    "currency": "USD",
    "lines": [{ "sku": "SKU-1", "seller_id": "slr_9", "unit_price_minor": 4999, "qty": 2 }]
  },
  "channel": "web",
  "coupon_code": "SAVE15"
}
```

```json
200 OK
{
  "quote_id": "qte_01J8...",
  "expires_at": "2026-12-07T10:10:00Z",
  "subtotal_minor": 9998,
  "discount_minor": 1499,
  "total_minor": 8499,
  "applied": [
    { "promotion_id": "prm_01J8...", "version": 3, "amount_minor": 1499,
      "reason": "15% off electronics, capped at $50" }
  ],
  "rejected": [
    { "promotion_id": "prm_02J8...", "reason": "MIN_CART_NOT_MET" }
  ]
}
```

**Reserve, commit, release**

```http
POST /internal/redemptions/reserve
{ "quote_id": "qte_01J8...", "order_id": "ord_01J8...", "idempotency_key": "ord_01J8..." }
```

```json
200 OK
{ "reservation_id": "rsv_01J8...", "expires_at": "2026-12-07T10:20:00Z" }
```

```http
POST /internal/redemptions/{reservation_id}/commit
POST /internal/redemptions/{reservation_id}/release   { "reason": "payment_declined" }
```

**Kill switch**

```http
POST /v1/promotions/{promotion_id}/disable
{ "reason": "incident_1234", "actor": "oncall" }
```

<details>
<summary>Show the error contract and the quote invariants</summary>

| Status | Meaning | Client action |
|---|---|---|
| `409 QUOTE_EXPIRED` | Quote older than its TTL | Re-quote; never reuse an expired price |
| `409 QUOTE_MISMATCH` | Cart changed since the quote | Re-quote before reserving |
| `409 ALREADY_REDEEMED` | This order already used this promotion | Return the original redemption |
| `422 BUDGET_EXHAUSTED` | No budget left at reservation time | Remove the promotion and re-price |
| `422 INELIGIBLE` | Eligibility changed since the quote | Re-quote and show the new total |
| `423 PROMOTION_PAUSED` | Kill switch or risk pause | Remove the promotion |
| `503 BUDGET_UNAVAILABLE` | Counter store unreachable | Fail closed; do not grant the discount |

Quote invariants:

1. `discount_minor ≤ subtotal_minor` — a discount never exceeds the cart.
2. `total_minor = subtotal_minor − discount_minor + tax + shipping`.
3. `applied` is deterministic for the same cart, rules version, and time.
4. `expires_at − issued_at` is at most 15 minutes.

</details>

### Choose the Redemption Model

> **Question:** A quote is computed at checkout, then the customer pays. Where does the budget get decremented?

| Option | Model |
|---|---|
| **A** | Decrement when the quote is issued |
| **B** | Decrement when the payment succeeds |
| **C** | Reserve at quote, commit on payment, release on failure |
| **D** | Decrement in a nightly batch from order records |

<details>
<summary>Reveal the answer</summary>

**C.** Reserving at quote protects the budget from being spent by other customers while this one pays, and it is reversible. Committing on payment makes the spend final only when the sale is real. Releasing on failure returns the budget without granting a discount.

A spends budget on abandoned carts. B allows two customers to hold the last of a budget and both pay, overspending. D cannot enforce a cap in real time at all — the promotion overspends all day and the batch discovers it later.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the control plane and the data plane. Where can each fail independently?</summary>

Control plane: authoring UI → validator → approval → compiler → artifact store → manifest. Data plane: quote → evaluator (in-memory artifacts) → reservation → budget/ledger → events.

The control plane can fail without stopping checkout because evaluators serve the last artifact. The data plane can fail without losing authored work because definitions live in PostgreSQL. The shared dependency is the artifact store at startup, which is why evaluators cache the artifact on disk.

</details>

<details>
<summary>Why is the kill switch a manifest flip rather than a database update?</summary>

Because the evaluator's decision must change within one second, and it does not read the database per request. Flipping the manifest version causes every evaluator to load a version in which the promotion is disabled. It is atomic, auditable, and works even when PostgreSQL is degraded.

</details>

<details>
<summary>Why does ending a promotion not cancel existing reservations?</summary>

Because the customer already received a quote and may be mid-payment. Cancelling reservations at the end time would change the price after the customer committed. The promotion stops accepting new reservations and drains the existing ones until their TTL or commit.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-ups on money, determinism, and reconciliation.

### 3.1 Budgets Under Concurrency

The budget is a counter with three states: **committed** (spent), **reserved** (held for in-flight checkouts), and **available**.

```text
available = total − committed − reserved
Reserve:  reserved  += x   if available ≥ x
Commit:   reserved  −= x, committed += x
Release:  reserved  −= x
```

**The atomic script:**

```lua
-- KEYS[1] budget hash: total, committed, reserved
-- ARGV[1] amount, ARGV[2] idempotency key
local total     = tonumber(redis.call('HGET', KEYS[1], 'total'))
local committed = tonumber(redis.call('HGET', KEYS[1], 'committed'))
local reserved  = tonumber(redis.call('HGET', KEYS[1], 'reserved'))
local amount    = tonumber(ARGV[1])
local available = total - committed - reserved

if available < amount then return {0, available} end

redis.call('HINCRBY', KEYS[1], 'reserved', amount)
return {1, available - amount}
```

**Hot promotions.** At 20K reserve attempts per second, one key saturates. The budget is split into *N* shards, each with `total/N`. A reservation picks a shard by hashing `order_id`, tries it, and on failure tries one neighbor before giving up. A rebalancer moves budget from low-utilization shards to high-utilization ones every few seconds.

**Why not leases like a rate limiter?** Leases work when the resource is replenished (tokens per second). A budget is finite and must be exact at the end, so a lease that is lost strands money permanently unless it is reconciled. Shards plus a ledger give the same throughput with a bounded, reconcilable skew.

> [!WARNING]
> `GET` then `DECRBY` is not a budget check. Two concurrent checkouts read the same available amount and both succeed, overspending by one discount. The read, the comparison, and the write must be one script.

### 3.2 Stacking and Best-Price

A cart can be eligible for many promotions. Applying all of them is both wrong (some are exclusive) and unprofitable (discounts compound). The engine must choose a **set**, deterministically.

**The model:**

| Concept | Meaning |
|---|---|
| **Exclusivity group** | At most one promotion from this group may apply, e.g. `category_sale` |
| **Stackable** | Whether the promotion may combine with others outside its group |
| **Priority** | Ordering for ties and for application order |
| **Max stack** | Hard cap, typically 3 promotions per cart |
| **Application order** | Item-level → cart-level → shipping, each computed on the running price |

**The algorithm:**

```text
1. Filter to eligible promotions (scope, audience, conditions, budget signal).
2. Group by exclusivity group.
3. For each group, keep the best promotion by customer benefit.
4. Enumerate combinations of groups up to max_stack (bounded: 5 groups, max 3 → 10 sets).
5. For each set, apply in priority order and compute the total discount.
6. Choose the set with the highest customer discount.
7. Tie-break: lowest company cost, then highest priority, then lexicographic promotion ID.
```

The lexicographic tie-break is not pedantry. Without it, two evaluators with the same inputs can return different sets after a map iteration order changes, and the quote becomes non-reproducible.

**Why not optimize globally?** With percentage discounts, item-level coupons, and shipping thresholds, the objective is not linear and the general problem is combinatorial. A bounded search over exclusivity groups captures the real product rules, runs in microseconds, and is explainable to finance — which matters more than theoretical optimality.

> [!NOTE]
> **Interview lens:** Say "bounded enumeration with a deterministic tie-break", not "we find the best combination". The first is a design; the second invites a complexity question you cannot win.

### 3.3 Quote-to-Receipt Consistency

The customer sees a price on the product page, a discount in the cart, a total at checkout, and a number on the receipt. All four must agree, or the difference must be explicit.

| Surface | Source | Freshness | Authority |
|---|---|---|---|
| Product page badge | Cached promotion summary | 60 s | No |
| Cart | Quote service | 30 s | No |
| Checkout | Quote with a 15 min TTL | Live | Yes, for the quote |
| Order | Immutable snapshot | At confirmation | **Yes, forever** |
| Receipt / history | Order snapshot | Never changes | **Yes, forever** |

**The rule:** the quote is a promise with an expiry, the order is the record, and the catalog is never the authority for either.

**On mismatch:** if the cart changes between quote and reservation, the reservation fails with `QUOTE_MISMATCH` and the client must re-quote. If the price changes because a promotion ended, the customer sees the new total and must confirm. Silently charging more is the failure that generates chargebacks.

**The snapshot:**

```text
OrderLine.promotions[] = {
  promotion_id, rule_version, amount_minor, reason_code, applied_at
}
```

Storing `rule_version` matters. When finance asks why a December order received 15% instead of 10%, the answer is the rule as it existed then, not the rule as it exists now.

### 3.4 Abuse and Leakage

Discounts attract fraud because they convert directly to value.

| Attack | Signal | Control |
|---|---|---|
| Coupon code guessing | High invalid-attempt rate per IP or account | 60-bit codes, rate limit, lockout |
| Multi-accounting | Same device or payment instrument across accounts | Device graph, instrument fingerprint |
| Self-referral | Referrer and referee share a device or address | Graph analysis at redemption |
| Coupon leakage | One code redeemed from many unrelated accounts | Single-use, account binding, short TTL |
| Refund abuse | High ratio of promo orders refunded | Clawback policy, account review |
| Budget draining | Redemptions concentrated in minutes | Velocity caps, budget shards, kill switch |

**Refund clawback is a policy, not a mechanism.** Three options:

1. **No restore:** the budget is spent when the discount is granted. Simple, safe, slightly unfair on legitimate refunds.
2. **Restore campaign budget:** allows the same customer to reorder, but also allows buy-discount-refund-repeat abuse.
3. **Restore per-user usage only:** the customer can use the promotion again, but the campaign budget stays spent.

The recommendation is 3 for most campaigns and 2 only for high-value, low-volume promotions with identity verification.

> [!CAUTION]
> Restoring campaign budget on refund without a clawback policy turns a promotion into an infinite money loop: buy, get the discount, refund, repeat. The loss is bounded only by how fast the attacker can check out.

### 3.5 Settlement and Reconciliation

Every redemption produces an event; every order produces a discount amount. Settlement proves they agree.

**Double-entry style:**

| Entry | Debit | Credit |
|---|---|---|
| Redemption committed | Promotion expense | Customer receivable |
| Order cancelled | Customer receivable | Promotion expense (reversal) |
| Refund granted | Promotion expense reversal | Customer refund payable |

**Daily close:**

```text
Σ(committed redemptions for day D)  must equal  Σ(discounts on orders confirmed on D)
Σ(reversals for day D)              must equal  Σ(refunds with promo attribution on D)
Any difference > $0.01 per promotion opens an incident.
```

**Why a separate ledger rather than a counter.** A counter can be reconstructed only if every event is replayable. The ledger *is* the replay. It also gives finance the per-promotion, per-day spend they need for accrual and margin analysis.

> [!IMPORTANT]
> Reconciliation must be able to run from the event log alone. If settlement depends on live counters, a counter bug becomes an unreconcilable accounting gap.

### 3.6 Authoring, Approval, and Safe Rollout

The control plane exists to make a money-changing write slow and observable.

**Validation at author time:**

1. Schema and type checks.
2. Discount cannot exceed 100% of the scoped subtotal.
3. Budget > 0; per-day ≤ total.
4. Schedule end > start; timezone explicit.
5. No overlapping identical exclusivity groups with conflicting rules.
6. Coupon codes unique and high-entropy.
7. Benefit caps present for percentage discounts.

**Approval policy:**

| Condition | Approver |
|---|---|
| Budget ≤ $10K and discount ≤ 20% | Team lead |
| Budget ≤ $100K | Marketing manager |
| Budget > $100K or discount > 50% | Finance |
| Any rule affecting regulated categories | Legal |

**Rollout sequence:**

1. **Simulation:** replay the last 7 days of carts against the new rule and report spend, reach, and overlap with live promotions.
2. **Shadow:** evaluate the rule in production but mark the quote `shadow=true`; compare with what would have been charged.
3. **Canary:** enable for 1% of traffic for one hour; watch spend rate and error rate.
4. **Full:** publish the manifest globally.
5. **Kill switch:** always available, tested monthly.

### Interviewer Interrupt

> **Interviewer:** "Two customers hold the last $10 of a promotion budget at the same time. Both pay. What happens?"

<details>
<summary>Model answer</summary>

With reserve → commit, it cannot happen: the first reservation holds the $10, and the second gets `BUDGET_EXHAUSTED` before payment. If both somehow reserved, the commit path is the backstop: the second commit fails its atomic check and the order is re-priced before confirmation, or the promotion is removed and the customer is shown the new total.

The important part is that the failure is detected at commit, before capture, and the customer is told. A silent overspend discovered at settlement is the unacceptable outcome.

</details>

### Decision Fork: Restore Budget on Refund?

> **Choose:** A customer refunds an order that used a promotion. Do you return the discount to the campaign budget?

<details>
<summary>Reveal the recommendation</summary>

Do not restore campaign budget by default. Restore the customer's per-user usage counter so a genuine refund does not lock them out of the promotion, but treat the campaign spend as incurred when the discount was granted.

Reverse this for high-value, low-volume promotions with verified identity, where the refund rate is low and customer fairness dominates. Even then, cap restores per customer and alert on repeat cycles.

</details>

### Debug the Design

> **Scenario:** A candidate stores `remaining_budget` on the promotion row, checks it with `SELECT`, then updates it after the order is placed. Coupons are validated with `GET` then `SET`. The quote is cached for 30 minutes. Stacking applies every eligible promotion. Refunds restore the budget automatically. Find the bugs.

<details>
<summary>Reveal the bugs</summary>

Five problems:

1. **Check-then-update is a race.** Concurrent checkouts read the same remaining budget and both proceed. Use an atomic reserve with a conditional update or a Lua script.
2. **`GET` then `SET` on a coupon is a race.** Two customers can redeem a single-use code. Use `SET NX` or a unique constraint on `(code, order_id)`.
3. **A 30-minute quote cache is too long.** A promotion can end, a budget can exhaust, or the cart can change. Quotes need a short TTL and a cart version check at reservation.
4. **Applying every eligible promotion** violates exclusivity, compounds discounts, and can exceed the cart total. Use exclusivity groups, a max stack, and a deterministic tie-break.
5. **Automatic budget restore on refund** creates a buy-discount-refund loop. Make it an explicit policy with clawback controls.

</details>

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why must the budget check and decrement be atomic?</summary>

Because a check followed by a decrement has a window in which two requests both observe enough budget and both proceed. The result is an overspend that is invisible until settlement. A single script or a conditional update closes the window.

</details>

<details>
<summary>Why is a deterministic tie-break required in stacking?</summary>

Two evaluators with identical inputs must return identical quotes, or the cart and checkout disagree and the customer sees a price change. Iteration order, hash order, and floating-point comparison can all introduce nondeterminism, so the tie-break must be an explicit ordered rule ending in a stable identifier.

</details>

<details>
<summary>Why store the rule version on the order line?</summary>

Because the rule changes. Finance, support, and audit need to know which version authorized the discount at the time of purchase. Without it, a later rule edit makes historical orders unexplainable.

</details>

<details>
<summary>Why is reconciliation a separate job?</summary>

Because it must be independent of the live system's correctness. If settlement reads the same counters the live path uses, a counter bug corrupts both the spend and the proof of spend. Reconciling from immutable events gives an independent check.

</details>

---

## LLD Companion

> 🧱 The full implementation-level design — class model, rule AST, schema, patterns, and tests — is in **[LLD: Promotion Engine](../../LLD/ood-solutions/18-promo-engine.md)**. This section is the part that belongs in the HLD conversation.

### The Domain Model

```mermaid
classDiagram
    class Promotion {
        -PromotionId id
        -PromotionStatus status
        -int version
        -Schedule schedule
        -Budget budget
        -StackingPolicy stacking
        -List~Rule~ rules
        +boolean isActive(Instant now)
        +PromotionVersion approve(Actor, Instant)
    }

    class Rule {
        <<interface>>
        +boolean matches(CartContext ctx)
        +Benefit benefit()
    }

    class Condition {
        <<interface>>
        +boolean test(CartContext ctx)
    }

    class Benefit {
        <<interface>>
        +Money apply(Money running, CartContext ctx)
    }

    class BudgetAccount {
        -Money total
        -Money committed
        -Money reserved
        +Reservation reserve(Money, IdempotencyKey)
        +void commit(Reservation)
        +void release(Reservation)
    }

    class Redemption {
        -RedemptionId id
        -PromotionId promotionId
        -int ruleVersion
        -OrderId orderId
        -Money amount
        -RedemptionState state
    }

    class Quote {
        -QuoteId id
        -Money discount
        -Instant expiresAt
        -List~AppliedPromotion~ applied
    }

    Promotion "1" *-- "1..*" PromotionVersion
    PromotionVersion "1" *-- "*" Rule
    Rule --> Condition
    Rule --> Benefit
    Promotion --> BudgetAccount
    Quote --> Redemption : reserves
    Redemption --> BudgetAccount : commits
```

### The Interfaces That Matter

```java
public interface PromotionRule {
    boolean matches(CartContext context);
    Benefit benefit();
    int priority();
    Optional<String> exclusivityGroup();
}

public interface Benefit {
    Discount compute(DiscountContext context);   // pure, no side effects
}

public interface BudgetAccount {
    Reservation reserve(Money amount, IdempotencyKey key);
    void commit(ReservationId id, OrderId order);
    void release(ReservationId id, ReleaseReason reason);
}

public interface PromotionRepository {
    List<Promotion> findEligibleCandidates(CartContext context);
    PromotionVersion loadVersion(PromotionId id, int version);
}
```

**The rules are pure.** `matches` and `compute` take a context and return a result; they never read a database or mutate state. That is what makes the evaluator testable, cacheable, and safe to run in a loop over candidates.

### The Reservation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Q as Quote service
    participant R as Redemption service
    participant B as Budget account
    participant L as Ledger
    Q->>R: reserve(quoteId, orderId, key)
    R->>R: check idempotency key
    R->>B: reserve(amount, key)
    alt budget available
        B-->>R: reservation(id, expiresAt)
        R->>L: append RESERVED
        R-->>Q: reservation
    else exhausted
        B-->>R: rejected(available)
        R-->>Q: 422 BUDGET_EXHAUSTED
    end
```

### Aggregate Boundaries

| Aggregate | Invariant | Transaction |
|---|---|---|
| `Promotion` | A published version is immutable; version increments on every edit | Per promotion |
| `BudgetAccount` | `committed + reserved ≤ total` always | Per shard |
| `Redemption` | One per `(promotion_id, order_id)` | Per order |
| `Quote` | `discount ≤ subtotal`; expires | Per quote |

> [!NOTE]
> **Interview lens:** The HLD conversation stops at "atomic reserve with idempotency". The LLD conversation starts at "which object owns the invariant, and what is the transaction boundary". Bring both, or the interviewer will ask which one you actually meant.

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Budget counters | 20K/s on a hot promotion | Shard, rebalance, queue at the edge |
| 2 | Evaluator CPU | 20K evaluations/s | Compile rules, cache artifact, scale stateless workers |
| 3 | Coupon store | Single-use hot code | `SET NX`, rate limit, account binding |
| 4 | Ledger writes | 1.2K/s peak | Append-only, partitioned by promotion, async indexes |
| 5 | Artifact distribution | 50K promos, 200 MB | Delta manifests, CDN, lazy load |
| 6 | Settlement | 25M events/day | Stream aggregation plus a daily close |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Budget store down | Cannot reserve | Error rate, health checks | Fail closed for promotions; checkout proceeds at full price | No discount, clear message |
| Evaluator fleet down | No quotes | 5xx rate, latency | Serve last artifact, degrade to no-promo mode | Full price, retry later |
| Control plane down | Cannot author or approve | Publish lag | Existing promotions keep running | Marketers wait; customers unaffected |
| Bad rule published | Overspend | Spend-rate alert | Kill switch in < 1 s; roll back artifact | Discount disappears mid-campaign |
| Hot promotion | Reservation timeouts | Per-promo p99, retries | Shard budget, queue, cap concurrency | A short wait or sold out |
| Coupon double-use | Revenue loss | Duplicate redemption alert | Unique constraint, `SET NX` | One customer is told the code is used |
| Quote expires during payment | Price shock | `QUOTE_EXPIRED` rate | Re-quote before payment; extend TTL for slow flows | A refreshed total before paying |
| Refund without clawback | Abuse loop | Refund-to-promo ratio | Policy-based restore, account review | Delayed refund or account review |
| Settlement mismatch | Finance close blocked | Daily reconciliation | Incident, replay from events | No customer impact; internal escalation |
| Clock skew at boundaries | Promotion starts early or late | Boundary alerts | Server time, explicit timezone, 1-minute guard | A minute of early or late pricing |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Quote | Read-your-writes within the artifact version | Deterministic per version and cart |
| Budget reserve | Linearizable per shard | Overspend is unacceptable |
| Redemption commit | Idempotent, exactly-once effect | Money movement |
| Promotion publish | Atomic version flip | No partial rule sets |
| Spend reporting | Eventual, seconds | Dashboards, not billing |
| Settlement | Eventual, daily close | Finance-grade, independently verified |

### Degraded Modes

1. **No-promo mode:** evaluators return an empty quote; checkout proceeds at full price. The safest failure.
2. **Frozen artifact:** the control plane is down; evaluators keep the current version and stop accepting edits.
3. **Single-shard budgets:** under counter-store pressure, route all reservations for a promotion to one shard and accept lower throughput for exactness.
4. **Coupon-only mode:** disable automatic promotions, keep explicit coupon codes, which are lower volume and easier to control.

---

## At 10× Scale

At 4B evaluations/day and 250M redemptions/day:

| Bottleneck | Symptom | Fix |
|---|---|---|
| Budget counters | 200K/s on a launch | More shards, regional budgets, queueing |
| Evaluator CPU | 200K evaluations/s | SIMD-friendly rule compilation, per-category fleets |
| Coupon store | 200K attempts/s | Sharded code space, per-code rate limit |
| Ledger writes | 12K/s | Partitioned append-only log, async projection |
| Artifact size | 2 GB of rules | Category-scoped artifacts, lazy loading |
| Settlement | 250M events/day | Streaming aggregation, incremental close |
| Abuse | Coordinated multi-accounting | Graph scoring at redemption, not batch |

> [!IMPORTANT]
> At 10×, the first bottleneck is the **budget counter for a single hot promotion**, not the evaluator fleet. Evaluators scale horizontally; a single promotion's money does not.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Check budget, then decrement | Race overspends | Atomic reserve script |
| Decrement at quote time | Abandoned carts spend budget | Reserve, commit on payment, release on failure |
| Cache eligibility for minutes | Kill switch and budget exhaustion ignored | Cache the artifact, not the decision |
| Apply all eligible promotions | Exclusivity violated, discounts compound | Groups, max stack, tie-break |
| Non-deterministic stacking | Cart and checkout disagree | Stable ordering and lexicographic tie-break |
| Restore budget on every refund | Buy-refund abuse loop | Policy-based clawback |
| Mutable redemption counter | No audit, no replay | Append-only ledger |
| Live catalog read on the receipt | Totals change after the fact | Snapshot the rule version and amount |
| Nightly cap enforcement | A day of overspend | Enforce on the reservation path |
| Hard-delete promotions | Audit and dispute gaps | Retire and archive, never delete |

### Spot the Mistake

> A candidate says: "We enforce the campaign budget with a nightly report that sums redemptions and disables the promotion if it exceeded the cap." What is wrong?

<details>
<summary>Answer</summary>

The cap is enforced up to 24 hours late. At 1,200 redemptions per second and a $4 average discount, that is up to $400M of unintended spend before the report runs — assuming the report is even correct.

Budget enforcement has to be on the reservation path, atomically, because that is the only point where you can refuse to grant the discount. Reporting is for detection and reconciliation, not for control.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Control plane / data plane split | One service | Publishing must not affect checkout | Volume is tiny and SLAs are loose |
| Compiled artifacts | Interpret rules from DB | 20K/s cannot parse and join | Rules change every minute |
| Reserve → commit → release | Decrement at quote | Abandoned carts would spend budget | Carts are never abandoned |
| Sharded budgets | Single counter | Hot promotion saturates one key | No promotion exceeds 10K/s |
| Append-only ledger | Mutable counters | Audit, replay, refunds | Spend is not audited |
| Quote TTL 15 min | No expiry | Price must be re-validated | Payment is instantaneous |
| Deterministic stacking | Best-effort order | Cart and checkout must agree | One promotion per cart |
| No budget restore on refund | Automatic restore | Prevents buy-refund loops | Refund rate is negligible |
| Fail closed on budget store | Fail open | Overspend is worse than no discount | Promotion is cosmetic |
| Per-promotion kill switch | Global only | Blast radius control | Fewer than ten promotions |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify lifecycle stages and scale | Do you separate authoring from redemption? |
| 5–10 | Estimate evaluations, redemptions, spend | Can you state the 16:1 ratio and the money at risk? |
| 10–20 | Draw control plane and data plane | Is publishing decoupled from checkout? |
| 20–30 | Deep dive: budget concurrency | Do you use an atomic reserve and idempotency? |
| 30–38 | Deep dive: stacking and quote consistency | Is the result deterministic and the receipt immutable? |
| 38–43 | Abuse, refunds, settlement | Do you know what the user and finance see? |
| 43–45 | Summarize trade-offs | Can you compress it to one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Scope | Just a coupon field | Full lifecycle | Lifecycle plus finance and abuse |
| Correctness | Check-then-write | Atomic counter | Reserve/commit/release with idempotency and reconciliation |
| Determinism | Apply in list order | Priority ordering | Groups, bounded search, stable tie-break |
| Communication | Jumps to Redis | Structured | Leads with "promotions are money" |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "A promotion engine is a financial system with a marketing UI."
2. **Scale:** 50K promos, 400M evaluations, 25M redemptions, $100M/day.
3. **Lifecycle:** draft → approve → compile → schedule → active → paused/ended → settled → archived.
4. **Planes:** control plane authors and publishes; data plane evaluates in memory.
5. **Quote:** eligibility → benefit → stacking → quote with a TTL.
6. **Money:** reserve → commit → release, atomic, idempotent on order ID.
7. **Hot promo:** shard the budget, rebalance, cap concurrency.
8. **Consistency:** quote is a promise, order is the record, rule version is snapshotted.
9. **Abuse:** code entropy, velocity, device graph, refund clawback policy.
10. **Close:** "Author money carefully, compile it once, reserve it atomically, reconcile it forever."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you stop a promotion from overspending its budget?

<details>
<summary>Model answer</summary>

Reserve the discount atomically at checkout with a Lua script or conditional update over `total − committed − reserved`. Commit on payment success and release on failure, all idempotent on order ID. Shard the counter for hot promotions and rebalance across shards. Enforce on the reservation path, never in a nightly report.

**What earns the point:** the three-state budget and the atomicity, not just "use Redis".

</details>

### Q2. How do you decide which promotions stack?

<details>
<summary>Model answer</summary>

Each promotion declares an exclusivity group, a stackable flag, a priority, and an application order. The engine keeps the best offer per group, enumerates combinations up to a max stack, applies them in priority order on the running price, and picks the highest customer discount. Ties break on company cost, then priority, then promotion ID for determinism.

**What earns the point:** bounded enumeration plus a deterministic tie-break.

</details>

### Q3. A customer says the discount disappeared between cart and checkout. What happened, and how do you prevent it?

<details>
<summary>Model answer</summary>

Likely causes: the quote expired, the cart changed, the budget exhausted, or the promotion was paused. The fix is a quote with a cart version and a TTL, an explicit error code at reservation, and a re-quote that shows the new total before payment. Never silently change the price.

**What earns the point:** the explicit mismatch contract and the refusal to charge a different amount silently.

</details>

### Q4. How do you support a flash sale with 20K redemptions per second on one promotion?

<details>
<summary>Model answer</summary>

Shard the budget into 16–64 slices, route by `order_id`, and rebalance when utilization skews. Put a queue or admission control in front if the arrival rate still exceeds the reservation capacity. Keep the coupon space sharded by hash so no single code key is hot. The cap stays exact per shard, with a bounded and reconciled stranded amount.

**What earns the point:** naming the hot key and the exactness trade-off.

</details>

### Q5. How do refunds interact with promotion budget?

<details>
<summary>Model answer</summary>

By default, do not restore campaign budget; restore only the customer's per-user usage so a genuine refund does not lock them out. Otherwise you create a buy-discount-refund loop. For high-value, low-volume campaigns with verified identity, allow restores with caps and anomaly alerts. Post reversing ledger entries either way.

**What earns the point:** treating it as a policy with an abuse model, not a mechanical reversal.

</details>

### Q6. How do you test a promotion engine?

<details>
<summary>Model answer</summary>

Property-based tests for invariants: discount never exceeds subtotal, never negative, one redemption per order, committed never exceeds total, determinism across repeated evaluation. Decision tables for eligibility combinations. Replay simulation against historical carts for spend and reach. Chaos tests for counter and ledger failures. Reconciliation checks in staging with synthetic orders.

**What earns the point:** invariants and replay, not example-based unit tests.

</details>

---

## Flashcards

<details>
<summary>Why is evaluation separate from redemption?</summary>

Evaluation is read-only, runs 400M times a day, and can be slightly stale. Redemption moves money 25M times a day and must be atomic and durable. Merging them makes reads transactional or money approximate.
</details>

<details>
<summary>What are the three budget states?</summary>

Committed (spent), reserved (held for in-flight checkouts), and available = total − committed − reserved. Reserve moves available to reserved; commit moves reserved to committed; release returns reserved to available.
</details>

<details>
<summary>Why is check-then-decrement wrong?</summary>

Two concurrent requests can both observe enough budget and both proceed, overspending. The check, comparison, and write must be one atomic operation.
</details>

<details>
<summary>Why compile rules instead of interpreting them?</summary>

Parsing and joining per evaluation is too slow at 20K/s. Compilation validates once, resolves references, and produces a compact artifact the evaluator can walk without I/O or parsing.
</details>

<details>
<summary>What is an exclusivity group?</summary>

A set of promotions where at most one may apply to a cart, such as all category sales. It encodes business policy and bounds the stacking search.
</details>

<details>
<summary>Why is a deterministic tie-break required?</summary>

Identical inputs must produce identical quotes, or the cart and checkout disagree. Ties break on company cost, then priority, then a stable identifier.
</details>

<details>
<summary>What is a quote's role?</summary>

A promise with a TTL and a cart version. It is not the record; the order is. Reservation validates it, and expiry forces a re-quote.
</details>

<details>
<summary>Why snapshot the rule version on the order?</summary>

The rule changes over time. Finance, support, and audit need to know which version authorized the discount at purchase, and the receipt must remain explainable.
</details>

<details>
<summary>Why must the kill switch take effect in under a second?</summary>

A bad rule can spend millions per minute. Stopping new reservations quickly bounds the loss; commits already in flight must still be honoured.
</details>

<details>
<summary>Why shard a budget, and what does it cost?</summary>

One key saturates under a hot promotion. Sharding multiplies throughput but can strand budget in an unused shard, so the design needs rebalancing and reconciliation.
</details>

<details>
<summary>What is the refund rule of thumb?</summary>

Restore the customer's usage, not the campaign budget. Restoring budget enables buy-discount-refund loops; restoring usage preserves fairness.
</details>

<details>
<summary>Why an append-only ledger?</summary>

It provides audit, replay, and refund reconciliation. A mutable counter tells you how much was spent but not who spent it, on which order, or under which rule version.
</details>

<details>
<summary>What breaks first at 10×?</summary>

The budget counter for a single hot promotion, not the evaluator fleet. Evaluators scale horizontally; one promotion's money does not.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Lifecycle | Draft → approve → publish → active → end → settle | **9 stages** |
| Planes | Control authors, data evaluates | **50K promos, 20K/s** |
| Rules | Compiled artifacts, in-memory | **1M rules, 200 MB** |
| Quote | Eligibility → benefit → stacking | **p99 < 50 ms** |
| Money | Reserve → commit → release | **25M/day, zero overspend** |
| Budget | Sharded atomic counters | **16–64 shards** |
| Stacking | Groups, max 3, stable tie-break | **≤ 10 combinations** |
| Consistency | Quote TTL, order snapshot | **15 min, rule version stored** |
| Abuse | Entropy, velocity, device graph | **60-bit codes** |
| 10× | Hot promotion counter first | **Not the evaluator** |

**The one sentence:** *Author money carefully, compile it once, reserve it atomically, and reconcile it forever.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Promotion** | A versioned, approved rule that grants a discount |
| **Quote** | A time-limited promise of a discount for a specific cart |
| **Reservation** | A temporary hold on budget and usage for an in-flight checkout |
| **Exclusivity group** | Promotions that may not combine; at most one applies |
| **Stacking** | Applying more than one promotion to a single cart |
| **Budget shard** | A partition of a promotion's budget used to scale reservations |
| **Redemption ledger** | The append-only record of every reserved, committed, and released discount |
| **Clawback** | Recovery of a discount after a refund or abuse finding |
| **Settlement** | The daily reconciliation of redemptions against order discounts |
| **Kill switch** | A control-plane action that disables new redemptions within seconds |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why is a promotion engine a financial system?</summary>

Because it authorizes the transfer of value without per-transaction review. The rule version, approval, budget, and redemption history are financial records, and a rule bug spends real money at machine speed. That is why it needs atomicity, audit, approval, and reconciliation, not just a discount calculation.

</details>

<details>
<summary>2. Why reserve instead of decrementing at quote?</summary>

A quote is not a sale. Decrementing at quote spends budget on abandoned carts and gives no path to recover it. Reserving holds the money for a short window, commits only on payment, and releases on failure, so spend tracks actual sales.

</details>

<details>
<summary>3. How do you keep stacking deterministic?</summary>

Fix the order: eligibility filters, best offer per exclusivity group, bounded enumeration up to the max stack, application in priority order, and a tie-break on company cost, then priority, then a stable identifier. Determinism is a testable property, not a hope.

</details>

<details>
<summary>4. Why does the receipt store the rule version?</summary>

Because the rule changes. The order must remain explainable years later, and finance or support may need to know exactly which rule authorized which amount on that date. Storing only the promotion ID loses that history.

</details>

<details>
<summary>5. What breaks first at 10×?</summary>

The budget counter for one hot promotion. Evaluators scale out cheaply, but a single promotion's money is a serialization point, so it needs sharding, rebalancing, and admission control before anything else.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **50K** active promotions, **~1M** rules, **~200 MB** compiled artifact.
2. **400M** evaluations/day, **20K/s** peak.
3. **25M** redemptions/day, **1,200/s** peak.
4. **$100M/day** spend, **$36.5B/year** at a $4 average discount.
5. **p99 < 50 ms** quote, **< 20 ms** reservation, **< 1 s** kill switch.
6. **16–64** budget shards for a hot promotion.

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

- [LLD: Promotion Engine](../../LLD/ood-solutions/18-promo-engine.md) — class model, rule AST, schema, and tests
- [Rate limiter](rate-limiter.md) — atomic counters and bounded overshoot
- [Notification platform](notification-platform.md) — campaign fan-out and kill switches
- [Amazon e-commerce DDD case study](../../Architecture/ddd/09-case-study-amazon-ecommerce.md) — order snapshot and checkout saga
- [Ride matching](ride-matching.md) — assignment under contention
- [Redis deep dive](../../technologies/redis/README.md) — Lua, `SET NX`, and hot keys
- [Kafka deep dive](../../technologies/kafka/README.md) — redemption event streams

---

*Calibrated to: Principal Engineer interview at Amazon / Walmart / Shopify / Stripe — 400M evaluations/day, $100M/day of discounts, atomic money movement, and a lifecycle that outlives every campaign.*

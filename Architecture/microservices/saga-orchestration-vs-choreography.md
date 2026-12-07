# Saga: Orchestration vs Choreography

> **Both styles pass the happy-path demo. They diverge on the day step three fails and nobody can say which orders are stuck.**
>
> The choice is not a matter of taste. It changes who can answer "what is happening?", how a new step is added, and what a 3 a.m. recovery looks like.

**Scale of the worked example:** 6M orders/day · 200 orders/s peak · 5-step saga · at-least-once delivery<br>
**Target:** Principal / Staff Engineer — payments, checkout, fulfillment, any multi-service workflow<br>
**Decision:** who owns the workflow state, and where it lives<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Distributed transactions](../distributed-systems/distributed-transactions.md) · [Idempotency](../distributed-systems/idempotency-and-exactly-once.md) · [Service decomposition](service-decomposition.md) · [Failure scenarios](../distributed-systems/failure-scenarios.md)

> [!NOTE]
> This page assumes the saga pattern is already understood. It is about the **operational choice** between a central state machine and emergent event reactions — the part that decides whether you can debug the workflow at 3 a.m.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | State the decision rule |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-two-shapes) + [the worked failure](#level-3--a-worked-failure) | Compare both on the same failure |
| **🧠 45 minutes** | The full page + [recovery design](#34-recovery-and-the-stuck-saga) | Defend the choice and design the recovery path |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The two shapes
- [ ] Compensation semantics
- [ ] Worked failure
- [ ] Recovery and stuck sagas
- [ ] Decision rule
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A business transaction spans five services and must not use a distributed transaction. Both styles solve the happy path. The difference appears under partial failure: orchestration keeps the workflow state in one place, choreography scatters it across the event log of every participant.

**Solution.** Choose by **step count, compensation complexity, and the need for operational visibility**. Orchestrate workflows longer than about four steps or with ordered compensations. Choreograph short, broadcast-style reactions where many independent consumers care about an event.

**Hardest part.** Recovery. A stuck saga must be discoverable in one query, resumable from a recorded state, and safe to retry. Choreography makes discovery hard; orchestration makes resumption easy but concentrates the coupling.

**One sentence.** *Orchestrate the commitment, choreograph the notification.*

> [!IMPORTANT]
> The saga log is an **operational** record, not the business record. The order table is the truth; the saga is how you got there and how you recover.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Steps in the worked saga | **5** | Above ~4, orchestration wins on visibility |
| Saga volume | **6M/day, 200/s peak** | Peak is 2.9× average; not a toy workflow |
| Saga log volume | **~9.6 GB/day** | 6M sagas × 8 transitions × 200 B |
| Added latency per orchestrated step | **1–3 ms p99** | 5 steps ≈ 5–15 ms against a 2 s budget |
| Compensation latency | **20 ms release, 300–800 ms void, 3–5 days refund** | Compensations are not symmetric |

---

## The Big Picture

```mermaid
flowchart LR
    subgraph Orchestrated
        O[Order saga<br/>state machine]
        O -->|Reserve| I[Inventory]
        O -->|Authorize| P[Payments]
        O -->|Create| F[Fulfillment]
    end

    subgraph Choreographed
        E[(Event bus)]
        E -->|OrderCreated| I2[Inventory]
        I2 -->|StockReserved| E
        E -->|StockReserved| P2[Payments]
        P2 -->|PaymentAuthorized| E
        E -->|PaymentAuthorized| F2[Fulfillment]
    end

    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1

    class O,I,P,F write
    class E storage
    class I2,P2,F2 write
```

**One diagram, two information flows.** In orchestration, the state lives in the orchestrator and every participant answers to it. In choreography, the state is implied by which events have been published, and no component knows the whole.

### Follow One Happy Path

| Time | Orchestration | Choreography |
|---|---|---|
| **T+0 ms** | Saga starts, state `CREATED` | Order publishes `OrderCreated` |
| **T+20 ms** | Calls inventory, state `RESERVING` | Inventory consumes, reserves |
| **T+45 ms** | Reservation recorded, state `RESERVED` | Inventory publishes `StockReserved` |
| **T+50 ms** | Calls payments | Payments consumes, authorizes |
| **T+830 ms** | Authorization recorded, state `AUTHORIZED` | Payments publishes `PaymentAuthorized` |
| **T+835 ms** | Calls fulfillment, state `SHIPPING` | Fulfillment consumes, creates shipment |
| **T+840 ms** | State `COMPLETED`; order set `CONFIRMED` | Order consumes `ShipmentCreated`, confirms |
| **T+845 ms** | Notification event published | Notification consumes independently |

**Latency.** Orchestration adds a control hop per step (1–3 ms each). Choreography pays a broker round trip per hop (typically 5–20 ms including consumer poll). Counter-intuitively, **choreography is often slower end to end**, because each service waits for a poll cycle rather than a direct call.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Where is the workflow state?** | "In the events" | A durable saga record with the current step and attempt count |
| 2 | **How do you compensate?** | "Call the reverse API" | A semantically opposite action with its own failure and latency |
| 3 | **How do you find a stuck workflow?** | "Search the logs" | One indexed query on the saga store, with alerts on age |

> [!NOTE]
> **Interview lens:** The interviewer is listening for the recovery story, not the pattern name. "How do you find the orders that are stuck right now?" separates people who have operated a saga from people who have read about one.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why does choreography often have higher end-to-end latency?</summary>

Because each step waits for a broker write, a consumer poll, and a handler execution. That is typically 5–20 ms per hop, versus 1–3 ms for a direct call. Choreography trades latency and visibility for loose coupling; it is not automatically faster just because it is asynchronous.

</details>

<details>
<summary>Why is the saga log not the business record?</summary>

Because it records the orchestration's progress, including retries and compensations, and it may be pruned or archived. The order table is the state the customer and finance rely on. Conflating them means a saga cleanup job can erase the audit trail of a purchase.

</details>

<details>
<summary>What is the one sentence that captures the rule?</summary>

*Orchestrate the commitment, choreograph the notification.*

</details>

---

## Level 1 — The Two Shapes

> 🧮 **Goal:** Compare the two styles on the properties that determine operability, not on ideology.

### 1.1 Orchestration

A central component owns the sequence, the state, and the compensations. Participants expose idempotent commands.

```mermaid
sequenceDiagram
    autonumber
    participant O as Order saga
    participant I as Inventory
    participant P as Payments
    participant F as Fulfillment
    participant S as Saga store

    O->>S: create saga (CREATED)
    O->>I: reserve(orderId, items)
    I-->>O: reservationId
    O->>S: RESERVED
    O->>P: authorize(orderId, amount)
    P-->>O: authId
    O->>S: AUTHORIZED
    O->>F: createShipment(orderId)
    F-->>O: shipmentId
    O->>S: COMPLETED
```

| Property | Consequence |
|---|---|
| Workflow logic | In one place, reviewable, testable |
| State | Durable, queryable, resumable |
| Coupling | Orchestrator depends on every participant |
| Failure visibility | One query: `WHERE state = 'STUCK'` |
| Adding a step | One change, one deploy |
| Single point of failure | The orchestrator, mitigated by stateless workers and a durable store |

### 1.2 Choreography

Each service reacts to events and publishes its own. The workflow is emergent.

```mermaid
sequenceDiagram
    autonumber
    participant E as Event bus
    participant Ord as Ordering
    participant Inv as Inventory
    participant Pay as Payments
    participant Ful as Fulfillment

    Ord->>E: OrderCreated
    E->>Inv: OrderCreated
    Inv->>E: StockReserved
    E->>Pay: StockReserved
    Pay->>E: PaymentAuthorized
    E->>Ful: PaymentAuthorized
    Ful->>E: ShipmentCreated
    E->>Ord: ShipmentCreated
```

| Property | Consequence |
|---|---|
| Workflow logic | Nowhere and everywhere; emerges from subscriptions |
| State | Implied by the event history of each participant |
| Coupling | Services know event schemas, not each other |
| Failure visibility | Requires joining logs or building a projection |
| Adding a step | Often a new consumer plus a new event, with no central change |
| Single point of failure | The broker, shared by every step |

### 1.3 The Comparison, With Numbers

| Dimension | Orchestration | Choreography |
|---|---|---|
| Added latency per step | **1–3 ms** direct call | **5–20 ms** broker round trip |
| Workflow visibility | **1 query** | N log searches or a projection you must build |
| Coupling to participants | High: the orchestrator knows all | Low: services know events only |
| Coupling to schema | Command contracts | **Event schemas, permanently** |
| Adding a step | 1 code change, 1 deploy | 1–3 services touched, coordinated schema |
| Testing the workflow | Unit-test the state machine | Integration test the whole chain |
| Failure handling | Explicit per state | Implicit per consumer |
| Recovery | Resume from recorded state | Replay events, rely on idempotency |
| Ownership | One team owns the workflow | Distributed across teams |
| Best fit | Commitments, money, ordered steps | Broadcast facts, many independent consumers |

> [!WARNING]
> "Choreography decouples services" is half true. It removes the runtime dependency and replaces it with a **schema dependency** that is harder to change, because an event may have unknown consumers. An orchestrator's command is a visible contract; an event is a contract with an invisible audience.

### Predict Before You Scroll

> **Predict:** A team replaces a synchronous payment call with an event to improve availability. What improves, and what gets worse?

<details>
<summary>Reveal</summary>

**Improves:** checkout no longer fails when the payment service is down. The order can be accepted, marked pending, and confirmed asynchronously. The availability chain loses a link.

**Gets worse:** the customer no longer receives a definitive outcome at checkout. You now need a `PENDING_PAYMENT` state, a notification when it resolves, and a reconciliation path for the unknown case. Confirmation latency increases, and the duplicate problem moves to the consumer, which must be idempotent.

So the trade is availability for immediacy and simplicity. If the product can tolerate "we will email you when payment clears", the event is a good trade. If it cannot, the synchronous call with a deadline is the right design.

</details>

### 1.4 Compensation Semantics

A compensation is not "undo". It is a new business action that offsets the effect, and it has its own failure modes.

| Step | Action | Compensation | Compensation latency | Can it fail? |
|---|---|---|---|---:|
| Reserve inventory | `reserved += n` | `reserved -= n` | 20 ms | Yes; TTL is the backstop |
| Authorize payment | hold funds | void the authorization | 300–800 ms | Yes; the hold can expire |
| Create shipment | insert shipment | cancel before dispatch | seconds to hours | Yes, if already dispatched |
| Capture payment | move funds | refund | **3–5 business days** | Yes, and it is visible to the customer |
| Send notification | deliver message | send a correction | seconds | Yes, and duplicates are common |

**The asymmetry is the design constraint.** A void is fast and invisible; a refund is slow and appears on a statement. That is why the sequence matters: do the reversible, fast things first and the hard-to-reverse things last.

> [!CAUTION]
> A compensation that runs before the original action is confirmed is worse than no compensation. If the authorization times out and you void an authorization that never existed, you may void a later legitimate one if the idempotency key is reused. Always confirm state before compensating.

### Checkpoint 2 — The Shapes

<details>
<summary>Why is an event schema a stronger coupling than a command?</summary>

Because a command has a known caller and a known callee, so a change can be coordinated. An event may have consumers the publisher does not know about, including analytics and partner integrations. Changing its shape can break them silently, which makes event schemas effectively permanent.

</details>

<details>
<summary>Why are refunds a poor compensation in a checkout saga?</summary>

Because they are slow, visible, and sometimes partial. The customer sees a charge and then a refund days later, which looks like an error. The design should avoid capturing before the commitment is certain, so that the common failure path is a void rather than a refund.

</details>

---

## Level 2 — Designing the Workflow

> 🏗️ **Goal:** Specify the states, timeouts, and idempotency for a five-step saga.

### 2.1 The State Machine

```mermaid
stateDiagram-v2
    [*] --> Created
    Created --> Reserving: reserve
    Reserving --> Reserved: reserved
    Reserving --> Failed: out of stock
    Reserved --> Authorizing: authorize
    Authorizing --> Authorized: authorized
    Authorizing --> AuthorizeUnknown: timeout
    AuthorizeUnknown --> Authorized: reconciliation says yes
    AuthorizeUnknown --> Compensating: reconciliation says no
    Authorized --> Shipping: create shipment
    Shipping --> Completed: shipment created
    Shipping --> Compensating: shipment failed
    Compensating --> Compensated: released and voided
    Compensating --> Stuck: compensation failed
    Failed --> [*]
    Compensated --> [*]
    Completed --> [*]
    Stuck --> [*]
```

**Every state is durable.** A worker crash resumes from the last state, not from the beginning. The `AuthorizeUnknown` state is the one that separates a real design from a demo: it exists because a timeout does not tell you whether the payment succeeded.

### 2.2 Timeout Budgets

A saga needs a deadline per step and for the whole workflow, or a single slow provider holds resources forever.

| Step | Per-attempt timeout | Attempts | Step budget | Rationale |
|---|---:|---:|---:|---|
| Reserve | 150 ms | 2 | 300 ms | Idempotent, cheap to retry |
| Authorize | 800 ms | 2 | 1.6 s | Provider p99 800 ms; query before retry |
| Create shipment | 300 ms | 3 | 900 ms | Internal, idempotent |
| Compensate | 500 ms | 5 | 2.5 s | Must not give up; alert on failure |
| **Whole saga** | | | **30 s** | Beyond this, a human investigates |

```text
Peak: 200 sagas/s
In-flight at 30 s worst case: 200 × 30 = 6,000 sagas
Active record size: ~600 B
In-flight state: 6,000 × 600 B = 3.6 MB — trivial
Daily log: 6M sagas × 8 transitions × 200 B = 9.6 GB/day
Retention: 30 days hot = 288 GB; archive after settlement
```

**The in-flight state is tiny; the log is not.** That is why the saga store is usually a durable database for active sagas and an append-only archive for completed ones.

### 2.3 Idempotency Per Step

| Step | Idempotency key | Duplicate behavior |
|---|---|---|
| Reserve | `(order_id, sku)` | Returns the existing reservation |
| Authorize | `order_id` sent to the PSP | PSP returns the original authorization |
| Create shipment | `(order_id, shipment_seq)` | Returns the existing shipment |
| Compensation | `(order_id, step)` | Second call is a no-op success |
| Publish event | `(aggregate_id, version)` | Consumer deduplicates |

**Without idempotency, at-least-once delivery becomes double charging.** The broker guarantees at least one delivery; the saga must make the second one harmless.

### Choose the Style

> **Question:** A marketplace must, on order placement, reserve stock, authorize payment, create a shipment, and notify the seller, the buyer, analytics, and the warehouse. Which style?

| Option | Design |
|---|---|
| **A** | Full choreography: every step is an event reaction |
| **B** | Full orchestration: one saga calls every participant, including notifications |
| **C** | Orchestrate reserve → authorize → ship; publish `OrderConfirmed` for all notifications |
| **D** | Two-phase commit across the four services |

<details>
<summary>Reveal the answer</summary>

**C.** The first three steps are a commitment with ordered compensations and a need for a single stuck-workflow query, so they belong in an orchestrator. The four notifications are independent consumers of a fact, so they belong in choreography — adding a fifth consumer should not require touching the workflow.

A fails operationally: nobody can answer "which orders are stuck at payment" without joining four logs. B builds a notifier inside the orchestrator, so every new audience becomes a workflow change. D is not available because the payment provider is external.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Why does the saga need a whole-workflow deadline as well as per-step timeouts?</summary>

Because per-step timeouts bound each call but not the total. Five steps with generous retries can hold a reservation for minutes, and at 200/s that becomes a large in-flight population and stale inventory holds. A workflow deadline caps the total and forces a decision: complete, compensate, or escalate.

</details>

<details>
<summary>Why is `AuthorizeUnknown` a separate state?</summary>

Because a timeout is not a failure. The provider may have authorized the charge. Treating it as failure risks a void of a real hold; treating it as success risks shipping unpaid goods. The state records the ambiguity and drives a reconciliation query before any compensation.

</details>

<details>
<summary>Why does the duplicate behavior of reserve return the existing reservation instead of creating a second?</summary>

Because at-least-once delivery means the same command can arrive twice. Creating a second reservation would hold double the stock for one order, and the second release would free stock that another order may already depend on. Returning the existing reservation makes the retry a no-op.

</details>

---

## Level 3 — A Worked Failure

> 🔬 **Goal:** Trace one failure through both styles and compare what the operator can see and do.

### 3.1 The Failure

At `T+0`, an order enters the saga. Stock reserves successfully. The payment authorization call times out after 800 ms. The provider actually authorized the charge but the response was lost.

This is not an exotic case. At 200 orders/s and a 0.01% timeout rate, it happens about **once every 50 seconds** — roughly 1,700 times a day.

### 3.2 Orchestration Trace

| Time | State | Action | Operator sees |
|---|---|---|---|
| T+0 ms | `CREATED` | Saga created | 1 row |
| T+40 ms | `RESERVED` | Stock held | `reservation_id` |
| T+45 ms | `AUTHORIZING` | Call sent | attempt = 1 |
| T+845 ms | `AUTHORIZE_UNKNOWN` | Timeout | **`state = AUTHORIZE_UNKNOWN`** |
| T+900 ms | `AUTHORIZE_UNKNOWN` | Query by idempotency key | PSP says "unknown" |
| T+1.7 s | `AUTHORIZE_UNKNOWN` | Retry once | attempt = 2 |
| T+2.5 s | `AUTHORIZE_UNKNOWN` | Retry timed out | `next_action = RECONCILE` |
| T+30 s | `AUTHORIZE_UNKNOWN` | Reconciliation job queries PSP | PSP says **authorized** |
| T+30.1 s | `AUTHORIZED` | Continue to shipping | Normal completion |

**What the operator can do at T+3 s.** One query:

```sql
SELECT order_id, state, attempts, next_action, created_at
FROM sagas
WHERE state IN ('AUTHORIZE_UNKNOWN', 'STUCK', 'COMPENSATING')
  AND created_at < now() - interval '10 seconds';
```

The result is a bounded list of orders needing reconciliation, each with the exact step and attempt count. The recovery job is idempotent and can be run by hand.

### 3.3 Choreography Trace

| Time | Event | State implied | Where it is visible |
|---|---|---|---|
| T+0 | `OrderCreated` | order exists | order service log |
| T+40 | `StockReserved` | stock held | inventory log and topic |
| T+45 | payment consumer calls PSP | — | payment log |
| T+845 | timeout, no event published | **unknown** | payment log only |
| T+846 | *(nothing)* | — | — |
| T+15 min | reservation TTL expires | stock released | inventory job |
| T+30 min | order still `AWAITING_PAYMENT` | stuck | order table |

**The four possible states, all invisible from one place:**

1. Payment authorized, no event: the customer is charged, the order is not confirmed, and stock is released after 15 minutes. **A charge with no order.**
2. Payment failed, no event: the order waits forever, stock is held until TTL. **A stuck order and a stranded reservation.**
3. Payment authorized, event published, then the consumer crashes: the retry may double-consume if not idempotent.
4. Payment failed, event published, but the compensation consumer is down: the reservation is held until TTL.

**What the operator can do at T+3 s.** Nothing reliable. They must search five services' logs by correlation ID, and the correlation ID may not be propagated through the payment provider. The first alert usually comes from a customer.

### 3.4 Recovery and the Stuck Saga

| Style | Discovery | Recovery | Risk |
|---|---|---|---|
| Orchestration | Indexed query on saga state | Resume or compensate from recorded state | Low; idempotent by design |
| Choreography | Build a projection over all events | Replay events, or write a one-off reconciler per service | High; each reconciler is new code |

**The orchestrated recovery job:**

```text
Every 30 s:
  select sagas where state = AUTHORIZE_UNKNOWN and age > 10 s
  for each:
    result = psp.query(idempotency_key = order_id)
    if authorized: transition AUTHORIZED, continue
    if declined:  transition COMPENSATING, release reservation
    if unknown and age > 5 min: transition STUCK, page on-call
```

That job is the design. It is why orchestration is the default for commitments: the ambiguity has a home.

> [!IMPORTANT]
> The most dangerous state in any saga is not "failed". It is "unknown". A failed step has a compensation; an unknown step has a question, and the system must be able to ask it repeatedly and safely.

### 3.5 Adding a Step

The requirement: after authorization, run a fraud re-check that can reject the order.

| Style | Work | Coordination |
|---|---|---|
| Orchestration | Add a state and a transition; deploy the orchestrator | One team, one review |
| Choreography | Emit a new event, add a consumer, update two existing consumers to wait for the new event, version the schema | Three teams, coordinated release |

This is the strongest practical argument for orchestration: **workflow change is a local change**. Choreography optimizes for adding a *consumer of a fact*, not for changing the *sequence of a commitment*.

### 3.6 The Hybrid, Which Is the Real Answer

Most mature systems do both:

| Layer | Style | Why |
|---|---|---|
| Checkout: cart → reserve → authorize → confirm | **Orchestration** | Ordered commitment, compensations, one stuck query |
| Order confirmed → fulfillment, notifications, analytics, search | **Choreography** | Broadcast fact, unknown and growing consumer set |
| Refund: return → inspect → refund → restock | **Orchestration** | Multi-step, money, regulatory audit |

**The rule of thumb:** orchestrate the thing that can leave the business in an inconsistent state; choreograph the things that only need to know it happened.

### Interviewer Interrupt

> **Interviewer:** "Choreography is more decoupled. Why would you ever add a central orchestrator?"

<details>
<summary>Model answer</summary>

Because decoupling is not the only quality attribute. An orchestrator gives me one durable record of where each workflow is, which means one query to find stuck orders and one place to resume them. With choreography, the state is implied by five event logs, and the recovery path is new code per incident.

I still choreograph the fan-out after the commitment, because adding a consumer there should not touch the workflow. The choice is per workflow: orchestrate the commitment, choreograph the notification. The orchestrator is not a distributed transaction — it holds no locks and every step is idempotent and compensable.

</details>

### Decision Fork: Central Saga Store or Event-Sourced State?

> **Choose:** The orchestrator can keep its state in a relational table with a state column, or derive it by replaying its own command events.

<details>
<summary>Reveal the recommendation</summary>

Use a relational table with an explicit state column for the active saga, and append events for audit. The table gives you an index for the stuck-workflow query and an optimistic-locking update for exactly-once transitions. Event sourcing gives you a perfect history but makes the operational query a projection you must build and maintain.

Reverse this if the workflow is long-lived (days), audited at every transition, and already inside an event-sourced domain. Even then, keep a materialized `state` column for operations — the on-call engineer should not need to replay to answer "where is order 123?"

</details>

### Debug the Design

> **Scenario:** A team implements choreography for checkout. Each service publishes an event after its local transaction. Payment publishes `PaymentAuthorized` after calling the provider. There is no outbox, no idempotency key, and no reconciliation job. The order service consumes `PaymentAuthorized` and sets the order to confirmed. Find the bugs.

<details>
<summary>Reveal the bugs</summary>

1. **No outbox.** The database commit and the event publish are separate operations. A crash between them loses the event permanently: money captured, order never confirmed. This is the dual-write bug, and at 6M orders/day it is not rare.
2. **No idempotency key.** At-least-once delivery means `PaymentAuthorized` can arrive twice. If the handler is not idempotent, the order is confirmed twice or the customer is charged twice.
3. **No `PaymentUnknown` state.** A timeout is treated as failure, so a real authorization can be voided or ignored. The ambiguity has no home.
4. **No reconciliation.** There is no job that compares the payment provider's ledger to the order state, so drift is discovered by customers.
5. **No stuck detection.** An order waiting for an event that will never arrive has no timeout, no alert, and no owner.

The fix is not "add an orchestrator" necessarily; it is outbox, idempotency, an unknown state, reconciliation, and age-based alerting. Orchestration makes those five things easier to build, which is the actual argument for it.

</details>

### Checkpoint 4 — The Failure

<details>
<summary>Why is the unknown state more dangerous than the failed state?</summary>

A failed step has a defined compensation. An unknown step may have succeeded, so compensating could undo a real effect and continuing could duplicate it. Without a reconciliation query, the system has no safe action, and the ambiguity persists silently.

</details>

<details>
<summary>Why does choreography make adding a step expensive?</summary>

Because the sequence is implicit in who subscribes to what. Inserting a step means changing which events trigger which consumers, often in multiple services, and versioning the event schema for an unknown audience. In orchestration, the sequence is explicit in one state machine.

</details>

<details>
<summary>What is the first thing to build in any saga?</summary>

Idempotency for every step, and a durable record of the current state. Without those two, retries duplicate effects and recovery is guesswork. The style choice comes after.

</details>

---

## Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Orchestrator down | New sagas stall | Health check, queue depth | Stateless workers restart; durable state resumes | A delay, then normal |
| Saga store unavailable | Cannot record progress | Write error rate | Stop accepting new sagas; fail closed | "Try again" |
| Payment timeout | Unknown authorization | `AUTHORIZE_UNKNOWN` count | Reconcile by idempotency key before acting | "Confirming payment" |
| Compensation fails | Stock held or funds held | `COMPENSATING` age | Retry, then page; TTL as backstop | A delayed release |
| Duplicate event | Double effect | Idempotency hit rate | Key-based dedup returns the original result | No visible change |
| Event lost (no outbox) | Order never confirmed | Reconciliation gap | Outbox relay replays | A charge with no order |
| Stuck saga | Order in limbo | Age-based alert | Resume, compensate, or escalate | Support ticket |
| Broker outage | Choreography stops | Consumer lag | Buffer at the producer; outbox holds events | Delayed confirmation |
| Poison message | Consumer retries forever | DLQ depth | Dead-letter after N attempts, alert | One order delayed |
| Schema change | Silent consumer break | Contract tests | Versioned events, backward compatible | Nothing, if done right |

### Consistency Per Step

| Step | Guarantee | Why |
|---|---|---|
| Reserve | Linearizable per SKU-FC | Oversell is a defect |
| Authorize | Idempotent exactly-once effect | Money must not double |
| Confirm | Atomic on the order row | The commitment |
| Publish | At-least-once via outbox | Loss is worse than duplication |
| Notify | At-least-once, deduplicated | Duplicates tolerable, loss not |

### Spot the Mistake

> A candidate says: "The broker guarantees at-least-once delivery and the consumer acknowledges quickly, so we do not need idempotency keys."

<details>
<summary>Answer</summary>

At-least-once means duplicates are **guaranteed to happen** at some rate. A fast acknowledgement does not help: if the consumer crashes after committing its database transaction but before the acknowledgement reaches the broker, the message is redelivered and the effect is applied twice.

The only defense is to make the effect idempotent on a business key — a unique constraint on `(order_id, event_id)`, or an upsert keyed on the aggregate version. "Ack quickly" reduces the window; it does not close it.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Orchestrate checkout | Full choreography | One stuck-workflow query, ordered compensations | Steps ≤ 3 and no money |
| Choreograph post-order fan-out | Orchestrate notifications | New consumers must not change the workflow | Fewer than three consumers, forever |
| Durable state table | Derive from events | Operational query and optimistic transitions | Already event-sourced with a projection |
| Explicit `UNKNOWN` states | Treat timeout as failure | Ambiguity needs a home | The provider is idempotent and queryable in-band |
| Per-step plus whole-saga deadline | Per-step only | Caps in-flight state and stale holds | Steps are all sub-100 ms |
| Compensation retries to 5 | Give up after 1 | Release must not fail silently | TTL already guarantees release |
| Outbox for every publish | Direct publish | Eliminates the dual-write loss window | The event is advisory only |
| 30-day hot retention | Keep forever | Cost, and settlement needs 30 days | Regulatory retention requires longer |

---

## The 45-Minute Whiteboard Drill

Design checkout for 200 orders/s spanning inventory, payment, and fulfillment.

| Minutes | What to do | What the interviewer watches |
|---|---|---|
| 0–5 | Clarify steps, compensations, SLA | Do you ask what "failed" means per step? |
| 5–10 | Choose the style and justify it | Do you use a rule, not a preference? |
| 10–20 | Draw the state machine with unknown states | Do you handle timeout ambiguity? |
| 20–30 | Specify idempotency per step | Do you know the key for each call? |
| 30–38 | Design the stuck-saga query and recovery | Can an operator find and fix it? |
| 38–43 | Add a step: fraud re-check | Is the change local? |
| 43–45 | State the trade-offs | Can you compress it to a minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Style | "Choreography is decoupled" | Chooses with a reason | Rule: commit vs notify, with the hybrid |
| Failure | Retry everything | Compensations listed | Unknown state, reconciliation, age alerts |
| Idempotency | "Use a UUID" | Keys per step | Keys derived from business identity, replay-safe |
| Operability | Logs | Dashboards | One query and a runbook the on-call can execute |

<details>
<summary>Show the model outline</summary>

1. **Frame:** 5 steps, 200/s peak, 2 s checkout budget, money involved.
2. **Style:** orchestrate reserve → authorize → confirm; choreograph fulfillment, notification, analytics.
3. **States:** CREATED, RESERVED, AUTHORIZING, AUTHORIZE_UNKNOWN, AUTHORIZED, SHIPPING, COMPLETED, COMPENSATING, STUCK.
4. **Timeouts:** 150 ms reserve, 800 ms authorize, 300 ms shipment, 30 s whole saga.
5. **Idempotency:** `(order, sku)` reserve; `order_id` authorize; `(order, seq)` shipment.
6. **Ambiguity:** reconciliation job queries the PSP by key before any compensation.
7. **Recovery:** indexed query on state plus age; resume or compensate; page after 5 minutes.
8. **Outbox:** every publish goes through the outbox; consumers deduplicate.
9. **Change:** fraud re-check is one new state and transition.
10. **Close:** "Orchestrate the commitment, choreograph the notification."

</details>

---

## Interview Simulator

### Q1. Orchestration or choreography for checkout?

<details>
<summary>Model answer</summary>

Orchestration for the commitment: reserve, authorize, confirm. It has ordered compensations, money, and a need for one query to find stuck orders. Choreography for everything after `OrderConfirmed`, because fulfillment, notifications, analytics, and search are independent consumers of a fact and adding one should not change the workflow.

**What earns the point:** the hybrid and the reason for the split.

</details>

### Q2. How do you handle a payment timeout?

<details>
<summary>Model answer</summary>

Treat it as unknown, not failed. Record an `AUTHORIZE_UNKNOWN` state with the idempotency key, then query the provider for the authorization before doing anything else. If it exists, continue; if it does not, compensate. Never retry blindly, because the first call may have succeeded and a second charge is the worst outcome. A reconciliation job runs every 30 seconds and pages on-call after five minutes.

**What earns the point:** the unknown state and the query-before-retry rule.

</details>

### Q3. How do you make every step safe to retry?

<details>
<summary>Model answer</summary>

Derive an idempotency key from business identity — `(order_id, sku)` for reserve, `order_id` for authorize, `(order_id, shipment_seq)` for shipment — and have each participant return the original result on a repeat. Combine that with an outbox so events are not lost, and consumer-side deduplication so at-least-once delivery does not double-apply.

**What earns the point:** business-derived keys, not random UUIDs generated per attempt.

</details>

### Q4. A saga is stuck in `COMPENSATING`. What do you do?

<details>
<summary>Model answer</summary>

First, determine which compensation failed and whether it is safe to retry. Release is idempotent and retries indefinitely with backoff; void is time-bounded and may need a provider query; refund is async and needs a ledger check. If the compensation cannot complete, escalate to a human with the exact order, step, and attempt count, and let the TTL or the provider's expiry act as the backstop. Alert on age, not on error count, because a single stuck saga is invisible in aggregate metrics.

**What earns the point:** per-compensation semantics and age-based alerting.

</details>

### Q5. How do you add a step to a running workflow?

<details>
<summary>Model answer</summary>

In orchestration, add a state and a transition, version the state machine, and let in-flight sagas finish on the old version or migrate them explicitly. In choreography, add the event and the consumer, then change the subscriptions of the downstream services, coordinating releases and versioning the schema. The orchestrated change is local; the choreographed change is cross-team. That difference is the main reason to orchestrate long commitments.

**What earns the point:** in-flight versioning, not just "deploy it".

</details>

### Q6. Why not just use two-phase commit?

<details>
<summary>Model answer</summary>

Because the payment provider is external and cannot enlist, and 2PC holds locks until the coordinator commits, so one slow participant blocks every checkout. The saga trades atomicity for availability and makes intermediate states explicit, which is better for support. The customer still sees one outcome; the system keeps the states it needs to recover.

**What earns the point:** the external participant and the lock-holding failure.

</details>

---

## Flashcards

<details>
<summary>What decides orchestration versus choreography?</summary>

Step count, compensation complexity, and the need for operational visibility. Orchestrate commitments longer than about four steps or with money; choreograph broadcast facts with many independent consumers.
</details>

<details>
<summary>Why is choreography often slower?</summary>

Each hop waits for a broker write, a consumer poll, and a handler run, typically 5–20 ms, versus 1–3 ms for a direct call. Asynchronous does not mean faster.
</details>

<details>
<summary>What is the most dangerous saga state?</summary>

Unknown. A failed step has a compensation; an unknown step may have succeeded, so the system must reconcile before acting.
</details>

<details>
<summary>Why is the saga log not the business record?</summary>

It records orchestration progress, retries, and compensations, and it is pruned. The order table is the state that customers and finance rely on.
</details>

<details>
<summary>What is a compensation?</summary>

A new business action that offsets a completed step — release a reservation, void an authorization, refund a capture. It is not a rollback and it can fail.
</details>

<details>
<summary>Why do compensations run in reverse order?</summary>

Because later steps depend on earlier ones. Releasing inventory before voiding payment can leave a paid order with no stock, and the reverse order keeps the system in a state each step can reason about.
</details>

<details>
<summary>What is the idempotency key for inventory reservation?</summary>

`(order_id, sku)`. A retry returns the existing reservation instead of holding more stock.
</details>

<details>
<summary>Why is an event schema a stronger coupling than a command?</summary>

A command has a known callee. An event may have consumers the publisher does not know about, so a shape change can break them silently.
</details>

<details>
<summary>What does the outbox solve?</summary>

The dual-write gap between the database commit and the event publish. The event is written in the same transaction and relayed afterward, so it cannot be lost.
</details>

<details>
<summary>What is semantic lock?</summary>

A state that prevents other operations from acting on an entity mid-saga, such as an order in `PENDING` that cannot be edited or cancelled. It is logical, not a database lock.
</details>

<details>
<summary>How do you find stuck sagas?</summary>

An indexed query on state plus age, with alerts on the oldest entries. In choreography you must build a projection over all events to get the same answer.
</details>

<details>
<summary>What is the rule of thumb?</summary>

Orchestrate the commitment, choreograph the notification.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Commitment | Orchestrate | **5 steps, 200/s** |
| Fan-out | Choreograph | **4+ independent consumers** |
| State | Durable, indexed | **1 query for stuck** |
| Timeouts | Per step + whole saga | **800 ms auth, 30 s saga** |
| Unknown | Explicit state + reconcile | **~1 per 50 s at 200/s** |
| Idempotency | Business-derived keys | **`(order, sku)`, `order_id`** |
| Publish | Transactional outbox | **0 lost events** |
| Compensation | Reverse order, retry, TTL backstop | **void 300–800 ms, refund 3–5 d** |
| Log | 9.6 GB/day, 30-day hot | **288 GB active** |
| Change | Orchestration is local | **1 file vs 3 teams** |

**The one sentence:** *Orchestrate the commitment, choreograph the notification.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Saga** | A long-running workflow of local transactions with compensating actions |
| **Orchestration** | A central component owns the sequence and state |
| **Choreography** | Services react to events; the workflow is emergent |
| **Compensation** | A business action that offsets a completed step |
| **Semantic lock** | A logical state that blocks conflicting operations during a saga |
| **Idempotency key** | A business-derived identifier that makes a retry a no-op |
| **Outbox** | A table written in the same transaction as state, relayed to the broker |
| **Reconciliation** | Comparing an external system's record with yours to resolve ambiguity |
| **Stuck saga** | A workflow that has not progressed and needs intervention |
| **At-least-once** | Delivery guarantee that permits duplicates, requiring idempotent consumers |

---

## Teach-Back Challenge

<details>
<summary>1. Why does choreography make stuck workflows hard to find?</summary>

Because the workflow state is implied by which events each participant has processed, and no component holds the whole picture. Finding a stuck order means correlating five logs or building a projection over every event, and the correlation identifier may not propagate through external providers.

</details>

<details>
<summary>2. Why must a timeout be modeled as unknown?</summary>

Because it does not tell you whether the remote action succeeded. Treating it as failure risks undoing a real effect; treating it as success risks proceeding without one. A distinct state plus a reconciliation query is the only safe path.

</details>

<details>
<summary>3. Why is adding a step cheaper in orchestration?</summary>

The sequence lives in one state machine, so inserting a step is one code change and one deploy. In choreography the sequence lives in the subscriptions of several services, so inserting a step changes multiple consumers and may require an event schema version.

</details>

<details>
<summary>4. Why are compensations asymmetric?</summary>

Because the business actions are asymmetric. Releasing a reservation is milliseconds; voiding an authorization is hundreds of milliseconds; refunding a capture takes days and is visible on a statement. The sequence should do the reversible things first.

</details>

<details>
<summary>5. Why is the hybrid the common answer?</summary>

Because commitments and notifications have different shapes. A commitment needs ordered steps, compensations, and one place to inspect. A notification is a fact with an open-ended audience. Using one style for both forces a bad trade in one direction or the other.

</details>

---

## One-Minute Recall

<details>
<summary>Reveal the numbers</summary>

1. **5 steps**, **6M sagas/day**, **200/s peak**.
2. **800 ms** authorization timeout, **30 s** whole-saga deadline.
3. **~1 unknown authorization every 50 seconds** at a 0.01% timeout rate, about **1,700 a day**.
4. **9.6 GB/day** saga log, **288 GB** for 30 days.
5. **1–3 ms** per orchestrated hop, **5–20 ms** per choreographed hop.
6. **Void 300–800 ms**, **refund 3–5 days**.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can compare the two styles
- [ ] 3 — I can draw the state machine
- [ ] 4 — I can defend the hybrid and the unknown state
- [ ] 5 — I can design the stuck-saga query and recovery

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the drill without notes.

---

## Related

- [Distributed transactions](../distributed-systems/distributed-transactions.md) — 2PC, 3PC, sagas, outbox
- [Idempotency and exactly-once](../distributed-systems/idempotency-and-exactly-once.md) — the retry safety this depends on
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — duplicate charge, poison message, retry storm
- [Service decomposition](service-decomposition.md) — why the boundary exists at all
- [Architecture review playbook](../architecture-review-playbook.md) — how to review the workflow
- [Amazon e-commerce case study](../ddd/09-case-study-amazon-ecommerce.md) — a checkout saga with an explicit commit point
- [Notification platform](../../HLD/designs/notification-platform.md) — a fan-out that is pure choreography
- [Promotions management](../../HLD/designs/promo-management.md) — reserve, commit, release as a money protocol

---

*Calibrated to: Principal Engineer interviews and on-call — a five-step checkout at 200/s, one unknown authorization every fifty seconds, and a recovery job that can answer "what is stuck?" in one query.*

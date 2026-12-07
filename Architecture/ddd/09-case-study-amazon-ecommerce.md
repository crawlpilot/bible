# DDD Case Study: Amazon E-Commerce Platform

> **2B products. Seven meanings of the word "product". One order that must survive all of them.**
>
> The hard part is not the catalog or the cart. It is drawing boundaries where the language changes, then keeping a checkout consistent across five of them without a distributed transaction.

**Scale:** 300M customers · 2B SKUs · 4B product views/day · 40M orders/day<br>
**Target:** Principal / Staff Engineer — Amazon, Walmart, Shopify, Stripe<br>
**Framework:** Domain-Driven Design · **Scope:** discover, decide, commit, fulfil, return<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Strategic design](02-strategic-design.md) · [Context map patterns](03-context-map-patterns.md) · [Tactical design](04-tactical-design.md) · [Saga](../../LLD/design-patterns/modern/26-saga.md)

> **Color key:** 🟦 client / edge · 🟩 write / domain service · 🟧 storage · 🟪 read model · 🟥 failure · ⬜ external

> [!NOTE]
> This is a **reconstruction for interview practice**, not a disclosure of Amazon's internal architecture. The numbers are stated assumptions, chosen to make the boundary decisions concrete. Amazon's published engineering writing — the 2002 "make it a service" mandate and the 2023 Prime Video cost paper — informs two of the trade-offs below.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain why "product" is seven models |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-domain-and-the-boundaries) + [Level 2](#level-2--the-context-map-and-the-model) | Draw the context map and the aggregates |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend the boundaries and the checkout saga |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — the domain
- [ ] Level 2 — the model
- [ ] Level 3 — the deep dives
- [ ] Choose the aggregate boundary
- [ ] Debug the design
- [ ] Interview simulator
- [ ] Flashcards
- [ ] Teach-back challenge

> [!TIP]
> This page is built around **one question**: where does the word "product" stop meaning the same thing? Every `Choose`, `Predict`, and `Interrupt` block has a hidden answer. Commit before you open it.

---

## The 30-Second Version

**Problem.** E-commerce looks like CRUD: products, carts, orders. At Amazon scale it is a language problem. "Product" in the catalog is a page of content; in pricing it is a set of offers; in inventory it is a SKU at a fulfillment center; in an order it is an immutable snapshot of what was bought. One model cannot serve all four without one team's invariants breaking another's.

**Solution.** Split into bounded contexts along those language seams: Catalog, Pricing and Offer Selection, Inventory, Ordering, Fulfillment, Search, Payments, and Returns. Each owns its state and publishes domain events. Checkout is a saga across five of them: reserve stock, authorize payment, confirm the order, then capture at shipment.

**Hardest part.** The committed order must never change, while everything it references does. The receipt is a snapshot; the catalog is live; the price is re-quoted at checkout; the stock is reserved, not decremented.

**One sentence.** *Model the language, not the tables; snapshot the commitment, reserve the stock, and let events carry the truth.*

> [!IMPORTANT]
> Do not split services because of QPS. 463 orders per second fits in one database. Split where the **meaning** changes and the invariants conflict — that is the DDD argument, and it is the one an interviewer is testing.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Catalog | **2B SKUs, 1M sellers** | One model cannot serve seven meanings of "product" |
| Product views | **4B/day, 150K/s peak** | Reads dominate; search and detail are read models |
| Orders | **40M/day, ~1.5K/s peak** | Writes are cheap; the saga is the hard part |
| Inventory | **2B SKU-FC rows, 500M updates/day** | Contention and partition design |
| Checkout | **5 contexts, p99 < 2 s** | Distributed consistency without 2PC |

---

## The Big Picture

```mermaid
flowchart LR
    S[Storefront] -->|browse| CAT[Catalog]
    S -->|query| SRCH[Search index]
    CAT -->|ProductPublished| SRCH
    CAT -->|offer set| PR[Pricing]
    PR -->|price quote| ORD[Ordering]
    ORD -->|reserve| INV[Inventory]
    ORD -->|OrderPlaced| FUL[Fulfillment]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class S client
    class CAT,PR,ORD,INV,FUL write
    class SRCH read
```

**Each box owns a different meaning of "product".** The storefront is the only thing a customer sees. Everything below it is a bounded context with its own model, its own storage, and a published contract. The arrows are events and explicit APIs, never shared tables.

### The Context Map in One Sentence

Catalog publishes what exists; Pricing publishes what it costs; Inventory publishes what can be promised; Ordering records what the customer committed to; Fulfillment turns that commitment into parcels.

### Follow One Order

| Time | What happens | Context |
|---|---|---|
| **T+0 ms** | Customer taps **Place order** with a cart version and idempotency key | Storefront |
| **T+80 ms** | Cart re-validated; prices re-quoted; tax estimated | Ordering |
| **T+100 ms** | Order created in `PENDING` with line snapshots | Ordering |
| **T+250 ms** | Stock reserved per SKU at a chosen FC, TTL 15 min | Inventory |
| **T+1.05 s** | Payment authorized; funds held, not captured | Payments |
| **T+1.1 s** | Order moves to `CONFIRMED`; `OrderPlaced` published | Ordering |
| **T+1.1 s** | Fulfillment plans one or more shipments | Fulfillment |
| **T+2 days** | Shipment dispatched; payment captured | Fulfillment → Payments |

> [!TIP]
> Read the timestamps as a boundary map. Nothing crosses a context with a lock; everything crosses with a message or an idempotent call. That is why the order can be confirmed in 1.1 seconds while fulfillment takes two days.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Where does "product" end?** | One `Product` service with price and stock columns | Seven models keyed by one ID, synchronized by events; each context owns its invariants |
| 2 | **Checkout spans five contexts** | A distributed transaction or a shared database | A saga with explicit states, idempotent steps, and compensations |
| 3 | **The receipt outlives the listing** | Join the live catalog to render order history | Snapshot title, price, tax, and image into the order line at purchase |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can name a boundary and defend it with a business rule. "Microservices for scalability" is a weak answer here, because the write volume does not require it.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is "product" the central modeling problem?</summary>

Because the word carries different invariants in each context. Catalog cares about content completeness and variation families. Pricing cares about one active offer per seller per SKU per window. Inventory cares about units that cannot go negative. Ordering cares about an immutable record of what was bought. A single model forces these rules into one schema, where each team's migration can break another team's invariant.

</details>

<details>
<summary>Why can the write volume not justify the split?</summary>

40M orders/day is about 463 per second, and a well-tuned relational database handles that. The split is justified by ownership and language, not throughput. Saying "we need microservices for scale" invites the follow-up "show me the number", and the number does not support it.

</details>

<details>
<summary>What is the one sentence that captures the design?</summary>

*Model the language, not the tables; snapshot the commitment, reserve the stock, and let events carry the truth.*

</details>

---

## Level 1 — The Domain and the Boundaries

> 🧮 **Goal:** Separate the three customer journeys, do the arithmetic, and prove that the boundary decision is about meaning rather than load.

### 1.1 Requirements: Separate Discovery, Commitment, and Fulfillment

**Functional**

| # | Requirement |
|---|---|
| F1 | Browse and search a catalog of 2B SKUs across 1M sellers |
| F2 | Show price, availability, delivery promise, and offers per item |
| F3 | Cart across devices with price re-validation at checkout |
| F4 | Place an order spanning multiple sellers and fulfillment centers |
| F5 | Authorize payment at checkout, capture at shipment |
| F6 | Split an order into multiple shipments with independent tracking |
| F7 | Cancel, return, and refund with correct restocking and accounting |
| F8 | Seller onboarding, listing, and buy-box competition |
| F9 | Order history that renders exactly what was purchased |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Product detail latency | p99 < 300 ms cached, < 800 ms uncached |
| NF2 | Search latency | p99 < 500 ms |
| NF3 | Add to cart | p99 < 200 ms |
| NF4 | Place order | p99 < 2 s, including payment authorization |
| NF5 | Payment authorization | p99 < 800 ms |
| NF6 | Availability | 99.99% browse, 99.95% checkout |
| NF7 | Catalog freshness | New or edited listing searchable within 60 s |
| NF8 | Price freshness | Price changes visible within 5 s on the detail page |
| NF9 | Order durability | No confirmed order may be lost |

**Out of scope:** advertising auction mechanics, Prime Video, AWS, and the physical robotics inside a fulfillment center. Each is its own domain.

> [!NOTE]
> **Interview lens:** Separate **discovery** (search, detail, recommendations), **commitment** (cart, checkout, payment), and **fulfillment** (shipment, delivery, returns). They have different SLAs, different consistency needs, and different failure costs. A design that treats them as one pipeline will be both slow and inconsistent.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| Product views | Stated | **4B/day → 46K/s avg** |
| Peak views | 3.2× average | **150K/s** |
| Search queries | Stated | **1.5B/day → 17K/s avg** |
| Peak search | 3.5× average | **60K/s** |
| Orders | Stated | **40M/day → 463/s avg** |
| Peak orders | 3.2× average | **1.5K/s** |
| Inventory updates | Stated | **500M/day → 5.8K/s avg** |
| Payment authorizations | One per order | **40M/day, p99 < 800 ms** |

**Storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Catalog documents | 2B × 20 KB | **40 TB** |
| Search index | 2B × 2 KB, RF=3 | **~12 TB** |
| Order records | 40M × 5 KB | **200 GB/day** |
| Ten-year order archive | 200 GB × 3,650 | **~730 TB** |
| Inventory rows | 2B × 200 B | **400 GB** |
| Catalog event stream | 500M × 1 KB, 10:1 compressed | **~50 GB/day** |

**Checkout latency budget**

| Stage | Budget |
|---|---:|
| Validate cart and re-quote price | 80 ms |
| Reserve inventory | 150 ms |
| Authorize payment | 800 ms |
| Confirm order write | 50 ms |
| Response and headers | 20 ms |
| **Total p99** | **~1.1 s of a 2 s budget** |

<details>
<summary>Show the derivations and the read-to-write ratio</summary>

**Why the read path dominates**

```text
Product views:  4,000,000,000 / 86,400 s = 46,296/s average
Orders:            40,000,000 / 86,400 s =    463/s average
Ratio:                                     100:1
```

The system is read-dominated by two orders of magnitude. That is why search and the detail page are separate read models, and why catalog writes can afford to be asynchronous.

**Why the catalog event stream is only ~50 GB/day**

```text
500M events/day × 1 KB = 500 GB/day uncompressed
Compressed at 10:1     =  50 GB/day
```

Events are small because they carry identifiers and changed fields, not documents. Consumers fetch the document if they need it, or receive a compact projection.

**Why the checkout budget has 900 ms of headroom**

```text
Happy path: 80 + 150 + 800 + 50 + 20 = 1,100 ms
Budget:                                  2,000 ms
Headroom:                                  900 ms
```

The headroom pays for one inventory retry under contention and one payment retry on a timeout. It is not there to absorb a slow provider; a payment call that exceeds 800 ms p99 is an incident, not a normal variance.

**Why 2B inventory rows is 400 GB**

```text
2B rows × (sku 16 B + fc 8 B + counters 24 B + version 8 B + overhead) ≈ 200 B
2B × 200 B = 400 GB
```

That fits in memory across a sharded cluster, which is what makes millisecond availability checks possible.

</details>

> [!TIP]
> **Anchor:** 4B product views against 40M orders is a **100:1 read-to-write ratio**. The catalog is a publishing system; the order path is a commitment system. They deserve different architectures and different consistency models.

### 1.3 The Key Choice: Language Boundaries, Not Table Boundaries

**Subdomain classification**

| Subdomain | Type | Why |
|---|---|---|
| Catalog and listing | **Core** | Selection and content quality are the product |
| Search and ranking | **Core** | Discovery is the profit lever |
| Pricing and offer selection | **Core** | Margin and conversion, changes by the second |
| Checkout and ordering | **Core** | The commitment; hardest consistency |
| Inventory and availability | **Core** | A promise that is not kept is a refund and a lost customer |
| Fulfillment and logistics | **Core** | Speed is the moat |
| Payments | Supporting | Complex, regulated, but standard; integrate with PSPs |
| Tax | Supporting | Jurisdictional rules; a rules engine, not a domain model |
| Reviews and ratings | Supporting | Differentiation, but not on the transaction path |
| Identity and accounts | Generic | Use a standard identity provider |
| Notifications | Generic | Buy it |
| Media and CDN | Generic | Buy it |

**The boundary test.** Two concepts belong in different contexts when any of these is true:

1. The same word has different invariants.
2. The rule changes at a different rate.
3. One team can deploy without coordinating with the other.
4. A failure in one should not stop the other.

Catalog, Pricing, and Inventory pass all four. That is why they are separate even though they all "know about products".

| Decision | Rejected alternative | Why |
|---|---|---|
| Split Catalog, Pricing, Inventory | One Product service | Conflicting invariants and a shared migration surface |
| Order line snapshot | Live join to catalog | Receipts must not change when a seller edits a listing |
| Reservation, not decrement | `qty = qty - 1` at add-to-cart | Carts are not commitments; abandoned carts would hold stock |
| Search as a read model | Query the catalog database | 60K/s query load with ranking is not an OLTP workload |
| Events between contexts | Shared database | A shared schema is a distributed monolith with none of the isolation |

### The Ubiquitous Language Test

This table is the design. If two rows were merged, the system would be simpler and wrong.

| Word | Catalog | Pricing | Inventory | Ordering | Fulfillment |
|---|---|---|---|---|---|
| **Product** | ASIN and variation family | a set of seller offers | a SKU at a fulfillment center | a line-item snapshot | a pickable unit |
| **Available** | listed and visible | purchasable at a price | units not reserved or damaged | a delivery promise | physically on the shelf |
| **Price** | list price for display | effective offer price | — | quoted price at purchase | — |
| **Order** | — | — | a set of reservations | the customer's commitment | a shipment plan |
| **Cancelled** | delisted | offer withdrawn | reservation released | order voided | shipment aborted |

> [!IMPORTANT]
> The ubiquitous language is not a glossary for documentation. It is the boundary detector. When a term needs a qualifier to be unambiguous — "order price" versus "catalog price" — you have found a context boundary.

### Predict Before You Scroll

> **Predict:** A team proposes one `Product` table with `price`, `stock`, and `title` columns, read by every service. It removes duplication and simplifies joins. What breaks first?

<details>
<summary>Reveal</summary>

Ownership. Four teams now migrate one schema on different schedules, and one team's index or column change blocks the others. Then the invariants collide: Pricing wants one active offer per seller per SKU per window, Inventory wants `available >= 0` enforced per fulfillment center, and Ordering wants immutable historical prices — all in the same rows. The first visible failure is usually a price change that mutates an old order's total, followed by an oversell that no single service can attribute.

Duplication is the cost of independence here, and it is cheaper than a shared schema.

</details>

### Checkpoint 2 — The Domain

<details>
<summary>Why is Pricing a separate context from Catalog?</summary>

Because price changes at a different rate and under different rules. A listing might be edited weekly; a price can change hourly through repricing, promotions, and buy-box competition. Pricing also has its own invariant — one active offer per seller per SKU per window — that has nothing to do with content quality. Separating them lets repricing deploy twenty times a day without touching catalog migrations.

</details>

<details>
<summary>Why is the cart not an order?</summary>

A cart is an intention with no commitment: it does not reserve stock, lock a price, or authorize payment. Treating it as an order is what produces abandoned-cart inventory holds and stale-price disputes. The cart stores a reference and a quoted price with an expiry; the order stores a snapshot.

</details>

<details>
<summary>What makes a subdomain "core"?</summary>

It is where the company's differentiation lives and where investment in a custom model pays back. Search ranking, pricing, and fulfillment speed are core for Amazon. Payments and tax are essential but standard; buying or integrating them is rational. The classification drives where you spend modeling effort, not where you spend servers.

</details>

---

## Level 2 — The Context Map and the Model

> 🏗️ **Goal:** Draw the relationships with their DDD pattern names, then design the aggregates that enforce each context's invariants.

### 2.1 The Context Map

| Upstream | Downstream | Pattern | Contract |
|---|---|---|---|
| Catalog | Search | **OHS + Published Language** | `ProductPublished`, `ProductUpdated`, versioned schema |
| Catalog | Pricing | **Customer/Supplier** | offer set by ASIN; Pricing may reject incomplete listings |
| Pricing | Ordering | **Customer/Supplier** | price quote with a TTL and a quote ID |
| Inventory | Ordering | **Open Host Service** | reservation API, idempotent on `order_id + sku` |
| Ordering | Fulfillment | **Published Language** | `OrderPlaced`, `OrderCancelled` events |
| Payments | Ordering | **Customer/Supplier + ACL to PSPs** | authorize, capture, void; PSP errors translated |
| Legacy ERP / WMS | Fulfillment | **Anti-Corruption Layer** | adapters translate legacy records into shipments |
| Reviews | Catalog | **Separate Ways** | product ID is a weak reference, no shared model |
| Recommendations | Catalog | **Conformist** | consumes the published language as-is |

```mermaid
flowchart TD
    subgraph Core
        CAT[Catalog<br/>listing content]
        PR[Pricing<br/>offers, buy box]
        INV[Inventory<br/>SKU × FC]
        ORD[Ordering<br/>commitment]
        FUL[Fulfillment<br/>shipments]
    end

    subgraph Read
        SRCH[Search<br/>index]
        DETAIL[Detail cache<br/>price + promise]
    end

    subgraph Support
        PAY[Payments]
        TAX[Tax]
        RET[Returns]
        REV[Reviews]
    end

    subgraph External
        PSP[PSP / card networks]
        ERP[Legacy ERP / WMS]
        CARRIER[Carriers]
    end

    CAT -->|ProductPublished| SRCH
    CAT -->|ProductPublished| DETAIL
    CAT -->|offer set| PR
    PR -->|quote| ORD
    INV -->|availability, reserve| ORD
    ORD -->|authorize, capture| PAY
    PAY -->|ACL| PSP
    ORD -->|OrderPlaced| FUL
    ERP -->|ACL| FUL
    FUL -->|ShipmentDispatched| CARRIER
    TAX -->|tax quote| ORD
    ORD -->|OrderDelivered| RET
    REV -->|rating summary| DETAIL

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef external fill:#ECEFF1,stroke:#546E7A,color:#263238

    class CAT,PR,INV,ORD,FUL,PAY,TAX,RET,REV write
    class SRCH,DETAIL read
    class PSP,ERP,CARRIER external
```

**Every arrow is a published contract, not a call into someone's database.** The ACL around the legacy ERP and the PSPs is the only place where foreign models are allowed to exist.

**Reading the map.** Catalog is upstream of almost everything, which is why its event schema is the most important API in the company. Ordering is downstream of Pricing, Inventory, Payments, and Tax, which is why checkout is a saga. Fulfillment is downstream of Ordering but upstream of carriers, and it is where legacy systems still live.

### 2.2 The Tactical Model: Aggregates and Invariants

| Context | Aggregate root | Invariants it protects | Transaction scope |
|---|---|---|---|
| Catalog | `Product` | one parent per variation set; required attributes before publish | per product |
| Pricing | `Offer` | one active price per seller per SKU per window | per offer |
| Inventory | `StockItem` | `available = on_hand − reserved − safety ≥ 0` | per SKU-FC |
| Ordering | `Order` | `total = Σ lines + tax + shipping`; at most one active authorization | per order |
| Payments | `PaymentIntent` | one capture per authorization; `captured ≤ authorized` | per intent |
| Fulfillment | `Shipment` | shipped items ≤ reserved items; one carrier per parcel | per shipment |
| Returns | `Return` | refunded ≤ captured; restock only after inspection | per return |

**The Order aggregate, in detail:**

```text
Order (root)
  orderId            UUID
  customerId         CustomerId        (reference, not a join)
  status             PENDING | RESERVED | AUTHORIZED | CONFIRMED
                     | SHIPPED | DELIVERED | CANCELLED | RETURNED
  currency           Currency
  lines[]            OrderLine
  shippingAddress    Address            (immutable value object)
  paymentRef         { idempotencyKey, authorizationId }
  version            int                (optimistic concurrency)

OrderLine (entity inside the aggregate)
  productId          ASIN               (reference for reorder)
  sellerId           SellerId
  titleSnapshot      string
  imageSnapshot      string
  unitPrice          Money              (amountMinor + currency)
  quantity           int
  taxCode            string
  taxAmount          Money

Invariants
  1. total = Σ(unitPrice × quantity) + tax + shipping
  2. at most one active authorization per order
  3. status changes only along the state machine
  4. lines are append-only after CONFIRMED
```

**Why `Money` is a value object, not a number.** Amounts are `(minor units, currency)`. Floating point cannot represent 0.10, and rounding rules differ per currency and per tax jurisdiction. The value object makes the rounding rule explicit and testable.

<details>
<summary>Show the value objects and the state machine</summary>

**Value objects**

| Object | Fields | Rule |
|---|---|---|
| `Money` | `amountMinor`, `currency` | Arithmetic only within the same currency; rounding is bankers' rounding at the line level |
| `Address` | lines, city, region, postal, country | Immutable; a change creates a new value |
| `Quantity` | `value` | Positive integer; zero is not a valid line |
| `Sku` | `value` | Opaque; never parsed outside Inventory |
| `ReservationId` | `value` | Idempotency handle for release and commit |

**Order state machine**

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Reserved: stock reserved
    Pending --> Cancelled: validation failed
    Reserved --> Authorized: payment authorized
    Reserved --> Cancelled: payment declined
    Authorized --> Confirmed: order confirmed
    Confirmed --> Shipped: parcel dispatched
    Confirmed --> Cancelled: cancelled before dispatch
    Shipped --> Delivered: carrier proof
    Delivered --> Returned: return accepted
    Authorized --> Cancelled: authorization expired
    Cancelled --> [*]
    Returned --> [*]
```

Every transition is idempotent on `(orderId, targetState, eventId)`. A duplicate `PaymentAuthorized` cannot move a `CONFIRMED` order backwards.

</details>

> [!WARNING]
> A god aggregate is the most common DDD failure in this domain. Putting shipments, payments, and inventory reservations inside the `Order` aggregate makes every parcel scan a write to the order row and every order edit a contention point with fulfillment.

### 2.3 Domain Events and APIs

**The events that matter:**

| Event | Published by | Consumed by | Payload |
|---|---|---|---|
| `ProductPublished` | Catalog | Search, Pricing, Recommendations | asin, version, attributes hash |
| `OfferChanged` | Pricing | Ordering, Search | asin, sellerId, price, window |
| `StockLevelChanged` | Inventory | Search, Detail cache | sku, fc, available |
| `OrderPlaced` | Ordering | Fulfillment, Notifications | orderId, lines, address, promise |
| `PaymentAuthorized` | Payments | Ordering | orderId, authId, amount |
| `OrderConfirmed` | Ordering | Notifications, Analytics | orderId, total |
| `ShipmentDispatched` | Fulfillment | Ordering, Notifications | orderId, shipmentId, carrier, tracking |
| `ReturnAccepted` | Returns | Payments, Inventory | orderId, lines, refundAmount |

**Checkout API:**

```http
POST /v1/orders
Idempotency-Key: <cartId>:<cartVersion>

{
  "cart_id": "crt_01J8...",
  "cart_version": 7,
  "shipping_address_id": "adr_123",
  "payment_method_id": "pm_456",
  "expected_total": { "amount_minor": 12999, "currency": "USD" }
}
```

```json
201 Created
{
  "order_id": "ord_01J8...",
  "status": "CONFIRMED",
  "total": { "amount_minor": 12999, "currency": "USD" },
  "promise": { "delivery_by": "2026-12-10", "splits": 2 }
}
```

`expected_total` is not decoration. If the re-quoted total differs, checkout fails with `409 PRICE_CHANGED` and returns the new quote. Silently charging a different amount is the worst possible outcome.

**Inventory API:**

```http
POST /internal/inventory/reservations
{
  "order_id": "ord_01J8...",
  "items": [{ "sku": "SKU-1", "quantity": 2 }],
  "ttl_seconds": 900
}
```

```json
200 OK
{
  "reservation_id": "rsv_01J8...",
  "expires_at": "2026-12-07T10:15:00Z",
  "fulfillment_center": "FC-SEA-2"
}
```

<details>
<summary>Show the error contract and the idempotency rules</summary>

| Status | Meaning | Client action |
|---|---|---|
| `409 PRICE_CHANGED` | Re-quoted total differs from `expected_total` | Show the new total, require confirmation |
| `409 CART_VERSION_STALE` | The cart changed during checkout | Reload the cart |
| `422 OUT_OF_STOCK` | Reservation failed for at least one line | Offer substitution or removal |
| `402 PAYMENT_DECLINED` | Authorization refused | Ask for another method; release the reservation |
| `503 INVENTORY_UNAVAILABLE` | Reservation service unavailable | Retry with backoff; do not authorize payment |
| `504 PAYMENT_TIMEOUT` | Unknown authorization state | Query by idempotency key before retrying |

Idempotency rules:

- `POST /v1/orders` is idempotent on `Idempotency-Key`; a replay returns the original order.
- Reservations are idempotent on `(order_id, sku)`; a replay returns the same reservation.
- Authorizations use the PSP's idempotency key, derived from `order_id`.
- Capture is idempotent on `authorization_id`.

</details>

### Choose the Aggregate Boundary

> **Question:** An order can split into three shipments, each with its own carrier and tracking. Where does `Shipment` live?

| Option | Boundary |
|---|---|
| **A** | Inside the `Order` aggregate in Ordering |
| **B** | A separate aggregate in the Ordering context |
| **C** | A separate aggregate in the Fulfillment context |
| **D** | No aggregate; a `shipments` table joined to `orders` |

<details>
<summary>Reveal the answer</summary>

**C.** Shipments have a different lifecycle, a different update rate, and a different owner. A parcel scan happens every few minutes and has nothing to do with the order's transactional boundary. Putting shipments in Ordering — even as a separate aggregate — still couples fulfillment deploys to order deploys.

Inside the `Order` aggregate (A) is worse: every scan becomes a write to the order row, and a 50-line order becomes a 50-item contention point. A joined table (D) is a shared-database boundary in disguise.

The order keeps a list of shipment IDs as references, not as state.

</details>

### Checkpoint 3 — The Model

<details>
<summary>Why is the order total an invariant inside the aggregate?</summary>

Because a total that does not equal its lines is a financial and legal defect. Enforcing it in the aggregate means no code path can persist an inconsistent order. If the total were computed in a service layer or a report query, two writers could disagree and the customer would see one number while finance saw another.

</details>

<details>
<summary>Why does the order store `productId` and a snapshot?</summary>

The ID is a reference for reorder and analytics. The snapshot is the truth for display and disputes. A seller can change the title, price, or image, or delist the item entirely; the receipt must still show what was bought at what price. Storing only the ID makes the receipt mutate over time.

</details>

<details>
<summary>Why is `expected_total` part of the checkout request?</summary>

It converts a silent price change into an explicit conflict. The client says "I am authorizing this amount"; if the re-quote differs, the server returns `409` with the new quote instead of charging a different number. This is the cheapest possible defense against the most damaging customer-trust failure in commerce.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-ups. Each subsection is a boundary, consistency, or contention decision.

### 3.1 The Checkout Saga

Checkout is the only place where five contexts must agree, and it is the reason a distributed transaction is tempting.

```mermaid
sequenceDiagram
    autonumber
    participant C as Customer
    participant O as Ordering
    participant I as Inventory
    participant P as Payments
    participant F as Fulfillment

    C->>O: PlaceOrder(cart, idempotency_key, expected_total)
    O->>O: Re-quote, create order PENDING
    O->>I: Reserve(order_id, items, ttl 15m)
    I-->>O: ReservationConfirmed
    O->>P: Authorize(order_id, amount)
    alt authorized
        P-->>O: Authorized(auth_id)
        O->>O: Status CONFIRMED
        O-->>C: OrderConfirmed
        O->>F: OrderPlaced
    else declined or timeout
        P-->>O: Declined / Unknown
        O->>I: Release(reservation_id)
        O->>O: Status CANCELLED
        O-->>C: PaymentFailed
    end
```

**The state machine, not a transaction.** Each step is idempotent, each has a compensating action, and the order is queryable in every intermediate state. The customer sees "Confirming your order" for at most a second, but the state exists.

| Step | Idempotency key | Compensation | On timeout |
|---|---|---|---|
| Reserve | `(order_id, sku)` | Release reservation | Retry once, then fail with `OUT_OF_STOCK` |
| Authorize | `order_id` via PSP | Void authorization | Query by key before retrying |
| Confirm | `(order_id, event_id)` | None needed; it is the commit point | Retry until success; the order is already valid |
| Capture | `authorization_id` | Refund | Retry; capture is idempotent |

**Why reserve before authorize.** The reverse order holds customer funds for an item that may be out of stock, and a void can take days to appear on a statement. Reserve first means money moves only after the promise is possible. The reversal condition: if payment latency dominates and the PSP supports fast, reliable voids, authorizing in parallel can shave 150 ms — at the cost of visible pending charges on failed orders.

> [!IMPORTANT]
> The commit point is the order status write, not the payment call. Once the order is `CONFIRMED`, every later step must be retryable and idempotent; nothing may "roll back" a confirmed order.

**What about a distributed transaction?** Two-phase commit requires every participant to be available and to hold locks until the coordinator commits. A payment provider is an external system that cannot enlist, and an inventory outage would block all checkouts. The saga trades atomicity for availability and makes the intermediate states explicit — which is also better for customer support.

<details>
<summary>Show the failure paths in detail</summary>

**Payment declined after reservation**

The reservation is released with an idempotent `Release`. If the release call fails, the TTL expires it within 15 minutes. The order moves to `CANCELLED` and the customer can retry with another method; the retry creates a new order, not a mutation of the cancelled one.

**Payment timeout, state unknown**

This is the hardest case. The PSP may have authorized the charge. Ordering queries the PSP by idempotency key. If the authorization exists, continue; if not, retry once; if still unknown, mark the order `PAYMENT_UNKNOWN`, release the reservation after the TTL, and reconcile asynchronously. Never retry blindly — that is how customers get charged twice.

**Confirmation write fails after authorization**

The authorization exists and the stock is reserved, but the order row did not flip to `CONFIRMED`. The saga retries the write idempotently. Because the authorization is keyed on `order_id`, a duplicate confirm cannot create a second charge. If the process dies, a recovery job scans `AUTHORIZED` orders older than 60 seconds and completes or compensates them.

**Reservation expires during a slow authorization**

If authorization takes longer than the reservation TTL, the stock can be released underneath a successful payment. Set the TTL above the payment p99 with margin — 15 minutes against an 800 ms p99 is ample — and treat an expired reservation at capture time as an exception that triggers a refund, not a silent oversell.

</details>

### 3.2 Inventory Under Contention

Inventory is where DDD meets physics. A flash sale on one SKU can produce more reservation attempts per second than the entire checkout average.

**The model:**

```text
StockItem (SKU, FC)
  on_hand       int
  reserved      int
  safety_stock  int
  version       int

available = on_hand - reserved - safety_stock
Invariant: available >= 0
```

**Why per `(SKU, FC)` and not per SKU.** Stock is physical. A unit in a Seattle fulfillment center cannot satisfy a promise from Miami without a transfer that takes days. The aggregate boundary follows the physical boundary, which is also the boundary that can be updated independently.

**Global availability is a projection.** The detail page needs "in stock" across all FCs; that is a read model, summed asynchronously and cached for seconds. It is not a transactional invariant. Confusing the projection with the truth is how you get a page that says "in stock" and a checkout that says "out of stock".

**Hot SKU mitigation, in order:**

1. **Optimistic concurrency.** `UPDATE ... WHERE version = ?`; retry with jitter. Cheap and correct for moderate contention.
2. **Partitioned counters.** Split a SKU's stock into 16 buckets per FC; each reservation takes from one bucket. Aggregate availability is the sum. Overshoot is bounded by 15 units, which is acceptable for most goods.
3. **Admission control.** A per-SKU virtual queue or token bucket in front of reservations. This is a product decision — a waiting room — not an infrastructure fix.
4. **Pre-allocation to the edge.** For known launches, allocate stock to regions ahead of time so reservations do not contend on one row.

> [!WARNING]
> `SELECT ... FOR UPDATE` on a hot SKU serializes every checkout behind one row. It is correct and it will time out at exactly the moment the business cares most. Optimistic concurrency plus partitioning is the design; a lock is the fallback for low-volume administrative operations.

### 3.3 Search and the Read Model

Search is a **CQRS projection**, not a query against the catalog database.

```text
Catalog write model (PostgreSQL)
  → transactional outbox
  → Kafka: ProductPublished / ProductUpdated
  → index builder (batched, 1–5 s)
  → OpenSearch index
  → query service (ranking, filters, facets)
```

**What the index is allowed to contain:** title, attributes, category, seller, rating summary, a **display price** with an `as_of` timestamp, and an **availability hint** with an `as_of` timestamp. What it must not be: the authority for the price or stock used at checkout.

**The lag contract:**

| Data | Freshness target | Consequence of lag |
|---|---|---|
| New listing visible | < 60 s | Seller support tickets |
| Title or image edit | < 60 s | Stale content, low harm |
| Price | < 5 s on the detail page | Wrong display price, corrected at checkout |
| Availability | < 10 s | "In stock" on the page, out of stock at checkout |

The detail page fetches a live price quote from Pricing with a 30-second cache and renders availability from Inventory with a 10-second cache. The search results page shows the `as_of` price and never claims it is final.

> [!NOTE]
> **Interview lens:** The strong answer says "the search index is a projection and the checkout is authoritative". The weak answer says "we keep the index in sync", which is a hope, not a contract.

### 3.4 The Order Snapshot and the Immutable Receipt

The order line is a **snapshot** because the catalog is mutable and the receipt is not.

| Field | Source at purchase | Why it cannot be a live join |
|---|---|---|
| Title | Catalog | Sellers rename listings; the receipt must not change |
| Image | Catalog media | Images are replaced; disputes need the original |
| Unit price | Pricing quote | Repricing is continuous; the charged price must be fixed |
| Tax | Tax quote | Rates change by jurisdiction and date |
| Seller | Catalog offer | Ownership can transfer; liability follows the sale |

**The transition:**

```text
Cart line      → { productId, quantity, quotedPrice, quoteExpiry }
Order line     → { productId, titleSnapshot, imageSnapshot, unitPrice,
                   quantity, taxCode, taxAmount, sellerId }
```

The cart's quote expires — typically 15 minutes — and checkout re-quotes. The order's snapshot never expires.

**Support and legal consequences.** A customer service agent must be able to answer "what did I pay and what did I buy" without reconstructing history from event logs. The snapshot makes that a single-row read. It also makes the order archive the system of record for disputes, which is why it is retained for years while the catalog document may be deleted.

### 3.5 The Marketplace and the Buy Box

Three different things are often conflated:

1. **Listing** — what the item is. Owned by Catalog.
2. **Offer** — who sells it, at what price, with what fulfillment method. Owned by Pricing/Offer Selection.
3. **Buy box** — which offer the customer sees as the default. Owned by a domain service inside Offer Selection.

**Buy-box inputs:** price, fulfillment method (marketplace-fulfilled versus seller-fulfilled), delivery speed to this address, seller rating, stock confidence, and return policy. The winner can change when any input changes, which is why it is computed, not stored as a column.

This is a clean DDD lesson: the buy box is a **domain service** because it is a stateless decision over several aggregates. Making it a `is_buy_box` boolean on the offer row turns a policy into a data migration.

> [!CAUTION]
> Putting the buy box in Catalog couples a per-second commercial decision to a per-week content workflow. It also lets a listing edit silently change who wins the sale.

### 3.6 The Legacy Strangler and the ACL

Every large retailer has a warehouse system older than its domain model. The rule is that legacy concepts never cross the boundary.

```text
Legacy WMS record              ACL translation              Fulfillment model
  WHS_COD = 'SEA2'        →    warehouseId                 →  FulfillmentCenter
  ITM_NBR = '0012345'     →    sku                         →  Sku
  ORD_STAT = '9'          →    shipment state              →  Dispatched
```

The ACL is a translating adapter with its own tests. It absorbs field renames, code tables, and encoding quirks. When the legacy system is replaced, only the adapter changes.

**Strangler sequence:**

1. Put the ACL in front of the legacy system; route reads through it.
2. Move one capability at a time — start with shipment tracking, which is read-only.
3. Dual-write with reconciliation for the write path; compare outcomes for a month.
4. Cut over per region; keep the legacy path as a rollback for one release cycle.
5. Delete the adapter when the last region moves.

> [!NOTE]
> **Interview lens:** Naming the ACL and the strangler sequence signals that you have migrated a real system. Claiming a "big-bang rewrite" signals the opposite.

### Interviewer Interrupt

> **Interviewer:** "Why not just use one database with foreign keys? It would be simpler."

<details>
<summary>Model answer</summary>

Simpler to start, and we would keep it if the invariants agreed. They do not. Pricing needs one active offer per seller per SKU per window, Inventory needs `available >= 0` per fulfillment center, and Ordering needs immutable line snapshots. In one schema, every migration is a negotiation and every foreign key is a deploy dependency.

The split is not about QPS, because 463 orders per second is small. It is about who can change the model without asking permission. Foreign keys across bounded contexts turn a schema change into a cross-team release, which is exactly the coupling DDD exists to remove.

</details>

### Decision Fork: Reserve Then Authorize, or the Reverse?

> **Choose:** Checkout can reserve inventory and authorize payment sequentially or in parallel. Which do you pick?

<details>
<summary>Reveal the recommendation</summary>

Sequential: reserve, then authorize. It avoids holding customer funds for stock that may not exist, and it makes the failure path simple — release a reservation instead of voiding an authorization that may take days to disappear from a statement.

Reverse the decision only if payment latency dominates the budget and the PSP offers fast, reliable voids with a clear idempotency contract. Even then, measure the rate of visible pending charges on failed orders before adopting it.

</details>

### Debug the Design

> **Scenario:** A candidate proposes a single `orders` table. Inventory, Payments, and Fulfillment services all update its `status` column. Prices are `FLOAT`. Order history joins the live `products` table for titles. Stock is decremented with `UPDATE stock SET qty = qty - 1`. Checkout runs in one database transaction across three schemas. Find the bugs.

<details>
<summary>Reveal the bugs</summary>

Five problems, in the order an interviewer would probe:

1. **Shared table, shared ownership.** Three services writing one `status` column is a distributed monolith. There is no bounded context, no single writer, and no way to reason about transitions. Each context needs its own aggregate and a published event.
2. **`FLOAT` for money.** Binary floating point cannot represent decimal amounts. Use minor units with a `Money` value object and explicit rounding rules.
3. **Live join for order history.** Titles and prices mutate; the receipt must be a snapshot. A seller rename would rewrite history.
4. **`qty = qty - 1` without a reservation or version.** Concurrent checkouts oversell, and there is no compensation path. Use reservations with an invariant and optimistic concurrency.
5. **A transaction across three schemas.** If it is 2PC, it blocks on the slowest participant and cannot include the PSP. If it is a shared connection, it couples availability. Use a saga with idempotent steps.

</details>

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why is the order status write the commit point rather than the payment call?</summary>

Because the order is the record of the commitment. Once `CONFIRMED` is durable, every downstream step — capture, fulfilment, notification — can be retried idempotently. If payment were the commit point, a payment success followed by a failed order write would leave money taken with no order.

</details>

<details>
<summary>Why is global stock a projection rather than an aggregate?</summary>

Stock is physical and partitioned by fulfillment center, so the only transactional invariant is per `(SKU, FC)`. A global count would be a single hot row that every reservation must update, and it would still be wrong during transfers. The global number is a derived, cached view used for display, not for commitment.

</details>

<details>
<summary>Why can the search index not be the checkout authority?</summary>

Because it is eventually consistent by design: it is a projection built from events with a 1–5 second lag, and it is rebuilt from scratch during reindexing. Using it for price or stock would mean charging a price that no pricing rule currently allows and promising stock that is already reserved.

</details>

<details>
<summary>What does the anti-corruption layer protect?</summary>

The domain model. Legacy field names, status codes, and encoding quirks stay in the adapter. Without an ACL, the warehouse's `ORD_STAT = '9'` leaks into fulfillment logic, and every legacy quirk becomes permanent technical debt in the core domain.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | Catalog event pipeline | 500M events/day, consumer lag | Partition by ASIN, batch, backpressure, replay |
| 2 | Inventory contention | Hot SKU during a launch | Optimistic concurrency, bucket partitioning, admission control |
| 3 | Payment authorization | 800 ms p99, provider outages | Retries with idempotency, provider failover, clear decline messages |
| 4 | Search index freshness | 60K/s queries, 1–5 s lag | Sharded index, incremental updates, cache |
| 5 | Order write throughput | 1.5K/s peak | Partition by customer, async confirmations |
| 6 | Cross-region consistency | Inventory and price | Regional ownership, async replication, read-your-writes for the buyer |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| Catalog events lag | New items missing from search | Consumer lag, index age | Serve stale index; show "new" badge later | A listing appears minutes late |
| Price event lag | Stale price on the results page | Quote mismatch rate | Detail page re-quotes live; checkout rejects a mismatch | A different price at checkout, with an explicit prompt |
| Inventory service down | Cannot reserve | Reservation error rate | Fail checkout with `503`, keep browsing | "We cannot confirm stock right now" |
| Hot SKU contention | Reservation timeouts | Retry rate, p99 per SKU | Bucket partitioning, retry with jitter, queue | A short wait, then success or sold out |
| Payment timeout | Unknown authorization | PSP error rate, unknown-state count | Query by idempotency key; do not retry blindly | "Confirming payment", then a clear outcome |
| Payment authorized, order write fails | Money held without an order | Reconciliation mismatch | Recovery job completes or voids within 60 s | A delay, then confirmation or a released hold |
| Duplicate checkout click | Two orders | Idempotency hit rate | `Idempotency-Key` returns the original order | One order, not two |
| Seller delists mid-checkout | Line cannot be fulfilled | Reservation failure by reason | Offer substitution or line removal before payment | "This item is no longer available" |
| Oversell after a flash sale | Cannot ship | Negative availability alert | Cancel and refund, or backorder with a date | An apology and a refund, or a delayed delivery |
| Shipment split confusion | Partial deliveries | Support contacts | One order, multiple shipments, per-parcel tracking | Two parcels with two tracking numbers |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Place order | Strong within the order; saga across contexts | The commitment must be atomic from the customer's view |
| Inventory reservation | Strong per SKU-FC | Oversell is a business defect |
| Price at checkout | Strong quote with a TTL | The charged amount must match the confirmed quote |
| Search results | Eventual, seconds | Display only; never authoritative |
| Order history | Strong read of the snapshot | Support and legal record |
| Buy box | Eventual, recomputed | Commercial policy, not a transaction |

### Degraded Modes

1. **Browse-only:** checkout disabled, catalog and search still serve. The default during a payment or inventory incident.
2. **Single-region checkout:** route all orders to the home region; accept higher latency for correctness.
3. **Reservation-free mode:** for low-risk categories, authorize first and confirm stock at fulfilment; accept a higher cancellation rate. Never use it for high-demand goods.
4. **Snapshot-only history:** if the catalog is unavailable, order history renders entirely from snapshots.

---

## At 10× Scale

At 10× traffic — 40B product views/day, 400M orders/day, 15B searches/day — the catalog does not grow, but every read path does.

| Bottleneck | Symptom | Fix |
|---|---|---|
| Read fan-out | 1.5M views/s, cache misses stampede | Multi-tier cache, request coalescing, edge rendering |
| Search index | 600K queries/s, reindex windows | Shard by category, incremental indexing, separate ranking service |
| Inventory contention | Reservation p99 spikes on launches | Bucket partitioning, regional stock allocation, queueing |
| Catalog events | 5B events/day, consumer lag | Partition by ASIN, compacted topics, batch projections |
| Checkout saga | Cross-region latency, more partial failures | Regional checkout with async global reconciliation |
| Order archive | 7 PB over ten years | Tiered storage, columnar archive, snapshot-only reads |

> [!IMPORTANT]
> At 10×, the first bottleneck is the **read path**, not checkout. 400M orders/day is still under 5K/s. Principal candidates say that out loud, because it proves they sized the system instead of reciting "microservices scale".

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| One `Product` service for everything | Conflicting invariants and a shared migration surface | Split by language: Catalog, Pricing, Inventory |
| Distributed transaction across checkout | Blocks on the slowest participant; PSP cannot enlist | Saga with idempotent steps and compensations |
| Live catalog join in order history | Receipts mutate when listings change | Snapshot title, price, image, tax into the order line |
| `FLOAT` for money | Decimal amounts are not representable | `Money(amountMinor, currency)` value object |
| Decrement stock at add-to-cart | Abandoned carts hold inventory | Reserve at checkout with a TTL |
| Buy box as a column | A per-second policy becomes a migration | Domain service inside Offer Selection |
| Search index as price authority | Eventual consistency by design | Re-quote at checkout; index is display only |
| Shipments inside the Order aggregate | God aggregate, scan contention | Separate `Shipment` aggregate in Fulfillment |
| One service per bounded context | Operationally expensive with no benefit | Contexts can share a deployable until team scaling demands a split |
| Big-bang legacy rewrite | Years of dual maintenance and no delivery | Strangler with an ACL and per-region cutover |

### Spot the Mistake

> A candidate says: "Checkout spans Inventory, Payments, and Ordering, so we will wrap it in a distributed transaction to guarantee consistency." What is wrong?

<details>
<summary>Answer</summary>

Two fatal problems. First, a payment provider is an external system; it cannot enlist in a two-phase commit, so the transaction can never be truly atomic across the boundary that matters most. Second, 2PC holds locks until the coordinator commits, so one slow or unavailable participant blocks every checkout and the coordinator becomes a single point of failure.

The correct answer is a saga: reserve, authorize, confirm, with explicit intermediate states, idempotent steps, and compensations. It is not "eventually consistent" in the hand-wavy sense — the customer still sees one atomic outcome, and the order is queryable at every step.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Bounded contexts by language | One product domain | Conflicting invariants and team coupling | The company sells one simple product line |
| Order line snapshot | Live catalog join | Receipts must be immutable | Listings are immutable by contract |
| Reserve then authorize | Authorize then reserve | No funds held for unavailable stock | PSP voids are instant and reliable |
| Saga, not 2PC | Distributed transaction | External PSP, availability, explicit states | All participants are internal and low-latency |
| Inventory per SKU-FC | Global stock row | Physical truth and independent updates | Single-warehouse operation |
| Search as CQRS projection | Query catalog DB | 60K/s ranking load, index flexibility | Catalog is small and queries are simple |
| Buy box as a domain service | Stored flag | Policy changes faster than schema | One seller per item |
| Snapshot order archive | Event-sourced reconstruction | Support reads must be one row | Audit requires full event history |
| ACL around legacy WMS | Direct integration | Protects the domain from legacy quirks | Legacy is being switched off this quarter |
| Contexts may share a deployable | One service per context | Operational cost without team benefit | Team count exceeds deployable count |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify the three journeys and the scale | Do you separate discovery, commitment, fulfillment? |
| 5–10 | Do the read/write arithmetic | Can you state the 100:1 ratio and the order rate? |
| 10–20 | Draw the context map with patterns | Do you justify boundaries by language, not QPS? |
| 20–30 | Deep dive: aggregates and invariants | Is the Order aggregate the right size? |
| 30–38 | Deep dive: checkout saga and inventory contention | Do you handle partial failure and hot SKUs? |
| 38–43 | Failure modes and the receipt snapshot | Do you know what the user sees? |
| 43–45 | Summarize the trade-offs | Can you compress it to one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Boundaries | One product service | Catalog, order, inventory | Language-based split with context map patterns |
| Model | Anemic CRUD | Aggregates with invariants | Snapshot, reservations, value objects, state machine |
| Consistency | "Use transactions" | Saga mentioned | Explicit compensations, idempotency, commit point |
| Communication | Jumps to Kafka | Structured | Leads with "product means seven things" |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "This is a language problem, not a CRUD problem. 'Product' means seven things."
2. **Scale:** 2B SKUs, 4B views/day, 40M orders/day, 100:1 read-to-write.
3. **Boundaries:** Catalog, Pricing, Inventory, Ordering, Fulfillment, Search, Payments.
4. **Map:** Catalog is an open host service; Search conforms; Payments has an ACL to PSPs.
5. **Aggregates:** Order with line snapshots; StockItem per SKU-FC; Offer per seller.
6. **Checkout:** reserve → authorize → confirm, saga with compensations.
7. **Hot SKU:** optimistic concurrency, bucket partitioning, admission control.
8. **Read path:** CQRS index, live re-quote on detail, checkout is authoritative.
9. **Receipt:** immutable snapshot, retained for disputes.
10. **Close:** "Model the language, snapshot the commitment, reserve the stock, let events carry the truth."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you decide where the microservice boundaries are?

<details>
<summary>Model answer</summary>

Start from the language, not the org chart or the QPS. Find the words whose meaning changes by team — product, available, price, order — and draw a boundary where the invariants diverge. Then check the boundary against deployment independence: can this team change its schema without coordinating? Catalog, Pricing, and Inventory pass; a single "product service" does not.

**What earns the point:** using language and invariants as the criterion, then proving it with a concrete conflicting rule.

</details>

### Q2. Why is checkout not a distributed transaction?

<details>
<summary>Model answer</summary>

Because the payment provider is external and cannot enlist, and 2PC holds locks until commit, so one slow participant blocks every checkout. Instead, run a saga: reserve inventory, authorize payment, confirm the order, with idempotent steps and compensations. The customer still sees one outcome; the system keeps explicit intermediate states that support can inspect.

**What earns the point:** naming the external participant and the lock-holding failure, not just saying "sagas are better".

</details>

### Q3. A flash sale causes reservation timeouts on one SKU. What do you do?

<details>
<summary>Model answer</summary>

First, stop the single-row contention: optimistic concurrency with retries, then bucket the SKU into sixteen counters per fulfillment center so reservations spread. If demand still exceeds capacity, add admission control — a waiting room — which is a product decision, not an infrastructure one. Measure oversell tolerance and make it explicit: reject, backorder, or compensate.

**What earns the point:** the ordered escalation and the recognition that oversell policy is a business decision.

</details>

### Q4. Why can't order history just join the products table?

<details>
<summary>Model answer</summary>

Because the catalog is mutable and the receipt is not. A seller can rename the item, change the image, or delist it, and the customer's record must still show what they bought at the price they paid. The order line snapshots title, image, unit price, tax, and seller at purchase, keeping `productId` only as a reference for reorder.

**What earns the point:** the immutability argument and the split between reference and snapshot.

</details>

### Q5. How do you keep search fresh without making it the source of truth?

<details>
<summary>Model answer</summary>

Catalog writes go through a transactional outbox to Kafka, and an index builder projects them into the search index with a one-to-five-second lag. The index carries display price and availability with an `as_of` timestamp. The detail page re-quotes price live with a short cache, and checkout is authoritative. Freshness is a published target per field, not a hope.

**What earns the point:** naming the outbox, the lag target, and the authority boundary.

</details>

### Q6. When would you not split a bounded context into its own service?

<details>
<summary>Model answer</summary>

When the team cannot operate it. A bounded context is a modeling boundary; a deployable is an operational one. Early on, several contexts can live in one deployable with separate modules and schemas, as long as the contracts stay explicit. Amazon's own Prime Video paper is the cautionary tale: moving a monitoring service to microservices plus orchestration raised cost until they consolidated. Split when team scaling or independent failure domains justify the operational cost.

**What earns the point:** separating the modeling boundary from the deployment boundary, with a real counterexample.

</details>

---

## Flashcards

<details>
<summary>Why is "product" the central modeling problem?</summary>

It means different things in Catalog (content), Pricing (offers), Inventory (SKU at an FC), Ordering (snapshot), and Fulfillment (pickable unit). One model forces conflicting invariants into one schema.
</details>

<details>
<summary>What is the test for a bounded context boundary?</summary>

Different invariants for the same word, rules that change at different rates, independent deployability, and independent failure. If any is true, consider a boundary.
</details>

<details>
<summary>Why is the write volume not the argument for microservices?</summary>

40M orders/day is about 463/s, which one database handles. The split is justified by ownership and language, not throughput.
</details>

<details>
<summary>What are the three customer journeys in this design?</summary>

Discovery (search, detail, recommendations), commitment (cart, checkout, payment), and fulfillment (shipment, delivery, returns). Each has its own SLA and consistency model.
</details>

<details>
<summary>Why snapshot the order line?</summary>

The catalog mutates: titles, images, prices, and availability change, and sellers delist. The receipt must show what was bought at the price paid, so the line stores copies plus a product ID reference.
</details>

<details>
<summary>Why reserve stock instead of decrementing it?</summary>

A cart is an intention, not a commitment. Decrementing at add-to-cart lets abandoned carts hold inventory. A reservation at checkout with a TTL converts to a decrement on confirmation and releases on expiry.
</details>

<details>
<summary>Why is `Money` a value object?</summary>

Floating point cannot represent decimal amounts exactly, and rounding differs by currency and tax jurisdiction. `Money(amountMinor, currency)` makes the rule explicit and testable.
</details>

<details>
<summary>What is the checkout saga's commit point?</summary>

The durable write that sets the order to `CONFIRMED`. Everything after it must be idempotent and retryable; nothing may roll it back.
</details>

<details>
<summary>Why reserve before authorizing payment?</summary>

To avoid holding customer funds for stock that may not exist. A reservation is easier to release than an authorization is to void, and voids can take days to appear on a statement.
</details>

<details>
<summary>Why is global stock a projection?</summary>

Stock is physical and partitioned by fulfillment center; the only transactional invariant is per `(SKU, FC)`. A global total is a hot row and still wrong during transfers, so it is derived and cached for display.
</details>

<details>
<summary>What is the buy box, and who owns it?</summary>

The default offer shown to a customer, chosen by price, fulfillment method, delivery speed, seller rating, and stock confidence. It belongs to Offer Selection as a domain service, not to Catalog as a column.
</details>

<details>
<summary>What does an anti-corruption layer do?</summary>

Translates a foreign model — legacy WMS, PSP, ERP — into the domain's language, so legacy field names and status codes never leak into the core model.
</details>

<details>
<summary>When is a context not a separate deployable?</summary>

When the team cannot operate it. Contexts are modeling boundaries; several can share a deployable with separate modules and schemas until team scaling or failure isolation justifies the split.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Boundary rule | Split where the meaning changes | **"Product" = 7 models** |
| Read path | Search is a CQRS projection | **100:1 read:write** |
| Order model | Immutable line snapshots | **Receipt never mutates** |
| Stock | Aggregates per SKU-FC | **2B rows, 400 GB** |
| Hot SKU | Optimistic + bucket partitioning | **16 buckets per FC** |
| Checkout | Reserve → authorize → confirm | **5 contexts, p99 < 2 s** |
| Payment | Authorize at checkout, capture at ship | **p99 < 800 ms** |
| Search freshness | Outbox → event → index | **1–5 s lag** |
| Legacy | ACL plus strangler | **Per-region cutover** |
| 10× | Read path first | **Not checkout** |

**The one sentence:** *Model the language, snapshot the commitment, reserve the stock, and let events carry the truth.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Bounded Context** | A boundary within which one model and one ubiquitous language apply |
| **Ubiquitous Language** | The shared vocabulary used by domain experts and code in a context |
| **Aggregate** | A cluster of objects with one root that enforces transactional invariants |
| **Invariant** | A rule that must always hold, such as `available >= 0` |
| **Domain Event** | A record that something meaningful happened, published for other contexts |
| **Context Map** | The diagram of contexts and their integration patterns |
| **Anti-Corruption Layer** | A translating adapter that protects a model from a foreign one |
| **Open Host Service** | A published API that upstream contexts offer to many consumers |
| **Saga** | A long-running workflow with local transactions and compensating actions |
| **CQRS** | Separating the write model from one or more read models |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why does "product" need seven models?</summary>

Because each context enforces a different rule about it. Catalog cares about content and variations, Pricing about one active offer per seller per window, Inventory about units that cannot go negative, Ordering about an immutable purchase record, Fulfillment about a pickable unit, Search about a ranked document, and Reviews about a rating aggregate. Merging them forces conflicting invariants into one schema, where every team's change can break another's.

</details>

<details>
<summary>2. Why is the checkout a saga rather than a transaction?</summary>

The payment provider is external and cannot enlist in 2PC, and a distributed transaction holds locks until commit, so one slow participant blocks all checkouts. The saga reserves, authorizes, and confirms with idempotent steps and compensations, keeping explicit intermediate states that support can inspect.

</details>

<details>
<summary>3. Why is the order line a snapshot?</summary>

The catalog is mutable and the receipt is not. A seller can rename, reprice, or delist an item; the customer's record must still show the original title, image, price, tax, and seller. The product ID is kept as a reference for reorder, not as the source of display data.

</details>

<details>
<summary>4. Why is inventory partitioned by fulfillment center?</summary>

Stock is physical. A unit in one warehouse cannot satisfy a promise from another without a transfer. Per-SKU-FC aggregates allow independent updates and enforce `available >= 0` at the only place it can be enforced, while global availability is a derived, cached projection.

</details>

<details>
<summary>5. Why is the read path the first bottleneck at 10×?</summary>

Because the system is read-dominated 100:1. At 10× traffic, product views reach 1.5M/s while orders remain under 5K/s. Search, detail rendering, and cache fan-out break long before checkout does.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **2B SKUs**, **1M sellers**, **300M customers**.
2. **4B product views/day**, **150K/s peak**.
3. **40M orders/day**, **~1.5K/s peak**.
4. **100:1** read-to-write ratio.
5. **5 contexts** in checkout, **p99 < 2 s**.
6. **2B inventory rows**, **500M updates/day**.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the flow
- [ ] 3 — I can draw the context map
- [ ] 4 — I can defend the boundaries
- [ ] 5 — I can handle the follow-ups

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the 45-minute drill without notes.

---

## Related

- [Strategic design](02-strategic-design.md) — bounded contexts and subdomains
- [Context map patterns](03-context-map-patterns.md) — OHS, ACL, customer/supplier, conformist
- [Tactical design](04-tactical-design.md) — aggregates, value objects, repositories
- [DDD with microservices and teams](07-ddd-microservices-and-teams.md) — how many services, who owns the data
- [DDD trade-offs and anti-patterns](08-trade-offs-and-anti-patterns.md) — god aggregates and anemic models
- [Saga pattern](../../LLD/design-patterns/modern/26-saga.md) — orchestration and choreography
- [Domain events](../../LLD/design-patterns/modern/31-domain-events.md) — publication and consumption
- [News feed HLD](../../HLD/designs/news-feed.md) — another large-scale fan-out design
- [Notification platform HLD](../../HLD/designs/notification-platform.md) — events, priority isolation, and dedup

---

*Calibrated to: Principal Engineer interview at Amazon / Walmart / Shopify — 2B SKUs, seven models of "product", a five-context checkout saga, and a receipt that outlives the listing.*

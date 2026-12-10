# Implementing Domain-Driven Design

> **One-line tension.** Most microservice failures are boundary failures. The hard part is not drawing services; it is finding where the model, the team, and the transaction stop.

**Book card:** Vaughn Vernon · Addison-Wesley, 2013 (the "Red Book") · Domain modeling and architecture · **Tier B** · **60 sec / 10 min / 45 min**
**Best for:** Service decomposition, payment and order domains, monolith migration, and any interview that asks where the boundaries go.
**Skip if:** You need distributed-systems mechanics rather than modeling; read [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) alongside this book.
**Prerequisites:** [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) · [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) · [LLD DDD reference](../../LLD/ddd/README.md)

### Your Progress

- [ ] 60-second version
- [ ] The boundary model
- [ ] The four boundary drills
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | Name the three boundaries: context, aggregate, event |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Draw a context map and size an aggregate |
| 45 min | [The toolkit](#the-toolkit) and [Apply It](#apply-it) | Defend a decomposition under consistency and migration follow-ups |

## The 60-Second Version

### The Problem the Book Answers

A monolith decomposed by entity or org chart becomes a distributed monolith: shared tables, synchronous chains, one business change touching five deployments. The hard part is not drawing boxes; it is finding where a model, a team, and a transaction stop.

### The Central Claim

Three boundaries carry the design: the **bounded context** is the unit of ownership, the **aggregate** the unit of consistency, the **domain event** the unit of integration. Get them right and the code follows; get them wrong and tactical patterns cannot rescue it.

### The Mechanism in Three Moves

1. **Classify the subdomain.** Core, supporting, or generic. Spend full design effort only where the business differentiates.
2. **Draw the bounded context where the language changes.** One team, one model, one schema, one deployment.
3. **Draw the aggregate around the invariant, then integrate with events.** Small aggregates, one transaction each, events through an outbox.

### The Strongest Counterargument

DDD is expensive, and most of the cost is optional. Vernon applies tactical patterns only to the core domain; generic capabilities should be bought. The failure mode is cargo-cult DDD: an aggregate per table, a repository per entity, and event sourcing on a CRUD application.

### One Sentence

Draw the boundary where the meaning changes, the aggregate where the invariant lives, and the event where the consistency ends.

> [!IMPORTANT]
> A principal answer names the boundary and the invariant it protects. The service count is an output, not the design.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Subdomain types | 3 | Core, supporting, generic. Investment follows the type; tactical DDD belongs to the core. |
| Context-map patterns | 8 | Partnership, shared kernel, customer-supplier, conformist, anti-corruption layer, open host service, published language, separate ways. |
| Aggregate rules | 4 | Reference by identity, root-only access, one transaction per aggregate, small aggregates. |
| Consistency levels | 3 | Transaction inside an aggregate, saga across aggregates, events across contexts. |
| Event replay | 50–100 events | Snapshot threshold. Without it, every aggregate load replays the full history. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Business capability] -->|classified as| B{Which subdomain?}
    B -->|core| C[Bounded context with full DDD]
    B -->|supporting or generic| D[Buy, outsource, or light model]
    C -->|owns| E[Aggregate: one consistency boundary]
    C -->|integrates through| F[Context map]
    F -->|uses| G[Domain events and ACL]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef external fill:#ECEFF1,stroke:#546E7A,color:#263238

    class A client
    class B,F read
    class C,G write
    class D external
    class E storage
```

The decision order runs left to right, but the split is decided by language and ownership, not by the entity diagram. The aggregate boundary is decided separately, by the invariant it must protect at every commit.

### Follow One Decision — Where Does "Order" End?

| Step | Question | Answer in an e-commerce system | Consequence |
|---|---|---|---|
| 1 | What does the business do? | Checkout, fulfillment, accounting | Three distinct capabilities, not one "order service" |
| 2 | Does "Order" mean the same thing? | Cart with intent; committed work item; revenue event | Three bounded contexts, three models |
| 3 | Who owns each? | One team per context, end to end | Conway's Law alignment becomes explicit |
| 4 | What must stay true in one commit? | The order total matches its line items; at most 50 line items | One `Order` aggregate with the line items inside |
| 5 | What can be eventual? | Inventory reservation, invoice, warehouse pick | Events, not a distributed transaction |
| 6 | How do contexts talk? | `OrderPlaced` published to a topic | Consumers translate into their own model |
| 7 | What if accounting is down? | Orders still place; accounting catches up | Availability preserved; lag is the cost |
| 8 | What is the contract? | Published language: Protobuf or Avro schema | Teams evolve independently against a versioned schema |

## The 10-Minute Tour

The book is a sequence of boundary decisions. The visible layer is a drill: classify the subdomain, split the context, size the aggregate, then choose the integration.

| Cluster | Decision | Question it answers |
|---|---|---|
| Strategic | Where does the business differentiate? | What deserves full DDD and what should be bought? |
| Linguistic | Where does the model stop being valid? | Where are the bounded contexts? |
| Tactical | What must be consistent in one commit? | Where is the aggregate boundary? |
| Integration | How do contexts stay consistent? | Events, ACL, CQRS, event sourcing? |

### Cluster 1 — Draw the Strategic Line

Before writing a class, classify the problem. The subdomain type sets the investment.

| Subdomain | Definition | Investment | Examples |
|---|---|---|---|
| Core | Where competitive advantage lives; unique to the business | Maximum: best engineers, full DDD | Google ranking, Amazon fulfillment routing, Stripe fraud model |
| Supporting | Necessary, not differentiating | Medium: bespoke only if the logic is complex | Merchant onboarding at Stripe, seller analytics at Amazon |
| Generic | Commodity every company needs | Minimal: buy, open source, or SaaS | Auth (Okta), email (SendGrid), logging (Datadog), payments (Stripe) |

A **bounded context** is an explicit boundary within which one domain model applies consistently. Every term in the ubiquitous language has exactly one meaning inside it. The same word can mean different things outside.

```text
"Account" in Banking Core     → balance, transactions, interest rate
"Account" in Customer Profile → name, address, preferences, history
"Account" in IAM              → credentials, roles, permissions, last login

Three models. One shared Account class serves none of them well.
```

The physical test: a bounded context has its own codebase, its own schema with no cross-context joins, its own deployment unit, and one team that owns it end to end.

The context map records how contexts relate. The pattern is a decision, not a diagram decoration:

| Pattern | Power | Use when |
|---|---|---|
| Partnership | Both teams co-evolve | Two contexts must succeed or fail together |
| Shared kernel | Both must agree on changes | A small, critical, stable model is shared |
| Customer-supplier | Upstream serves downstream | Clear dependency; upstream respects downstream needs |
| Conformist | Upstream dictates; downstream conforms | Upstream is external or too large to negotiate |
| Anti-corruption layer | Downstream protects itself | Upstream model is complex or legacy and must not leak |
| Open host service | Upstream controls the protocol | Many consumers need a stable interface |
| Published language | Both agree on the schema | Shared event schema between contexts |
| Separate ways | Independent | Integration cost exceeds the benefit |

The most common real-world map is the **Big Ball of Mud**: no boundaries, everything depends on everything, multiple conflicting models for the same concept. Naming it is useful in an interview: "This monolith has no bounded contexts, which is why adding the feature required touching 47 files."

### Cluster 2 — Draw the Consistency Line

An **aggregate** is a cluster of domain objects treated as one unit of consistency. The root is the only entry point and enforces every invariant for the cluster.

The four rules, compressed:

1. **Reference other aggregates by identity only.** Hold `CustomerId`, not `Customer`; otherwise loading one aggregate drags in another.
2. **Only the root is accessible from outside.** Mutate through `order.addLineItem(...)`, never through a child repository.
3. **One aggregate equals one transaction.** Cross-aggregate consistency is eventual, through domain events or a saga. If you update two aggregates in one transaction, either the boundary is wrong or you need a saga.
4. **Design small aggregates.** The larger the cluster, the longer the lock, the more data loaded, and the more merge conflicts.

| Large aggregate | Small aggregate |
|---|---|
| `Order` holds every `LineItem` in memory | `Order` holds a count; `LineItem` references `OrderId` |
| Locks the whole order for any change | Fine-grained locking; independent edits |
| Loads 500 line items to change a shipping address | Loads only the header |
| Merge conflicts when two users edit | Independent edits |

The forum example makes the cost concrete: a `Thread` containing all `Post` objects means loading 10,000 posts to add one, and adding a post contends with moderating one. Split into `Thread` (id, title, status, post count) and `Post` (id, threadId, content, authorId, postedAt). Adding and moderating become independent; `postCount` updates from an event.

The consistency ladder for the inevitable follow-up:

| Scope | Mechanism |
|---|---|
| Inside one aggregate | Transactional consistency with optimistic locking |
| Across aggregates in one context | Saga, choreography or orchestration, driven by domain events |
| Across bounded contexts | Eventual consistency through published events and idempotent consumers |

### Cluster 3 — Draw the Integration Line

A **domain event** records something that happened. It is immutable, past tense, and carries enough data for consumers to act without calling back. `PaymentAuthorized` carries the payment ID, customer ID, amount, authorization code, and timestamp.

Events beat direct calls because the publisher does not need to know the consumer. If notification is down, payment still completes; a new subscriber is added with zero changes to payment; each consumer owns its retry and error handling.

The production problem is atomicity: you cannot atomically commit a database write and publish to a broker. The outbox pattern closes the gap:

```text
Option A: Write DB → Publish event   → commit fails: event published, data not saved
Option B: Publish event → Write DB   → publish fails: data saved, event not published
Option C: Outbox
  1. Write domain state + event row in the same DB transaction
  2. A relay reads the outbox, publishes, marks the row published
  → Exactly-once write to the DB; at-least-once publish; idempotent consumers absorb duplicates
```

An **anti-corruption layer** is the translation boundary for an external model. Stripe changes its API; your domain model should not. The ACL absorbs the change, which is Conway's Law applied to an external team's decisions.

CQRS separates the write model from the read model. It is justified when the shapes differ fundamentally, when read load is orders of magnitude larger than write load, or when the domain is complex enough to separate "what happened" from "what to show". It is over-engineering for simple CRUD, a single-team context with no scaling difference, or a problem you have not hit yet.

Event sourcing stores the sequence of events instead of current state. It buys a complete audit log, time travel, retroactive projections, and powerful debugging. It costs query complexity, hard schema evolution, replay performance, snapshot strategy, and a steep learning curve. Use it for finance and audit, systems where history matters more than current state, replay and reprocessing, and temporal queries. Do not use it for most CRUD, for a team not comfortable with DDD, or when queries need arbitrary reads over current state.

<details>
<summary>Reference tour — every rule, code sample, and chapter map</summary>

#### Strategic design

Subdomain taxonomy:

| Subdomain type | Definition | Investment level | Examples |
|---|---|---|---|
| Core Domain | Where the company's competitive advantage lives; unique to the business | Maximum: hire the best engineers, apply full DDD | Google's ranking algorithm, Amazon's fulfillment routing, Stripe's fraud model |
| Supporting Subdomain | Necessary infrastructure that supports the core but is not differentiating | Medium: bespoke if core logic is complex, otherwise outsource | Merchant onboarding at Stripe, seller analytics at Amazon |
| Generic Subdomain | Commodity capability every company needs | Minimal: buy, open-source, or SaaS | Auth (Okta), email (SendGrid), logging (Datadog), payments (Stripe) |

FAANG application: in an Uber design, routing and matching is the core domain; driver payments are supporting; email notifications and authentication are generic. Allocating principal engineering time to generic subdomains is an organizational anti-pattern.

Bounded context definition: an explicit boundary within which a particular domain model applies consistently and without ambiguity. Every term in the ubiquitous language has one and only one meaning inside it.

Physical boundaries: its own codebase, its own database schema with no cross-context joins, its own deployment unit, and one team owning it end to end.

Context map patterns:

| Relationship pattern | Who has power | When to use | Real-world example |
|---|---|---|---|
| Partnership | Both teams co-evolve | Two contexts must succeed or fail together; teams are close | Checkout and Inventory at Amazon during launch |
| Shared Kernel | Both teams must agree on changes | Two contexts share a small, critical, stable model | Order ID format shared between Order and Fulfillment |
| Customer-Supplier | Upstream serves downstream | Clear dependency; upstream respects downstream needs | Platform team to product team |
| Conformist | Upstream dictates; downstream conforms | Upstream is external or large; downstream cannot negotiate | Payment processor API, Stripe, AWS SDK |
| Anti-Corruption Layer | Downstream protects itself | Upstream model is complex or legacy; downstream wants isolation | Wrapping a legacy ERP or third-party API |
| Open Host Service | Upstream controls the protocol | Upstream serves many consumers; needs a stable interface | REST API, gRPC contract |
| Published Language | Both teams agree on the schema | Shared event schema between contexts | Protobuf or Avro schema for Kafka events |
| Separate Ways | Independent | Integration cost exceeds benefit | Two business units with no data sharing |

Interview frame: at Google's scale, Search Index and Ads have a Customer-Supplier relationship where Ads is the customer. Ads needs the search result context but cannot modify it, so it builds an anti-corruption layer to translate ranking signals into its own ad ranking model.

Big Ball of Mud: no boundaries, everything depends on everything, multiple conflicting models for the same concept. Recognizing and naming it is itself valuable: "This monolith has no bounded contexts, which is why adding the feature required touching 47 files."

#### Ubiquitous language

The ubiquitous language is not documentation. It is the shared vocabulary used in code, conversations, tests, and stories.

The rules:

1. Every term has an unambiguous definition agreed by developers and domain experts.
2. If the same term means different things to different people, a context boundary is missing.
3. The code reflects the language: class, method, and variable names match domain terms exactly.
4. When the business says "authorize a payment", the code says `payment.authorize()`, not `paymentService.updateStatus(AUTHORIZED)`.

Linguistic test for a boundary: if a word means something different in two parts of the system, those parts belong in different bounded contexts.

```text
"Order" in e-commerce:
  Shopping Context:    Order = cart with intent to purchase; mutable; can be abandoned
  Fulfillment Context: Order = committed work item; triggers warehouse pick-pack-ship
  Accounting Context:  Order = revenue recognition event; triggers invoice, journal entries
```

#### Value objects

A value object describes something. It has no identity; two with the same attributes are identical.

Rules: immutable (creation is the only mutation), equality by value, self-validating (a constructed object is valid), and side-effect-free (methods return new values).

```java
// Bad: primitive obsession — no domain semantics, no validation
public class Payment {
    private String currency;    // is "USD" valid? "US Dollar"? "usd"?
    private BigDecimal amount;  // is -1 valid? is 0.000001 valid?
}

// Good: value objects carry domain rules
public final class Money {
    private final Currency currency;
    private final BigDecimal amount;

    public Money(Currency currency, BigDecimal amount) {
        if (amount.compareTo(BigDecimal.ZERO) < 0)
            throw new InvalidMoneyAmountException("Amount cannot be negative");
        this.currency = Objects.requireNonNull(currency);
        this.amount = amount.setScale(2, RoundingMode.HALF_UP);
    }

    public Money add(Money other) {
        if (!this.currency.equals(other.currency))
            throw new CurrencyMismatchException();
        return new Money(this.currency, this.amount.add(other.amount));
    }
}
```

FAANG calibration: at Stripe level, a `Money` value object prevents currency mismatches, negative amounts, and precision errors in one place, enforced at construction.

#### Entities

An entity is something with a unique identity that persists over time. Two entities with the same attributes but different IDs are different objects.

Rules: equality by identity, identity assigned early and never changed, application-generated UUIDs preferred over database auto-increment, and an entity that loses its identity becomes a different entity.

```java
// Application-generated UUID identity — no DB round-trip needed
public class Payment {
    private final PaymentId id;  // strongly-typed ID, not raw UUID or Long
    private PaymentStatus status;
    private Money amount;
    private CustomerId customerId;

    public static Payment initiate(CustomerId customerId, Money amount) {
        return new Payment(PaymentId.generate(), customerId, amount, PaymentStatus.INITIATED);
    }

    public void authorize(AuthorizationCode code) {
        if (this.status != PaymentStatus.INITIATED)
            throw new InvalidPaymentStateTransitionException(this.status, PaymentStatus.AUTHORIZED);
        this.status = PaymentStatus.AUTHORIZED;
        // register domain event
    }
}
```

Strongly typed IDs: use `PaymentId`, `CustomerId`, `OrderId` wrappers around UUID, never raw `UUID` or `Long`. This catches an OrderId passed where a PaymentId is expected at compile time.

#### The four aggregate rules in full

Rule 1: reference other aggregates by identity only.

```java
// Wrong — holds a reference to another aggregate
public class Order {
    private Customer customer;  // tight coupling; forces loading Customer to load Order
}

// Right — holds the ID; loads Customer only when needed
public class Order {
    private CustomerId customerId;  // loosely coupled; boundary is explicit
}
```

Rule 2: only the root can be accessed from outside.

```java
// Wrong — bypasses the aggregate root's invariant enforcement
orderLineItemRepository.save(newLineItem);   // directly mutating a child entity

// Right — all mutations go through the root
order.addLineItem(product, quantity);        // root enforces "max 50 line items"
```

Rule 3: aggregates enforce transactional consistency boundaries. One aggregate equals one database transaction. Consistency across aggregates is eventual, through domain events. Updating two aggregates in one transaction means either the boundary is wrong or you need a saga.

Rule 4: design small aggregates.

| Large aggregate | Small aggregate |
|---|---|
| `Order` contains all `LineItem` objects in memory | `Order` has a count; `LineItem` references `OrderId` |
| Locks the entire order for any change | Fine-grained locking; concurrent updates to different line items |
| Loading 500 line items to update the shipping address | Loading only the header |
| Merge conflicts when two users edit simultaneously | Independent edits |

Forum example:

```text
Bad aggregate: Thread contains all Posts
  → Loading a thread with 10,000 posts to add a new post
  → Adding a post and moderating a post contend on the same lock

Good aggregate: Thread (root: threadId, title, status, postCount)
                Post (root: postId, threadId, content, authorId, postedAt)
  → Post references Thread by ID
  → Adding a post and moderating are independent operations
  → Thread.postCount is incremented via domain event, not direct mutation
```

#### Domain events

A domain event records something that happened in the domain. It is immutable, past tense, and carries enough data for consumers to act without additional calls.

```java
public final class PaymentAuthorized {
    private final PaymentId paymentId;
    private final CustomerId customerId;
    private final Money amount;
    private final AuthorizationCode authorizationCode;
    private final Instant occurredOn;
    // No setters — domain events are immutable
}
```

Why events over direct calls:

| Direct call (synchronous) | Domain event (asynchronous) |
|---|---|
| Payment service calls Notification service | Payment publishes `PaymentCompleted`; Notification subscribes |
| Payment cannot complete if Notification is down | Payment completes regardless of Notification state |
| Payment knows about Notification (coupling) | Payment knows nothing about Notification (decoupled) |
| Adding a downstream requires changing Payment | New subscriber added with zero changes to Payment |
| Retry logic lives in Payment | Each consumer owns its own retry and error handling |

Outbox pattern:

```text
Problem: how do you atomically commit a database write AND publish an event?
  Option A: Write DB → Publish event   → DB commit fails: inconsistency
  Option B: Publish event → Write DB   → publish fails: inconsistency
  Option C: Outbox pattern
    1. Write domain state + event record to outbox table in the same DB transaction
    2. Relay process reads outbox, publishes to event bus, marks as published
    → Exactly-once write to DB; at-least-once publish; idempotent consumers handle duplicates
```

#### Repositories

A repository is a collection abstraction over persistence. From the domain's perspective it looks like an in-memory collection.

```java
// Domain layer — only the interface; zero infrastructure dependency
public interface OrderRepository {
    void save(Order order);
    Optional<Order> findById(OrderId id);
    List<Order> findByCustomerIdAndStatus(CustomerId id, OrderStatus status);
    void remove(Order order);
}

// Infrastructure layer — the actual persistence implementation
@Repository
public class JpaOrderRepository implements OrderRepository {
    // JPA, Hibernate, SQL — all contained here; none leaks into the domain
}
```

Repository versus DAO: a DAO maps to a database table and exposes CRUD as an infrastructure concern; a repository maps to an aggregate and exposes collection semantics as a domain concept. A repository can use multiple DAOs to reconstitute a complex aggregate. One repository per aggregate root, not per entity or table.

#### Domain services and application services

A domain service encapsulates a business operation that does not naturally belong to a single entity or value object.

```java
// "Can this customer make this payment given their balance and risk profile?"
public class PaymentEligibilityService {
    public PaymentEligibility check(Customer customer, Account account, Money amount) {
        // logic that touches both Customer and Account aggregates but belongs to neither
    }
}
```

| | Domain service | Application service |
|---|---|---|
| Contains | Business logic | Orchestration logic |
| Knows about | Domain objects only | Repositories, domain services, event publishers |
| Stateless | Yes | Yes |
| Infrastructure dependencies | Never | Yes (repositories, message bus) |
| Example | `FundsTransferService.transfer()` | `TransferCommandHandler.handle()` |

The application service is the use-case boundary and stays thin:

```java
public class InitiatePaymentCommandHandler {
    private final CustomerRepository customerRepository;
    private final PaymentRepository paymentRepository;
    private final DomainEventPublisher eventPublisher;

    @Transactional
    public PaymentId handle(InitiatePaymentCommand command) {
        Customer customer = customerRepository.findById(command.customerId())
            .orElseThrow(() -> new CustomerNotFoundException(command.customerId()));
        Payment payment = Payment.initiate(customer.id(), command.amount());
        paymentRepository.save(payment);
        eventPublisher.publishAll(payment.domainEvents());
        return payment.id();
    }
}
```

The test tells you if the layer is right: if a unit test of the application service requires mocking domain logic, domain logic leaked up. If a unit test of the domain object requires mocking a database, infrastructure leaked down.

#### Factories

A factory creates complex aggregates whose construction needs multiple steps or enforces non-trivial invariants.

```java
public class OrderFactory {
    public Order createExpressOrder(CustomerId customerId, List<OrderItem> items, Address address) {
        if (items.isEmpty())
            throw new OrderCreationException("Cannot create order with no items");
        if (!address.isEligibleForExpress())
            throw new OrderCreationException("Address not eligible for express shipping");

        Order order = new Order(OrderId.generate(), customerId, OrderType.EXPRESS);
        items.forEach(item -> order.addLineItem(item.productId(), item.quantity(), item.price()));
        order.setShippingAddress(address);
        order.applyExpressShippingCost();
        return order;
    }
}
```

#### Hexagonal architecture

```text
                    ┌───────────────────────────────┐
                    │         Primary Adapters       │
   REST Request ───▶│  REST Controller               │
    gRPC Request ──▶│  gRPC Handler                  │
   Message Broker ─▶│  Event Consumer                │
                    └────────────┬──────────────────┘
                                 │ Commands / Queries
                    ┌────────────▼──────────────────┐
                    │      Application Layer         │
                    │  Command Handlers              │
                    │  Query Handlers                │
                    └────────────┬──────────────────┘
                                 │
                    ┌────────────▼──────────────────┐
                    │        Domain Layer            │◀── The Hexagon
                    │  Aggregates, Entities, VOs     │
                    │  Domain Services, Events       │
                    │  Repository Interfaces         │
                    └────────────┬──────────────────┘
                                 │ Implements Ports
                    ┌────────────▼──────────────────┐
                    │      Secondary Adapters        │
                    │  JPA Repository                │
                    │  Kafka Publisher               │
                    │  HTTP Client (ACL)             │
                    └───────────────────────────────┘
```

Ports are interfaces defined in the domain layer (`OrderRepository`, `PaymentGateway`, `EventPublisher`). Adapters are their infrastructure implementations. The dependency rule: dependencies point inward only; the domain layer has zero imports from infrastructure.

#### Anti-corruption layer

```java
// External Stripe API has its own model; your domain uses PaymentResult.
public class StripePaymentGatewayAdapter implements PaymentGateway {
    private final StripeClient stripeClient;

    @Override
    public PaymentResult charge(PaymentIntent intent) {
        StripeChargeRequest stripeRequest = toStripeRequest(intent);
        StripeChargeResponse response = stripeClient.charges().create(stripeRequest);
        return toPaymentResult(response);
    }
}
```

Why the ACL matters at scale: Stripe changes its API; your bounded context's model should not change because Stripe did. The ACL absorbs the change.

Event-driven integration:

```text
Payment BC (Publisher)                         Notification BC (Subscriber)
─────────────────────                          ────────────────────────────
Payment.authorize() succeeds
→ emits PaymentAuthorized event
→ Outbox Pattern saves to DB
→ Relay publishes to Kafka topic               ← consumes PaymentAuthorized
  "payment-events"                             → translates to NotificationBC model
                                               → sends SMS/push/email
                                               → idempotent (deduplicates by eventId)
```

Interview frame: "Cross-context consistency at Amazon's scale uses eventual consistency via domain events. The Order context publishes OrderPlaced, and Inventory, Fulfillment, and Accounting consume it independently. There is no distributed transaction. If Accounting is down, orders still get placed; Accounting catches up. This is the only architecture that scales to Amazon's throughput."

#### CQRS

```text
Command Side (Write)                         Query Side (Read)
────────────────────                         ─────────────────
 InitiatePaymentCommand                       PaymentSummaryQuery
       ↓                                             ↓
 Command Handler                              Query Handler
       ↓                                             ↓
 Payment Aggregate                            Denormalized Read Model
   (enforces invariants)                        (optimized for UI)
       ↓                                             ↑
 PaymentRepository (write)              PaymentReadModelRepository
       ↓                                             ↑
 Relational DB (normalized)             PaymentAuthorized event
                                            → updates read model
```

Justified when read and write models have fundamentally different shapes, when read load is orders of magnitude larger than write load, or when the domain benefits from separating "what happened" from "what to show". Over-engineering for simple CRUD, a single-team context with no scaling difference, or complexity added before the scaling problem exists.

#### Event sourcing

Instead of storing current state, store the sequence of domain events that led to it. Current state is derived by replay.

```text
Traditional persistence:
  Database: { paymentId: "123", status: "COMPLETED", amount: 100.00 }
  → You know the state. You don't know how you got there.

Event-sourced persistence:
  Event store: [
    PaymentInitiated  { paymentId: "123", amount: 100.00, t: 09:00:00 }
    PaymentAuthorized { paymentId: "123", authCode: "XYZ",  t: 09:00:01 }
    PaymentCaptured   { paymentId: "123", capturedAt: ...,   t: 09:00:05 }
    PaymentCompleted  { paymentId: "123", completedAt: ...,  t: 09:00:05 }
  ]
  → You know every state AND the complete history.
```

| Benefit | Cost |
|---|---|
| Complete audit log — required in finance, healthcare | Query complexity: cannot `SELECT * WHERE status = 'ACTIVE'` |
| Time travel: replay to any point | Event schema evolution is hard; old events must still replay |
| Natural fit with domain events | Performance: replaying 10,000 events per aggregate load |
| New projections can be added retroactively | Snapshot strategy needed for long-lived aggregates |
| Powerful debugging | Steep learning curve; unfamiliar to most engineers |

Use it for financial systems with audit requirements, systems where history matters more than current state, replay and reprocessing, and temporal queries. Do not use it for most CRUD, for a team not already comfortable with DDD, or when queries need arbitrary reads over current state.

#### The ten rules Vernon would give a design interview

1. Start with the domain, not the database. Draw the aggregate first; let the schema follow.
2. Name things after what they mean, not what they do technically. `OrderPlaced`, not `OrderStatusUpdate`.
3. Make aggregates small. If you load more than 3–5 objects to enforce an invariant, split the aggregate.
4. Domain events are the preferred cross-context communication, over direct synchronous calls in all but exceptional cases.
5. Application services are thin. A method over 20 lines means business logic leaked up.
6. Never let infrastructure dependencies into the domain layer. No JPA annotations, no `@Autowired`, no `import jakarta.persistence.*`.
7. One repository per aggregate root, not per entity or table.
8. Use strongly typed IDs (`OrderId`, `CustomerId`), not `Long` or raw `UUID`.
9. The context map is your architectural documentation. Draw it and maintain it.
10. Apply tactical patterns only to the core domain.

Three warning signs of a bad implementation:

| Anti-pattern | What it looks like | The real problem |
|---|---|---|
| Anemic domain model | Domain classes are pure data with getters and setters; all logic in services | DDD overhead with none of the benefit |
| Repository per table | `UserRepository`, `UserAddressRepository`, `UserPreferencesRepository` | Thinking in tables, not aggregates; one `UserRepository` is enough |
| Service for everything | `PaymentService.authorizePayment()`, `PaymentService.capturePayment()` | Logic that belongs in `Payment.authorize()` and `Payment.capture()` is in a service |

#### Decomposition framework and numbers

1. Ask about the business subdomains: what does the business do, and what are the distinct capabilities?
2. Find the linguistic boundaries: does "Order" mean the same thing in fulfillment and billing? If not, separate contexts.
3. Apply Conway's Law: how many teams own this? Each team should own exactly one bounded context.
4. Draw the context map and name each relationship.

| Concept | Concrete number |
|---|---|
| Typical aggregate load time | < 5 ms (a single DB read) |
| Aggregate size rule of thumb | < 10 entities or value objects; < 1 KB serialized |
| Event replay snapshot threshold | Every 50–100 events |
| Eventual consistency lag (Kafka) | P99 < 100 ms for same-datacenter propagation |

#### Chapter map

| Chapter | Core contribution | Interview application |
|---|---|---|
| 1 — Getting Started with DDD | Why DDD; when it pays off; the cost of a Big Ball of Mud | Frame "why" before proposing DDD |
| 2 — Domains, Subdomains, Bounded Contexts | Subdomain taxonomy; context definition; physical boundaries | The first 10 minutes of a decomposition question |
| 3 — Context Maps | All 8 integration patterns; how teams relate | "How do teams coordinate at Amazon's scale?" |
| 4 — Architecture | Hexagonal architecture; ports and adapters; layering | Justify layering under follow-ups |
| 5 — Entities | Identity; equality; lifecycle | Entity versus value object |
| 6 — Value Objects | Immutability; primitive obsession; domain types | Money, Address, Email |
| 7 — Services | Domain service versus application service | Why a `TransferService` exists versus `Account.debit()` |
| 8 — Domain Events | Event structure; publishing; eventual consistency | "How do you keep two services consistent?" |
| 9 — Modules | Packaging; cohesion | How to structure a context's codebase |
| 10 — Aggregates | The four rules; size; consistency boundaries | The most tested chapter |
| 11 — Factories | Creation invariants | Complex object creation |
| 12 — Repositories | Collection semantics; interface and implementation location | Repository versus DAO |
| 13 — Integrating Bounded Contexts | ACL; event-driven integration; RPC versus messaging | Migration from a monolith; third-party APIs |
| 14 — Application | CQRS; read model design | When to apply CQRS |
| Appendix — Event Sourcing | Snapshots; projections | Finance and audit system design |

</details>

### Checkpoint 1 — The Boundary

<details>
<summary>An "Account" appears in banking, customer profile, and IAM. Why is one shared class wrong, and what is the test?</summary>

The three contexts have different invariants, lifecycles, and vocabularies: a balance and interest rate, a communication history, and credentials and permissions. One class that serves all three becomes a union of every field, and every team's change breaks the others. The test is linguistic: if the word means something different in two parts of the system, those parts belong in different bounded contexts. Three models, three schemas, three owners, with explicit integration.

</details>

## The Toolkit

| Decision | Default | Choose differently when | Failure mode |
|---|---|---|---|
| Subdomain investment | Full DDD on the core only | Supporting logic is genuinely complex and differentiating | Tactical DDD on a generic subdomain: overhead with no advantage |
| Boundary | Split where the term's meaning changes | A small, stable model is truly shared: shared kernel | One shared class or table across contexts; every change ripples |
| Context relationship | Customer-supplier with a published language | Upstream is external and unnegotiable: conformist or ACL | Big Ball of Mud; integration by shared database |
| Aggregate size | Root plus a few children; under 10 objects and 1 KB | The invariant genuinely spans the cluster | Lock contention; loading 10,000 children to add one |
| Cross-aggregate consistency | Domain event plus saga | The invariant fits inside one aggregate | Two-phase commit across services; distributed deadlock |
| Event publishing | Outbox in the same transaction | At-most-once delivery is acceptable (rare) | Dual write: the database and the bus diverge |
| Read model and history | Current state; one model | Read and write shapes diverge, or audit and replay matter: CQRS and event sourcing | CQRS on CRUD; event sourcing without snapshots |

### Choose the Pattern

> **Question:** Your team must integrate with a legacy ERP. Its model is complex, it changes on the vendor's schedule, and you need to protect your domain model from it. Which context-map pattern?

| Option | Choice |
|---|---|
| **A** | Partnership |
| **B** | Shared kernel |
| **C** | Conformist |
| **D** | Anti-corruption layer |

<details>
<summary>Reveal the answer</summary>

**D.** An ACL translates between the ERP model and yours, so vendor changes stop at the boundary. Conformist is the cheaper alternative only when you accept the upstream model wholesale and it does not leak into your domain; here the model is complex and you explicitly want isolation. Partnership requires both teams to co-evolve, and a shared kernel requires a small, stable model that both sides govern — neither fits an external vendor you cannot negotiate with.

</details>

### Checkpoint 2 — The Consistency Ladder

<details>
<summary>Order and Inventory must stay consistent. Why is two-phase commit the wrong first answer?</summary>

They are two aggregates, possibly in two bounded contexts. Vernon's rule is one aggregate per transaction, with cross-aggregate consistency handled by a saga or domain events. A distributed transaction couples availability and latency across both services and fails badly at scale. The right sequence is: check whether the invariant can live inside one aggregate; if not, publish an event and let the consumer reconcile, with idempotency and compensation. If you find yourself needing to update both in one transaction, the boundary is probably wrong.

</details>

## Apply It

### Scenario 1 — Decompose a Ride-Hailing Monolith

> **Predict:** The interviewer says "Decompose Uber into microservices." What are your first three cuts, and which one gets the best engineers?

<details>
<summary>Reveal the model answer</summary>

Classify by subdomain first. Routing and matching is the core domain — the company depends on it being optimal, so it gets the strongest team and full DDD. Driver payments are a supporting subdomain: necessary, complex enough to build carefully, not differentiating. Authentication, email, and logging are generic: buy or use SaaS. Then draw bounded contexts around the language: "Trip" in matching, billing, and support may be three models. Map the relationships: pricing to matching is customer-supplier; a vendor map provider is conformist or behind an ACL. The service count falls out of those boundaries; it is not the starting point.

**What earns the point:** classifying before splitting, and naming the core domain explicitly.

</details>

### Scenario 2 — Prevent Double-Spend

> **Predict:** A payment service checks the balance, then authorizes. Two requests race. Where is the invariant enforced, and what makes the second request fail?

<details>
<summary>Reveal the model answer</summary>

The invariant belongs inside the `Payment` aggregate, not in an application service that reads and then writes. The root exposes `initiate` and `authorize`; `authorize` rejects any transition that is not from `INITIATED`, so a second authorization on the same aggregate cannot succeed. One aggregate equals one transaction, with optimistic locking to catch concurrent writers; the loser retries or surfaces a conflict. Strongly typed IDs and a factory enforce valid construction. Cross-aggregate effects — notification, ledger, risk — are domain events published through the outbox, not synchronous calls inside the payment transaction.

**What earns the point:** putting the rule in the aggregate root and naming the concurrency mechanism, not adding a service-level `if`.

</details>

### Scenario 3 — Migrate Without a Big Bang

> **Predict:** You must move a monolith's ordering flow to a new service while the legacy ERP stays for two years. How do you keep the legacy model out of your domain?

<details>
<summary>Reveal the model answer</summary>

Put an anti-corruption layer between the new bounded context and the ERP. The ACL translates the ERP's model into your domain types and absorbs vendor changes, so your model stays clean. Integrate asynchronously with domain events through an outbox, and make consumers idempotent by event ID. If Accounting is down, orders still place and accounting catches up; the lag is the cost, not an outage. Do not share the ERP's tables or join across schemas; that recreates the monolith at the database layer.

**What earns the point:** the ACL as a model boundary, plus the outbox and idempotency that make eventual consistency safe.

</details>

## Interview Simulator

#### Question 1 — How would you decompose Uber into microservices?

<details>
<summary>Model answer</summary>

I start with subdomains, not services. Routing and matching is the core domain and gets the deepest modeling and the best team. Driver payments are supporting; auth, notifications, and logging are generic and should be bought. Then I find the linguistic boundaries: "Trip" in matching, billing, and support are different models with different invariants, so they are different bounded contexts. I draw the context map — pricing is a customer of matching, a map provider is conformist or behind an ACL — and only then decide deployment units.

</details>

**What earns the point:** subdomain classification and the linguistic test, not a list of service names.

#### Question 2 — How do you keep three services consistent without two-phase commit?

<details>
<summary>Model answer</summary>

I use domain events and eventual consistency. The Order context commits its state and an outbox row in one transaction; a relay publishes `OrderPlaced`; Inventory, Fulfillment, and Accounting consume independently and translate into their own models. Consumers are idempotent by event ID, and each owns its retry and compensation. If Accounting is down, orders still place and accounting catches up. Two-phase commit would couple availability and latency across all three, and it does not fit the business requirement.

</details>

**What earns the point:** the outbox, idempotency, and the explicit availability trade-off.

#### Question 3 — When would you not use DDD?

<details>
<summary>Model answer</summary>

When the subdomain is generic or simple supporting logic: authentication, email, a CRUD admin screen. There the tactical patterns add ceremony without protecting an invariant, so buying or a thin CRUD service is correct. I also avoid event sourcing unless audit, replay, or temporal queries justify the schema-evolution and replay costs, and I avoid CQRS when read and write loads and shapes are similar. DDD is an investment in the core, not a company-wide standard.

</details>

**What earns the point:** a cost-based boundary for the patterns, not "DDD is always good" or "DDD is overkill".

### Spot the Mistake

> **Scenario:** A candidate puts `Order`, every `LineItem`, and `Shipment` in one aggregate, saves the order and publishes to Kafka in the same request, and lets Accounting query the order table directly.

<details>
<summary>Reveal the errors</summary>

1. **The aggregate is too large.** Shipping is a separate lifecycle from ordering; loading every line item to change an address creates lock contention and merge conflicts. Split `Shipment` out and reference `OrderId`.
2. **Dual write.** Saving the database and publishing to Kafka in one request cannot be atomic; a crash between them loses or invents an event. Use the outbox in the same transaction, then relay.
3. **Shared table across contexts.** Accounting reading the order table couples it to the order schema and recreates the monolith. Publish `OrderPlaced` and let Accounting build its own model.
4. **No ACL or published language.** The consumer is coupled to the producer's internal schema; a change breaks it silently.
5. **Missing idempotency.** At-least-once delivery will duplicate events; consumers must deduplicate by event ID.

</details>

### Teach-Back

> **Explain why an aggregate is a consistency boundary, not a data boundary, without using the word "database".**

<details>
<summary>Model answer</summary>

An aggregate is the set of objects that must be valid together at the end of every change. You draw it around the invariant — the order total matches its lines, a payment cannot authorize twice — not around the tables that happen to store the data. Everything inside is loaded and saved as one unit through the root; everything outside is referenced by identity and updated later through events. That is why small aggregates are usually right: a larger cluster protects no extra rule but adds contention.

</details>

### One-Minute Recall

<details>
<summary>Six anchors from this page</summary>

3 subdomain types · 8 context-map patterns · 4 aggregate rules · 3 consistency levels · one aggregate per transaction · snapshot every 50–100 events.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Applying tactical DDD to a generic subdomain | Ceremony without differentiation; a home-grown auth system | Buy or outsource; reserve the patterns for the core |
| One aggregate per entity or table | No invariant boundary; repositories multiply | Draw the aggregate around the invariant |
| A large aggregate | Lock contention, slow loads, merge conflicts | Split by lifecycle; reference by identity; update counts from events |
| Sharing a table across contexts | Schema changes break consumers; hidden coupling | Publish events; give each context its own schema |
| Dual-writing state and events | The database and the bus diverge on partial failure | Outbox in the same transaction; idempotent consumers |
| CQRS or event sourcing on CRUD | Complexity, schema-evolution pain, no benefit | Defer until read/write shapes or audit requirements justify it |
| An anemic domain model | Logic sits in services; the model is a data bag | Put behavior on the entity; keep application services thin |
| "DDD means microservices" | A distributed monolith with chatty synchronous calls | Boundaries first; deployment units are an output |

## Flashcards

<details>
<summary>1. What are the three subdomain types?</summary>

Core, supporting, and generic. Core gets full DDD and the best engineers; supporting gets bespoke work only when complex; generic is bought or outsourced.

</details>

<details>
<summary>2. What is a bounded context?</summary>

An explicit boundary within which one domain model applies consistently. Every term in the ubiquitous language has exactly one meaning inside it.

</details>

<details>
<summary>3. What is the linguistic test for a boundary?</summary>

If a word means something different in two parts of the system, those parts belong in different bounded contexts. "Order" in shopping, fulfillment, and accounting is the canonical example.

</details>

<details>
<summary>4. What are the four aggregate rules?</summary>

Reference other aggregates by identity only; only the root is accessible from outside; one aggregate equals one transaction; design small aggregates.

</details>

<details>
<summary>5. Why should aggregates be small?</summary>

A large aggregate locks more data, loads more objects, and creates merge conflicts, without protecting any additional invariant. Load and lock cost scale with the cluster size.

</details>

<details>
<summary>6. How do you keep two aggregates consistent?</summary>

A domain event or a saga. Consistency across aggregates is eventual; a distributed transaction couples availability and latency and is the wrong default.

</details>

<details>
<summary>7. What problem does the outbox pattern solve?</summary>

The atomicity gap between committing state and publishing an event. The event row is written in the same transaction, then a relay publishes it; delivery is at-least-once and consumers deduplicate.

</details>

<details>
<summary>8. What is an anti-corruption layer?</summary>

A translation boundary that protects your domain model from an external or legacy model. It absorbs upstream changes so they do not propagate into your architecture.

</details>

<details>
<summary>9. When is CQRS justified?</summary>

When read and write models have fundamentally different shapes, when read load is orders of magnitude larger than write load, or when separating "what happened" from "what to show" solves a real problem.

</details>

<details>
<summary>10. What does event sourcing trade away?</summary>

Query simplicity, easy schema evolution, and load performance. It gains a complete audit log, replay, retroactive projections, and temporal queries; snapshots every 50–100 events control replay cost.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ IMPLEMENTING DDD — THE ONE-SCREEN MODEL                              │
├──────────────────────────────────────────────────────────────────────┤
│ 3 BOUNDARIES  Context = ownership · Aggregate = consistency          │
│               Event = integration                                    │
│ 3 SUBDOMAINS  Core (full DDD) · Supporting · Generic (buy)           │
│ 1 TEST        Does the word mean something different here?           │
├──────────────────────────────────────────────────────────────────────┤
│ CONTEXT MAP   8 patterns                                             │
│ Partnership · Shared kernel · Customer-supplier · Conformist         │
│ ACL · Open host service · Published language · Separate ways         │
│ Big Ball of Mud = no boundaries; name it and fix it                  │
├──────────────────────────────────────────────────────────────────────┤
│ AGGREGATE     4 rules                                                │
│ 1 Reference by ID      2 Root-only access                            │
│ 3 One transaction      4 Small by design                             │
│ Size: < 10 objects, < 1 KB, < 5 ms load                              │
│ Forum: Thread + Post, not Thread with 10,000 Posts                   │
├──────────────────────────────────────────────────────────────────────┤
│ CONSISTENCY   3 levels                                               │
│ Inside aggregate → transaction + optimistic lock                     │
│ Across aggregates → saga + events                                    │
│ Across contexts → published events + idempotent consumers            │
├──────────────────────────────────────────────────────────────────────┤
│ EVENTS        Outbox: state + event row in one transaction           │
│               Relay publishes; at-least-once; dedupe by event ID     │
│ HISTORY       Snapshot every 50–100 events; P99 lag < 100 ms         │
├──────────────────────────────────────────────────────────────────────┤
│ NEVER         Share a table; dual-write; 2PC; aggregate per table    │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing for a decomposition or service-boundary interview | You need messaging middleware mechanics; read [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) |
| You own a payment, order, or marketplace domain with real invariants | Your problem is a simple CRUD service with no invariants to protect |
| You are migrating a monolith and need the ACL and event patterns | You need distributed consensus and replication; read [DDIA](designing-data-intensive-applications-kleppmann.md) |

## Related

| Document | Connection |
|---|---|
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | Distributed consistency, replication, and the failure behavior behind eventual consistency |
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | Architecture characteristics and style trade-offs that frame the boundary decision |
| [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | Messaging, routing, and the integration mechanics behind domain events |
| [The Software Architect Elevator](software-architect-elevator-hohpe.md) | Connecting the domain model to the organization and the business |
| [The Art of Scalability](art-of-scalability-abbott-fisher.md) | Organizational scaling and the Conway's Law constraints on boundaries |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | Cross-team ownership and the organizational side of bounded contexts |
| [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) | The interview design baseline that DDD sharpens |

**Applied references:** [LLD DDD](../../LLD/ddd/README.md) · [Payment platform](../../LLD/ddd/payment-platform/README.md) · [Saga patterns](../../LLD/ddd/payment-platform/07-saga-patterns.md) · [Production patterns](../../LLD/ddd/payment-platform/09-production-patterns.md) · [Microservices](../../Architecture/microservices/)

## Confidence Check

- [ ] 1 — I recognize the strategic and tactical patterns
- [ ] 2 — I can explain why a bounded context is the unit of ownership
- [ ] 3 — I can draw the context, aggregate, and event boundaries
- [ ] 4 — I can size an aggregate and choose an integration pattern
- [ ] 5 — I can defend the boundaries under consistency and migration follow-ups

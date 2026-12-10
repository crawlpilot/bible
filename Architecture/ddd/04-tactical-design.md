# Tactical Design: Building Blocks of the Domain Model

## Overview
Tactical Design is the set of implementation patterns DDD provides for modelling the domain in code. These are the tools that translate a Ubiquitous Language and Bounded Context into actual classes, methods, and data structures. Tactical patterns apply primarily to the **Core Domain** — they are too heavyweight for Supporting subdomains and unnecessary for Generic subdomains.

The central discipline: **business invariants must be enforced by the domain model itself, not by the service layer or the database**.

---

## The Building Blocks

### Entity

An **Entity** is a domain object that has a unique, continuous identity across its lifecycle. The identity persists even as the object's attributes change.

**The rule**: two entities are equal if and only if they have the same identity — regardless of their current attribute values.

```python
from dataclasses import dataclass
from uuid import UUID

@dataclass
class OrderId:
    """Typed ID — prevents passing the wrong ID to the wrong method"""
    value: UUID
    
    def __eq__(self, other):
        return isinstance(other, OrderId) and self.value == other.value

class Order:  # Entity
    def __init__(self, order_id: OrderId, customer_id: CustomerId):
        self._id = order_id
        self._customer_id = customer_id
        self._lines: list[OrderLine] = []
        self._status = OrderStatus.DRAFT
    
    @property
    def id(self) -> OrderId:
        return self._id
    
    def __eq__(self, other):
        if not isinstance(other, Order):
            return False
        return self._id == other._id  # identity determines equality
```

**Common mistake**: using raw `int` or `str` as IDs. A typed `OrderId` prevents passing a `CustomerId` where an `OrderId` is expected — a class of bug caught at compile time (type checkers) rather than runtime.

---

### Value Object

A **Value Object** is a domain object that has no identity. Two Value Objects are equal if all their attributes are equal. They are **immutable** — when you need a different value, you create a new object.

```python
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)  # frozen=True enforces immutability
class Money:
    """Value Object — equality by value, not identity"""
    amount: Decimal
    currency: str
    
    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("Money amount cannot be negative")
        if len(self.currency) != 3:
            raise ValueError("Currency must be ISO 4217 code")
    
    def add(self, other: 'Money') -> 'Money':
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} and {other.currency}")
        return Money(self.amount + other.amount, self.currency)  # returns new object
    
    def apply_discount(self, percentage: Decimal) -> 'Money':
        return Money(self.amount * (1 - percentage / 100), self.currency)

# Usage:
price = Money(Decimal("29.99"), "USD")
discounted = price.apply_discount(Decimal("10"))  # price unchanged; new object returned
```

**Common mistake**: making everything an Entity. Ask: "Does this concept have a meaningful identity, or is it just a value?" Address, Email, Money, DateRange, PhoneNumber — all Value Objects. Customer, Order, Invoice — Entities.

---

### Aggregate and Aggregate Root ⭐ Most Critical

An **Aggregate** is a cluster of domain objects (Entities and Value Objects) that are treated as a single transactional unit. The **Aggregate Root** is the single entry point to the aggregate — the only object external code can hold a reference to.

**The rule**: a database transaction should modify at most one aggregate. If you need to update two aggregates in one transaction, you have either drawn the boundary wrong, or you should use eventual consistency via Domain Events.

```
                    ┌─────────────────────────────────────┐
                    │         Order Aggregate              │
                    │                                      │
                    │  ┌──────────────────────────────┐   │
                    │  │  Order (Aggregate Root)       │   │
                    │  │  - id: OrderId                │   │
                    │  │  - status: OrderStatus        │   │
                    │  │  + addLine(product, qty, price)│  │
                    │  │  + submit()                   │   │
                    │  │  + cancel(reason)             │   │
                    │  └──────────────────────────────┘   │
                    │         owns ▼                       │
                    │  ┌──────────────────────────────┐   │
                    │  │  OrderLine (child Entity)     │   │
                    │  │  - productId: ProductId       │   │
                    │  │  - quantity: int               │   │
                    │  │  - unitPrice: Money            │   │
                    │  └──────────────────────────────┘   │
                    │                                      │
                    └─────────────────────────────────────┘
External code accesses ONLY via Order (the root)
OrderLine is never returned or held directly by external code
```

```python
class Order:  # Aggregate Root
    def __init__(self, order_id: OrderId, customer_id: CustomerId):
        self._id = order_id
        self._customer_id = customer_id
        self._lines: list[OrderLine] = []
        self._status = OrderStatus.DRAFT
        self._version = 0  # optimistic concurrency
        self._events: list[DomainEvent] = []
    
    def add_line(self, product_id: ProductId, quantity: int, unit_price: Money) -> None:
        if self._status != OrderStatus.DRAFT:
            raise InvalidOrderStateError("Can only add lines to DRAFT orders")
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        
        # Business invariant enforced HERE, not in OrderService
        existing = self._find_line(product_id)
        if existing:
            existing.increase_quantity(quantity)
        else:
            self._lines.append(OrderLine(product_id, quantity, unit_price))
    
    def submit(self) -> None:
        if self._status != OrderStatus.DRAFT:
            raise InvalidOrderStateError("Order already submitted")
        if not self._lines:
            raise InvalidOrderStateError("Cannot submit an empty order")
        
        self._status = OrderStatus.SUBMITTED
        self._events.append(OrderSubmitted(self._id, self._customer_id, self.total()))
    
    def total(self) -> Money:
        if not self._lines:
            return Money(Decimal("0"), "USD")
        return sum((line.subtotal() for line in self._lines), 
                   start=Money(Decimal("0"), "USD"))
    
    def pull_events(self) -> list[DomainEvent]:
        """Application layer calls this to get events for publishing"""
        events = list(self._events)
        self._events.clear()
        return events
```

### Aggregate Design Rules (Evans + Vernon)

| Rule | Why |
|---|---|
| Reference other aggregates by ID only | Prevents loading entire object graphs; enables eventual consistency |
| One transaction = one aggregate | Enforces that the aggregate is the consistency boundary |
| Keep aggregates small | Large aggregates cause contention; break them up unless truly one consistency unit |
| Enforce invariants at the aggregate root | No business logic in services, controllers, or repositories |
| Use eventual consistency between aggregates | Via Domain Events; not distributed transactions |

---

### Domain Service

A **Domain Service** is a stateless service that encapsulates domain logic that doesn't naturally fit on a single Entity or Value Object — typically because it involves multiple aggregates or external domain knowledge.

```python
class PaymentRiskScoringService:  # Domain Service
    """
    Stateless domain service: calculates fraud risk.
    Lives in the domain layer — depends only on domain objects,
    never on HTTP clients or databases directly.
    """
    
    def calculate_risk(self, order: Order, customer: Customer) -> RiskScore:
        if customer.is_new() and order.total() > Money(Decimal("1000"), "USD"):
            return RiskScore.HIGH
        if order.has_multiple_shipping_addresses():
            return RiskScore.MEDIUM
        return RiskScore.LOW
```

**When NOT to use a Domain Service**: if the logic belongs on an Aggregate, put it on the Aggregate. Domain Services are for cross-aggregate logic — not a dumping ground for "I'm not sure where to put this."

**The distinction from Application Service**: a Domain Service contains business logic (the "what should happen" and "whether it's allowed"). An Application Service orchestrates domain objects and infrastructure (the "how it happens in this delivery context"). Application Services live outside the domain layer; Domain Services live inside it.

---

### Repository

A **Repository** is an abstraction that provides a collection-like interface for retrieving and persisting Aggregates. The domain layer defines the Repository interface; the infrastructure layer implements it.

```python
from abc import ABC, abstractmethod

class OrderRepository(ABC):  # Defined in domain layer
    @abstractmethod
    def find_by_id(self, order_id: OrderId) -> Optional[Order]:
        ...
    
    @abstractmethod
    def save(self, order: Order) -> None:
        ...
    
    @abstractmethod
    def find_submitted_orders_before(self, cutoff: datetime) -> list[Order]:
        ...

# In infrastructure layer (not in domain):
class PostgreSQLOrderRepository(OrderRepository):
    def find_by_id(self, order_id: OrderId) -> Optional[Order]:
        row = self._db.query("SELECT * FROM orders WHERE id = %s", [str(order_id.value)])
        if not row:
            return None
        return self._map_row_to_order(row)
    
    def save(self, order: Order) -> None:
        # Optimistic concurrency: fails if version has changed since last read
        self._db.execute(
            "UPDATE orders SET status=%s, version=%s WHERE id=%s AND version=%s",
            [order.status.value, order.version + 1, str(order.id.value), order.version]
        )
```

**Critical rule**: one Repository per Aggregate Root. Never a Repository for `OrderLine` — it is accessed only through `OrderRepository`. This enforces the aggregate boundary at the persistence layer.

---

### Factory

A **Factory** encapsulates the logic for creating complex Aggregates. Used when the construction logic is too complex for a constructor.

```python
class OrderFactory:
    def create_from_cart(self, cart: Cart, customer: Customer) -> Order:
        order_id = OrderId(uuid4())
        order = Order(order_id, customer.id)
        
        for cart_item in cart.items:
            price = self._pricing_policy.resolve(cart_item.product_id, customer.tier)
            order.add_line(cart_item.product_id, cart_item.quantity, price)
        
        return order
```

---

### Specification

A **Specification** encapsulates a business rule as a reusable, composable predicate.

```python
class EligibleForLoyaltyUpgradeSpecification:
    def __init__(self, evaluation_window_days: int = 90):
        self._window = evaluation_window_days
    
    def is_satisfied_by(self, customer: Customer) -> bool:
        qualifying_purchases = customer.purchases_in_window(days=self._window)
        return len(qualifying_purchases) >= 3 and all(
            p.total > Money(Decimal("50"), "USD") for p in qualifying_purchases
        )

# Composable:
loyalty_spec = EligibleForLoyaltyUpgradeSpecification(90)
not_already_upgraded = NotAlreadyInTopTierSpecification()
eligible = CompositeAndSpec(loyalty_spec, not_already_upgraded)

for customer in customers:
    if eligible.is_satisfied_by(customer):
        customer.upgrade_loyalty_tier()
```

---

### Domain Events
Covered in detail in [LLD/design-patterns/modern/31-domain-events.md](../../LLD/design-patterns/modern/31-domain-events.md). In summary:

- Domain Events are raised by Aggregates when something significant happens (`OrderSubmitted`, `PaymentFailed`)
- The Application Service collects events from the Aggregate after each operation and publishes them
- They enable eventual consistency between Aggregates without distributed transactions
- They are the integration mechanism between Bounded Contexts (async, via message broker)

---

## Building Blocks Reference

| Building block | Identity | Mutable | Scope | Enforces |
|---|---|---|---|---|
| **Entity** | Yes (typed ID) | Yes | Within aggregate | Lifecycle invariants |
| **Value Object** | No | No (immutable) | Within aggregate or cross-aggregate (by value) | Value constraints |
| **Aggregate Root** | Yes | Yes | Transactional boundary | Business invariants |
| **Domain Service** | No (stateless) | No state | Cross-aggregate domain logic | Domain operations |
| **Repository** | No | No | Persistence boundary | Aggregate retrieval/storage |
| **Factory** | No | No | Creation boundary | Construction logic |
| **Specification** | No | No | Reusable rule | Business rule predicate |
| **Domain Event** | Yes (event ID) | No (immutable) | Cross-context | State change record |

---

## Optimistic Concurrency

Aggregates use a version number to detect concurrent modifications:

```python
# Load: version = 5
# Two concurrent requests both read version = 5
# Both attempt to save with version = 6
# First save succeeds; second save fails (version mismatch)
# Second request retries from scratch

UPDATE orders SET status='SUBMITTED', version=6 
WHERE id='ord-123' AND version=5;
-- Returns 0 rows → throw ConcurrentModificationError
-- Caller retries the entire use case
```

This avoids database locks while still preventing lost updates.

---

## Best Practices

1. **Aggregates should be small** — if an Aggregate has more than 3–5 child entities, question whether they all truly require strong consistency with each other
2. **Validate at aggregate boundaries** — all invariants checked in the Aggregate Root's methods, not in the service layer
3. **Value Objects for all primitives with rules** — `Money`, `Email`, `PhoneNumber`, `PostalCode` — not raw strings
4. **Typed IDs everywhere** — `OrderId(uuid)` not `str` — prevents ID mix-ups at compile time
5. **Raise events, not side effects** — Aggregates raise Domain Events; Application Services publish them — keeps the domain layer infrastructure-free
6. **Repository interface in domain, implementation in infrastructure** — the domain layer never imports SQLAlchemy, boto3, or any framework
7. **Never expose child entities directly** — all access through the Aggregate Root; never `order.lines[0].price = ...`

---

## FAANG Interview Points

**"How do you model a payment and prevent double-charge?"**: `Payment` Aggregate with a state machine (PENDING → AUTHORISED → CAPTURED → REFUNDED). The Aggregate enforces the invariant: `capture()` can only be called on an AUTHORISED payment. An idempotency key (Value Object on the Aggregate) ensures that if the same charge request arrives twice, the second is rejected. When captured, the Aggregate raises a `PaymentCaptured` domain event that downstream contexts (Accounting, Notifications) consume. Optimistic concurrency (`version` field) prevents two concurrent capture requests from both succeeding.

**"How do you handle an order that affects inventory, payments, and fulfilment?"**: Each concern is a separate Aggregate (Order, PaymentTransaction, InventoryReservation) in separate Bounded Contexts. No distributed transaction. The Order Aggregate raises `OrderSubmitted`; the Payments context handles `InventoryReserved` before attempting authorisation; the Fulfilment context handles `PaymentAuthorised` before creating a shipment. This is a Saga — see [LLD: Saga](../../LLD/design-patterns/modern/26-saga.md).

**"What is the Anemic Domain Model and why is it a problem?"**: An Anemic Domain Model has classes that look like domain objects (Order, Customer, Invoice) but contain only getters/setters. All business logic lives in service classes (`OrderService.processOrder()`). It is a problem because business rules are scattered, duplicated, and disconnected from the concepts they constrain. Two callers of `OrderService` may apply rules in different orders. The fix: move the business rules into the Aggregate (`order.submit()` checks all preconditions internally). The Aggregate's methods are the executable specification of the business rules.

---

## Checkpoint — The Aggregate Test

<details>
<summary>Checkout must mark the order SUBMITTED and decrement inventory in one atomic step. Draw the transaction.</summary>

Do not draw one: a transaction modifies at most one aggregate, and Order and InventoryReservation are separate consistency boundaries. Submit the Order, raise `OrderSubmitted`, and let the inventory context reserve stock and publish its own event, so the checkout becomes a saga with compensations instead of a distributed transaction. If the rule truly cannot tolerate a window of inconsistency, the boundary is wrong and the two concepts belong in one aggregate.

</details>

<details>
<summary>An Order aggregate has grown far past 3–5 line items, and every price edit loads and writes the whole aggregate. What is the fix?</summary>

Shrink the aggregate: more than 3–5 child entities is the signal that strong consistency is being claimed for things that do not need it. Reference the lines by ID from a separate aggregate, or move line-level edits behind their own root, and keep the Order root responsible for the invariants that span lines, such as the total and the SUBMITTED transition. The payoff is less contention on the version field and fewer retries when optimistic concurrency rejects a write.

</details>

<details>
<summary>A pricing rule needs data from Order and Customer. Where does it live?</summary>

A Domain Service, because the logic spans aggregates and does not naturally belong to either root. Keep it stateless and inside the domain layer, depending only on domain types, and let the Application Service load and persist around it. Do not move it into the Application Service: that layer orchestrates delivery and infrastructure, and business rules placed there recreate the anemic domain model.

</details>

---

## Interview Simulator

### Q1. "How do you model a payment and prevent a double charge?"

<details>
<summary>Model answer</summary>

A `Payment` aggregate with a state machine from PENDING to AUTHORISED to CAPTURED to REFUNDED, where `capture()` is only legal on an AUTHORISED payment. An idempotency key held as a Value Object on the aggregate rejects the second delivery of the same charge request, and the version field makes two concurrent captures collide so only one commits. On success the aggregate raises `PaymentCaptured` for Accounting and Notifications, so downstream effects happen without a distributed transaction.

</details>

**What earns the point:** three independent guards — state machine, idempotency key, optimistic version — each covering a different failure.

### Q2. "An order touches inventory, payments, and fulfilment. How do you keep them consistent?"

<details>
<summary>Model answer</summary>

Three aggregates in three Bounded Contexts, coordinated by a saga: Order, PaymentTransaction, InventoryReservation. `OrderSubmitted` triggers the inventory reservation, `InventoryReserved` precedes the authorisation attempt, and `PaymentAuthorised` precedes shipment creation. Each step is a local transaction with a compensation, because the alternative — one transaction across three services — is a distributed transaction that holds locks across a network.

</details>

**What earns the point:** naming the saga and the per-step compensation instead of hand-waving "eventual consistency".

### Q3. "What is the anemic domain model, and why does it fail in production?"

<details>
<summary>Model answer</summary>

It is `Order` and `Customer` classes with getters and setters while `OrderService.processOrder()` holds every rule. It fails because the rules are scattered and disconnected from the concepts they constrain, so two callers can apply them in different orders and both look correct in review. The fix is to move each rule into the aggregate method that owns the state, so `order.submit()` checks every precondition internally and there is one place to change.

</details>

**What earns the point:** the scattered-rule failure mode, not just the naming of the anti-pattern.

### Q4. "Two concurrent capture requests hit the same payment. What fails, and what does the caller do?"

<details>
<summary>Model answer</summary>

Optimistic concurrency fails: both read version 5, both attempt to write version 6, the first update matches a row and the second matches zero. The second caller gets a concurrent modification error and retries the entire use case from a fresh read, rather than merging its stale state into the row. The external charge is still safe because the idempotency key makes the retry recognisable, which is the part that prevents a double charge.

</details>

**What earns the point:** the exact mechanism, the retry boundary, and why idempotency is still required.

---

## Flashcards

<details>
<summary>Entity</summary>

A domain object with a unique identity that persists across attribute changes. Two entities are equal only when their identities match.
</details>

<details>
<summary>Value Object</summary>

A domain object with no identity, equal by all its attributes, and immutable. A change returns a new object rather than mutating the old one.
</details>

<details>
<summary>Aggregate</summary>

A cluster of entities and value objects treated as one transactional unit. The root is the only object external code may hold.
</details>

<details>
<summary>Aggregate design rules</summary>

Reference other aggregates by ID, one transaction per aggregate, keep aggregates small, enforce invariants at the root, and use eventual consistency between aggregates.
</details>

<details>
<summary>Domain Service versus Application Service</summary>

A Domain Service holds business logic that spans aggregates and lives in the domain layer. An Application Service orchestrates domain objects and infrastructure and lives outside it.
</details>

<details>
<summary>Repository rule</summary>

One repository per aggregate root. The interface is defined in the domain layer and implemented in infrastructure, and children are reached only through the root.
</details>

<details>
<summary>Factory</summary>

A domain pattern that encapsulates construction logic too complex for a constructor. It returns a valid aggregate rather than a half-initialised set of fields.
</details>

<details>
<summary>Specification</summary>

A business rule expressed as a reusable, composable predicate. It can be combined with other specifications instead of being copied into services.
</details>

<details>
<summary>Domain Event</summary>

An immutable record that something significant happened, raised by an aggregate and published by the application layer. It carries eventual consistency between aggregates and contexts.
</details>

<details>
<summary>Optimistic concurrency</summary>

A version number on the aggregate, checked in the write condition. A mismatch updates zero rows and becomes a concurrent modification error, so the caller retries instead of overwriting.
</details>

---

## One-Minute Recall

1. What decides equality for an Entity, and for a Value Object?
2. What is the one-transaction rule for aggregates?
3. Where is an invariant enforced, and where is it not?
4. How many repositories does an aggregate root get?
5. What happens when two writers collide on version 5?

<details>
<summary>Answers</summary>

Identity decides equality for an Entity; all attributes decide it for a Value Object. One transaction modifies at most one aggregate, and a rule that spans two becomes eventual consistency through domain events. Invariants live in the aggregate root's methods, never in the service layer, controller, or database. One repository per aggregate root, with the interface in the domain and the implementation in infrastructure. Both writes target version 6, the first succeeds, the second matches zero rows, and that caller retries the whole use case from a fresh read.

</details>

---

## Teach-Back Challenge

Explain to a new team member why the enforcement point of an invariant matters more than the pattern names, using `order.submit()` and `payment.capture()`.

<details>
<summary>Model answer</summary>

`Order` and `Payment` are named like domain concepts either way, so the vocabulary tells you nothing about whether the model is real. The difference appears at the enforcement point: `order.submit()` rejects an empty order and a second submission, and `payment.capture()` rejects anything that is not AUTHORISED, so every caller gets the same rule. When the rule lives in a service, two callers can sequence their checks differently and both pass review while one of them captures a payment twice.

That is why the aggregate method is the executable specification and the service is not. The pattern names survive a rename; the enforcement point is what survives an incident.

</details>

---

### Confidence Check

- [ ] 1 — I recognize the building blocks and their differences
- [ ] 2 — I can place an invariant on the right aggregate method
- [ ] 3 — I can draw an aggregate boundary from a consistency requirement
- [ ] 4 — I can defend the one-transaction rule against a "just add a transaction" request
- [ ] 5 — I can reason through a concurrent write, its failure, and its retry

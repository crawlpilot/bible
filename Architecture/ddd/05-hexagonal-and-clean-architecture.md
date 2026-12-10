# Hexagonal, Clean & Onion Architecture

## Overview
Three independent architects arrived at the same insight at different times:

- **Alistair Cockburn** (2005): Hexagonal Architecture (Ports & Adapters)
- **Jeffrey Palermo** (2008): Onion Architecture
- **Robert C. Martin** (2017): Clean Architecture

The insight is identical in all three: **business logic must not depend on infrastructure**. The domain model should be the most stable part of the system. Databases, frameworks, HTTP clients, and message brokers are all implementation details — plugins into the domain, not the other way around.

This principle is the architectural foundation for DDD tactical patterns: it is the structure that keeps the domain layer pure, testable, and independently evolvable.

---

## The Dependency Rule

The single principle that underlies all three architectures:

> **Source code dependencies can only point inward. Nothing in an inner layer can know anything about an outer layer.**

```
         Outermost (most volatile, most likely to change)
         ┌──────────────────────────────────────────┐
         │  Frameworks & Drivers                     │
         │  (HTTP server, ORM, message broker SDK,   │
         │   AWS SDK, test harness)                  │
         │  ┌────────────────────────────────────┐   │
         │  │  Interface Adapters                 │   │
         │  │  (REST controllers, repository     │   │
         │  │   implementations, event consumers) │   │
         │  │  ┌──────────────────────────────┐  │   │
         │  │  │  Use Cases / Application     │  │   │
         │  │  │  Services                    │  │   │
         │  │  │  ┌──────────────────────┐   │  │   │
         │  │  │  │  Entities /          │   │  │   │
         │  │  │  │  Domain Model        │   │  │   │
         │  │  │  │  (most stable)       │   │  │   │
         │  │  │  └──────────────────────┘   │  │   │
         │  │  └──────────────────────────────┘  │   │
         │  └────────────────────────────────────┘   │
         └──────────────────────────────────────────┘
         Innermost (most stable, domain knowledge)

Dependencies: → inward only
              Outer layers know about inner layers
              Inner layers know NOTHING about outer layers
```

**Consequence**: the domain model can be tested without starting a database, launching an HTTP server, or connecting to a message broker. All infrastructure is injectable and replaceable.

---

## Hexagonal Architecture (Ports & Adapters)

Alistair Cockburn's original formulation uses a hexagon not because six sides matter, but to signal that an application has **multiple equivalent entry points and exit points**, not a single front-back axis.

### The Hexagon

```
                         ┌─────────────────────┐
                         │   Driving Adapters   │
                         │  (call INTO the app) │
  REST Controller ──────►│                      │
  CLI Command    ──────►│      ┌──────────┐    │
  Test Harness   ──────►│      │          │    │
  Event Consumer ──────►│      │  DOMAIN  │    │
                         │      │          │    │◄──── PostgreSQL Adapter
                         │      │ (no infra│    │◄──── Kafka Producer Adapter
                         │      │ imports) │    │◄──── S3 Adapter
                         │      │          │    │◄──── SMTP Adapter
                         │      └──────────┘    │
                         │                      │
                         │   Driven Adapters    │
                         │  (called BY the app) │
                         └─────────────────────┘
```

### Ports: Interfaces Defined by the Domain

A **Driving Port** is an interface the domain *exposes* for external actors to call. A **Driven Port** is an interface the domain *requires* to be implemented by infrastructure.

```python
# domain/ports/primary.py  — Driving Port (what the app offers)
from abc import ABC, abstractmethod

class SubmitOrderUseCase(ABC):
    @abstractmethod
    def execute(self, command: SubmitOrderCommand) -> OrderId:
        ...

# domain/ports/secondary.py  — Driven Ports (what the domain requires)
class OrderRepository(ABC):
    @abstractmethod
    def save(self, order: Order) -> None: ...
    
    @abstractmethod
    def find_by_id(self, order_id: OrderId) -> Optional[Order]: ...

class PaymentGateway(ABC):
    @abstractmethod
    def authorise(self, amount: Money, card_token: str) -> AuthorisationResult: ...

class EventPublisher(ABC):
    @abstractmethod
    def publish(self, event: DomainEvent) -> None: ...
```

### Domain Use Case (Application Service)

```python
# domain/use_cases/submit_order.py
class SubmitOrderService(SubmitOrderUseCase):
    """Application Service — orchestrates domain objects and driven ports"""
    
    def __init__(
        self,
        order_repo: OrderRepository,     # driven port — injected
        payment_gw: PaymentGateway,      # driven port — injected
        event_pub: EventPublisher,       # driven port — injected
    ):
        self._orders = order_repo
        self._payments = payment_gw
        self._events = event_pub
    
    def execute(self, command: SubmitOrderCommand) -> OrderId:
        order = self._orders.find_by_id(command.order_id)
        if not order:
            raise OrderNotFoundError(command.order_id)
        
        order.submit()  # domain logic — invariant enforcement on the aggregate
        
        auth = self._payments.authorise(order.total(), command.card_token)
        if not auth.is_approved:
            order.fail_payment(auth.decline_reason)
        
        self._orders.save(order)
        
        for event in order.pull_events():
            self._events.publish(event)
        
        return order.id
```

### Adapters: Infrastructure Implementations

```python
# adapters/primary/rest_handler.py  — Driving Adapter
from fastapi import APIRouter, Depends

router = APIRouter()

@router.post("/orders/{order_id}/submit")
async def submit_order(order_id: str, body: SubmitOrderRequest,
                        use_case: SubmitOrderUseCase = Depends()):
    # Adapter: translates HTTP request into domain command
    command = SubmitOrderCommand(
        order_id=OrderId(UUID(order_id)),
        card_token=body.payment_token
    )
    result_id = use_case.execute(command)
    return {"order_id": str(result_id.value)}

# adapters/secondary/postgres_order_repo.py  — Driven Adapter
class PostgreSQLOrderRepository(OrderRepository):
    def __init__(self, session: Session):
        self._session = session
    
    def save(self, order: Order) -> None:
        # Translate domain model to ORM model — the domain never sees SQLAlchemy
        orm_order = self._to_orm(order)
        self._session.merge(orm_order)
    
    def find_by_id(self, order_id: OrderId) -> Optional[Order]:
        row = self._session.get(OrderORM, str(order_id.value))
        return self._to_domain(row) if row else None
```

### Python Project Structure

```
payments-service/
├── domain/
│   ├── model/
│   │   ├── order.py              # Order aggregate
│   │   ├── value_objects.py      # Money, OrderId, CustomerId
│   │   └── events.py             # Domain events
│   ├── ports/
│   │   ├── primary.py            # Use case interfaces (driving)
│   │   └── secondary.py         # Repository, gateway interfaces (driven)
│   └── use_cases/
│       ├── submit_order.py       # Application service
│       └── cancel_order.py
├── adapters/
│   ├── primary/
│   │   ├── rest_handler.py       # FastAPI router
│   │   ├── lambda_handler.py     # AWS Lambda driving adapter
│   │   └── sqs_consumer.py      # SQS event driving adapter
│   └── secondary/
│       ├── postgres_repo.py      # SQLAlchemy repository implementation
│       ├── stripe_gateway.py     # Stripe payment gateway adapter
│       └── sns_publisher.py      # SNS event publisher adapter
└── config/
    └── container.py              # Dependency injection wiring
```

**Key**: the `domain/` package has **zero imports** from `adapters/`, FastAPI, SQLAlchemy, boto3, or any external library. The domain layer is a pure Python module with no infrastructure dependencies.

---

## Clean Architecture (Robert C. Martin)

Clean Architecture uses four concentric rings. The Dependency Rule is identical to Hexagonal:

```
┌──────────────────────────────────────────────────────┐
│  Frameworks & Drivers (Web, DB, External services)   │
│  ┌────────────────────────────────────────────────┐  │
│  │  Interface Adapters (Controllers, Presenters,  │  │
│  │  Gateways, Repository implementations)         │  │
│  │  ┌──────────────────────────────────────────┐  │  │
│  │  │  Use Cases (Application Business Rules)  │  │  │
│  │  │  ┌────────────────────────────────────┐  │  │  │
│  │  │  │  Entities (Enterprise Business     │  │  │  │
│  │  │  │  Rules — Aggregates, Value Objects) │  │  │  │
│  │  │  └────────────────────────────────────┘  │  │  │
│  │  └──────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────┘
```

**The Plugin Architecture**: The Entities ring doesn't know about Use Cases. Use Cases don't know about Controllers. The database is a plugin that can be swapped. The HTTP framework is a plugin. Tests can run against the domain without any infrastructure.

**Martin's key insight**: "The web is a delivery mechanism, not your application." The application is the domain and the use cases. FastAPI, Lambda handlers, SQS consumers — all are delivery mechanisms that call into the application.

---

## Onion Architecture (Jeffrey Palermo)

Onion Architecture expresses the same Dependency Rule with a slightly different layer vocabulary:

```
Domain Model (innermost — Entities, Value Objects, Aggregates)
  ↑
Domain Services (stateless, cross-aggregate logic)
  ↑
Application Services (use cases — orchestration layer)
  ↑
Infrastructure (Repository implementations, HTTP adapters, message brokers)
```

The practical difference from Clean Architecture is minor — Onion is more aligned with DDD's own layer naming. Use Onion terminology when the audience is DDD-fluent.

---

## Architecture Comparison

| Dimension | Hexagonal | Clean Architecture | Traditional N-tier |
|---|---|---|---|
| **Core idea** | Ports & Adapters | Concentric rings | Controller → Service → Repository |
| **Dependency direction** | Inward only | Inward only | Top-down (Controller knows DB) |
| **Domain purity** | Full — domain has no infra imports | Full | None — service imports ORM |
| **Testability** | Domain tests: no infra needed | Domain tests: no infra needed | Unit tests require mocking |
| **Swappability** | Any adapter can be replaced | Any outer ring can be replaced | Database and framework are baked in |
| **Complexity** | Medium — more files, more interfaces | Medium | Low — fewer abstractions |
| **When to use** | DDD Core Domain; long-lived services | Same as Hexagonal | Simple CRUD; short-lived scripts |

---

## AWS Deployment: The Adapter Advantage

The hexagonal architecture's killer property in cloud deployments: the **same domain logic runs on multiple AWS compute surfaces without change**.

```
Domain Logic (SubmitOrderService) — unchanged

├── Lambda Handler (adapter):  handler(event, ctx) → use_case.execute(...)
├── ECS FastAPI (adapter):     @router.post("/orders") → use_case.execute(...)
├── SQS Consumer (adapter):    for msg in messages: → use_case.execute(...)
└── Step Functions (adapter):  def lambda_handler → use_case.execute(...)
```

The compute surface is a plug-in choice. The domain logic is the stable core.

**Testing**: domain tests run with in-memory adapters (fake repository, fake payment gateway) in milliseconds. No `moto`, no Docker, no test database required for domain tests.

```python
def test_submit_order_raises_event():
    # All dependencies are in-memory fakes
    repo = InMemoryOrderRepository()
    gateway = FakePaymentGateway(should_approve=True)
    publisher = InMemoryEventPublisher()
    
    service = SubmitOrderService(repo, gateway, publisher)
    order_id = service.execute(SubmitOrderCommand(order_id=..., card_token=...))
    
    assert publisher.events[-1] == OrderSubmitted(order_id=order_id, ...)
```

---

## Best Practices

1. **Zero infrastructure imports in the domain layer** — if you see `import boto3` or `from sqlalchemy` in `domain/`, it is a violation
2. **Define ports (interfaces) in the domain layer** — the domain specifies what it needs; adapters implement it
3. **Application Services are thin** — orchestrate domain objects and ports; contain no business logic; have no `if/else` based on domain rules
4. **One Use Case per Application Service** — `SubmitOrderService`, `CancelOrderService`, not a monolithic `OrderService`
5. **Fake adapters for domain tests** — fast, no infrastructure setup; integration tests cover adapter correctness separately
6. **Dependency injection at the composition root** — wire adapters to ports at startup; the domain layer never instantiates its own dependencies
7. **Keep adapters thin** — adapters translate between protocol and domain; they do not contain business logic

---

## Checkpoint — The Dependency Rule Test

<details>
<summary>A driven port in `domain/ports/secondary.py` returns an `S3Object` imported from boto3 so the adapter can hand back a presigned URL. What broke, and what should the port return?</summary>

The domain now compiles against an infrastructure SDK, so the Dependency Rule is broken at the place that is hardest to review: a type annotation. Domain tests need boto3 installed, and every future adapter must produce the same SDK type. Return a domain value object instead, such as `UploadTarget` with a URL and an expiry, built inside the adapter. The SDK stays behind the port and the domain package keeps zero infrastructure imports.

</details>

<details>
<summary>The team estimates six weeks for a Postgres-to-DynamoDB migration because "the database is everywhere". What does the estimate look like in a hexagonal service, and which part can still be large?</summary>

The replacement is one driven adapter: `PostgreSQLOrderRepository` becomes `DynamoDBOrderRepository`, while the domain model, application services, and driving adapters stay untouched. What can still be large is the port contract. If the domain relies on ad-hoc queries such as find-by-customer-and-status, DynamoDB forces an access-pattern decision, and that is a domain conversation rather than a rewrite. Leaky ports are cheaper to migrate than leaky domains, but they are not free.

</details>

<details>
<summary>An application service holds 20 lines of if/else that select a payment provider by currency and amount. Where does that logic belong?</summary>

It is a business rule, so it belongs in the domain, as a domain service or policy object, and the application service should call it. Best practice 3 keeps application services free of domain `if/else`; the only selection that belongs outside the domain is which adapter instance to construct, and that happens at the composition root. The trade-off is one more indirection for a rule that moves with commercial terms, which is the kind of rule most likely to change. Provider SDK calls and credentials stay in the adapter.

</details>

---

## Interview Simulator

### Q1. "How do you keep a domain model testable when the real dependencies are a database and a payment provider?"

<details>
<summary>Model answer</summary>

Define ports in the domain as abstract classes, then inject in-memory fakes for the repository, gateway, and publisher in tests. The domain test asserts on the event the aggregate emits, not on SQL, so it runs in milliseconds with no Docker and no test database. The real adapters are covered separately by integration tests, which is where the mocking should live.

</details>

**What earns the point:** fakes at the port boundary, and a separate integration-test layer for adapters.

### Q2. "We are moving this service from ECS to Lambda next quarter. How much of it changes?"

<details>
<summary>Model answer</summary>

Only the driving adapter. The Lambda handler translates the event into a command and calls the same use case the FastAPI router calls, so the domain and the application services are unchanged. The real work sits in the entry-point shape: payload parsing, cold start, and the timeout budget. The compute surface is a plug-in choice, which is the property the architecture was bought for.

</details>

**What earns the point:** naming the adapter as the only change, and the operational work that remains.

### Q3. "Why not put the repository interface in the infrastructure package so other teams can reuse it?"

<details>
<summary>Model answer</summary>

Because the domain is the consumer, so the interface belongs to the domain. Moving it outward forces the domain to import infrastructure in order to type-hint its own dependency, which inverts the arrow the whole structure exists to protect. Reuse is a weak argument here: adapters depend on ports, never the reverse.

</details>

**What earns the point:** the direction of the dependency, not the directory layout.

### Q4. "A reviewer says four layers and ports are over-engineering for a three-endpoint service. When is the reviewer right?"

<details>
<summary>Model answer</summary>

The reviewer is right when the domain has no invariants worth protecting and no infrastructure that will change. The comparison table applies: simple CRUD and short-lived scripts get fewer abstractions and lower complexity from a traditional N-tier layout. Hexagonal structure pays when rules must be enforced, when a store will be swapped, or when the same logic must run on several compute surfaces. If none of those hold, the ports are pure cost.

</details>

**What earns the point:** a condition for when the abstraction pays, not a defence of it by default.

---

## Flashcards

<details>
<summary>What is the Dependency Rule?</summary>

Source code dependencies point inward only. No inner layer knows anything about an outer layer.
</details>

<details>
<summary>What is the difference between a driving port and a driven port?</summary>

A driving port is an interface the domain exposes for external actors to call. A driven port is an interface the domain requires infrastructure to implement.
</details>

<details>
<summary>Name three driving adapters from the reference structure.</summary>

The FastAPI router, the Lambda handler, and the SQS consumer. Each translates a protocol into a domain command.
</details>

<details>
<summary>Why is the shape a hexagon rather than a stack?</summary>

To signal multiple equivalent entry points and exit points. There is no single front-back axis.
</details>

<details>
<summary>What happens at the composition root?</summary>

Adapters are wired to ports at startup, for example in `config/container.py`. The domain never instantiates its own dependencies.
</details>

<details>
<summary>What runs the domain tests, and what do they cost?</summary>

In-memory fakes for the repository, gateway, and publisher. They run in milliseconds with no moto, no Docker, and no test database.
</details>

<details>
<summary>Who proposed Hexagonal, Onion, and Clean Architecture, and when?</summary>

Cockburn in 2005, Palermo in 2008, and Martin in 2017. All three encode the same insight.
</details>

<details>
<summary>What actually differs between Clean and Onion?</summary>

Vocabulary and ring count, not direction. Onion aligns more closely with DDD layer naming, so use it with a DDD-fluent audience.
</details>

<details>
<summary>What is the quickest leak test for a domain package?</summary>

Search for `import boto3` or `from sqlalchemy` under `domain/`. Either one is a violation.
</details>

<details>
<summary>How much of the service changes when Postgres becomes DynamoDB?</summary>

One adapter: the repository implementation. The domain, the use cases, and the driving adapters are untouched.
</details>

---

## One-Minute Recall

1. Which direction do source dependencies point?
2. Which layer is the most stable?
3. Which four compute surfaces run the same use case in the deployment example?
4. What replaces `PostgreSQLOrderRepository` after the swap?
5. What runs the domain tests, and how fast are they?

<details>
<summary>Answers</summary>

1. Inward, toward the domain; inner layers know nothing about outer layers. 2. The domain model, which is why infrastructure is treated as a plugin. 3. The Lambda handler, the ECS FastAPI router, the SQS consumer, and Step Functions. 4. Nothing except that adapter changes, because the port contract holds. 5. In-memory fakes for repository, gateway, and publisher, running in milliseconds without Docker or a test database.

</details>

---

## Teach-Back Challenge

Explain to a staff engineer reviewing a pull request why `session.commit()` inside an application service is a design defect rather than a style preference.

<details>
<summary>Model answer</summary>

The service now knows SQLAlchemy, so the Dependency Rule is broken and the use case cannot run without a database session. That removes the property the structure was bought for: application tests that run in milliseconds against fakes. A transaction boundary is an infrastructure policy, so the commit belongs in the adapter or behind a port the domain owns.

The fix costs one indirection and buys back the test suite. Without it, every new use case reintroduces the same import and the leak spreads one service at a time.

</details>

---

### Confidence Check

- [ ] 1 — I recognize the layers and can state the Dependency Rule
- [ ] 2 — I can tell a driving port from a driven port in code I have written
- [ ] 3 — I can lay out domain, adapters, and composition root for a new service
- [ ] 4 — I can defend the boundary when an SDK type tries to enter the domain
- [ ] 5 — I can argue when the structure is not worth its cost

---

## FAANG Interview Points

**"How do you structure a service so the domain logic is testable?"**: Hexagonal Architecture. The domain and application services are pure Python — no framework imports, no database imports. They depend only on port interfaces (abstract classes). In tests, I inject in-memory fakes for the repositories and gateways. Domain tests run in milliseconds with no infrastructure. Integration tests then cover the real adapters. The Dependency Rule ensures the domain can never accidentally call a real database.

**"If we switch from Postgres to DynamoDB, how much of the service do we need to rewrite?"**: With Hexagonal Architecture: only the `PostgreSQLOrderRepository` adapter is replaced with a `DynamoDBOrderRepository` adapter. The domain model, application services, and other adapters are untouched. Without it: the database is wired into every service layer, and the migration touches every file.

**"How does Hexagonal Architecture relate to DDD?"**: They are complementary. DDD defines *what* the domain model looks like (Aggregates, Value Objects, Domain Events). Hexagonal Architecture defines *where* it lives (the domain layer, isolated from infrastructure). Without hexagonal structure, DDD domain models gradually accumulate framework imports and infrastructure concerns. With it, the domain layer stays pure and the Dependency Rule enforces the separation automatically.

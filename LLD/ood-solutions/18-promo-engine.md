# LLD: Promotion Engine

> Companion to [HLD: Promotions Management System](../../HLD/designs/promo-management.md). This document is the implementation-level design: the class model, the rule tree, the evaluator, the budget aggregate, the schema, and the tests.

**Scope:** promotion definition → rule evaluation → discount computation → reservation → ledger<br>
**Stack:** Java 21, PostgreSQL, Redis, Kafka<br>
**Patterns:** Strategy, Specification/Composite, State, Chain of Responsibility, Observer, Repository, Factory

---

## 1. Requirements

### Functional

| # | Requirement |
|---|---|
| F1 | Define a promotion with scope, audience, conditions, benefit, budget, schedule, and stacking policy |
| F2 | Version every edit; only an approved version may be published |
| F3 | Evaluate a cart and return eligible promotions with a deterministic discount |
| F4 | Support percentage, fixed amount, free shipping, buy-X-get-Y, and tiered benefits |
| F5 | Enforce total, per-day, and per-user limits exactly |
| F6 | Reserve budget at checkout, commit on payment, release on failure |
| F7 | Record every redemption immutably with the rule version |
| F8 | Reverse redemptions on cancellation and refund |

### Non-Functional

| # | Requirement | Target |
|---|---|---|
| NF1 | Evaluation | p99 < 50 ms for a 20-line cart |
| NF2 | Reservation | p99 < 20 ms |
| NF3 | Determinism | Same inputs and version produce the same quote |
| NF4 | Overspend | Zero above the configured budget |
| NF5 | Duplicate redemption | Zero per `(promotion, order)` |
| NF6 | Extensibility | A new benefit type requires no change to the evaluator |

### Out of scope

Ad auction mechanics, affiliate attribution, loyalty accrual, and the marketing UI.

---

## 2. Domain Model

```mermaid
classDiagram
    class Promotion {
        -PromotionId id
        -PromotionStatus status
        -int currentVersion
        -Schedule schedule
        -StackingPolicy stacking
        +PromotionVersion publish(Version)
        +void pause(Reason, Actor)
        +boolean isActive(Instant now)
    }

    class PromotionVersion {
        -int version
        -List~Rule~ rules
        -Budget budget
        -Audience audience
        -Instant approvedAt
        +boolean isImmutable()
    }

    class Rule {
        -RuleId id
        -Condition condition
        -Benefit benefit
        -int priority
        -String exclusivityGroup
        +boolean matches(CartContext ctx)
        +Discount compute(DiscountContext ctx)
    }

    class Condition {
        <<interface>>
        +boolean test(CartContext ctx)
    }

    class Benefit {
        <<interface>>
        +Discount compute(DiscountContext ctx)
    }

    class StackingPolicy {
        -String group
        -boolean stackable
        -int priority
        -int applicationOrder
        -int maxStack
    }

    class BudgetAccount {
        -PromotionId promotionId
        -int shard
        -Money total
        -Money committed
        -Money reserved
        +Reservation reserve(Money, String key)
        +void commit(ReservationId)
        +void release(ReservationId, String reason)
    }

    class Quote {
        -QuoteId id
        -Money subtotal
        -Money discount
        -Instant expiresAt
        -int artifactVersion
        -List~AppliedPromotion~ applied
        -List~RejectedPromotion~ rejected
    }

    class Redemption {
        -RedemptionId id
        -PromotionId promotionId
        -int ruleVersion
        -OrderId orderId
        -Money amount
        -RedemptionState state
        +void commit()
        +void release(String reason)
    }

    Promotion "1" *-- "*" PromotionVersion
    PromotionVersion "1" *-- "*" Rule
    Rule --> Condition
    Rule --> Benefit
    PromotionVersion --> StackingPolicy
    Promotion *-- BudgetAccount
    Quote "1" --> "*" Redemption : creates
    Redemption --> BudgetAccount
```

### Value objects

```java
public record Money(long amountMinor, Currency currency) implements Comparable<Money> {
    public Money {
        Objects.requireNonNull(currency);
    }

    public Money plus(Money other) {
        requireSameCurrency(other);
        return new Money(amountMinor + other.amountMinor, currency);
    }

    public Money minus(Money other) {
        requireSameCurrency(other);
        return new Money(amountMinor - other.amountMinor, currency);
    }

    public Money min(Money other) {
        return compareTo(other) <= 0 ? this : other;
    }

    public Money percent(int pct) {
        return new Money(Math.round(amountMinor * pct / 100.0), currency);
    }

    public Money multiply(int quantity) {
        return new Money(Math.multiplyExact(amountMinor, quantity), currency);
    }

    public static Money zero(Currency currency) {
        return new Money(0, currency);
    }

    public boolean isNegative() {
        return amountMinor < 0;
    }

    private void requireSameCurrency(Money other) {
        if (!currency.equals(other.currency)) {
            throw new IllegalArgumentException("currency mismatch");
        }
    }

    @Override
    public int compareTo(Money other) {
        requireSameCurrency(other);
        return Long.compare(amountMinor, other.amountMinor);
    }
}
```

> [!WARNING]
> Never use `double` or `float` for money. `0.1 + 0.2` is not `0.3`, and a promotion engine performs thousands of additions per second. Minor units plus an explicit currency are the only safe representation.

### Enumerations

```java
public enum PromotionStatus {
    DRAFT, PENDING_APPROVAL, APPROVED, SCHEDULED,
    ACTIVE, PAUSED, ENDED, SETTLED, ARCHIVED,
    REJECTED, CANCELLED
}

public enum RedemptionState {
    RESERVED, COMMITTED, RELEASED, REVERSED
}

public enum DiscountReason {
    PERCENTAGE, FIXED_AMOUNT, FREE_SHIPPING, BUY_X_GET_Y, TIERED, NONE
}
```

---

## 3. The Rule Tree

A rule is a **condition** plus a **benefit**. Conditions compose; benefits are strategies.

```mermaid
classDiagram
    class Condition {
        <<interface>>
        +boolean test(CartContext ctx)
        +Condition and(Condition other)
        +Condition or(Condition other)
    }

    class AndCondition {
        -List~Condition~ children
        +boolean test(CartContext ctx)
    }

    class OrCondition {
        -List~Condition~ children
        +boolean test(CartContext ctx)
    }

    class NotCondition {
        -Condition inner
        +boolean test(CartContext ctx)
    }

    class CartTotalCondition {
        -Money minimum
        +boolean test(CartContext ctx)
    }

    class CategoryCondition {
        -Set~CategoryId~ categories
        +boolean test(CartContext ctx)
    }

    class FirstPurchaseCondition {
        +boolean test(CartContext ctx)
    }

    class SegmentCondition {
        -Set~SegmentId~ segments
        +boolean test(CartContext ctx)
    }

    class TimeWindowCondition {
        -Instant from
        -Instant to
        +boolean test(CartContext ctx)
    }

    Condition <|.. AndCondition
    Condition <|.. OrCondition
    Condition <|.. NotCondition
    Condition <|.. CartTotalCondition
    Condition <|.. CategoryCondition
    Condition <|.. FirstPurchaseCondition
    Condition <|.. SegmentCondition
    Condition <|.. TimeWindowCondition
    AndCondition o-- "*" Condition
    OrCondition o-- "*" Condition
    NotCondition --> Condition
```

```java
public interface Condition {
    boolean test(CartContext context);

    default Condition and(Condition other) {
        return new AndCondition(List.of(this, other));
    }

    default Condition or(Condition other) {
        return new OrCondition(List.of(this, other));
    }

    default Condition negate() {
        return new NotCondition(this);
    }
}

public final class AndCondition implements Condition {
    private final List<Condition> children;

    public AndCondition(List<Condition> children) {
        this.children = List.copyOf(children);
    }

    @Override
    public boolean test(CartContext context) {
        for (Condition child : children) {
            if (!child.test(context)) {
                return false;   // short-circuit
            }
        }
        return true;
    }
}
```

**Short-circuiting is a performance requirement, not a style choice.** A cart-total check is a field read; a first-purchase check is a cache lookup. Ordering the cheap conditions first cuts the expensive calls for most carts.

### The benefit hierarchy

```java
public interface Benefit {
    Discount compute(DiscountContext context);
}

public record Discount(Money amount, DiscountReason reason, String detail) {
    public Discount {
        if (amount.isNegative()) {
            throw new IllegalArgumentException("discount cannot be negative");
        }
    }

    public static Discount zero(Currency currency) {
        return new Discount(Money.zero(currency), DiscountReason.NONE, "none");
    }
}

public final class PercentageBenefit implements Benefit {
    private final int percent;
    private final Money cap;

    @Override
    public Discount compute(DiscountContext context) {
        Money raw = context.running().percent(percent).min(cap);
        return new Discount(raw, DiscountReason.PERCENTAGE,
                percent + "% off, capped at " + cap);
    }
}

public final class FixedAmountBenefit implements Benefit {
    private final Money amount;

    @Override
    public Discount compute(DiscountContext context) {
        return new Discount(amount.min(context.running()),
                DiscountReason.FIXED_AMOUNT, amount.toString());
    }
}

public final class FreeShippingBenefit implements Benefit {
    @Override
    public Discount compute(DiscountContext context) {
        if (!context.hasShipping()) {
            return new Discount(Money.zero(context.currency()),
                    DiscountReason.FREE_SHIPPING, "no shipping to discount");
        }
        return new Discount(context.shippingCost(),
                DiscountReason.FREE_SHIPPING, "shipping waived");
    }
}

public final class BuyXGetYBenefit implements Benefit {
    private final int buyQuantity;
    private final int freeQuantity;

    @Override
    public Discount compute(DiscountContext context) {
        int groups = context.totalQuantity() / (buyQuantity + freeQuantity);
        int freeUnits = groups * freeQuantity;
        if (freeUnits == 0) {
            return new Discount(Money.zero(context.currency()),
                    DiscountReason.BUY_X_GET_Y, "not enough units");
        }
        Money unit = context.cheapestUnitPrice();
        return new Discount(unit.multiply(freeUnits),
                DiscountReason.BUY_X_GET_Y, freeUnits + " free units");
    }
}
```

> [!IMPORTANT]
> Every benefit must clamp to the running amount. A `$50` coupon on a `$30` cart yields `$30`, never a negative total and never store credit. The clamp lives in the benefit, and it is tested as an invariant.

---

## 4. The Evaluator

The evaluator is a pure pipeline. It reads a compiled artifact, evaluates, and returns a quote. It never writes.

```java
public final class QuoteService {

    private final ArtifactProvider artifacts;
    private final CandidateFinder candidates;
    private final EligibilityPipeline eligibility;
    private final StackingResolver stacking;
    private final Clock clock;

    public Quote quote(CartContext cart, QuoteRequest request) {
        Artifact artifact = artifacts.current();

        List<Promotion> candidatesForCart =
                candidates.find(artifact, cart, request.couponCode());

        List<Promotion> eligible = eligibility.filter(candidatesForCart, cart);

        StackingResult result = stacking.resolve(eligible, cart);

        return Quote.builder()
                .quoteId(QuoteId.random())
                .subtotal(cart.subtotal())
                .discount(result.totalDiscount())
                .applied(result.applied())
                .rejected(result.rejected())
                .artifactVersion(artifact.version())
                .issuedAt(clock.instant())
                .expiresAt(clock.instant().plus(Duration.ofMinutes(15)))
                .build();
    }
}
```

### Eligibility as a chain

```java
public interface EligibilityFilter {
    boolean test(Promotion promotion, CartContext cart);
}

public final class EligibilityPipeline {
    private final List<EligibilityFilter> filters;

    public List<Promotion> filter(List<Promotion> candidates, CartContext cart) {
        List<Promotion> survivors = new ArrayList<>(candidates.size());
        for (Promotion promotion : candidates) {
            if (passesAll(promotion, cart)) {
                survivors.add(promotion);
            }
        }
        return survivors;
    }

    private boolean passesAll(Promotion promotion, CartContext cart) {
        for (EligibilityFilter filter : filters) {
            if (!filter.test(promotion, cart)) {
                return false;
            }
        }
        return true;
    }
}
```

The default chain, in cost order:

| Order | Filter | Cost | Why first |
|---:|---|---|---|
| 1 | `StatusFilter` | field read | Cheapest possible rejection |
| 2 | `ScheduleFilter` | field read | Inactive promotions dominate the candidate set |
| 3 | `ScopeFilter` | set lookup | Removes promos that cannot touch the cart |
| 4 | `AudienceFilter` | cached segment | Per-customer, but cached |
| 5 | `ConditionFilter` | rule tree | The expensive one |
| 6 | `UsageFilter` | Redis read | Per-user limits, last |

> [!NOTE]
> Ordering filters by cost is not micro-optimization. At 20K evaluations per second on carts that are mostly ineligible, cutting the expensive checks for 95% of candidates is the difference between a 5 ms and a 50 ms p99.

---

## 5. Stacking

```java
public final class StackingResolver {

    public StackingResult resolve(List<Promotion> eligible, CartContext cart) {
        Map<String, List<Promotion>> byGroup = groupByExclusivity(eligible);

        List<List<Promotion>> combinations = combinations(byGroup, MAX_STACK);

        StackingResult best = StackingResult.empty();
        for (List<Promotion> combo : combinations) {
            StackingResult candidate = applyInOrder(combo, cart);
            if (candidate.isBetterThan(best)) {
                best = candidate;
            }
        }
        return best;
    }

    private StackingResult applyInOrder(List<Promotion> combo, CartContext cart) {
        List<Promotion> ordered = combo.stream()
                .sorted(Comparator
                        .comparingInt((Promotion p) -> p.stacking().applicationOrder())
                        .thenComparingInt(p -> p.stacking().priority())
                        .thenComparing(p -> p.id().value()))
                .toList();

        Money running = cart.subtotal();
        List<AppliedPromotion> applied = new ArrayList<>();

        for (Promotion promotion : ordered) {
            Discount discount = promotion.rules().stream()
                    .filter(rule -> rule.matches(cart))
                    .map(rule -> rule.compute(new DiscountContext(cart, running)))
                    .max(Comparator.comparing(Discount::amount))
                    .orElseGet(() -> Discount.zero(cart.currency()));

            Money amount = discount.amount().min(running);
            if (amount.amountMinor() == 0) {
                continue;
            }
            applied.add(new AppliedPromotion(promotion.id(),
                    promotion.currentVersion(), amount, discount.reason()));
            running = running.minus(amount);
        }
        return new StackingResult(applied, cart.subtotal().minus(running));
    }
}
```

**Combination bounds.** With at most 5 exclusivity groups and a max stack of 3, the search space is `C(5,3) = 10` sets. The resolver also caps the eligible list at 20 promotions before grouping; anything beyond that is a data error, not a legitimate campaign.

**Tie-break order:**

```text
1. Highest customer discount
2. Lowest company cost (the discount itself, so this is usually tied)
3. Highest priority
4. Lexicographically smallest promotion ID
```

Step 4 is what makes the result reproducible across JVM runs and evaluator instances.

---

## 6. Budget and Reservation

```java
public interface BudgetAccount {
    Reservation reserve(Money amount, IdempotencyKey key);
    void commit(ReservationId id, OrderId order);
    void release(ReservationId id, ReleaseReason reason);
}
```

### Redis implementation

```java
public final class RedisBudgetAccount implements BudgetAccount {

    private final RedissonClient redis;
    private final ShardSelector shards;

    @Override
    public Reservation reserve(Money amount, IdempotencyKey key) {
        String reservationId = "rsv_" + key.value();

        List<Object> reply = redis.getScript(RESERVE_LUA)
                .eval(ReturnType.MULTI,
                        List.of(budgetKey(), reservationKey(reservationId)),
                        List.of(reservationId,
                                Long.toString(amount.amountMinor()),
                                Long.toString(ttlSeconds())));

        if (reply.get(0) instanceof String error) {
            throw new BudgetExhaustedException(error);
        }
        return Reservation.of(reservationId, amount, ttlSeconds());
    }
}
```

```lua
-- KEYS[1] budget hash: total, committed, reserved
-- KEYS[2] reservation hash
-- ARGV[1] reservation id, ARGV[2] amount, ARGV[3] ttl seconds
if redis.call('EXISTS', KEYS[2]) == 1 then
  return {1, 'REPLAY'}
end

local total     = tonumber(redis.call('HGET', KEYS[1], 'total'))
local committed = tonumber(redis.call('HGET', KEYS[1], 'committed'))
local reserved  = tonumber(redis.call('HGET', KEYS[1], 'reserved'))
local amount    = tonumber(ARGV[2])
local available = total - committed - reserved

if available < amount then
  return {0, 'BUDGET_EXHAUSTED:' .. available}
end

redis.call('HINCRBY', KEYS[1], 'reserved', amount)
redis.call('HSET', KEYS[2], 'amount', amount, 'state', 'RESERVED')
redis.call('EXPIRE', KEYS[2], ARGV[3])
return {1, available - amount}
```

```java
public record Reservation(String id, Money amount, RedemptionState state,
                          Instant expiresAt) {
    public static Reservation of(String id, Money amount, long ttlSeconds) {
        return new Reservation(id, amount, RedemptionState.RESERVED,
                Instant.now().plusSeconds(ttlSeconds));
    }
}
```

### Idempotency

Reservation identity is derived from the caller's key, which is the order ID:

```text
reservationId = "rsv_" + orderId
```

A retried `reserve` returns the existing reservation instead of creating a second one. The same idea applies to commit and release: both are state transitions guarded by the current state in the reservation hash.

| Call | Allowed from state | Result |
|---|---|---|
| `reserve` | none | Creates `RESERVED` |
| `reserve` (repeat) | `RESERVED` | Returns the same reservation |
| `commit` | `RESERVED` | `COMMITTED`, moves reserved → committed |
| `commit` (repeat) | `COMMITTED` | No-op, returns success |
| `release` | `RESERVED` | `RELEASED`, reserved → available |
| `release` (repeat) | `RELEASED` | No-op |
| `commit` | `RELEASED` | `409`, the reservation expired |

> [!CAUTION]
> The reservation TTL must be longer than the slowest payment flow. A 15-minute TTL against a payment p99 of 800 ms is safe; a 60-second TTL will expire reservations during provider incidents and create "discount disappeared" tickets.

### Per-user limits

```text
usage:{promotion_id}:{user_id}   counter, TTL = campaign end
coupon:{code}                    "SET NX" for single-use codes
coupon:{code}:{user_id}          counter for multi-use codes
```

The per-user increment happens in the same script as the reservation, so a customer cannot exceed the limit by racing two checkouts.

---

## 7. Persistence

```sql
CREATE TABLE promotions (
    promotion_id   UUID PRIMARY KEY,
    status         TEXT NOT NULL,
    current_version INT NOT NULL DEFAULT 0,
    created_by     UUID NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE promotion_versions (
    promotion_id   UUID NOT NULL REFERENCES promotions(promotion_id),
    version        INT NOT NULL,
    rules          JSONB NOT NULL,
    schedule       JSONB NOT NULL,
    stacking       JSONB NOT NULL,
    budget_minor   BIGINT NOT NULL,
    currency       CHAR(3) NOT NULL,
    approved_by    UUID,
    approved_at    TIMESTAMPTZ,
    published_at   TIMESTAMPTZ,
    PRIMARY KEY (promotion_id, version)
);

CREATE TABLE approvals (
    promotion_id   UUID NOT NULL,
    version        INT NOT NULL,
    actor_id       UUID NOT NULL,
    decision       TEXT NOT NULL,    -- APPROVED | REJECTED
    comment        TEXT,
    decided_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (promotion_id, version, actor_id)
);

CREATE TABLE redemptions (
    redemption_id  UUID PRIMARY KEY,
    promotion_id   UUID NOT NULL,
    rule_version   INT NOT NULL,
    order_id       UUID NOT NULL,
    customer_id    UUID NOT NULL,
    amount_minor   BIGINT NOT NULL,
    currency       CHAR(3) NOT NULL,
    state          TEXT NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (promotion_id, order_id)
);

CREATE TABLE ledger_entries (
    entry_id       BIGSERIAL PRIMARY KEY,
    redemption_id  UUID NOT NULL,
    promotion_id   UUID NOT NULL,
    entry_type     TEXT NOT NULL,    -- RESERVED | COMMITTED | RELEASED | REVERSED
    amount_minor   BIGINT NOT NULL,
    occurred_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_ledger_promotion_time
    ON ledger_entries (promotion_id, occurred_at);
CREATE INDEX idx_redemptions_order
    ON redemptions (order_id);
```

**Why `UNIQUE (promotion_id, order_id)`.** It is the durable backstop for double redemption. Redis can lose a key; the unique constraint cannot be raced. The insert failure is caught and translated to `ALREADY_REDEEMED`.

**Why JSONB for rules.** The rule tree evolves faster than the schema. The compiled artifact is the performance-critical form; the JSONB row is the authoring and audit form. Both are versioned together.

---

## 8. APIs

```http
POST /v1/promotions                       create draft
POST /v1/promotions/{id}/versions         add a version
POST /v1/promotions/{id}/submit           submit for approval
POST /v1/promotions/{id}/approve          approve or reject
POST /v1/promotions/{id}/publish          compile and publish
POST /v1/promotions/{id}/pause            pause
POST /v1/promotions/{id}/resume           resume
POST /v1/promotions/{id}/disable          kill switch
GET  /v1/promotions/{id}                  read with version history

POST /v1/promotions/quote                 evaluate a cart
POST /internal/redemptions/reserve        hold budget and usage
POST /internal/redemptions/{id}/commit    finalize
POST /internal/redemptions/{id}/release   return budget
```

### Quote request and response

```json
{
  "cart": {
    "customer_id": "usr_123",
    "currency": "USD",
    "lines": [
      { "sku": "SKU-1", "category": "electronics", "seller_id": "slr_9",
        "unit_price_minor": 4999, "qty": 2 }
    ]
  },
  "channel": "web",
  "coupon_code": "SAVE15",
  "cart_version": 7
}
```

```json
{
  "quote_id": "qte_01J8...",
  "subtotal_minor": 9998,
  "discount_minor": 1499,
  "total_minor": 8499,
  "applied": [
    { "promotion_id": "prm_01J8...", "rule_version": 3,
      "amount_minor": 1499, "reason": "PERCENTAGE" }
  ],
  "rejected": [
    { "promotion_id": "prm_02J8...", "reason": "MIN_CART_NOT_MET" }
  ],
  "artifact_version": 1042,
  "expires_at": "2026-12-07T10:10:00Z"
}
```

### Error contract

| Code | Meaning |
|---|---|
| `409 QUOTE_EXPIRED` | Quote TTL elapsed |
| `409 QUOTE_MISMATCH` | `cart_version` changed |
| `409 ALREADY_REDEEMED` | Unique constraint hit |
| `422 BUDGET_EXHAUSTED` | Shard has no available budget |
| `422 INELIGIBLE` | Conditions no longer hold |
| `423 PROMOTION_PAUSED` | Kill switch or risk pause |
| `503 BUDGET_UNAVAILABLE` | Counter store unreachable |

---

## 9. Concurrency and Idempotency

| Operation | Race | Control |
|---|---|---|
| Budget reserve | Two checkouts take the last dollar | Atomic Lua over `total − committed − reserved` |
| Coupon single-use | Two customers redeem one code | `SET NX` plus unique constraint |
| Per-user limit | Two tabs exceed the limit | Counter increment in the reservation script |
| Commit vs release | Payment success races a timeout | State transition is conditional; first wins |
| Publish | Two edits publish at once | Optimistic version check on `promotions.current_version` |
| Quote vs cart change | Cart edits during checkout | `cart_version` compared at reserve |
| Artifact load | Half-updated rules | Manifest version is atomic; artifact immutable |

**The publish race:**

```sql
UPDATE promotions
SET current_version = :newVersion, status = 'ACTIVE'
WHERE promotion_id = :id AND current_version = :expectedVersion;
```

Zero rows updated means another editor won; the caller re-reads and retries. No lock is held across the compile step.

---

## 10. Patterns and SOLID

| Pattern | Where | Why |
|---|---|---|
| **Strategy** | `Benefit` implementations | New discount types without touching the evaluator |
| **Specification / Composite** | `Condition` tree | Business rules compose with `and`, `or`, `not` |
| **Chain of Responsibility** | `EligibilityPipeline` | Ordered, short-circuiting filters |
| **State** | `PromotionStatus`, `RedemptionState` | Illegal transitions rejected in one place |
| **Observer** | Domain events on publish, redeem, reverse | Decouples settlement and analytics |
| **Repository** | `PromotionRepository`, `RedemptionRepository` | Domain independent of storage |
| **Factory** | `RuleCompiler` | Builds a validated artifact from authored JSON |

**SOLID check:**

| Principle | Application |
|---|---|
| SRP | `QuoteService` evaluates; `RedemptionService` moves money; `RuleCompiler` validates. No class does two. |
| OCP | A new `Benefit` is a new class plus a registry entry; the evaluator is unchanged. |
| LSP | Every `Benefit` clamps to the running amount and never returns a negative discount. |
| ISP | `QuoteReader` and `RedemptionWriter` are separate interfaces; the evaluator cannot write. |
| DIP | The domain depends on `BudgetAccount`, not on Redis. |

---

## 11. Extensibility: Adding a Bundle Discount

The requirement: "buy any 3 items from this bundle, get 10% off the bundle."

1. Add `BundleBenefit implements Benefit`.
2. Register it in `BenefitRegistry` under `BUNDLE`.
3. Add a JSON schema fragment for its parameters.
4. Add a property test: bundle discount ≤ bundle subtotal.
5. Bump the artifact schema version; old artifacts still load.

No change to `QuoteService`, `StackingResolver`, or the budget path. That is the open/closed test: a new product rule should not require editing the engine.

---

## 12. Testing

| Layer | Test | What it proves |
|---|---|---|
| Unit | Each `Condition` and `Benefit` | Correct arithmetic and boundaries |
| Property | `discount ≤ subtotal`; `total ≥ 0`; idempotent reserve | Invariants hold for random carts |
| Decision table | Eligibility matrix across status, schedule, segment, cart total | No missing combination |
| Concurrency | 1,000 threads on one budget shard | No overspend, no double redemption |
| Determinism | Evaluate the same cart 10,000 times | Identical quote and applied set |
| Replay | Last 7 days of carts against a new rule | Spend, reach, and overlap before launch |
| Chaos | Kill Redis mid-reservation | Fail closed, no partial commit |
| Reconciliation | Synthetic orders vs ledger | Daily close matches to the cent |

```java
@Property
void discountNeverExceedsSubtotal(
        @ForAll("carts") Cart cart,
        @ForAll("promotions") List<Promotion> promotions) {

    Quote quote = service.quote(cart, QuoteRequest.empty());

    assertThat(quote.discount()).isLessThanOrEqualTo(cart.subtotal());
    assertThat(quote.total()).isGreaterThanOrEqualTo(Money.zero(cart.currency()));
}
```

> [!IMPORTANT]
> The determinism test is the one teams skip. Evaluate the same input 10,000 times and assert an identical `applied` set and amount. A single `HashMap` iteration leak shows up here and nowhere else.

---

## 13. Interview Tips

1. **Start with the invariant, not the class list.** "No overspend and no double redemption" leads to the budget aggregate and the unique constraint.
2. **Separate evaluation from redemption early.** It answers the read/write asymmetry question before it is asked.
3. **Name the transaction boundary.** `BudgetAccount` per shard, `Redemption` per order, `Promotion` per version.
4. **Show one extension.** The bundle benefit is the open/closed proof.
5. **State what you would not build.** No rule DSL interpreter at 20K/s, no global lock, no exactly-once across the payment provider.

**Common LLD mistakes in this problem:**

| Mistake | Correction |
|---|---|
| `double` for money | `Money` value object in minor units |
| Benefit mutates the cart | Pure `compute` returning `Discount` |
| Evaluator writes the ledger | Quote is read-only; redemption is a separate service |
| Stacking sorted by `HashMap` order | Explicit comparator ending in a stable ID |
| Idempotency key generated server-side | Derived from the caller's order ID |
| Kill switch as a DB flag read per request | Manifest version flip, cached in memory |

---

## Related

- [HLD: Promotions Management System](../../HLD/designs/promo-management.md)
- [Domain events](../design-patterns/modern/31-domain-events.md)
- [Saga](../design-patterns/modern/26-saga.md)
- [Idempotency keys](../system-components/idempotency-keys.md)
- [Rate limiters](../system-components/rate-limiters.md)
- [Online shopping system](03-online-shopping-amazon.md)
- [Amazon e-commerce DDD case study](../../Architecture/ddd/09-case-study-amazon-ecommerce.md)

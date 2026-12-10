# Strategic Design: Bounded Contexts, Subdomains & Ubiquitous Language

## Overview
Strategic Design is the highest-value part of DDD for principal engineers — it operates at the team and organisational level, long before any code is written. It answers: "What should this service own? What should it not own? What is the business trying to differentiate on? How should teams be structured?"

Strategic Design has three interlocking tools: **Ubiquitous Language** (shared vocabulary), **Subdomains** (business capability classification), and **Bounded Contexts** (explicit model boundaries).

---

## Ubiquitous Language

A Ubiquitous Language is a shared vocabulary between domain experts and engineers, used consistently in conversation, documentation, user stories, and code. Not a translation layer — the same words everywhere.

### The Problem It Solves
```
Domain expert says: "A customer becomes eligible for a loyalty tier upgrade
                     after 3 qualifying purchases in a rolling 90-day window."

Developer hears:   "Something happens after purchases. I'll use a User table
                    and add a loyaltyStatus field."

Code says:         user.loyaltyStatus = calculateLoyalty(user.purchaseHistory)

Domain expert looks at code: "What is calculateLoyalty? What is loyaltyStatus?
                               What's a qualifying purchase? What's 'rolling'?"
```

The model fails because the vocabulary diverged. Ubiquitous Language would have produced:
```python
customer.attemptLoyaltyTierUpgrade(evaluationWindow=days(90))
# Method name is literally the domain concept
# evaluationWindow is named as the domain expert named it
# "qualifying purchase" is a concept with its own type
```

### Building a Ubiquitous Language
1. Domain expert + developer work together on concrete scenarios (not abstract requirements)
2. Every new concept gets a name agreed upon by both sides
3. When disagreement occurs, it surfaces a misunderstanding that must be resolved
4. The language is captured in a **domain glossary** — living document, updated as the model evolves
5. If a developer uses a term the domain expert doesn't recognise, it's a red flag

### Language Divergence as a Boundary Signal
When the same word means different things in two contexts, you have found a Bounded Context boundary:

| Term | Meaning in Sales | Meaning in Fulfilment | Meaning in Billing |
|---|---|---|---|
| "Order" | Opportunity being negotiated | Physical shipment to fulfil | Invoice to generate |
| "Customer" | Account with a sales rep | Shipping address | Legal entity to invoice |
| "Product" | SKU with pricing tiers | Physical item to pick/pack | Line item on invoice |
| "Cancel" | Close lost opportunity | Return shipment | Credit note |

These are not the same concepts. Forcing them into one model creates a **Big Ball of Mud**.

---

## Subdomains: Classifying the Business

A Domain is the problem space — the business and everything it does. Subdomains are the logical parts of the domain. The critical classification:

### Core Domain
The competitive advantage. The thing your company does that no one else does as well. This is why customers choose you over competitors.

- Invest maximum engineering effort here
- Best engineers work here
- Build, never buy — off-the-shelf solutions can't model your differentiating logic
- Apply full tactical DDD — Aggregates, Value Objects, Domain Events, Hexagonal Architecture

**Examples**: Netflix recommendation engine; Uber's dynamic pricing algorithm; Stripe's payment fraud detection; Amazon's fulfilment routing

### Supporting Subdomain
Necessary to support the Core Domain but not differentiating. Customers don't choose you because of this.

- Build lean or outsource; don't gold-plate
- Simpler architecture acceptable (light tactical DDD or none)
- Lower seniority engineers can own these
- Could buy if a good-enough solution exists

**Examples**: user notifications system; audit logging; reporting dashboards; document storage

### Generic Subdomain
A solved problem. Identical to what every other company needs.

- **Buy or use open source** — never build
- No engineering differentiation to be had here
- Accepting a 90%-fit off-the-shelf solution is correct

**Examples**: authentication/authorisation (Auth0, Okta), email delivery (SendGrid), payment processing (Stripe), observability (Datadog)

### E-Commerce Platform Subdomain Classification

| Capability | Subdomain type | Approach |
|---|---|---|
| Personalised recommendations | Core | Build, full DDD, best engineers |
| Dynamic pricing / promotions engine | Core | Build, full DDD |
| Order fulfilment routing | Core | Build, full DDD |
| Inventory management | Supporting | Build lean or use ERP module |
| Customer notifications | Supporting | Build thin wrapper around SendGrid |
| User authentication | Generic | Buy (Okta / Cognito) |
| Payment processing | Generic | Buy (Stripe / Adyen) |
| PDF invoice generation | Generic | Buy (open source library) |
| Observability | Generic | Buy (Datadog / CloudWatch) |

---

## Bounded Context

A Bounded Context is **the explicit boundary within which a particular domain model is defined and applicable**. Inside the boundary, every term has a single, unambiguous meaning. The same term may mean something different in another Bounded Context — that is correct and expected.

### The Most Common Misunderstanding
Bounded Contexts are not modules, packages, or microservices. They are a **modelling boundary**. They *often* map to microservices, but the mapping can be 1:many or many:1.

```
Bounded Context: Payments
  ├── Could be one microservice (payments-service)
  ├── Could be three microservices (authorisation-service, settlement-service, fraud-service)
  └── Always: one team, one codebase, one database, one deployment decision per context
```

### Same Concept, Different Models

```
                    ┌─────────────────────────────────┐
                    │       SALES CONTEXT              │
                    │                                  │
                    │  Customer {                      │
                    │    id, name, salesRepId,         │
                    │    accountTier, ltvEstimate       │
                    │  }                               │
                    └─────────────────────────────────┘

                    ┌─────────────────────────────────┐
                    │     FULFILMENT CONTEXT           │
                    │                                  │
                    │  Customer {                      │
                    │    id, shippingAddress,          │
                    │    deliveryPreferences,          │
                    │    contactPhone                  │
                    │  }                               │
                    └─────────────────────────────────┘

                    ┌─────────────────────────────────┐
                    │      BILLING CONTEXT             │
                    │                                  │
                    │  Customer {                      │
                    │    id, legalEntityName,          │
                    │    taxId, billingAddress,        │
                    │    paymentTerms                  │
                    │  }                               │
                    └─────────────────────────────────┘
```

These are three different models of "Customer." Forcing them into one Customer table/class is the root cause of God Objects and Big Ball of Mud systems.

### Bounded Context vs Microservice

| Scenario | Relationship | Rationale |
|---|---|---|
| Default | 1 BC = 1 microservice | Simplest; team owns the context end-to-end |
| High throughput subdomain | 1 BC = 2+ microservices | Split authorisation and settlement for independent scaling |
| Early-stage startup | 1 BC = 1 monolith module | Not worth microservice overhead yet; boundary is still the code module |
| Legacy system | Multiple BCs in 1 monolith | Bounded Contexts can be logical, not physical — preparation for future extraction |

**Rule**: a microservice must never span two Bounded Contexts. If it does, it owns two conflicting models, two languages, and two sets of invariants — guaranteed coupling and confusion.

---

## Context Map

A Context Map is the explicit documentation of how Bounded Contexts relate and integrate. It is the strategic DDD equivalent of a network diagram — it shows team relationships and data flows.

The full patterns are documented in [03-context-map-patterns.md](03-context-map-patterns.md). At the strategic level, the key questions are:

```
For any two Bounded Contexts A and B:
1. Which is upstream (produces) and which is downstream (consumes)?
2. How coupled is the downstream to the upstream model?
3. Who has the power to change the contract?
4. What happens when the upstream changes?
```

---

## Discovering Bounded Context Boundaries

In a greenfield system: use Event Storming to discover where language diverges — that's a boundary.

In an existing system/legacy codebase:

1. **Look for linguistic seams**: where does the same word mean something different in different parts of the code?
2. **Look for database join aversion**: where do developers avoid joining tables because "those two things don't really belong together"?
3. **Look for team friction**: where does Team A keep breaking Team B's functionality? That's an implicit, violated context boundary.
4. **Look for deployment coupling**: which sets of services always deploy together because they share a model? That set might be one Bounded Context.
5. **Look for change frequency**: code that changes together for the same business reason tends to belong in the same context.

---

## Cognitive Load Reduction

Bounded Contexts are the primary DDD tool for reducing cognitive load on engineering teams:

- A team that owns a Bounded Context only needs to understand their context's model — not the entire system
- The Context Map tells them exactly where the boundaries are and what the integration contracts look like
- New engineers joining a team can learn one context's domain language without needing to understand six others
- When a domain expert needs to explain a feature, they explain it in one context's vocabulary — not in "global" terms that span everything

**Team Topologies connection**: a stream-aligned team's cognitive load is bounded by the Bounded Context they own. The Context Map makes cross-team dependencies explicit — which is the prerequisite for managing those dependencies intentionally (see [07-ddd-microservices-and-teams.md](07-ddd-microservices-and-teams.md)).

---

## Best Practices

1. **Draw the Context Map before designing APIs** — the map tells you who is upstream and downstream; the API follows from that
2. **Duplicate data, not models** — it is correct for the same piece of information to be represented differently in each context; resist the urge to share one model
3. **Protect the Core Domain** — don't let Supporting or Generic subdomain concerns pollute the Core Domain model
4. **Name contexts by capability, not by team** — "Payments" not "Team-Payments"; teams change, capabilities don't
5. **One team per Bounded Context maximum** — shared ownership of a context leads to shared-model creep
6. **Evolve context boundaries** — initial boundaries are always approximate; refine them as the model deepens

---

## FAANG Interview Points

**"How do you define microservice boundaries?"**: Bounded Contexts from DDD. A Bounded Context is the boundary within which a domain model is internally consistent and the language is unambiguous. One team owns one Bounded Context. The boundary is discovered through language divergence (where the same word means different things) and business capability seams. A microservice should never span two Bounded Contexts because that forces two conflicting models into one codebase.

**"Your team is building a large e-commerce platform. How would you decompose it into services?"**: Start with Event Storming to discover domain events across the timeline. Identify where language diverges — that signals a Bounded Context boundary. Classify subdomains: Recommendations and Pricing are Core (build, full DDD); Notifications and Reporting are Supporting (build lean); Auth and Payment Processing are Generic (buy). Each Core subdomain becomes a Bounded Context owned by a stream-aligned team. Context Map defines how they integrate (Customer-Supplier relationships, Anti-Corruption Layers for legacy integrations).

**"What is Ubiquitous Language and why does it matter?"**: It's the shared vocabulary between domain experts and engineers that is used consistently in conversation, requirements, documentation, and code. It matters because misaligned vocabulary is the root cause of requirements that don't match business intent. When the domain expert says "qualifying purchase" and the code has `purchase.isEligible()`, they're speaking the same language — and that means the code is less likely to be wrong.

---

## Checkpoint — The Bounded Context Test

<details>
<summary>Sales, Fulfilment, and Billing each want their own Customer model, and a platform team proposes one canonical Customer service to remove the duplication. Decide.</summary>

Reject the canonical service: the three contexts mean different things by Customer — an account with a sales rep, a shipping address, a legal entity to invoice — and forcing them together produces a God Object and eventually a Big Ball of Mud. Duplicate the data, not the model; each context keeps its own representation and synchronises through events or a translation layer. One model is defensible only when a single context owns the concept and the others consume it read-only.

</details>

<details>
<summary>You have one recommendations engine, one inventory service, and one login service. Where do the senior engineers go, and what do you buy?</summary>

Recommendations is Core: build it, staff it with the best engineers, and apply full tactical DDD, because it is the reason customers choose you. Inventory is Supporting: build it lean or take an ERP module, and accept lower-seniority ownership. Login is Generic: buy Okta or Cognito, and spend nothing on differentiation that does not exist.

</details>

<details>
<summary>One team says their high-throughput context needs four microservices; another says their early-stage context should stay a monolith module. Who is right?</summary>

Both can be right, because the mapping from Bounded Context to microservice runs 1:many in one direction and many:1 in the other. A high-throughput context can split authorisation from settlement for independent scaling, and an early-stage context can stay a monolith module because the boundary is still the code module. The constraint that does not bend is that a microservice must never span two Bounded Contexts.

</details>

---

## Interview Simulator

### Q1. "How do you define microservice boundaries?"

<details>
<summary>Model answer</summary>

From language divergence, not from the org chart. A Bounded Context is the boundary within which a model is internally consistent and every term has one meaning, so I look for the word that means three things to three teams — Order, Customer, Product — and treat that as a boundary candidate. One team then owns the context end-to-end, and a microservice never spans two contexts because that would put two conflicting models and two sets of invariants in one codebase.

</details>

**What earns the point:** deriving the boundary from meaning, and naming the failure of spanning contexts.

### Q2. "You inherit a monolith where 'order' means three different things. Do you split the service first or fix the language first?"

<details>
<summary>Model answer</summary>

Fix the language first, because a service split along a shared, ambiguous word just distributes the confusion. I map where each meaning is enforced, then mark the three internal boundaries; the monolith can hold multiple Bounded Contexts as logical boundaries while extraction waits. Extraction is a deployment decision that follows the boundary, not a substitute for finding it.

</details>

**What earns the point:** separating the modelling boundary from the deployment boundary.

### Q3. "What does a Ubiquitous Language buy you that a good requirements document does not?"

<details>
<summary>Model answer</summary>

A requirements document can be accurate and still leave the code free to invent its own names, which is how `calculateLoyalty` and `loyaltyStatus` appear next to a rule about three qualifying purchases in a rolling 90-day window. A Ubiquitous Language puts the agreed concept in the method name and the type, so a reviewer can see the rule in the code and a domain expert can follow it. The document describes intent; the language makes the intent testable.

</details>

**What earns the point:** language as an executable check, not as documentation.

### Q4. "You have one Core Domain and six supporting services. Where does the modelling budget go, and what do you accept elsewhere?"

<details>
<summary>Model answer</summary>

The budget follows differentiation: full tactical DDD, the best engineers, and the deepest domain access go to the Core Domain. Supporting subdomains get light modelling or an ERP module, and Generic subdomains get a buy decision, where a 90%-fit product is the correct answer rather than a compromise. Spending core-level effort on a Generic subdomain consumes the capacity the differentiator needs.

</details>

**What earns the point:** proportional investment, with a named cost for getting it wrong.

---

## Flashcards

<details>
<summary>Ubiquitous Language</summary>

A shared vocabulary between domain experts and engineers, used identically in conversation, documentation, and code. It is the same words everywhere, not a translation layer.
</details>

<details>
<summary>Core Domain</summary>

The subdomain that is the competitive advantage. Build it, staff it with the best engineers, and apply full tactical DDD.
</details>

<details>
<summary>Supporting Subdomain</summary>

Necessary for the Core Domain but not differentiating. Build it lean or outsource it, and do not gold-plate it.
</details>

<details>
<summary>Generic Subdomain</summary>

A solved problem that every company needs. Buy it or use open source, and accept a 90%-fit solution.
</details>

<details>
<summary>Bounded Context</summary>

The explicit boundary within which a particular domain model is defined and applicable. Inside it, every term has one unambiguous meaning.
</details>

<details>
<summary>Is a Bounded Context a microservice?</summary>

No. It is a modelling boundary that often, but not always, maps to a microservice; the mapping can be 1:many or many:1.
</details>

<details>
<summary>Language divergence as a signal</summary>

When the same word means different things in two contexts, you have found a boundary. Forcing one meaning across both produces a Big Ball of Mud.
</details>

<details>
<summary>Discovery heuristics in a legacy codebase</summary>

Linguistic seams, join aversion, team friction, deployment coupling, and change frequency. Each points at an implicit context boundary.
</details>

<details>
<summary>Duplicate data or duplicate models?</summary>

Duplicate the data. Each context keeps its own representation of the same fact, and sharing one model across contexts is what creates God Objects.
</details>

<details>
<summary>Who owns a Bounded Context?</summary>

One team, at most. Shared ownership of a context leads to shared-model creep.
</details>

---

## One-Minute Recall

1. What are the three strategic design tools?
2. What are the three subdomain types, and what does each deserve?
3. What is the rule about microservices and Bounded Contexts?
4. What are three signals of an implicit context boundary in a legacy system?
5. Why duplicate data rather than share a model?

<details>
<summary>Answers</summary>

Ubiquitous Language, Subdomains, and Bounded Contexts. Core gets built with full tactical DDD, Supporting gets built lean or outsourced, and Generic gets bought with a 90%-fit product accepted. A microservice must never span two Bounded Contexts, though one context can occupy several microservices. Linguistic seams, join aversion, team friction, deployment coupling, and change frequency all point at boundaries. Duplicating data keeps each context's model consistent with its own language, while sharing a model across contexts produces God Objects and a Big Ball of Mud.

</details>

---

## Teach-Back Challenge

Explain how you would place the Customer boundary in a three-team e-commerce company, and what you would refuse to build.

<details>
<summary>Model answer</summary>

I would run scenarios with the Sales, Fulfilment, and Billing experts and record what each means by Customer: an account with a sales rep, a shipping address, a legal entity to invoice. Three meanings with different invariants and different lifecycles is three Bounded Contexts, each owned by one team, with Customer ID shared as a reference rather than Customer as a shared model. The Context Map then records the direction: which context is upstream for identity, and where the others need a translation layer.

I would refuse the canonical Customer service and the shared Customer table, because the apparent duplication is cheaper than the coupling that removing it creates. I would also refuse to name contexts after teams, since teams are reorganised and capabilities are not.

</details>

---

### Confidence Check

- [ ] 1 — I recognize the three strategic tools
- [ ] 2 — I can classify a capability as Core, Supporting, or Generic
- [ ] 3 — I can draw a boundary from language divergence
- [ ] 4 — I can defend the boundary against a platform-consolidation argument
- [ ] 5 — I can size DDD investment to the subdomain and say what I refuse to build

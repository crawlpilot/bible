# Contract Testing

> **The provider's tests pass. The consumer's tests pass. Production shows free orders.**
>
> Unit tests prove each side matches its own assumptions. A contract test is the only artifact that proves the two assumptions are the same one.

**Scale of the worked example:** 40 services · 300 consumer-provider pairs · 12 deploys/day<br>
**Target:** Principal / Staff Engineer — service boundaries, API evolution, deployment safety<br>
**Decision:** which contract mechanism, who owns the expectation, and what blocks a deploy<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Service decomposition](service-decomposition.md) · [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) · [Schema and index design](../db-design/schema-and-index-design.md) · [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md)

> [!NOTE]
> **How to read the numbers.** The service count, pair count, and deploy frequency are **stated assumptions** for a mid-size platform, chosen so the arithmetic is checkable. Tool behaviour describes Pact, OpenAPI diffing, and Avro schema registries as commonly implemented; confirm version-specific details before adopting.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain why both suites can be green |
| **⏱️ 10 minutes** | [Level 1](#level-1--what-a-contract-actually-is) + [Level 2](#level-2--the-design) | Choose a mechanism and wire the gate |
| **🧠 45 minutes** | The full page + [the worked breaking change](#31-the-worked-breaking-change) | Defend the gate and its failure modes |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] What a contract is and is not
- [ ] Consumer-driven vs provider-driven
- [ ] The broker and the gate
- [ ] The worked breaking change
- [ ] What contract tests cannot catch
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A provider owns an API. Each consumer writes code against its own reading of that API. Both test suites pass, because each tests against its own assumptions — a mock, a fixture, a hand-written client. The assumptions diverge silently and the failure appears in production as a null field, a zero total, or an enum falling through to `default`.

**Solution.** Make the **consumer's expectation** an executable artifact. The consumer test records the request it makes and the response shape it needs; the provider replays that expectation against its real implementation in its own CI. A broker stores every consumer's contract and answers one question before deploy: *can this version ship without breaking a consumer?*

**Hardest part.** Keeping the contract about **behaviour**, not about the exact JSON. A contract that asserts every field byte-for-byte fails on every harmless addition, teams disable it, and the gate dies of false positives before it catches anything real.

**One sentence.** *A contract test is the consumer's expectation executed by the provider.*

> [!IMPORTANT]
> Contract tests do not replace integration or end-to-end tests. They replace the narrow, expensive part: discovering at 02:00 that the field you depend on changed shape. A contract suite is fast because it exercises one interaction against a real provider, not a whole workflow.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Consumer-provider pairs | **300** | The number of assumptions that can silently diverge |
| Deploys per day | **12** | One every two hours; the gate must fit inside the interval |
| Provider verification | **4 min** | Replays every consumer contract against the real provider |
| `can-i-deploy` query | **30 s** | The pre-deploy check; must be faster than a coffee |
| Breaking changes caught pre-merge | **1 per 3 weeks** | The value is rare and expensive; false positives kill it |

---

## The Big Picture

```mermaid
flowchart LR
    C[Consumer test<br/>records expectation] --> P[Pact file]
    P --> B[(Contract broker)]
    B --> V[Provider CI<br/>replays expectations]
    V --> M{Compatibility<br/>matrix}
    M -->|safe| D[Deploy]
    M -->|breaking| X[Block merge]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class C client
    class P,V write
    class B,M storage
    class D read
    class X risk
```

**What to notice:** the arrow from consumer to provider is an **artifact**, not a meeting. The provider cannot merge a change that fails a consumer's recorded expectation, and the consumer cannot deploy against a provider version that has not verified it.

### Follow One Renamed Field

| Time | What happens | Where |
|---|---|---|
| **T+0** | Provider renames `amount` (number) to a string to preserve decimal precision | Provider PR |
| **T+4 min** | Provider unit tests pass; the serializer change is correct | Provider CI |
| **T+5 min** | Contract verification replays 18 consumer expectations, 3 assert a number | Provider CI |
| **T+6 min** | Verification fails on the order-service contract: expected number, got string | Provider CI |
| **T+7 min** | Merge blocked; the author sees which consumer and which field | PR check |
| **T+2 h** | Provider adds `amount_decimal` as a string and keeps `amount` as a number | Provider PR |
| **T+2 h** | All contracts pass; the old field is deprecated with a removal date | Provider CI |

**What to notice:** nothing about the provider's code was wrong. The change was an improvement. The contract test is the only thing that knows a consumer multiplies that field.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Who defines the contract?** | "The provider publishes OpenAPI; consumers read it" | Consumers record what they need; the provider verifies it |
| 2 | **How strict should it be?** | Assert the exact JSON | Assert types, required fields, and the behaviours you use |
| 3 | **What blocks a deploy?** | "Tests passed on main" | A compatibility matrix per environment, queried before deploy |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can separate *interface compatibility* from *functional correctness*. A contract test proves the provider still answers the way the consumer needs; it proves nothing about whether the answer is right.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why can both test suites be green while the integration is broken?</summary>

Because each suite tests against its own assumption of the interface. The consumer mocks the provider with the fields it expects; the provider tests its handler with the fields it produces. Neither test exercises the boundary. A contract test is the only test that compares the two assumptions directly.

</details>

<details>
<summary>Why is asserting the exact JSON body a mistake?</summary>

Because it makes every additive change a failure. Providers add fields constantly; strict equality turns a safe change into a red build, teams add a bypass, and the gate loses its authority. Assert the fields and types the consumer actually reads, and let unknown fields pass.

</details>

<details>
<summary>What is the one-sentence definition?</summary>

A contract test is the consumer's expectation, recorded as an artifact and executed against the provider's real implementation.

</details>

---

## Level 1 — What a Contract Actually Is

### 1.1 The Four Kinds of Interface Test

| Test | Who writes it | What it proves | What it misses |
|---|---|---|---|
| **Unit** | Each team | A function matches its own logic | The interface |
| **Provider integration** | Provider | The endpoint works given a fixture | What consumers actually need |
| **Contract** | Consumer, verified by provider | The provider still satisfies recorded consumer expectations | End-to-end workflow correctness |
| **End-to-end** | QA or platform | A workflow works across the system | Speed, isolation, root cause when it fails |

The contract test occupies the gap between "my code works" and "the system works". It is cheap because it tests one interaction, and it is decisive because it fails at the exact boundary where the assumption broke.

### 1.2 What Belongs in a Contract

| Element | Include | Why |
|---|---|---|
| **HTTP method and path** | Yes | The consumer calls a specific route |
| **Query parameters used** | Yes | They change the response shape |
| **Request body fields** | Yes, the ones sent | The provider must accept them |
| **Response status codes** | The ones the consumer handles | 200 and 404 mean different branches |
| **Response fields used** | Yes, with types | The failure mode is a type change |
| **Fields the consumer ignores** | No | Additive change must stay safe |
| **Exact field order** | No | JSON objects are unordered |
| **Exact error message text** | No | Use an error code instead |
| **Database state** | No | Use provider states to set it up |

### 1.3 The Arithmetic

```text
Pairs to cover                        = 300
Provider builds per day               = 40 services x 3 builds = 120
Verification per provider build       = 4 min (replays all its consumers)
Verification compute per day          = 120 x 4 min = 480 min = 8 hours
Sharded across 8 CI runners           = 1 hour of wall-clock capacity
Deploy interval at 12/day             = 2 hours
Gate as share of interval             = 4 min / 120 min = 3.3%
```

The gate is affordable because verification is **per provider**, not per pair. The provider replays every consumer's contract in one run; adding a consumer adds seconds, not a new pipeline.

> **The sizing rule:** contract verification cost scales with the number of providers, not the number of pairs. If your design scales with pairs, you are running end-to-end tests and calling them contracts.

### 1.4 The Key Choice

| Mechanism | Who owns the expectation | Best for | Rejected when |
|---|---|---|---|
| **Consumer-driven (Pact)** | Consumer | Many consumers, independent deploys | One consumer, or a public API with unknown consumers |
| **Provider-driven (OpenAPI + diff)** | Provider | Public APIs, external partners | Internal consumers whose needs differ from the spec |
| **Schema registry (Avro, Protobuf)** | Producer, with compatibility rules | Event streams, Kafka | Request-response APIs |
| **Bi-directional** | Both, compared | Mixed estates, gradual adoption | The tooling is immature for your stack |

**Recommendation:** consumer-driven contracts for internal request-response APIs, a schema registry with `BACKWARD_TRANSITIVE` compatibility for events, and OpenAPI diffing as a second net for public APIs.

### Checkpoint 2 — The Choice

<details>
<summary>Why is a schema registry not a contract test for a Kafka topic?</summary>

A registry enforces that the schema is compatible — a new reader can deserialize old data, or vice versa. It cannot know that a consumer treats `status = "CANCELLED"` as terminal. That is a behavioural expectation, and it needs a consumer contract or an explicit state-machine test. The registry prevents parse failures, not logic failures.

</details>

<details>
<summary>When is provider-driven contract testing the right call?</summary>

When the consumers are unknown or external. You cannot collect expectations from every partner, so the published specification becomes the contract, and compatibility is enforced by diffing the spec and validating responses against it. Within one organisation, consumer-driven is stronger because it captures what consumers actually use, not what the spec permits.

</details>

---

## Level 2 — The Design

### 2.1 Consumer Side

The consumer test replaces the provider with a mock that is configured by the contract, then asserts the consumer handles the response.

```javascript
// Consumer test: order-service reads pricing-service
const provider = new PactV3({
  consumer: 'order-service',
  provider: 'pricing-service',
});

await provider
  .given('SKU ABC has a price')
  .uponReceiving('a price request for one SKU')
  .withRequest({ method: 'GET', path: '/prices/ABC' })
  .willRespondWith({
    status: 200,
    headers: { 'Content-Type': 'application/json' },
    body: {
      sku: like('ABC'),
      amount: like(12.34),          // number, not string
      currency: regex('^[A-Z]{3}$', 'USD'),
    },
  })
  .executeTest(async (mock) => {
    const price = await client.getPrice(mock.url, 'ABC');
    expect(price.amount * 2).toBeCloseTo(24.68);   // the behaviour that matters
  });
```

Two details carry the design:

- **Matchers, not values.** `like(12.34)` asserts a number, not the number 12.34. The provider may return any number.
- **The assertion is behavioural.** The consumer proves it can do arithmetic with the field. If the type changes to string, the test fails on the consumer side too, which is the earliest possible signal.

### 2.2 The Broker

The broker stores contract versions and the verification results, keyed by consumer, provider, and provider version.

| Capability | Why it matters |
|---|---|
| Versioned contracts per consumer | A consumer can evolve its expectation without breaking history |
| Verification matrix | Answers "which consumer versions has this provider version satisfied?" |
| Environment tags | `prod`, `staging`, `dev` — the gate must compare like with like |
| Webhooks | Trigger provider verification when a consumer publishes a new contract |
| Retention policy | Old contracts accumulate; keep the versions deployed plus one |

### 2.3 Provider Side

The provider replays every stored contract. The important engineering is in **provider states**: the contract says "given SKU ABC has a price", and the provider must put its database into that state without depending on the consumer's fixtures.

```javascript
// Provider verification
const verifier = new Verifier({
  providerBaseUrl: 'http://localhost:8080',
  pactBrokerUrl: process.env.PACT_BROKER_URL,
  publishVerificationResult: true,
  providerVersion: process.env.GIT_SHA,
  stateHandlers: {
    'SKU ABC has a price': async () => {
      await db.upsertPrice({ sku: 'ABC', amount: 12.34, currency: 'USD' });
    },
    'SKU ABC has no price': async () => {
      await db.deletePrice('ABC');
    },
  },
});
```

Provider states are the part teams skip, and then the contract suite becomes flaky because the replay depends on whatever data happens to be in the test database.

### 2.4 The CI Gate

```text
Consumer pipeline:
  1. run consumer tests          -> publishes pact
  2. can-i-deploy consumer       -> is the target provider version verified?
  3. deploy
  4. tag the deployed version    -> "prod"

Provider pipeline:
  1. run unit + integration
  2. verify all consumer pacts   -> publishes verification result
  3. can-i-deploy provider       -> have all consumers in prod verified this version?
  4. deploy
  5. tag the deployed version
```

The gate is asymmetric on purpose. A consumer may deploy if the provider version it will talk to has verified it. A provider may deploy only if every consumer **currently in production** has a contract it satisfies. That second rule is what prevents a provider from shipping a breaking change to consumers that have not deployed yet.

### 2.5 Message Contracts

For Kafka or queue-based communication, the same idea applies to the payload:

```javascript
await provider
  .given('an order is placed')
  .uponReceiving('an order-created event')
  .withRequest({
    method: 'POST',
    path: '/_pact/messages',
    body: { orderId: like('ord_123'), total: like(99.5), currency: 'USD' },
  })
  .willRespondWith({ status: 200 });
```

The consumer asserts the fields it reads; the provider verifies it still publishes them. The schema registry covers the parse; the contract covers the meaning.

### Checkpoint 3 — The Design

<details>
<summary>Why must the provider verify against contracts from consumers currently in production?</summary>

Because those are the deployed readers. A provider that verifies only against `main` will miss a consumer running an older contract, deploy, and break it. The compatibility matrix is a statement about the deployed set, not about the repository.

</details>

<details>
<summary>What breaks if provider states mutate a shared database?</summary>

Test isolation. Two verification runs can interfere, a failed run leaves data behind, and the contract becomes order-dependent. Provider states should create and clean up their own data, ideally in a per-run schema or container.

</details>

---

## Level 3 — The Deep Dives

### 3.1 The Worked Breaking Change

A pricing service changes `amount` from a JSON number to a string to preserve decimal precision:

```json
// Before
{ "sku": "ABC", "amount": 12.34, "currency": "USD" }

// After
{ "sku": "ABC", "amount": "12.34", "currency": "USD" }
```

**Without contracts:** JavaScript's `"12.34" * 2` is `NaN`, the order total becomes `NaN`, the serializer writes `null`, and the checkout charges zero. The provider's tests pass (it produces a valid string), the consumer's tests pass (its mock still returns a number), and the failure appears as free orders.

**With contracts:** the consumer's contract records `amount: like(12.34)` — a number. The provider verification replays it, gets a string, and fails with a diff that names the consumer, the field, and the expected type.

| Failure mode | Consumer symptom | Contract catches it? |
|---|---|---|
| Type change | `NaN`, zero, or parse error | Yes |
| Field rename | `null`, blank UI | Yes |
| Field removal | `null` or exception | Yes |
| Enum value added | Falls through to `default` | Only if the consumer asserts the enum |
| Enum value removed | Existing value now invalid | Yes, if the contract lists handled values |
| Semantics change (`amount` now includes tax) | Wrong total, no error | **No** — needs a behavioural test |
| Status code change (200 → 202) | Retry loop or timeout | Yes, if the contract asserts the code |

> [!WARNING]
> The last row is the limit of contract testing. A contract proves the **shape and the declared behaviour**, not the meaning. A provider can keep every field and change what "available" means. Pair contracts with at least one end-to-end test per critical workflow, or with a consumer-side assertion on the semantics you depend on.

### 3.2 Over-Specification Is the Real Failure Mode

The most common reason a contract suite gets disabled is not a missed bug. It is churn.

| Over-specification | What happens | Fix |
|---|---|---|
| Exact body equality | Every added field fails | Assert only fields the consumer reads |
| Exact error strings | Copy edits break builds | Assert error codes |
| Exact array order | Provider sorting changes fail | Assert as a set, or assert the sort you rely on |
| All status codes | Irrelevant 500 branch fails | Assert the branches the consumer implements |
| Every endpoint | Verification takes 20 minutes | Cover the interactions the consumer actually calls |

**The metric:** false-positive rate. If more than one in five contract failures is a harmless change, the contract is too strict and the team will route around it. Track failures that were resolved by changing the contract rather than the code.

### 3.3 Can-I-Deploy and Deployment Ordering

The gate only works if it knows what is deployed.

```text
Scenario: provider wants to deploy v42; consumer order-service is on v7 in prod.

can-i-deploy pricing-service v42 --to prod
  -> order-service v7 verified against pricing-service v42?  YES
  -> checkout-service v3 verified against pricing-service v42? NO
  -> result: DO NOT DEPLOY
```

The fix is not to bypass the gate. It is to deploy checkout-service's compatible version first, or to make the provider change additive so both consumer versions pass.

**The ordering rule:** a breaking change becomes two deploys.

1. Provider adds the new shape alongside the old, both verified.
2. Consumers migrate and deploy.
3. Provider removes the old shape once no production consumer references it.

This is expand-contract applied to an API instead of a database column. The matrix tells you when step 3 is safe.

### 3.4 What Contract Tests Cannot Catch

| Gap | Why | What covers it |
|---|---|---|
| Semantic change | Shape is unchanged | Workflow test, or a consumer assertion on meaning |
| Authorization change | Contract uses a test identity | Security tests, policy tests |
| Latency regression | Contract has no timing assertion | SLO monitors and load tests |
| Data correctness | Contract asserts shape, not values | Provider integration tests |
| Multi-step workflow | One interaction per contract | A small number of end-to-end tests |
| Infrastructure failure | The provider is healthy in the test | Chaos tests, failure injection |

> [!NOTE]
> The strongest architecture uses three layers: contracts for interface compatibility, a thin end-to-end suite for critical workflows, and production monitors for everything you could not test. Each layer answers a question the others cannot.

### 3.5 Adoption Without a Mandate

Contract testing fails organisationally more often than technically. The sequence that works:

1. **One provider, one consumer.** Pick the pair with the most incidents. Prove the gate catches a real change.
2. **Make the consumer publish automatically.** A contract that is not published on merge is stale.
3. **Turn on provider verification in report-only mode.** Measure the failures before blocking.
4. **Block the provider, not the consumer.** The provider is where the breaking change is introduced.
5. **Add the matrix to the deploy checklist.** A gate nobody consults is a test suite with extra steps.

| Adoption stage | Gate | Expected resistance |
|---|---|---|
| Pilot | Report only | Low; one team |
| Early | Block provider merge | Medium; "my build is red because of another team" |
| Broad | Block provider deploy | High; needs an owner and an escalation path |
| Default | Required check | Low; it is just how deploys work |

### Checkpoint 4 — The Deep Dive

<details>
<summary>A provider maintainer says "our OpenAPI spec is the contract." What is missing?</summary>

The consumers' actual usage. The spec says what is permitted; the contract says what is depended on. A field can be optional in the spec and load-bearing for one consumer. Without recorded expectations, you cannot know which fields are safe to remove, and you cannot answer "can I deploy this?" for the deployed set.

</details>

<details>
<summary>How do you make a breaking change safely?</summary>

Expand-contract in two deploys. Add the new shape alongside the old so both consumer versions pass verification; migrate and deploy consumers; remove the old shape only when the matrix shows no production consumer references it. The gate enforces the order rather than relying on a coordination meeting.

</details>

<details>
<summary>What is the false-positive budget, and why does it matter more than coverage?</summary>

Roughly one in five failures should be a harmless change; above that, teams stop trusting the gate. Coverage without trust produces a disabled check. Measure failures resolved by editing the contract, not the code — that is the churn signal.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Type change ships** | Zero totals, blank fields | Error budget, checkout conversion | Roll back provider; hotfix consumer | Contract on the field |
| **Field removed** | Empty UI section | Frontend error tracking | Restore field, deprecate properly | Contract asserts the field |
| **Enum value added** | Order stuck in an unknown state | Stuck-workflow monitor | Manual replay | Explicit enum handling and test |
| **Contract suite disabled** | Slow drift, occasional incidents | Gate bypass audit | Re-enable with narrower contracts | False-positive budget |
| **Stale contract** | Gate passes, production breaks | Deploy diff review | Re-publish on merge | Publish in CI, not locally |
| **Flaky provider state** | Red builds, ignored | Flake rate per contract | Isolate state setup | Per-run database |
| **Gate bypassed under pressure** | Breaking change in prod | Deploy audit log | Roll back | Make the safe path faster than the bypass |

**The pattern:** contract failures are cheap and early; their absence is expensive and late. The failure mode to fear is not a red build — it is a green build nobody believes.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Verification time** (first) | Provider CI exceeds 15 minutes | Shard by consumer group; cache provider boot; verify only changed interactions |
| Matrix size | Broker queries slow | Retention policy; index by provider version and environment |
| Provider states | Flaky replays | Per-run schema, seeded fixtures, state versioning |
| Contract count | 300 pairs become 3,000 | Group by capability; contract the endpoints that carry meaning |
| Ownership | Nobody knows who broke what | Contract owner field; failure notification to the consumer team |
| Public API | Unknown consumers | Provider-driven OpenAPI diff plus versioned deprecation |

**The first bottleneck is verification time.** It grows with the number of interactions per provider, and a slow gate is bypassed before it is fixed. Shard the replay by consumer and fail fast on the first mismatch.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Contract tests in a separate repo | They drift from the code they describe | Same repo, same CI |
| Asserting the exact payload | Additive changes fail; gate disabled | Assert used fields and types |
| No provider states | Replays depend on ambient data | Explicit state handlers |
| Verifying against `main` consumers | Production runs older versions | Verify the deployed set |
| Treating contracts as E2E | Slow, flaky, poor root cause | One interaction per contract |
| No owner for the broker | Contracts accumulate, matrix rots | Platform team owns the broker |
| Blocking consumers instead of providers | Punishes the wrong team | Block the provider merge and deploy |

### Spot the Mistake

> A team adopts Pact, writes 40 consumer tests, and publishes contracts. Provider verification is added as a non-blocking job. Six months later a field rename causes an outage. What went wrong?

<details>
<summary>Answer</summary>

The contract existed but nothing acted on it. A non-blocking verification job produces a signal nobody reads, and a failure that does not stop a merge is a suggestion. The gate must block the provider — first the merge, then the deploy — and the matrix must be queried before release. The remaining question is whether the contract asserted the renamed field; if it did, the failure was organisational, not technical.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Mechanism | Consumer-driven contracts (Pact) | Provider OpenAPI only | Public API with unknown consumers |
| Gate point | Block provider merge and deploy | Block consumer | Consumers deploy far more often than providers |
| Strictness | Types plus used fields | Exact body equality | Never; exact equality is churn |
| Event contracts | Schema registry + message pacts | Registry only | Behavioural expectations are simple and stable |
| Broker ownership | Platform team | Each provider team | Fewer than five providers; overhead exceeds value |
| Breaking changes | Expand-contract, two deploys | Coordinated big-bang release | The API has a single consumer and no external users |

**The one-way door:** the contract's strictness. A suite that starts strict trains teams to bypass it; loosening later does not restore trust.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | List the pairs with the most incidents | Five pairs |
| 5–15 | Write the consumer contract for the riskiest pair | One pact with matchers |
| 15–25 | Define the provider states | Three to five states |
| 25–35 | Wire the gate and the matrix query | Two CI steps |
| 35–45 | Write the expand-contract plan for one breaking change | Three deploys |

**Rubric:** 1 — names the interface risk. 2 — writes a contract. 3 — verifies it in provider CI. 4 — gates the deploy with the matrix. 5 — plans the two-deploy migration and the false-positive budget.

<details>
<summary>Model outline</summary>

Pairs: order→pricing, checkout→payments, checkout→inventory, notification→orders, search→catalog. Contract: order-service reads `amount` as a number, `currency` as a three-letter code, `sku` as a string. States: price exists, price missing, price with tax. Gate: publish on merge, verify on provider build, `can-i-deploy` before deploy, block on failure. Migration: add `amount_decimal`, migrate consumers, remove `amount` after the matrix shows no production references.

</details>

---

## Interview Simulator

### Q1. "What does a contract test prove that an integration test does not?"

<details>
<summary>Model answer</summary>

An integration test proves the provider works against a fixture the provider team chose. A contract test proves the provider still satisfies an expectation a consumer recorded, including the field types the consumer actually uses. The difference is whose assumption is tested. Integration tests catch provider bugs; contract tests catch interface drift between teams.

</details>

**What earns the point:** the ownership of the expectation, not just "it tests the API".

### Q2. "How do you handle a breaking change?"

<details>
<summary>Model answer</summary>

Expand-contract in two deploys. The provider adds the new shape alongside the old one so every deployed consumer still verifies. Consumers migrate on their own schedule. The provider removes the old shape only when the compatibility matrix shows no production consumer references it. The gate enforces the order; no meeting is required.

</details>

**What earns the point:** two deploys, the matrix as the removal condition.

### Q3. "Why not just version the API v1, v2?"

<details>
<summary>Model answer</summary>

Versioning is a coordination mechanism, not a compatibility guarantee. It tells consumers a new shape exists; it does not tell the provider which old shapes are still in use. You still need to know when v1 can be removed. Contracts answer that with the deployed set; version numbers alone leave you running every version forever or guessing.

</details>

**What earns the point:** versioning does not replace usage evidence.

### Q4. "Your contract suite is flaky. What are the likely causes?"

<details>
<summary>Model answer</summary>

Provider states that share a database and are not isolated; contracts that assert data the provider generates (timestamps, IDs) instead of types; verification against a provider that is not seeded the same way each run; and tests that depend on ordering. I would isolate state per run, assert matchers rather than values, and fail the build on the first mismatch with the interaction named.

</details>

**What earns the point:** isolation and matchers, with a concrete diagnostic.

### Q5. "When would you not use consumer-driven contracts?"

<details>
<summary>Model answer</summary>

When the consumers are unknown or external — a public API, a partner integration, a webhook surface. You cannot collect expectations from every consumer, so provider-driven OpenAPI diffing plus versioned deprecation is the practical choice. I would still use consumer-driven contracts internally, where the consumers are known and the deploy frequency is high.

</details>

**What earns the point:** the unknown-consumer boundary and a concrete alternative.

### Interviewer Interrupt

> **Interviewer:** "The provider team says the gate slows them down and they want an exception for this release."

<details>
<summary>Model answer</summary>

I would ask what the exception buys and what it costs. If the change is additive and every deployed consumer verifies, there is no need for an exception — the gate passes. If it is breaking, the exception ships a known break, so the alternative is a two-deploy migration or a feature flag. I would grant a time-boxed exception only with the consumer owner's written acceptance and a removal date, and I would log it. Gates decay when the first exception is free.

</details>

---

## Flashcards

<details>
<summary>What is a contract test?</summary>

A consumer's recorded expectation of an interaction, replayed against the provider's real implementation in the provider's CI.
</details>

<details>
<summary>What is the difference between a contract and an OpenAPI spec?</summary>

The spec says what is permitted. The contract says what a consumer depends on. A field can be optional in the spec and load-bearing for a consumer.
</details>

<details>
<summary>What is a provider state?</summary>

The setup the provider must perform before replaying a contract, such as "SKU ABC has a price". It replaces shared fixtures with explicit, isolated setup.
</details>

<details>
<summary>What does `can-i-deploy` answer?</summary>

Whether a version has been verified against the versions of its counterparts currently deployed in the target environment.
</details>

<details>
<summary>Why is exact body equality a bad contract?</summary>

Every additive change fails, teams disable the gate, and it stops catching real breaks. Assert the fields and types the consumer uses.
</details>

<details>
<summary>What are the two deploys of an expand-contract API change?</summary>

First add the new shape alongside the old; after consumers migrate, remove the old shape once the matrix shows no production references.
</details>

<details>
<summary>What does a schema registry guarantee for Kafka?</summary>

Serialization compatibility under a chosen mode — a new reader can read old data, or old readers can read new data. It does not guarantee behavioural compatibility.
</details>

<details>
<summary>Which side should the gate block?</summary>

The provider, because that is where the breaking change is introduced. Blocking consumers punishes the team that did not change anything.
</details>

<details>
<summary>What is the false-positive budget for a contract suite?</summary>

About one in five failures may be a harmless change. Above that, teams stop trusting the gate and route around it.
</details>

<details>
<summary>What can a contract test not catch?</summary>

Semantic changes where the shape is unchanged, latency regressions, authorization changes, data correctness, and multi-step workflow failures.
</details>

<details>
<summary>Why publish contracts in CI rather than locally?</summary>

A contract published from a laptop is stale the moment the branch merges. CI publishing ties the artifact to the commit and the deploy.
</details>

<details>
<summary>How does verification cost scale?</summary>

With the number of providers, not pairs — a provider replays all its consumers' contracts in one run.
</details>

---

## One-Screen Cheat Card

```text
CONTRACT TEST = consumer expectation, executed by provider

WHY BOTH SUITES STAY GREEN
  consumer mocks its assumption
  provider tests its production
  nobody compares them

WHAT TO ASSERT
  fields the consumer reads + their types
  status codes the consumer handles
  NOT exact body, order, or error strings

FLOW
  consumer test -> pact -> broker -> provider verify -> matrix -> gate

GATE
  consumer: can-i-deploy against target provider version
  provider: every production consumer verified?
  block the provider, not the consumer

BREAKING CHANGE
  1 add new shape alongside old
  2 migrate consumers
  3 remove old when matrix is clean

EVENTS
  registry = parse compatibility
  message pact = behavioural compatibility

NUMBERS
  300 pairs, 12 deploys/day
  verify 4 min per provider build
  gate = 3.3% of the deploy interval
  false positives above 20% kill trust

LIMITS
  no semantics, latency, authz, data correctness, multi-step
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Consumer-driven contract** | A contract written from the consumer's expectations and verified by the provider |
| **Pact file** | The JSON artifact recording interactions, matchers, and provider states |
| **Broker** | The service that stores contracts and verification results and computes the matrix |
| **Provider state** | A named setup step the provider performs before replaying an interaction |
| **Matcher** | A rule such as "a number" or "a string matching this regex" instead of an exact value |
| **Can-I-Deploy** | The broker query that checks compatibility with the deployed set in an environment |
| **Expansion / contraction** | Adding a new interface alongside the old, migrating, then removing the old |
| **Compatibility mode** | A schema registry setting such as backward, forward, full, and their transitive variants |
| **Bi-directional contract testing** | Comparing a consumer contract against a provider's published spec without replaying |
| **False-positive budget** | The share of contract failures that are harmless changes, used as a strictness metric |

---

## One-Minute Recall

1. Who writes the contract?
2. Who verifies it?
3. What does `can-i-deploy` compare?
4. How many deploys does a breaking change take?
5. What does the gate cost as a share of the deploy interval?
6. What can a contract not catch?

<details>
<summary>Answers</summary>

1. The consumer. 2. The provider, in its CI. 3. The version against the deployed counterparts in the target environment. 4. Two, in the expand-contract pattern. 5. About 3.3% at 12 deploys/day and a 4-minute gate. 6. Semantic changes, latency, authorization, data correctness, and multi-step workflows.

</details>

### Teach-Back Challenge

Explain to a platform team, without notes, why a green provider build and a green consumer build can still produce a production incident.

<details>
<summary>Model answer</summary>

Each build tests its own assumption. The consumer's tests use a mock that returns what the consumer expects; the provider's tests assert what the provider produces. The boundary between those two assumptions is not exercised by either suite, so a change that is correct on both sides — a new type, a renamed field, a changed status code — passes both and breaks the join. A contract test records the consumer's expectation and replays it against the real provider, which is the only test that compares the assumptions. Without it, the first comparison happens in production.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain why both suites pass
- [ ] 3 — I can write a consumer contract
- [ ] 4 — I can defend the gate and the migration
- [ ] 5 — I can handle the adoption and false-positive follow-ups

---

## Related

- [Service decomposition](service-decomposition.md) — why the boundary exists at all
- [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) — workflow compatibility across services
- [Sidecar pattern](sidecar-pattern-envoy-otel-consul.md) — where retries and timeouts meet the contract
- [Schema and index design](../db-design/schema-and-index-design.md) — expand-contract for data
- [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md) — the deployment side of compatibility
- [Architecture review playbook](../architecture-review-playbook.md) — the review question this answers

---

*Calibrated to: Principal Engineer service-evolution interviews — whose assumption is tested, what blocks the deploy, and how a breaking change ships in two steps.*

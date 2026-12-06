# 08 — Testing Strategy

> **Key insight.** Tests are not a quality gate bolted on at the end; they are the **executable specification** of the system and the oracle that makes change safe. A principal engineer invests in testability — seams, contracts, deterministic time, injectable dependencies — because that is what makes fast feedback possible at scale.

---

## What a Test Suite Is For

| Purpose | What it buys you | What it does not |
|---|---|---|
| **Correctness** | Confidence that behaviour matches intent | Proof of absence of bugs |
| **Regression safety** | Refactor and migrate without fear | Coverage of unknown requirements |
| **Design feedback** | Hard-to-test code is usually badly coupled | Architecture decisions |
| **Documentation** | Executable examples of how to use the system | Replacing prose for *why* |
| **Deployment confidence** | A gate that catches breakage before users | Production safety on its own |

The most expensive test is the one that is slow, flaky, and asserts nothing important. The cheapest is the one that fails exactly when a real invariant breaks.

---

## The Test Portfolio

The pyramid is a starting point, not a law. Distributed systems need more contract and integration coverage than a library.

| Level | Scope | Speed | Typical share | Owner |
|---|---|---|---|---|
| **Unit** | One function/class, no I/O | ms | 50–70% | Author |
| **Component** | One service with real DB/queue, mocked externals | 100 ms–2 s | 15–25% | Team |
| **Contract** | Producer/consumer schema compatibility | ms–s | 5–10% | Platform + teams |
| **Integration** | Multiple real services in a test environment | seconds–minutes | 5–10% | Team |
| **End-to-end** | User journey through the deployed system | minutes | < 5% | QA/platform |
| **Exploratory** | Human investigation | hours | — | Everyone |
| **Chaos / fault injection** | Failure behaviour under real faults | scheduled | — | Reliability |
| **Production verification** | Canaries, synthetic probes, shadow traffic | continuous | — | On-call |

**Rule:** push assertions down to the cheapest level that can catch the failure. A unit test for business logic, a contract test for schema compatibility, and one E2E per critical journey is usually enough.

---

## Unit Tests

- **Test behaviour, not implementation.** Assert on outputs and observable side effects, not private methods.
- **One reason to fail.** A test that fails for five reasons tells you nothing.
- **Deterministic.** Inject time, randomness, UUIDs, and clocks. No `sleep`.
- **Fast.** A unit test suite should run in seconds; if it does not, it is a component test in disguise.
- **Readable.** Arrange–Act–Assert; a test name that states the invariant.
- **No shared mutable state.** Tests must pass in any order and in parallel.

```java
@Test
void refundRejectsAmountAboveOrderTotal() {
    var order = anOrder().withTotal(5_000).build();
    var request = aRefund().withAmount(5_001).build();

    var result = refundService.refund(order, request);

    assertThat(result).isFailure(RefundError.AMOUNT_EXCEEDS_ORDER);
}
```

The test name is the specification. If you cannot name it clearly, the behaviour is not clear.

---

## Component and Integration Tests

Test the real infrastructure you depend on, at least once:

| Dependency | Test double | Real in component test? | Why |
|---|---|---|---|
| Database | In-memory/fake | Yes (Testcontainers) | SQL dialect, constraints, transactions |
| Message queue | In-memory | Yes | Ordering, retries, DLQ |
| Cache | Fake | Yes for eviction/serialization | TTL and encoding bugs |
| External HTTP API | WireMock/fake | No | Non-deterministic and rate-limited |
| Clock | Injected | — | Determinism |
| Filesystem | Temp dir | Yes | Permissions and path bugs |

Rules:

- **Migrations run in tests.** A schema that only works on a developer's machine is not a schema.
- **Test the failure path.** Timeouts, 5xx, malformed responses, duplicate delivery, partial writes.
- **Isolate data.** Each test gets its own schema/tenant; clean up or roll back.
- **No sleeping.** Use deterministic clocks and await conditions with a timeout.

---

## Contract Testing

Microservices break at the seams. Contract tests catch incompatible schemas before deploy:

- **Consumer-driven contracts** (Pact): the consumer declares expectations; the producer verifies them in CI.
- **Schema registry** (Avro/Protobuf/JSON Schema): compatibility rules enforced at publish time.
- **API diffing**: compare the OpenAPI spec against the previous version; fail on breaking changes.
- **Event contracts**: versioned event schemas, backward/forward compatibility, default values.

Contract tests do not replace integration tests; they make them cheaper by catching the common failure earlier.

---

## Property-Based and Mutation Testing

### Property-based testing

Instead of examples, state invariants and let the framework generate inputs:

```python
@given(st.lists(st.integers()), st.integers())
def test_encode_decode_roundtrip(values, seed):
    assert decode(encode(values, seed), seed) == values
```

Good for parsers, serializers, schedulers, and anything with algebraic properties (idempotency, commutativity, round-trip). Shrinking finds the minimal failing case.

### Mutation testing

Inject small faults into the code and check that tests fail. A mutation score (killed mutants / total) measures test *effectiveness*, not just coverage.

- Use it on critical modules, not the whole repo (it is slow).
- Target > 70% mutation score on core domain logic.
- Treat surviving mutants as missing assertions.

---

## Flaky Tests

A flaky test is worse than no test: it trains the team to ignore red builds.

| Cause | Fix |
|---|---|
| Time/clock | Inject a clock; freeze time |
| Randomness | Seed it; inject a generator |
| Order dependence | Isolate state; randomize order in CI |
| Async races | Await conditions, not sleeps |
| Shared ports/data | Allocate dynamically; namespace per test |
| External network | Mock or use a local container |
| Resource exhaustion | Limit parallelism; clean up |

Policy:

- **Quarantine immediately** on the second unexplained failure; do not let it block main.
- **Owner and deadline** for every quarantined test.
- **Track flake rate** weekly; a suite above ~1% flake is a reliability problem.
- **Never retry to green** without investigating; retries hide real races.

---

## CI Budgets and Test Selection

| Stage | Budget | What runs |
|---|---|---|
| Pre-commit | < 30 s | Lint, format, type check, fast unit tests |
| PR | < 10 min | Unit + affected component tests + contract checks |
| Merge | < 30 min | Full component + integration suite |
| Nightly | hours | E2E, mutation, chaos, performance, dependency scans |

Techniques:

- **Test impact analysis**: run tests affected by the changed files; keep a full nightly run as a backstop.
- **Parallelize** by shard; cache dependencies and build artifacts.
- **Fail fast** on lint/type errors before running the slow suite.
- **Surface the slowest tests** and fix or delete them.

A 45-minute PR pipeline is a productivity tax paid by every engineer, every day.

---

## Coverage: Use It, Do Not Worship It

| Metric | What it tells you | What it hides |
|---|---|---|
| Line coverage | Lines executed | Assertions, branches, behaviour |
| Branch coverage | Decision paths executed | Semantic correctness |
| Mutation score | Tests detect injected faults | Missing requirements |
| Critical-path coverage | Important flows tested | Everything else |

Rules:

- Set a **ratchet**, not a universal 100% target: coverage may not decrease.
- Require high coverage on domain logic, money, auth, and data migrations.
- Do not require coverage on generated code, DTOs, or trivial getters.
- Pair coverage with mutation testing on the critical 20%.

---

## Testing Distributed Systems

| Property | How to test |
|---|---|
| **Idempotency** | Send the same request twice; assert one side effect |
| **Retries** | Inject transient failures; assert bounded retries and no duplicates |
| **Timeouts** | Delay a dependency; assert the caller degrades correctly |
| **Partial failure** | Fail one of N calls; assert compensation/rollback |
| **Ordering** | Reorder/delay messages; assert the state machine converges |
| **Duplicates** | Deliver at-least-once; assert dedup |
| **Consistency** | Concurrent writers; assert the invariant under conflict |
| **Recovery** | Kill a node mid-operation; assert resume/checkpoint |

Techniques:

- **Fault injection** at the network, disk, and clock layers (Toxiproxy, Chaos Mesh).
- **Deterministic simulation** for complex protocols: a single-threaded simulator with a seeded scheduler (the FoundationDB approach).
- **Jepsen-style** consistency testing for databases and consensus systems.
- **Shadow traffic** and canaries for production verification.

The question is not "does it work when everything is up?" It is "what happens when one thing is down, slow, or duplicated?"

---

## Testing AI Systems

AI features add non-determinism and statistical correctness:

- **Contract tests** for schemas and tool interfaces (see [structured outputs](../../AI/ai-engineering/07-structured-outputs-and-tool-contracts.md)).
- **Golden-set evals** for quality, with confidence intervals (see [eval-driven development](../../AI/ai-engineering/02-eval-driven-development.md)).
- **Recorded traces** replayed as regression tests; pin model and prompt versions.
- **Adversarial tests** for prompt injection and unsafe output.
- **Property tests** for parsers/validators around model output.
- **Never assert exact model text**; assert constraints, rubric scores, and task outcomes.

The test oracle for an AI feature is a combination of schema assertions, evals, and state-based checks — not string equality.

---

## Metrics

| Metric | Target | Why |
|---|---|---|
| PR pipeline duration (p50) | < 10 min | Feedback loop |
| Flake rate | < 1% | Trust in red builds |
| Mutation score (critical modules) | > 70% | Test effectiveness |
| Escaped defects | Down quarter over quarter | Real quality |
| Coverage trend | Non-decreasing | Regression safety |
| Quarantined tests | 0 with no owner/deadline | Hygiene |
| Mean time to fix a red main | < 1 hour | Flow |

---

## Anti-Patterns

1. **Ice-cream cone.** Mostly E2E, few unit tests: slow, flaky, hard to diagnose.
2. **Coverage theatre.** 100% line coverage with no meaningful assertions.
3. **Testing the mock.** Asserting that a mock was called instead of that behaviour happened.
4. **Sleep-based waits.** The root cause of most flakiness.
5. **Shared test data.** Tests pass alone, fail together.
6. **Retry-to-green.** Hides races and erodes trust.
7. **No failure-path tests.** The happy path is the easy 20%.
8. **E2E for everything.** Minutes per run, ambiguous failures.
9. **Ignoring test runtime.** A slow suite is eventually skipped.
10. **No ownership of flaky tests.** They rot forever.

---

## FAANG Interview Callout

> **"How do you test a distributed payment system?"**
>
> "I use a portfolio, not a pyramid dogma. Unit tests for domain invariants — money arithmetic, state transitions. Component tests with a real database and queue via containers, including migrations. Contract tests between the payment service and its consumers, plus schema-registry compatibility for events. Integration tests for the saga, with fault injection for timeouts, duplicate delivery, and partial failure. A small number of E2E journeys for the critical path. And I test the properties that matter: idempotency under retry, exactly-once side effects with an idempotency key, and convergence after reordering. In production, canaries and reconciliation catch what tests cannot."

> **"How do you deal with flaky tests?"**
>
> "Quarantine on the second unexplained failure, assign an owner and a deadline, and track the flake rate as a first-class metric. The usual causes are time, randomness, order dependence, async races, and shared data; the fix is injection and isolation, not retries. I never retry to green without investigating, because that hides real races. A suite above about 1% flake is a reliability problem, not a nuisance."

> **"What is your coverage bar?"**
>
> "A ratchet, not a universal number. Coverage may not decrease, and I require high branch coverage plus mutation testing on the critical 20% — money, auth, data migrations, domain logic. Line coverage on DTOs and generated code is noise. The metric I actually care about is escaped defects and mutation score, because those measure whether the tests would catch a real regression."

---

## Related

- [Code review standards](01-code-review-standards.md) — the human gate
- [Engineering standards](07-engineering-standards.md) — production readiness
- [CI/CD pipeline design](../ci-cd/01-pipeline-design.md) — where tests run
- [Incident response](../processes/incident-response-playbook.md) — when tests miss
- [AI-generated code checklist](../code-review/08-ai-generated-code-checklist.md) — reviewing agent-authored tests
- [Eval-driven development](../../AI/ai-engineering/02-eval-driven-development.md) — the AI equivalent of a test suite

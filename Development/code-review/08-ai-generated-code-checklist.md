# 08 — AI-Generated Code Review Checklist

> Use this checklist when a pull request was substantially authored by a coding agent or an AI assistant. The goal is not to reject AI-generated code; it is to review it for the failure modes that AI produces: plausible but wrong logic, shallow tests, invented dependencies, and scope creep.

---

## Before You Review: Author Responsibilities

The human author — not the agent — owns the change. Before requesting review:

- [ ] I understand every line of the diff and can explain why it is there.
- [ ] I ran the tests locally and they fail without the change.
- [ ] The PR description states the problem, the approach, and the risks.
- [ ] The diff is under the team's size limit (e.g., 400 changed lines); otherwise it is split.
- [ ] Agent provenance is recorded (tool, model, prompt/issue link) per team policy.
- [ ] No unrelated refactors, formatting, or "improvements" are included.
- [ ] New dependencies are justified, verified, and license-checked.
- [ ] Security-sensitive paths (auth, crypto, payments, PII) are flagged for a specialist reviewer.

If the author cannot explain a line, the PR is not ready. "The agent wrote it" is not a review.

---

## Reviewer Checklist

### 1. Intent and Scope

- [ ] **`[BLOCK]`** The change solves the stated problem, not a nearby one.
- [ ] **`[BLOCK]`** The diff is minimal; no unrelated refactors or drive-by changes.
- [ ] **`[WARN]`** The approach matches existing patterns in the repo; if it diverges, the PR explains why.
- [ ] **`[WARN]`** Dead code, unused imports, and speculative abstractions are absent.
- [ ] **`[QUESTION]`** What would a simpler implementation look like? Could 200 lines be 50?

### 2. Correctness

- [ ] **`[BLOCK]`** The logic is understood by the reviewer, not merely plausible.
- [ ] **`[BLOCK]`** Edge cases are handled: empty, null, single element, duplicates, boundary values, negative numbers, overflow.
- [ ] **`[BLOCK]`** Error paths are handled: timeout, partial failure, retry, malformed input, concurrent modification.
- [ ] **`[BLOCK]`** Off-by-one and boundary conditions are correct (inclusive vs exclusive, `<` vs `<=`).
- [ ] **`[WARN]`** The code does not silently swallow exceptions or return misleading defaults.
- [ ] **`[WARN]`** Concurrency assumptions are explicit; shared state is protected or immutable.

### 3. Tests

- [ ] **`[BLOCK]`** Tests assert behaviour, not implementation details or mock interactions.
- [ ] **`[BLOCK]`** At least one test fails if the bug is reintroduced (mentally mutate the code).
- [ ] **`[BLOCK]`** Failure paths and edge cases are tested, not just the happy path.
- [ ] **`[WARN]`** Tests are deterministic: no sleeps, no real clock, no network, no order dependence.
- [ ] **`[WARN]`** Test names describe the invariant, not the method name.
- [ ] **`[WARN]`** Test data is minimal and readable; no giant fixtures copied from production.

**Test theater red flags:** tests that only assert no exception; tests that mock the unit under test; tests that assert a mock was called; snapshot tests with no semantic assertion; tests that duplicate the implementation.

### 4. Security

- [ ] **`[BLOCK]`** No secrets, tokens, keys, or PII in code, logs, comments, or test fixtures.
- [ ] **`[BLOCK]`** Authorization is enforced server-side, not just hidden in the UI.
- [ ] **`[BLOCK]`** All input is validated; SQL/commands/templates are parameterized or encoded.
- [ ] **`[BLOCK]`** No unsafe deserialization, `eval`, shell interpolation, or path traversal.
- [ ] **`[BLOCK]`** Crypto uses standard libraries and correct modes; no home-grown crypto.
- [ ] **`[WARN]`** New dependencies are verified to exist, are maintained, and have a compatible license.
- [ ] **`[WARN]`** Error messages do not leak internal paths, stack traces, or account existence.

### 5. Dependencies and Supply Chain

- [ ] **`[BLOCK]`** Every new package exists in the official registry and is the intended package (guard against hallucinated/slopsquatted names).
- [ ] **`[BLOCK]`** The lockfile is updated and the version is pinned.
- [ ] **`[WARN]`** The package is maintained (recent release, responsive issues), not abandoned.
- [ ] **`[WARN]`** The license is compatible with the product.
- [ ] **`[WARN]`** The dependency is necessary; the standard library or an existing dependency would not do.

### 6. Performance and Scalability

- [ ] **`[BLOCK]`** No unbounded loops, recursion, result sets, or memory growth on a hot path.
- [ ] **`[BLOCK]`** No N+1 queries or per-item network calls in a loop.
- [ ] **`[WARN]`** Database queries use indexes; migrations are online-safe for large tables.
- [ ] **`[WARN]`** Caches have TTLs, bounds, and invalidation.
- [ ] **`[WARN]`** The change does not turn an O(n) path into O(n²) silently.

### 7. Observability and Operations

- [ ] **`[WARN]`** New failure modes are logged with structured context and correct levels.
- [ ] **`[WARN]`** Metrics/traces are added for new critical paths.
- [ ] **`[WARN]`** Configuration is validated at startup; no hard-coded environment values.
- [ ] **`[WARN]`** The change is safe to deploy: backward compatible, feature-flagged if risky, rollback documented.
- [ ] **`[WARN]`** Runbook or alert changes are included if the operational surface changed.

### 8. Documentation and Maintainability

- [ ] **`[WARN]`** Public APIs, events, and schemas are documented and versioned.
- [ ] **`[WARN]`** Comments explain *why*, not *what*; no comments that restate the code.
- [ ] **`[WARN]`** Naming is consistent with the domain and the repo.
- [ ] **`[NIT]`** The code reads like the surrounding code, not like a different author's style.

---

## AI-Specific Red Flags

| Red flag | Why it matters | Action |
|---|---|---|
| Confident but wrong domain logic | The model optimizes for plausibility | Require a test that encodes the real invariant |
| Invented API/flag/parameter | Hallucinated interfaces fail at runtime | Verify against docs/source |
| Invented dependency | Supply-chain risk (slopsquatting) | Block until verified |
| Test that mirrors the implementation | Cannot catch regressions | Rewrite to assert behaviour |
| Large diff with unrelated cleanup | Review fatigue hides defects | Split the PR |
| "Defensive" code for impossible cases | Noise, complexity | Remove or justify |
| Silent fallback to a default | Hides failures | Fail loudly or log |
| Copy-pasted license header/code | Legal risk | License scan + provenance |
| No error handling on I/O | Production incident | Add timeout/retry/validation |
| Over-abstraction for one use | YAGNI violation | Simplify |

---

## How to Write the Review

Use the repo's severity labels:

- **`[BLOCK]`** — correctness, security, data loss, missing tests for changed behaviour, broken contract. Must fix before merge.
- **`[WARN]`** — should fix; author decides with justification.
- **`[NIT]`** — polish; not blocking.
- **`[QUESTION]`** — clarification; not a defect.
- **`[SUGGESTION]`** — optional alternative.

Examples:

> `[BLOCK]` This refund path does not check that the amount is ≤ the original charge. A model-generated caller can pass any integer. Add the invariant and a test that fails on the current code.

> `[BLOCK]` `left-pad-utils` is not the package we use, and I cannot find it in the registry. Please use the existing `string-utils` helper.

> `[WARN]` The test asserts the repository mock was called, so it will pass even if the query is wrong. Can we assert the persisted state instead?

> `[QUESTION]` Why does this retry on a 400? It looks non-retryable, and the retry could duplicate the side effect.

---

## The One Question That Matters

> **"If this code were wrong, would our tests and monitoring tell us before a customer did?"**

If the answer is no, the PR is not ready — regardless of who or what wrote it.

---

## Related

- [AI-assisted software engineering](../../AI/ai-engineering/09-ai-assisted-software-engineering.md) — the organizational rollout
- [General review checklist](02-general-checklist.md) — language-agnostic baseline
- [Security checklist](04-security-checklist.md) — deeper security review
- [Testing strategy](../best-practices/08-testing-strategy.md) — building the oracle
- [Code review standards](../best-practices/01-code-review-standards.md) — review culture

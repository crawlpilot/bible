# 09 — AI-Assisted Software Engineering

> **Key insight.** Coding agents do not remove engineering rigor; they move the bottleneck from typing to **specifying, reviewing, and owning**. A team that adopts them without changing its review and test practices does not ship faster — it ships more defects, faster.

---

## What Changed

| Era | Unit of work | Bottleneck | Failure mode |
|---|---|---|---|
| Autocomplete (2021–2023) | Line / function | Typing | Plausible but wrong snippets |
| Chat-assisted (2023–2024) | Function / file | Context gathering | Copy-paste without understanding |
| Coding agents (2025–2026) | Task / PR | Specification + review | Large, plausible, under-tested diffs |

An agent can now read a repo, plan a change, edit multiple files, run tests, and open a PR. The constraint is no longer generation capacity. It is:

1. **Can you specify the task precisely enough?**
2. **Can you review the diff faster than you could write it?**
3. **Does the test suite actually catch the failure modes?**

If the answer to (3) is no, the agent's speed becomes a liability.

---

## Where Agents Help — and Where They Do Not

| Task | Agent fit | Why |
|---|---|---|
| Boilerplate, CRUD, glue code | High | Pattern-heavy, low ambiguity |
| Test generation from existing behaviour | High | Abundant context, verifiable output |
| Mechanical refactors / migrations | High | Well-defined transformation, compiler/tests verify |
| Reading an unfamiliar codebase | High | Summarization and navigation |
| Incident summarization / log triage | High | Pattern recognition over text |
| Documentation from code | Medium | Needs review for accuracy |
| Bug fix with a reproducible test | Medium | Test provides the oracle |
| New feature in a well-understood area | Medium | Spec quality determines success |
| Cross-service invariants | Low | Requires system-wide context and judgment |
| Security-critical authorization | Low | Subtle, adversarial, high cost of error |
| Performance tuning | Low | Needs measurement and hardware intuition |
| Ambiguous product requirements | Low | The agent will invent a spec |
| Architecture / trade-off decisions | Low | Accountability and context cannot be delegated |

**Rule:** the more executable the oracle (tests, compiler, schema, benchmark), the better the agent fit. The more the task depends on tacit context and judgment, the worse.

---

## SDLC Integration

```mermaid
flowchart LR
    I[Issue + acceptance criteria] --> P[Agent plan]
    P --> H{Human approves plan?}
    H -->|no| I
    H -->|yes| A[Agent edits in sandbox]
    A --> T[Run tests + linters + SAST]
    T -->|fail| A
    T -->|pass| PR[Open small PR<br/>with rationale + test evidence]
    PR --> R[Human review]
    R -->|changes| A
    R -->|approve| M[Merge]
    M --> D[Deploy behind flag]
    D --> O[Observe + rollback]
```

Guardrails that must exist before broad rollout:

- Branch protection; no direct pushes to main.
- Required CI: unit, integration, lint, type check, SAST, secret scan, license scan.
- Small PR limit (e.g., < 400 changed lines) for agent-authored changes.
- Provenance: mark agent-authored commits/PRs; the human author remains accountable.
- Sandboxed execution with no production credentials.
- Audit log of prompts, tool calls, and file changes.
- Cost budget per agent session.

---

## The Review Checklist for AI-Generated Code

| Area | Check |
|---|---|
| **Intent** | Does the diff solve the stated problem, or a nearby problem? |
| **Correctness** | Are edge cases handled? Is the logic understood by the reviewer, not just plausible? |
| **Tests** | Do tests assert behaviour, or merely execute code? Would they fail if the bug were reintroduced? |
| **Security** | Input validation, authz, injection, secrets, dependency trust |
| **Error handling** | Timeouts, retries, partial failure, idempotency |
| **Performance** | N+1 queries, unbounded loops, memory growth, hot paths |
| **Dependencies** | Does the package exist? Is it maintained? Is the license compatible? |
| **Consistency** | Does it follow the repo's patterns and naming? |
| **Scope** | Is the diff minimal, or did the agent refactor unrelated code? |
| **Provenance** | Is the prompt/context recorded? Can the change be reproduced? |

**The hardest review failure:** code that looks idiomatic, compiles, and passes shallow tests but encodes a wrong assumption. Reviewers must read for intent, not style.

---

## Measuring Productivity Without Fooling Yourself

| Metric | Use | Trap |
|---|---|---|
| DORA: lead time, deployment frequency, change failure rate, MTTR | Team-level delivery health | Attributing changes to AI without a control |
| PR review latency | Bottleneck detection | Faster review can mean shallower review |
| PR size | Reviewability | Small PRs can hide missing work |
| Rework rate (changes requested, revert rate) | Quality signal | Punishes legitimate iteration |
| Test coverage / mutation score | Test effectiveness | Coverage is not correctness |
| Escaped defects | Outcome quality | Needs a stable definition |
| Developer satisfaction / cognitive load | Sustainability | Self-reported; use longitudinally |
| Adoption (weekly active, tasks delegated) | Rollout health | Vanity if quality is flat |

**Do not use lines of code, commits, or number of PRs.** They reward volume and punish deletion, which is often the right change.

A credible evaluation uses a **staggered rollout** or A/B by team, with pre-registered primary metrics (change failure rate, lead time, review latency) and a qualitative component. Without a control, you are measuring enthusiasm.

---

## Risks and Controls

| Risk | Example | Control |
|---|---|---|
| **Data leakage** | Agent pastes proprietary code into a consumer tool | Approved tools only; DLP; zero-retention contracts; local models for sensitive repos |
| **Insecure code** | Agent uses string concatenation for SQL | SAST in CI; security review for auth/crypto paths; secure coding rules in context |
| **Hallucinated dependencies** | Agent imports a package that does not exist; attacker registers it ("slopsquatting") | Private registry; dependency allowlist; lockfile review; verify package provenance |
| **Test theater** | Tests assert mocks, not behaviour | Mutation testing; require integration tests for critical paths |
| **Scope creep** | Agent refactors unrelated modules | Diff size limits; plan approval; review scope |
| **Over-reliance** | Engineers cannot explain the change | Author accountability; review questions; pair on complex changes |
| **License contamination** | Agent reproduces GPL code | License scanner; provenance; code similarity check |
| **Prompt injection via repo** | Malicious comment tells the agent to exfiltrate secrets | Treat repo content as untrusted; sandbox; no secrets in the workspace |
| **Shadow AI** | Engineers use unapproved tools | Provide a sanctioned path; measure and educate, do not just block |

---

## The Internal Coding Agent Platform

If you build or operate one, the architecture mirrors the [agent execution platform](../../HLD/designs/agent-execution-platform.md):

| Component | Responsibility |
|---|---|
| Repo index | Semantic + symbol search; incremental updates on push |
| Context builder | Selects files, tests, docs, and conventions within a token budget |
| Planner | Produces a plan and file-level diff before editing |
| Sandbox | Isolated checkout, no prod creds, network allowlist, CPU/time limits |
| Tool layer | Read/write, test runner, linter, git, issue tracker — scoped permissions |
| Verifier | Runs tests, type checks, SAST; feeds failures back |
| Review packager | Small PR, rationale, test evidence, risk notes |
| Telemetry | Prompts, tool calls, tokens, cost, accepted/rejected diffs |
| Policy | Model allowlist, data residency, retention, per-team budgets |

**Model Context Protocol (MCP)** is the emerging standard for connecting agents to tools and data sources. Treat an MCP server as an untrusted integration: pin versions, review its permissions, sandbox its execution, and log every call. A tool server with broad filesystem or network access is a supply-chain risk.

---

## Team Practices That Make Adoption Work

1. **Write an `AGENTS.md` / repository guide.** Build commands, test commands, conventions, architecture map, "do not touch" areas, and review expectations. Agents read it; humans benefit too.
2. **Keep tasks small.** A clear issue with acceptance criteria and a failing test is the highest-signal input.
3. **Provide examples.** Link to a canonical implementation of the pattern you want.
4. **Require a plan first** for multi-file changes; review the plan, not just the diff.
5. **Make the oracle executable.** Tests, schemas, linters, and benchmarks are what turn agent output into verifiable work.
6. **Review the test, not just the code.** Ask: would this test fail on the bug?
7. **Track rework, not just output.** A rising change-failure rate is the signal to slow down.
8. **Celebrate deletion.** The best agent-assisted PR is often a simplification.
9. **Keep a human owner.** "The agent wrote it" is not an accountability model.
10. **Run a quarterly retrospective** on what worked, what failed, and which tasks should not be delegated.

---

## Rollout Plan: 30 / 60 / 90 Days

| Phase | Goal | Actions | Exit criteria |
|---|---|---|---|
| **0–30 days** | Safe pilot | 10–20 engineers; approved tools; repo guide; baseline DORA; security review | No data-leak incidents; baseline captured |
| **31–60 days** | Workflow fit | Plan-first workflow; small PR policy; SAST + secret scanning; weekly review of agent PRs | Change failure rate not worse; review latency measured |
| **61–90 days** | Scale | Team-level budgets; internal agent platform or sanctioned vendor; training; metrics dashboard | Adoption > 50% of pilot teams; no quality regression; cost per team known |

Do not scale on enthusiasm. Scale on evidence that change failure rate and review latency are stable or improving.

---

## Interview Callout

> **"How would you roll out AI coding agents to 500 engineers?"**
>
> "I would treat it as a socio-technical rollout, not a tool purchase. First, pick a sanctioned tool with the right data-retention and residency terms, and give engineers a safe path so shadow AI does not fill the vacuum. Second, invest in the oracle: tests, type checks, SAST, secret scanning, and small PRs. Third, change the workflow — plan first, small diffs, agent-authored PRs reviewed for intent, with a human owner. Fourth, measure DORA plus review latency, rework, and escaped defects against a baseline, not lines of code. I would pilot with 10–20 engineers, publish what works, and scale only if change failure rate is stable. The biggest risk is not that the agent writes bad code; it is that the organization stops reviewing carefully because the code looks plausible."

> **"What tasks would you not delegate to a coding agent?"**
>
> "Anything where the oracle is weak and the failure cost is high: authorization and crypto changes, cross-service invariants, performance tuning in a hot path, ambiguous product requirements, and architecture decisions. I might use an agent to gather context or draft options, but a human owns the decision and the review. The rule is simple: delegate where you can verify cheaply; keep judgment where verification is expensive."

> **"How do you measure whether it helped?"**
>
> "A staggered rollout with pre-registered metrics: lead time, change failure rate, review latency, rework rate, and escaped defects, plus developer cognitive load. I would not use lines of code or PR count. If lead time improves but change failure rate rises, we traded quality for speed and the rollout is not working. The qualitative signal matters too — if engineers feel they are reviewing more than building, the workflow is wrong, not the model."

---

## Related

- [Agent execution platform HLD](../../HLD/designs/agent-execution-platform.md) — sandboxed tool use at scale
- [Code review standards](../../Development/best-practices/01-code-review-standards.md) — the human process this augments
- [AI-generated code checklist](../../Development/code-review/08-ai-generated-code-checklist.md) — a practical review checklist
- [Guardrails and AI security](04-guardrails-and-ai-security.md) — prompt injection via repos and tools
- [Developer productivity metrics](../../Development/workflows/08-developer-productivity-metrics.md) — measurement pitfalls

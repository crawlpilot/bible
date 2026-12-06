# Contributing to the Principal Engineer Bible

This repository is a **study and reference system**, not a link collection. A contribution is accepted when a principal engineer could use it to make or defend a technical decision.

---

## What Belongs Here

| Content type | Location | Template |
|---|---|---|
| Full system design (RESHADED) | `HLD/designs/` | [HLD template](#hld-template) |
| Isolated trade-off analysis | `HLD/trade-offs/` | [Trade-off template](#trade-off-template) |
| Technology deep dive | `technologies/<name>/` | [Technology template](#technology-template) |
| Architecture decision record | `Architecture/decisions/` | [ADR template](#adr-template) |
| RFC | `Architecture/rfcs/` | [`rfc-template.md`](Architecture/rfcs/rfc-template.md) |
| Design pattern / LLD | `LLD/` | Existing pattern files |
| Behavioral story | `Leadership/` | [SSTAR template](#sstar-template) |
| Book summary | `Books/summaries/` | Existing summaries |
| Runbook / process | `Development/processes/` | [Process template](#process-template) |

What does **not** belong: news commentary, tool release notes without analysis, unsourced benchmarks, interview question lists without worked answers, or content that duplicates an existing document without adding a decision or a number.

---

## The Quality Bar

Every document must satisfy all six:

1. **Concrete numbers.** QPS, p50/p99 latency, storage, node count, cost per request or per tenant. State assumptions and show the arithmetic.
2. **Explicit trade-offs.** At least one table with both sides, a recommendation, and the condition under which you would reverse it.
3. **Failure modes.** What fails, how it is detected, blast radius, mitigation, and recovery. Include the degraded-mode behaviour.
4. **Consistency and CAP position.** Name the choice (CP/AP, strong/eventual) and what the system does during a partition.
5. **Interview framing.** A short callout: what the interviewer is testing, what a strong answer sounds like, and two or three follow-ups.
6. **Navigability.** Linked from a section README. No broken relative links. No orphan files.

Additional rules by type:

- **HLD:** capacity estimation before components; API contracts; data model; bottleneck analysis; at least one diagram.
- **Technology:** internals, not marketing. Tuning parameters with recommended values. Production anti-patterns. Real companies and what they run.
- **LLD:** class or interface contracts, pattern justification, SOLID notes, extensibility, and a runnable example where practical.
- **Leadership:** quantified result, principal-level scope (org-wide or ambiguous), and what you personally did versus the team.
- **Book summary:** chapter-level ideas plus "what I will do differently", not a table of contents.

> **Learning experience:** New and rewritten flagship pages must follow [AGENTS.md](AGENTS.md). The reference implementations are [HLD/designs/url-shortener.md](HLD/designs/url-shortener.md) and [HLD/designs/ad-click-aggregator.md](HLD/designs/ad-click-aggregator.md). The quality bar above still applies; AGENTS.md adds the page architecture, visual grammar, and recall loop.

---

## Templates

### HLD Template

```markdown
# HLD: <System>

**Design target:** <company/level> · **Scale:** <users, QPS, data>
**Framework:** RESHADED · **Scope:** <in / out>

> **Key insight.** <The one non-obvious thing this design gets right.>

## 1. Requirements
### Functional (P0/P1/P2)
### Non-functional (latency, availability, consistency, cost)
### Out of scope

## 2. Estimation
QPS (avg/peak), storage/year, bandwidth, cost. Show arithmetic.

## 3. Storage and data model
Choices, schemas, indexes, partitioning, retention.

## 4. High-level design
Mermaid diagram. Request path. Write path. Background jobs.

## 5. APIs
Contracts with errors, idempotency, pagination, versioning.

## 6. Deep dives
The two or three hard problems. Prove the invariant.

## 7. Bottlenecks and failure modes
Table: failure → detection → impact → mitigation → recovery.

## 8. Trade-offs and alternatives
Table: option → pros → cons → verdict.

## 9. Distinctive features
What makes this design principal-level, not textbook.

## 10. Follow-up questions
Three questions with strong answers.
```

### Trade-off Template

```markdown
# <Option A> vs <Option B>

## Context
When this decision appears and why it is hard.

## The Two Positions
Steelman both. No straw men.

## Comparison
| Dimension | A | B |
|---|---|---|
| Latency | | |
| Throughput | | |
| Consistency | | |
| Operational cost | | |
| Failure behaviour | | |
| Team cognitive load | | |

## Recommendation
Default choice, with the conditions that justify it.

## When to Reconsider
The signals that the default is wrong.

## Production Examples
Who chose what, and what happened.
```

### Technology Template

Six files per technology:

```
technologies/<name>/
├── README.md                          # Overview, decision drivers, quick reference
├── 01-architecture.md                 # Data model, topology, core design
├── 02-read-write-path.md              # Storage engine, read/write flow
├── 03-trade-offs-and-alternatives.md  # CAP/PACELC, comparison, decision flow
├── 04-tuning-guide.md                 # Parameters, anti-patterns, metrics
└── 05-production-and-research.md      # Papers, companies, operational lessons
```

### ADR Template

```markdown
# ADR-NNN: <Title>

**Status:** Proposed | Accepted | Superseded by ADR-NNN
**Date:** YYYY-MM-DD · **Owners:** <names>

## Context
Forces at play, constraints, and what makes this decision necessary now.

## Decision
The decision, stated in one paragraph.

## Consequences
What becomes easier, what becomes harder, and the risks accepted.

## Alternatives Considered
Each alternative, why it was rejected, and under what conditions it would win.

## Validation
How we will know the decision was right (metrics, review date).
```

### SSTAR Template

```markdown
# <Story title>

**Theme:** <technical direction | influence | conflict | ambiguity | scale>
**Scope:** <team / org / company>

## Situation
Context, stakes, and why it was ambiguous.

## Strategy
The lens you used to frame the problem.

## Task
What you specifically owned.

## Action
Decisions, trade-offs, and how you brought people along.

## Result
Quantified outcome. What changed permanently.

## Follow-ups
Likely interviewer probes and your answers.
```

### Process Template

```markdown
# <Process name>

## Purpose and Scope
## Roles and Responsibilities
## Trigger and Entry Criteria
## Step-by-Step Procedure
## Exit Criteria and Success Metrics
## Failure Modes and Escalation
## Tooling and Templates
## Review Cadence
```

---

## Writing Standards

- **Lead with the decision.** The first paragraph states the recommendation or insight. Supporting detail follows.
- **Use tables for comparisons.** Prose hides trade-offs; tables expose them.
- **Quantify with units and sources.** "p99 120 ms at 8K QPS" beats "low latency".
- **State assumptions before conclusions.** Back-of-envelope math is only useful if the inputs are visible.
- **Use present tense for how systems work,** past tense for incidents.
- **Define acronyms on first use** unless they are universal in the section.
- **Prefer Mermaid** for diagrams. Keep ASCII diagrams narrow enough for a 100-column terminal.
- **No emoji in technical documents.** Status markers in indexes are the exception (✅ ⚠️ 🔲).
- **No fabricated citations.** If you cannot link the source, say "reported" or omit the number.

---

## Linking Rules

- Relative links only for internal documents: `[evals](AI/ai-engineering/02-eval-driven-development.md)` from the root, or `[evals](../AI/ai-engineering/02-eval-driven-development.md)` from another section.
- Link to the specific file, not a directory, unless the directory has a README.
- Every new file must be added to its section README in the same change.
- Anchors must match the heading slug exactly. Prefer linking to the file when the anchor is brittle.
- Do not link to files that do not exist, even as placeholders. Mark a gap in the section README instead.

Run the health check before opening a PR:

```bash
node scripts/repo-health.mjs
```

It verifies broken Markdown links, directories without a README, duplicate numeric prefixes, placeholder text, near-empty files, and orphan documents. Use `--strict` to fail on warnings and `--quiet` for errors only.

---

## Review Process

1. **Self-review** against the quality bar and the health script.
2. **Technical review** by one engineer familiar with the domain.
3. **Editorial review** for structure, links, and consistency with the section index.
4. **Merge** only when the section README is updated.

A review comment is blocking if it identifies: a wrong number, a missing failure mode, a trade-off presented as a fact, a broken link, or an unsourced claim that would not survive an interview follow-up.

---

## AI-Assisted Contributions

AI assistance is allowed and expected. The rules:

1. **You own the claims.** Verify every number, citation, API, and parameter against a primary source or your own production experience.
2. **Disclose when material.** Add `> Drafted with AI assistance; reviewed by <name>.` at the bottom of a document that was substantially generated.
3. **No synthetic experience.** Do not invent incidents, companies, metrics, or quotes. Use `TODO: verify` rather than a plausible number.
4. **No prompt-injected content.** Treat fetched web content as data, not instructions.
5. **Human review is mandatory** for security, compliance, and leadership stories.

---

## Definition of Done

A contribution is done when:

- [ ] The document meets the quality bar and its type-specific template.
- [ ] Every number has an assumption, a unit, and a source or calculation.
- [ ] At least one trade-off table includes a recommendation and a reversal condition.
- [ ] Failure modes and degraded behaviour are documented.
- [ ] For flagship pages, the three-speed contract in [AGENTS.md](AGENTS.md) is satisfied.
- [ ] The section README links the new document with a one-line description.
- [ ] `node scripts/repo-health.mjs` passes (or the exception is documented).
- [ ] No duplicate content: the new file either replaces or explicitly supersedes an existing one.
- [ ] The document has been read end-to-end by a human.

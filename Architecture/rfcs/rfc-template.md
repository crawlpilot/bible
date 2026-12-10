# RFC-[NNN]: [Title]

**Status**: Draft | In Review | Accepted | Rejected | Superseded
**Author(s)**: [Name]
**Reviewers**: [Name], [Name]
**Deciders**: [Name]
**Target Date**: YYYY-MM-DD

## Problem

What specific problem are we solving? Describe the user, system, or operational pain in measurable terms.

## Motivation

Why is this worth changing now? What breaks if we do nothing? What business or technical constraint forces the change?

## Goals

- [Goal 1]
- [Goal 2]
- [Goal 3]

## Non-Goals

- [Explicit out of scope item 1]
- [Explicit out of scope item 2]

## Detailed Design

Describe the proposed design in enough detail that another engineer could implement it. Include diagrams if helpful.

### Architecture

### Data Flow

### Interfaces / APIs

### Operational Considerations

## Trade-offs

| Dimension | Benefit | Cost |
|-----------|---------|------|
| [Dimension 1] | [Benefit] | [Cost] |
| [Dimension 2] | [Benefit] | [Cost] |

## Alternatives Considered

### Option A

Why was it not chosen?

### Option B

Why was it not chosen?

## Rollout Plan

1. [Phase 1]
2. [Phase 2]
3. [Phase 3]

## Success Metrics

- [Metric 1]
- [Metric 2]
- [Metric 3]

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| [Risk 1] | [Mitigation] |
| [Risk 2] | [Mitigation] |

---

## Interactive Self-Check

Use these before you circulate a draft. Each answer is the standard a reviewer will apply.

<details>
<summary>What makes the Problem section reviewable?</summary>

A number, a source, and a consequence. "P99 checkout latency is 2.4 s at the 95th percentile of the day, from 400 ms a quarter ago, and the abandonment rate rises with it" is reviewable. "Checkout is slow" is not. If you cannot measure the problem, the RFC cannot prove it was solved.

</details>

<details>
<summary>Why is Motivation separate from Problem?</summary>

Problem states what is wrong; Motivation states why now. The difference matters because teams live with problems for years. The motivation is the forcing function — a contract deadline, a cost curve, an incident, a dependency being retired — and it is what makes the status quo unacceptable rather than merely imperfect.

</details>

<details>
<summary>Why does Non-Goals deserve its own section?</summary>

Because scope creep is the most common reason a cross-team RFC stalls. A named non-goal lets a reviewer say "that is out of scope" without arguing about the design, and it protects the author from being asked to solve every adjacent problem in one proposal. A good non-goal is something a reasonable person would assume is included.

</details>

<details>
<summary>What separates a design from a sketch?</summary>

The failure path. A design that describes the happy path only is a sketch, no matter how detailed the diagram. The reviewer needs to know what happens when a step fails, what the retry or compensation is, what the blast radius is, and how the system behaves under load. Interfaces and data flow are the minimum; failure behaviour is the proof.

</details>

<details>
<summary>What makes a trade-off row honest?</summary>

The cost column names a real, owned cost: a migration the team must do, a latency budget that grows, an operational surface that needs on-call. If the cost column contains "slightly more complex", the row is decorative. The reader should be able to say who pays and when.

</details>

<details>
<summary>Why must the rollout have a reversible first phase?</summary>

Because the first phase is where the assumptions meet reality. A reversible step — a feature flag, a shadow read, one service, one percent of traffic — lets the team stop without a rollback project. A rollout whose first phase cannot be undone is a commitment disguised as a plan.

</details>

<details>
<summary>What is a falsifiable success metric?</summary>

One that can fail. "Reduce setup time from 3 days to 4 hours for 80% of new services" can be measured and missed. "Improve developer experience" cannot. Each metric needs a baseline, a target, a source, and a date, or it is a slogan with a number attached.

</details>

<details>
<summary>What is the most commonly missing risk?</summary>

The risk created by the proposal itself. Authors list external risks — a vendor outage, a dependency delay — and omit the new failure domain they are introducing: a shared component, a new single point of failure, a migration that must run twice. The reviewer's question is "what does this make worse", and the answer belongs in the table.

</details>

### The Three Failure Modes

| Failure | What it looks like | Fix |
|---|---|---|
| **The solution in search of a problem** | The design is detailed; the problem is a paragraph of adjectives | Write the number and the consequence first |
| **The unfalsifiable rollout** | Phases with no metric and no stop condition | Add a baseline, a target, and a rollback per phase |
| **The hidden scope** | Non-goals are empty, so reviewers assume everything is included | Name the adjacent work you are explicitly not doing |

### Confidence Check

- [ ] 1 — I can state the problem with a number
- [ ] 2 — I can explain why now
- [ ] 3 — I can describe the failure path
- [ ] 4 — I can name who pays the cost
- [ ] 5 — I can write a reversible rollout with a stop condition

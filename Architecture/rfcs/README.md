# RFCs — Architecture Proposals and Rollout Plans

> **An RFC is not a design document with a comment thread. It is the artifact that turns "we should" into "we will, in this order, with this fallback".**

**Reading time:** 60 seconds for the bar, 45 minutes to write one.

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The RFC bar](#the-rfc-bar) | The five things a proposal must contain |
| **⏱️ 10 minutes** | [RFC-001](rfc-001-observability-standardization.md) | A worked cross-team rollout |
| **🧠 45 minutes** | [The template](rfc-template.md) + [the review guide](../decisions/adr-review-and-socialisation.md) | A proposal that survives review |

### 🧭 Your Progress

- [ ] Know when an RFC is the right artifact
- [ ] Read the template
- [ ] Read the worked RFC
- [ ] Write the rollout and fallback
- [ ] Run the review

---

## Contents

| File | Topic | Use it for |
|---|---|---|
| [rfc-template.md](rfc-template.md) | Reusable RFC structure | Starting a new proposal |
| [rfc-001-observability-standardization.md](rfc-001-observability-standardization.md) | Worked cross-team telemetry rollout | Seeing the structure applied |

---

## When to Write an RFC

An RFC is the right artifact when **all** of these are true:

- The change affects multiple services or teams.
- The rollout has operational risk.
- There are meaningful alternatives worth comparing.
- The decision needs visible buy-in from reviewers and stakeholders.
- The implementation will take more than one sprint or require phased adoption.

If the change is local and reversible, write a short design note. If the question is "which option do we choose", write an [ADR](../decisions/README.md). If it is "how do we roll this out across teams", write an RFC.

| Artifact | Answers | Owner | Lifespan |
|---|---|---|---|
| **ADR** | Which option did we choose, and why? | Decider | Permanent; superseded |
| **RFC** | What are we proposing, how will it roll out, and who agrees? | Author | Until the rollout closes |
| **Design doc** | How does it work, in enough detail to build? | Engineering lead | The project |
| **Runbook** | What do we do when it breaks? | On-call | Until replaced |

---

## The RFC Bar

A proposal is reviewable when it has:

| Element | Test |
|---|---|
| **Problem statement** | Concrete and measurable: a number, an incident, a cost |
| **Motivation** | Why the status quo is insufficient, not just uncomfortable |
| **Design** | Detailed enough to assess implementation risk |
| **Trade-offs** | Explicit: what gets harder, who pays |
| **Rollout** | Phases, validation, fallback, and a success metric |
| **Ownership** | Who builds it, who operates it, who approves each phase |

> **The one question:** what is the smallest reversible step, and what would make you stop after it?

A proposal without a stop condition is a commitment disguised as a plan.

---

## The Lifecycle

```mermaid
flowchart LR
    P[Problem<br/>with a number] --> D[Draft]
    D --> R[Review<br/>5 days]
    R -->|revise| D
    R -->|approve| I[Phase 1<br/>reversible]
    I --> V{Success<br/>metric met?}
    V -->|yes| N[Phase 2]
    V -->|no| X[Rollback]
    N --> C[Close the RFC<br/>record the outcome]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class P client
    class D,R,I,N write
    class V,C storage
    class X risk
```

**What to notice:** every phase has a success metric and a rollback. The RFC closes when the rollout ends, but the ADR it produces stays.

---

## The Review Checklist

- [ ] The problem has a number and a source.
- [ ] The alternatives include "do nothing" with its cost.
- [ ] The design names the failure mode and the blast radius.
- [ ] The rollout has a reversible first phase.
- [ ] Each phase has a success metric and a stop condition.
- [ ] The fallback is tested, not hypothetical.
- [ ] The owners for build and operate are named.
- [ ] The security, cost, and data implications are stated.
- [ ] The decision this produces will be recorded as an ADR.

---

## Gap List

| Gap | Why it matters | Next step |
|---|---|---|
| A rejected RFC | The folder has one accepted proposal; no record of a declined one | Add a rejection with the constraints that killed it |
| A migration RFC | RFC-001 is a standards rollout; no schema or platform migration | Add a phased migration with a failed-backfill branch |
| RFC-to-ADR linkage | The relationship is described, not demonstrated | Add an example where an RFC produces two ADRs |
| Review SLAs | The 5-day window is stated, not enforced | Add a review cadence and an escalation path |

---

## Related

- [RFC template](rfc-template.md) — the structure
- [RFC-001: Observability standardization](rfc-001-observability-standardization.md) — the worked example
- [ADR index](../decisions/README.md) — the decisions an RFC produces
- [ADR review and socialisation](../decisions/adr-review-and-socialisation.md) — the review mechanics
- [Architecture review playbook](../architecture-review-playbook.md) — the technical interrogation
- [Architecture](../README.md) — the section home

---

### Confidence Check

- [ ] 1 — I can tell an RFC from an ADR
- [ ] 2 — I can state the problem with a number
- [ ] 3 — I can write a reversible first phase
- [ ] 4 — I can name who pays the cost
- [ ] 5 — I can define a falsifiable success metric

---

*Calibrated to: Principal Engineer cross-team work — a measured problem, a reversible first phase, a success metric, and an ADR at the end.*

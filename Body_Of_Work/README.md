# Body of Work

> **A project you finished is not a story you can tell. The gap between them is evidence.**
>
> This folder holds first-person architecture case studies, the method that turns work into them, and the template that keeps them honest.

**What lives here:** delivered projects written as decisions, numbers, and failures — plus the method and template for writing your own.<br>
**What does not:** résumé bullets, project summaries without outcomes, or stories where nobody disagreed and nothing was given up.<br>
**Reading time:** 60 seconds to pick a document, 45 minutes to build one case study, 2–4 hours to write a full one.

---

## Start Here

| If you are | Read | You will get |
|---|---|---|
| **Writing up a project** | [Case-study playbook](case-study-playbook.md) | The evidence ladder, the so-what ladder, and the 12 probes |
| **Starting from a blank page** | [Case-study template](case-study-template.md) | A parameter block, 15 sections, and a submission checklist |
| **Preparing a platform story** | [Thanos global metrics platform](thanos-global-metrics-platform.md) | Capacity math, a silent singleton failure, and adoption without a mandate |
| **Preparing a migration story** | [CloudWatch to OpenTelemetry](cloudwatch-to-opentelemetry-migration.md) | A before/after with billing evidence and an 87% cardinality cut |
| **Preparing a workflow story** | [Maker-checker on Temporal](maker-checker-temporal-workflow.md) | Durable state, human-in-the-loop timers, and why a DB state machine fails |
| **Rehearsing the four-minute version** | [My story bank](../Leadership/my-stories/README.md) | The narrative cut of each project, with a theme matrix |

---

## The Documents

| Document | What it is | One number to remember |
|---|---|---|
| [Case-study playbook](case-study-playbook.md) | The method: six evidence tiers, three formats, the so-what ladder, the failure story, the rubric | **6** evidence tiers — memory is the weakest |
| [Case-study template](case-study-template.md) | The fill-in artifact: parameter block, 15 sections, pre-submission checklist | **12** parameters drive every number |
| [Thanos global metrics platform](thanos-global-metrics-platform.md) | 40 clusters, 30M series, a global query tier over object storage, 19-month rollout | **1** compactor per bucket, and it fails silently |
| [CloudWatch to OpenTelemetry](cloudwatch-to-opentelemetry-migration.md) | 40+ services, 6 teams, a collector pipeline replacing direct vendor SDKs | **87%** fewer metric streams |
| [Maker-checker on Temporal](maker-checker-temporal-workflow.md) | A four-eyes approval workflow spanning days, on durable execution | **9** states, **30-day** execution timeout |

---

## Reading Paths

### The 45-minute version — write one case study

1. Read [the playbook's evidence ladder](case-study-playbook.md#level-1--the-evidence-ladder) (10 min).
2. Open [the template](case-study-template.md) and fill only the parameter block (20 min).
3. Write the hook and the 30-second version (15 min).

Stop there. If the hook is weak, the rest of the document will be a status report.

### The half-day version — a defensible case study

Work through the template in order, then score the result with the [rubric](case-study-playbook.md#the-rubric). Below 3 on any dimension, rewrite that section before rehearsing.

### The full-loop version — eight to ten stories

1. [The playbook](case-study-playbook.md) end to end.
2. One case study per major project, using the template.
3. Cut each into a four-minute narrative in [the story bank](../Leadership/my-stories/README.md).
4. Cover the theme matrix: technical judgment, influence, conflict, failure, incidents, developing others.

---

## The Method in One Screen

```mermaid
flowchart LR
    P[Project] --> E[Evidence<br/>tickets, bills, panels]
    E --> C[Case study<br/>this folder]
    C --> N[4-min narrative]
    C --> D[Design deep dive]
    C --> F[Failure story]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class P client
    class E,C write
    class N,D,F read
```

**One source, three views.** The case study is the source of truth. The narrative, the deep dive, and the failure story are cuts of it, so they cannot contradict each other inside one interview loop.

### What Separates a Case Study From a Résumé Line

| Résumé line | Case study |
|---|---|
| "Migrated 40 services to OpenTelemetry" | "40 services emitted directly to the vendor, so cost grew with every deploy" |
| "Reduced costs" | "14,200 metric streams → 1,800; $5,600 → $980/month, from the AWS bill" |
| "Led the project" | "I wrote the vision and chose the ingest model; the team built and operated it" |
| "Successfully delivered" | "It shipped; the first attempt broke a dashboard nobody owned" |
| Nothing about trade-offs | Chosen option, rejected option, cost accepted, reversal condition |

**The test:** can a sentence survive "how do you know?". If not, it belongs in the narrative as colour, not in the results as evidence.

---

## The Evidence Standard

| Claim type | Minimum tier | What that means |
|---|---|---|
| "We shipped it" | 2 — ticket, PR, or design doc | The artifact exists and names you |
| "It got faster" | 4 — before/after measurement | Same query, same window, two points in time |
| "It saved money" | 5 — billing or invoice | Not a dashboard estimate, not a projection |
| "It was reliable" | 3 — dashboard or metric query, plus a stated window | A percentage without a window is not a claim |

A claim may be **one tier weaker** than the decision it supports, never two. A cost decision supported by a memory of a spreadsheet is not evidence.

> [!IMPORTANT]
> The most common failure in this folder is not a weak project. It is a strong project described with numbers nobody can source. One unverifiable precise figure contaminates every other number in the story, and interviewers find it by asking about the one you are least sure of.

---

## How to Use a Case Study in an Interview

| Round | What to bring | What to leave out |
|---|---|---|
| **Behavioural** | The four-minute narrative: tension, three decisions, one conflict, two sourced numbers | The architecture tour |
| **Project deep dive** | Requirements, the decision, the two rejected alternatives, one traced request | The rollout timeline in detail |
| **System design** | The capacity arithmetic and the failure modes | Your specific employer's constraints |
| **Ownership / failure** | The six-beat failure story and the systemic fix | The hero recovery |

**Rehearse the numbers cold.** If you cannot re-derive a figure from its assumptions on a whiteboard, do not use it in the room.

---

## Gap List

| Gap | Why it matters | Next step |
|---|---|---|
| No consumer-product case study | All present examples are infrastructure or workflow; product judgment is untested | Add a user-facing project with latency, conversion, or retention numbers |
| No rolled-back project | A migration that failed is the strongest evidence of judgment | Write one, six beats, with the systemic fix |
| No security or data-platform example | Both are common principal scopes and probe different trade-offs | Add one of each |
| Results are not independently checked | Billing and incident figures come from the author's records | Verify each results row against a source before reuse |
| The story bank has three of a target eight to ten | A theme covered by one story is a single point of failure | Fill the theme matrix in [the story bank](../Leadership/my-stories/README.md) |

---

## Related

- [Leadership: my stories](../Leadership/my-stories/README.md) — the four-minute narrative versions
- [Leadership: SSTAR examples](../Leadership/sstar-examples/README.md) — templates with placeholder companies
- [Architecture review playbook](../Architecture/architecture-review-playbook.md) — the technical interrogation a design deep dive must survive
- [Architecture: decisions](../Architecture/decisions/README.md) — how to write the decision records a case study cites
- [Development: principal engineer](../Development/ownership/08-principal-engineer.md) — the scope these stories are evidence for

---

*Calibrated to: Principal Engineer behavioural and deep-dive loops — one tension, three decisions, six evidence tiers, and a failure with a systemic fix.*

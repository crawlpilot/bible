# Case-Study Template

> **A project you finished is raw material. This file is the mill.**
>
> Fill it once per project. Everything else — the four-minute narrative, the design deep dive, the failure story — is cut from this document, so the three versions cannot contradict each other.

**Use:** duplicate this file into `Body_Of_Work/<project-name>.md` and fill it top to bottom<br>
**Method:** [Case-study playbook](case-study-playbook.md) explains why each section exists<br>
**Worked example:** [Thanos global metrics platform](thanos-global-metrics-platform.md)<br>
**Time:** 2–4 hours for a full case study; 45 minutes for the first draft

> [!IMPORTANT]
> Fill the **parameter block** before writing any prose. Nine out of ten weak case studies fail because the numbers were written first and the reasoning was reverse-engineered from them. Numbers you can defend come from a source; numbers written to sound impressive come from nowhere.

---

## How to Fill This

| Step | Section | Time | What you need open |
|---:|---|---:|---|
| 1 | Parameter block | 20 min | Billing, dashboards, your notes |
| 2 | Evidence table | 20 min | The artifacts themselves |
| 3 | Hook and 30-second version | 10 min | Nothing — this is judgment |
| 4 | The three hard problems | 15 min | Nothing |
| 5 | Capacity arithmetic | 20 min | The parameter block |
| 6 | Architecture and decisions | 30 min | The design doc or RFC |
| 7 | Rollout and failure modes | 20 min | Tickets, incidents, postmortems |
| 8 | Results with evidence tiers | 20 min | Billing and dashboards |
| 9 | What I would reverse | 10 min | Honesty |
| 10 | Narrative and failure story | 20 min | Sections 1–9 |

**Delete this table when you are done.** The finished document should read as a case study, not as a form.

---

## 1. Header Block

```markdown
**Domain:** <platform / data / security / consumer / workflow>
**Pattern:** <the reusable idea, e.g. "global query view over federated collectors">
**Stack:** <the five to eight technologies that mattered — not every dependency>
**My role:** <what you owned, in one sentence, with a scope number>
**Scale:** <users, QPS, data volume, teams, duration>
**Status:** <shipped / rolled back / partial / ongoing> — and be honest
```

**The role line is the most-probed sentence in the document.** Write it in the credit split:

- **I** for decisions and artifacts you owned: "I wrote the vision and chose sidecar mode."
- **We** for execution: "We rolled it out cluster by cluster."
- **They** for dependencies: "The SRE team wrote the runbooks."

A role line that says "I led the migration of 40 services" will be taken apart. One that says "I wrote the vision and the RFC; the team built and operated the collector fleet" survives.

### Parameter Block

Every number in the document derives from these. Fill them from a source, or mark them `[estimated]`.

| # | Parameter | Your value | Source | Drives |
|---|---|---|---|---|
| P1 | Users or tenants | | | Load, cost, adoption |
| P2 | Peak requests or events per second | | | Capacity, latency |
| P3 | Average / peak ratio | | | Headroom |
| P4 | Data volume per day | | | Storage, retention |
| P5 | Retention requirement | | | Storage, query range |
| P6 | Latency budget (p50 / p99) | | | Architecture |
| P7 | Teams involved | | | Adoption timeline |
| P8 | Duration | | | Sequencing |
| P9 | Headcount | | | What was realistic |
| P10 | Monthly run cost | | | Build-vs-buy |
| P11 | Availability target | | | Redundancy |
| P12 | The binding constraint | | | Everything else |

> **Significance:** P12 is the one that decides the design. If you cannot name it in one sentence, you have not understood your own project yet. Common answers: cost per series, tail latency, a compliance boundary, a migration window, or a team's trust.

---

## 2. The Hook

One or two lines. State the tension, not the topic.

| Weak | Strong |
|---|---|
| "This document describes our metrics platform." | "Forty clusters. Thirty teams. One question nobody could answer." |
| "We migrated to OpenTelemetry." | "Every service talked to the vendor directly, so the bill grew with every deploy." |
| "We built a maker-checker workflow." | "A four-eyes process spanning nine days, and a server restart could erase it." |

**Your hook:**

> *<fill>*

**The test:** would a busy engineer stop scrolling? If it names a technology and not a problem, rewrite it.

---

## 3. The 30-Second Version

Four paragraphs, in this order. One sentence each is enough.

1. **Problem.** The constraint that made it hard. Not "we lacked a platform" — the specific failure.
2. **Solution.** The core mechanism in one or two sentences.
3. **Hardest part.** The thing an interviewer will probe, which is usually not the technology.
4. **One sentence.** The compression someone can repeat in a debrief.

**Your version:**

> **Problem.** <fill>
>
> **Solution.** <fill>
>
> **Hardest part.** <fill>
>
> **One sentence.** <fill>

### The Five Numbers

Choose the five that drive decisions, not the five that sound biggest.

| Number | Value | Why it matters |
|---|---:|---|
| <scale> | | |
| <cost or volume> | | |
| <the surprising one> | | |
| <the failure-mode number> | | |
| <the org number> | | |

> **The surprising one is the most valuable row.** A number that contradicts the reader's expectation — "storage is 4% of the bill", "rules generate more load than humans" — is what makes the page memorable.

---

## 4. The Big Picture

A diagram with five to seven nodes. Label every edge with a verb and a quantity where it matters.

```mermaid
flowchart LR
    A[Client] -->|request| B[Service]
    B -->|write| C[(Store)]
    C -->|read| D[Query]
    B -->|event| E[Async path]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B,E write
    class C storage
    class D read
```

**After the diagram, one sentence that tells the reader what to notice.** Not "here is the architecture" — the property that makes it work: "There is no central ingest tier, which is why a query outage cannot blind a cluster."

### Follow One Request

Six to eight rows with timestamps. This is where a vague design becomes concrete.

| t | What happens | Cost |
|---:|---|---|
| 0 | <entry point> | 1 call |
| <ms> | <fan-out or lookup> | <N calls> |
| <ms> | <the expensive step> | <bytes or ms> |
| <ms> | <merge or write> | |
| <ms> | <response> | |

**The pattern to look for:** if the last two columns disagree — a large time for a small payload — the latency is in call count or tail behaviour, not I/O. That observation is usually the best sentence in the document.

---

## 5. The Three Hard Problems

If you cannot name three, the project was execution rather than design.

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | <the org or adoption problem> | | |
| 2 | <the failure that is silent> | | |
| 3 | <the economic or scaling problem> | | |

**Why these three categories:** adoption problems are where principal scope actually lives, silent failures are what on-call remembers, and economic problems are what the next order of magnitude exposes. A case study with three technical problems and no adoption problem reads as a senior project.

---

## 6. The Math

State assumptions, then derive. Put derivations in a code block so the reader can re-run them.

```text
<UNIT>    <formula>    = <result>
<UNIT>    <formula>    = <result>
```

**Three rules:**

1. Every number has a unit.
2. Every number has one line of derivation, or a stated source.
3. Every assumption is labelled — `[measured]`, `[estimated]`, `[vendor quote]`.

### The Cost Model

| Component | Sizing | Monthly cost |
|---|---:|---:|
| <compute> | | |
| <storage> | | |
| <network> | | |
| **Total** | | |

**Then state the shape:** which line dominates, and what that implies. "95% is compute; therefore retention decisions are not cost decisions" is worth more than the total.

### The Key Choice

| Dimension | Chosen | Alternative A | Alternative B |
|---|---|---|---|
| <axis> | | | |
| <axis> | | | |
| Cost | | | |
| Reversal condition | — | | |

**State the recommendation and the reversal condition in the same paragraph.** A trade-off without a reversal condition is a preference.

---

## 7. Architecture and Decisions

### Write Path

| Step | What happens | Why it is designed this way |
|---:|---|---|
| 1 | | |
| 2 | | |
| 3 | | |

### Read Path

| Range or case | Served by | Data source | Typical latency |
|---|---|---|---:|
| | | | |

**For each path, name the property that makes it safe.** Idempotency, immutability, statelessness, or local fallback. "It works" is not a property.

### Decision Records

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| | | | |
| | | | |

> **The `Reverse if` column is the one interviewers read.** It proves the decision was conditional rather than inevitable.

---

## 8. Rollout

| Phase | Scope | Exit criterion | Risk retired |
|---|---|---|---|
| 0 | | | |
| 1 | | | |
| 2 | | | |

**For each phase, answer:** what value does this deliver if funding stops here? A phase with no standalone value is a milestone, not a phase.

### Adoption Tactics

| Tactic | Why it worked | What it cost |
|---|---|---|
| Pilot with the teams in most pain | | |
| Make joining the path of least resistance | | |
| Keep the old path working | | |
| <the mandate you eventually earned, and how> | | |

---

## 9. Failure Modes

| Failure | What the user sees | Detection | Blast radius | Recovery |
|---|---|---|---|---|
| | | | | |

**"What the user sees" is mandatory.** "The compactor halted" is not a user impact. "Nothing for three days, then long-range dashboards get slow" is.

**Name the consistency position.** CP or AP, and what happens during a partition or a dependency outage. Systems are usually different in different paths — say so: "queries are AP, alerting is local-CP."

---

## 10. Results

Every row needs an evidence tier. See the [playbook](case-study-playbook.md#level-1--the-evidence-ladder).

| Dimension | Before | After | Evidence tier | Caveat |
|---|---|---|---:|---|
| <primary outcome> | | | | |
| <cost> | | | | |
| <reliability> | | | | |
| <velocity> | | | | |

| Tier | Source |
|---:|---|
| 1 | Memory |
| 2 | Ticket, PR, or design doc |
| 3 | Dashboard or metric query |
| 4 | Before/after measurement |
| 5 | Billing or invoice |
| 6 | External confirmation |

> [!WARNING]
> A cost claim at tier 3 will be challenged. If the number came from a dashboard estimate rather than billing, say "roughly" or give a range. One overclaimed figure discredits the rows around it.

---

## 11. What I Would Reverse

Three items, in this shape:

| Decision | Why it seemed right | What it cost | What I would do |
|---|---|---|---|
| | | | |

**At least one must be a genuine error, not a humble-brag.** "I would have started earlier" is not a reversal. "I would have attached the budget to the onboarding PR instead of a later phase, because retrofitting limits is a revocation" is.

---

## 12. The Four-Minute Narrative

| Beat | Time | Your content |
|---|---:|---|
| **Situation** | 40 s | Scale, stakes, why it was hard |
| **Strategy** | 40 s | The thesis and the rejected alternative |
| **Task** | 20 s | Your specific ownership |
| **Action** | 90 s | Three decisions, one conflict, one mistake |
| **Result** | 40 s | Two numbers with sources, one caveat |
| **Reflection** | 20 s | What you would reverse |

**Write it as spoken text, not bullets.** Bullets become a list of activities when spoken aloud.

> <fill — six short paragraphs, timed>

### The Three Decisions

| # | Decision | Alternative | Cost accepted |
|---:|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

### The Conflict

| Field | Your content |
|---|---|
| Who disagreed | |
| Their best argument, steelmanned | |
| What resolved it | |
| Were they partly right | |

---

## 13. The Failure Story

| Beat | Your content |
|---|---|
| **The bet** | What you believed, specifically |
| **The signal** | What the system said, and when you should have seen it |
| **The decision** | What you chose, and the alternative you rejected |
| **The cost** | Who paid, quantified |
| **The recovery** | Timeline, containment, communication |
| **The change** | The check that exists now |

**The change must be a system change, not an intention.** A test, a gate, a dashboard, a checklist item, a policy. "We are more careful now" is not a change.

> **The one-sentence lesson:** <fill — what an interviewer would repeat in the debrief>

---

## 14. Pre-Submission Checklist

**Numbers**

- [ ] Every number has a unit
- [ ] Every number has a source or a stated derivation
- [ ] Every assumption is labelled `[measured]`, `[estimated]`, or `[vendor]`
- [ ] The arithmetic re-derives from the parameter block
- [ ] No precise number that came from memory

**Evidence**

- [ ] Every result row has an evidence tier
- [ ] Cost claims are tier 5, or stated as a range
- [ ] At least one caveat appears in the results section
- [ ] Confidential figures are expressed as ratios, ranges, or indexes

**Judgment**

- [ ] Three hard problems, one of which is organisational
- [ ] Every major decision has an alternative and a reversal condition
- [ ] At least one decision is recorded as wrong
- [ ] The failure story has a systemic fix, not a resolution

**Credit**

- [ ] `I` is used only for decisions and artifacts you owned
- [ ] `We` is used for team execution
- [ ] `They` credits dependencies explicitly
- [ ] The role line would survive a reference check

**Reading experience**

- [ ] The hook states a tension, not a topic
- [ ] The first diagram has seven or fewer nodes
- [ ] One request is traced with timestamps
- [ ] Failure modes say what the user sees
- [ ] The 10× section names the **first** bottleneck
- [ ] The document ends with a test, not a summary

---

## 15. Anti-Patterns

| Anti-pattern | Why it fails | Fix |
|---|---|---|
| Writing results first | The reasoning is reverse-engineered to fit | Parameters first, prose last |
| A 20-node first diagram | Reproduces the cognitive load you are trying to remove | Five to seven nodes; detail later |
| "We" for everything | Hides your judgment and claims the team's work | Credit split |
| No `Reverse if` column | Decisions look inevitable, not chosen | Add the condition |
| Cost claim at tier 3 | One challenge collapses the section | Billing, or a range |
| A precise number from memory | Unfalsifiable, so assumed inflated | Downgrade to an order of magnitude |
| Failure with no systemic fix | Reads as bad luck | Add the check that exists now |
| Ten decisions in the action block | Nothing lands in four minutes | Three decisions, one conflict |
| Ending with a summary | The summary repeats the document | End with a test or a lesson |
| Placeholder markers left in | Signals an unfinished draft | Fill or delete every one |

---

## Related

- [Case-study playbook](case-study-playbook.md) — the method, evidence tiers, and the 12 probes
- [Thanos global metrics platform](thanos-global-metrics-platform.md) — a completed case study in this structure
- [CloudWatch to OpenTelemetry](cloudwatch-to-opentelemetry-migration.md) — a migration narrative
- [Maker-checker on Temporal](maker-checker-temporal-workflow.md) — a workflow and durability narrative
- [SSTAR examples](../Leadership/sstar-examples/README.md) — the behavioural version of the same material
- [My story bank](../Leadership/my-stories/README.md) — where the four-minute versions live

---

*Calibrated to: Principal Engineer case-study writing — parameters before prose, evidence tiers on every result, and at least one decision recorded as wrong.*

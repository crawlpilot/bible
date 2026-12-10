# ADR Review and Socialisation

> **An ADR that nobody reviewed is a diary entry. An ADR that nobody read is a compliance artifact.**
>
> The decision is not the document. The decision is the moment the people who have to live with it agree to stop debating it.

**Scope:** how to review a proposed ADR, how to run the meeting, and how to get a decision adopted without a mandate.<br>
**Reading time:** 10 minutes for the procedure, 45 minutes to run a review.<br>
**Prerequisites:** [ADR index](README.md) · [Architecture review playbook](../architecture-review-playbook.md) · [RFC template](../rfcs/rfc-template.md)

---

## The Lifecycle

```mermaid
flowchart LR
    D[Draft<br/>1 page] --> R[Review<br/>5 days async]
    R --> M[Decision meeting<br/>45 min]
    M -->|accept| A[Accepted<br/>published]
    M -->|revise| D
    M -->|reject| X[Rejected<br/>kept]
    A --> S[Superseded<br/>later]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class D client
    class R,M,A write
    class S storage
    class X risk
```

**What to notice:** rejected ADRs are kept. A rejection is evidence about the system's constraints, and it prevents the same proposal from being re-litigated every six months.

---

## Who Is in the Room

| Role | Responsibility | Must not |
|---|---|---|
| **Owner** | Writes the ADR, runs the review, owns the follow-up | Decide alone |
| **Deciders** | Make the call and own the consequences | Delegate to the owner |
| **Consulted** | Teams that operate, secure, or pay for the result | Veto without a stated constraint |
| **Informed** | Everyone affected, after the decision | Reopen it without new evidence |

**The minimum:** one owner, two deciders, one consulted operator, one consulted security or finance representative when the decision touches cost or data.

> [!IMPORTANT]
> The decider must be in the room. A review that ends with "we will take it to the VP" is a pre-review, not a decision. If the decider cannot attend, reschedule; a fait accompli is worse than a delay.

---

## The One-Page Rule

An ADR that needs a meeting to understand will not be read before the meeting. Keep the decision record to one page:

| Section | Maximum | What it must contain |
|---|---:|---|
| Context | 150 words | The forces, with numbers |
| Decision | 100 words | What changes, in the active voice |
| Alternatives | 3 rows | Why each was rejected |
| Consequences | 2 lists | What gets easier, what gets harder |
| Reversal condition | 1 sentence | The observable that would change the decision |

The supporting detail — capacity math, traces, migration plans — goes in an appendix or a linked design doc. The ADR is the decision, not the design.

---

## The 45-Minute Review

| Minute | Agenda | Output |
|---:|---|---|
| 0–5 | Owner states the decision and the one number that drives it | Shared context |
| 5–15 | Deciders interrogate the alternatives | Confirmation that the rejected options were real |
| 15–25 | Consulted teams state constraints: cost, security, operations | A list of constraints, not opinions |
| 25–35 | Consequences: what gets harder, who pays | Named costs and owners |
| 35–40 | Reversal condition and the signal that triggers it | One observable |
| 40–45 | Decision: accept, revise, or reject | A status and an owner |

**The rule:** no new alternatives in the last ten minutes. If a genuinely new option appears, the review ends and the owner revises. A decision made on an unexamined option is a coin flip with minutes.

---

## The Twelve Questions

Ask these in order. A "no" is not a veto; it is a gap to record.

1. What decision is being made, in one sentence?
2. What is the number that drives it?
3. What are the three alternatives, and why was each rejected?
4. What gets **harder** if we accept this?
5. Who pays the operational cost, and do they agree?
6. What is the failure mode, and what does the user see?
7. What is the consistency model, per operation?
8. What is the blast radius of a bad deploy or a bad config?
9. How does this roll back, and how long does that take?
10. What would reverse the decision, and who watches for it?
11. What is the migration sequence, and what is the first reversible step?
12. What is the smallest experiment that would falsify the main assumption?

> **The strongest question is 4.** A proposal that lists only benefits has not been thought through. The team that can name what gets harder is the team that will operate it.

---

## Async First

The meeting is for the decision, not for the reading.

```text
Day 0   Owner publishes the ADR and a 5-line summary in the channel
Day 0   Reviewers get a direct link, not a document dump
Day 1-4 Comment window; the owner resolves each comment in the doc
Day 5   Owner publishes a "what changed" summary
Day 5   Decision meeting, 45 minutes
Day 5   Status updated; the index and the channel are notified
```

| Async works when | Async fails when |
|---|---|
| The decision is written down | The doc is a slide deck |
| Comments are resolved visibly | The owner replies "noted" without changing anything |
| A decider is named | The decision waits for a meeting that never happens |
| The window is bounded | The thread runs for three weeks |

### Checkpoint — The Process

<details>
<summary>Why keep a rejected ADR?</summary>

Because it records a constraint that was tested and found decisive. Without it, the same proposal returns every few months with a new author and the same missing evidence. The rejection is also a signal about what the organisation will not fund, which is useful for the next proposal.

</details>

<details>
<summary>Why must the decider attend the review?</summary>

Because a decision made by the owner and ratified later is a fait accompli. The decider's presence is what turns a proposal into a commitment, and it surfaces the constraints the owner cannot see — budget, headcount, a contractual obligation. A review without the decider is a pre-review with extra steps.

</details>

---

## Socialisation Without a Mandate

The technical review is the easy half. Adoption is the other half.

| Stage | What to do | What it buys |
|---|---|---|
| **Pre-read** | Share the one-pager with the two teams most affected, before the review | Early objections, in private |
| **Blocker conversation** | Meet the person who will say no, alone, with the numbers | A constraint you can design around |
| **Pilot** | One team, one feature, measured | Evidence instead of argument |
| **Review** | The public decision | Legitimacy |
| **Adoption** | The path of least resistance: one key, one SDK, one dashboard | Actual use |
| **Follow-up** | Report the metric the decision promised | Trust for the next decision |

### The three adoption failures

| Failure | What it looks like | Fix |
|---|---|---|
| **Mandate without value** | Teams comply in public, bypass in private | Make the platform cheaper and faster than the alternative |
| **Consensus without a decider** | Three months of comments, no decision | Name the decider and the date |
| **Decision without a follow-up** | The ADR is accepted, the metric never moves | Report the success metric at 30 and 90 days |

> [!WARNING]
> "Disagree and commit" is not "disagree and comply". It requires the decider to hear the objection, record it in the ADR, and the objector to state that they will support the decision. Without the recorded objection, the same debate reopens at the first incident.

---

## Status Conventions

| Status | Meaning | Who can set it |
|---|---|---|
| **Proposed** | Under review; not yet a commitment | Owner |
| **Accepted** | Decided; the team will operate it | Decider |
| **Rejected** | Considered and not chosen; kept for the record | Decider |
| **Superseded** | Replaced by a later ADR; link required | Owner of the new ADR |
| **Deprecated** | Still in force but should not be used for new work | Decider |
| **Amended** | Accepted with a recorded change; link to the amendment | Decider |

A status is a field, not a deletion. The index must show it, and the superseded ADR must link forward.

---

## The Review Checklist

- [ ] The decision is one sentence, in the active voice.
- [ ] The context contains at least one number.
- [ ] Three alternatives are listed with a reason for rejection.
- [ ] Consequences include what gets **harder**, not only what gets easier.
- [ ] The operational owner is named and has agreed.
- [ ] The failure mode and the user-visible behaviour are stated.
- [ ] The rollback is described, with a time.
- [ ] The reversal condition is observable.
- [ ] The decider is named and present.
- [ ] The status and the index are updated.
- [ ] The objection (if any) is recorded.
- [ ] The follow-up metric and date are set.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| The ADR is a design doc | Reviewers debate implementation, not the decision | One page; link the design |
| No rejected alternatives | The decision looks inevitable | Three rows, with reasons |
| Only benefits listed | The team discovers the cost in production | Name what gets harder |
| The decider is absent | The decision is reopened | Reschedule |
| The review reopens every incident | No commit | Record the objection; require new evidence to reopen |
| The status is never updated | The index lies | Status field and a review cadence |
| The follow-up metric is missing | Nobody knows if it worked | Report at 30 and 90 days |

### Spot the Mistake

> A team publishes an ADR with status `Accepted`, a decision, and no alternatives. The review meeting is cancelled because "the decision is already made". What is wrong?

<details>
<summary>Answer</summary>

Three things. The status is wrong — a decision that has not been reviewed is `Proposed`, not `Accepted`. The missing alternatives mean the review cannot test whether the chosen option was actually the best one, only whether it is defensible. And cancelling the review removes the decider's commitment and the consulted teams' constraints, so the first operational surprise reopens the decision. The fix is a one-page proposal with three alternatives and a scheduled review.

</details>

---

## Decision Fork: Async Approval or a Meeting?

> **Choose:** A cross-team ADR affects four services and two budgets. Do you approve it asynchronously with a comment window, or hold a 45-minute meeting?

<details>
<summary>Reveal the recommendation</summary>

Both, in that order. A five-day comment window resolves the details and produces a written record; the 45-minute meeting makes the decision with the deciders present. Async-only works when the decision is local and reversible. A cross-team, cross-budget decision needs a synchronous moment, because the constraints are held by people who will not write them in a comment thread.

Reverse this if the deciders are in incompatible time zones and the decision is reversible: then a recorded async decision with an explicit deadline is better than a meeting that keeps slipping.

</details>

---

## Interview Simulator

### Q1. "How do you get a decision adopted when you have no authority?"

<details>
<summary>Model answer</summary>

I make the path of least resistance the one I want. That means a one-page proposal with the numbers, pre-reads with the two teams most affected, a pilot that shows the benefit on one feature, and a decider who owns the call. I do not start with a mandate; I start with evidence that the alternative is more expensive. Then I report the metric the decision promised, because adoption is a sequence of kept promises.

</details>

**What earns the point:** pre-reads, a pilot, and the path of least resistance — not "escalate".

### Q2. "What makes an ADR review fail?"

<details>
<summary>Model answer</summary>

The decider is absent, so the decision is provisional. The alternatives are missing, so the review cannot test the choice. The consequences list only benefits, so the operational cost is discovered later. Or the review has no end condition and reopens at every incident. The fix is a named decider, three real alternatives, a stated cost, and a recorded objection with a rule for what counts as new evidence.

</details>

**What earns the point:** process failure modes, not document formatting.

### Q3. "Why keep the objection in the ADR?"

<details>
<summary>Model answer</summary>

Because it converts a disagreement into a record. The objector has stated their concern, the decider has heard it, and the team has committed. Without the record, the objection resurfaces at the first incident as "we never agreed to this". With it, reopening the decision requires new evidence, not a louder voice.

</details>

**What earns the point:** disagree-and-commit mechanics.

### Interviewer Interrupt

> **Interviewer:** "The VP wants to skip the review because the deadline is Friday."

<details>
<summary>Model answer</summary>

I would offer a smaller review, not no review: the one-pager and a 20-minute call with the decider and the two teams that operate the result. The deadline is real, but the cost of skipping is a decision that reopens at the first incident, which is more expensive than 20 minutes. If the VP is the decider, the review is with them; if they are not, I need the actual decider in the room.

</details>

---

## Flashcards

<details>
<summary>What is the minimum for a review?</summary>

One owner, two deciders, one consulted operator, and one consulted security or finance representative when cost or data is involved.
</details>

<details>
<summary>What is the one-page rule?</summary>

The decision record fits on one page: context, decision, three alternatives, consequences, and a reversal condition. Detail goes in an appendix.
</details>

<details>
<summary>Why must the decider attend?</summary>

Because a decision ratified later is a fait accompli. The decider's presence turns a proposal into a commitment.
</details>

<details>
<summary>Why keep rejected ADRs?</summary>

They record a tested constraint and stop the same proposal from returning every six months.
</details>

<details>
<summary>What is the strongest review question?</summary>

"What gets harder if we accept this?" A proposal that lists only benefits has not been thought through.
</details>

<details>
<summary>What does "disagree and commit" require?</summary>

The objection is heard and recorded, the decider decides, and the objector states they will support the decision.
</details>

<details>
<summary>What are the six ADR statuses?</summary>

Proposed, Accepted, Rejected, Superseded, Deprecated, Amended.
</details>

<details>
<summary>Why is a status a field, not a deletion?</summary>

Because the audit trail is the value. A superseded ADR links forward and stays readable.
</details>

<details>
<summary>What is the async sequence?</summary>

Publish the one-pager, a five-day comment window, a "what changed" summary, then the decision meeting.
</details>

<details>
<summary>What are the three adoption failures?</summary>

Mandate without value, consensus without a decider, and decision without a follow-up metric.
</details>

---

## One-Screen Cheat Card

```text
LIFECYCLE
  Draft -> Review -> Decision -> Accepted -> Superseded
                            \-> Rejected (kept)

ROLES
  owner      writes, runs, follows up
  deciders   make the call, own consequences
  consulted  operators, security, finance
  informed   everyone else, after

ONE PAGE
  context 150 words + one number
  decision 100 words
  3 alternatives + why rejected
  what gets harder
  reversal condition

45 MIN
  5 context
  10 alternatives
  10 constraints
  10 consequences
  5 reversal
  5 decision

12 QUESTIONS
  the number, the alternatives, what gets harder,
  who pays, the failure mode, the blast radius,
  the rollback, the reversal, the first reversible step

STATUS
  Proposed / Accepted / Rejected / Superseded / Deprecated / Amended
```

---

## Glossary

| Term | Meaning |
|---|---|
| **ADR** | Architecture decision record; one decision, its forces, alternatives, and consequences |
| **Decider** | The person who makes the call and owns the outcome |
| **Consulted** | People whose constraints must be heard before the decision |
| **Reversal condition** | The observable that would make the decision wrong |
| **Supersession** | Replacing an ADR with a later one while preserving the record |
| **Fait accompli** | A decision presented as already made, with review reduced to notification |
| **Disagree and commit** | Recorded objection plus support for the decided path |

---

## One-Minute Recall

1. What is the minimum review set?
2. What is the one-page rule?
3. What is the strongest review question?
4. How long is the review meeting?
5. What are the six statuses?
6. What are the three adoption failures?

<details>
<summary>Answers</summary>

1. Owner, two deciders, one consulted operator, plus security or finance when relevant. 2. Context, decision, three alternatives, consequences, reversal on one page. 3. "What gets harder if we accept this?" 4. 45 minutes. 5. Proposed, Accepted, Rejected, Superseded, Deprecated, Amended. 6. Mandate without value, consensus without a decider, decision without a follow-up metric.

</details>

### Teach-Back Challenge

Explain to a new engineer, without notes, why a rejected ADR is more useful than no ADR at all.

<details>
<summary>Model answer</summary>

A rejected ADR records that a specific option was considered, the constraints that ruled it out, and who decided. Six months later, when someone proposes the same thing, the team does not have to rediscover why it failed — they can read it, check whether the constraints changed, and either revive it with new evidence or move on. It also protects the person who proposed it: the rejection is about the constraints, not their judgment. Without the record, the same debate returns with a new author and the same missing evidence.

</details>

### Confidence Check

- [ ] 1 — I recognize the roles
- [ ] 2 — I can write a one-page ADR
- [ ] 3 — I can run the 45-minute review
- [ ] 4 — I can defend the decision and the reversal condition
- [ ] 5 — I can socialise it without a mandate

---

## Related

- [ADR index](README.md) — the records this process produces
- [ADR supersession example](adr-supersession-example.md) — a decision retired with evidence
- [ADR-006: AI platform](adr-006-ai-platform-gateway-vector-store-eval.md) — a live proposal
- [RFC template](../rfcs/rfc-template.md) — the cross-team proposal format
- [Architecture review playbook](../architecture-review-playbook.md) — the technical interrogation
- [Service consolidation](../microservices/service-consolidation.md) — a decision that often needs socialising

---

*Calibrated to: Principal Engineer influence interviews — a one-page decision, a named decider, a recorded objection, and a metric that proves the decision worked.*

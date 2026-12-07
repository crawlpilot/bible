# Turning Work Into Evidence: The Case-Study Playbook

> **A project you completed is not a story you can tell. The gap between them is evidence.**
>
> Most engineers describe what they built. Principal candidates prove what changed, what it cost, what they got wrong, and what they would do differently.

**Use:** before writing any Body_Of_Work document, and before rehearsing any story<br>
**Target:** Principal / Staff Engineer — behavioral loops, project deep dives, promotion packets<br>
**Output:** one evidence-backed case study and one four-minute narrative per project<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes

> [!NOTE]
> This is a method document. The worked examples are composites built to show the structure; replace their facts with yours. The rule is simple: **every number must trace to a source, and every "I" must survive a reference check.**

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [the evidence ladder](#level-1--the-evidence-ladder) | The one rule that separates a story from a résumé line |
| **⏱️ 10 minutes** | [The three formats](#level-2--the-three-formats) + [the 12 probes](#the-12-probes) | A structure for each interview round |
| **🧠 45 minutes** | The full page + [the failure story](#level-3--the-failure-story) | A story that survives follow-ups and a reference check |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The evidence ladder
- [ ] The three formats
- [ ] The so-what ladder
- [ ] The 12 probes
- [ ] The failure story
- [ ] The worked example
- [ ] The rubric
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Engineers describe activity — "I migrated 40 services to OpenTelemetry" — and interviewers hear a task, not judgment. The interesting parts are missing: what was at stake, who disagreed, what broke, what it cost, and what you would reverse.

**Solution.** Treat each project as a **case study with an evidence trail**, then derive three artifacts from it: a four-minute SSTAR narrative, a design deep-dive, and an incident or failure narrative. Every claim sits on an evidence tier, every number has a source or a stated range, and every decision names its alternative and its reversal condition.

**Hardest part.** The failure. A story with no cost, no conflict, and no mistake reads as a press release. The strongest signal of judgment is a decision you got wrong, the signal you missed, and the system you changed so it cannot happen again.

**One sentence.** *Prove the change, price the cost, and name what you would reverse.*

> [!IMPORTANT]
> If a sentence cannot survive "how do you know?", delete it or downgrade it to a range. One unverifiable precise number contaminates every other number in the story.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Story formats | **3** | Narrative, design deep-dive, incident — one project feeds all three |
| Narrative length | **4 minutes** | Longer loses the room; shorter misses the stakes |
| Evidence tiers | **6** | Memory is tier 1; billing and external confirmation are tier 6 |
| Interrogation probes | **12** | The follow-ups that expose a thin story |
| Stories for a loop | **8–10** | Each covering 2–3 themes, so no theme depends on one story |

---

## The Big Picture

```mermaid
flowchart LR
    W[Project<br/>what happened] --> E[Evidence<br/>tickets, metrics, bills]
    E --> C[Case study<br/>decisions and costs]
    C --> N[4-min narrative<br/>SSTAR]
    C --> D[Design deep-dive<br/>architecture and failure]
    C --> F[Failure story<br/>bet, signal, cost]
    N --> R[Rehearsal<br/>out loud, timed]
    D --> R
    F --> R

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class W client
    class E,C write
    class N,D,F read
    class R risk
```

**One project, three artifacts.** The case study is the source of truth; the narrative, the deep-dive, and the failure story are views of it. Writing the case study once prevents the three versions from contradicting each other in the same loop.

### Follow One Claim

| Step | What you do | Example |
|---|---|---|
| **Claim** | Write the sentence you want to say | "Cut observability cost 38% while adding tracing" |
| **Source** | Find the artifact that proves it | Two months of AWS billing, before and after |
| **Scope** | State what is included | Observability spend only; excludes engineering time |
| **Counterfactual** | Name what would have happened otherwise | Cost would have grown with service count |
| **Caveat** | State what the number hides | 38% is against a rising baseline, not last year's absolute |
| **Reversal** | Say what would change your mind | If trace volume doubled, the unit cost advantage disappears |

> [!TIP]
> The caveat is not weakness. It is the sentence that makes an interviewer trust the other five. Candidates who volunteer the limitation get asked easier follow-ups, because they have already shown they are not selling.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Activity is not impact** | "I led the migration" | "The migration cut MTTD from 45 to 12 minutes; here is the query and the incident set" |
| 2 | **Numbers are unverifiable** | A precise figure from memory | A tiered source, a range, or an explicit "roughly" |
| 3 | **Failure is hidden** | A story where everything worked | A bet, a missed signal, a cost, and a systemic fix |

> [!NOTE]
> **Interview lens:** The interviewer is not checking whether the project was impressive. They are checking whether you can separate what you decided from what your team executed, and whether your model of the system survives a hostile follow-up.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is "I migrated 40 services" a weak opening?</summary>

Because it is an activity, not an outcome. It says nothing about why it mattered, what it cost, who resisted, or what changed. A strong opening names the tension and the result: "We had 40 services emitting directly to a vendor, and cost grew with every new service. I moved them behind a collector pipeline and cut unit cost 38% while adding tracing — but the first attempt broke a dashboard nobody owned."

</details>

<details>
<summary>Why must every story have a cost?</summary>

Because a decision without a cost is not a decision. If there was no trade-off, no one disagreed, and nothing was given up, then the work was execution, not judgment. The cost can be money, latency, a delayed feature, a team's trust, or a technical debt you accepted knowingly.

</details>

<details>
<summary>What is the one sentence that captures the method?</summary>

*Prove the change, price the cost, and name what you would reverse.*

</details>

---

## Level 1 — The Evidence Ladder

> 🧮 **Goal:** Know what each claim rests on, and how to say it honestly when the source is weak.

### 1.1 The Six Tiers

| Tier | Evidence | What it proves | How to say it |
|---:|---|---|---|
| 1 | **Memory** | You were there | "I remember it as roughly…" — use only for narrative color |
| 2 | **Ticket, PR, design doc** | The work happened and you did it | "The RFC is the record; I wrote the options section" |
| 3 | **Dashboard or metric query** | The system changed | "The p99 panel shows the step change on 14 March" |
| 4 | **Before/after measurement** | The change caused the outcome | "Same query, same window, two months apart" |
| 5 | **Billing or invoice** | The money moved | "The AWS bill for that account, before and after" |
| 6 | **External confirmation** | Someone independent agrees | "The vendor's account team confirmed the commit" |

**The rule:** a claim can be one tier weaker than the decision it supports, but not two. A cost claim needs tier 5 if you are going to put a dollar figure on it. A latency claim needs tier 4. A "we shipped it" claim needs tier 2.

### 1.2 Quantifying Under NDA

You often cannot disclose absolute numbers. Five techniques preserve the signal without the confidential figure.

| Technique | Example | What it hides |
|---|---|---|
| **Ratio** | "Cut cost per million series by 38%" | Absolute spend |
| **Range** | "Between 30 and 40 services, across six teams" | Exact count |
| **Index** | "Baseline 100 → 62 after the migration" | The baseline value |
| **Order of magnitude** | "Low tens of TB of metrics storage" | Exact capacity |
| **Relative change** | "MTTD fell from 45 to 12 minutes" | The incident volume |

**State the technique.** "I cannot give the absolute spend, but the ratio is 38% and it is from two months of billing." That sentence is stronger than a suspiciously precise number, because it shows you understand what the number means.

### 1.3 The So-What Ladder

Most weak stories stop at the first rung. Climb all four.

| Rung | Question | Weak | Strong |
|---|---|---|---|
| **Activity** | What did you do? | "Migrated 40 services" | — |
| **Output** | What exists now? | — | "One collector pipeline, six teams, one config repo" |
| **Outcome** | What behavior changed? | — | "MTTD 45 → 12 min; dashboard load p95 8 → 2 s" |
| **Impact** | What did the business get? | — | "38% lower unit cost; two engineers redeployed; vendor switch became a config change" |

**The test:** if you cannot fill the impact row, the project may still be a good design story, but it is not a good outcome story. Say so honestly and lead with the design.

### Predict Before You Scroll

> **Predict:** A candidate says "We reduced cloud spend by $1.2M." The interviewer asks how they measured it. What answer earns trust, and what answer loses it?

<details>
<summary>Reveal</summary>

**Earns trust:** "The figure is the difference between the finance-approved forecast and actuals for the same period, in the two accounts we migrated. It includes compute and storage, excludes engineering time, and it is net of the new collector fleet, which costs about $40K a year. The forecast was already approved, so I am not claiming credit for demand changes."

**Loses trust:** "It's in the dashboard." A number without a scope, a baseline, and an inclusion rule is not evidence; it is a slide. The follow-up will find the boundary, and the candidate will look like they are inflating.

</details>

### Checkpoint 2 — The Evidence

<details>
<summary>Why is memory a legitimate tier for narrative but not for numbers?</summary>

Because memory is good at sequence, emotion, and dialogue — the parts that make a story land — and bad at precision. "I remember the room going quiet" is credible. "It saved 37.4%" from memory is not. Use memory for the scene and artifacts for the figures.

</details>

<details>
<summary>What is wrong with a precise number with no scope?</summary>

It is unfalsifiable and therefore untrustworthy. A number needs a denominator, a time window, an inclusion rule, and a baseline. Without them, the interviewer cannot tell whether it is a measurement or a guess, and the safest assumption is a guess.

</details>

---

## Level 2 — The Three Formats

> 🏗️ **Goal:** Derive a narrative, a deep-dive, and an incident story from one case study without contradicting yourself.

### 2.1 Format Comparison

| Format | Length | Used in | Spine | Failure mode |
|---|---:|---|---|---|
| **SSTAR narrative** | 4 min | Behavioral, "tell me about…" | Situation, Strategy, Task, Action, Result | Activity dump |
| **Design deep-dive** | 20–40 min | System design, project deep dive | Requirements, constraints, decisions, failure | Diagram tour |
| **Incident narrative** | 8 min | Ownership, pressure, postmortem | Timeline, detection, blast radius, recovery, change | Hero story |

**SSTAR is not STAR.** The extra S is **Strategy** — the thesis you chose before the tasks. It is what separates a principal story from a senior one: not "what I did", but "why this approach, and what I rejected".

### 2.2 The Four-Minute Narrative

| Beat | Time | What it must contain | What to cut |
|---|---:|---|---|
| **Situation** | 40 s | Scale, stakes, why it was hard | Company history |
| **Strategy** | 40 s | The thesis and the rejected alternative | The full option matrix |
| **Task** | 20 s | Your specific ownership | The team's job descriptions |
| **Action** | 90 s | 3–4 decisions, one conflict, one mistake | A chronological work log |
| **Result** | 40 s | Two numbers with sources, one caveat | Every metric you have |
| **Reflection** | 20 s | What you would reverse | A humble-brag |

**The 90-second action block is where the interview is won.** Pick three decisions, not ten. For each: the choice, the alternative, and the cost. Then one moment where a reasonable person disagreed with you and how it resolved.

### 2.3 The Design Deep-Dive

The case study document is the script. Structure it as:

1. **Requirements and scale** — numbers, constraints, what is out of scope.
2. **The decision** — the architecture and the two alternatives rejected.
3. **The write and read paths** — trace one request.
4. **Failure modes** — what breaks, what the user sees, how it recovers.
5. **The cost** — money, latency, headcount, and what you gave up.
6. **What you would change** — one thing, with a reason.

The deep-dive is where Body_Of_Work documents earn their length. A 900-line document is not a flex; it is the evidence you draw the 20-minute version from.

### 2.4 The Credit Split

Interviewers probe ownership. Use this rule and say it out loud when needed.

| Word | Use it for | Example |
|---|---|---|
| **I** | Decisions you made, artifacts you wrote, trade-offs you owned | "I chose sidecar mode because it avoided a cutover" |
| **We** | Execution the team did together | "We rolled it out cluster by cluster" |
| **They** | Work you depended on or enabled | "The SRE team wrote the runbooks; I reviewed them" |

**Never** claim a team's execution as your own, and never hide behind "we" for a decision you made. Interviewers can hear the difference, and references will confirm it.

### Choose the Format

> **Question:** The interviewer says "Tell me about a time you influenced a decision without authority." Which artifact do you reach for?

| Option | Format |
|---|---|
| **A** | The full design deep-dive, starting with the architecture |
| **B** | The four-minute SSTAR narrative, focused on the conflict and the adoption sequence |
| **C** | The incident narrative, because it has the most drama |
| **D** | A list of everyone you convinced |

<details>
<summary>Reveal the answer</summary>

**B.** The question is behavioral, not technical. The narrative spine should be: the decision that needed buy-in, who resisted and why, the evidence you brought, the concession you made, and the adoption result. The architecture is one sentence of context, not the subject.

A fails because it answers a different question and burns four minutes on boxes. C answers "pressure", not "influence". D is a claim without a story.

Keep the deep-dive ready for the follow-up: "Which part of the architecture made adoption easier?" That is where sidecar mode and the GitOps template earn their place.

</details>

### The 12 Probes

Ask these of your own story before an interviewer does.

| # | Probe | A thin story says | A strong story says |
|---:|---|---|---|
| 1 | What was the counterfactual? | "It would have been bad" | "Cost would have grown 20% per quarter with service count" |
| 2 | What did you try first, and why did it fail? | "We got it right" | "We started with a sidecar per pod; the overhead was 8%, so we moved to a DaemonSet" |
| 3 | Who disagreed, and what was their best argument? | "Everyone agreed" | "The SRE lead wanted managed; his argument was on-call load, and he was right for the first year" |
| 4 | What did it cost? | "Nothing" | "Two engineers for two quarters, and a three-month delay to tracing" |
| 5 | What did you get wrong? | "Nothing major" | "We shipped cardinality limits last, and retrofitting them was the hardest conversation" |
| 6 | How do you know it worked? | "It felt better" | "The same query, before and after; here is the panel" |
| 7 | What would you reverse? | "Nothing" | "I would bring budgets into phase 1" |
| 8 | What did you personally do? | "We did the migration" | "I wrote the vision and the RFC; the team built the collector fleet" |
| 9 | What is still broken? | "It is done" | "The 5-minute tier is still too expensive at 10× series" |
| 10 | What did you say no to? | "We did everything" | "We dropped per-tenant billing to ship the global view on time" |
| 11 | What would change your mind? | "Nothing" | "If the vendor had offered a flat-rate enterprise deal, build would not have paid back" |
| 12 | Who would contradict you? | Silence | "The product lead would say I under-invested in self-serve; she was half right" |

> [!WARNING]
> A story with no answer to probes 3, 4, and 5 is not a principal story. It is a status report. The interviewer will find the missing conflict, cost, or mistake, and the silence will be the answer.

### Checkpoint 3 — The Formats

<details>
<summary>Why is the "Strategy" beat more important than the "Action" beat?</summary>

Because action shows effort and strategy shows judgment. Anyone can list what they did; the principal signal is choosing an approach, naming the alternative, and accepting its cost. The action block proves you can execute the strategy, but without the strategy it is just a task list.

</details>

<details>
<summary>Why does the credit split matter more at principal level?</summary>

Because principal scope is usually achieved through other people. An interviewer expects you to have influenced and enabled, not to have typed everything. Claiming the team's execution as your own is both dishonest and a signal that you do not understand your own role. Precise credit ("I decided, we built, they operated") is more impressive, not less.

</details>

---

## Level 3 — The Failure Story

> 🔬 **Goal:** Tell a failure that increases trust instead of ending the interview.

### 3.1 The Six Beats

| Beat | Question | What it must contain |
|---|---|---|
| **The bet** | What did you believe? | A specific, defensible belief |
| **The signal** | What did the system tell you? | The metric, complaint, or anomaly, and when |
| **The decision** | What did you choose? | The action, and the alternative you rejected |
| **The cost** | Who paid, and how much? | Users, money, time, trust — quantified |
| **The recovery** | What did you do? | Timeline, containment, communication |
| **The change** | What is different now? | A systemic fix, not a resolution to be careful |

**The most common failure-story mistake** is stopping at recovery. "We rolled back and it was fine" is not a lesson. The lesson is the test, guardrail, or review that exists now because of it.

### 3.2 Worked Composite: The Canary That Passed

> **Note:** composite example for structure. Replace every fact with your own.

**The bet.** We believed a 1% canary was enough to validate a schema migration from a nullable status column to a state machine. The canary compared HTTP error rates and latency, and both were flat.

**The signal.** Error rates were flat because the bug was not an error. Orders in the new state `PENDING_REVIEW` were silently excluded from the fulfillment query, which filtered on `status IN ('CONFIRMED','PAID')`. The canary measured availability; the bug was in a business invariant.

**The decision.** We promoted the canary to 100% on the strength of the error-rate graph. The alternative — a shadow read comparing fulfillment eligibility between old and new — was rejected as "extra work for a rename".

**The cost.** 0.3% of orders over 14 hours, about 2,100 orders, were not picked. Customer service handled 340 contacts. Three sellers escalated. The financial cost was small; the trust cost was not.

**The recovery.** We detected it from a seller support ticket, not from monitoring. Rollback took 40 minutes because the migration was expand-contract, which was the one thing that worked. We backfilled the missed orders and credited the affected sellers.

**The change.** We added a **business-invariant shadow comparison** to the migration checklist: for any state change, compare the downstream query results, not just the error rate. We also added a "fulfillment eligibility count" panel to the release dashboard. That check has since caught two other migrations.

**The reflection.** "I optimized the canary for the failure I expected — availability — and not for the failure the change could cause — a semantic one. The lesson is not 'test more'; it is 'canary the invariant, not the symptom'."

### 3.3 Why This Story Works

| Element | What it does |
|---|---|
| A specific bet | Shows you had a model, not just a task |
| A signal you misread | Shows honesty and self-awareness |
| A rejected alternative | Shows the decision was a choice |
| A quantified cost | Shows you do not minimize impact |
| A systemic change | Shows learning that outlives the incident |
| A one-sentence lesson | Gives the interviewer something to repeat in the debrief |

### Interviewer Interrupt

> **Interviewer:** "That sounds like a process failure. Why should I believe you would not make the same mistake again?"

<details>
<summary>Model answer</summary>

Because the fix is not a promise to be more careful; it is a check that runs without me. Every state-changing migration now requires a downstream eligibility comparison in staging, and the release dashboard shows the count. The check has caught two migrations since. If I left the company tomorrow, the next engineer would still run it.

The mistake was scoping the canary to the symptom I knew how to measure. The change is to scope validation to the invariant the change can break. That is a durable change in how we review migrations, not a resolution.

</details>

### Debug the Story

> **Scenario:** A candidate tells a failure story: "We had an outage because a deploy was bad. I rolled it back in 10 minutes and wrote a postmortem. The lesson is to test more before deploying." What is missing?

<details>
<summary>Reveal the gaps</summary>

1. **No bet.** What did they believe about the deploy that made it safe? Without it, there is no decision to evaluate.
2. **No signal.** What was missed, and when? "A bad deploy" hides whether monitoring, the canary, or the review failed.
3. **No cost.** Ten minutes of what? Which users, how many, what did they see? Without cost, the stakes are unknown.
4. **No rejected alternative.** Was there a safer path, and why was it not taken? Otherwise the story is bad luck, not judgment.
5. **No systemic change.** "Test more" is a slogan. The durable fix is a specific gate, check, or review change.
6. **The hero framing.** "I rolled it back in 10 minutes" centers the recovery, not the cause. The interviewer will ask why the deploy was possible, and the story has no answer.

</details>

### Checkpoint 4 — The Failure

<details>
<summary>Why is recovery the least important beat?</summary>

Because recovery is expected. Any competent engineer can roll back. The judgment is in the bet, the missed signal, the cost you accepted, and the systemic change. Recovery proves you can operate; the other beats prove you can learn.

</details>

<details>
<summary>What makes a lesson durable?</summary>

It changes a system, not an intention. A checklist item, a test, a dashboard, a review gate, or a policy survives team changes and memory loss. "I will be more careful" does not.

</details>

---

## The Rubric

Score each story 1–4. Below 3 on any dimension, rewrite before rehearsing.

| Dimension | 1 | 3 | 4 |
|---|---|---|---|
| **Stakes** | "It was important" | Named users, scale, or money | A tension someone could disagree with |
| **Agency** | "We" throughout | Clear I/we split | Decisions named, execution credited |
| **Evidence** | Memory only | One dashboard or doc | Before/after with scope and caveat |
| **Trade-off** | No alternative | One alternative named | Cost accepted and reversal condition |
| **Conflict** | Everyone agreed | A disagreement mentioned | The other side's best argument, steelmanned |
| **Failure** | None | A mistake admitted | Cost quantified and a systemic fix |
| **Reflection** | "Nothing" | One thing to change | A change already made and verified |
| **Compression** | Rambles | Four minutes | Four minutes with a 30-second version |

**A 4 across the board is rare and unnecessary.** Aim for 3+ everywhere and one 4 on the dimension the story is meant to prove. A vision story should score 4 on stakes and trade-off; a failure story should score 4 on conflict and reflection.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Leading with the architecture | Answers "what", not "why it mattered" | Lead with the tension and the result |
| A precise number with no source | Unfalsifiable, so assumed inflated | Tier the evidence or use a range |
| "We" for a decision you made | Hides your judgment | "I decided, we built" |
| "I" for the team's execution | Reference check ends the loop | Credit the team explicitly |
| No conflict | Reads as execution, not leadership | Name the best opposing argument |
| No cost | A decision without a price is a task | State money, time, or trust given up |
| Failure with no systemic fix | "I learned to be careful" | Add the check that now exists |
| Ten decisions in four minutes | Nothing lands | Three decisions, one conflict, one mistake |
| Anecdote instead of evidence | Charming but unverifiable | Pair every anecdote with an artifact |
| The same story for every question | Signals a thin bank | 8–10 stories, 2–3 themes each |

### Spot the Mistake

> A candidate says: "My project saved $2M, cut latency in half, and improved reliability to 99.99%. Everyone loved it." What is wrong?

<details>
<summary>Answer</summary>

Four claims, no scope, no baseline, no cost, no conflict. Each number needs a denominator and a source, and the absence of any trade-off is the tell: a project that improved cost, latency, and reliability at once either had a very unusual starting point or is being described by someone who did not own the trade-offs.

The interviewer will pick one number and ask how it was measured. A strong candidate answers with the query, the window, and the caveat. A weak one says "it was on the dashboard" and loses the other three claims with it.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Case study first, artifacts derived | Write the story directly | Three versions from one source cannot contradict | The story is short and single-use |
| Evidence tiers | Precise numbers from memory | Trust is the currency of the loop | The number is illustrative, not evidential |
| Ranges under NDA | Absolute figures | Honest and still informative | You have written permission to disclose |
| Six-beat failure story | "What went wrong and how I fixed it" | Forces cost and systemic change | The failure is trivial |
| 4-minute narrative | 8–10 minutes | Attention and time discipline | The round is explicitly a deep dive |
| 8–10 stories | 3 deep stories | Theme coverage and no single point of failure | The loop is one round |
| 3+ rubric score | Perfection | Diminishing returns | The story is the anchor for a level |

---

## The 45-Minute Drill

Pick one project. Build the case study and rehearse it.

| Minutes | What to do | Output |
|---|---|---|
| 0–5 | Write the tension and the result in two sentences | The hook |
| 5–12 | Build the evidence table: claim, tier, source, caveat | 6–10 claims |
| 12–20 | Write the so-what ladder | Activity → impact |
| 20–28 | Draft the four-minute narrative | Six beats, timed |
| 28–35 | Answer the 12 probes out loud | Gaps marked |
| 35–42 | Write the failure story, six beats | Cost and systemic fix |
| 42–45 | Score with the rubric; pick one 4 and fix one 1 | Revision list |

<details>
<summary>Show the model output</summary>

1. **Hook:** "Forty services emitted directly to a vendor; cost grew with every service. I moved them behind a collector and cut unit cost 38% while adding tracing — but the first canary passed a migration that silently stopped fulfillment for 0.3% of orders."
2. **Evidence:** billing ratio (tier 5), dashboard p99 (tier 4), RFC (tier 2), support ticket count (tier 3).
3. **Ladder:** activity → one pipeline; output → six teams, one config; outcome → MTTD 45 → 12 min; impact → 38% unit cost and a vendor switch as a config change.
4. **Narrative:** situation 40 s, strategy 40 s, task 20 s, action 90 s (collector vs sidecar, tail sampling, the conflict with the SRE lead), result 40 s, reflection 20 s.
5. **Probes:** the counterfactual is cost growth; the first attempt was per-pod sidecars at 8% overhead; the SRE lead wanted managed and was right about on-call; the cost was two engineers for two quarters.
6. **Failure:** the canary measured availability, not the semantic invariant; 2,100 orders; fix is a shadow eligibility comparison in the migration checklist.
7. **Rubric:** stakes 4, evidence 4, conflict 3, failure 4, compression 3. Fix compression by cutting the option matrix.

</details>

---

## Interview Simulator

### Q1. How do you decide which projects become stories?

<details>
<summary>Model answer</summary>

I map projects to the themes the loop tests — technical judgment, influence, conflict, failure, developing others, incidents. A story is worth writing if it covers at least two themes and has an evidence trail. Then I check coverage: if a theme depends on one story, I need another. The three big platform projects cover vision and technical depth; they do not cover conflict or failure, so those are separate stories.

**What earns the point:** coverage and evidence, not a list of impressive projects.

</details>

### Q2. How do you talk about impact when the numbers are confidential?

<details>
<summary>Model answer</summary>

I use ratios, ranges, and indexes, and I say which technique I am using. "I cannot share the absolute spend, but unit cost fell 38% over two months, measured from billing, and the scope excludes engineering time." That gives the interviewer a defensible signal without disclosing anything, and it shows I know what the number means.

**What earns the point:** naming the technique and the scope, not refusing to answer.

</details>

### Q3. What is the strongest failure story you have?

<details>
<summary>Model answer</summary>

A migration where the canary passed because I measured availability and the bug was semantic: a new status value was excluded from fulfillment. It reached 0.3% of orders before a seller ticket found it. The durable fix was a shadow comparison of downstream eligibility for every state-changing migration, which has caught two since. The lesson is to canary the invariant, not the symptom.

**What earns the point:** a specific bet, a misread signal, a quantified cost, and a systemic fix.

</details>

### Q4. How do you separate your contribution from the team's?

<details>
<summary>Model answer</summary>

I use I for decisions and artifacts I owned, we for execution, and they for work I depended on. For example: "I wrote the vision and chose sidecar mode to avoid a cutover; we rolled it out cluster by cluster; the SRE team wrote the runbooks and I reviewed them." That is more credible than claiming the whole program, and it is what a reference would say.

**What earns the point:** precision and the willingness to credit others.

</details>

### Q5. What if the interviewer challenges a number you cannot defend?

<details>
<summary>Model answer</summary>

I say what tier it is. "That one is from memory, so treat it as an order of magnitude; the ratio I can defend is the 38% from billing." Downgrading a claim costs less trust than defending a number I cannot source. Interviewers respect the correction because it shows I distinguish evidence from recollection.

**What earns the point:** the willingness to downgrade and the tier vocabulary.

</details>

### Q6. How do you compress a 900-line case study into four minutes?

<details>
<summary>Model answer</summary>

I keep one tension, three decisions, one conflict, one number with a source, one caveat, and one reversal. The architecture gets one sentence. Everything else stays in the deep-dive for follow-ups. The test is whether the interviewer can repeat the story in the debrief; if it needs the diagram, it is not compressed enough.

**What earns the point:** selection, not speed.

</details>

---

## Flashcards

<details>
<summary>What are the three story formats?</summary>

SSTAR narrative (4 minutes, behavioral), design deep-dive (20–40 minutes, technical), and incident narrative (8 minutes, ownership). One case study feeds all three.
</details>

<details>
<summary>What are the six evidence tiers?</summary>

Memory, ticket/PR/design doc, dashboard or metric query, before/after measurement, billing or invoice, external confirmation. A claim can be one tier weaker than the decision it supports.
</details>

<details>
<summary>What is the so-what ladder?</summary>

Activity → output → outcome → impact. Most weak stories stop at activity; strong ones reach impact with a number and a scope.
</details>

<details>
<summary>Why is SSTAR not STAR?</summary>

The extra S is Strategy: the thesis you chose and the alternative you rejected. It is what distinguishes principal judgment from senior execution.
</details>

<details>
<summary>What are the six beats of a failure story?</summary>

The bet, the signal, the decision, the cost, the recovery, and the change. Recovery is the least important; the systemic change is the point.
</details>

<details>
<summary>What makes a lesson durable?</summary>

It changes a check, test, dashboard, or review gate — not an intention. "I will be more careful" does not survive a team change.
</details>

<details>
<summary>How do you quantify under NDA?</summary>

Use a ratio, a range, an index, an order of magnitude, or a relative change, and state which technique you are using and what it hides.
</details>

<details>
<summary>What is the credit split?</summary>

I for decisions and artifacts you owned, we for team execution, they for work you depended on or enabled. Never claim execution you did not do.
</details>

<details>
<summary>How many stories does a full loop need?</summary>

Eight to ten, each covering two or three themes, so no theme depends on a single story.
</details>

<details>
<summary>What is the tell of a thin story?</summary>

No conflict, no cost, and no mistake. If nobody disagreed and nothing was given up, it was execution, not judgment.
</details>

<details>
<summary>What should every number have?</summary>

A denominator, a time window, an inclusion rule, a baseline, and a source tier. Without them it is a guess.
</details>

<details>
<summary>What is the one-sentence test for a failure story?</summary>

Can you name the check that exists now because of it? If not, the lesson is still an intention.
</details>

---

## One-Screen Cheat Card

| Layer | Rule | Number |
|---|---|---|
| Formats | Narrative, deep-dive, incident | **3** |
| Narrative | Six beats, three decisions | **4 min** |
| Evidence | Tier every claim | **6 tiers** |
| Quantify | Ratio, range, index, magnitude | **5 techniques** |
| Probes | Interrogate before they do | **12** |
| Failure | Bet, signal, cost, change | **6 beats** |
| Coverage | 2–3 themes per story | **8–10 stories** |
| Credit | I decide, we build, they operate | **Say it** |
| Test | Can it survive "how do you know?" | **One rule** |

**The one sentence:** *Prove the change, price the cost, and name what you would reverse.*

---

## Glossary

| Term | Meaning |
|---|---|
| **SSTAR** | Situation, Strategy, Task, Action, Result — STAR plus the decision thesis |
| **Evidence tier** | The strength of a claim's source, from memory to external confirmation |
| **So-what ladder** | Activity → output → outcome → impact |
| **Counterfactual** | What would have happened without the decision |
| **Reversal condition** | The fact that would have changed your decision |
| **Credit split** | Precise use of I, we, and they |
| **Shadow comparison** | Running a new path in parallel and comparing results without serving them |
| **Business invariant** | A rule that must hold for the business, not just for the system's availability |
| **Anchor story** | The one story you can tell at full depth for a level-defining interview |

---

## Teach-Back Challenge

<details>
<summary>1. Why is activity not impact?</summary>

Activity describes what you did; impact describes what changed for the business. "Migrated 40 services" is activity. "Cut unit cost 38% and reduced MTTD from 45 to 12 minutes" is impact. Interviewers calibrate level on impact and judgment, not on effort.

</details>

<details>
<summary>2. Why does a precise number without a source hurt more than a range?</summary>

Because precision implies measurement. If the interviewer probes and the source is memory, the precision was fabricated, and every other number becomes suspect. A range is honest about uncertainty and survives the probe.

</details>

<details>
<summary>3. What makes a failure story increase trust?</summary>

A specific bet, a signal you misread, a quantified cost, and a systemic change. It shows you can hold two things at once: ownership of the mistake and a clear model of why it happened. Minimizing the cost destroys the trust the honesty earned.

</details>

<details>
<summary>4. Why is the credit split a technical skill?</summary>

Because principal work is done through others. Describing it precisely requires understanding which decisions were yours, which execution was the team's, and which dependencies were someone else's. Vague credit signals vague ownership.

</details>

<details>
<summary>5. How do you choose the three decisions for a four-minute narrative?</summary>

Pick the ones with a real alternative and a cost: the architecture choice, the adoption or sequencing choice, and the one where someone disagreed. Leave out anything that was executed without a trade-off; it belongs in the deep-dive, not the narrative.

</details>

---

## One-Minute Recall

<details>
<summary>Reveal the numbers</summary>

1. **3** formats, **4 minutes** for the narrative.
2. **6** evidence tiers, **5** quantification techniques.
3. **12** probes, **6** failure beats.
4. **8–10** stories, **2–3** themes each.
5. **3** decisions and **1** conflict in the action block.
6. **1** systemic change per failure story.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can build an evidence table for one project
- [ ] 3 — I can write the four-minute narrative
- [ ] 4 — I can answer the 12 probes and tell a failure story
- [ ] 5 — I can score 3+ on every rubric dimension

If you scored 3 or below, rewrite one story with the rubric. If you scored 4–5, rehearse it out loud and record yourself.

---

## Related

- [Body of Work index](README.md) — the case studies this method produces
- [Case-study template](case-study-template.md) — the fill-in structure
- [CloudWatch to OpenTelemetry](cloudwatch-to-opentelemetry-migration.md) — a worked migration narrative
- [Thanos metrics platform](thanos-global-metrics-platform.md) — vision, architecture, and phased rollout
- [Maker-checker on Temporal](maker-checker-temporal-workflow.md) — a workflow and LLD story
- [My story bank](../Leadership/my-stories/README.md) — the four-minute versions and theme matrix
- [SSTAR examples](../Leadership/sstar-examples/README.md) — templates with placeholder companies
- [Architecture review playbook](../Architecture/architecture-review-playbook.md) — the technical interrogation this mirrors

---

*Calibrated to: Principal Engineer behavioral and deep-dive rounds — one tension, three decisions, six evidence tiers, a priced failure, and a systemic fix.*

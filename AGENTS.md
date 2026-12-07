# AGENTS.md — The Content System

> Read this before writing or rewriting any document in this repository. It defines the structure, voice, and visual grammar that make a 600-line design understandable in 60 seconds.

**Canonical companion:** [LEARNING_SYSTEM.md](LEARNING_SYSTEM.md) explains why this system exists and how it rolls out.<br>
**Factual quality bar:** [CONTRIBUTING.md](CONTRIBUTING.md).<br>
**Role and domain context:** [CLAUDE.md](CLAUDE.md).

---

## 1. The Contract

You are writing for a **principal or staff engineer preparing for a FAANG-level interview**. They are time-poor, technically strong, and allergic to filler. They do not need a simpler version of the topic. They need a **fast entry ramp into the real depth**.

Every flagship page must work at three speeds:

| Speed | The reader should be able to | The page must provide |
|---|---|---|
| **60 seconds** | Explain the design in one breath | Tension, 30-second version, five numbers, big picture, three hard problems |
| **10 minutes** | Draw the write and read paths | Requirements, math, storage choice, architecture, APIs, checkpoints |
| **45 minutes** | Defend the design under follow-ups | Deep dives, failure modes, 10× scale, drill, interview questions, flashcards |

> [!IMPORTANT]
> **The one rule:** the first screen stands alone, the last screen tests something, and the depth never leaves.

---

## 1a. Repository Context

This is the single source of truth for **Principal / Staff Engineer** interview preparation at FAANG and FAANG-adjacent companies. The target is not coverage; it is the ability to make and defend technical decisions.

| Section | What it covers |
|---|---|
| [AI](AI/README.md) | AI engineering, LLM systems, agents, evals, guardrails, inference, RAG |
| [HLD](HLD/README.md) | System design at scale: RESHADED designs, case studies, trade-offs, cloud patterns |
| [LLD](LLD/README.md) | OOP/SOLID, design patterns, OOD problems, DDD, system components |
| [technologies](technologies/README.md) | Per-technology deep dives: architecture, internals, tuning, production |
| [Architecture](Architecture/README.md) | ADRs, RFCs, distributed systems, DDD, microservices, database design |
| [Development](Development/README.md) | CI/CD, code review, testing, observability, incidents, standards |
| [Security](Security/README.md) | AuthN/AuthZ, cryptography, zero trust, threat modeling, pentesting |
| [Leadership](Leadership/README.md) | SSTAR stories, principal-engineer skills, manager frameworks, influence |
| [ProjectManagement](ProjectManagement/README.md) | OKRs, estimation, roadmaps, metrics, stakeholder communication |
| [DSA](DSA/README.md) | Pattern playbooks, practical coding drills, system-design data structures |
| [Books](Books/README.md) | Chapter-level summaries with actionable takeaways |
| [CloudArchitecture](CloudArchitecture/README.md) | AWS, Azure, GCP, multi-cloud, cloud patterns |
| [languages](languages/README.md) | Java, Kotlin, Python internals and idioms |
| [Reference](Reference/cheatsheets/README.md) | Redis, Kafka, SQL, Kubernetes, HTTP cheatsheets |
| [research_papers](research_papers/README.md) | Foundational paper summaries |
| [Body_Of_Work](Body_Of_Work/README.md) | Real production programs and migrations |

**Quality bar (all documents):**

1. **Concrete numbers** — QPS, latency, storage, node count, cost. State assumptions.
2. **Explicit trade-offs** — a table with both sides, a recommendation, and a reversal condition.
3. **Failure modes** — detection, blast radius, mitigation, recovery, degraded behavior.
4. **Consistency position** — CP/AP, strong/eventual, and what happens during a partition.
5. **Interview framing** — what is being tested and what a strong answer sounds like.
6. **Navigability** — linked from a section README; no broken links; no orphans.

The full role context, repository history, and interview modes are in [CLAUDE.md](CLAUDE.md). The factual standards and templates are in [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 2. The Reader's State of Mind

Assume the reader:

- Knows distributed systems basics but has not seen this specific design.
- Is scanning on a laptop or phone between meetings.
- Will decide in **10 seconds** whether the page is worth their time.
- Will return to the page later as a reference.
- Will be judged on whether they can **reproduce and defend** the design, not whether they recognize the terms.

Therefore:

- Lead with the **conclusion**, then the reasoning.
- Put the **map** before the territory.
- Make every section **skimmable in isolation**.
- End with a **test**, not a summary.

---

## 3. The Page Skeleton

Use this skeleton for HLDs and technology deep dives. Adapt the labels for trade-offs, ADRs, LLDs, and leadership stories, but keep the three-speed contract.

```markdown
# <Type>: <Name>

> **One-line tension.** <The hard thing this design solves.>

**Scale:** <users, QPS, data> · **Target:** <level/company>
**Reading time:** 60 seconds · 10 minutes · 45 minutes
**Prerequisites:** <2–4 links>

## Choose Your Depth
## The 30-Second Version
### The Five Numbers That Matter
## The Big Picture
### Follow One <Request/Click/Message>
### The Three Hard Problems
### Checkpoint 1

## Level 1 — The Math and the Choices
### 1.1 Requirements: Separate the SLAs
### 1.2 The Arithmetic
### 1.3 The Key Choice
### Checkpoint 2

## Level 2 — The Design
### 2.1 Detailed Architecture
### 2.2 Write Path
### 2.3 Read Path
### 2.4 APIs
### Checkpoint 3

## Level 3 — The Deep Dives
### 3.1 <Hard problem 1>
### 3.2 <Hard problem 2>
### 3.3 <Hard problem 3>
### 3.4 <Operational question>
### 3.5 <Scaling question>
### Checkpoint 4

## Failure Modes: What the User Sees
## At 10× Scale
## Common Mistakes
## Decision Log
## The 45-Minute Whiteboard Drill
## Interview Simulator
## Flashcards
## One-Screen Cheat Card
## Glossary
## Related
```

Not every page needs every block. A one-page trade-off may skip the drill. But a flagship HLD should have all of them.

---

## 4. Block-by-Block Rules

### 4.1 Hook

One or two lines. State the **tension**, not the topic.

| Weak | Strong |
|---|---|
| "This document describes a URL shortener." | "One click. 20 ms to redirect. 90 seconds to count. Zero lost." |
| "Ad click aggregation is important." | "The redirect path and the counting path have opposite constraints." |

### 4.2 The 30-Second Version

Four short paragraphs, in this order:

1. **Problem** — the constraint that makes the design hard.
2. **Solution** — the core mechanism, in one or two sentences.
3. **Hardest part** — the thing an interviewer will probe.
4. **One sentence** — the memorable compression.

Then one `> [!IMPORTANT]` callout with the single decision that unlocks the design.

### 4.3 The Five Numbers

A five-row table. Each row has a number, a value, and **why it matters**. These are the anchors the reader will use to reconstruct the design.

### 4.4 The Big Picture

A Mermaid diagram with **five to seven nodes**. Two visual channels maximum: solid for write, dashed for read, or color for sync/async. Label edges with verbs.

After the diagram, a **"follow one request"** table with 6–8 timestamped rows. This turns the boxes into a story.

### 4.5 The Three Hard Problems

A three-row table:

| Problem | The naive answer | The principal answer |
|---|---|---|

This is the interview's real content. If you cannot name three, you do not yet understand the design.

### 4.6 Level 1 — Math and Choices

- Split requirements into the **user-facing SLA** and the **analytics/batch SLA**.
- Put the headline arithmetic in a compact table.
- Put the full derivation in `<details>`.
- End with the **key storage or architecture choice** and the rejected alternative.

### 4.7 Level 2 — Design

- Show the detailed architecture.
- Separate the **write path** and **read path** into their own subsections.
- Use tables with a **"why"** column, not just a list of steps.
- Put full API payloads in `<details>`; keep the contract and error cases visible.

### 4.8 Level 3 — Deep Dives

One subsection per hard problem. Each subsection should contain:

1. The question in plain language.
2. The mechanism, with a diagram or table.
3. The cost or failure mode.
4. A `> [!WARNING]` or `> [!NOTE]` with the nuance an interviewer would probe.

### 4.9 Failure Modes

A table with **what the user sees**, not just what breaks. Include detection, recovery, and the degraded behavior.

### 4.10 At 10× Scale

A table of bottleneck → symptom → fix. Name the **first** bottleneck explicitly. Principal candidates know what breaks first.

### 4.11 Interview Simulator

Five questions. Each has:

- The question.
- A hidden model answer in `<details>`.
- A **"what earns the point"** line.

Questions should test **decisions and failure modes**, not definitions.

### 4.12 Flashcards

10–15 cards. One concept per card. Question in `<summary>`, answer in the body. No card should require scrolling.

### 4.13 Cheat Card

One table or ASCII box with the layers, choices, and key numbers. This is the last-minute review.

### 4.14 Glossary

Only terms a strong engineer from another domain would not know. Ten entries maximum.

---

## 5. Visual Grammar

| Element | Use it for | Do not use it for |
|---|---|---|
| `> [!IMPORTANT]` | The one decision to remember | More than one per reading zone |
| `> [!TIP]` | Intuition, analogy, mnemonic | Generic advice |
| `> [!WARNING]` | Failure mode, trap, contradiction | Every other paragraph |
| `> [!NOTE]` | Interview lens, correctness nuance | Long explanations |
| `> [!CAUTION]` | Security or correctness anti-pattern | Style preferences |
| `<details>` | Answers, optional math, full API payloads | The core narrative |
| Mermaid | Flow, sequence, state | Decoration |
| Table | Comparisons, numbers, decisions | Narrative prose |
| ASCII | One-screen cheat card | Complex architecture |
| **Bold** | Key term on first use | Whole sentences |

### Callout test

Before adding a callout, ask: **would the reader make a wrong decision without it?** If no, delete it. Callouts are scarce signals, not decoration.

**Budget:** one `> [!IMPORTANT]` per reading zone — the 30-second version, Level 1, Level 2, Level 3 — plus at most one in the 10× section. Hard cap five per page. If a page needs a sixth, the design has more than one central decision and should be split.

---

## 5a. Color and Icon System

Color is **semantic**, not decorative. Use the same palette on every page so a reader learns it once.

| Color | Fill / stroke | Meaning |
|---|---|---|
| Blue | `#E3F2FD` / `#1E88E5` | Client, edge, ingress |
| Green | `#E8F5E9` / `#43A047` | Write path, healthy, success |
| Orange | `#FFF3E0` / `#FB8C00` | Storage, durable state |
| Purple | `#F3E5F5` / `#8E24AA` | Read path, query, analytics |
| Red | `#FFEBEE` / `#E53935` | Failure, blocked, risk |
| Gray | `#ECEFF1` / `#546E7A` | External or optional |

Every Mermaid diagram starts with the same class definitions:

```mermaid
flowchart LR
    A[Client] --> B[Write service]
    B --> C[(Store)]
    C --> D[Query service]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B write
    class C storage
    class D read
```

### Icon vocabulary

Use icons as **wayfinding**, never as decoration. One icon per heading, and only in `###` subheadings or section kickers — not in `##` headings that are link targets, because icons change the anchor slug.

| Icon | Meaning |
|---|---|
| ⚡ | 30-second version, speed |
| 🗺️ | Big picture, map |
| 🧮 | Math, estimation |
| 🏗️ | Design, architecture |
| 🔬 | Deep dive |
| 💥 | Failure modes |
| 📈 | Scale, 10× |
| ⚠️ | Common mistakes |
| 🧭 | Decision log |
| ⏱️ | Timed drill |
| 🎤 | Interview simulator |
| 🎴 | Flashcards |
| 🏁 | Cheat card |
| 📚 | Glossary |
| 🔗 | Related |

**Rules:**

- No emoji in prose. Icons belong in headings, table cells, and the legend.
- Color must encode meaning. If a node is blue, it is client/edge; if orange, it is storage.
- Do not use more than two colors in the first diagram beyond the semantic palette.
- Always include a one-line legend when a diagram uses more than three colors.

### Progress and confidence

Every flagship page starts with a progress tracker and ends with a confidence check. Both use GitHub task lists, which are clickable in the browser.

```markdown
### Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Interview simulator
- [ ] Flashcards
```

```markdown
### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the flow
- [ ] 3 — I can draw the design
- [ ] 4 — I can defend the trade-offs
- [ ] 5 — I can handle the follow-ups
```

---

## 6. Interaction Patterns

### Predict then reveal

```markdown
> **Predict:** If Redis dies, what happens to click counts?

<details>
<summary>Reveal</summary>

The Bloom filter gate is disabled. Flink state-only dedup continues, so
correctness is preserved but state size rises. Accept a brief dedup gap.

</details>
```

### Checkpoint

```markdown
### Checkpoint 2 — The Math

<details>
<summary>Why is the aggregated row count ~100M/day rather than 14.4B?</summary>

Because most ads receive no clicks in most minutes. The row count is
bounded by non-zero `(ad_id, minute)` buckets.

</details>
```

### Spot the mistake

```markdown
> **Spot the mistake:** A candidate partitions Kafka by `click_id`.
> What breaks?

<details>
<summary>Answer</summary>

Per-ad ordering and dedup locality disappear. The hot-ad problem gets
worse, and Flink keyed state no longer aligns with the partition key.

</details>
```

### Choose (multiple choice)

```markdown
### Choose the Algorithm

> **Question:** You are limiting a bulk export that must allow a small burst
> but a strict sustained rate. Which algorithm do you choose?

| Option | Choice |
|---|---|
| **A** | Fixed window counter |
| **B** | Sliding log |
| **C** | Token bucket with cost-weighted consumption |
| **D** | Leaky bucket with no burst |

<details>
<summary>Reveal the answer</summary>

**C.** Token bucket matches the product language, supports cost-weighted
consumption, and is exact at the configured rate. A allows a 2× boundary
burst; B is memory-heavy at volume; D forbids the intended burst.

</details>
```

Four options, one defensible answer, and every distractor is a mistake a strong engineer would actually make. Never use "all of the above".

### Decision fork

Two defensible paths, a recommendation, and the condition that would reverse it. The reader must commit before the reveal.

```markdown
### Decision Fork: Strict Global or Local Approximate?

> **Choose:** A security team wants an exact global limit on login attempts.
> Local buckets or a Redis check per request?

<details>
<summary>Reveal the recommendation</summary>

Strict Redis per request for the login route: low volume, high cost of
overshoot, 0.5–2 ms is acceptable there. Keep local buckets for the
high-volume read paths. Reverse this if login volume grows enough that the
round trip dominates.

</details>
```

### Debug the design

A broken candidate design with three to five named bugs. The answer lists each bug and the fix, in the order an interviewer would probe them.

```markdown
### Debug the Design

> **Scenario:** A candidate dedups on `notification_id`, retries the provider
> five times with no timeout, and shares one email account with marketing.

<details>
<summary>Reveal the bugs</summary>

1. Dedup on the notification ID fails on the retry path it protects.
2. Unbounded retries amplify the outage and create duplicates.
3. A shared account lets a campaign consume the transactional quota.

</details>
```

### Interviewer interrupt

One hard follow-up in the interviewer's voice, answered in the first person and kept under five sentences. This is the pattern for the question that arrives mid-sentence and derails unprepared candidates.

```markdown
### Interviewer Interrupt

> **Interviewer:** "Redis is down. Do you fail open or fail closed?"

<details>
<summary>Model answer</summary>

Neither, globally. Paid traffic fails open with the local bucket enforcing
the configured rate; anonymous traffic fails closed; login and OTP fail
closed; quotas reconcile asynchronously.

</details>
```

### Teach-back challenge

Five prompts after the glossary, each hidden, each phrased as "explain X without notes". The answer is one paragraph and must reference a number.

### One-minute recall

Six numbers, hidden, immediately before the confidence check. If the reader cannot reproduce the numbers, the page did not land.

### Budget per page

| Pattern | Count | Placement |
|---|---:|---|
| Predict before you scroll | 1–2 | Level 1, Level 2 |
| Checkpoint | 4 | After each level |
| Choose | 1 | Level 2 |
| Decision fork | 1 | Level 3 |
| Debug the design | 1 | Level 3 |
| Interviewer interrupt | 1–2 | Level 3 |
| Spot the mistake | 1 | Common mistakes |
| Teach-back | 1 | After the glossary |
| One-minute recall | 1 | Before the confidence check |

Every interactive block needs a hidden answer, must be answerable from the page alone, and must test a decision rather than a definition.

### Whiteboard drill

A timed table plus a 1–4 rubric. Include a hidden model outline. The drill should take 45 minutes and mirror a real interview loop.

---

## 7. Writing Rules

### Sentence and paragraph

- One idea per paragraph. **Three sentences maximum.**
- One concept per section. If a section teaches two things, split it.
- Prefer **verbs** over nominalizations: "the service publishes" not "the publication of the event occurs."
- Use **present tense** for how systems work, past tense for incidents.
- Define an acronym on first use unless it is universal in the section.

### Numbers

- Every number has a **unit** and a **source or calculation**.
- Give the number an **anchor**: "100M clicks/day ≈ 1,157/s average."
- State assumptions before conclusions.
- Never write "fast", "scalable", or "low latency" without a number.
- If you cannot verify a number, say "reported" or omit it.

### Voice

- Direct, precise, calm.
- No marketing adjectives: "revolutionary", "game-changing", "seamless", "unlock".
- No filler: "simply", "just", "obviously", "it is important to note".
- No emoji in technical documents. Status markers in indexes are the exception.
- No exclamation marks.

### Structure

- Lead with the decision.
- End every major section with a takeaway, a transition, or a checkpoint.
- Do not nest bullets deeper than two levels.
- Do not use a heading for a single sentence.
- Do not repeat the same idea in a callout, a table, and a paragraph.

---

## 8. Diagram Rules

1. **The first diagram is a map.** Five to seven nodes. Left to right or top to bottom.
2. **Label every edge with a verb.** "publishes", "reads", "returns", "replicates".
3. **Put the number on the edge** when latency or volume matters.
4. **Two visual channels maximum.** Solid/dashed or two colors. Not five.
5. **Keep node labels under five words.**
6. **The detailed diagram comes later.** It can be larger, but it must use the same vocabulary as the simple one.
7. **Mermaid only.** No images that cannot be edited in the repo.
8. **No diagram without a sentence that tells the reader what to notice.**

---

## 9. Converting an Existing Document

Do not rewrite the facts. Restructure the reading experience.

1. **Read the whole document.** Write the one-sentence tension.
2. **Extract the five numbers.** If there are more than five, choose the ones that drive decisions.
3. **Draw the five-node big picture.** Then find the detailed diagram and keep it for Level 2.
4. **Trace one request.** Add timestamps. This exposes gaps in the design.
5. **Name the three hard problems.** These become the deep dives.
6. **Reorganize the existing content** under Level 1, Level 2, and Level 3.
7. **Move optional derivations and full payloads** into `<details>`.
8. **Add four checkpoints, five interview questions, and ten flashcards.**
9. **Add failure modes with user impact, common mistakes, and 10× scale.**
10. **Add a decision log and a cheat card.**
11. **Run `node scripts/repo-health.mjs --strict`.**
12. **Read it aloud. Cut 20%.** If a sentence does not change the reader's model, delete it.

### What to preserve

- Every number and its derivation.
- Every trade-off and its reversal condition.
- Every failure mode and recovery path.
- Every API contract and error case.
- Every source or production example.

### What to change

- The order: model first, details second.
- The visual weight: diagrams and tables before prose.
- The length of paragraphs: shorter.
- The number of entry points: one clear path per speed.
- The ending: a test, not a summary.

---

## 10. Definition of Done

A flagship page is done when:

- [ ] The hook states a tension, not a topic.
- [ ] The 30-second version fits on one screen.
- [ ] The five numbers table is present and each number has a "why".
- [ ] The first diagram has **≤ 7 nodes**.
- [ ] One request is traced with timestamps.
- [ ] The three hard problems are named.
- [ ] Requirements separate the user-facing SLA from the analytics SLA.
- [ ] The full arithmetic is present, with optional depth in `<details>`.
- [ ] The write path and read path are separate.
- [ ] The API contracts include error cases.
- [ ] Each deep dive names a cost or failure mode.
- [ ] Failure modes include **what the user sees**.
- [ ] The 10× scale section names the first bottleneck.
- [ ] There are **≥ 4 checkpoints** with hidden answers.
- [ ] There are **≥ 5 interview questions** with model answers and "what earns the point".
- [ ] There are **≥ 10 flashcards**.
- [ ] The page carries the full interaction set: predict, choose, decision fork, debug, interviewer interrupt, spot the mistake, teach-back, and one-minute recall.
- [ ] The cheat card fits on one screen.
- [ ] Semantic color classes are applied to every Mermaid diagram.
- [ ] The page starts with a progress tracker and ends with a confidence check.
- [ ] Every internal link resolves.
- [ ] The section README links the page.
- [ ] `node scripts/repo-health.mjs --strict` passes.
- [ ] No emoji, no placeholder text, no marketing adjectives.
- [ ] A human has read it end to end.

---

## 11. What Not to Do

| Anti-pattern | Why it fails |
|---|---|
| Delete depth to shorten the page | The depth is the product |
| Write a "summary" that repeats the document | A summary must be a model, not a copy |
| Start with a 20-node architecture diagram | Reproduces the cognitive load |
| Put the core narrative in `<details>` | Readers should not click to understand |
| Use quizzes for trivia | Test decisions, trade-offs, and failures |
| Add a callout to every paragraph | Callouts lose meaning |
| Use color without meaning | Turns the palette into decoration |
| Put an icon in every heading | Noise; icons are wayfinding, not wallpaper |
| Use emoji in prose | Noise, not signal |
| Invent a number to fill a table | Destroys trust; use "reported" or omit |
| Add a second source of truth | Link to the canonical document |
| Build a site before the pages work | Rendering is not learning |

---

## 12. Relationship to Other Files

| File | Owns | Does not own |
|---|---|---|
| [AGENTS.md](AGENTS.md) | Page structure, voice, visual grammar, conversion recipe | Factual standards, domain scope |
| [LEARNING_SYSTEM.md](LEARNING_SYSTEM.md) | Why the system exists, rollout, metrics | Per-page rules |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Quality bar, templates, linking rules, review process | Learning experience |
| [CLAUDE.md](CLAUDE.md) | Role context, repo map, interview modes | Page design |
| [scripts/repo-health.mjs](scripts/repo-health.mjs) | Link, index, prefix, placeholder, orphan checks | Content quality |

**Conflict resolution:** CONTRIBUTING.md wins on facts; AGENTS.md wins on presentation; CLAUDE.md wins on scope.

---

## 13. The One-Paragraph Version

> Write for a principal engineer who has 60 seconds. Give them the tension, the five numbers, a five-node map, one traced request, and the three hard problems. Then let them go deeper at 10 minutes and 45 minutes. Keep every number and every trade-off. Cut every sentence that does not change the model. End with a test, not a summary.

---

**Reference implementations:** [HLD/designs/url-shortener.md](HLD/designs/url-shortener.md), [HLD/designs/news-feed.md](HLD/designs/news-feed.md), [HLD/designs/chat-system.md](HLD/designs/chat-system.md), [HLD/designs/ride-matching.md](HLD/designs/ride-matching.md), [HLD/designs/rate-limiter.md](HLD/designs/rate-limiter.md), [HLD/designs/video-streaming.md](HLD/designs/video-streaming.md), [HLD/designs/notification-platform.md](HLD/designs/notification-platform.md), and [HLD/designs/ad-click-aggregator.md](HLD/designs/ad-click-aggregator.md)

# The Learning System

> The repository has depth. This is the layer that makes the depth learnable.

**Status:** Pilots complete on [URL Shortener](HLD/designs/url-shortener.md), [News Feed](HLD/designs/news-feed.md), [Chat / Messaging](HLD/designs/chat-system.md), [Ride Matching](HLD/designs/ride-matching.md), [Rate Limiter](HLD/designs/rate-limiter.md), [Video Streaming](HLD/designs/video-streaming.md), [Notification Platform](HLD/designs/notification-platform.md), and [Ad Click Aggregator](HLD/designs/ad-click-aggregator.md). Rollout in progress.<br>
**Canonical rules for writers:** [AGENTS.md](AGENTS.md)<br>
**Quality bar:** [CONTRIBUTING.md](CONTRIBUTING.md)

---

## The 60-Second Version

The repo is a 189,000-line reference manual. That is the right shape for lookup and the wrong shape for learning. A reader lands on a 600-line design, sees a table of contents and a wall of tables, and has no way to tell what matters in the first minute.

The fix is not to delete depth. It is to add a **three-speed learning layer** on top of it:

| Speed | Reader question | What the page gives them |
|---|---|---|
| **60 seconds** | "What is this and why does it matter?" | A one-screen summary, a simple diagram, and the three hard problems |
| **10 minutes** | "How does it work?" | The write path, read path, APIs, and key numbers |
| **45 minutes** | "Can I defend it?" | Deep dives, failure modes, drills, and hidden model answers |

Every page keeps its full technical content. The layer changes the **order**, the **visual weight**, and the **recall loop** — not the facts.

> [!IMPORTANT]
> The goal is not easier content. The goal is **faster comprehension and better recall at the same depth**.

---

## The Problem We Are Solving

| Symptom | What it looks like | Root cause |
|---|---|---|
| The 600-line wall | A design starts with requirements and never gives a mental model | Breadth and depth are mixed |
| Uniform visual weight | Every section is a table or a paragraph | No hierarchy |
| Passive reading | The reader scrolls, recognizes terms, retains little | No recall loop |
| Buried insight | The best trade-off is in section 6.3 | No "three hard problems" frame |
| No entry ramp | The reader must know the domain before reading | No prerequisites or glossary |
| No finish line | The page ends with a summary card, not a test | No drill |

A principal engineer does not need fewer details. They need a way to **load the model first**, then attach details to it. Cognitive science calls this a schema; interviewers call it "having a point of view."

---

## The Three-Speed Contract

### Speed 1 — The 60-second version

The reader should be able to explain the design in one breath after one screen. This block contains:

1. **The tension** — one sentence that states what is hard.
2. **Problem → solution → hardest part** — three short paragraphs.
3. **The five numbers** — the anchors every later detail hangs on.
4. **The big picture** — a five-to-seven-node diagram.
5. **Follow one request** — a concrete trace with timestamps.
6. **The three hard problems** — the real interview content.

If the reader stops here, they should still have a correct, useful mental model.

### Speed 2 — The 10-minute version

The reader should be able to draw the write path and the read path. This block contains:

1. Requirements, split into the **user-facing SLA** and the **analytics SLA**.
2. The arithmetic, with the full derivation available but collapsed.
3. The storage choice, with the rejected alternative and the reason.
4. The architecture, with the write path and read path separated.
5. The API contracts, with the error cases.
6. A checkpoint after each level.

### Speed 3 — The 45-minute version

The reader should be able to survive follow-ups. This block contains:

1. One deep dive per hard problem.
2. The failure modes, including **what the user sees**.
3. The 10× scale analysis: what breaks first, second, third.
4. Common mistakes and the fix.
5. A decision log with reversal conditions.
6. A 45-minute whiteboard drill and rubric.
7. Five interview questions with hidden model answers.
8. Ten to fifteen flashcards.
9. A one-screen cheat card.

---

## The Page Architecture

Every flagship page uses the same twelve blocks. The budgets are deliberate: they force the writer to decide what matters.

| # | Block | Purpose | Budget |
|---:|---|---|---|
| 1 | **Hook** | State the tension in one line | 1–2 lines |
| 2 | **30-second version** | Problem, solution, hardest part, one sentence | 5 short paragraphs |
| 3 | **Five numbers** | The anchors for all later math | 5 rows |
| 4 | **Big picture** | A simple diagram a reader can redraw | 5–7 nodes |
| 5 | **Follow one request** | Make the architecture concrete | 6–8 timestamped rows |
| 6 | **Three hard problems** | Name the interview's real content | 3 rows |
| 7 | **Level 1 — Math and choices** | Requirements, estimation, storage decision | 1–2 screens |
| 8 | **Level 2 — Design** | Write path, read path, APIs | 2–3 screens |
| 9 | **Level 3 — Deep dives** | One per hard problem, plus operations | 3–5 screens |
| 10 | **Failure modes + 10×** | What breaks and what the user sees | 1–2 screens |
| 11 | **Interview simulator** | Five questions, hidden answers, drill, rubric | 1–2 screens |
| 12 | **Flashcards + cheat card** | Retention and last-minute review | 10–15 cards + 1 table |

Not every document needs all twelve. A trade-off analysis, an ADR, or a book summary adapts the blocks. The rule is: **the first screen must stand alone, and the last screen must test something.**

---

## The Interaction Toolkit

Markdown on GitHub is more interactive than it looks. These are the patterns that work without a build step.

| Pattern | Markdown mechanism | When to use |
|---|---|---|
| **Progressive disclosure** | `<details><summary>` | Optional derivations, full API payloads, model answers |
| **Predict then reveal** | A question followed by `<details>` | Before a surprising number or a failure mode |
| **Checkpoint** | 2–3 questions after a level | Every major section |
| **Flashcards** | One `<details>` per card | End of page; 10–15 concepts |
| **Whiteboard drill** | Timed table + rubric | Interview-oriented pages |
| **Spot the mistake** | A wrong design + hidden explanation | Deep-dive sections |
| **Decision log** | Table with "reverse if" column | Any page with a major choice |
| **10× scale** | Table of bottleneck → symptom → fix | Every HLD |
| **Cheat card** | One table or ASCII box | Last screen before related links |
| **Visual callouts** | GitHub alerts (`> [!NOTE]`) | Key decisions, traps, interview lenses |

> [!TIP]
> Use `<details>` for **answers and optional depth**, never for the core narrative. A reader should not have to click to understand the design.

---

## The Visual Grammar

Consistency is what makes a long page feel short. Every element has one job.

| Element | Meaning | Limit |
|---|---|---|
| `> [!IMPORTANT]` | The one decision to remember | 1–2 per page |
| `> [!TIP]` | Intuition, analogy, mnemonic | 1 per major section |
| `> [!WARNING]` | Failure mode or trap | 1 per major section |
| `> [!NOTE]` | Interview lens or correctness nuance | 1 per major section |
| `> [!CAUTION]` | Security or correctness anti-pattern | Only when it prevents a real bug |
| **Bold** | Key term on first use | Not for whole sentences |
| Table | Comparison, numbers, decisions | Prefer over prose |
| Mermaid | Flow, sequence, state | Max 7 nodes in the first diagram |
| `<details>` | Answer, derivation, full contract | Not core narrative |
| Code block | Runnable command, schema, payload | Keep under 30 lines |

### Diagram rules

1. **The first diagram is a map, not a blueprint.** Five to seven nodes, left to right.
2. **Label edges with verbs.** "publishes", "reads", "returns" — not just arrows.
3. **Put the number on the edge** when latency or volume matters.
4. **Two visual channels max.** Solid for write, dashed for read, or color for sync/async. Not five colors.
5. **The detailed diagram comes later.** The first diagram should fit on a phone.

### Table rules

- Every comparison table ends with a **verdict** or a **recommendation**.
- Every number has a unit and a source or a calculation.
- Every trade-off table has a **"reverse if"** condition.
- Do not use a table for narrative. Use it for comparison.

---

## The Rollout

### Phase A — Pilot (complete)

[URL Shortener](HLD/designs/url-shortener.md), [News Feed](HLD/designs/news-feed.md), [Chat / Messaging](HLD/designs/chat-system.md), [Ride Matching](HLD/designs/ride-matching.md), [Rate Limiter](HLD/designs/rate-limiter.md), [Video Streaming](HLD/designs/video-streaming.md), [Notification Platform](HLD/designs/notification-platform.md), and [Ad Click Aggregator](HLD/designs/ad-click-aggregator.md) are the reference implementations. Each demonstrates all twelve blocks, four checkpoints, five interview questions, twelve flashcards, a whiteboard drill, and a cheat card.

Four of the eight — ride matching, rate limiter, video streaming, and notification platform — also carry the full interaction set: predict, choose, decision fork, debug the design, interviewer interrupt, spot the mistake, teach-back, and one-minute recall. The other four predate the toolkit and are queued for a retrofit pass. The patterns and their per-page budget are specified in [AGENTS.md section 6](AGENTS.md#6-interaction-patterns).

### Phase B — Flagship HLDs (next)

Convert the next three flagship HLDs:

1. LLM serving
2. RAG system
3. Booking system

Each conversion is a **restructure**, not a rewrite of the facts. The deep content stays; the entry ramp and recall loop are added.

### Phase C — Section hubs as learning paths

Each section README gets:

- A **"start here"** table by time available.
- A **"you are here"** map of the section.
- A **"read this next"** path.
- A **"test yourself"** link to the drills.

### Phase D — Technology deep dives

Start with Kafka, ClickHouse, and Redis. The pattern:

- 60-second mental model.
- One diagram of the read/write path.
- Three production trade-offs.
- A tuning cheat card.
- Five interview questions.

### Phase E — LLD, DSA, Leadership

- **LLD:** problem → class diagram → pattern → SOLID check → extension exercise.
- **DSA:** pattern → recognition cue → worked example → complexity → two drills.
- **Leadership:** story → scope → trade-off → quantified result → follow-up probes.

### Phase F — Optional static site

Only after the Markdown pages work. The site should be a thin renderer over the same content, not a second source of truth. A static generator such as Astro/Starlight or a zero-dependency renderer can add search, progress tracking, and spaced repetition.

> [!WARNING]
> Do not build the site first. A beautiful site over cognitively loaded content is still cognitively loaded. Fix the page architecture in Markdown, then render it.

---

## Metrics

### Structural metrics (can be checked)

- 100% of flagship pages have the twelve blocks.
- Every page has at least **4 checkpoints** and **10 flashcards**.
- The first diagram has **≤ 7 nodes**.
- Every page has a **failure-mode table** and a **10× scale** table.
- Every page is linked from its section README.
- `node scripts/repo-health.mjs --strict` passes.

### Reader metrics (can be tested)

| Metric | Target | How to test |
|---|---|---|
| 60-second recall | Explain the design in one breath | Read only the first screen; record yourself |
| 10-minute draw | Reproduce the write/read paths | Blank page, 10 minutes |
| 45-minute defense | Score ≥ 3 on the whiteboard rubric | Mock interview |
| 7-day retention | ≥ 80% on the 12 flashcards | Spaced repetition |
| Time to first correct answer | < 60 seconds | Stopwatch test with a peer |

### Maintenance metrics

- Broken links: **0**
- Orphan documents: **0**
- Placeholder text: **0**
- Pages without a section index link: **0**

---

## Governance

| File | Responsibility |
|---|---|
| [AGENTS.md](AGENTS.md) | Canonical page structure, voice, visual grammar, conversion recipe |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Quality bar, factual standards, templates, linking rules |
| [CLAUDE.md](CLAUDE.md) | Role context, repository map, interview modes |
| [scripts/repo-health.mjs](scripts/repo-health.mjs) | Link, index, prefix, placeholder, and orphan checks |
| [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md) | Roadmap and status |

If the files conflict:

1. **CONTRIBUTING.md** wins on factual accuracy, sourcing, and quality.
2. **AGENTS.md** wins on page structure, visual grammar, and voice.
3. **CLAUDE.md** wins on role and domain scope.

---

## What We Will Not Do

| Anti-pattern | Why |
|---|---|
| Delete depth to make a page shorter | The depth is the product; the layer is the interface |
| Replace the design with a summary | A summary without the design is interview trivia |
| Add emoji or marketing adjectives | They add noise and reduce credibility |
| Use a 20-node diagram as the first diagram | It reproduces the cognitive load it was meant to remove |
| Hide the core narrative in `<details>` | Progressive disclosure is for answers and optional depth |
| Add quizzes that test trivia | Test decisions, trade-offs, and failure modes |
| Duplicate the whole document in a "quick version" | The quick version must be a model, not a copy |
| Build a site before the content works | The rendering is not the learning |

---

## The One-Page Summary

```text
┌──────────────────────────────────────────────────────────────┐
│  THE LEARNING SYSTEM                                         │
│                                                              │
│  60 sec   →  tension + 30-second version + five numbers      │
│           →  big picture + follow one request                │
│           →  three hard problems                             │
│                                                              │
│  10 min   →  requirements + math + storage choice            │
│           →  write path + read path + APIs                   │
│           →  checkpoints                                     │
│                                                              │
│  45 min   →  deep dives + failure modes + 10× scale          │
│           →  whiteboard drill + interview simulator          │
│           →  flashcards + cheat card                         │
│                                                              │
│  RULE: The first screen stands alone.                        │
│        The last screen tests something.                      │
│        The depth never leaves.                               │
└──────────────────────────────────────────────────────────────┘
```

---

**Related:** [AGENTS.md](AGENTS.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [Ad Click Aggregator pilot](HLD/designs/ad-click-aggregator.md) · [Repository health](scripts/repo-health.mjs)

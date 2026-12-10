# Book Summaries — Cognitive Load Audit and Learning Redesign

> **One-line tension.** The folder holds 24 books and 13.2 hours of reading, but no page tells you what to remember in 60 seconds or tests whether you can use it in 45 minutes.

**Status:** Audit complete. Phase 0 complete. Phase 1 in progress: DDIA converted and passing the checker at 100%; three pilots remain.<br>
**Scope:** `Books/summaries/` — 24 summaries, 19,066 lines, 158,051 words.<br>
**Companion:** [AGENTS.md](../../AGENTS.md) · [LEARNING_SYSTEM.md](../../LEARNING_SYSTEM.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md) · [IMPROVEMENT_PLAN.md](../../IMPROVEMENT_PLAN.md)

---

## 1. The 30-Second Version

**Problem.** The folder is a library, not a learning path. A reader lands on a 2,000-line summary, sees a wall of chapter headings and tables, and has no way to tell what matters in the first minute or what to practice afterward.

**Diagnosis.** The summaries answer "what is in this book?" They do not answer "what can I do now that I could not do before?" The order is the book's order, the visual weight is uniform, and there is no retrieval loop.

**Fix.** Keep every fact and every chapter. Add a three-speed layer: a 60-second model, a 10-minute tour, and a 45-minute defense. Draw one diagram per book. Turn each major idea into a use case, a misuse case, and a question with a hidden answer. Tier the investment so short refreshers stay short.

**Outcome.** Every Tier A summary fits on one screen at 60 seconds, can be taught in 10 minutes, and can be defended under follow-ups at 45 minutes. The full chapter detail remains as a reference tour, not as the entry path.

> [!IMPORTANT]
> This is a restructure, not a rewrite. Preserve every number, quote, trade-off, and failure mode. Change the order, the visual hierarchy, and the recall loop.

### The Six Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Summaries | 24 | Each needs a consistent entry point and book card. |
| Words | 158,051 | At 200 words per minute, the folder is 13.2 hours of reading. |
| Longest summary | 19,825 words / 99 min | DDIA is a reference book disguised as a summary. It needs the strongest entry ramp. |
| Shortest summary | 3,032 words / 15 min | The Staff Engineer (Larson) shows a summary can be short and still useful. |
| Interactive elements | 0 | No `<details>`, callouts, Mermaid, checkpoints, flashcards, progress trackers, or table of contents. |
| Summaries without a TL;DR | 8 of 24 | Nearly a third start without a conclusion or a map. |

---

## 2. Audit Method and Baseline

| Check | What was measured |
|---|---|
| Structure | H2/H3 count, line count, word count, reading time, table and code-block volume |
| Learning layer | 60-second version, five numbers, diagram, checkpoints, flashcards, drills, cheat card |
| Interaction | `<details>`, GitHub alerts, Mermaid, task lists, anchored depth selector |
| Navigation | Table of contents, section README links, cross-book links, read/skip verdicts |
| Content quality | Duplicated framing, unattributed quotes, stale tool/model references, missing verification dates |
| Consistency | Header format, metadata fields, section naming, closing section |

**Baseline:** 24 summaries, 158,051 words, 19,066 lines, 13.2 hours at 200 words per minute. Zero learning checkpoints, flashcards, diagrams, callouts, or progressive-disclosure blocks. The only two "checkpoint" matches in the folder are WAL checkpoints in DDIA.

---

## 3. Findings

### P0 — The learning layer is absent

| # | Finding | Evidence | Impact |
|---:|---|---|---|
| 1 | No 60-second entry ramp | 0 pages have a "Choose Your Depth" block; 8 of 24 have no TL;DR; the first content section is usually "Why This Book Matters" or Chapter 1 | The reader must read for minutes before learning what the book argues. |
| 2 | No visual model | 0 Mermaid diagrams; ~2,267 table lines; DDIA has 34 H2 and 69 H3 sections | The book's argument is never compressed into a picture the reader can redraw. |
| 3 | No retrieval loop | 0 checkpoints, 0 flashcards, 0 quizzes, 0 `<details>` answers | The reader recognizes terms but cannot recall or apply them under pressure. |
| 4 | Uniform depth | Reading time ranges from 15 to 99 minutes (6.5× word spread); all 24 sit in one flat table | A 15-minute refresher and a 99-minute reference demand the same attention. |

### P1 — The summaries optimize for coverage, not transfer

| # | Finding | Evidence | Impact |
|---:|---|---|---|
| 5 | Chapter order is the only order | Ousterhout has 24 chapter-level H2s; Manager's Path has nine chapter H2s; Xu Vol. 1 has 110 H3s | The reader follows the book's table of contents instead of their decision problem. |
| 6 | Frameworks lack use/misuse cases | 23 of 24 pages have a "Why This Book Matters" section; few have "use when" and "do not use when" for each framework | The reader can define a deep module but cannot spot a shallow one in review. |
| 7 | No application drills | Pages end with "Related Reading," "Key Quotes," or "Actionable Takeaways" | Reading is passive; nothing transfers to a design review, incident, or interview. |
| 8 | Duplicated framing | 23 pages repeat a generic interview-value section before the book's actual model | Each page spends 20–40 lines on material the reader has already seen 22 times. |
| 9 | Code and tables dominate | Agentic Design Patterns: 23 code blocks in 2,039 lines; AWS in Action: 44; DDIA: 49 | Code is reference material, not a learning sequence. It needs a "what to notice" frame. |

### P2 — Navigation and freshness

| # | Finding | Evidence | Impact |
|---:|---|---|---|
| 10 | No book card or reading time | Metadata formats vary; no page states "best for / skip if / time" | The reader cannot route by goal or available time. |
| 11 | No cross-book reconciliation | Cialdini, Voss, and HBR overlap; DDIA, Xu, and Fundamentals overlap; nothing says which to read first or where they disagree | The reader gets duplicate advice without a decision rule. |
| 12 | Unattributed epigraphs | Opening quotes are unattributed; the DDIA epigraph is Wittgenstein, and the Cialdini epigraph is from *Pre-Suasion*, a different book | Weakens trust and blurs what the book actually says. |
| 13 | No freshness dates | Agentic examples pin model IDs; AWS examples pin service behavior; no "verified on" date | AI and cloud content ages silently. |
| 14 | The section README is a catalog | 24 rows, one reading order, no paths by role or time; the gap list is separate from priorities | The folder is discoverable but not navigable. |

**Pilot finding (DDIA).** The DDIA file contained roughly 900 lines of *Observability Engineering* material after Chapter 12, plus a duplicate "Section G" letter. The pilot removed the out-of-scope appendix, linked the canonical Observability summary, and kept an 8-row operational bridge. The page dropped from 99 to 53 minutes without losing DDIA content.

### Root cause

The summaries were written as book coverage. The repository's HLD pages received the three-speed learning layer; the books folder did not. Adding more summaries will make the problem worse until the page architecture changes.

---

## 4. What the Reader Experiences Today

**DDIA (before the pilot).** The reader saw metadata, an epigraph, a generic interview section, and three ideas. Then 99 minutes of sections: 34 H2s, 69 H3s, 295 table lines, 49 code blocks. There is no map of the three pillars, no trace of one write through the stack, and no question to answer. The reader can find B-tree versus LSM-tree by searching, but cannot draw the book's model from memory.

**Cialdini.** Fourteen H2s and only two H3s. Seven principles arrive in sequence, each with the same shape: core insight, mechanics, applications, defense. The reader can recite reciprocity and scarcity, but has no drill that asks, "A vendor offers free migration help before renewal — which lever is in play, and what do you do?" Recognition is mistaken for skill.

**Agentic Design Patterns.** 2,039 lines, 21 patterns, 23 code blocks, no TL;DR. The patterns are individually clear and collectively unordered. The reader cannot answer the first production question: "I have a support agent that needs refunds, memory, and a safety gate — which patterns compose, and in what order?"

---

## 5. Design Principles

1. **Transfer over coverage.** The page succeeds when the reader can make a decision, not when it lists every chapter.
2. **The book's model before its chapters.** Draw the argument first; attach chapter detail to it.
3. **One diagram per book.** Five to seven nodes, labeled edges, semantic colors. If the book has no system, draw its decision flow.
4. **Every framework gets a use case and a misuse case.** "Use when" and "do not use when" are more valuable than a definition.
5. **Retrieval before summary.** End sections with a question, not a recap.
6. **Tier the investment.** Not every book needs a 45-minute drill; a 15-minute refresher should stay 15 minutes.
7. **Preserve the depth.** Chapter detail moves into a reference tour; it does not disappear.
8. **Markdown-native first.** GitHub renders `<details>`, Mermaid, task lists, and alerts. A site is a later rendering decision, not the first fix.

---

## 6. The Target Experience

### 6.1 Three speeds for books

| Speed | Reader question | The page must provide |
|---|---|---|
| **60 seconds** | "What does this book argue, and why should I care?" | Thesis, three moves, five anchors, one diagram, use/skip verdict |
| **10 minutes** | "How does the argument work?" | Three to five clusters, the toolkit, one worked example |
| **45 minutes** | "Can I apply and defend it?" | Scenarios, checkpoints, interview simulator, misapplication table, flashcards |

The contract is the same as the HLD pages, adapted: a design page proves you can draw a system; a book page proves you can use a framework and defend it.

### 6.2 The 15-block skeleton

| # | Block | Purpose | Budget |
|---:|---|---|---|
| 1 | Hook + book card | Thesis and routing in one screen | 2 lines + 6 fields |
| 2 | Progress tracker | Make completion visible | 6 checkboxes |
| 3 | Choose Your Depth | Route by time | 3 rows |
| 4 | 60-second version | Problem, claim, three moves, counterargument, one sentence | ≤ 250 words |
| 5 | Five numbers | The anchors every later detail hangs on | 5 rows |
| 6 | Operating model | One diagram the reader can redraw | 5–7 nodes |
| 7 | 10-minute tour | Three to five clusters, not every chapter | 3–5 sections |
| 8 | Toolkit | Frameworks with use/misuse and failure mode | 3–7 rows |
| 9 | Apply it | Three scenarios with hidden model answers | 3 `<details>` |
| 10 | Defense | Checkpoints and interview simulator | 3–5 questions |
| 11 | Failure modes | What happens when the advice is misapplied | 3–5 rows |
| 12 | Flashcards | Retrieval practice | 10–15 cards |
| 13 | Cheat card | Last-minute compression | 1 screen |
| 14 | Read/skip + related | A verdict, not a summary | 1 table |
| 15 | Confidence check | Self-assessment | 5 checkboxes |

### 6.3 The template

````markdown
# <Book Title>

> **One-line thesis.** <The book's central argument in one sentence.>

**Book card:** <Author> · <Year> · <Genre> · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** <interview loop or role> · **Skip if:** <condition>
**Prerequisites:** <2–3 links>

### Your Progress

- [ ] 60-second version
- [ ] The book's model
- [ ] The toolkit
- [ ] Application drills
- [ ] Interview simulator
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the thesis and the three moves |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Apply the toolkit to one scenario |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend the framework under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

### The Central Claim

### The Mechanism in Three Moves

### The Strongest Counterargument

### One Sentence

> [!IMPORTANT]
> <The one idea to retain.>

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|

## The Book's Operating Model

```mermaid
flowchart LR
    A[Problem] --> B[First move]
    B --> C[Second move]
    C --> D[Third move]
    D --> E[Decision]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B,C write
    class D storage
    class E read
```

<One sentence on what to notice.>

## The 10-Minute Tour

### Cluster 1 — <Name>

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|

### Cluster 2 — <Name>

### Cluster 3 — <Name>

<details>
<summary>Reference tour — chapter-by-chapter detail</summary>

Keep the original chapter detail here. Do not delete it.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|

## Apply It

### Scenario 1 — <Situation>

> **Predict:** <Question.>

<details>
<summary>Reveal the model answer</summary>

</details>

## The 45-Minute Defense

### Checkpoint 1 — <Topic>

<details>
<summary>Question</summary>

Answer.

</details>

### Interview Simulator

#### Question 1 — <Question>

<details>
<summary>Model answer</summary>

</details>

**What earns the point:** <One line.>

### Decision Fork

> **Choose:** <Two defensible paths.>

<details>
<summary>Reveal the recommendation</summary>

</details>

### Spot the Mistake

> **Scenario:** <A plausible misapplication.>

<details>
<summary>Reveal the errors</summary>

</details>

## Failure Modes of Applying the Book

| Misapplication | What happens | Fix |
|---|---|---|

## Flashcards

<details>
<summary>1. <Question></summary>

<Answer.>

</details>

## One-Screen Cheat Card

```text
<The book in one box: thesis, three moves, five anchors, one warning.>
```

## Read or Skip?

| Read if | Skip if |
|---|---|

## Related

| Book | Connection |
|---|---|

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the thesis
- [ ] 3 — I can draw the model
- [ ] 4 — I can apply the toolkit
- [ ] 5 — I can defend it under follow-ups
````

### 6.4 What happens to chapter-by-chapter detail

The original chapter sections move into one of two places:

1. **The 10-minute tour** clusters related chapters into three to five ideas. For example, Ousterhout's 24 H2s become four clusters: complexity, module design, comments and names, and process.
2. **The reference tour** keeps the full chapter detail in a single `<details>` block at the end of the tour, or in an appendix. Search still finds it; the first-time reader is not forced through it.

No fact is deleted. The change is the order and the visual weight.

### 6.5 The book card

| Field | Example |
|---|---|
| Title | *Influence* |
| Author / year | Robert Cialdini / 1984, revised 2021 |
| Genre | Persuasion |
| Thesis | Seven principles explain compliance; the same principles are the defense against manipulation. |
| Best for | Behavioral rounds, stakeholder influence, design-review buy-in |
| Skip if | You need negotiation tactics; read Voss first. |
| Time | 60 seconds / 10 minutes / 45 minutes |
| Tier | A |

### 6.6 Five numbers for a book

Rules:

- Use numbers from the book's structure, evidence, or claims. Do not invent data to fill the table.
- If a book has no quantitative spine, use five structural anchors and label them as counts.
- Each row needs a "why it matters," not just a value.

| Book | Anchors | Why they anchor the model |
|---|---|---|
| DDIA | 3 pillars · 12 chapters · 4 storage families · 3 replication modes · 2 processing models | The reader can place any detail under a pillar, a chapter, or a processing model. |
| Influence | 7 principles · 6 original · 1 added in 2021 · 2 modes (offense/defense) · 3 decades of research | The model is memorable because the count is exact and the additions are visible. |
| Agentic Design Patterns | 21 patterns · 4 core · 17 supporting · 5 proposed families · 1 reference implementation per pattern | The taxonomy turns a list into a decision tree. |

### 6.7 Diagram patterns by genre

| Genre | First diagram | What to notice |
|---|---|---|
| Technical reference | Write path or decision flow | Where state lives and what breaks first |
| Architecture | Problem → principle → trade-off → decision | The rejected alternative |
| Leadership / career | Ladder or scope × ambiguity matrix | Which move fits the reader's level |
| Persuasion / negotiation | Situation → lever → risk → defense | The ethical boundary |
| Decision science | Trigger → bias → error → countermeasure | The debiasing step |
| AI / agentic | Task → pattern family → tool/memory → guardrail | The composition order |

Every diagram uses the semantic color classes in [AGENTS.md](../../AGENTS.md), five to seven nodes, and labeled edges. The first diagram must fit on a phone.

---

## 7. The Interaction Toolkit

### 7.1 ByteByteGo mechanics mapped to Markdown

| ByteByteGo mechanic | Why it works | Markdown now | Site later |
|---|---|---|---|
| Visual explanation | Builds a schema before details | Mermaid + one diagram per book | Animated step-through |
| Bite-sized chapters | Lowers activation energy | 60 sec / 10 min / 45 min routing | Chapter progress |
| Quizzes | Retrieval practice | `<details>` checkpoints and "choose" | Scored quiz bank |
| Hands-on walkthroughs | Transfer to a task | Scenario + hidden model answer | Runnable sandbox |
| Cheat sheets | Compression for review | One-screen ASCII/table card | Export to PDF |
| Mock interviews | Transfer under pressure | 45-minute drill + rubric | Timed mock mode |
| Progress | Completion pressure | GitHub task lists | Persisted dashboard |
| Search | Access at the moment of need | GitHub search | Full-text search |

### 7.2 Book-specific patterns

| Pattern | Mechanism | Example | Budget |
|---|---|---|---|
| Predict the principle | Scenario, then reveal | "A vendor offers free migration help before renewal. Which lever is in play?" | 1 per Tier A page |
| Which lever? | Four-option choice | "A team helped design the standard but still resists. Which lever is missing?" | 1 per Tier A page |
| Spot the misapplication | Broken advice, hidden diagnosis | "A manager invents a deadline to force a decision. Which principle, and what breaks?" | 1 per Tier A page |
| Debug the advice | Plausible but incomplete playbook | "A staff engineer builds consensus but never asks for a commitment. What is missing?" | 1 per Tier A page |
| Decision fork | Two defensible paths, recommendation, reversal condition | "Strict global login limit or local buckets?" | 1 per Tier A page |
| Interviewer interrupt | One hard follow-up in the interviewer's voice | "What if the book's advice conflicts with your org's incentives?" | 1–2 per Tier A page |
| Teach-back | "Explain X without notes" | "Explain deep modules without using the word 'interface'." | 1 per page |
| One-minute recall | Six numbers, hidden | "What are the seven principles, and which one was added in 2021?" | 1 per page |
| Story builder | Map the framework to a real SSTAR story | "Which influence lever did you use in your last migration?" | 1 per leadership page |
| Seven-day experiment | Apply one idea and record the result | "Run one pre-mortem this week; log what changed." | 1 per Tier B/C page |

### 7.3 Interaction budget by tier

| Tier | Checkpoints | Interview questions | Flashcards | Interaction patterns | Diagrams |
|---|---:|---:|---:|---:|---:|
| A | 4 | 5 | 10–15 | Full set (8) | 1–2 |
| B | 2 | 3 | 10 | 4 | 1 |
| C | 1 | 1 | 5 | 2 | Optional |

---

## 8. Tiering and Effort

Tiers reflect investment, not importance. A Tier C book can still be essential reading; it gets a shorter page.

| Summary | Tier | Min | H2 | Table lines | Code blocks | TL;DR | Primary cognitive-load issue |
|---|---|---:|---:|---:|---:|---|---|
| [DDIA](designing-data-intensive-applications-kleppmann.md) | A | 99 | 34 | 295 | 49 | Yes | 34 H2 / 69 H3; no map; chapter wall |
| [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) | A | 48 | 17 | 173 | 26 | No | 110 H3; chapter-by-chapter; no 60-second ramp |
| [Alex Xu Vol. 2](alex-xu-system-design-vol2.md) | A | 46 | 16 | 106 | 31 | No | 13 designs with no cross-design model |
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | A | 43 | 12 | 289 | 19 | Yes | Style catalog; no decision drill |
| [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) | A | 32 | 24 | 54 | 13 | No | 24 chapter H2s; principles listed, not practiced |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | A | 26 | 9 | 71 | 7 | Yes | Three maps not drawn; no scenario practice |
| [The Manager's Path](the-managers-path-fournier.md) | A | 32 | 15 | 78 | 1 | Yes | Nine-level ladder not drawn; no what-would-you-do |
| [Influence (Cialdini)](influence-cialdini.md) | A | 23 | 14 | 64 | 4 | Yes | Seven principles in a row; no which-lever quiz |
| [Agentic Design Patterns](agentic-design-patterns.md) | A | 43 | 8 | 38 | 23 | No | 21 patterns, no taxonomy; code-heavy |
| [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | B | 34 | 14 | 148 | 3 | Yes | 65 patterns; catalog without routing drill |
| [AWS in Action](aws-in-action-wittig-2nd-edition.md) | B | 38 | 9 | 110 | 44 | No | Service tour; no failure or decision labs |
| [The Effective Engineer](the-effective-engineer-lau.md) | B | 33 | 11 | 102 | 6 | Yes | Leverage equation not applied to the reader |
| [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) | B | 32 | 11 | 85 | 1 | No | Security themes; no threat-model drill |
| [The Pragmatic Programmer](the-pragmatic-programmer-thomas-hunt.md) | B | 27 | 7 | 80 | 0 | No | 100 tips; no prioritization or practice |
| [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | B | 19 | 19 | 42 | 10 | Yes | Wide-events model not drawn; no incident drill |
| [The Software Architect Elevator](software-architect-elevator-hohpe.md) | B | 25 | 16 | 73 | 1 | Yes | Elevator metaphor not visualized; no stakeholder exercise |
| [Never Split the Difference](never-split-the-difference-voss.md) | B | 27 | 18 | 72 | 11 | Yes | Tactics catalog; no negotiation role-play |
| [Implementing Domain-Driven Design](implementing-domain-driven-design-vernon.md) | B | 23 | 12 | 78 | 18 | Yes | Aggregate rules; no boundary decision drill |
| [Thinking, Fast and Slow](thinking-fast-and-slow-kahneman.md) | B | 24 | 14 | 53 | 6 | Yes | Bias catalog; no debiasing checklist |
| [The Art of Scalability](art-of-scalability-abbott-fisher.md) | C | 26 | 10 | 100 | 6 | Yes | AKF cube not drawn; 20-rule checklist not tested |
| [Influence and Persuasion (HBR)](influence-and-persuasion-hbr.md) | C | 32 | 11 | 63 | 18 | Yes | Overlaps Cialdini; no routing between them |
| [Pitch Anything](pitch-anything-klaff.md) | C | 29 | 14 | 48 | 18 | Yes | Frame-control catalog; no pitch drill |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | C | 15 | 8 | 33 | 1 | Yes | Archetypes listed; no self-assessment |
| [The McKinsey Way](the-mckinsey-way-rasiel.md) | C | 16 | 9 | 12 | 4 | No | MECE and issue trees not practiced |

**Pilot status:** DDIA is converted to the 15-block format. The checker reports 100%, 39 `<details>` blocks, 4 checkpoints, 15 flashcards, and one Mermaid diagram. Reading time dropped from 99 to 53 minutes after removing the duplicated observability appendix.

**Effort:** 9 Tier A pages at 1–2 days each, 10 Tier B pages at 3–6 hours each, and 5 Tier C pages at 1–2 hours each. Total: roughly 14–27 writer-days, or 3–5 weeks for one focused writer including review.

---

## 9. Rollout

| Phase | Duration | Work | Exit criteria |
|---|---|---|---|
| **0 — Foundation** | 0.5 day | Approve template and tiers; add `scripts/books-health.mjs`; link this plan from the section README | Checker reports a baseline; plan is discoverable |
| **1 — Pilot** | 1 week | ✅ DDIA converted; convert Influence, The Staff Engineer's Path, and A Philosophy of Software Design | Four pages pass the pilot checklist; two readers complete the 60-second recall test |
| **2 — Tier A** | 2 weeks | Convert the remaining five Tier A pages | 9 of 9 Tier A pages pass the structural check |
| **3 — Tier B** | 2–3 weeks | Convert the ten Tier B pages | 19 of 19 A+B pages pass |
| **4 — Tier C and hub** | 1 week | Convert the five Tier C pages; rebuild the section README as a learning hub | 24 of 24 pages have a book card and a 60-second version; README has three paths |
| **5 — Renderer** | Later | Evaluate a static site only after eight Tier A pages pass | Site renders the same Markdown; no content fork |

**Why these four pilots:** DDIA is the hardest technical reference, Cialdini is the clearest principle catalog, Reilly is the strongest career playbook, and Ousterhout is the sharpest design-craft book. If the format works for these four, it will work for the rest.

### Pilot acceptance checklist

- [ ] The 60-second version is ≤ 250 words and fits on one screen.
- [ ] Five anchors each have a "why it matters."
- [ ] One Mermaid diagram with ≤ 7 nodes and semantic color classes.
- [ ] Three to five tour clusters; original chapter detail preserved in a reference tour.
- [ ] Four checkpoints with hidden answers.
- [ ] Five interview questions with model answers and "what earns the point."
- [ ] Ten flashcards, each answerable without scrolling.
- [ ] One cheat card that fits on one screen.
- [ ] At least one predict, one choose, one decision fork, one spot-the-mistake, one interviewer interrupt, one teach-back, and one one-minute recall.
- [ ] Three application scenarios with hidden model answers.
- [ ] A read/skip verdict and a related-books table.
- [ ] A progress tracker at the top and a confidence check at the bottom.
- [ ] `node scripts/repo-health.mjs --strict` passes and the section README links the page.

---

## 10. Tooling

### 10.1 `scripts/books-health.mjs`

A zero-dependency Node script, in the style of [repo-health.mjs](../../scripts/repo-health.mjs), that reports per-summary coverage against the tier contract. Implemented at [scripts/books-health.mjs](../../scripts/books-health.mjs).

| Check | Output |
|---|---|
| Word count and reading time | Words, minutes at 200 wpm |
| Required blocks by tier | Present/missing list |
| Interaction counts | `<details>`, Mermaid, checkpoints, flashcards, callouts, progress tracker, confidence check, cheat card |
| Structure | H2/H3 count, table lines, code blocks over 40 lines |
| Book card and verdict | Present/missing |
| Tier A score | Percentage of required blocks |

Modes: default table, `--json` for a machine-readable report, `--strict` to fail when a page misses its tier contract or a Tier A/B page has no diagram. Wire `--strict` into CI only after Phase 2.

**Current score:** 1 of 24 pages has a 60-second version, Mermaid, and 10 or more flashcards. Tier A: 1/9 complete (DDIA). The remaining pages are still at baseline; the checker is a progress measure, not a gate yet.

### 10.2 CI

After Phase 2, add a step to `.github/workflows/docs-health.yml`:

```yaml
- name: Book summary structure
  run: node scripts/books-health.mjs --strict
```

The check must not block the pilot phase, because every page starts at zero.

### 10.3 Renderer-ready contract

Keep the Markdown parseable by a future site:

- Stable H2 names (`## The 60-Second Version`, `## Flashcards`, `## One-Screen Cheat Card`).
- Quiz answers inside `<details>` with a one-line `<summary>`.
- No custom HTML that GitHub strips.
- One diagram per concept, with a text caption.
- Book metadata in the book card table, not only in prose.

---

## 11. The Website Track

The Markdown layer can deliver most of the ByteByteGo learning loop: visual models, progressive disclosure, quizzes, progress checkboxes, and cheat cards. A site adds persistence, scoring, search, and timed drills. It does not fix a page that has no model.

| Option | Build effort | What it adds | When |
|---|---|---|---|
| GitHub Markdown | 0 | Details, Mermaid, task lists, anchors | Now |
| Obsidian vault | 1 day | Graph view, local search, spaced-repetition plugin | Personal use |
| Astro Starlight | 2–4 weeks | Search, sidebar, MDX quiz/progress components | After 8 Tier A pages pass |
| Custom app | 6–8 weeks | Accounts, persisted progress, quiz bank, mock timer | Only if this becomes a product |

**Recommendation:** stay Markdown-native through Phase 4. Then evaluate Starlight with a thin renderer over the same files. Do not fork the content.

Site v1 features, in order: full-text search, per-page progress in `localStorage`, quiz scoring, spaced-repetition queue, timed 45-minute drill, cheat-card export. No accounts, no payments, no CMS.

> [!WARNING]
> Do not build the site first. A polished renderer over a 99-minute chapter wall is still a 99-minute chapter wall. The content contract comes first.

---

## 12. Metrics

| Metric | Current | Target | How to measure |
|---|---:|---:|---|
| Summaries with a 60-second version | 1 / 24 | 24 / 24 | `books-health.mjs` |
| Summaries with at least one diagram | 1 / 24 | 24 / 24 | Checker + manual review |
| Tier A pages with the full interaction set | 1 / 9 | 9 / 9 | Pilot checklist |
| Tier A+B pages with ≥ 10 flashcards | 1 / 19 | 19 / 19 | Checker |
| Tier A pages with ≥ 6 `<details>` blocks | 1 / 9 | 9 / 9 | Checker |
| 60-second recall | Untested | 100% of pilot readers | Peer test with a stopwatch |
| 7-day flashcard retention | Untested | ≥ 80% | Spaced-repetition review |
| Time to find the book's thesis | > 1 minute | < 60 seconds | Timed search test |
| Reading time for the 60-second layer | Not applicable | ≤ 1 minute | Word count |
| Health-check errors | 0 | 0 | `repo-health.mjs` |

The leading metrics are structural and cheap to check. The lagging metrics require two or three real readers; run them during the pilot, not after all 24 pages.

---

## 13. Risks and Anti-Patterns

| Risk | Why it happens | Mitigation |
|---|---|---|
| Template homogenization | Every book starts to sound like a system design page | Use genre-specific diagrams and drills; keep the author's voice; the book card carries the identity |
| Fact loss during restructure | Chapter detail gets collapsed or deleted | Preserve the reference tour; diff every number before and after |
| Trivia quizzes | Dates and names are easy to test and easy to forget | Test decisions, trade-offs, and misapplications |
| `<details>` abuse | Core narrative gets hidden | Answers and optional depth only; the 60-second model stays visible |
| Time sink | 24 pages is a large backlog | Cap Tier C at two hours; stop after the pilot if metrics are flat |
| Site-first trap | A renderer feels like progress | Defer until eight Tier A pages pass the structural check |
| Stale AI/cloud content | Model IDs and service behavior drift | Add a "verified on" date; quarantine version-specific claims |
| Unattributed quotes | Epigraphs were copied without sources | Attribute every opening quote; remove or replace misattributed ones |
| Overfitting to one reader | The author is not the audience | Two reader tests per pilot; record where they stop |

---

## 14. Decision Log

| Decision | Rationale | Reverse if |
|---|---|---|
| Markdown-native first | GitHub already renders details, Mermaid, and task lists; zero build risk | Site analytics show readers need persisted progress or scoring |
| Three tiers | Finite time; a 15-minute refresher should not become a 45-minute drill | Tier C pages get heavy use and merit a full conversion |
| Transfer over coverage | Interviews and reviews test application, not recall of a table of contents | Readers use the pages only as searchable reference |
| Keep chapter detail | The depth is the product | The 60-second layer is the only layer readers use |
| Four pilots | Test the format across technical, persuasion, career, and design genres | Pilot recall and retention are flat |
| No new summaries yet | The existing 24 need a usable entry point first | A missing book blocks a core interview loop |

---

## 15. Immediate Next Actions

1. ✅ Approve the tier list and the 15-block template; the DDIA pilot applied them.
2. ✅ Add [scripts/books-health.mjs](../../scripts/books-health.mjs) and capture the baseline scorecard.
3. ✅ Convert DDIA as the hardest pilot; the checker reports 100%.
4. Convert Influence, The Staff Engineer's Path, and A Philosophy of Software Design.
5. Run two reader tests: 60-second recall and a 10-minute teach-back.
6. Rebuild the section README as a learning hub with paths by goal, role, and time.
7. Audit the removed DDIA observability appendix; migrate any unique tooling or runbook details into the canonical [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) summary.

---

**Related:** [Book summaries README](README.md) · [Books README](../README.md) · [AGENTS.md](../../AGENTS.md) · [LEARNING_SYSTEM.md](../../LEARNING_SYSTEM.md) · [IMPROVEMENT_PLAN.md](../../IMPROVEMENT_PLAN.md)

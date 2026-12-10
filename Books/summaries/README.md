# Book Summaries

> Three speeds for every book: 60 seconds to decide, 10 minutes to use the framework, 45 minutes to defend it.

Every page follows the same learning contract: a book card, a 60-second version, five anchors, an operating model, a 10-minute tour, a toolkit, application drills, a defense section, failure modes, flashcards, and a one-screen cheat card. The depth stays in collapsed reference blocks, so the first screen is a decision and the last screen is a test.

**Status:** the conversion is in progress; `node scripts/books-health.mjs --strict` is the source of truth. Verify links with `node scripts/repo-health.mjs --strict`.

**Design rationale:** [LEARNING_REDESIGN.md](LEARNING_REDESIGN.md) documents the audit, the 15-block template, the tier model, and the rollout.

## Choose a Path

| Path | Books | Use it for |
|---|---|---|
| System design interview | [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) → [DDIA](designing-data-intensive-applications-kleppmann.md) → [Alex Xu Vol. 2](alex-xu-system-design-vol2.md) → [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | A one-day ramp before a loop, then depth for follow-ups |
| Staff and principal leadership | [Staff Engineer (Larson)](staff-engineer-larson.md) → [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) → [The Manager's Path](the-managers-path-fournier.md) → [Influence](influence-cialdini.md) → [Never Split the Difference](never-split-the-difference-voss.md) | Scope, influence, sponsorship, and behavioral stories |
| Architecture and design craft | [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) → [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) → [Implementing DDD](implementing-domain-driven-design-vernon.md) → [Software Architect Elevator](software-architect-elevator-hohpe.md) → [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | Trade-off language, boundaries, messaging, and design review |
| Reliability and security | [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) → [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) → [AWS in Action](aws-in-action-wittig-2nd-edition.md) | Threat models, blast radius, SLOs, and operating what you design |
| AI systems | [Agentic Design Patterns](agentic-design-patterns.md) → [DDIA](designing-data-intensive-applications-kleppmann.md) → [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) → [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | Pattern selection, data foundations, guardrails, and evals |
| Communication and decisions | [Influence](influence-cialdini.md) → [Influence and Persuasion (HBR)](influence-and-persuasion-hbr.md) → [Pitch Anything](pitch-anything-klaff.md) → [Never Split the Difference](never-split-the-difference-voss.md) → [Thinking, Fast and Slow](thinking-fast-and-slow-kahneman.md) → [The McKinsey Way](the-mckinsey-way-rasiel.md) | Adoption, framing, negotiation, and structured problem solving |

## All Summaries

### Tier A — Full Reference Pages

| Book | Time | Best for | One-line value |
|---|---|---|---|
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | 60 sec / 10 min / 45 min | HLD deep dives, storage and consistency choices | Name the trade-off and the partition behavior, not the product |
| [System Design Interview Vol. 1](alex-xu-system-design-vol1.md) | 60 sec / 10 min / 45 min | First system design loop | The 15-problem baseline and the scale-from-zero ladder |
| [System Design Interview Vol. 2](alex-xu-system-design-vol2.md) | 60 sec / 10 min / 45 min | Staff-level design loops | 13 harder designs and the follow-up patterns they share |
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | 60 sec / 10 min / 45 min | Architecture trade-offs and style selection | Neutral language for characteristics, styles, and fitness functions |
| [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) | 60 sec / 10 min / 45 min | Design review and mentoring | The sharpest vocabulary for complexity and deep modules |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | 60 sec / 10 min / 45 min | Staff and principal IC roles | Three maps, finite time, and capability that outlasts you |
| [The Manager's Path](the-managers-path-fournier.md) | 60 sec / 10 min / 45 min | New managers and IC-to-manager transitions | The management ladder from mentor to manager of managers |
| [Influence](influence-cialdini.md) | 60 sec / 10 min / 45 min | Influence without authority and behavioral rounds | Seven levers, three resistance diagnoses, one ethical test |
| [Agentic Design Patterns](agentic-design-patterns.md) | 60 sec / 10 min / 45 min | AI system design and production agents | A 21-pattern taxonomy with an escalation order |

### Tier B — Working Summaries

| Book | Time | Best for | One-line value |
|---|---|---|---|
| [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | 60 sec / 10 min / 30 min | Messaging and event-driven design | Routing, transformation, and endpoint decisions |
| [AWS in Action](aws-in-action-wittig-2nd-edition.md) | 60 sec / 10 min / 30 min | Cloud architecture rounds | Concrete AWS wiring and failure behavior |
| [The Effective Engineer](the-effective-engineer-lau.md) | 60 sec / 10 min / 30 min | Leverage and prioritization | Impact as a deliberate investment decision |
| [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) | 60 sec / 10 min / 30 min | Security and reliability design | Threat models, least privilege, and blast-radius reduction |
| [The Pragmatic Programmer](the-pragmatic-programmer-thomas-hunt.md) | 60 sec / 10 min / 30 min | Craft and code review | Timeless heuristics, prioritized by situation |
| [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | 60 sec / 10 min / 30 min | Operating production systems | Wide events, high cardinality, SLOs, and error budgets |
| [The Software Architect Elevator](software-architect-elevator-hohpe.md) | 60 sec / 10 min / 30 min | Architecture leadership | Translating between the engine room and the penthouse |
| [Never Split the Difference](never-split-the-difference-voss.md) | 60 sec / 10 min / 30 min | Scope, priority, and headcount negotiation | Tactical empathy and calibrated questions |
| [Implementing Domain-Driven Design](implementing-domain-driven-design-vernon.md) | 60 sec / 10 min / 30 min | Service boundaries and domain modeling | Aggregates, bounded contexts, and context maps |
| [Thinking, Fast and Slow](thinking-fast-and-slow-kahneman.md) | 60 sec / 10 min / 30 min | Estimates, post-mortems, and prioritization | A debiasing checklist for predictable errors |

### Tier C — Compact Refreshers

| Book | Time | Best for | One-line value |
|---|---|---|---|
| [The Art of Scalability](art-of-scalability-abbott-fisher.md) | 60 sec / 5 min | Any "how would you scale this" question | The AKF scale cube as a search order |
| [Influence and Persuasion (HBR)](influence-and-persuasion-hbr.md) | 60 sec / 5 min | Organizational persuasion | Conger's four-step process and credibility practices |
| [Pitch Anything](pitch-anything-klaff.md) | 60 sec / 5 min | Executive pitches and RFC framing | Frame control and the 20-minute hookpoint |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | 60 sec / 5 min | Staff-plus role scope | Four archetypes and the work beyond a single team |
| [The McKinsey Way](the-mckinsey-way-rasiel.md) | 60 sec / 5 min | Ambiguous, high-stakes problem solving | MECE, issue trees, and hypothesis-driven analysis |

## Reading Order

1. [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) — establishes the interview baseline and exposes gaps quickly.
2. [DDIA](designing-data-intensive-applications-kleppmann.md) — adds the depth that principal-level follow-ups require.
3. [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) — builds trade-off and style vocabulary.
4. [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) — sharpens design judgment and review language.
5. [Staff Engineer (Larson)](staff-engineer-larson.md) — maps the role and its archetypes.
6. [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) — turns the role map into a working playbook.
7. [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) — covers operating what you design.
8. [Influence](influence-cialdini.md) — closes the loop on getting decisions adopted.

## How to Use This Section

- Pick the book that matches your weakest interview dimension, not the one you most enjoy reading.
- Read the 60-second layer first. If it does not change your model, skip the book for now.
- At 10 minutes, do the application drill and write down the decision you would change.
- At 45 minutes, answer the interview questions aloud and use the cheat card for recall.
- After each book, write three sentences: what changed in your thinking, what you will do differently, and which design or story you will attach it to.
- Map each book to a loop: Xu and DDIA to system design; Ousterhout and Richards/Ford to design review; Larson and Reilly to behavioral; Cialdini, Voss, and Klaff to influence.
- Keep a one-page "ideas I actually use" list per book; if an idea never appears in a design or conversation, drop it.

## Maintenance

- Run `node scripts/books-health.mjs --strict` after editing a summary. It checks the tier contract and exits nonzero on a miss.
- Run `node scripts/repo-health.mjs --strict` after adding or moving a page. It checks links and index coverage.
- New summaries should start from the 15-block template in [LEARNING_REDESIGN.md](LEARNING_REDESIGN.md) and be linked from this README in the same change.

## Gap List

- No summary for Clean Architecture, Accelerate, An Elegant Puzzle, Database Internals, or the Google SRE book, all of which are standard principal reading.
- No summary of the Grokking Object-Oriented Design PDF that sits in the repository.
- Tier A pages are full references; Tier C pages are deliberately compact refreshers. Do not treat a Tier C page as a substitute for the book.
- The book summaries are organized by goal and tier; add a competency matrix only if the paths stop being enough.

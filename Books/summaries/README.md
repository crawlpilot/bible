# Book Summaries

> Chapter-level summaries of the books that shape principal-engineer judgment: distributed data, architecture, leadership, influence, and decision science. Read the summary to decide whether the book deserves a full read, then write down what you will do differently.

> **Learning redesign:** [LEARNING_REDESIGN.md](LEARNING_REDESIGN.md) audits the 24 summaries and defines the three-speed book format. The first pilots are DDIA, Influence, The Staff Engineer's Path, and A Philosophy of Software Design.

## Documents

| File | Theme | What it covers | Why it matters |
|---|---|---|---|
| [designing-data-intensive-applications-kleppmann.md](designing-data-intensive-applications-kleppmann.md) | Distributed data | Reliability, scalability, maintainability; storage engines; replication; partitioning; transactions; distributed systems; batch and stream processing. | The deepest technical reference behind most system design follow-ups. |
| [alex-xu-system-design-vol1.md](alex-xu-system-design-vol1.md) | Interview HLD | A 15-problem tour with the scale-from-zero ladder, capacity estimation, building blocks, and canonical designs. | The baseline fluency check before any design loop. |
| [alex-xu-system-design-vol2.md](alex-xu-system-design-vol2.md) | Interview HLD | 13 harder designs: proximity search, nearby friends, maps, message queues, metrics, ad aggregation, hotel, email, object storage, leaderboard, payment, wallet, exchange. | The problems used to separate staff from principal candidates. |
| [fundamentals-of-software-architecture-richards-ford.md](fundamentals-of-software-architecture-richards-ford.md) | Architecture | Architecture characteristics, modularity, eight architecture styles, fitness functions, ADRs, risk analysis, and diagramming. | Supplies neutral trade-off language and a style comparison framework. |
| [a-philosophy-of-software-design-ousterhout.md](a-philosophy-of-software-design-ousterhout.md) | Software design | Complexity symptoms, deep modules, information hiding, abstraction, naming, comments, and design principles. | The most precise vocabulary for design review and mentoring. |
| [implementing-domain-driven-design-vernon.md](implementing-domain-driven-design-vernon.md) | Domain modeling | Subdomains, bounded contexts, aggregates, domain events, context maps, anti-corruption layers, and repositories. | The strongest method for choosing service boundaries. |
| [enterprise-integration-patterns-hohpe-woolf.md](enterprise-integration-patterns-hohpe-woolf.md) | Messaging | Sixty-five patterns across channels, routing, transformation, endpoints, saga, idempotent receiver, and dead-letter handling. | The vocabulary behind every asynchronous and event-driven design. |
| [software-architect-elevator-hohpe.md](software-architect-elevator-hohpe.md) | Architecture leadership | The architect as translator between engine room and penthouse, org change, fitness functions, and technical debt framing. | Explains how to connect technical decisions to business strategy. |
| [observability-engineering-majors-fong-jones-miranda.md](observability-engineering-majors-fong-jones-miranda.md) | Observability | Wide structured events, high-cardinality debugging, distributed tracing, SLOs, error budgets, and blameless operations. | You are evaluated on operating the systems you design, not only designing them. |
| [building-secure-reliable-systems-google.md](building-secure-reliable-systems-google.md) | Security and reliability | Design for adversaries, least privilege, defense in depth, blast-radius reduction, incident response, and security culture. | Treats security and reliability as one design discipline. |
| [aws-in-action-wittig-2nd-edition.md](aws-in-action-wittig-2nd-edition.md) | Cloud and AWS | EC2, S3, RDS, VPC, IAM, autoscaling, infrastructure as code, deployment, and cost management. | Concrete AWS wiring for cloud architecture rounds. |
| [art-of-scalability-abbott-fisher.md](art-of-scalability-abbott-fisher.md) | Scalability | The AKF scale cube (clone, split, shard), people and process constraints, fault tolerance, caching, database scaling, async messaging, and a 20-rule scalability checklist. | A structured way to answer any "how would you scale this" question. |
| [staff-engineer-larson.md](staff-engineer-larson.md) | Staff-plus career | Four archetypes, sponsorship, finite time allocation, writing, and navigating organizational friction. | The operating model for impact beyond a single team. |
| [the-staff-engineers-path-reilly.md](the-staff-engineers-path-reilly.md) | Staff-plus career | Three maps, finite time, leading big projects, defensible opinions, role modeling, and influence at scale. | The most directly applicable playbook for the staff and principal role. |
| [the-effective-engineer-lau.md](the-effective-engineer-lau.md) | Effectiveness | The leverage equation, learning rate, prioritization, iteration speed, measurement, estimation, and operational burden. | Frames impact as a deliberate investment decision. |
| [the-managers-path-fournier.md](the-managers-path-fournier.md) | Management | The management ladder from mentor to manager of managers, 1:1s, culture, hiring, and organizational navigation. | Explains how the organization around you actually works. |
| [influence-cialdini.md](influence-cialdini.md) | Persuasion | Reciprocity, commitment, social proof, authority, liking, scarcity, unity, and pre-suasion. | Ethical levers for getting technical proposals adopted. |
| [influence-and-persuasion-hbr.md](influence-and-persuasion-hbr.md) | Persuasion | Conger's four-step persuasion process, credibility, linguistic style, narrative structure, and charismatic tactics. | Fills in the sustained practice that Cialdini's principles leave implicit. |
| [never-split-the-difference-voss.md](never-split-the-difference-voss.md) | Negotiation | Tactical empathy, mirroring, labeling, calibrated questions, accusation audits, the Ackerman model, and black swans. | Negotiation tactics for scope, priorities, and headcount. |
| [pitch-anything-klaff.md](pitch-anything-klaff.md) | Pitching | The croc-brain filter, frame control, status, neediness, the STRONG method, and the 20-minute hook point. | Executive buy-in depends on framing before it depends on data. |
| [thinking-fast-and-slow-kahneman.md](thinking-fast-and-slow-kahneman.md) | Decision science | System 1 and System 2, heuristics, overconfidence, planning fallacy, loss aversion, and the two selves. | Explains the predictable errors in estimates, post-mortems, and prioritization. |
| [the-mckinsey-way-rasiel.md](the-mckinsey-way-rasiel.md) | Problem solving | Fact-based analysis, MECE structuring, hypothesis-driven work, issue trees, 80/20 prioritization, and structured communication. | A disciplined method for ambiguous, high-stakes problems. |
| [the-pragmatic-programmer-thomas-hunt.md](the-pragmatic-programmer-thomas-hunt.md) | Craftsmanship | Responsibility, broken windows, DRY, orthogonality, tracer bullets, prototyping, automation, and estimation. | Timeless heuristics for code review and engineering judgment. |
| [agentic-design-patterns.md](agentic-design-patterns.md) | AI systems | Twenty-one agent patterns including prompt chaining, routing, reflection, tool use, planning, multi-agent orchestration, memory, and safety, with Anthropic SDK examples. | The pattern vocabulary for AI system design and production agent architecture. |

## Reading Order

1. [alex-xu-system-design-vol1.md](alex-xu-system-design-vol1.md) — establishes the interview baseline and exposes gaps quickly.
2. [designing-data-intensive-applications-kleppmann.md](designing-data-intensive-applications-kleppmann.md) — adds the depth that principal-level follow-ups require.
3. [fundamentals-of-software-architecture-richards-ford.md](fundamentals-of-software-architecture-richards-ford.md) — builds trade-off and architecture-style vocabulary.
4. [a-philosophy-of-software-design-ousterhout.md](a-philosophy-of-software-design-ousterhout.md) — sharpens design judgment and review language.
5. [staff-engineer-larson.md](staff-engineer-larson.md) — maps the role and its archetypes.
6. [the-staff-engineers-path-reilly.md](the-staff-engineers-path-reilly.md) — turns the role map into a working playbook.
7. [observability-engineering-majors-fong-jones-miranda.md](observability-engineering-majors-fong-jones-miranda.md) — covers operating what you design.
8. [influence-cialdini.md](influence-cialdini.md) — closes the loop on getting decisions adopted.

## How to Use This Section

- Pick the book that matches your weakest interview dimension, not the one you most enjoy reading.
- Read the summary first, then the original chapters that matter; summaries are indexes, not substitutes.
- After each book, write three sentences: what changed in your thinking, what you will do differently, and which design or story you will attach it to.
- Map each book to a loop: DDIA and Xu to system design, Ousterhout and Richards/Ford to design review, Larson and Reilly to behavioral, Cialdini and Voss to influence.
- Keep a one-page "ideas I actually use" list per book; if an idea never appears in a design or conversation, drop it.
- Use the [learning redesign plan](LEARNING_REDESIGN.md) to see the audit findings, the page template, and the conversion order.

## Gap List

- No summary for Clean Architecture, Accelerate, An Elegant Puzzle, Database Internals, or the Google SRE book, all of which are standard principal reading.
- No summary of the Grokking Object-Oriented Design PDF that sits in the repository.
- Depth varies widely across files, so longer summaries should be treated as references and shorter ones as refreshers.
- No consolidated index by interview loop or by competency; this README groups by theme only.

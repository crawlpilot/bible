# The Pragmatic Programmer

> **One-line tension.** A hundred heuristics are easy to recite and hard to apply. The skill is knowing which principle fits the situation, and when the principle itself is the trap.

**Book card:** David Thomas and Andrew Hunt · 20th Anniversary Edition, 2019 · Software craftsmanship · **Tier B** · **60 sec / 10 min / 45 min**
**Best for:** Design reviews, code-review vocabulary, technical-debt conversations, and engineering-culture interviews.
**Skip if:** You need a specific pattern catalog; read [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) or [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md).
**Prerequisites:** [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) · [The Effective Engineer](the-effective-engineer-lau.md)

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] The four clusters
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the ETC test, the three moves, and the five anchors |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Pick the right principle for a codebase, design, or team problem |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend a craft decision and answer technical-debt follow-ups |

## The 60-Second Version

### The Problem the Book Answers

Engineering advice arrives as rules: always test, never duplicate, prefer composition. Rules fail at the edges, and teams cargo-cult them without understanding the purpose. The hard part is judgment under context.

### The Central Claim

Good design is **Easy To Change**. DRY, orthogonality, reversibility, tracer bullets, contracts, tests, and naming are all ways to keep the next change cheap. When two principles conflict, ETC is the tie-breaker.

### The Mechanism in Three Moves

1. **Keep knowledge single-sourced and concerns independent.** Duplicate knowledge causes drift; coupled concerns cause cascading change.
2. **Learn the path with a thin end-to-end slice.** Build a tracer bullet before committing to architecture you cannot yet justify.
3. **Close the loop and own the result.** Test, automate, take small steps, and sign work you are willing to defend.

### The Strongest Counterargument

The heuristics are deliberately language- and era-agnostic, so they can read as platitudes. The 100-tip format invites checklist behaviour, which the book itself warns against. The value appears only when a team supplies context, taste, and the discipline to revisit decisions.

### One Sentence

Write code that is easy to change, learn the path with a tracer bullet, and leave every campsite cleaner than you found it.

> [!IMPORTANT]
> Use ETC as the tie-breaker: between two defensible options, choose the one that makes the next likely change cheaper.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---|---|
| Tips | 100 | The book's unit of advice is a numbered heuristic, not a chapter thesis. |
| Tips catalogued here | 18 | The highest-leverage subset for principal-level work; the rest are context. |
| Learning investment | 1 hour/day | The knowledge portfolio compounds like a financial portfolio. |
| Feedback loops | 6 | Compilation to user feedback spans seconds to weeks; agility is compressing them. |
| O(n²) at 1M items | 10¹² operations | The arithmetic that makes algorithmic judgment non-negotiable. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Unclear problem] -->|single-source knowledge| B[DRY]
    B -->|isolate concerns| C[Orthogonal parts]
    C -->|slice end to end| D[Tracer bullet]
    D -->|test and automate| E[Fast feedback]
    E -->|refactor safely| F[Easy to change]
    F -.->|next change is cheaper| B

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B,C write
    class D,E storage
    class F read
```

The loop is the model: ETC is not a one-time design property. It is the result of a loop that keeps returning information and lowering the cost of the next change.

## The 10-Minute Tour

Nine chapters cluster into four jobs: decide how to work, design for change, build with paranoia, and run the project as a craft.

| Chapters | Cluster | Question it answers |
|---|---|---|
| 1 | Philosophy and ownership | Whose problem is this, and what standard do I hold? |
| 2, 5 | Design for change | How do I keep the next change cheap? |
| 3, 4, 6 | Tools and paranoia | How do I build and debug without trusting luck? |
| 7–9 | Craft in code and team | How do I write, test, and ship with other people? |

### Cluster 1 — Philosophy and Ownership (Chapter 1)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Career ownership | You own your direction; change the environment or leave | A role is stagnant | Blaming the organisation while staying |
| Broken windows | One ignored defect signals that decay is acceptable | Reviewing a messy codebase | Rewriting everything instead of boarding up |
| Software entropy | Degradation accelerates without deliberate resistance | Quality is slipping quietly | Treating "just this once" as a policy |
| Stone Soup | Start with a small working change and let others join | You lack upfront approval | A pilot with no path to adoption |
| Boiled Frog | Gradual degradation is invisible until it is a crisis | Incident rates or latency creep upward | Waiting for a dramatic signal |
| Good enough | Define the scope of acceptable before starting | Scope is open-ended | Perfectionism or under-engineering |
| Knowledge portfolio | Diversify, invest regularly, manage risk, rebalance | Planning your learning | Collecting frameworks with short shelf lives |
| Communication | Audience, message, medium, presentation, listening | Any influence attempt | Brilliant analysis nobody can follow |

<details>
<summary>Reference detail — responsibility, entropy, Stone Soup, the knowledge portfolio, communication</summary>

#### It's your life

Engineers often feel trapped by circumstance. The pragmatic programmer recognises that you own your career. If the role is stagnant, you have agency: change the environment or leave it.

#### The cat ate my source code

When something goes wrong, own it. Do not blame tools, teammates, or requirements. Provide options, not excuses.

**Broken windows applied to code:** a single ignored bug or messy module signals that decay is acceptable, and teams follow that signal. Fix broken windows immediately or board them up with an explicit marker such as `// TODO: this is known-bad, tracking in JIRA-1234`.

#### Software entropy

Entropy — the tendency of codebases to degrade — is real and accelerates without deliberate resistance. Accepting "just this once" as a policy opens the door to systemic rot.

**Practical heuristic:** never check in code that is worse than what you checked out. The Boy Scout Rule: leave the campground cleaner than you found it.

#### Stone Soup and boiled frogs

**Stone Soup:** you cannot always get approval to do the right thing upfront. Start with something small that works, let others see it, and incrementally draw them in. This is how organisational change happens at large companies.

**Boiled Frog:** teams become blind to gradual degradation — performance creep, rising incident rates, accumulating debt. The principal engineer's job includes noticing that the water is heating up and raising the alarm.

#### Good enough software

Software does not need to be perfect; it needs to be good enough for its purpose. Knowing when to stop is a skill. Over-engineering costs money and time; under-engineering creates debt. Write the scope of "good enough" into the requirements before starting, or you will never ship.

#### Your knowledge portfolio

Treat technical knowledge like a financial portfolio:

- **Diversify:** do not know only one language or paradigm.
- **Invest regularly:** 1 hour/day of deliberate learning compounds over years.
- **Manage risk:** balance bleeding-edge technology with proven technology.
- **Review and rebalance:** skills become obsolete; prune the portfolio.

Tactics: learn one new language per year; read one technical and one non-technical book per month; participate in local groups and conferences.

#### Communicate

Technical brilliance is wasted if it cannot be communicated:

- Know your audience and what they care about.
- Know what you want to say before you say it.
- Choose the medium: email, chat, in-person, or RFC.
- Make it look good; a poorly formatted RFC signals low care.
- Listen as much as you talk.

</details>

### Cluster 2 — Design for Change (Chapters 2 and 5)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| ETC | Ask whether a decision makes future change easier | Any design fork | Using "flexibility" to justify speculative abstraction |
| DRY | One authoritative representation of each piece of knowledge | The same rule lives in two places | Merging similar code that models different concepts |
| Orthogonality | Changing one thing does not affect another | Drawing service or module boundaries | Splitting so far that every change needs coordination |
| Reversibility | Abstract dependencies; record irreversible decisions | Choosing a vendor or broker | Paying an abstraction tax for a decision that will never change |
| Tracer bullets | Thin end-to-end slice in production quality | Integration-heavy or unfamiliar system | Confusing it with a throwaway prototype |
| Prototypes | Learn, then delete | Testing a concept or performance question | Promoting prototype code to production |
| Decoupling | Remove direct calls, shared mutable state, ordering assumptions | Coupling blocks independent change | Distributed calls that replace in-process coupling with worse coupling |
| Configuration | Move likely-to-change values out of code | Timeouts, pools, URLs, flags | Magic numbers and permanent flag debt |

<details>
<summary>Reference detail — ETC, DRY, orthogonality, reversibility, tracer bullets, prototypes, DSLs, estimating, decoupling, events, inheritance, configuration</summary>

#### ETC — Easy to Change

ETC is the single unifying principle behind the design heuristics. Why is decoupling good? Because decoupled things are easier to change. Why do names matter? Because clear intent makes code easier to change. When unsure, ask: "Does this make the code easier or harder to change in the future?"

#### DRY — Don't Repeat Yourself

Every piece of **knowledge** must have a single, unambiguous, authoritative representation in a system. The critical nuance: DRY is about knowledge, not code. Two pieces of code that look similar but represent different domain concepts are not duplication. Forcing them into a shared abstraction is premature and harmful.

| Type | Description | Solution |
|---|---|---|
| Imposed | Forced by language or environment | Code generators, macros |
| Inadvertent | Developer does not realise | Refactor, extract |
| Impatient | Laziness ("it is easier to copy") | Discipline |
| Interdeveloper | Team members duplicate each other | Communication, code review |

**Documentation as a DRY violation.** Comments that explain *what* the code does duplicate the code. Comments should explain *why*.

#### Orthogonality

Changing one thing does not affect anything else. In geometry, orthogonal vectors are independent; in software:

- A UI change should not require a schema change.
- A new payment provider should not affect order processing.
- A logging framework change should not touch business logic.

Benefits:

1. **Productivity:** isolated changes are faster to make and test.
2. **Risk reduction:** a bug in one component does not cascade.
3. **Reusability:** isolated components can be reused independently.

**Test:** "If I change X, how many other places do I have to change?" One is ideal; more than three is a design smell. Two developers on orthogonal components can work in parallel without coordination — which is why well-drawn microservice teams deploy independently.

#### Reversibility

There are no final decisions in software. Requirements, technology, and markets change; design assuming you will need to change too.

- Abstract third-party APIs behind your own interface. Calling `StripeClient.charge()` in 200 places makes a migration a catastrophe; calling `PaymentGateway.charge()` makes it a one-file change.
- Avoid "no going back" architectural decisions without an ADR that records the decision and its exit criteria.

#### Tracer bullets

When you do not know how the pieces fit, build a thin end-to-end slice that touches every layer — UI to database — but does almost nothing. Ship it, get feedback, iterate.

| | Tracer bullets | Prototypes |
|---|---|---|
| **Code quality** | Production code | Throwaway code |
| **Purpose** | Find the path | Explore a concept |
| **Feedback loop** | Continuous | One-shot |
| **Kept?** | Yes | No |

Tracer-bullet development maps to vertical-slice architecture and the "walking skeleton" in agile. It is how you de-risk an integration-heavy project.

#### Prototypes and post-it notes

The purpose of a prototype is the lesson, not the artifact. Prototype architecture, new functionality in an existing system, external tools or services, performance or scalability concerns, and UI design.

After prototyping, throw the code away. If management will not let you, you do not have a prototype — you have a rushed production system with technical debt baked in.

#### Domain languages

Create small domain-specific languages when the problem domain has a natural language: a workflow DSL, a routing-rules DSL, a configuration language. This moves knowledge from code that engineers own to configuration that domain experts can own.

**Risk:** DSLs carry a complexity tax. They are worth it only when the domain is stable and the non-engineer audience is real.

#### Estimating

Every estimate is a probability distribution, not a number. "How long will this take?" really asks for the 90th-percentile time.

1. Understand the scope: what counts as done?
2. Decompose the work; estimates of parts are more accurate than estimates of wholes.
3. Check assumptions: what could make this take 3× longer?
4. Give a range: "2–4 weeks, assuming no unexpected API integration issues."
5. Track estimates against actuals to calibrate.

| Estimate | Say |
|---|---|
| 1–15 days | Days |
| 3–8 weeks | Weeks |
| 2–6 months | Months |
| > 6 months | "We need to break this down further" |

#### Decoupling

Coupling is the enemy of change. Sources of coupling:

- Direct method calls across boundaries instead of interfaces or events.
- Shared mutable state.
- Temporal coupling: A must run before B.
- Global state.
- Configuration hardcoded in the wrong layer.

**Law of Demeter.** A method should only call methods on itself, its parameters, objects it creates, and its direct component objects. `customer.getOrder().getLineItem(0).getProduct().getPrice()` exposes the whole object graph.

#### Events

| Strategy | Description | When to use |
|---|---|---|
| Finite state machines | Explicit states and transitions | Protocol handling, parsing, lifecycle management |
| Observer | Publisher notifies registered callbacks | UI events, in-process handling |
| Publish/subscribe | Decoupled via channels or topics | Cross-service async communication |
| Reactive streams | Streams with backpressure | High-throughput, flow-controlled pipelines |

Each strategy has a different coupling model. FSMs are synchronous and in-process; pub/sub is asynchronous and cross-process. Choose from the coupling and latency requirement.

#### Transforming programming

Think of programs as pipelines that transform data, not objects that communicate. The Unix philosophy: small programs that do one thing, composed with pipes. A chain of `map`, `filter`, `reduce` is easier to reason about than a network of objects mutating shared state.

Applied to system design: ingestion → validation → transformation → enrichment → storage → serving. Each stage has a well-defined input and output schema.

#### Inheritance tax

Inheritance creates the tightest possible coupling: a subclass is coupled to every implementation detail of its parent. Prefer interfaces and protocols over abstract classes, delegation and composition over inheritance, and mixins for shared behaviour across unrelated types. If you cannot answer "is-a or has-a?" clearly, you are probably misusing inheritance.

#### Configuration

Parameterise what is likely to change: service URLs, feature flags, timeouts, thread-pool sizes, connection-pool sizes.

- **Static config:** environment variables, config files, secrets managers.
- **Dynamic config:** feature-flag systems and config stores such as etcd or Consul.

Anti-pattern: magic numbers. `if (retryCount > 3)` should read `if (retryCount > MAX_RETRIES)` with the value from configuration.

</details>

### Cluster 3 — Tools and Paranoia (Chapters 3, 4, and 6)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Plain text | Human-readable, versionable, tool-processable, durable | Storing config, docs, exports | Binary formats for data you must audit |
| Shell and editor fluency | Automate repetitive work; edit by structure | Daily work | GUI-only workflows that cannot be scripted |
| Version control everything | Code, docs, config, IaC, migrations | Anything that changes and would hurt to lose | Committing secrets |
| Debugging method | Reproduce, minimise, read the error, explain, change one thing | Any defect | Shotgun changes that hide the cause |
| Design by Contract | Preconditions, postconditions, invariants | Module and API boundaries | Assertions for user input |
| Crash early | Fail loudly on impossible states | Corrupt state would propagate | Crashing on expected runtime errors |
| Resource discipline | Acquire and release in the same scope | Files, locks, transactions, offsets | Leaking distributed locks |
| Small steps | Do not design beyond your headlights | Uncertainty is high | Analysis paralysis disguised as caution |
| Shared-state control | Mutex, STM, immutability, actors, single-threaded loop | Concurrency | Assuming a distributed lock is free |

<details>
<summary>Reference detail — plain text, shell, editor, version control, debugging, daybooks, contracts, assertions, resources, concurrency</summary>

#### The power of plain text

Plain text is human-readable without tools, versionable with Git, processable with standard Unix tools, and outlives proprietary formats. Prefer JSON/YAML/TOML over binary config, CSV for exports, Markdown for documentation, and SQL dumps over binary database exports.

#### Shell games

The command line is a force multiplier. A 10-line shell script that automates a manual task saves hours; an engineer who cannot write it is bottlenecked by GUI tools. Invest in shell scripting, `awk`, `sed`, `grep`, `find`, `xargs`, `jq`, and `curl`. These skills compound.

#### Power editing

Your editor is your primary tool. Learn to move by word, sentence, and paragraph; select and manipulate structured text; use macros for repetitive transformations; and use multiple cursors. Time spent learning the editor pays back immediately and indefinitely.

#### Version control

Version control is not optional. Version everything: code, documentation, configuration, scripts, infrastructure as code, and schema migrations. If it changes over time and losing it would hurt, it lives in version control.

For systems design: event sourcing is version control for the data model, and audit logs are version control for state transitions. These patterns exist because the value of version control is universal.

#### Debugging

Debugging is problem-solving, not guessing:

1. Reproduce the bug reliably before touching code.
2. Make the simplest test case that demonstrates it.
3. Read the error message. Actually read it.
4. Explain the code to a rubber duck or a colleague; the explanation surfaces the violated assumption.
5. Change one thing at a time. Shotgun debugging means you do not know what fixed it.

**"Select" isn't broken.** Before blaming the framework, library, or OS, exhaust the hypothesis that your code is wrong. Libraries have bugs; your code has more.

#### Engineering daybooks

Keep a daily log of work, decisions, failed attempts, and open questions. It is a thinking tool, not a ticketing system. Benefits: memory extension, a decision audit trail, and meeting notes reduced to "see daybook entry 2024-11-12."

#### Design by Contract

Every function has a contract:

- **Preconditions:** what must be true before the call (caller's responsibility).
- **Postconditions:** what the function guarantees on return (callee's responsibility).
- **Invariants:** what must remain true throughout.

DbC makes implicit assumptions explicit. A failed precondition is a caller bug; a failed postcondition is an implementation bug. In practice: assertions in debug builds, types that encode preconditions (`NonEmptyList<T>` rather than a null check), and contracts in signatures or docstrings.

#### Dead programs tell no lies

Crash early. If something that should never happen happens, do not recover gracefully — crash loudly with diagnostics. Corrupt in-memory state that propagates silently is worse than a crash that surfaces the cause.

**Crash-only software:** Erlang/OTP systems and many databases assume processes will crash and architect recovery around it. This is the "let it crash" philosophy.

#### Assertive programming

Assertions are executable specifications. They catch bugs when assumptions are violated, document what you believed, and are usually disabled in production for performance.

**Anti-pattern:** never use assertions for expected conditions such as user input or API responses. Those need real error handling. Assertions are for programmer errors.

#### Balancing resources

Every resource acquired must be released: files, connections, transactions, mutexes, heap memory. Allocate and deallocate in the same scope or abstraction layer: RAII in C++, `with` in Python, `defer` in Go, try-with-resources in Java.

In distributed systems, resources include distributed locks, stream offsets, and saga transactions. If you acquire it, you need a defined release path, including the failure path.

#### Don't outrun your headlights

Make small, deliberate steps. Do not design three layers ahead of your current understanding; the further you project, the more likely the assumptions are wrong. Take the smallest step that yields real information, evaluate, then take the next. This applies to architecture (tracer bullets), planning (thin vertical slices), and career growth.

#### Breaking temporal coupling

Temporal coupling is an assumption about ordering or timing that is not strictly necessary. It creates hidden dependencies that block parallelism and reduce resilience. Draw an activity diagram and separate true dependencies from incidental sequence; independent steps can run in parallel.

#### Shared state is incorrect state

Shared mutable state is the root of most concurrency bugs. Solutions, in increasing strength:

- **Mutex:** one thread at a time.
- **Software transactional memory:** transactions over in-memory data.
- **Immutability:** nothing changes, so nothing conflicts.
- **Actor model:** private state, message passing.
- **Single-threaded event loop:** remove application-level concurrency.

When state is distributed across processes and machines, CAP theorem is the distributed version of this section.

#### Actors and processes

In the actor model (Erlang, Akka, Pony), each actor has private state, communicates only by immutable messages, processes messages sequentially, and can create actors and message known actors. Shared state disappears, failures are isolated, and supervision trees restart failed actors.

Microservices are coarse-grained actors: private state in a database, communication by API calls and events.

#### Blackboards

A blackboard is a shared knowledge store that independent agents read and write asynchronously. Each agent is triggered by patterns in the blackboard, computes, and writes results back. Examples: workflow orchestration (Temporal, Airflow), complex event processing, and fraud detection where independent rules contribute partial decisions.

</details>

### Cluster 4 — Craft in Code and Team (Chapters 7–9)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Lizard brain | Treat difficulty writing or naming as design signal | Code fights you | Rewriting on vibes alone |
| Programming by coincidence | Require an explanation for why code works | A fix "just works" | Shipping magic constants |
| Algorithmic judgment | Estimate operations, not just Big-O labels | Reviewing a design | Micro-optimising the wrong loop |
| Refactoring | Behaviour-preserving change under tests | Duplication or non-orthogonality appears | Refactoring without a test net |
| Test to code | Tests are a design activity | Before implementation | Treating coverage as the goal |
| Property-based testing | Assert specifications across generated inputs | Edge cases are unknown | Replacing example tests entirely |
| Requirements discovery | Policy changes; requirements are discovered | Requirements arrive "final" | Embedding policy in code |
| Starter kit | Version control, regression tests, full automation | Any new team or repo | Adopting process without the basics |

<details>
<summary>Reference detail — coding craft, testing, security, naming, requirements, teamwork, agility, teams</summary>

#### Listen to your lizard brain

If code feels wrong — hard to write, hard to explain, hard to name — stop. That feeling is signal; the code is probably fighting the design. If code flows and names come naturally, you have found the grain of the domain.

#### Programming by coincidence

Programming by coincidence means you do not know why something works, only that it does with these inputs in this environment. You cannot reason about it, test it systematically, or know what will break it. Symptoms: magic constants that "fix" bugs, copy-pasted code that works without understanding, tests that pass without confidence. Antidote: understand your tools, libraries, and the invariants the code relies on.

#### Algorithm speed

Know Big-O intuitively. At n = 10⁶:

- `O(log n)` → about 20 operations.
- `O(n)` → 1M operations.
- `O(n log n)` → about 20M operations.
- `O(n²)` → 10¹² operations, unusable.

A loop inside a loop over the same dataset is usually `O(n²)`; multiple non-nested passes are `O(n)`.

#### Refactoring

Refactoring is not rewriting. It is small, behaviour-preserving changes that improve internal structure.

When to refactor:

- Duplication is discovered (a DRY violation).
- The design is non-orthogonal; a change touched unrelated components.
- Domain knowledge evolved and the code did not.
- Performance work, after profiling rather than before.
- Tests pass; never refactor without a safety net.

Refactoring without tests is editing a live wire.

#### Test to code

Tests are a design activity, not a QA phase bolted on at the end. Writing the test first forces you to think about the interface — inputs, outputs, and contract — before the implementation.

TDD:

1. Write a failing test.
2. Write the minimum code to make it pass.
3. Refactor.

TDD produces code that is testable by construction and has minimal surface area, because you only wrote what the tests required.

#### Property-based testing

Unit tests are examples; property-based tests are specifications. Instead of `add(2, 3) == 5`, assert "for all integers a and b, add(a, b) == add(b, a)." Tools: Hypothesis (Python), QuickCheck (Haskell), fast-check (JavaScript), jqwik (Java). Property tests find overflow, empty inputs, extreme values, and Unicode edge cases you would not write by hand.

#### Stay safe

Security is a property, not a feature. Treat it as a design constraint from the start.

- Minimise attack surface.
- Apply least privilege.
- Validate all input at the trust boundary.
- Encrypt sensitive data in transit and at rest.
- Maintain audit logs.
- Apply updates; known dependency vulnerabilities are the most common attack vector.

#### Naming

Names are the most powerful documentation tool. Name variables for what they represent (`userAge`, not `intValue`), functions for what they do (`calculateMonthlyInterest`, not `calc`), and be consistent. Use the domain language: if the business says "order," the code says "order." Rename when understanding improves.

#### The requirements pit

Requirements are never fully known at the start; they emerge through conversation, prototyping, and delivery. Treating them as fixed produces a system that satisfies the stated requirements and fails the actual need.

- Distinguish **policy** (the business rule, which changes) from **requirements** (the constraint, which is more stable). Do not embed policy in code.
- Work with users to discover requirements, not just document them.
- Create feedback loops: show early prototypes, get reactions, adjust.

"Users don't know what they want until they see what they don't want."

#### Working together

- **Pair programming:** real-time knowledge transfer, error detection, design review.
- **Mob programming:** the whole team on one problem; eliminates siloed knowledge.
- **Code reviews:** asynchronous knowledge transfer and quality gate.

The real value of code review is not finding bugs, though it does. It is propagating design decisions, patterns, and domain understanding across the team.

#### The essence of agility

Agility is not standups and sprints; it is feedback loops. The smaller and faster the loops, the faster you course-correct.

| Loop | Frequency |
|---|---|
| Compilation | Seconds |
| Unit tests | Minutes |
| Integration tests | Minutes to hours |
| CI/CD pipeline | Minutes to hours |
| Feature deployment | Hours to days |
| User feedback | Days to weeks |

The goal is to compress all of them.

#### Pragmatic teams

A pragmatic team behaves like a pragmatic individual at scale: no broken windows, clear communication inside and outside the team, no duplicated knowledge, and automation wherever possible.

Schedule communication with the outside world — not just standups, but architecture reviews, tech-debt discussions, and cross-team syncs.

#### Context matters

No methodology is universally correct. Scrum does not fit research projects; waterfall does not fit consumer apps; Extreme Programming needs adaptation in regulated industries. Understand the principles, then adapt. Do not cargo-cult practices without their purpose.

#### Pragmatic starter kit

Three baseline capabilities:

1. **Version control:** everything, always.
2. **Regression testing:** a suite that runs on every commit.
3. **Full automation:** build, test, and deploy with no manual steps.

Without them you cannot refactor safely, deploy confidently, or move fast without breaking things.

#### Delight your users

The measure is not "did we ship the features?" but "did we improve our users' lives?" Understand the actual goal, not the stated request. A user who asks for a report-export button wants to share data with stakeholders; direct dashboard access or notifications may serve the goal better.

#### Pride and prejudice

Sign your work. When your name is on something, you hold yourself to a higher standard. Teams where members feel pride produce better software, which requires psychological safety to take risks and own failures, and a culture where quality is valued over velocity theatre.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| ETC | Any design fork | The change is genuinely one-off and cheap | Speculative flexibility with no second use case |
| DRY | The same knowledge lives in two places | The code looks similar but models different concepts | A shared abstraction that couples unrelated domains |
| Orthogonality | Drawing module or service boundaries | The boundary would add a network hop for no autonomy | Distributed monolith with chatty calls |
| Tracer bullets | Integration-heavy or unfamiliar work | The path is already known and cheap | A prototype that never becomes production quality |
| Reversibility | Vendor, protocol, or platform choices | The decision is trivially cheap to change | Abstraction layers that cost more than the migration |
| Design by Contract | API and module boundaries | Validating user input | Assertions that crash production on bad input |
| Feedback loops | Process or delivery feels slow | The loop is already fast enough | Automating a process that should be deleted |

### Tips by Situation

| Situation | Tips | Move |
|---|---|---|
| Inheriting a messy codebase | 5, 2, 43 | Board the broken windows, think about the system, take small steps |
| Designing something new | 13, 14, 36, 40 | Orthogonal parts, reversible choices, minimal coupling, explicit contracts |
| Requirements are "final" | 51, 17, 43 | Dig for the need, speak the domain language, iterate |
| Shipping without confidence | 66, 30, 43 | Test first, design defensively, keep steps small |
| Knowledge keeps drifting | 11, 8 | Single-source the knowledge, invest in the portfolio |
| Career feels stagnant | 1, 2, 8, 89 | Care about the craft, think deliberately, learn, sign the work |

### Choose the Design Move

> **Question:** A new service must integrate with three systems nobody on the team has used. The architecture diagram is already two pages long. What is the next move?

| Option | Choice |
|---|---|
| **A** | Finish the full architecture and estimate every integration before writing code |
| **B** | Build a tracer bullet through all three integrations with production-quality plumbing |
| **C** | Build a throwaway prototype of the hardest integration and keep the code |
| **D** | Abstract all three vendors behind a generic interface first |

<details>
<summary>Reveal the answer</summary>

**B.** A tracer bullet touches every layer and returns information about the real integration path while staying production quality. A delays learning until the most expensive stage. C confuses a prototype with a tracer bullet and risks promoting throwaway code. D is premature abstraction: the interface should emerge from two real use cases, and you do not yet know the shape of one.

</details>

<details>
<summary>Tip index — the 18 tips this summary catalogues</summary>

The book contains 100 numbered tips. This page catalogs the 18 that carry the most weight for principal-level work; the remaining tips elaborate them.

| # | Tip | Application |
|---|---|---|
| 1 | Care about your craft | Quality is a habit, not a checkbox |
| 2 | Think! About your work | Active deliberation, not rote execution |
| 5 | Don't live with broken windows | Maintain code quality proactively |
| 8 | Invest regularly in your knowledge portfolio | Deliberate learning strategy |
| 10 | It's both what you say and the way you say it | Communication is a core skill |
| 11 | DRY — Don't Repeat Yourself | Single source of truth for knowledge |
| 13 | Eliminate effects between unrelated things | Orthogonality |
| 14 | There are no final decisions | Reversibility as a design constraint |
| 17 | Program close to the problem domain | Speak the domain language |
| 20 | Keep knowledge in plain text | Durability and toolability |
| 28 | Don't panic | Methodical debugging |
| 30 | You can't write perfect software | Design defensively |
| 36 | Minimize coupling between modules | Decoupling |
| 40 | Design with contracts | Preconditions, postconditions, invariants |
| 43 | Take small steps — always | Feedback loops |
| 51 | Don't gather requirements — dig for them | Discover, don't just document |
| 66 | Test your software, or your users will | Test early, test often |
| 89 | Sign your work | Ownership and pride |

</details>

## Apply It

**Answer skeleton:** situation → which principle applies → the misuse it avoids → the reversible next step.

### Scenario 1 — The Duplicated Validator

> **Predict:** Three services each validate a tax ID with similar-looking code. A principal engineer proposes one shared `TaxValidator` library. When is that DRY, and when is it the wrong move?

<details>
<summary>Reveal the model answer</summary>

It is DRY if all three implement the same regulatory rule — the same knowledge — and will change together when the rule changes. It is not DRY if one validates a US EIN, one validates an EU VAT number, and one validates a legacy internal ID; the code looks similar but represents different domain concepts. A shared abstraction would couple three independent rule sets and force every change through one release.

Test: would a change in one rule legitimately require the same change in the others? If yes, single-source it. If no, leave them separate and name each for its domain.

**What earns the point:** DRY is about knowledge, not textual similarity.

</details>

### Scenario 2 — The Two-Page Architecture

> **Predict:** A team must integrate with a payment provider, an identity provider, and a legacy mainframe. Nobody has done any of the three. The lead wants a four-week design phase. What does the book recommend, and what stays out of the tracer bullet?

<details>
<summary>Reveal the model answer</summary>

Build a tracer bullet: a thin, production-quality path from UI through each integration to storage, doing almost nothing but proving the wiring, auth, and data contracts. Ship it to a small environment and learn the real path. Keep it in production quality because it will be kept.

Keep out of the bullet: full business rules, exhaustive error handling, and speculative abstraction. The design phase can continue in parallel, but the bullet answers the questions the document cannot: does auth work, does the mainframe contract hold, and where does latency actually land?

**What earns the point:** production quality, end-to-end, and a defined scope that excludes speculation.

</details>

### Scenario 3 — The Broken-Window Backlog

> **Predict:** A legacy service has 40 known small defects, no regression suite, and a manual deploy. The team wants a three-month rewrite. What is the pragmatic sequence?

<details>
<summary>Reveal the model answer</summary>

Do not start with the rewrite. Install the starter kit first: put everything in version control, build a regression suite around the current behaviour, and automate the build and deploy. Then board the broken windows — fix the cheap ones and mark the rest explicitly so the team stops treating decay as acceptable. Refactor behind the tests, high-traffic paths first.

A rewrite may still be right, but only after the team can change the current system safely. Otherwise the rewrite inherits the same broken windows and adds a migration risk.

**What earns the point:** starter kit before rewrite, and tests before refactoring.

</details>

<details>
<summary>Where the book lands in HLD, LLD, and leadership</summary>

**System design:**

| Concept | Application |
|---|---|
| Orthogonality | Service boundaries should be orthogonal to minimise coupling |
| Reversibility | Abstract external dependencies — queues, databases — behind interfaces |
| Tracer bullets | Build a walking skeleton before full architecture |
| Crash early | Fail-fast patterns at service boundaries; circuit breakers |
| Configuration | Feature flags, dynamic config, externalised service configuration |

**Low-level design:**

| Concept | Application |
|---|---|
| DRY | Abstract repeated knowledge into shared libraries, not copy-paste |
| Inheritance tax | Prefer composition; interfaces over class hierarchies |
| Design by Contract | Assert preconditions; document postconditions; define invariants |
| Naming | Code is communication; names carry the design |
| Refactoring | Safe evolution with test coverage |

**Engineering leadership:**

| Concept | Application |
|---|---|
| Stone Soup | Change management by starting small and building momentum |
| Boiled Frog | Recognising gradual degradation before it becomes a crisis |
| Knowledge portfolio | Mentoring junior engineers on deliberate career growth |
| Team communication | Structuring RFCs, design reviews, architecture discussions |
| Delight your users | Framing technical decisions in terms of user outcomes |

**Interview mappings:**

| Question | Answer with |
|---|---|
| "Tell me about your approach to technical debt" | Broken windows, Boy Scout Rule, refactoring with test coverage |
| "How do you ensure code quality at scale?" | DRY, orthogonality, Design by Contract, property-based testing, CI/CD as the gate |
| "How do you influence teams without authority?" | Stone Soup, communication, delight users (frame in outcomes) |
| "How do you approach a new system design?" | Tracer bullets, reversibility, ETC |
| "How do you manage a team through a large refactor?" | Small steps, test coverage first, Boy Scout Rule as continuous practice |

</details>

<details>
<summary>Quotes worth keeping</summary>

> "You have agency. Technology is your career, and, thankfully, you're reading a book by people who have made this their career for a long time. We can tell you that your skills are your capital, and that investing in your human capital is the most important thing you can do."

> "We want you to be aware of the bigger picture as you work. In addition to just fixing bugs or adding new features, we want you to always be considering the larger context."

> "It's a continuous process of learning, challenge, exploration, practice, and mastery."

> "Don't be a slave to history. Don't let existing code dictate future code. All code can be replaced if it is no longer appropriate."

</details>

## The 45-Minute Defense

### Checkpoint 1 — DRY

<details>
<summary>Why can two identical-looking functions be a legitimate design?</summary>

Because DRY applies to knowledge, not text. If the functions encode different domain rules that change for different reasons, merging them couples independent decisions. The test is whether a change to one rule should force the same change in the other. If not, the duplication is coincidental and the abstraction is premature.

</details>

### Checkpoint 2 — Tracer Bullets

<details>
<summary>What separates a tracer bullet from a prototype?</summary>

A tracer bullet is production-quality code that will be kept; a prototype is throwaway code built to answer a question. The tracer bullet goes end to end through every layer to find the real path; the prototype explores a concept, performance question, or UI idea. Confusing them produces either throwaway code in production or a "prototype" that never reaches production.

</details>

### Interview Simulator

#### Question 1 — How do you approach technical debt?

<details>
<summary>Model answer</summary>

I treat it as accumulated interest, not a moral failing. First I look for broken windows: small ignored defects that signal decay is acceptable. Then I apply the Boy Scout Rule continuously rather than planning a big cleanup. I prioritise high-traffic paths, because that is where the interest is highest, and I refuse to refactor code nobody touches. Before any significant refactor, I establish a regression suite — refactoring without tests is editing a live wire.

</details>

**What earns the point:** the economic frame and the test-first guardrail, not "we should write cleaner code."

#### Question 2 — How do you design a system you do not fully understand?

<details>
<summary>Model answer</summary>

I build a tracer bullet: a thin, production-quality slice through every layer that does almost nothing. It answers the questions a design document cannot — auth, contracts, latency, deployment. I keep the design reversible by abstracting external dependencies and recording any irreversible choice in an ADR with exit criteria. I let the abstraction wait until there are two real use cases, not a hypothetical one.

</details>

**What earns the point:** information bought early, production quality, and explicit reversibility.

#### Question 3 — How do you influence teams without authority?

<details>
<summary>Model answer</summary>

I use Stone Soup: start with a small working change that demonstrates value, let people see it, and let adoption grow. I communicate in the audience's terms — outcomes for product, delivery risk for managers, trade-offs for engineers. I write the RFC so it can travel without me, and I sign the work so the standard is visible. A mandate is the last resort because it produces compliance without ownership.

</details>

**What earns the point:** a concrete adoption mechanism and audience-specific communication.

### Spot the Mistake

> **Scenario:** A team copies a working payment retry block into three services, adds a shared abstraction over all three on day one, promotes a performance prototype to production because it works, and skips tests because the prototype already proved the concept.

<details>
<summary>Reveal the errors</summary>

1. **DRY misuse:** the three retry blocks may encode different payment-provider rules; verify whether they are the same knowledge before merging.
2. **Premature abstraction:** a shared abstraction should wait for two real use cases and a stable contract.
3. **Prototype promoted:** prototype code is throwaway by definition; promoting it ships intentionally low quality as load-bearing code.
4. **No test net:** "it works" is programming by coincidence; without tests you cannot refactor or know what will break.
5. **Broken windows:** skipping tests because the prototype worked signals that verification is optional.

</details>

### Teach-Back

> **Explain the difference between DRY and orthogonality without notes.**

<details>
<summary>Model answer</summary>

DRY is about knowledge: one authoritative representation of a rule, so the rule cannot drift. Orthogonality is about effects: changing one concern should not force changes in unrelated concerns. A system can be DRY and still non-orthogonal — one shared configuration module that every service must change together — and it can be orthogonal with some duplicated text that encodes genuinely different rules. DRY removes duplicated knowledge; orthogonality removes accidental coupling.

</details>

### One-Minute Recall

<details>
<summary>Five anchors and the ETC test</summary>

100 tips in 9 chapters · 18 catalogued here · 1 hour/day learning · 6 feedback loops · 10¹² operations for O(n²) at 1M. ETC test: does this make the next change cheaper?

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Applying DRY to similar-looking code | Unrelated domains become coupled; every change needs coordination | Verify the knowledge is the same before merging |
| Forcing orthogonality into a network boundary | A distributed monolith with chatty calls and partial failures | Keep in-process boundaries unless autonomy justifies the hop |
| Never making an irreversible decision | Endless abstraction and no shipped system | Record the decision, its exit criteria, and move |
| Promoting a prototype | Throwaway quality becomes production load-bearing code | Time-box the prototype and budget the rewrite |
| Assertions for user input | Production crashes on bad data | Use error handling for expected conditions |
| Refactoring without tests | Silent behaviour changes and regressions | Build the regression suite first |
| Cargo-culting a methodology | Ceremony without the underlying feedback loop | Understand the principle, adapt to context |
| Chasing coverage percentage | Trivial tests and false confidence | Test behaviour and properties that matter |

## Flashcards

<details>
<summary>1. What is the ETC principle?</summary>

Easy To Change. It is the unifying test behind the design heuristics: does this decision make the next likely change cheaper?

</details>

<details>
<summary>2. What is DRY actually about?</summary>

Knowledge, not code. Each piece of knowledge needs one authoritative representation; similar code that models different concepts is not duplication.

</details>

<details>
<summary>3. What are the four types of duplication?</summary>

Imposed (language or environment), inadvertent (unnoticed), impatient (copy because it is easier), and interdeveloper (team members duplicate each other).

</details>

<details>
<summary>4. What is orthogonality?</summary>

Changing one thing does not affect anything else. Test: if I change X, how many other places must change? More than three is a design smell.

</details>

<details>
<summary>5. What is a tracer bullet?</summary>

A thin, production-quality, end-to-end slice that touches every layer but does almost nothing. It finds the real integration path and is kept.

</details>

<details>
<summary>6. Tracer bullet versus prototype?</summary>

A tracer bullet is production code that is kept and gives continuous feedback. A prototype is throwaway code built to answer one question.

</details>

<details>
<summary>7. What are preconditions and postconditions?</summary>

Preconditions are the caller's responsibility before the call; postconditions are the function's guarantee on return. Invariants must hold throughout. A failed precondition is a caller bug.

</details>

<details>
<summary>8. When should code crash early?</summary>

When an impossible state occurs. A loud crash with diagnostics beats corrupt state propagating silently. Expected runtime errors need error handling, not assertions.

</details>

<details>
<summary>9. Why is effort not the same as duration?</summary>

Estimates are probability distributions, not numbers. A range with assumptions and a 90th-percentile view communicates more truth than a single date.

</details>

<details>
<summary>10. What does agility actually mean?</summary>

Feedback loops. Compilation in seconds, unit tests in minutes, deployment in hours, user feedback in days to weeks — the goal is to compress all of them.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ THE PRAGMATIC PROGRAMMER — THE ONE-SCREEN MODEL                      │
├──────────────────────────────────────────────────────────────────────┤
│ 1 TEST     ETC: does this make the next change cheaper?              │
│ 3 MOVES    Single-source knowledge → thin end-to-end slice → feedback│
│ 100 TIPS   18 catalogued here; apply by situation, not by number     │
├──────────────────────────────────────────────────────────────────────┤
│ DESIGN     DRY: knowledge, not text       Orthogonal: one change,    │
│            Reversibility: abstract vendors, record the irreversible  │
│            Contracts: pre / post / invariant                         │
├──────────────────────────────────────────────────────────────────────┤
│ BUILD      Tracer bullet: production quality, every layer, kept      │
│            Prototype: throwaway, one question, deleted               │
│            Small steps; do not outrun your headlights                │
├──────────────────────────────────────────────────────────────────────┤
│ VERIFY     Debug: reproduce → minimise → read → explain → one change │
│            Tests are design; TDD; property tests for edge cases      │
│            Starter kit: VCS + regression suite + full automation     │
├──────────────────────────────────────────────────────────────────────┤
│ OPERATE    Broken windows: fix or board up immediately               │
│            Boy Scout Rule: never check in worse than you checked out │
│            Knowledge portfolio: 1 hour/day, diversify, rebalance     │
│            Sign your work; own the failure and offer options         │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You need precise vocabulary for code review and design critique | You want a catalog of named design patterns; read [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) |
| You are preparing behavioral answers on technical debt, quality, or influence | You need distributed-systems depth; read [DDIA](designing-data-intensive-applications-kleppmann.md) |
| You want the durable habits behind a long engineering career | You need a language-specific reference; this book is deliberately language-agnostic |

## Related

| Book | Connection |
|---|---|
| [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) | Deep modules and complexity; the design counterpart to ETC |
| [The Effective Engineer](the-effective-engineer-lau.md) | Leverage and prioritisation applied to the same craft habits |
| [The Software Architect Elevator](software-architect-elevator-hohpe.md) | Turning craft judgment into organisational decisions |
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | Architecture characteristics and style trade-offs |
| [Code review standards](../../Development/best-practices/01-code-review-standards.md) | The review culture the book argues for, in checklist form |
| [Testing strategy](../../Development/best-practices/08-testing-strategy.md) | Test pyramid, coverage, and the safety net for refactoring |
| [Feature flags](../../Development/ci-cd/03-feature-flags.md) | Decoupling deploy from release in practice |
| [ADR review and socialisation](../../Architecture/decisions/adr-review-and-socialisation.md) | Recording reversible and irreversible decisions |

## Confidence Check

- [ ] 1 — I recognize the core heuristics
- [ ] 2 — I can explain ETC, DRY, and orthogonality
- [ ] 3 — I can draw the design-for-change loop
- [ ] 4 — I can pick the right principle for a real situation
- [ ] 5 — I can defend the trade-offs and name the misuse

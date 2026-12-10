# A Philosophy of Software Design

> **One-line tension.** Every local shortcut is reasonable on the day it ships. Together they produce a system nobody can change. Ousterhout names the accumulation and prices the fix at 10–15% more time per task.

**Book card:** John Ousterhout · 2nd edition, 2021 · Software design craft · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** design and code review, module-boundary debates, mentoring, LLD rounds that probe abstraction and interface quality.
**Skip if:** you need distributed-systems patterns or architecture styles; read [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) or [DDIA](designing-data-intensive-applications-kleppmann.md) first.
**Prerequisites:** [SOLID principles](../../LLD/object-oriented/02-solid-principles.md) · [Encapsulation and abstraction](../../LLD/object-oriented/03-encapsulation-abstraction-polymorphism.md) · [Code review process](../../Development/code-review/01-review-process.md)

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
| 60 sec | [The 60-second version](#the-60-second-version) | State the definition, the three symptoms, the two causes, and the strategic premium |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Diagnose a module as deep or shallow and choose the technique that reduces its complexity |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend a design decision and coach strategic programming under deadline pressure |

## The 60-Second Version

### The Problem the Book Answers

A system becomes hard to change one reasonable local decision at a time: a flag for an edge case, a hardcoded value, a special case at the call site. Every future engineer pays the aggregate.

### The Central Claim

Complexity is anything in the structure of a system that makes it hard to understand and modify. It is not size. It comes from two sources, dependencies and obscurity, and shows three symptoms. Design exists to reduce it.

### The Mechanism in Three Moves

1. **Pay the design premium.** Spend roughly 10–15% more per task so a change that would take 3 days tactically takes 3 hours later.
2. **Build deep modules.** A small interface over a large implementation hides complexity; a shallow module relays it. Hide decisions, pull complexity down, define errors out of existence.
3. **Make intent visible.** Comments say what code cannot, names reveal the abstraction level, consistency removes surprise.

### The Strongest Counterargument

The advice can read as perfectionism, and its evidence is experience rather than measurement. The economic answer is the 3-day change that costs 3 hours in a strategic system. The risk is perfecting the wrong abstraction.

### One Sentence

Complexity is the enemy; deep modules, hidden decisions, and visible intent are the weapons.

> [!IMPORTANT]
> Retain one decision: every change either adds complexity or pays a small design premium. Both compound.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---|---|
| Symptoms of complexity | 3 | Change amplification, cognitive load, unknown unknowns form the diagnostic checklist for any review. |
| Causes of complexity | 2 | Dependencies and obscurity. Every technique in the book attacks one or both, which keeps the toolkit finite. |
| Strategic premium | 10–15% | Extra time per task spent on design. The book's claim: this turns a 3-day change into a 3-hour change. |
| Unix I/O interface | 5 calls | `open`, `read`, `write`, `close`, `lseek` hide hundreds of thousands of lines of kernel code — the depth benchmark. |
| Excuses for skipping comments | 4 | Each excuse maps to a failure mode; the four refutations are the argument for comment-first design. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Complexity: dependencies and obscurity] -->|countered by| B[Strategic design premium]
    B -->|builds| C[Deep modules: small interface]
    C -->|hide| D[Design decisions and errors]
    D -->|shrinks| E[Dependencies and unknown unknowns]
    C -->|documented by| F[Comments and names]
    F -.->|revises| C
    E -->|produces| G[Code that is easy to change]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A risk
    class B,C write
    class D storage
    class E,F read
    class G client
```

Legend: red is the failure state, green is a design move, orange is hidden knowledge, purple is intent made visible, blue is the outcome. The dotted edge is the feedback loop: writing the comment exposes a bad interface, and the interface changes.

## The 10-Minute Tour

Read the four clusters in order. Each has a visible decision table and a collapsed reference tour that keeps the chapter detail, quotes, and code examples.

| Chapters | Cluster | Core question |
|---|---|---|
| Thesis, 2–3, 16 | Complexity and the strategic stance | Why does the system keep getting harder to change? |
| 4–11 | Module design | Where should the complexity live? |
| 12–18 | Obscurity: comments, names, consistency | Can a reader understand intent without the author? |
| 11, 19–20 | Judgment: design twice, trends, performance | Which practices actually reduce complexity? |

### Cluster 1 — Complexity and the Strategic Stance

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Definition of complexity | Anything in the structure that makes the system hard to understand and modify | Framing a design review or a refactor proposal | Equating complexity with line count or team size |
| Three symptoms | Change amplification, cognitive load, unknown unknowns | Diagnosing a slowdown with evidence | Fixing the visible symptom and leaving the dependency |
| Two causes | Dependencies and obscurity | Choosing a technique from the toolkit | Treating tooling or process as the fix |
| Tactical vs strategic | Shortest path to tests versus investment in future change | Every non-trivial change | Using strategy as an excuse to gold-plate |

<details>
<summary>Reference tour — the thesis, tactical programming, and modifying code (Chapters 2, 3, 16)</summary>

#### The thesis

> "Complexity is anything related to the structure of a software system that makes it hard to understand and modify the system."

Complexity is a property of the relationship between parts, not the sum of the parts. It has two consequences: it slows development, because engineers spend more time understanding, navigating, and verifying changes than writing new behavior, and it causes bugs, because engineers make incorrect changes without understanding the implications. At principal-engineer scale, complexity is the largest drag on velocity — not headcount, tooling, or process.

#### Three symptoms

| Symptom | Description | Example |
|---|---|---|
| Change amplification | A simple change requires modifications in many places | Adding a new field requires updating 12 files |
| Cognitive load | Significant background knowledge is needed for a small change | Fixing a bug requires understanding 5 subsystems |
| Unknown unknowns | You do not know what you need to know to change safely | A change looks correct but breaks an unrelated feature |

Unknown unknowns are the worst form. Amplification and cognitive load are visible and measurable; unknown unknowns stay invisible until they cause incidents.

#### Two causes

1. **Dependencies.** One piece of code cannot be understood or modified without understanding another.
2. **Obscurity.** Important information is not obvious from the code.

Every technique in the book reduces dependencies, obscurity, or both.

#### How complexity accumulates

Complexity arrives in small increments. No single decision makes a system unmaintainable; thousands of small compromises do: "I'll just add a flag for this edge case", "I'll hardcode this for now", "I'll handle this special case at the call site". Each adds a little. Over years they produce systems that are genuinely hard to change, which is why design review, not only correctness review, matters.

#### Tactical versus strategic programming

| Dimension | Tactical | Strategic |
|---|---|---|
| Goal | Make the current feature work as fast as possible | Make the system easy to change in the future, including today's change |
| Approach | Shortest path to passing tests, patches, hacks, special cases | Invest in design, refactor before adding, think about the abstraction first |
| Result | Works today, harder tomorrow, slightly worse every day after | Slower today, compound returns over months and years |

The investment frame: strategic programming costs perhaps 10–15% more time on any given task. That investment pays back with interest because future changes take less time. In a system with high strategic investment, a change that would take 3 days in a tactical system takes 3 hours.

> "Facebook used to have the motto 'move fast and break things.' … Eventually they changed their motto to 'move fast with solid infrastructure.'"

**The tactical tornado.** Some engineers are celebrated as heroes because they ship fast. They ship fast by creating complexity; other engineers spend their time cleaning up. The tornado looks productive while the system health metric tells a different story. Tactical programmers are promoted to individual-contributor levels and plateau; strategic programmers become staff and principal engineers because their work compounds. When you review code or coach engineers, the discipline of strategic programming is the most valuable thing you can teach.

#### Working code is the minimum bar

The goal is code that is correct, readable, and easy to change. Startups are a special case: pure strategic programming is a luxury when survival depends on shipping. The pragmatic approach is a minimum threshold of design quality — interfaces and module boundaries — even under speed pressure, so the system does not become unmaintainable before the startup survives.

#### Modifying existing code

Every modification is an opportunity to improve the design or degrade it. The tactical approach makes the smallest change that passes the tests. The strategic approach understands the existing design, makes the change in a way that fits it, and improves the design when the modification reveals a problem.

The "change fits" test: does this change feel natural in the existing design, or does it feel like a hack? If it feels like a hack, change the design first, then add the feature into the improved design.

The most important rule for modification: **update the comments first, then the code.** It forces you to read the existing design before changing it and keeps the documentation from drifting. A comment that does not match the code is a bug in one of them; investigate which.

</details>

### Cluster 2 — Module Design

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Deep modules | Small interface, large implementation | Designing any public boundary | Counting methods instead of hidden knowledge |
| Information hiding | Keep design decisions out of the interface | A detail is likely to change | Hiding the type but leaking the format |
| General-purpose | Implement at the natural abstraction level | The domain is understood | Building a universal framework for one use case |
| Pull complexity down | The module absorbs difficulty | Many callers share the problem | Exposing 15 tuning parameters instead |
| Define errors out of existence | Redesign so the error cannot occur | An error is a predictable part of the API | Swallowing real failures |

<details>
<summary>Reference tour — modules, leakage, layers, errors, and design it twice (Chapters 4–11)</summary>

#### Deep versus shallow modules

Every module has an **interface** (everything a caller must know: parameters, return types, side effects, exceptions, ordering constraints) and an **implementation** (everything inside that makes it work). The goal of modularity is to hide the implementation behind a clean interface.

- **Deep module:** a small interface over a large implementation. The interface hides a lot of complexity.
- **Shallow module:** an interface almost as complex as its implementation. It provides little abstraction.

```text
Deep module:                       Shallow module:
┌──────────────────────────┐       ┌──────────────────────────┐
│   Interface (small)      │       │   Interface (large)      │
├──────────────────────────┤       ├──────────────────────────┤
│   Implementation (large) │       │  Implementation (small)  │
└──────────────────────────┘       └──────────────────────────┘
```

**The ideal deep module is Unix I/O.** The interface is five system calls — `open`, `read`, `write`, `close`, `lseek`. The implementation is hundreds of thousands of lines of kernel code handling file systems, device drivers, buffering, caching, permissions, and network file systems. The complexity of the I/O stack is hidden behind five calls.

**The archetypal shallow module** is a class with a getter and setter for every private field:

```java
class UserRecord {
    private String firstName;
    private String lastName;

    public String getFirstName() { return firstName; }
    public void setFirstName(String firstName) { this.firstName = firstName; }
    public String getLastName() { return lastName; }
    public void setLastName(String lastName) { this.lastName = lastName; }
}
```

The class provides zero abstraction. The caller must know the exact internal representation, and the module increases complexity by adding boilerplate without hiding anything.

**Classitis.** Java and OOP culture carries a bias toward many small classes, on the theory that small classes are easier to understand. Classitis is the result: hundreds of tiny classes that each do almost nothing, forcing the caller to understand and coordinate all of them. The test for depth is one question: how much implementation complexity does this interface hide? If the answer is "not much", merge the module into something else.

#### Information hiding and leakage

Information hiding means each module knows as little as possible about other modules. Hide data structures, algorithms, sequencing constraints, hardware details, performance optimizations, and error-handling internals. If you hide a detail, you can change it without affecting callers; if you expose it through the interface, changing it breaks callers.

**Information leakage** occurs when a design decision is reflected in multiple modules. The moment information about a module's internals is shared, both modules must change when that detail changes.

The classic example: a system reads a file, parses it, and processes the results. An engineer decomposes it into `FileReader`, `FileParser`, and `FileProcessor`. Each class knows the input is a file. Change the source to an API response and all three change; the file format leaked across three boundaries. Better: one class that reads and parses, because the parser needs the format, and one class that processes semantic results, because it does not care about the source.

**Temporal decomposition** is the anti-pattern behind that example: organizing code by when things happen rather than by what they know. It almost always leaks.

> "When designing modules, focus on the knowledge that's needed to perform each task, not on the order in which tasks occur."

Decomposing into read → parse → validate → transform → store phases makes every phase share knowledge of formats, schemas, and intermediate representations. Decompose by **semantic ownership** instead: the module that owns a piece of domain knowledge owns its full lifecycle.

#### General-purpose modules are deeper

Err toward general-purpose, for three reasons: general modules tend to be deeper, they are reused so their design cost is amortized, and they survive requirement changes that special-purpose modules do not.

The sweet spot is "somewhat general-purpose". Do not over-engineer a universal framework; identify the natural abstraction level of the domain and implement there. Test: what is the simplest interface that covers all my current use cases?

A text editor example: a special-purpose design offers `backspace()`, `deleteSelection()`, and `pasteText()`. A general-purpose design offers `insert(position, text)` and `delete(start, end)`. The general version has fewer operations, covers the same use cases, and adapts to editing operations the designer has not imagined yet.

#### Different layer, different abstraction

Every layer should provide a different abstraction from the layers above and below it. If two adjacent layers provide the same abstraction, one is unnecessary or they should be merged.

A **pass-through method** does little except invoke another method with the same or a nearly identical signature:

```java
class UserService {
    private UserRepository repository;

    public User findById(Long id) {
        return repository.findById(id);
    }
}
```

This is shallow layering. `UserService` adds no abstraction over `UserRepository`; it exists because someone decided there should be a service layer. The acceptable middle ground is delegation that adds real behavior — validation, authorization, caching, semantic logging. The test is whether the layer transforms the abstraction or relays it.

Decorators are often misused the same way. A `LoggingFileReader` that only logs and delegates probably should not be a separate class. Decorators are justified when the added behavior is substantial, when the wrapper belongs to another team, or when the base class lives in a library you do not control.

Interface bloat has the same signature: when an interface has as many methods as its implementation and they map one to one, the interface provides documentation overhead and no design benefit.

#### Pull complexity downward

When a module will have many callers, you can push complexity up to them or pull it down into the implementation. Pull it down. With 10 callers, pushed complexity is implemented 10 times, often inconsistently; pulled down, it is implemented once, correctly, in the module that owns the knowledge.

Configuration parameters are complexity pushback. A module with 15 tuning parameters is saying: "I don't know the right value — you figure it out." Every parameter represents knowledge the module refuses to encapsulate. The module should determine the value from context where it can, expose the minimum where it cannot, and default sensibly.

> "The downside of configuration parameters is that they create complexity for users of the module. Configuration parameters are fine if there's a sensible default and the user rarely changes them. But if users frequently have to set them, or if there are many of them, it's a sign that the module isn't deep enough."

#### Better together or better apart

Arguments for merging: information is shared, merging eliminates pass-through interfaces, the combined interface is simpler than two, and the pieces form a natural conceptual unit. Arguments for separating: different purposes or audiences, lower cognitive load per module, and different rates of change. The test is total complexity, interfaces plus implementations.

Splitting a method helps only if each sub-method is usable independently, or the split creates a genuine abstraction that lowers cognitive load. A 200-line method split into 10 private helpers that are only called in sequence adds indirection without abstraction. The opposite problem is conjoined methods: two methods so tightly coupled that neither can be understood alone. Merge them, or extract the shared logic into a well-named helper.

#### Define errors out of existence

Error handling is one of the largest sources of complexity. Exceptions are thrown in the deep module and handled in the shallow caller, so the caller must understand internals well enough to handle the failure — a form of information leakage. Exception paths usually outnumber happy paths, each adds cognitive load, and most are rarely tested.

The best error handling is prevention: redesign the interface so the error cannot occur.

```text
Old API:
- createUser(id, data) → throws UserAlreadyExistsException
- getUser(id)        → throws UserNotFoundException

New API (errors defined out of existence):
- upsertUser(id, data) → creates or updates, always succeeds
- findUser(id)         → returns Optional<User>; the caller handles empty idiomatically
```

`UserAlreadyExistsException` no longer exists, and the cognitive load of handling it is gone for every caller.

A second technique splits errors by type: crash on programmer errors, recover on environmental errors. Invalid arguments are bugs — throw an unchecked exception or assert, because callers should not handle them. Network timeouts and full disks are environmental — use checked exceptions or `Result` types that force the caller to handle the possibility.

**Exception masking** is a lower-level module catching an exception and handling it internally. A TCP library that retries transient network errors shows the caller only eventual success or eventual failure after all retries. Retry complexity is pulled downward.

**Exception aggregation** replaces scattered handling with one handling point, often at the top of a request handler. Instead of a `try`/`catch` around every call, wrap the sequence in one `try` with typed catch blocks. Better still, map domain exceptions to HTTP status codes in a single exception mapper so business logic never thinks about HTTP.

#### Design it twice

Before committing to a non-trivial design, design it twice or three times. Vary the data structures, module boundaries, interface abstractions, and error-handling strategies. Compare explicitly on interface simplicity, depth, performance, testability, and changeability.

The first design is almost never the best. It is the design that falls out of the most obvious framing. The second forces you out of that frame, and the best answer is often a hybrid.

> "If you always take the first design that comes to mind, you will never see these alternatives, and you will develop an instinct for design that is limited to a narrow range of possibilities."

At principal-engineer scale this applies to architecture: before committing to a microservices split, design the monolith version; before committing to an event-driven architecture, design the synchronous version. The comparison reveals which dimensions actually matter for your constraints.

</details>

### Cluster 3 — Obscurity: Comments, Names, Consistency

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Comments | Capture the why, the invariants, the alternatives | Any non-obvious decision | Restating the code in English |
| Names | Precise, consistent, at the right abstraction level | Every identifier | Abbreviations that only the author understands |
| Consistency | Same concept, same pattern everywhere | A convention already exists | Enforcing consistency through review arguments |
| Obviousness | Types, short methods, no surprises | Code will be read more than written | Clever code that needs a comment to be safe |

<details>
<summary>Reference tour — comments, names, consistency, and obviousness (Chapters 12–18)</summary>

#### The four excuses for not writing comments

| Excuse | Refutation |
|---|---|
| "Good code documents itself." | Code can say what, not why. The reasoning — constraints, alternatives considered, non-obvious invariants — is not in the code. |
| "I don't have time to write comments." | The time is repaid when the next engineer, including you six months later, does not spend 3 hours reconstructing the reasoning. |
| "Comments get out of date." | Outdated comments are a discipline problem, not a commenting problem. Fix the root cause: treat comment updates as part of the change. |
| "Comments are for bad code." | Comments are for knowledge that is not in the code. Well-written code still has invisible reasoning behind it. |

The purpose of a comment is to capture the why, the what could have been, the what must not change, and the invariants that are not type-checked.

#### What good comments describe

The rule: do not describe what the code does; describe what the code does not say.

Levels of quality:

```python
# Useless — repeats the code
# Increment i
i += 1

# Marginal — restates the interface
# Returns the user's email address
def get_email(user):
    return user.email

# Good — describes what the code cannot
# Delay is capped at 30s to prevent thundering herd on reconnect.
# See incident post-mortem 2023-07-14 for why we chose 30s specifically.
RECONNECT_DELAY_MAX_MS = 30_000

# Good — records a deliberate omission
# We intentionally do NOT validate the token here — validation happens
# at the gateway layer. Validating twice would create a consistency risk
# if the gateway's validation logic changes.
def process_request(token, payload):
```

Four types are worth writing:

1. **Interface comments** — what the module provides and how to use it, not how it works.
2. **Data-structure member comments** — what the field represents, its units, valid ranges, and invariants.
3. **Implementation comments** — why the code does something non-obvious: the constraint, the edge case, the historical reason.
4. **Cross-module comments** — dependencies or contracts between modules that the interfaces do not capture.

Abstract comments describe the semantic level:

```python
# BAD — mirrors the code
# Iterate over all users and find ones with the 'premium' flag set to true
premium_users = [u for u in users if u.premium]

# GOOD — describes intent and context
# Billing runs only against premium users; free users are excluded to avoid
# charging them for base plan features they receive free of charge.
premium_users = [u for u in users if u.premium]
```

#### Write the comments first

The counterintuitive recommendation: write interface comments before the implementation. Three reasons:

1. **Comments are a design tool.** If you cannot write a clear one-sentence comment for a function, the function's design is wrong.
2. **The comment exposes interface quality.** A long, awkward comment full of qualifications signals a complex interface. Simplify the interface until the comment is simple.
3. **Comments stay accurate.** Written alongside the code during development, not months later, they are more likely to be correct.

The workflow: write the module interface comment, write each method's interface (parameters, return values, exceptions, side effects, ordering constraints), write the implementation, then add implementation comments for non-obvious sections. Design problems surface before implementation, when they are cheapest to fix.

#### Choosing names

Names are the highest-leverage complexity tool because they are documentation that stays in sync.

| Vague | Precise |
|---|---|
| `data` | `userProfileJson` |
| `process()` | `normalizePhoneNumber()` |
| `flag` | `isEmailVerified` |
| `result` | `paginatedOrders` |
| `temp` | `rawResponseBeforeParsing` |
| `manager` | `ConnectionPoolSupervisor` |
| `handler` | `PaymentWebhookProcessor` |

Interface names reveal what, not how: `persist(Order order)` rather than `writeToMySQLDatabase(Order order)`. Implementation names can reveal mechanism: `openMySQLConnection()` inside the implementation is fine.

Consistency lowers cognitive load. If the concept is a `user` in one place, it is a `user` everywhere. Similar operations get similar names — `getUserById`, `getOrderById`, `getProductById` — so the pattern is recognizable. Inconsistency forces the reader to ask whether `account` and `user` are the same concept, or when to use `id` versus `identifier`.

#### Consistency

Consistency makes patterns recognizable, shortens onboarding, and handles similar situations similarly.

| Domain | Consistency rule |
|---|---|
| Naming | Same concept, same name everywhere |
| Coding style | Enforced by linter or formatter, not negotiated in review |
| Design patterns | If data access uses Repository, do not introduce DAOs |
| Error handling | If errors are `Result` types, do not throw in some places |
| Test structure | Arrange/Act/Assert everywhere; same fixtures and assertions |
| Logging | Same levels, structured fields, and correlation-ID placement |
| API design | Consistent URL patterns, envelope format, and pagination |

If a convention is invisible from any single file but load-bearing for the system, document it. That is one of the highest-value uses of team documentation.

#### Code should be obvious

Obviousness lets a reader understand the code correctly without significant effort. Non-obvious code forces the reader to reconstruct the author's intent, and sometimes they reconstruct it incorrectly.

Sources of non-obviousness: event-driven code, where control flow is invisible in the source; generic containers with semantic meaning, such as a `Map<String, Object>` whose valid keys and value types live only in someone's head; code that violates expectations, such as `getUser()` that creates the user; and side effects in unexpected places, such as a getter that mutates state or a constructor that makes network calls.

Techniques: encode constraints in types (`NonEmptyList` instead of a list plus a comment); keep methods short enough that the flow is visible at once; use consistent patterns; name precisely; and write interface comments that set expectations before the reader reaches the implementation.

</details>

### Cluster 4 — Judgment: Trends and Performance

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Software trends | Evaluate each trend against complexity | Adopting a practice or pattern | Adopting it because it is recognizable |
| Design it twice | Compare two or three designs explicitly | Any non-trivial design decision | Producing two variants of the same idea |
| Performance | Measure, optimize the critical path, isolate it | A measured bottleneck exists | Micro-optimizing on intuition |

<details>
<summary>Reference tour — trends and performance (Chapters 19–20)</summary>

#### Object-oriented programming

OOP's most valuable contribution is information hiding: classes are a natural unit for hiding implementation behind an interface. Its greatest misuse is excessive inheritance and shallow classes. Inheritance creates tight coupling between superclass and subclass; classitis creates shallow modules everywhere.

Verdict: OOP is good when used for information hiding, and a complexity source when used to build class hierarchies for their own sake.

#### Agile development

Short iterations with continuous feedback manage requirements uncertainty well. The risk is a bias toward tactical programming — "we need to ship this sprint" — that accumulates complexity faster than the team pays it down.

Verdict: agile works when teams keep a strategic mindset inside sprints, and works poorly when velocity theater overrides design quality.

#### Unit tests

Tests catch regressions and enable refactoring. The risk is that test-driven development produces shallow, special-purpose designs, because the test drives toward the specific behavior needed rather than the most general abstraction.

Verdict: tests are essential; design should drive tests, not the reverse. Write tests after finding the right design, not to find it.

#### Design patterns

Patterns are a vocabulary for common solutions. The risk is cargo cult: applying a pattern because it is recognizable, not because it solves a complexity problem. Every pattern carries overhead — more classes, more indirection — and that overhead is worth paying only when it removes a real problem.

#### Getters and setters

Getters and setters are an almost universal anti-pattern in Ousterhout's view, for three reasons: they expose the internal representation and couple callers to it; they provide no abstraction, because the caller must understand the field to use the method; and they create shallow modules with many methods and no depth.

The alternative expresses operations, not data. Instead of `getBalance()` and `setBalance()`, provide `deposit(amount)`, `withdraw(amount)`, and `getBalance()`. The class can then change from a single decimal to a debit/credit ledger without changing the interface.

#### Microservices

Microservices trade one set of couplings for another.

| Reduces | Increases |
|---|---|
| Module coupling: services communicate through versioned APIs, not shared memory | Interface complexity: network APIs are harder to change than method signatures |
| Deployment coupling: services deploy independently | Operational complexity: distributed tracing, distributed transactions, service discovery |
| Team coupling: services have clear ownership | Testing complexity: integration testing across services is hard |

The implicit verdict: microservices can be the right tool, but they are often adopted before the system is complex enough to justify them. Premature decomposition creates shallow services full of pass-through calls, plus high coordination cost. Start with a well-modularized monolith and split when the benefits clearly outweigh the costs.

#### Designing for performance

The wrong approach: micro-optimize without measurement, adding low-level tricks that complicate code for gains that may be invisible in the overall system.

The right approach:

1. **Design at the architectural level.** Choose the right data structures, algorithms, and consistency model. These decisions matter roughly 1000x more than micro-optimizations.
2. **Build and measure before optimizing.** The bottleneck is almost never where intuition says it is.
3. **Optimize only the critical path.** Keep the rest clean.
4. **Isolate performance-sensitive code** in a module with a clean interface, so the optimization's complexity stays hidden.

**Fundamental performance decisions** are made at design time: cache results to avoid recomputation, reduce synchronization by designing for local state, choose data structures with the right access patterns, and use bulk operations instead of row-by-row processing. They change the structure and add little complexity.

**Tactical performance decisions** are made after measurement: loop unrolling, inlining hot functions, SIMD intrinsics, lock-free data structures. They add complexity and should be applied narrowly, documented extensively, and isolated in modules.

</details>

<details>
<summary>Reference tour — the complexity toolkit, FAANG-scale examples, and interview answers</summary>

#### The complexity reduction toolkit

| Problem | Symptom | Technique |
|---|---|---|
| Change amplification | Modifying one feature requires changes in 10 files | Deep modules, information hiding, eliminate pass-throughs |
| Cognitive load | Engineers cannot change code without understanding the whole system | Better abstraction, cleaner interfaces, obvious code |
| Unknown unknowns | Changes break things they should not touch | Reduce coupling, eliminate global state, write interface comments |
| Shallow modules | Many small classes with trivial implementations | Merge modules, pull complexity down, generalize |
| Information leakage | Internal representations exposed across boundaries | Redesign interfaces, hide data structures, use abstract types |
| Temporal coupling | Order of operations encoded in the caller | Pull sequencing into the module, use transactions |
| Exception complexity | Error handling overwhelms business logic | Define errors out of existence, mask, aggregate |
| Naming obscurity | Implementation must be read to understand a variable | Precise, semantic names at the right abstraction level |
| Comment deficit | Reasoning behind the design is invisible | Interface comments and implementation rationale |

#### Deep systems at FAANG scale

| System | Deep interface | Hidden complexity |
|---|---|---|
| Spanner | SQL queries and ACID transactions | Two-phase commit, TrueTime, Paxos replication |
| Dynamo/DynamoDB | `Get(key)` / `Put(key, value)` | Consistent hashing, vector clocks, sloppy quorum, anti-entropy |
| MapReduce | `map(k, v)` / `reduce(k, [v])` | Distributed execution, fault tolerance, data locality, shuffle |
| Kafka | Produce and consume with offsets | Log segmentation, ISR, leader election, replication, compaction |
| Kubernetes | Desired-state declarations in YAML | Reconciliation loops, scheduling, etcd, CRI, CNI |

These are the canonical deep modules at infrastructure scale. Their interfaces are learnable in hours; their implementations are careers.

#### Shallow anti-patterns at scale

| Anti-pattern | Symptom | Fix |
|---|---|---|
| Microservice per entity | 50 services, each wrapping a database table with CRUD endpoints | Consolidate around bounded contexts |
| God object | One class that knows everything | Identify cohesive sub-domains, extract deep modules |
| Anemic domain model | Domain objects with no behavior, all logic in services | Move behavior to the domain objects |
| Leaky repository | Repository exposes query-builder syntax to callers | Semantic query methods that hide the query language |
| Config explosion | A module with 20 configuration parameters | Introspect context; expose only essential parameters with defaults |

#### Interview answers from the book

**"How do you think about abstraction?"** Describe deep versus shallow modules. A good abstraction hides complexity proportional to the simplicity of its interface; the goal is to minimize the knowledge a caller needs. Unix I/O is the canonical example.

**"How do you approach code review?"** Use the complexity lens. Does this change amplify other changes? Does it add cognitive load? Does it create unknown unknowns? Review interface depth, information hiding, and whether names sit at the right abstraction level.

**"Tell me about a system you designed."** Frame the design by the complexity you were managing and how the module boundaries reduced it. What did each module hide? Which dependencies did you remove?

**"How do you handle technical debt?"** Separate strategic investment — comments, interfaces, pulling complexity down — from tactical shortcuts such as special-case flags, copy-paste, and shallow wrappers. Frame debt as accumulated complexity that compounds; even small increments are permanent.

**"How do you mentor junior engineers?"** Teach the strategic versus tactical distinction. Working code is not the goal; working code that is easy to change is. Use the deep-module framework to critique designs in review.

**"Walk me through your approach to a new design."** Design it twice. Identify the natural abstraction level of the domain. Write interface comments before implementation. Ask what the simplest interface is that covers all current use cases, then evaluate how much complexity it hides.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Complexity ledger | A design review needs a defensible reason to say no | The concern is correctness, not structure | Naming a symptom without naming the dependency behind it |
| Deep-module test | Designing or reviewing a public boundary | The module is a data holder with no behavior | Counting methods and calling a thin wrapper deep |
| Information-hiding audit | A change keeps rippling across modules | The shared knowledge is a real, stable domain concept | Hiding a format that callers must still parse |
| Pull-complexity-down check | A module exposes configuration or sequencing to callers | The caller genuinely holds knowledge the module lacks | Absorbing a policy decision that belongs to the product |
| Define-errors-out-of-existence | An error is a predictable, recoverable API outcome | The failure is environmental and must reach the caller | Swallowing a failure and returning a false success |
| Design it twice | The decision is expensive to reverse | The change is a one-line local edit | Producing two variants of the same framing |
| Comment-first design | The interface is new or contested | The code is throwaway or generated | Writing a comment that restates the signature |

### Choose the Module

> **Question:** A review offers four ways to expose a document-import feature. Which one is the deep module?

| Option | Choice |
|---|---|
| **A** | `DocumentImporter` with getters and setters for every parser field, so callers can configure each step |
| **B** | `DocumentImporter` that exposes `parse(File)` and `parse(Url)`, each delegating to a separate reader class |
| **C** | `DocumentImporter` that exposes `importDocument(source)`, hiding format detection, parsing, validation, and error mapping |
| **D** | `DocumentImporter` with 15 tuning parameters for buffer size, encoding, retry count, and validation rules |

<details>
<summary>Reveal the answer</summary>

**C.** One call hides format detection, parsing, validation, and error mapping behind a small interface; callers learn one operation and the implementation can change. A is a shallow data bag that leaks the parser's representation. B splits on input type and pushes the format decision to callers, which is the `FileReader`/`FileParser` leakage the book warns about. D is complexity pushback: every caller must now understand tuning knowledge the module should own.

</details>

## Apply It

**Answer skeleton:** name the complexity symptom → identify the cause → choose the technique → state what the change makes easier and what it costs.

### Scenario 1 — The 12-File Field

> **Predict:** A product manager asks for one new field on the checkout form. The estimate is 12 files across 4 services, and two of the edits are in code nobody on the team has touched. What do you do first?

<details>
<summary>Reveal the model answer</summary>

Treat the estimate as the finding, not the work. The 12-file change is change amplification, and the 4 services suggest a shared concept — the checkout schema — has leaked across boundaries.

Do not start with the field. Find where the checkout representation is owned. If no module owns it, the first change is to create one: a single schema or model with parsing and validation behind a narrow interface. Then make the field change through that interface. The field ships later than the naive estimate; the next field ships in one file.

If the deadline forbids the refactor, ship the field as a tactical change, record the dependency, and schedule the consolidation before the next field. Do not pretend the shortcut was free.

**What earns the point:** naming change amplification, locating the leaked decision, and stating the cost of both paths.

</details>

### Scenario 2 — The Reviewer's Vocabulary

> **Predict:** A senior engineer says in review, "This service layer feels pointless." The author replies that layered architecture is best practice. How do you turn the disagreement into a decision?

<details>
<summary>Reveal the model answer</summary>

Ask what the layer hides. The `UserService.findById` that forwards to `UserRepository.findById` is a pass-through method: same signature, same semantics, no abstraction. It exists because a diagram said there should be a service layer.

The decision rule is depth. If the layer adds authorization, caching, validation, or semantic logging, keep it and name the behavior it owns. If it only relays, merge it into the caller or the repository. "Layered architecture" is not a justification; it is a pattern whose cost must be paid by hidden complexity.

Record the outcome as a one-line design rule for the codebase so the next review does not relitigate it.

**What earns the point:** converting a taste argument into a depth test with a concrete disposition.

</details>

### Scenario 3 — The Deadline Argument

> **Predict:** A staff engineer proposes a two-week refactor of the ingestion module. The director says the roadmap cannot absorb two weeks and asks why the team cannot "just be more careful." What is the strongest answer?

<details>
<summary>Reveal the model answer</summary>

Do not argue for purity; price the status quo. Quantify the recurring cost: how many changes touched the module last quarter, how long each took, how many incidents traced to it, and what the 10–15% design premium would have bought.

Then shrink the proposal. Design it twice for the interface only, land it behind the existing API, and migrate one caller. A two-week refactor is hard to fund; a three-day interface change that removes one dependency per sprint is fundable. The strategic premium is per task, not a separate project.

If the director still declines, state the accepted risk and the trigger that reopens the decision — for example, a second incident in the same code path.

**What earns the point:** translating design investment into recurring cost and offering a smaller, reversible first step.

</details>

## The 45-Minute Defense

### Checkpoint 1 — The Definition

<details>
<summary>Why is complexity not the same as size, and why does the distinction matter in review?</summary>

A large system can be low-complexity and a small one high-complexity, because complexity is a property of the relationship between parts. The distinction matters because it blocks the wrong remedies: splitting a system into more pieces can add dependencies, and rewriting a small tangled module can preserve the tangle. The reviewer's question is what a change costs to understand and verify, not how many lines exist.

</details>

### Checkpoint 2 — Symptoms and Causes

<details>
<summary>A team says the codebase is complex. Which evidence would confirm it, and which cause would you investigate first?</summary>

Evidence is one of the three symptoms: a small change touching many files (change amplification), a change requiring knowledge of many subsystems (cognitive load), or a change that looks safe and breaks something unrelated (unknown unknowns). Then work back to the two causes. Repeated ripple across modules points to dependencies and leaked design decisions. A change that is safe only for the original author points to obscurity. The technique follows the cause; there is no generic "refactor".

</details>

### Checkpoint 3 — Depth

<details>
<summary>What makes a module deep, and what does classitis get wrong?</summary>

Depth is the ratio of hidden implementation complexity to interface size. Unix I/O is deep: five calls hide the I/O stack. A getter/setter class is shallow: the interface exposes exactly the representation. Classitis assumes small classes are easier to understand, but hundreds of tiny classes force callers to coordinate them, so the system's total complexity rises. The test is always how much a caller must know, not how many methods a class has.

</details>

### Checkpoint 4 — Errors and Obscurity

<details>
<summary>When should an error be designed out of existence, and when must it reach the caller?</summary>

Design it out when the error is a predictable outcome of the API and the module can absorb it: `upsert` removes "already exists", and `findUser` returning `Optional` removes "not found" as an exception. Let it reach the caller when the condition is environmental and the caller must choose a policy — a network timeout, a full disk, a permission failure. The split is programmer errors versus environmental errors. Masking and aggregation are for reducing handling points, not for hiding decisions the caller must make.

</details>

### Interview Simulator

#### Question 1 — How do you decide whether a module is well designed?

<details>
<summary>Model answer</summary>

I ask two questions. How much does a caller need to know to use it, and how much implementation complexity does that interface hide? A deep module has a small interface over a substantial implementation. Unix I/O is the reference: five system calls over the whole file-system stack. If the interface mirrors the implementation, the module is shallow and I look for a merge or a better abstraction. I also check what leaks: if callers must know the storage format or the ordering of calls, the module has pushed its complexity outward.

</details>

**What earns the point:** a ratio, not a definition, plus the leakage check.

#### Question 2 — A team wants to add a configuration flag for every edge case. What is your response?

<details>
<summary>Model answer</summary>

I treat configuration as complexity pushback. Each flag is knowledge the module refuses to own, multiplied by every deployment and every caller. I ask which values the module could determine from context and which genuinely vary by environment. The first group becomes defaults or introspection; the second becomes the minimum configuration, documented with units and valid ranges. If the flag count keeps growing, the module is not deep enough, and the fix is the interface rather than more configuration.

</details>

**What earns the point:** recognizing the flag as a design signal, not a feature request.

#### Question 3 — How do you handle error handling in a large codebase?

<details>
<summary>Model answer</summary>

I try to remove errors before handling them. Idempotent operations and optional returns delete whole exception classes. Where errors remain, I split programmer errors from environmental ones: assert or throw unchecked on the first, force handling with checked exceptions or `Result` on the second. Then I mask what the caller does not need to see, such as transient retries, and aggregate the rest at a boundary with one mapper. The metric I care about is how many handling paths a new caller must learn.

</details>

**What earns the point:** prevention first, then a classification rule, then aggregation.

#### Question 4 — Is strategic programming affordable under a deadline?

<details>
<summary>Model answer</summary>

The premium is per task and small: roughly 10–15% more time. The alternative is not free; it is a loan against future changes. I make the trade explicit by naming what the shortcut costs and when it will be repaid. I also shrink the investment: design the interface twice, write the comment first, and fix one dependency instead of launching a refactor. Under real survival pressure, as in an early startup, I keep a minimum threshold of design quality at module boundaries so the system stays changeable.

</details>

**What earns the point:** pricing both sides and shrinking the investment rather than abandoning it.

#### Question 5 — How do you teach this to engineers who equate working code with good code?

<details>
<summary>Model answer</summary>

I use their own recent change as the lesson. Ask how many files it touched, how long it took to understand, and what they had to ask someone else. Then show the same change in a module that hides its decisions. The strategic/tactical distinction lands when the cost is concrete and theirs. In review I name the technique, not the person: "this is a pass-through method", "this leaks the storage format". A shared vocabulary makes the coaching repeatable.

</details>

**What earns the point:** evidence from the engineer's own work plus a named technique.

### Decision Fork

> **Choose:** A payments team can ship a 3-day tactical patch now or spend 4 days designing the interface and then 3 hours on the change. The release is in one week. Which do you take?

<details>
<summary>Reveal the recommendation</summary>

Take the design path when the module is on a path the team will change again within the quarter. Four days now plus 3 hours beats 3 days now plus 3 days on each of the next three changes, and it avoids the unknown unknowns the patch would leave behind.

Take the tactical patch when the code is genuinely terminal — a one-off migration, a deprecated endpoint, a feature behind a kill switch that will be deleted — and record that judgment. The reversal condition is the second change to the same area: at that point the shortcut has become a pattern and the design debt is compounding.

</details>

### Spot the Mistake

> **Scenario:** A candidate proposes a "clean" design: a service layer that forwards every repository call, a DTO with getters and setters for every column, 15 configuration flags, and an exception for every failure mode. They call it layered, flexible, and explicit.

<details>
<summary>Reveal the errors</summary>

1. **Pass-through service layer.** Same signatures as the repository, no added behavior. Merge it or give it a real responsibility.
2. **Getter/setter DTO.** The interface exposes the representation, so callers couple to the schema and no abstraction is gained.
3. **Configuration explosion.** Fifteen flags push the module's decisions onto every caller and every environment.
4. **Exception per failure mode.** Callers must learn a taxonomy instead of using an idempotent or optional interface; most handlers will be untested.
5. **The label is doing the work.** "Layered", "flexible", and "explicit" describe intentions, not hidden complexity. Ask what each layer hides.

</details>

### Interviewer Interrupt

> **Interviewer:** "You keep saying 'reduce complexity.' Isn't some complexity essential to the problem?"

<details>
<summary>Model answer</summary>

Yes. Essential complexity belongs in the domain, not in the interface. The book's target is accidental complexity: dependencies and obscurity that the design adds on top of the problem. A deep module does not remove essential complexity; it hides it from callers who do not need it, while the module that owns the knowledge deals with it once. So the test is not "does complexity exist" but "who must carry it, and how many times".

</details>

### Teach-Back

> **Explain deep modules without using the word "interface".**

<details>
<summary>Model answer</summary>

A deep module is one where the surface a caller must learn is small and the work behind that surface is large. Unix I/O is the example: five calls to open, read, write, close, and seek, with the entire file-system, driver, caching, and permission stack behind them. The caller learns five verbs and gets the whole operating system. A shallow module is the reverse: the caller must learn nearly everything the module does, as with a class that exposes a getter and setter for each field. Depth is measured by how much a caller is spared, not by how much code the module contains.

</details>

### One-Minute Recall

<details>
<summary>Three symptoms, two causes, one premium, five calls, four excuses</summary>

Three symptoms: change amplification, cognitive load, unknown unknowns. Two causes: dependencies and obscurity. One premium: 10–15% more time per task, turning a 3-day change into a 3-hour change. Five calls: `open`, `read`, `write`, `close`, `lseek`. Four excuses: code documents itself, no time, comments go stale, comments are for bad code.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Splitting everything into small classes | Classitis: callers coordinate dozens of shallow modules and total complexity rises | Merge by hidden knowledge, not by line count |
| Treating depth as "few public methods" | A one-method wrapper around a repository is still shallow | Ask what the method hides, not how many exist |
| Hiding a format callers must parse | The decision leaks anyway, now with a misleading interface | Hide the representation, expose semantic operations |
| Using strategy as gold-plating | The 10–15% premium is spent perfecting an abstraction nobody needs | Time-box design to the decisions that are expensive to reverse |
| Defining away real errors | Failed writes return success and data is lost | Reserve error removal for predictable, recoverable outcomes |
| Writing comments that restate code | Comment volume rises and intent stays invisible | Comment the why, the invariant, and the rejected alternative |
| Adopting microservices early | Shallow services, pass-through APIs, and coordination cost | Start with a modular monolith; split on evidence |

## Flashcards

<details>
<summary>1. What is Ousterhout's definition of complexity?</summary>

Anything related to the structure of a software system that makes it hard to understand and modify. It is a property of the relationships between parts, not the size of the system.

</details>

<details>
<summary>2. What are the three symptoms of complexity?</summary>

Change amplification, cognitive load, and unknown unknowns. Unknown unknowns are the worst because they stay invisible until an incident exposes them.

</details>

<details>
<summary>3. What are the two causes of complexity?</summary>

Dependencies, where code cannot be understood or changed without understanding other code, and obscurity, where important information is not obvious from the code.

</details>

<details>
<summary>4. What is the difference between tactical and strategic programming?</summary>

Tactical programming takes the shortest path to working code and makes the system harder to change. Strategic programming invests in design so future changes are cheaper, at a cost of roughly 10–15% more time per task.

</details>

<details>
<summary>5. What is a deep module?</summary>

A module with a small interface over a large implementation. It hides substantial complexity from callers. Unix I/O, with five system calls over the kernel's I/O stack, is the canonical example.

</details>

<details>
<summary>6. What is a shallow module?</summary>

A module whose interface is nearly as complex as its implementation, so it hides little. A class with a getter and setter for every field is the archetype.

</details>

<details>
<summary>7. What is information leakage?</summary>

A design decision reflected in multiple modules, so changing it requires changing all of them. Temporal decomposition — splitting by when things happen — is a common cause.

</details>

<details>
<summary>8. What is a pass-through method?</summary>

A method that only delegates to another with the same or a nearly identical signature. It adds no abstraction and signals shallow layering unless it also adds validation, authorization, caching, or semantic logging.

</details>

<details>
<summary>9. What does "pull complexity downward" mean?</summary>

Absorb difficulty in the module instead of exposing it to callers. Configuration parameters are the opposite: each one pushes the module's knowledge onto every caller.

</details>

<details>
<summary>10. How do you define errors out of existence?</summary>

Redesign the interface so the error cannot occur. `upsertUser` removes "already exists"; `findUser` returning `Optional` removes "not found" as an exception.

</details>

<details>
<summary>11. When do you crash and when do you recover?</summary>

Crash or assert on programmer errors, such as invalid arguments, because they indicate bugs. Recover, with checked exceptions or `Result` types, on environmental errors such as timeouts and full disks.

</details>

<details>
<summary>12. Why write comments before the implementation?</summary>

The comment is a design tool: if you cannot state the function's contract in one clear sentence, the design is wrong. Writing it early also keeps it accurate and exposes an over-complex interface.

</details>

<details>
<summary>13. What is the test for appropriate generality?</summary>

What is the simplest interface that covers all my current use cases? If the answer is more general than the immediate case but short of a universal framework, the abstraction level is right.

</details>

<details>
<summary>14. What does "design it twice" mean at architecture scale?</summary>

Sketch the monolith before the microservices split, and the synchronous version before the event-driven one. The comparison reveals which dimensions actually matter for your constraints.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ A PHILOSOPHY OF SOFTWARE DESIGN — ONE SCREEN                          │
├──────────────────────────────────────────────────────────────────────┤
│ COMPLEXITY  Definition: structure that makes understanding and       │
│             modification hard. Not size.                             │
│             3 symptoms: change amplification · cognitive load ·      │
│             unknown unknowns (worst).                                │
│             2 causes: dependencies · obscurity.                      │
├──────────────────────────────────────────────────────────────────────┤
│ STANCE      Tactical: shortest path to tests; harder every day.      │
│             Strategic: 10–15% more time now → 3 days becomes 3 hours │
│             Tactical tornado ships fast by exporting complexity.     │
├──────────────────────────────────────────────────────────────────────┤
│ MODULES     Deep = small interface, large implementation.            │
│             Unix I/O: open · read · write · close · lseek.           │
│             Shallow = interface mirrors implementation (getters).    │
│             Hide decisions; pull complexity down; no config dumps.   │
│             Define errors out of existence; mask; aggregate.         │
├──────────────────────────────────────────────────────────────────────┤
│ OBSCURITY   Comments: the why, invariants, rejected alternatives.    │
│             Names: precise, consistent, abstraction-level correct.   │
│             Consistency: one concept, one name, one pattern.         │
├──────────────────────────────────────────────────────────────────────┤
│ JUDGMENT    Design it twice; compare on simplicity, depth,           │
│             performance, testability, changeability.                 │
│             Measure before optimizing; isolate the hot path.         │
│             Classitis, cargo-cult patterns, premature microservices  │
│             are the recurring failure modes.                         │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You review designs or code and need a shared vocabulary for "this feels wrong" | You need architecture styles and their trade-off ratings; read [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) |
| You mentor engineers and want a teachable model of design judgment | You need distributed-systems mechanics such as replication and consensus; read [DDIA](designing-data-intensive-applications-kleppmann.md) |
| You are preparing for an LLD round that probes abstraction and module boundaries | You want language-specific idioms; use the [Java](../../Development/best-practices/02-java-best-practices.md) or [Python](../../Development/best-practices/08-testing-strategy.md) references |

## Related

| Document | Connection |
|---|---|
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | Zoom out from modules to styles, characteristics, and architecture decisions |
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | Deep interfaces at infrastructure scale: storage engines, replication, derived views |
| [The Pragmatic Programmer](the-pragmatic-programmer-thomas-hunt.md) | Adjacent craft advice: DRY, tracer bullets, and deliberate practice |
| [Implementing Domain-Driven Design](implementing-domain-driven-design-vernon.md) | Bounded contexts and aggregates as a domain-level answer to module boundaries |
| [Software Architect Elevator](software-architect-elevator-hohpe.md) | Communicating design decisions across organizational levels |
| [SOLID principles](../../LLD/object-oriented/02-solid-principles.md) | The OOP vocabulary Ousterhout evaluates in Chapter 19 |
| [Code review process](../../Development/code-review/01-review-process.md) | The review workflow where the complexity lens is applied |
| [Service decomposition](../../Architecture/microservices/service-decomposition.md) | The architecture-scale version of the deep-versus-shallow boundary question |

## Confidence Check

- [ ] 1 — I recognize the three symptoms and two causes
- [ ] 2 — I can explain tactical versus strategic programming
- [ ] 3 — I can draw the complexity-to-deep-module model
- [ ] 4 — I can diagnose a shallow module and choose a technique
- [ ] 5 — I can defend a design investment under deadline pressure

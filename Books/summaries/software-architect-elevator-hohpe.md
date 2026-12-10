# The Software Architect Elevator

> **One-line tension.** The engineer who only sees the engine room never shapes direction. The architect who only sees the penthouse designs things that cannot be built. The value is the round trip.

**Book card:** Gregor Hohpe · O'Reilly, 2020 · Software architecture and technical leadership · **Tier B** · **60 sec / 10 min / 45 min**
**Best for:** Architecture and behavioral rounds on influence, technical strategy, org design, platform thinking, and cloud transformation.
**Skip if:** You need implementation-level architecture patterns; read [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) or [DDIA](designing-data-intensive-applications-kleppmann.md).
**Prerequisites:** [Technical vision](../../Leadership/principal-engineer-skills/01-technical-vision.md) · [Driving org-wide decisions](../../Leadership/principal-engineer-skills/04-driving-org-wide-decisions.md)

### Your Progress

- [ ] 60-second version
- [ ] The elevator model
- [ ] The four clusters
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the elevator metaphor, the three moves, and the five anchors |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Diagnose a coupling, org, or platform problem and choose a response |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend an architecture decision to both the penthouse and the engine room |

## The 60-Second Version

### The Problem the Book Answers

Architects are accountable for outcomes they do not control. Executives speak in risk and investment; engineers speak in latency and coupling. Most architecture fails at this boundary, not at the diagram.

### The Central Claim

**Architecture is the set of decisions that are hard to reverse and have a disproportionate impact on the system's properties.** The architect identifies, protects, and deliberately makes those decisions, and rides the elevator between business strategy and technical reality.

### The Mechanism in Three Moves

1. **Frame the delta.** Current state, target state, migration path; architecture is the gap.
2. **Encode guardrails.** Fitness functions, platforms, and ADRs enforce standards without a central review bottleneck.
3. **Design through Conway.** Match team structure to the target architecture, or the org rebuilds the old one.

### The Strongest Counterargument

The metaphor can flatter architects into believing translation is the whole job. Translation without delivery is commentary, and guardrails without judgment become bureaucracy. Hohpe's answer is the gardener model: stay engaged, keep decisions reversible, and measure the system's evolution, not the blueprint.

### One Sentence

Architecture is the delta between the system and the business need; the architect makes it real at both ends of the elevator.

> [!IMPORTANT]
> The central decision: optimise for decision quality and reversibility, not for being the person who makes every decision.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---|---|
| Floors | 4 | Penthouse, management, architecture, engine room — each speaks a different language. |
| Coupling types | 4 | Domain, temporal, implementation, deployment; blast radius rises in that order. |
| Strategy page | 5 fields, 3–5 bets | North star, current state, bets, guardrails, migration path. |
| Elevator ride test | 4 questions, 90 seconds | Can you explain it up, defend it down, delegate it, and reverse it? |
| 10× architect | 10 teams × 10× decisions | The multiplier is organisational, not individual. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Business strategy] -->|translates into| B[Target state]
    B -->|compared with| C[Current state]
    C -->|produces| D[Architecture delta]
    D -->|enforced by| E[Guardrails and fitness functions]
    E -->|executed by| F[Teams and platforms]
    F -.->|reports reality back| C

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B,C write
    class D,E storage
    class F read
```

The dotted edge is the return trip. An architect who only travels upward loses the reality that makes the strategy credible; one who only travels downward never changes the target.

## The 10-Minute Tour

Seventeen chapters cluster into four jobs: define the role, understand the mechanics, operate in the organisation, and lead the transformation.

| Chapters | Cluster | Question it answers |
|---|---|---|
| 1–3 | The role and the ride | What does an architect actually do? |
| 4–7 | Architecture mechanics | What is hard to change, and how do I protect it? |
| 8–11 | The architect in the org | How do I change the system through the organisation? |
| 12–17 | Strategy and transformation | How do I turn technology into business capability? |

### Cluster 1 — The Role and the Ride (Chapters 1–3)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| The elevator | Translate between penthouse, management, architecture, engine room | Any cross-level decision | Living on one floor and calling it focus |
| Architecture as delta | Current state, target state, migration path | Framing a past decision in an interview | A target state with no migration path |
| Decision latency | Create conditions for fast, good local decisions | The org waits for central answers | Becoming a approval queue |
| Optionality | Keep reversible options open; flag the irreversible | Choosing platforms or vendors | Endless deferral disguised as optionality |
| Problem framing | Reframe until the solution is obvious | The stated problem is a symptom | Jumping to a solution the org cannot adopt |

<details>
<summary>Reference detail — the floors, what architects do, and the mindset shifts</summary>

#### Architects in the modern enterprise

Most large enterprises have architects who write documents nobody reads, sit in committees, and are disconnected from engineering. The "penthouse architect" is high-level and strategy-focused but ignorant of technical reality. The "engine room engineer" has deep expertise but no visibility into business goals.

**The elevator metaphor.** Great architects travel freely between floors:

- **Penthouse (C-suite):** business strategy, investment decisions, risk tolerance, regulatory constraints.
- **Management floors:** programme delivery, OKRs, team capacity, cross-team dependencies.
- **Architecture floor:** cross-cutting concerns, technology standards, system decomposition.
- **Engine room (engineering teams):** implementation details, performance characteristics, operational reality.

The unique value is translation without loss of fidelity. "Just use microservices" looks simple from the penthouse and has profound engine-room consequences. "Our database is becoming a monolith bottleneck" is an engine-room observation with penthouse implications: revenue cannot scale without fixing it.

#### What architects do

1. **Define the target state** — where the system is going in 2–3 years.
2. **Describe the current state** — an honest assessment of where it actually is.
3. **Define the migration path** — how to get there without stopping the business.
4. **Set guardrails** — constraints that keep autonomous teams aligned without central control.
5. **Make reversibility first-class** — prefer decisions that can be undone; flag the irreversible explicitly.

**Architecture is the delta between current and target state.** In an interview: "Here was the current state. Here was the target state. Here was the gap. Here is how we closed it."

#### The architect's mindset

- **Individual to organisational impact.** The measure is not "what did I build?" but "what decisions did I enable, and what constraints improved the organisation's ability to build?"
- **Correctness to optionality.** The best decision is often not the "right" one but the one that keeps the most options open. Defer irreversible decisions as long as possible.
- **Solution to problem framing.** Many architects jump to solutions. The principal skill is reframing until the solution becomes obvious, or recognising that the stated problem is a symptom of a deeper structural issue.
- **Telescope and microscope.** The telescope sees industry trends, platform shifts, and competitive dynamics; the microscope sees coupling, operational pain, and debt. Neither alone is sufficient.

</details>

### Cluster 2 — Architecture Mechanics (Chapters 4–7)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Architecture definition | Decisions that are hard to reverse with disproportionate impact | Deciding what deserves architectural attention | Calling every decision architectural |
| Coupling analysis | Rank domain, temporal, implementation, deployment coupling | Reviewing a service boundary | Eliminating all coupling, including useful coupling |
| Cohesion | Related functionality lives together | Drawing bounded contexts | A distributed monolith with one database |
| Fitness functions | Automated tests for architectural properties | Enforcing standards across many teams | A gate nobody owns or can debug |
| Pattern selection | Choose by autonomy, consistency, and operational cost | Choosing monolith, microservices, events, or serverless | Choosing by fashion |

<details>
<summary>Reference detail — definition, properties, coupling, fitness functions, patterns</summary>

#### What is architecture?

**Architecture is the set of decisions that are hard to reverse and have a disproportionate impact on the system's properties.**

The definition is useful because it is not tied to an artefact — nobody can claim "we have no architecture document, so there is no architecture." It makes the job clear: identify, protect, and deliberately make the load-bearing decisions. It also explains why architecture matters: reversibility cost and blast radius.

| Property | Why it is architectural |
|---|---|
| Scalability | Hard to add later; requires fundamental decomposition choices |
| Security | Perimeter decisions, trust boundaries, data classification are hard to retrofit |
| Maintainability | Coupling, interface contracts, and dependency direction are set early |
| Deployability | Independent deploy depends on how services are structured |
| Observability | What you can measure is constrained by what you instrument at design time |

#### Coupling and cohesion

Coupling is the root cause of most architectural dysfunction. Ordered by blast radius:

| Coupling type | Description | Example | Risk |
|---|---|---|---|
| **Domain** | Service A must know Service B's domain model | Order service imports User entity | Medium — often unavoidable |
| **Temporal** | Service A only functions when Service B is running | Synchronous REST call | High — eliminates independent deployability |
| **Implementation** | Service A depends on Service B's internals | Direct database access | Critical — eliminates service boundaries |
| **Deployment** | Services must be deployed together | Shared library with mutable global state | High — kills team autonomy |

Every design is a negotiation between coupling (services talking) and cohesion (related functionality together). The goal is high cohesion within a bounded context and low coupling between bounded contexts.

At Amazon and Netflix scale, deployment coupling destroys team velocity. The two-pizza team model only works if teams can deploy independently. In a design interview, state which coupling the decomposition removes and which it introduces.

#### Fitness functions

Borrowed from evolutionary architecture, fitness functions are automated tests that verify architectural properties, not just functional correctness.

- **Dependency direction:** fail if any infrastructure layer imports from the domain layer.
- **Module coupling:** alarm when inter-module dependencies exceed a threshold.
- **API backward compatibility:** break the build if a public contract changes without a version bump.
- **Latency budget:** fail if P99 latency exceeds 200 ms.
- **Security surface:** scan for new public endpoints without authentication annotations.

Fitness functions operationalise guardrails. Instead of relying on review meetings, the standard lives in the build pipeline — which is how large organisations keep consistency across hundreds of teams without a central review board bottleneck. Google's test-and-production checks, Meta's trunk-based guardrails, and Amazon's Correction of Error process are examples of embedded checks at scale.

#### Architecture patterns

**Layered architecture**

- Use when: clear separation of data, business logic, and presentation; teams organised by technical function.
- Cost: promotes temporal coupling; changes often touch every layer.
- Context: still dominant in monoliths; problematic when scaling team autonomy.

**Microservices**

- Use when: independent deployability matters more than operational simplicity; teams map to services; domain boundaries are clear.
- Cost: network failures, eventual consistency, distributed transactions, observability overhead.
- Context: the default at Amazon and Netflix after 2010; the trade-off is developer autonomy versus operational complexity.

**Event-driven architecture**

- Use when: temporal decoupling is required; an audit trail is valuable; workflows span bounded contexts.
- Cost: eventual consistency, harder state reasoning, schema evolution becomes a deployment problem.
- Context: LinkedIn (Kafka), Uber (choreography-based ride lifecycle), Stripe (idempotent event processing).

**Serverless**

- Use when: bursty, unpredictable workloads; operational simplicity beats performance tuning; per-invocation cost fits.
- Cost: vendor lock-in, cold starts, stateless constraints, debugging difficulty.
- Context: used for event-driven glue; rarely the primary compute model for core services.

| Pattern | Team size | Operational complexity | Independent deploy | When to avoid |
|---|---|---|---|---|
| Monolith | 1–15 | Low | No | Teams beyond 15; components with different scaling needs |
| Microservices | 2–8 per service | High | Yes | Unclear domain boundaries; team under 10 total |
| Event-driven | Any | Medium-high | Yes | Strong consistency required; synchronous responses needed |
| Serverless | 1–5 | Very low | Yes | Latency-sensitive or stateful workloads |

</details>

### Cluster 3 — The Architect in the Organisation (Chapters 8–11)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Conway's Law | System structure mirrors communication structure | Any reorganisation or decomposition | Drawing a target org that cannot communicate |
| Inverse Conway | Structure teams to match the desired architecture | Changing architecture at scale | Reorg without a technical target |
| Architect as gardener | Tend the system continuously; RFCs and guardrails are the artefacts | Long-lived systems | The blueprint-and-handoff model |
| Stakeholder mapping | Sponsors, peers, consumers, detractors, each with a language | Funding or adoption is at risk | One deck for every audience |
| Communication stack | Diagrams, ADRs, RFCs, reference implementations, reviews | Decisions must travel without you | A review board as the only channel |

<details>
<summary>Reference detail — Conway, Team Topologies, gardener, stakeholders, C4, ADRs</summary>

#### Conway's Law

"Any organisation that designs a system will produce a design whose structure is a mirror image of the organisation's communication structure."

You cannot change the architecture without changing, or working around, the org structure. An architect who ignores Conway's Law spends years fighting the organisation in every review.

**Inverse Conway Manoeuvre:** deliberately structure teams to match the desired architecture. Two loosely coupled services need two loosely coupled teams with a clean interface contract.

| Team type | Role | Coupling pattern |
|---|---|---|
| Stream-aligned | Owns an end-to-end product slice | Minimal dependencies on other teams |
| Platform | Provides self-service infrastructure | Well-defined APIs; no ad hoc requests |
| Enabling | Temporary skill transfer | Time-boxed engagement |
| Complicated subsystem | Owns a deep technical domain | Clear interface; avoid proliferation |

Amazon's two-pizza team rule is an inverse Conway manoeuvre at company scale. AWS services have clean APIs partly because the teams owning them are structured to be independent.

#### Architect as gardener

A building architect designs a structure, hands over blueprints, and the building is built once. A software architect is a gardener: the system grows, constraints change, weeds accumulate, and it needs continuous tending without stopping it from bearing fruit.

| Construction architect | Gardener architect |
|---|---|
| Designs upfront, then hands off | Designs iteratively, remains engaged |
| Blueprint is the artefact | RFC, guardrails, standards are artefacts |
| Success = building matches blueprint | Success = system evolves in the right direction |
| External to the building process | Embedded in the engineering community |
| Irreversible decisions dominant | Reversibility is first-class |

Primary artefacts:

1. **ADRs** — explain why decisions were made.
2. **Fitness functions** — automated enforcement of architectural properties.
3. **Reference implementations** — working code that demonstrates the pattern.
4. **Engineering standards** — guardrails teams can self-apply.

#### Stakeholder management

The best architecture that cannot be funded, staffed, or approved is worthless. Architects operate as technical diplomats.

- **Sponsors** (executives who fund the work): business risk, cost, competitive positioning, time to market. Never open with technology.
- **Peers** (engineering and product managers): delivery timelines, team autonomy, operational burden.
- **Consumers** (teams using the architecture): developer experience, migration effort, what changes for them.
- **Detractors:** understand their incentives; usually territorial or risk-averse; address with data and low-risk pilots.

**The "it depends" trap.** When asked for a recommendation, "it depends" is the answer of someone who has not done the architecture work. Resolve the trade-offs for the specific constraints and make a recommendation. Qualifying it is fine; hiding behind it is not.

Amazon's "disagree and commit" is the stakeholder equivalent: voice concerns, then commit fully once the decision is made. Holding a strong technical position *and* committing to a different decision is the maturity marker.

#### Communicating architecture

Most architecture work fails at communication, not design.

1. **Diagrams** — C4, Mermaid, sequence diagrams for shared understanding.
2. **ADRs** — written decisions with context and trade-offs; institutional memory.
3. **RFCs** — proposals that drive alignment before implementation.
4. **Reference implementations** — working code that reduces interpretation ambiguity.
5. **Architecture reviews** — synchronous alignment; expensive, use sparingly.

**C4 model:**

- **Context:** the system in its environment — users and integrations.
- **Containers:** major runtime units — services, databases, queues, web apps.
- **Components:** internal structure of a container.
- **Code:** class diagrams and data models, only when the detail matters to the decision.

**Writing that lands:** lead with the recommendation, not the analysis; state the problem before the solution; make trade-offs explicit; keep it short — length is a smell that the thinking is incomplete.

</details>

### Cluster 4 — Strategy and Transformation (Chapters 12–17)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Cost centre versus value driver | Architecture follows the company's view of IT | Framing any transformation | Calling everything strategic |
| One-speed IT | Stable and fast in the same operating model | Someone proposes bimodal IT | A "fast lane" that shares the slow lane's data |
| Platform thinking | Self-service, golden paths, escape hatches | Many teams repeat the same work | A platform that is a ticket queue |
| Cloud operating model | Provision on demand, IaC, you build it you run it | Cloud migration | Lift-and-shift counted as transformation |
| Technical strategy | Capability choices over a multi-year horizon | Planning beyond one quarter | A list of technologies |
| Influence without authority | Credibility, relationships, artefacts, reference code, forums | You own outcomes but not reports | Relying on title or escalation |

<details>
<summary>Reference detail — cost centre, platforms, cloud, strategy, influence, curriculum</summary>

#### IT as cost centre versus value driver

| Cost centre IT | Value driver IT |
|---|---|
| Architecture optimises for TCO reduction | Architecture optimises for speed of innovation |
| Outsourcing and standardisation dominate | Build versus buy decided by strategic differentiation |
| Architects are procurement advisors | Architects are product strategy partners |
| Success = reduced headcount, lower infrastructure cost | Success = faster time to market, new revenue streams |
| Technology follows process | Technology enables new business models |

**The bimodal trap.** Gartner's bimodal IT (Mode 1 stable, Mode 2 fast) creates two-speed organisations where the fast layer is constrained by the slow layer because they share data, infrastructure, and customers. The goal is one-speed IT that is both stable and fast.

#### Platform thinking

| Model | Governance | Consumer | When to use |
|---|---|---|---|
| Shared service | Central team owns; all teams consume | Must use | Regulatory or compliance requirements; genuine monopoly |
| Platform | Central team enables; teams opt in | Should use, can bypass | Reduce cognitive load; platform must beat DIY |
| Product | Decentralised; teams build their own | Teams decide | Highest autonomy; risk of fragmentation |

The platform failure mode is building for the platform team instead of its consumers. A platform that requires a JIRA ticket and a 3-week lead time is a shared service with extra steps. Real platforms:

- Offer self-service APIs and CLIs.
- Have clear SLAs.
- Provide golden paths with escape hatches.
- Are measured by consumer adoption, not platform output.

**Inner source:** platform code is open to contributions from consuming teams, with the platform team as maintainer. This resolves the bottleneck failure mode. Amazon's internal API mandate — every team exposes APIs as if external — is the canonical example, and the origin of AWS's breadth.

#### Cloud architecture strategy

Cloud is an operating model change, not an infrastructure change.

| Traditional IT | Cloud operating model |
|---|---|
| Plan capacity → provision → operate | Provision on demand → pay per use |
| Infrastructure = capital expense | Infrastructure = operational expense |
| Change management = risky, infrequent | Change = safe, frequent, expected |
| Architecture = document | Architecture = code (IaC) |
| Mean time to provision: weeks | Mean time to provision: minutes |
| Operations = separate team | You build it, you run it |

**Lift-and-shift is not transformation.** Moving VMs to EC2 changes the billing model, not the operating model. True transformation means:

1. Decomposing monoliths into independently deployable units.
2. Using managed services to reduce undifferentiated heavy lifting.
3. Adopting event-driven, asynchronous patterns for resilience.
4. Treating infrastructure as code.
5. Measuring cost per unit of business value.

**Anti-patterns:**

- **Pets versus cattle:** treating cloud instances as named, manually maintained, irreplaceable servers instead of immutable, auto-scaled, expendable capacity.
- **Repatriation after cost shock:** moving to cloud without understanding the cost model, then moving back when bills arrive. Prevent with FinOps, cost-allocation tags, and reserved instances for baseline.
- **Shadow IT:** teams spin up resources outside governance; security and cost visibility collapse. Prevent with an account-per-team model and guardrails, not central approval.

#### Technical strategy

**Technical strategy is the set of deliberate choices about which technical capabilities to build, buy, or standardise in order to achieve business objectives over a multi-year horizon.** It is about capability outcomes, not specific technologies, frameworks, or vendors.

**Strategy on a page:**

1. **North star:** where are we going in 3 years?
2. **Current state:** capabilities, constraints, debt.
3. **Strategic bets:** 3–5 areas of investment to close the gap.
4. **Guardrails:** what we will not do; anti-goals matter as much as goals.
5. **Migration path:** sequencing the bets to manage dependencies.

**Principles versus rules.** Principles are durable; rules are brittle. "Prefer managed services for non-differentiating infrastructure" is a principle. "Always use RDS" is a rule that will be wrong at the edges and breed workaround culture.

Amazon's Working Backwards process and Google's OKR cascade are ways of operationalising strategy at team level. Show that you can operate at both the principle and execution levels.

#### Influence without authority

The architect is responsible for outcomes they do not control; the teams building the system are not direct reports.

1. **Technical credibility.** Be visibly competent. You do not need to be the best coder, but you must be able to dig in when it matters.
2. **Relationships across teams.** Your network of technical leads is your primary asset. Understand their problems before bringing solutions.
3. **Written artefacts.** RFCs, ADRs, and design docs propagate thinking beyond your calendar. Your impact-to-calendar ratio is determined largely by how well you write.
4. **Reference implementations.** Working code that demonstrates the pattern is worth 10× a document describing it. Build the first example; let others copy it.
5. **Forums and guilds.** Create the space for cross-team architectural conversation. A guild or informal principal forum is often more effective than a heavyweight review board.

**The "no" problem.** Be explicit about the cost of the no: what would have to be true for you to say yes? Frame blocking as "this does not meet the bar because X, Y, Z; here is what would close the gap." That keeps the conversation productive rather than territorial.

#### The architect's curriculum

Technical foundations: distributed systems (consistency, consensus, failure modes); networking (TCP/IP, HTTP/2, DNS, L4/L7 load balancing); storage (relational, key-value, time-series, document, search); security (threat modelling, zero trust, OAuth/OIDC, secrets); observability (structured logging, tracing, metrics, alerting).

Higher-order skills that distinguish principal from senior: systems thinking (second-order effects), trade-off analysis (holding multiple valid approaches), technical writing, economic reasoning (build/buy/integrate, TCO, opportunity cost), and org design (Conway, team topologies).

**The 10× architect myth.** Hohpe rejects the 10× individual architect. 10× happens when an architect enables 10 teams to make 10× better decisions. The multiplier is organisational.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Architecture definition | Deciding what deserves architectural review | Everything is treated as architectural | Analysis paralysis on reversible choices |
| Coupling table | Reviewing a service boundary | The boundary is inside one process | Removing useful coupling and adding a network hop |
| Fitness functions | Enforcing standards across many teams | The check cannot be owned or debugged | A red build nobody understands |
| Strategy on a page | Planning beyond one quarter | The horizon is one sprint | A strategy with no guardrails or sequencing |
| Elevator ride test | Before presenting a decision | The decision is trivial and reversible | Using the test as a substitute for the work |
| Platform model | Choosing governance for shared capability | A genuine one-off tool | A platform that is a ticket queue |
| Stakeholder map | Funding or adoption is at risk | There is one decision-maker and one user | One message for every audience |

### Choose the Pattern

> **Question:** A 12-person product team owns a domain with unclear boundaries, needs independent deploys, and has no platform team. Which default is most defensible?

| Option | Choice |
|---|---|
| **A** | Microservices per bounded context, 2–8 people per service |
| **B** | A modular monolith with clear internal boundaries and a path to extraction |
| **C** | Event-driven architecture for every workflow |
| **D** | Serverless for all compute |

<details>
<summary>Reveal the answer</summary>

**B.** With 12 people total, the microservices table says avoid the pattern below 10 people per service and when boundaries are unclear; four services would leave each team too small and the boundaries speculative. A modular monolith preserves cohesion, keeps deployment simple, and lets the boundaries prove themselves before extraction. Event-driven is a coupling decision, not a default, and serverless is a poor fit for latency-sensitive core workloads.

</details>

<details>
<summary>Strategy on a page — template and ADR format</summary>

**Strategy on a page:**

```text
1. North star        Where are we in 3 years?
2. Current state     Capabilities, constraints, debt
3. Strategic bets    3–5 investments that close the gap
4. Guardrails        What we will not do
5. Migration path    Sequence, dependencies, review points
```

**ADR template:**

```text
# ADR-[number]: [Title]

Status: [Proposed | Accepted | Deprecated | Superseded]
Date: [YYYY-MM-DD]

## Context
What situation, constraint, or opportunity drove this decision?

## Decision
What did we decide? Be direct.

## Consequences
What becomes easier? What becomes harder? What are we ruling out?

## Alternatives Considered
What else did we evaluate, and why did we not choose it?

## Review Date
When should this decision be re-evaluated?
```

**Audience mapping:**

| Audience | Language | Artefact | Goal |
|---|---|---|---|
| C-suite | Business risk, ROI, competitive | 1-page executive brief | Funding and sponsorship |
| Engineering management | Delivery risk, team impact | Programme-level ADR | Alignment and resource |
| Senior engineers | Trade-offs, technical detail | RFC with diagrams | Technical buy-in |
| All engineers | Standards, patterns | Runbook, reference implementation | Consistent execution |

</details>

## Apply It

**Answer skeleton:** current state → target state → delta → coupling or capability choice → guardrail → migration path.

### Scenario 1 — The Lift-and-Shift Mandate

> **Predict:** A CFO approves a cloud migration to cut infrastructure cost by 30%. The plan is to move 400 VMs to EC2 unchanged. What does Hohpe say will happen, and what counter-proposal do you make?

<details>
<summary>Reveal the model answer</summary>

The billing model changes; the operating model does not. Provisioning still takes weeks of tickets, change is still risky and infrequent, and cost per unit of business value is still invisible. The likely outcome is a cost shock followed by repatriation, because lift-and-shift often raises run cost before optimisation.

Counter-proposal: separate the migration into waves. Move low-risk workloads first, tag cost per team and per service, adopt infrastructure as code, and decompose the two or three monoliths that block independent delivery. Use managed services for non-differentiating infrastructure. Set a guardrail: no new self-managed capability without an explicit exception. Measure cost per transaction, not total cloud spend.

**What earns the point:** naming the operating-model gap and a sequenced migration, not just "use managed services."

</details>

### Scenario 2 — The Team That Blocks the Standard

> **Predict:** You own the org-wide API standard. One team refuses to adopt it, citing a hard deadline. Escalation would work. What is the Hohpe move, and what would make escalation correct?

<details>
<summary>Reveal the model answer</summary>

Start with the influence model: technical credibility, relationship, written artefact, reference implementation, forum. Understand their incentive before labelling them a detractor. Offer a golden path with an escape hatch: adopt the standard for new endpoints, keep the deadline, and document the exception with a review date. A working reference implementation is worth more than another review meeting.

Escalation is correct when the standard is a security, safety, or regulatory requirement with a hard deadline, or when the exception creates deployment coupling that damages other teams. Even then, explain the constraint and let the team shape the implementation.

**What earns the point:** diagnosis before escalation, plus the condition that reverses the recommendation.

</details>

### Scenario 3 — The Three-Week Platform Onboarding

> **Predict:** A platform team requires a JIRA ticket and a three-week lead time to onboard a service. Adoption is falling and teams are building their own tools. What is the diagnosis and the fix?

<details>
<summary>Reveal the model answer</summary>

It is a shared service with extra steps, not a platform. The platform is optimised for the platform team's output, not consumer adoption. The fix is a product mindset: self-service APIs or CLIs, clear SLAs, golden paths with escape hatches, and adoption as the primary metric. Add inner source so consuming teams can contribute fixes, with the platform team as maintainer. If the capability is genuinely regulatory, keep it a shared service and say so.

**What earns the point:** naming the platform-versus-shared-service distinction and the adoption metric.

</details>

<details>
<summary>Behavioural and system-design interview mappings</summary>

| Question | Hohpe concept |
|---|---|
| Influence without authority | Architect as broker, gardener, and connector |
| Driving org-wide technical change | Architecture as the delta from current to target state |
| Handling tech debt at scale | Fitness functions, coupling, and debt framing |
| Communicating to executives | Penthouse floor: translating technology into business risk |
| Defining technical strategy | The architect as telescope and microscope |

**Behavioral answers:**

- **"Tell me about a time you influenced a significant technical decision."** Describe the engine-room reality, the penthouse framing, and the return trip through management to execution. Quantify the impact.
- **"How do you handle disagreement with engineering leadership?"** Use the gardener model: set guardrails, prioritise reversibility, document the trade-offs in an ADR, commit to the decision, and set a review trigger.
- **"Describe your approach to technical strategy."** North star → current state → strategic bets → guardrails → migration path, grounded in numbers and timelines.
- **"How do you enforce standards without a bottleneck?"** Fitness functions, platform thinking with golden paths, and inner source. Describe the move from manual review to automated enforcement.

**System-design answers:**

- **Decomposition:** state which coupling the design removes and which it introduces.
- **Platform choices:** name the consumers, the self-service API, the SLA, and the escape hatch.
- **Cloud:** distinguish lift-and-shift from transformation; reason about the cost model.
- **Standards:** use fitness functions in CI/CD rather than a review board.

</details>

<details>
<summary>Quotes worth keeping</summary>

> "The architect's job is not to make all the decisions, but to create the conditions under which good decisions can be made — and bad decisions are surfaced quickly."

> "Conway's Law is not something you can architect around. It is something you architect *through*."

> "A complex system that works evolved from a simple system that worked. A complex system that was designed from scratch never works."

> "Technical debt is like financial debt — a small amount is fine, sometimes even smart. You have to pay interest on it, though. What kills companies is when the interest rate exceeds the principal."

> "The value of an architect is not in the designs they create — it's in the decisions they prevent."

> "Architects should be measured not by the size of their diagrams but by the number of decisions they made irreversible, and whether those were the right ones."

</details>

## The 45-Minute Defense

### Checkpoint 1 — Coupling

<details>
<summary>Why is deployment coupling worse than domain coupling?</summary>

Domain coupling means one service must know another's model, which is often unavoidable and can be managed with a published contract. Deployment coupling means services cannot ship independently — a shared library with mutable global state forces coordinated releases, which destroys team autonomy and makes every change a multi-team event. It sits high on the blast-radius scale because it converts a technical boundary into an organisational bottleneck.

</details>

### Checkpoint 2 — The Elevator Ride Test

<details>
<summary>What are the four questions, and what does a "no" tell you?</summary>

Can you explain it in 90 seconds to an executive? Can you defend every trade-off to a skeptical senior engineer? Is it implementable by a team without you in the room? Can it be reversed if the context changes?

A "no" identifies unfinished work: the business case, the technical argument, the autonomy of the design, or the reversibility. Any no means the architecture work is not done.

</details>

### Interview Simulator

#### Question 1 — How do you drive a major architectural change?

<details>
<summary>Model answer</summary>

I frame it as a delta: an honest current state, a target state tied to a business outcome, and a migration path that does not stop the business. I set guardrails — fitness functions, reference implementations, and an ADR — so teams can move without waiting for me. I use the inverse Conway manoeuvre where the org structure would otherwise rebuild the old architecture. And I keep the first irreversible decision explicit, with a review date.

</details>

**What earns the point:** delta framing, guardrails, and the organisational constraint.

#### Question 2 — How do you communicate a trade-off to a non-technical executive?

<details>
<summary>Model answer</summary>

I start with the business consequence, not the technology: what risk we carry, what it costs, and what changes if we act. One page, recommendation first, with the option we rejected and why. I keep the technical detail available in an ADR for the engineers, but I do not open with it. If I cannot explain the decision in 90 seconds, the architecture work is not finished.

</details>

**What earns the point:** recommendation first, business language, and a defined depth for the technical audience.

#### Question 3 — How do you enforce standards across many teams without a bottleneck?

<details>
<summary>Model answer</summary>

I move the standard into the pipeline. Dependency-direction checks, API compatibility checks, latency budgets, and security scans run as fitness functions, so teams get feedback without a review queue. I provide a reference implementation and a golden path so the compliant option is the easy option, with an escape hatch and a documented exception. I measure adoption, not review volume.

</details>

**What earns the point:** automated enforcement, a paved road, and an explicit escape hatch.

### Spot the Mistake

> **Scenario:** A candidate answers every architecture question with "it depends," designs a target state with no migration path, and says Conway's Law can be handled by sending the org chart to the architects.

<details>
<summary>Reveal the errors</summary>

1. **"It depends" without a recommendation:** the interviewer hears that the trade-off work was not done.
2. **No migration path:** architecture is the delta; a target without sequencing is a diagram, not a strategy.
3. **Conway reversed:** the org structure shapes the system. Sending the chart to architects does not change communication paths; the inverse Conway manoeuvre changes teams deliberately.
4. **Missing guardrails:** no fitness functions, reference implementation, or ADR means the decision will not survive the architect leaving the room.

</details>

### Teach-Back

> **Explain Conway's Law and the inverse Conway manoeuvre without notes.**

<details>
<summary>Model answer</summary>

Conway's Law says a system's design mirrors the communication structure of the organisation that built it. If two teams must coordinate every change, the services they own will be coupled, no matter what the diagram says. The inverse Conway manoeuvre uses that causality deliberately: decide the architecture you want, then structure teams and interfaces so their communication paths match it. Two loosely coupled services need two loosely coupled teams with a clean contract. The trap is reorganising without a technical target, which just produces a new org chart and the same system.

</details>

### One-Minute Recall

<details>
<summary>Five anchors and the elevator test</summary>

4 floors · 4 coupling types · 5-field strategy page with 3–5 bets · 4 elevator questions in 90 seconds · 10× comes from 10 teams making 10× better decisions. Elevator test: explain up, defend down, delegate without you, reverse if context changes.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Living only in the penthouse | Designs that ignore operational reality and cannot be built | Spend time in the engine room; prototype and review code |
| Living only in the engine room | Deep fixes with no business sponsorship or direction | Translate technical pain into business risk |
| Blueprint-and-handoff architecture | The system evolves away from the document; nobody owns the gap | Gardener model: RFCs, guardrails, reference implementations |
| "It depends" without a recommendation | The decision stalls or is made by someone with less context | Resolve the trade-off for the constraints and recommend |
| Lift-and-shift called transformation | Cloud bill rises, operating model unchanged | Change decomposition, IaC, managed services, and cost metrics |
| Platform run as a ticket queue | Teams bypass it and build their own tools | Self-service, SLAs, golden paths, adoption metric |
| Bimodal IT | The fast layer is constrained by the shared slow layer | One-speed IT with automated guardrails |
| Fitness functions nobody owns | Red builds are ignored; standards lose credibility | Assign ownership, make failures explainable, and start with a few |
| Pets in the cloud | Manual, named, irreplaceable instances defeat elasticity | Immutable images, auto-scaling, cattle discipline |
| Shadow IT | Cost and security visibility collapse | Account-per-team with guardrails, not central approval |

## Flashcards

<details>
<summary>1. What is Hohpe's definition of architecture?</summary>

The set of decisions that are hard to reverse and have a disproportionate impact on the system's properties.

</details>

<details>
<summary>2. What are the four floors of the elevator?</summary>

Penthouse (C-suite), management, architecture, and engine room (engineering teams).

</details>

<details>
<summary>3. What are the four coupling types, ordered by blast radius?</summary>

Domain (medium), temporal (high), implementation (critical), deployment (high). Domain is often unavoidable; the others usually deserve removal.

</details>

<details>
<summary>4. What is a fitness function?</summary>

An automated test for an architectural property — dependency direction, API compatibility, latency budget, or security surface — run in the pipeline instead of a review board.

</details>

<details>
<summary>5. What is the inverse Conway manoeuvre?</summary>

Structure teams to match the desired architecture, so communication paths produce the system you want instead of the one you have.

</details>

<details>
<summary>6. What are the five parts of strategy on a page?</summary>

North star, current state, 3–5 strategic bets, guardrails, and migration path.

</details>

<details>
<summary>7. What are the four elevator ride test questions?</summary>

Explain in 90 seconds to an executive; defend every trade-off to a senior engineer; implementable without you in the room; reversible if context changes.

</details>

<details>
<summary>8. Platform versus shared service?</summary>

A shared service is mandatory, centrally owned, and consumed by all. A platform is opt-in, self-service, has an SLA and golden paths, and is measured by adoption.

</details>

<details>
<summary>9. Why is lift-and-shift not cloud transformation?</summary>

It changes the billing model but not the operating model. Transformation changes decomposition, managed services, IaC, event-driven resilience, and cost per unit of value.

</details>

<details>
<summary>10. What does the 10× architect mean?</summary>

Not a 10× individual. 10× happens when an architect enables 10 teams to make 10× better decisions; the multiplier is organisational.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ THE SOFTWARE ARCHITECT ELEVATOR — THE ONE-SCREEN MODEL               │
├──────────────────────────────────────────────────────────────────────┤
│ DEFINITION  Hard-to-reverse decisions with disproportionate impact   │
│ 4 FLOORS    Penthouse · Management · Architecture · Engine room      │
│ 3 MOVES     Frame the delta → encode guardrails → design via Conway  │
├──────────────────────────────────────────────────────────────────────┤
│ COUPLING    Domain (medium) · Temporal (high)                        │
│             Implementation (critical) · Deployment (high)            │
│             Goal: high cohesion inside, low coupling between         │
├──────────────────────────────────────────────────────────────────────┤
│ ORGANISATION Conway: structure mirrors communication                 │
│             Inverse Conway: structure teams for the target           │
│             Gardener: RFCs, ADRs, fitness functions, reference code  │
│             Stakeholders: sponsors, peers, consumers, detractors     │
├──────────────────────────────────────────────────────────────────────┤
│ STRATEGY    North star → current state → 3–5 bets → guardrails →     │
│             migration path. Principles beat rules.                   │
│             Platform: self-service, SLA, golden path, adoption metric│
│             Cloud: operating model, not data-centre relocation       │
├──────────────────────────────────────────────────────────────────────┤
│ TEST        90 sec to an exec · defend every trade-off down          │
│             implementable without you · reversible if context changes│
│             10× = 10 teams making 10× better decisions               │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing behavioral rounds on influence, strategy, or org-wide change | You need implementation-level system design; read [DDIA](designing-data-intensive-applications-kleppmann.md) |
| You own an architecture standard and need adoption without a review board | You want a pattern catalog; read [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) |
| You are moving from deep technical work into principal-level scope | You need messaging patterns; read [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) |

## Related

| Book | Connection |
|---|---|
| [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | Hohpe's messaging catalog; the engine-room companion |
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | Architecture characteristics and style trade-offs |
| [Implementing Domain-Driven Design](implementing-domain-driven-design-vernon.md) | Bounded contexts, the main tool for service decomposition |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | Scope, influence, and organisational awareness at staff level |
| [Monolith versus microservices](../../HLD/trade-offs/monolith-vs-microservices.md) | The decomposition trade-off in interview form |
| [Service decomposition](../../Architecture/microservices/service-decomposition.md) | Coupling and boundary mechanics in practice |
| [Driving org-wide decisions](../../Leadership/principal-engineer-skills/04-driving-org-wide-decisions.md) | The applied playbook for the influence chapter |
| [Technical vision](../../Leadership/principal-engineer-skills/01-technical-vision.md) | Turning the north star into a funded direction |

## Confidence Check

- [ ] 1 — I recognize the elevator metaphor and the four floors
- [ ] 2 — I can explain architecture as the delta and the four coupling types
- [ ] 3 — I can draw the strategy-to-migration model
- [ ] 4 — I can apply the elevator test to a real decision
- [ ] 5 — I can defend the platform and Conway trade-offs under follow-ups

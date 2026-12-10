# The Staff Engineer's Path

> **One-line thesis.** The staff engineer's job is not more senior work; it is the work nobody else has the time, context, or mandate to do.

**Book card:** Tanya Reilly · O'Reilly, 2022 · Technical leadership · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** Staff and principal IC loops, scope and influence rounds, promotion packets, and the first 90 days in a staff role.
**Skip if:** You are choosing between the management and IC tracks and want the mechanics of managing people; read [The Manager's Path](the-managers-path-fournier.md) first.
**Prerequisites:** [Staff Engineer (Larson)](staff-engineer-larson.md) · [Influence](influence-cialdini.md) · [Principal engineer scope](../../Leadership/principal-engineer-skills/05-principal-engineer-scope.md)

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
| 60 sec | [The 60-second version](#the-60-second-version) | State the mandate, the three maps, and the leverage test |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Choose the work, the map, and the influence level for your situation |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend scope, strategy, and influence answers under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

Promotion to staff changes the job without changing the description. The work that earned it — visible output, deep expertise, delivery — no longer matters most. The highest-impact work is invisible by design: a prevented bad decision, two teams aligned before building conflicting systems. Nobody manages your time, and the problems worth solving cross boundaries.

### The Central Claim

A staff engineer is the technical adult for problems the organisation cannot otherwise solve. The role is direction, ambiguity, and organisational capability.

### The Mechanism in Three Moves

1. **Map the organisation.** Locator for your team, topographical for power and fault lines, treasure for the 2–3 year direction.
2. **Spend finite time on work only you can do.** Audit reactive, proactive, and org time. Apply five questions. Decline the work, not the person.
3. **Change systems, not individuals.** Lead in public, form defensible opinions, and move influence from credibility to process and hiring.

### The Strongest Counterargument

The advice assumes room to choose work and access to leadership. An org that treats staff as a senior task queue gives the maps nowhere to land. The first move is then to negotiate the role, which the book also prescribes.

### One Sentence

Draw three maps, spend finite time on work only you can do, and leave systems that outlast you.

> [!IMPORTANT]
> Staff leverage is organisational capability. If the work stops when you leave the room, the job is not done.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Maps | 3 | Locator, topographical, and treasure. Most engineers carry only the first, which is why good proposals die. |
| Archetypes | 4 | Tech lead, architect, solver, right hand. The archetype is a negotiation, not a choice, so the work must fit the role you actually hold. |
| Reactive time target | 30–40% | The default drift is 60–80%. The gap is the proactive and org work that constitutes the job. |
| Influence levels | 4 | Credibility, artefacts, process, hiring. Lasting change happens at levels 3 and 4. |
| Sponsorship list | 3–5 people | Sponsorship is the highest-leverage people investment and the one most staff engineers skip. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Problem with no owner] -->|located by| B[Three maps]
    B -->|selects| C[Work only you can do]
    C -->|led through| D[Public design and RFC]
    D -->|changes| E[Systems and standards]
    E -->|leaves| F[Capability that outlasts you]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B,C write
    class D storage
    class E,F read
```

**Legend:** blue is the situation you inherit, green is diagnosis and choice, orange is the execution artefact, purple is the durable outcome.

The arrow order is the decision order. Notice the last edge: the output of the staff job is not a shipped feature. It is a capability that remains after the project and after you.

## The 10-Minute Tour

| Chapters | Cluster | Core question |
|---|---|---|
| Introduction–2 | The role and the maps | What is the job, and where am I standing? |
| 3–4 | Direction and finite time | What should exist in 3 years, and what do I stop doing? |
| 5–6 | Execution and opinions | How do I lead work I do not personally build? |
| 7–8 | Leverage at scale | How does the work continue without me? |

### Cluster 1 — The Role and the Maps (Introduction and Chapters 1–2)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Core mandate | Be the technical adult in the room for problems with no owner, long-horizon implications, compounding capability gaps, or political difficulty | A problem crosses team boundaries and nobody owns it | Becoming the default owner of every unowned task |
| Four archetypes | Tech lead, architect, solver, right hand | You are negotiating what your role should be | Optimising for an archetype the org does not need |
| Three maps | Locator, topographical, treasure | You are new, or a correct proposal keeps failing | Treating the locator map as the whole organisation |
| Communication channels | Formal, informal, written | You need alignment that survives the meeting | Using only formal channels and wondering why nothing moves |

<details>
<summary>Reference detail — the mandate, the archetypes, and the maps</summary>

Reilly's framing: staff engineers solve the hard problems their team cannot — not because the team is not smart enough, but because nobody has the time, the context, or the mandate.

**Four archetypes (after Will Larson's *Staff Engineer*):**

| Archetype | Primary mode | Where you see them |
|---|---|---|
| Tech Lead | Guides technical direction of a team; part manager, part architect | Product-focused engineering teams |
| Architect | Owns technical direction for a specific domain or system | Infrastructure, platform, data systems |
| Solver | Parachutes into the hardest problems across the org | Firefighting, migrations, new domains |
| Right Hand | Amplifies a senior leader's scope and capacity | Org-wide strategic work |

The archetype is not fixed and not entirely your choice. It is a negotiation between your strengths, your manager's needs, and your organisation's gaps.

**What changes from senior to staff:**

| Category | Senior engineer | Staff engineer |
|---|---|---|
| Scope | Team or project | Multiple teams, domain, or organisation |
| Ambiguity | Given a problem | Finds the problem worth solving |
| Decision-making | Contributes to decisions | Drives or arbitrates decisions |
| Leverage | Personal output | Organisational capability |

The trap is **glue work**: invisible coordination, documentation, and unblocking that nobody else will do. It is necessary; making it your entire job is a career stall.

**The mandate covers four problem types:** no clear owner across team boundaries; long-term architectural implications the team cannot see; capability gaps that compound; projects that stall because they are politically hard, not technically hard.

**Five things to align with your manager:** success in the next 6 months, written and agreed; what you own versus contribute to; how much autonomy you have; your manager's biggest problem; who the other staff+ engineers are and how you coordinate.

**The three maps:**

| Map | Question | What it holds |
|---|---|---|
| Locator | Where are you? | Team goals and OKRs, owned and avoided problems, adjacent relationships, your manager's manager's priorities |
| Topographical | What is the terrain? | Power centres, budget and headcount, fault lines, informal influencers, unwritten rules about what gets funded and killed |
| Treasure | Where is the organisation going? | The 2–3 year bets, investment flow, the explicit or inferred technical strategy, the capability needed in 3 years |

The topographical map is not cynical politics; it decides whether a technically perfect proposal survives. ICs optimise for the next sprint, PMs for the quarter, staff engineers for 3 years.

**Three channels:**

| Mode | What it is | Why it matters |
|---|---|---|
| Formal | Org charts, meetings, documented process | Starting point; rarely how work gets done |
| Informal | Trusted relationships, skip-levels, hallway chats | Where most alignment happens |
| Written | Design docs, RFCs, decision memos | The durable record; the only thing that scales org-wide |

Reilly's estimate: formal channels alone operate at 40% capacity; informal plus written reaches 100%.

</details>

### Cluster 2 — Direction and Finite Time (Chapters 3–4)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Technical vision | A 2–3 year description of the capabilities, retirements, and principles the business strategy requires | You need teams to make autonomous technical choices | A project list, wish list, or architecture diagram labelled as a vision |
| Vision → strategy → initiatives | Direction, then the choices that get there, then the projects | You are asked "how do you think about technical strategy?" | Jumping straight to "rewrite X in Y" |
| Time audit | Measure reactive, proactive, and org time against the 30–40 / 30–40 / 20–30 target | Your calendar feels full and the important work is not moving | Treating a full calendar as evidence of impact |
| Saying no | Decline the work, offer an alternative, explain the trade-off, never ghost | Every request looks reasonable in isolation | Slow non-response, which is worse than a clear no |

<details>
<summary>Reference detail — the vision process, the time taxonomy, and the selection test</summary>

**A vision is** a 2–3 year description of the capabilities, retirements, and principles the business strategy requires. **It is not** a project list, wish list, architecture diagram, or technology selection document.

**The test:** give it to a team that has never worked with you. If they can prioritise investments from it, it is a vision; if they need you to interpret every decision, it is notes.

**Five steps:** read the existing artefacts (strategy, OKRs, post-mortems, ADRs, incident reviews); interview engineers, TPMs, PMs, and leadership so the vision reflects real problems; identify the gaps and bets over 3 years; draft in public early to surface disagreement; make the trade-offs explicit, because "we choose X over Y and accept these consequences" is the vision.

```text
Vision:        Where we need to be in 3 years
Strategy:      The choices that get us there
Initiatives:   The projects that execute the strategy
```

**Socialise it with** top-down sponsorship (a VP or director endorses publicly), bottom-up buy-in (the teams believe it reflects their reality), and repeated reference (design reviews, RFCs, prioritisation meetings).

**The time allocation problem:**

| Activity type | Actual time | Target |
|---|---|---|
| Reactive (Slack, PR reviews, incidents) | 60–80% | 30–40% |
| Proactive technical work (design, prototypes, research) | 10–20% | 30–40% |
| Org work (strategy, alignment, sponsorship) | 5–10% | 20–30% |

**Four categories:** core technical work (narrower and higher quality: set the bar, do not just hit it); glue work (essential, dangerous when it dominates); org work (terrain, relationships, direction; chronically underinvested); learning (drops to zero under pressure; fatal long-term).

**Five questions before taking on work:**

```text
1. Is this problem real?
2. Does it need me specifically, or would any capable engineer do?
3. Is it in the critical path of something the organisation cares about?
4. Can I make a dent in a reasonable timeframe?
5. What is the cost of not doing it?
```

If question 2 is "any capable engineer," that is a delegation signal.

**Saying no:** no to the work, not the person; offer who should do it, a later date, or a lighter-touch way to help; explain what you cannot do instead; never ghost, because slow non-response is worse than a clear no.

</details>

### Cluster 3 — Execution and Opinions (Chapters 5–6)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Clarify before designing | Establish the problem, stakeholders, success definition, and constraints | Social pressure says "get moving" | Discovering misalignment 4 months in |
| Design in public | Write the design doc early, while it is still wrong, and iterate visibly | A project spans teams and months | A late polished document that hides the disagreements |
| Maintain momentum | Written status for three audiences, decision log, risk register, blockers with owners and dates | The middle of a long project | A blocker that exists only in someone's head |
| Defensible opinion | Evidence, alternatives, failure modes, explicit assumptions | You must take a technical position under challenge | Instinct presented as authority, or silence to avoid conflict |

<details>
<summary>Reference detail — the four phases, the RFC, conflict, and the opinion method</summary>

**A project is big when** multiple teams with different priorities are involved, the timeline is months to years, technical direction is not fully known, success needs coordination and alignment, and failure has significant business or architectural consequences.

**The split with the TPM or PM:**

| Dimension | TPM/PM | Staff engineer |
|---|---|---|
| Authority | Formal — owns the project charter | Informal — owns the technical direction |
| Focus | Timeline, stakeholders, status | Architecture, trade-offs, technical risk |
| Blocker resolution | Escalation and resourcing | Technical clarity and decision-making |
| Success metric | On time, in scope | Technically right and on time, in scope |

The staff engineer answers "why are we doing it this way?" at every level and changes course when the answer is wrong.

**Phase 1 — Clarify.** What is the actual problem, not the proposed solution? Who are the stakeholders and what does each need? What does success look like, and who defines it? What are the timeline, headcount, budget, and technology constraints? Skipping this under pressure to move costs misalignment discovered 4 months in.

**Phase 2 — Design in public.** Write the doc early, while it is wrong. An early wrong document generates the disagreements you need; a late polished one generates the disagreements you should have had 3 months ago. A good RFC answers five questions:

```text
Problem      → What is broken and why does it matter?
Proposal     → What are we going to do?
Alternatives → What did we consider and reject, and why?
Trade-offs   → What are we giving up with this approach?
Rollout      → How do we get from here to there safely?
```

**Phase 3 — Momentum.** Written status in one paragraph for three audiences (team, stakeholder, leadership); a decision log with what was decided, who was in the room, and what was rejected; a risk register; blockers with an owner and a date, because a blocker in someone's head is not a blocker.

**Phase 4 — Land it.** The last 20% takes 80% of the energy. Failures: "done" means code written rather than users using it; the migration is incomplete with the old system running and the new one untrusted; documentation is missing; the retrospective is skipped and the same mistakes repeat.

**Conflict:** separate the decision from the relationship; write both positions in the doc ("Team A prefers X because [reasons]"); name the decision criterion; time-box the debate ("decide by Thursday"); escalate last with the decision needed and the two options.

**Three pathologies:** no opinion (avoidance abdicates the job); undefended opinion ("I just think X is better"); rigid opinion (refusing to update destroys trust).

**Build a defensible opinion:** gather evidence; understand the alternatives, because "I have not looked at Y deeply" is fine but "Y is worse" without engagement is not; identify how yours fails, which separates engineering from sales; state assumptions (load, team size, timeline, consistency) so the opinion is updatable.

| Step | Question | Why it matters |
|---|---|---|
| Understand the problem | What is actually being solved? | Wrong frame produces a wrong answer |
| Evaluate alternatives | What are the realistic options? | You cannot prefer X over Y without knowing Y |
| Identify trade-offs | What does each option cost? | Reveals hidden costs and risks |
| Check assumptions | What would make this wrong? | Makes the opinion updatable |
| State the recommendation | What should we do and why? | Forces commitment and enables challenge |

**Change your mind explicitly.** "I have been thinking about X. Team Y raised a consideration I had not weighted. I now think B is better because [reason]. Here is what changed." Silent switches teach the team that updating is unsafe; teams where the senior person never admits error stop telling the senior person they are wrong.

</details>

### Cluster 4 — Leverage at Scale (Chapters 7–8)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Role model | Every action teaches the team what is normal, rewarded, and tolerated | Always, whether you intend it or not | Assuming culture is set by documents rather than behaviour |
| Sponsorship | Advocate for someone in rooms they are not in | You have political capital and a person ready for scope | Confusing advice with sponsorship |
| Influence stack | Move from credibility to artefacts, process, and hiring | You need change that survives your absence | Persuading one person at a time |
| Systems over persuasion | Change the default so the right behaviour is the path of least resistance | The same problem keeps returning | Being the charismatic advocate for every fix |

<details>
<summary>Reference detail — culture, sponsorship, the influence stack, and managing up</summary>

When a staff engineer speaks, writes code, reviews a PR, or sends a message, the room takes notes. Senior behaviour defines what is normal. The only choice is whether you are a role model deliberately.

| Behaviour | What it models |
|---|---|
| Asking "why" before diving into "how" | Problem understanding comes before solution generation |
| Writing clear, concise design docs | Written communication is a professional skill, not a chore |
| Crediting others' ideas explicitly | Collaboration is rewarded, not punished |
| Saying "I don't know, let me find out" | Intellectual honesty beats appearing to know everything |
| Updating public positions with reasoning | Being wrong and learning is a virtue, not a weakness |
| Investing time in people who are struggling | Senior engineers help others grow, not just deliver |

**Advice, mentorship, and sponsorship:**

| Mode | What it is | Staff engineer role |
|---|---|---|
| Advice | "Here is what I would do" — one-directional | Occasional; do not over-advise |
| Mentorship | An ongoing relationship with guidance on career and technical growth | Important; invest in 1–2 people deliberately |
| Sponsorship | Advocating for someone in rooms they are not in | Highest leverage; underused |

Keep an active list of 3–5 people you sponsor. Mentoring makes someone better; sponsoring opens doors they cannot open themselves.

**Scale through others:** a one-hour talk upskills 50 engineers and is replayable; design doc reviews teach the author and every reader; pairing transfers context and approach; guides and runbooks move knowledge into the organisation.

**The influence stack:**

| Level | Mechanism | Scope |
|---|---|---|
| Personal credibility | Deep expertise, track record, reliability | People who know you |
| Written artefacts | Design docs, RFCs, ADRs, strategy docs | Anyone who reads |
| Process and standards | Coding standards, review guidelines, approval gates | Everyone who ships |
| Hiring and onboarding | Who gets hired, what they are taught first | Organisational capability over time |

Most staff engineers operate at level 1 and occasionally level 2. Lasting change happens at levels 3 and 4.

**Systems, not persuasion:** wire a coverage gate into CI instead of telling people to test; write the security linter instead of reviewing every PR; fail the deploy when the runbook is 6 months stale; link the review checklist from the PR template instead of giving the speech again.

**Formal authority:** seek sponsorship early and make the VP a co-author, not a reviewer; make yes easy with a decision memo and a trade-off table; be the person who implements, because proposals without a plan are ignored.

**Managing up:** make invisible work visible; frame it in business terms ("the monolith blocks a new region for 6 months," not "architectural debt"); bring three options and a recommendation.

</details>

<details>
<summary>Reference tour — the composite SSTAR answer and the book's action list</summary>

**The composite SSTAR answer:**

| Beat | What to say | Reilly chapter |
|---|---|---|
| Context | The technical and organisational situation, using the three maps | Ch 2 |
| Problem identification | Why this was the right problem, using the time allocation framework | Ch 4 |
| Technical leadership | How you drove the design: RFC, design doc, opinion formation | Ch 5, 6 |
| Org navigation | How you aligned stakeholders, managed up, handled conflict | Ch 5, 8 |
| Leverage through others | Who you brought in, developed, or sponsored | Ch 7 |
| Systemic outcome | What process, standard, or capability you left behind, not just the artefact | Ch 8 |
| Result | Business impact, technical improvement, and org capability change | All |

If an answer is missing the systemic outcome beat, the thing that outlasts you, it is calibrated at senior engineer, not principal engineer.

**Actionable takeaways from the book:**

| Priority | Action |
|---|---|
| Immediate | Draw your three maps. Where are the gaps in your topographical map? |
| This week | Audit the last 2 weeks of calendar: reactive, proactive, org work. |
| This month | Take one upcoming technical decision through the defensible-opinion framework. |
| This quarter | Start or update a technical vision document for your domain. |
| Ongoing | Name 3 engineers you are actively sponsoring. If you cannot, add it to the calendar. |
| Interview prep | Add a systemic outcome beat to every SSTAR answer. |

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Three maps | You are new, or a correct proposal keeps losing | The org is small enough that one map is accurate | You diagnose politics and never act |
| Time audit | The calendar is full and the important work is not moving | You are in a short reactive on-call rotation by design | The audit becomes a reporting exercise with no calendar change |
| Five selection questions | Every new request looks reasonable in isolation | The request is a genuine emergency with a clear owner gap | Delegating the work you alone are positioned to do |
| Vision → strategy → initiatives | You need teams to make autonomous technical choices | The org has no authority to change direction | A vision document that names no trade-offs |
| Design in public | A project spans teams and months | The decision is reversible and cheap | A public document that invites feedback but never closes |
| Influence stack | You need change that survives your absence | You have one conversation to unblock a delivery | Process theatre that adds gates without changing defaults |
| Sponsorship | You have capital and a person ready for scope | The person needs skill development first | Sponsorship that is only praise in the room |

### Choose the Influence Level

> **Question:** A team helped design the new standard, says it agrees, and still does not follow it when you are not in the room. Which influence level is missing?

| Option | Choice |
|---|---|
| **A** | Personal credibility |
| **B** | Written artefacts |
| **C** | Process and standards |
| **D** | Hiring and onboarding |

<details>
<summary>Reveal the answer</summary>

**C.** Agreement in a meeting is level 1 or 2 influence: people who know you and people who read the document. It does not change the default. The fix is a mechanism that makes the standard the path of least resistance: a lint rule, a template, an approval gate, or a CI check. Hiring and onboarding (D) matters for the next cohort, not the team resisting now. Credibility (A) and artefacts (B) are necessary but do not enforce themselves.

</details>

## Apply It

**Answer skeleton:** situation → three maps → work selection → execution mechanism → influence level → capability left behind.

### Scenario 1 — The First 90 Days

> **Predict:** You join as a staff engineer for a domain with no clear owner. On day one the team asks you to start coding on its highest-priority project. What do you do first, and what do you bring to your manager at the end of month one?

<details>
<summary>Reveal the model answer</summary>

Do not start with the PR queue. Build the three maps. The locator map gives you team goals, owned and avoided problems, and adjacent relationships. The topographical map gives you power centres, fault lines, and the informal influencers whose opinion closes debates. The treasure map gives you the 2–3 year bets and the capability gap the org will face.

Then use the five questions to pick one problem that needs you specifically and sits in the critical path. Bring your manager a written agreement on four things: what success looks like in 6 months, what you own versus contribute to, how much autonomy you have, and what your manager's biggest problem is. State the counterfactual for your chosen problem: what happens if nobody does it. Do not confuse a busy first month with a staff-level first month.

**What earns the point:** naming the counterfactual and the delegation test, not listing projects you could join.

</details>

### Scenario 2 — The Stalled Migration

> **Predict:** Three teams agreed in meetings to move to a new platform. Six months later none has changed its roadmap, and the polished design document is 3 months old. What went wrong, and what are the next two moves?

<details>
<summary>Reveal the model answer</summary>

The project skipped the clarifying phase and designed in private. Agreement in a meeting is not alignment on constraints, success criteria, or cost. The late, polished document hid the disagreements until they were expensive.

Next moves: rewrite the problem and the success definition with each team's constraints visible, then reopen the design in public with the alternatives and trade-offs stated. Make the disagreement explicit, name the decision criterion, and time-box the decision. Tie the project to the treasure map: if the platform is not on the 2–3 year direction, the stall is information, not resistance. Record the decision and the owner in a decision log, and give blockers owners and dates.

**What earns the point:** diagnosing the skipped phase and the private design, not blaming the other teams.

</details>

### Scenario 3 — The Review Bottleneck

> **Predict:** You are the only reviewer whose approval other teams trust. Your review queue is 4 days deep, quality is still uneven, and you are reviewing more every week. What is the staff-level fix?

<details>
<summary>Reveal the model answer</summary>

Reviewing faster is not the fix; it deepens the bottleneck. Move up the influence stack. Write the review checklist and link it from the PR template. Encode the common issues as lint rules and a CI gate so the default path is the correct one. Run a design review forum so the standard spreads through readers and authors, not through you. Sponsor two engineers in other teams to become trusted reviewers, and measure review latency and escaped defects rather than your own throughput.

The test is what happens when you are on holiday: if review quality collapses, the change was personal, not systemic.

**What earns the point:** choosing a mechanism that changes the default, and naming the test of your absence.

</details>

## The 45-Minute Defense

### Checkpoint 1 — The Maps

<details>
<summary>Why is the topographical map the one most senior engineers lack, and what does it cost them?</summary>

Most engineers learn the locator map because their team hands it to them: goals, systems, and relationships. The topographical map is not assigned. It requires learning where budget and attention sit, which teams have chronic conflict, who closes debates informally, and which proposals get funded. Without it, a technically correct proposal meets an invisible veto and the engineer concludes that politics beat merit. The cost is not just a lost proposal; it is a misread of why the organisation behaves as it does, which repeats on the next proposal.

</details>

### Checkpoint 2 — Finite Time

<details>
<summary>A staff engineer's calendar is 80% reactive and feels productive. What is the diagnosis and the first measurement?</summary>

The diagnosis is default drift: reactive work is visible, urgent, and rewarded in the short term, so it expands until it fills the calendar. The first measurement is a 2-week audit that classifies every block as reactive, proactive, or org work. The target split is 30–40% reactive, 30–40% proactive, 20–30% org. The audit is only useful if it changes the calendar: protect proactive blocks, delegate work that any capable engineer could do, and say no to the work rather than the person.

</details>

### Checkpoint 3 — Big Projects

<details>
<summary>Why write a design doc while it is still wrong?</summary>

An early wrong document surfaces the disagreements you need to have while they are cheap to resolve. A late polished document surfaces the same disagreements after months of work, when changing course is expensive and the author is attached to the design. Public iteration also makes the reasoning attributable, so the team can see why a decision changed. The document is a coordination mechanism, not a deliverable.

</details>

### Checkpoint 4 — Influence

<details>
<summary>Why do most staff engineers stop at influence level 2, and what changes at level 3?</summary>

Levels 1 and 2 are the natural extension of being a good engineer: build credibility, write a clear document. Both depend on people choosing to read or listen. Level 3 changes the default: a standard, a gate, or a template applies to everyone who ships, including people who never met you. Level 4 changes who enters the organisation and what they learn first, which compounds over years. The move from 2 to 3 is a move from persuasion to design.

</details>

### Interview Simulator

#### Question 1 — How do you decide what to work on at your level?

<details>
<summary>Model answer</summary>

I start with the three maps. The treasure map tells me which problems matter in 2–3 years; the topographical map tells me where a proposal can actually land; the locator map tells me what my team already owns. Then I run five questions: is the problem real, does it need me specifically, is it in the critical path, can I make a dent, and what is the cost of not doing it. If any capable engineer could do it, that is a delegation signal. I protect the proactive and org time in my calendar, and I say no to the work with an alternative rather than going silent.

</details>

**What earns the point:** the delegation test and the counterfactual, not a list of impressive projects.

#### Question 2 — Tell me about a cross-team initiative you drove.

<details>
<summary>Model answer</summary>

I frame it with the three maps. The locator map was the team context and the systems involved. The topographical map was the two teams with conflicting incentives and the director whose sponsorship made the work fundable. The treasure map was the 2-year platform direction the initiative served. I ran a clarifying phase to agree on the problem and the success definition, wrote the design doc while it was still wrong, and kept a decision log and risk register through the middle. We landed it with a migration plan and a retrospective. The systemic outcome was a review standard and a migration checklist that the next two teams used without me.

</details>

**What earns the point:** the systemic outcome beat and the named trade-off, not the project's size.

#### Question 3 — How do you influence teams that do not report to you?

<details>
<summary>Model answer</summary>

I diagnose first: is the resistance a trust deficit, an ownership deficit, or missing peer proof? Then I choose the mechanism. For durable change I move up the influence stack: a written RFC for the direction, a standard or gate for the default, and onboarding for the next cohort. I recruit a sponsor who owns the problem space and make them a co-author rather than a reviewer. I make the decision easy to say yes to with a short memo, options, and a recommendation. Charisma gets one team; a mechanism gets every team that ships.

</details>

**What earns the point:** a named mechanism and a sponsor, not "I build relationships."

#### Question 4 — How do you think about technical strategy?

<details>
<summary>Model answer</summary>

Strategy is a hierarchy: a vision for where we need to be in 2–3 years, the set of choices that get us there, and the initiatives that execute the choices. The vision describes capabilities, systems to retire, and principles to adopt. I test it by giving it to a team that has never worked with me: if they can prioritise investments from it, it is a vision. I make the trade-offs explicit, draft in public, and socialise it with top-down sponsorship, bottom-up buy-in, and repeated reference in design reviews and planning.

</details>

**What earns the point:** separating vision, strategy, and initiatives, and naming a trade-off.

#### Question 5 — Tell me about a time you course-corrected a project that was going wrong.

<details>
<summary>Model answer</summary>

The signal was a design assumption that stopped holding: the load profile we designed for was 10× the forecast, and the team was still executing the original plan. I wrote the concern into the design doc with the alternatives rather than raising it as an opinion in a meeting. We named the decision criterion, time-boxed the debate, and chose the option that preserved the rollout date at the cost of a smaller first scope. I recorded what changed and why. The correction cost 2 weeks; continuing would have cost the quarter.

</details>

**What earns the point:** the trigger signal, the decision mechanism, and the cost of the correction.

### Decision Fork

> **Choose:** A production firefight is highly visible and needs someone now. A vision document nobody asked for would fix the pattern behind the firefight. Which do you take?

<details>
<summary>Reveal the recommendation</summary>

Take the firefight only if it sits on the treasure map or you are the only person who can stabilize it. Visibility is not the criterion; critical path is. Otherwise, take the vision work and recruit a sponsor, because the firefight is a symptom of the missing direction, and fixing it personally makes the pattern repeat.

Reverse this if no sponsor will back the vision and the firefight is causing customer-visible loss now. In that case, stabilize the incident, then use the post-mortem as the evidence that funds the vision work. The sequence is incident, written analysis, sponsor, vision; not vision in isolation.

</details>

### Spot the Mistake

> **Scenario:** A new staff engineer reviews every PR to raise the bar, personally arbitrates every design decision, publishes a 40-page vision once, and is the only person who can answer questions about the domain.

<details>
<summary>Reveal the errors</summary>

1. Reviewing every PR makes the engineer the bottleneck and caps quality at one person's attention. The staff move is a checklist, a linter, and a CI gate.
2. Arbitrating every design decision removes ownership from the teams and does not scale past the engineer's calendar. The move is to set the criterion and let teams decide inside it.
3. A vision published once has no top-down sponsorship, no bottom-up buy-in, and no repeated reference, so nobody changes behaviour.
4. Being the only source of domain answers is knowledge concentration, not expertise. The fix is documentation, design reviews, and sponsorship of a second and third expert.
5. There is no systemic outcome: remove the engineer and every mechanism disappears.

</details>

### Interviewer Interrupt

> **Interviewer:** "Your VP disagrees with your technical vision in the review. Do you escalate?"

<details>
<summary>Model answer</summary>

Not immediately. I would first ask whether the VP was a co-author or a reviewer; if I only brought the document at the end, the disagreement is partly my process failure. I would reframe the vision in business terms, bring the options and the trade-off table, and ask what constraint I am missing. If we still disagree, I would document the concern, commit to the decision, and agree a trigger that would reopen it. Escalation is for exhausted alignment, with a clear statement of the decision needed and the two options.

</details>

### Teach-Back

> **Explain the three maps without notes, and say which one most engineers lack and why it matters.**

<details>
<summary>Model answer</summary>

The locator map is your immediate team: goals, owned and avoided problems, adjacent relationships. The topographical map is the organisation's terrain: power centres, budget and headcount, fault lines, informal influencers, and the unwritten rules about what gets funded. The treasure map is the 2–3 year direction: the bets leadership is making, where investment flows, and the capability the org will need. Most engineers lack the topographical map because nobody assigns it and it looks like politics. It matters because a technically correct proposal without it meets an invisible veto, and the engineer misreads the loss as evidence that merit does not matter.

</details>

### One-Minute Recall

<details>
<summary>Six anchors from this page</summary>

3 maps · 4 archetypes · 4 influence levels · 30–40% reactive target · 3–5 people sponsored · 2–3 year vision horizon.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Staying the best individual contributor | The team's hardest problems wait for your calendar, and your scope never grows | Delegate work any capable engineer can do; spend the time on direction and capability |
| Skipping the topographical map | A correct proposal meets an invisible veto and the team concludes politics beats merit | Map power, fault lines, and informal influencers before the proposal, not after |
| Letting reactive work fill the calendar | Proactive and org work never happens; the role becomes a senior task queue | Audit 2 weeks, protect proactive blocks, say no with an alternative |
| Publishing a vision once | The document is read, admired, and ignored; teams keep making local choices | Recruit top-down sponsorship, bottom-up buy-in, and cite it in every review and planning cycle |
| Persuading one person at a time | Change leaves when you leave, and the same problem returns with the next team | Move to process, standards, and onboarding; measure what happens in your absence |
| Making glue work the whole job | Coordination is invisible, unrewarded, and caps your scope | Keep glue work bounded and pair it with a visible systemic outcome |

## Flashcards

<details>
<summary>1. What is the staff engineer's core mandate?</summary>

Be the technical adult in the room for problems the organisation cannot otherwise solve: no clear owner, long-horizon implications, compounding capability gaps, or political difficulty.

</details>

<details>
<summary>2. Name the three maps and the question each answers.</summary>

Locator: where are you? Topographical: what is the terrain? Treasure: where is the organisation going in 2–3 years?

</details>

<details>
<summary>3. Why is the archetype a negotiation rather than a choice?</summary>

It must fit your strengths, your manager's needs, and the organisation's gaps. Optimising for an archetype the org does not need produces work with no outlet.

</details>

<details>
<summary>4. What are the target time splits for a staff engineer?</summary>

Reactive 30–40%, proactive technical work 30–40%, org work 20–30%. The default drift is 60–80% reactive.

</details>

<details>
<summary>5. What are the five questions before taking on work?</summary>

Is it real; does it need me specifically; is it in the critical path; can I make a dent; what is the cost of not doing it?

</details>

<details>
<summary>6. What makes a technical vision a vision?</summary>

A 2–3 year description of capabilities, retirements, and principles that lets a team you have never met make autonomous investment decisions. It names trade-offs; it is not a project list.

</details>

<details>
<summary>7. Why write the design doc while it is still wrong?</summary>

An early wrong document surfaces disagreements while they are cheap. A late polished one surfaces them after months of work.

</details>

<details>
<summary>8. What are the four phases of a big project?</summary>

Clarify the problem, design in public, maintain momentum, and land it. The last 20% takes 80% of the energy.

</details>

<details>
<summary>9. What are the four steps to a defensible opinion?</summary>

Gather evidence, understand the alternatives, identify failure modes, and state your assumptions explicitly.

</details>

<details>
<summary>10. Name the four influence levels.</summary>

Personal credibility, written artefacts, process and standards, hiring and onboarding. Lasting change happens at levels 3 and 4.

</details>

<details>
<summary>11. What separates mentoring from sponsoring?</summary>

Mentoring makes someone better. Sponsoring advocates for them in rooms they are not in and opens doors they could not open themselves.

</details>

<details>
<summary>12. What is the systemic outcome beat in an SSTAR answer?</summary>

The process, standard, or capability you left behind that outlasts the project and you. Without it, the answer reads at senior engineer level.

</details>

<details>
<summary>13. How should a staff engineer say no?</summary>

No to the work, not the person: offer an alternative, explain the trade-off, and never ghost.

</details>

<details>
<summary>14. What does a staff engineer do when they change their mind?</summary>

Say so explicitly: what changed, whose input mattered, what the new position is, and why. Silent position changes teach the team that updating is unsafe.

</details>

## One-Screen Cheat Card

```text
┌────────────────────────────────────────────────────────────────────┐
│ THE STAFF ENGINEER'S PATH — ONE SCREEN                             │
├────────────────────────────────────────────────────────────────────┤
│ MANDATE   Technical adult for problems the org cannot solve        │
│ 3 MAPS    Locator (team) · Topographical (terrain) · Treasure (3y) │
│ 3 MOVES   Map → choose the work → change systems                   │
│ TEST      What remains when you leave the room?                    │
├────────────────────────────────────────────────────────────────────┤
│ TIME      Reactive 30–40% · Proactive 30–40% · Org 20–30%          │
│ SELECT    Real? Only me? Critical path? A dent? Cost of not doing? │
│ NO        To the work, with an alternative, never silent           │
├────────────────────────────────────────────────────────────────────┤
│ VISION    Capabilities + retirements + principles for 2–3 years    │
│ HIERARCHY Vision → strategy (choices) → initiatives (projects)     │
│ TEST      Can a team you never met prioritise from it?             │
├────────────────────────────────────────────────────────────────────┤
│ PROJECT   Clarify → design in public → momentum → land             │
│ ARTEFACTS RFC · decision log · risk register · owned blockers      │
│ CONFLICT  Separate decision from person; name the criterion        │
├────────────────────────────────────────────────────────────────────┤
│ INFLUENCE 1 credibility · 2 artefacts · 3 process · 4 hiring       │
│ SYSTEMS   Change the default; do not persuade one person at a time │
│ PEOPLE    Sponsor 3–5; mentoring makes better, sponsoring opens    │
└────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing for staff or principal loops on scope, strategy, or influence | You want management mechanics: hiring, performance, reorgs; read [The Manager's Path](the-managers-path-fournier.md) |
| You have just been promoted and the job description is vague | You need a technical depth book for a domain round |
| You need language for invisible impact in a promotion packet | You want a quick primer the night before; use the [cheat card](#one-screen-cheat-card) and flashcards |

## Related

| Book | Connection |
|---|---|
| [The Manager's Path](the-managers-path-fournier.md) | The management track beside the IC track; read together when choosing a path |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | The archetype taxonomy Reilly builds on |
| [Influence](influence-cialdini.md) | The persuasion levers behind the influence stack |
| [The Software Architect Elevator](software-architect-elevator-hohpe.md) | Moving between the architecture floor and the executive floor |
| [The Effective Engineer](the-effective-engineer-lau.md) | Leverage as a personal metric before it becomes an org metric |
| [Technical vision](../../Leadership/principal-engineer-skills/01-technical-vision.md) | The vision template applied |
| [Influence without authority](../../Leadership/principal-engineer-skills/03-influence-without-authority.md) | The influence stack in practice |
| [Driving a technical standard](../../Leadership/sstar-examples/driving-technical-standard-without-authority.md) | A worked SSTAR story for the systems move |

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can state the mandate and the three moves
- [ ] 3 — I can draw the operating model and the three maps
- [ ] 4 — I can choose the work, the map, and the influence level for a situation
- [ ] 5 — I can defend scope and influence answers under follow-ups

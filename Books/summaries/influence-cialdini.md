# Influence: The Psychology of Persuasion

> **One-line tension.** Seven levers explain why smart people say yes. The same levers can manufacture consent, so the ethical line is the design constraint.

**Book card:** Robert B. Cialdini · 2021 revised edition (1984 original) · Influence and persuasion · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** Principal and staff engineers who must influence without authority, align stakeholders, defend against vendor pressure, and answer behavioral questions.
**Skip if:** You need live negotiation tactics; read [Never Split the Difference](never-split-the-difference-voss.md) first.
**Prerequisites:** [Staff Engineer (Larson)](staff-engineer-larson.md) · [Never Split the Difference](never-split-the-difference-voss.md) · [Thinking, Fast and Slow](thinking-fast-and-slow-kahneman.md)

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] The seven levers
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | Name the seven levers, the three resistance diagnoses, and the ethical test |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Pick the lever that matches the resistance and avoid the common misuse |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend a real influence campaign and answer behavioral follow-ups |

## The 60-Second Version

### The Problem the Book Answers

A principal engineer's best technical judgment is worthless without adoption. The decision-maker does not share your context, your incentives, or your calendar. The gap is influence, not analysis.

### The Central Claim

Cialdini's seven principles are reliable shortcuts people use under uncertainty. They work because they usually point to good decisions. They become manipulation when the underlying offer is not good for the other party.

### The Mechanism in Three Moves

1. **Diagnose the resistance.** Is it a trust deficit, an ownership deficit, or a missing peer proof? Each has a different lever.
2. **Choose the lever that matches.** Give first for trust, co-create for ownership, make early adopters visible for peer proof.
3. **Pass the ethical test.** Would the other party still say yes if the lever were removed? If not, fix the offer, not the persuasion.

### The Strongest Counterargument

The book reads like a manipulation playbook. Cialdini's defense is that awareness is the protection: the principles are documented so you can recognize them being used on you. In an engineering org with a long memory, fake urgency and borrowed authority work once and then destroy trust.

### One Sentence

Give first, prove credibility, make commitment small and public, and never use a lever the offer cannot survive without.

> [!IMPORTANT]
> Influence is a diagnosis problem. Match the lever to the resistance, then remove the lever and check whether the offer still stands.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Principles | 7 | Reciprocity, commitment, social proof, authority, liking, scarcity, unity. |
| Directions | 2 | Every lever is both an offense tool and a defense checklist. |
| Resistance diagnoses | 3 | Trust, ownership, and peer proof determine which lever to use. |
| Commitment ladder | 4 steps | Read, prototype, present publicly, commit formally. |
| Pre-work | 30 min | Time on the other team's problem before presenting your ask. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Decision and resistance] --> B[Giving: reciprocity, liking, unity]
    B --> C[Credibility: authority, social proof]
    C --> D[Commitment: consistency, scarcity]
    D --> E[The ask]
    E --> F{Resistance?}
    F -->|trust| B
    F -->|ownership| D
    F -->|peer proof| C
    F -->|none| G[Decision]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A,G client
    class B,E write
    class C read
    class D storage
    class F risk
```

The loop matters more than the order: resistance is diagnostic. A trust problem sent to the commitment lever produces a polite yes and no action.

## The 10-Minute Tour

The seven principles cluster into three jobs: give, prove, and commit.

| Cluster | Principles | Question it answers |
|---|---|---|
| Giving | Reciprocity, liking, unity | Why should this person engage with me at all? |
| Credibility | Authority, social proof | Why should this person believe the claim? |
| Commitment | Commitment and consistency, scarcity | Why should this person act now? |

### Cluster 1 — The Giving Levers

| Principle | Mechanism | Principal-engineer move | Misuse |
|---|---|---|---|
| Reciprocity | A gift or concession creates an obligation to return | Review their API, fix their bug, share the analysis before asking | A "free" gift with an implicit invoice |
| Liking | Similarity, familiarity, compliments, and shared goals increase agreement | Spend 30 minutes on their problem; frame as "us versus the problem" | Warmth masking a bad proposal |
| Unity | Shared identity creates obligation beyond similarity | Co-create the RFC; use "we"; appeal to professional identity | Identity invoked to bypass merit |

<details>
<summary>Reference detail — reciprocity, liking, unity</summary>

#### Reciprocity

People are strongly motivated to return favors. The obligation is one of the most deeply wired social norms across cultures, and the returned favor is often larger than the initial gift. The giver sets the terms.

Mechanics:

- The gift does not need to be solicited to create obligation.
- The obligation is uncomfortable to carry, so people resolve it quickly.
- Uninvited gifts often create larger obligations than requested ones.
- Concessions trigger reciprocity too: a concession in a negotiation invites a return concession.

| Situation | Reciprocity in action |
|---|---|
| Another team should adopt your API standard | Review their current API thoroughly before asking; fix two of their bugs unprompted |
| A staff engineer's support is needed for your RFC | Read their previous RFC and write substantive feedback before publishing yours |
| A vendor should improve SLAs | Share usage data or benchmarks that genuinely help their product, then negotiate |
| Leadership should sponsor an infrastructure initiative | Write the business case framing for them; reduce their work before the ask |
| A skeptical team needs to trust you | Pair on their hard problem first and ask for nothing in return |

The uninvited gift principle: do not wait to be asked for expertise. Send the helpful document, do the analysis nobody requested, write the runbook for the other team's service.

Reciprocal concession: in architecture reviews, concede freely on points that do not matter to you. The other party feels pressure to reciprocate on the points you care about.

Defense: accept a gift for its genuine value, then decouple it mentally from the later ask. Ask: "Would I make this decision if the gift had not happened?"

#### Liking

People say yes to people they like. Liking is driven by physical attractiveness, similarity, familiarity, compliments, association with good things, and cooperative goals. It is the softest principle and among the most underestimated by engineers.

- **Similarity:** we like people similar in background, interests, and values. Style matching and vocabulary mirroring can manufacture perceived similarity.
- **Familiarity:** mere exposure increases liking. We prefer what we have seen, even when the familiar option is worse.
- **Compliments:** genuine, specific compliments increase liking. Flattery still works when recipients know it is flattery, though the effect is reduced.
- **Association:** we like messengers associated with good news and dislike bearers of bad news.
- **Cooperative goals:** shared work creates liking. Collaborative workshops beat presentation series for alignment.

| Situation | Liking in action |
|---|---|
| Influencing a skeptical team | Find genuine points of agreement first; do not lead with the disagreement |
| Running an RFC review | Frame it as "help me stress-test this," not as an evaluation |
| Getting buy-in from a distant org | Spend 30 minutes on their problem before presenting yours; learn their vocabulary |
| Building a cross-org coalition | Run a joint working group, not a presentation series |
| Giving feedback to a senior engineer | Start with what is genuinely good and be specific |

The "us versus the problem" framing is the strongest liking technique for technical alignment:

> Not: "Here's why you should adopt our API gateway."
> Instead: "Let's figure out together how to solve the auth consistency problem across your service and ours."

Familiarity explains why the incumbent system wins. People like the existing system more than a new one simply because they know it. Counter this with exposure before the decision point — demos, lunch-and-learns, pilots — not with arguments about superiority.

Defense: separate the quality of the relationship from the quality of the proposal. Ask: "Would I make the same decision if I did not like this person, vendor, or team?"

#### Unity

People comply with requests from members of their in-group — groups with which they share a felt sense of identity and belonging, not just similarity. Unity is about shared identity, not shared characteristics.

- Unity groups include family, tribe, nation, political party, alma mater, company, team, and profession.
- Requests from in-group members create obligation through shared identity, not reciprocity or liking.
- The "we" framing activates unity; "I versus you" deactivates it.
- Co-creation creates unity more reliably than shared experience.

Similarity is "we both like hiking." Unity is "we are both engineers who care about this company's systems." Similarity is a feature; unity is an identity.

| Situation | Unity in action |
|---|---|
| Driving org-wide engineering standards | Frame as "what we as engineers at this company believe," not "my team's proposal" |
| Cross-team migrations | "We are all responsible for the system's reliability" |
| RFC buy-in from skeptical teams | Co-author sections with them; co-creation creates ownership |
| Technical leadership alignment | "As tech leads across the org, we share an interest in the platform being reliable" |
| Mentoring junior engineers | "As engineers, the way we solve this kind of problem is..." |

Co-creation is the highest unity lever. When teams write parts of the RFC or identify requirements, the document becomes theirs. Resistance to your proposal becomes resistance to their own work.

Pronoun choice is not word-smithing. "We're facing a scaling problem" activates joint ownership; "you have a scaling problem" activates defensiveness.

Engineering identity — "we solve problems with data, not politics" — is a unity appeal. Use it carefully; it can exclude as easily as it includes.

Defense: "We're all company people" is not a reason to approve a bad proposal. Unity is legitimate when the shared interest is genuine and manipulation when it bypasses critical evaluation.

</details>

### Cluster 2 — The Credibility Levers

| Principle | Mechanism | Principal-engineer move | Misuse |
|---|---|---|---|
| Authority | Credentials and demonstrated expertise drive deference | Lead with the strongest counterargument and your own proposal's weakness | Title or confidence without evidence |
| Social proof | Under uncertainty, people copy similar peers | Name the peer teams that adopted it and show their results | Manufactured consensus; logo worship |

<details>
<summary>Reference detail — authority and social proof</summary>

#### Authority

People follow credible experts. Titles, expertise signals, and track records make people defer. Perceived authority matters more than actual authority, and actual authority is most powerfully signaled by admitting weakness.

- Authority is conveyed through credentials, trappings, and demonstration of expertise.
- Advisors who mention their own weaknesses are perceived as more credible, not less. It signals honest dealing and shifts trust to their strengths.
- Authority can be manufactured through symbols without substance. That is the main manipulation risk.

Building authority as a principal engineer:

```text
Short-term signals:
  - Use precise, quantified language ("3.2 ms p99 degradation," not "some slowdown")
  - Name the trade-offs of your own proposal before others raise them
  - Reference primary sources (papers, post-mortems), not second-hand claims
  - Acknowledge what you do not know; do not bluff

Medium-term signals:
  - Write predictions in public channels and be right
  - Flag risks that later materialize
  - Send the "I told you so" document without gloating

Long-term signals:
  - Be cited by others in their design docs
  - Have your standards adopted beyond your team without pushing
  - Be the person senior leaders quote to their directs
```

The authority-through-concession pattern: open by acknowledging the strongest version of the opposing view.

> "The strongest argument for DynamoDB here is X, Y, Z, and those are legitimate. For our access patterns, however, MongoDB gives us Q and R, which outweigh those advantages because..."

Mentioning your weakness: an architect who opens with "here is what worries me about my own design" is trusted more than one who presents a flawless proposal.

| Situation | Authority in action |
|---|---|
| New to a team or org | Write an observation memo in week 3: what you noticed, what concerns you, what looks good |
| Pitching a migration | Include "what could go wrong with my own proposal" in the RFC |
| In a technical debate | Steel-man the counterargument before making your case |
| Advising a junior engineer | Give one concrete, verified piece of advice rather than comprehensive guidance |

Defense against false authority: ask what evidence underlies the claim. Title is not evidence. Confidence is not evidence.

#### Social proof

When uncertain, people look to the behavior of others to determine the correct action. The more similar the others, the stronger the effect. Social proof is strongest in ambiguous situations — precisely where principal engineers operate.

- We assume that if many people do something, they have information we do not.
- Peer behavior is more influential than expert behavior in uncertain situations.
- The bystander effect is social proof in reverse: nobody acts because nobody else is acting.

| Situation | Social proof in action |
|---|---|
| Adoption of a new internal tool | "Teams X, Y, and Z migrated; here are their results" beats "this tool is superior" |
| A technology choice | "Netflix, Stripe, and Uber run this at scale" carries more weight than benchmarks |
| Better runbooks | Show a specific team's runbook as the model and make the exemplary case visible |
| A resistant team joining a platform | Have a respected engineer from a similar team give a 10-minute talk |
| Faster RFC approval | "The leads from Search, Payments, and Identity have signed off" changes the holdouts' calculation |

Peer over expert: in ambiguous technology decisions, a peer who has done it carries more weight than an external expert. The most persuasive voice in a service-mesh debate is not a Kubernetes engineer; it is a team lead at a similar company who can speak to the messy reality.

Name the social proof explicitly. "This is consistent with the direction Search and Payments are heading" is stronger than leaving it implicit.

Pluralistic ignorance: a room privately doubts a decision but each person assumes the others support it, so nobody speaks. Break it by naming uncertainty: "I want to check whether others share my concern about X before we commit."

Defense: "everybody is doing it" is not evidence. At FAANG scale, multiple companies make the same migration mistake at the same time because they follow the same social proof.

</details>

### Cluster 3 — The Commitment Levers

| Principle | Mechanism | Principal-engineer move | Misuse |
|---|---|---|---|
| Commitment and consistency | People align behavior with prior positions, especially public and effortful ones | Small pilot, public results, formal commitment | Lowball: change the terms after commitment |
| Scarcity | Limited availability increases perceived value | Frame delay as a real loss with a real window | Fake deadlines and manufactured urgency |

<details>
<summary>Reference detail — commitment, consistency, and scarcity</summary>

#### Commitment and consistency

Once people take a position, they are strongly motivated to behave consistently with it, even when new information justifies changing. The commitment does not have to be large; small commitments escalate.

- Written commitments are more binding than verbal ones.
- Public commitments are more binding than private ones.
- Effortful commitments are more binding than easy ones; we value what we worked for.
- The foot-in-the-door technique starts with a small request that is easy to accept.

The psychology: cognitive dissonance arises when behavior contradicts self-image. A commitment becomes part of the self-image, and compliance resolves the conflict.

| Situation | Commitment lever |
|---|---|
| Migrating a team off a legacy system | Have them present the migration plan at a tech review before the work begins |
| Standardizing observability | Ask teams to write their own runbook for their service |
| Funding an initiative | Ask the executive to co-author the one-pager before requesting budget |
| Adopting a new framework | Ask teams to build one service as a pilot; effort creates ownership |
| Reducing technical debt | Ask teams to estimate debt cost publicly in quarterly reviews |

Escalation ladder for technical migrations:

```text
Step 1: "Can you read this RFC and give feedback?"          (tiny commitment)
Step 2: "Would you run the proof of concept?"                (small, effortful)
Step 3: "Would you present the results at the eng all-hands?" (public commitment)
Step 4: "Can you commit to migrating one service in Q3?"     (formal commitment)
→ Full adoption follows; they are already publicly committed
```

Lowball technique: someone gets you to commit under favorable terms, then changes the terms. You comply because you already committed. In technical decisions, watch for a vendor demo that wins commitment, followed by enterprise pricing or hidden limits.

Defense: ask, "If I were deciding fresh today, without the prior commitment, what would I choose?" If the answer differs, consistency pressure is driving you.

#### Scarcity

Opportunities appear more valuable when availability is limited. People want more of what they can have less of. Scarcity applies to time, supply, and exclusive information.

- Loss framing is more powerful than gain framing.
- Information presented as scarce is perceived as more valuable, even when the content is identical.
- Deadlines drive decisions, including artificial ones — but artificial deadlines damage trust when exposed.
- Reactance: when freedom is restricted, desire for the restricted option increases.

| Situation | Scarcity framing |
|---|---|
| Technical-debt approval | "Each quarter we delay, the migration window shrinks by 20% as the codebase grows" |
| Platform investment | "We have a 6-month window before the framework team is reorged; delay triples the cost" |
| Library adoption before deprecation | Set a clear sunset date for the old system with escalating support costs |
| Headcount or resourcing | "The engineers with this knowledge are allocated through Q3; this is the window" |
| RFC reviews | "The architecture is flexible until the storage layer is finalized next sprint" |

Loss framing for technical debt:

```text
Gain frame (weak): "If we refactor the payment service, we ship features 20% faster."

Loss frame (strong): "Every sprint on the current payment service accumulates workaround
cost that compounds. By Q4, we will have lost 6 months of engineering capacity."
```

Legitimate scarcity is a real deadline, a real deprecation, or a real capacity constraint. Fake deadlines are manipulation: they work once and destroy trust permanently when discovered. In engineering organizations with long memories, fake urgency is career-limiting.

Reactance in practice: mandating a technology removes choice, and teams resist more strongly. Preserve optionality in framing — "you can stay on the old stack; here is what you would miss" — unless a mandate is genuinely necessary.

Defense: ask, "Is this deadline real, and who set it?" Validate the deadline independently before it drives the decision.

</details>

### The Synthesis

The principles do not operate independently. A major platform migration uses all seven:

```text
                 INFLUENCE CAMPAIGN: MAJOR PLATFORM MIGRATION

Pre-work (Unity + Reciprocity):
  → Work on the team's current pain points before asking for anything
  → Frame as "our shared problem," not "your migration project"
  → Give away the analysis, benchmarks, and runbook for free

Building authority (Authority + Social Proof):
  → Publish a data-driven post-mortem on the current system's failures
  → Get respected engineers from other teams to share similar pain
  → Mention your proposal's weaknesses before others do

Getting commitment (Commitment + Liking):
  → Ask teams to write their own migration requirements (co-creation)
  → Start with a small pilot (foot-in-the-door)
  → Run a collaborative workshop, not a presentation

Closing (Scarcity + Unity):
  → Frame the cost of delay in loss terms (Q4 window, migration complexity)
  → "As the platform team, we are all accountable for what happens to this system"
```

## The Toolkit

| Lever | Default move | Choose differently when | Failure mode |
|---|---|---|---|
| Reciprocity | Give expertise before asking for a decision | The gift would create uncomfortable debt: ask for a small reciprocal action | Unresolved debt creates avoidance |
| Liking | Find genuine common ground and shared goals | The relationship is warm but the proposal is weak: separate the two | A bad deal approved because the messenger is liked |
| Unity | Co-create the proposal and use "we" | The shared identity is being used to silence dissent: name the evidence standard | Identity appeal bypasses merit |
| Authority | Lead with the strongest counterargument and your own weakness | The audience needs a decision, not a seminar: be concise and decisive | Title or confidence substitutes for evidence |
| Social proof | Cite similar peers with results | The peers are not similar or the decision is novel: use first-principles evidence | Manufactured consensus; logo worship |
| Commitment | Start with a small, public, effortful step | The commitment is being used to lock in a bad decision: re-open the merits | Lowball; sunk-cost escalation |
| Scarcity | Frame a real window and a real loss | The deadline is artificial: remove it and state the trade-off honestly | Fake urgency destroys trust |
| Ethical test | Remove the lever; would the answer still be yes? | The answer is no: fix the offer or drop the ask | Persuasion becomes manipulation |

### Choose the Lever

> **Question:** A team agrees enthusiastically in the meeting, then does nothing for three sprints. Which lever is missing?

| Option | Choice |
|---|---|
| **A** | Reciprocity: you have not given them enough |
| **B** | Commitment: the agreement was verbal, private, and low-effort |
| **C** | Scarcity: there is no deadline |
| **D** | Authority: you lack the title to direct them |

<details>
<summary>Reveal the answer</summary>

**B.** A verbal yes in a meeting is a weak commitment. Ask for a small, public, effortful step: a written design note, a named owner, a pilot review date, or a commitment to present the results. Reciprocity may build trust, but it does not create accountability. Scarcity and authority can force motion without ownership, which produces compliance and resentment.

</details>

## Apply It

**Answer skeleton:** name the resistance → choose the lever → run the ethical test → define the evidence that would change your mind.

### Scenario 1 — The Platform Migration

> **Predict:** You need three teams to migrate to a shared platform. Two are lukewarm; one is openly skeptical. What is your first move?

<details>
<summary>Reveal the model answer</summary>

Do not open with the migration deck. Diagnose each team separately.

- The lukewarm teams likely have an ownership deficit. Ask them to co-author the migration requirements and present the plan at a review. Their names go on the document.
- The skeptical team likely has a trust or evidence deficit. Do a deep review of their current system, identify two concrete failures the platform would prevent, and share the analysis before asking for anything.
- Make the first adopter visible. A peer team with similar constraints is stronger proof than an external logo.
- State the real deadline and the real cost of delay. If there is no real deadline, do not invent one.
- Pass the ethical test: if the platform were not better for them, the campaign should fail.

**What earns the point:** segmenting the resistance and matching a different lever to each segment, not running one persuasion campaign for everyone.

</details>

### Scenario 2 — The Vendor Bearing Gifts

> **Predict:** A vendor offers two weeks of free migration consulting before your renewal. The work is genuinely useful. Do you accept?

<details>
<summary>Reveal the model answer</summary>

Accept the work if it has standalone value, but separate the gift from the renewal decision. Write down the evaluation criteria and the decision date before the consulting starts. Ask: "Would we renew if the consulting had not happened?" If the answer is no, the gift is doing the persuading.

Also check the lowball pattern: favorable terms now, enterprise pricing or limits after your team is committed. Keep an exit plan and a competitive alternative.

**What earns the point:** naming reciprocity without rejecting the gift, and putting a decision firewall in place before the obligation accumulates.

</details>

### Scenario 3 — The Resistant Standard

> **Predict:** A respected team refuses to adopt the org's new observability standard. They say the standard is "not invented here." What do you do?

<details>
<summary>Reveal the model answer</summary>

Treat "not invented here" as a diagnosis, not an objection. It usually means an ownership deficit (they were not involved), a trust deficit (they do not believe the standard fits their service), or a social-proof gap (no peer they respect has adopted it).

Invite them to co-author the next version and own one section. Run a joint workshop on their hardest service. If a similar team has adopted it, have that team present the messy results, not a polished testimonial. Do not invoke authority or a mandate first; that hardens the identity boundary.

**What earns the point:** turning the resister into a co-creator and using a similar peer as proof, rather than escalating to a mandate.

</details>

## The 45-Minute Defense

### Checkpoint 1 — Reciprocity

<details>
<summary>When does a gift become manipulation?</summary>

When the gift is designed to create an obligation that overrides the recipient's independent judgment of the offer. The test is counterfactual: would the recipient make the same decision if the gift had not happened? If not, the gift is doing the work. Legitimate reciprocity leaves the recipient better off and still able to say no.

</details>

### Checkpoint 2 — Liking versus Unity

<details>
<summary>What is the difference, and why does it matter?</summary>

Liking is similarity and warmth: we like people who are like us or who cooperate with us. Unity is shared identity: "we are the same kind of person." Unity is stronger and more durable, which is why co-creation beats charm. It also makes identity-based manipulation more dangerous, because disagreeing feels like betraying the group.

</details>

### Checkpoint 3 — Social Proof

<details>
<summary>When does social proof backfire?</summary>

When the referenced peers are not similar, when the adoption is manufactured, or when the decision is novel and the crowd is wrong. Social proof is strongest under uncertainty, which is exactly when independent evidence matters most. Name the mechanism and then evaluate the merits.

</details>

### Checkpoint 4 — Commitment

<details>
<summary>Why is a public commitment stronger than a private one?</summary>

A public commitment becomes part of the person's identity and reputation. Changing course now carries a social cost, so people rationalize consistency. That is useful for follow-through and dangerous for sunk-cost decisions. The defense is to separate the person's earlier position from the current evidence.

</details>

### Interview Simulator

#### Question 1 — Tell me about a time you influenced a decision without authority.

<details>
<summary>Model answer</summary>

I used three levers deliberately. First, reciprocity: I had done two deep architecture reviews for the team's service in the prior quarter, which gave me standing to ask for a serious conversation. Second, commitment escalation: instead of asking them to commit to the migration upfront, I asked them to join a two-day design sprint to define success. The output was public and attributed to them. Third, social proof: the Search and Identity teams had already signed the RFC, so I could point to peers they respected.

</details>

**What earns the point:** naming the diagnosis and the lever, not just "I built consensus."

#### Question 2 — How do you handle resistance to a technical standard?

<details>
<summary>Model answer</summary>

Resistance is usually one of three things: a trust deficit, an ownership deficit, or a social-proof gap. My first question is which one is driving it. If it is trust, I go do work for them. If it is ownership, I ask them to co-author the next version. If it is social proof, I make early adopters more visible. A mandate is the last resort because it converts a technical disagreement into an identity conflict.

</details>

**What earns the point:** diagnosing before prescribing, and naming the cost of a mandate.

#### Question 3 — How do you build credibility in a new org?

<details>
<summary>Model answer</summary>

I write an observation memo in the first month: what I have noticed, what concerns me, what looks healthy. Accurate observations build credibility faster than being right in a meeting. I also pick one concrete problem, solve it visibly, and acknowledge what I do not know. Authority comes from a track record of being right and honest, not from the title.

</details>

**What earns the point:** a concrete first-30-days action and the link between honesty and authority.

#### Question 4 — A vendor offers free consulting before renewal. How do you handle it?

<details>
<summary>Model answer</summary>

I accept it if the work has standalone value, but I set the evaluation criteria and the decision date before it starts. I ask whether we would renew without the gift. I also watch for the lowball pattern: favorable terms now, hidden limits after commitment. The defense is a decision firewall, not rudeness.

</details>

**What earns the point:** separating the relationship from the decision and naming the lowball risk.

#### Question 5 — When is influence unethical?

<details>
<summary>Model answer</summary>

When the lever, rather than the offer, is doing the work. Fake deadlines, manufactured social proof, borrowed authority, and gifts with an implicit invoice all fail the same test: remove the lever and see whether the answer survives. Influence is legitimate when it helps a good decision get made; it is manipulation when it produces a yes the person would not give with full information.

</details>

**What earns the point:** a single test that covers all seven principles.

### Decision Fork

> **Choose:** A skeptical team blocks your standard. Do you escalate to a mandate or run a co-creation workshop?

<details>
<summary>Reveal the recommendation</summary>

Run the co-creation workshop first. A mandate is fast but converts a technical disagreement into an identity conflict and creates a compliance-only adoption. Co-creation costs two to four weeks and produces ownership. Escalate to a mandate only when the standard is a safety, security, or regulatory requirement with a hard deadline — and even then, explain the constraint and give the team scope to shape the implementation.

</details>

### Spot the Mistake

> **Scenario:** A candidate invents a deadline, cites a logo as social proof, and opens with their title. Which principles are being misused?

<details>
<summary>Reveal the errors</summary>

1. **Scarcity:** the deadline is fake. It works once and destroys trust when exposed.
2. **Social proof:** a logo is not a similar peer with relevant results. It is borrowed authority, not evidence.
3. **Authority:** a title is not evidence. Opening with it signals insecurity, not expertise.
4. **Ethical test:** all three fail the counterfactual. Remove the lever and the offer has no case.

</details>

### Interviewer Interrupt

> **Interviewer:** "What if the book's advice conflicts with your org's incentives?"

<details>
<summary>Model answer</summary>

Then the problem is the incentive, not the persuasion. Influence can help a good decision get made; it cannot make a bad incentive good. I would name the misalignment explicitly, quantify who bears the cost, and escalate to the person who owns the incentive. Using a lever to bypass that conversation would produce a yes that reverses later.

</details>

### Teach-Back

> **Explain the difference between liking and unity without notes.**

<details>
<summary>Model answer</summary>

Liking is warmth and similarity: we enjoy people who resemble us, compliment us, or cooperate with us. Unity is shared identity: we categorically belong to the same group. Liking says "I enjoy working with you." Unity says "we are the same kind of engineer." Unity is stronger because disagreeing threatens belonging, which is why co-creation and "we" framing outperform charm.

</details>

### One-Minute Recall

<details>
<summary>Seven levers, three diagnoses, four steps, one test</summary>

Seven: reciprocity, commitment and consistency, social proof, authority, liking, scarcity, unity. Three diagnoses: trust, ownership, peer proof. Four steps: read, prototype, present publicly, commit formally. One test: remove the lever and see whether the answer survives.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Using scarcity with a fake deadline | The team discovers the deadline was artificial and stops trusting future urgency | Use only real windows; state the cost of delay without inventing one |
| Borrowing authority from a title | The room complies in public and disengages in private | Lead with evidence, steel-man the alternative, and name your own proposal's weakness |
| Manufacturing social proof | A logo or a hand-picked testimonial collapses under scrutiny | Cite similar peers with verifiable results and let them describe the messy parts |
| Using reciprocity to create debt | People avoid you because the obligation feels unresolved | Ask for small reciprocal actions; let the debt clear |
| Escalating commitment past the evidence | Sunk-cost behavior continues a failing migration | Re-open the decision on current merits and name the trap |
| Invoking unity to silence dissent | Disagreement becomes disloyalty; bad news stops flowing | Separate shared identity from the evidence standard; reward dissent |

## Flashcards

<details>
<summary>1. What are the seven principles?</summary>

Reciprocity, commitment and consistency, social proof, authority, liking, scarcity, and unity.

</details>

<details>
<summary>2. What is the ethical test for influence?</summary>

Remove the lever and ask whether the person would still say yes. If not, the lever is doing the work and the offer needs fixing.

</details>

<details>
<summary>3. What are the three resistance diagnoses?</summary>

Trust deficit, ownership deficit, and social-proof gap. Each calls for a different lever.

</details>

<details>
<summary>4. What is the four-step commitment ladder?</summary>

Read the RFC, run the proof of concept, present the results publicly, commit formally. Each step is small, effortful, and visible.

</details>

<details>
<summary>5. Why is public commitment stronger than private commitment?</summary>

It becomes part of the person's identity and reputation, so changing course carries a social cost. Use it for follow-through, not for locking in a bad decision.

</details>

<details>
<summary>6. What is the lowball technique?</summary>

Get a commitment under favorable terms, then change the terms. The person complies because the commitment is already made. Defense: re-decide on current merits.

</details>

<details>
<summary>7. What is the difference between liking and unity?</summary>

Liking is similarity and warmth. Unity is shared identity. Unity is stronger because disagreement threatens belonging.

</details>

<details>
<summary>8. When is social proof strongest?</summary>

Under uncertainty, especially when the referenced peers are similar to the decision-maker. That is also when independent evidence matters most.

</details>

<details>
<summary>9. What is pluralistic ignorance?</summary>

A group privately doubts a decision but each person assumes the others support it, so nobody speaks. Break it by naming the uncertainty out loud.

</details>

<details>
<summary>10. How does authority-through-concession work?</summary>

Open by stating the strongest version of the opposing view. It signals genuine engagement and makes your subsequent argument more credible.

</details>

<details>
<summary>11. What is the difference between a gain frame and a loss frame?</summary>

A gain frame says what you will gain; a loss frame says what you will lose by not acting. Loss framing is more powerful, which is why real deadlines work.

</details>

<details>
<summary>12. When does scarcity become manipulation?</summary>

When the deadline or limited availability is manufactured to force a decision. Real scarcity is legitimate; fake urgency destroys trust.

</details>

<details>
<summary>13. What is reactance?</summary>

When freedom is restricted, desire for the restricted option increases. Mandates often trigger it, which is why preserving choice in framing matters.

</details>

<details>
<summary>14. What is the principal-engineer influence stack?</summary>

Give first (reciprocity, liking, unity), prove credibility (authority, social proof), then ask for commitment (consistency, scarcity), with the ethical test at every step.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ INFLUENCE — THE ONE-SCREEN MODEL                                     │
├──────────────────────────────────────────────────────────────────────┤
│ 7 LEVERS   Reciprocity · Commitment · Social proof · Authority       │
│            Liking · Scarcity · Unity                                 │
│ 3 DIAGNOSES Trust · Ownership · Peer proof                           │
│ 1 TEST      Remove the lever; does the answer survive?               │
├──────────────────────────────────────────────────────────────────────┤
│ GIVE        Reciprocity: expertise before the ask                    │
│             Liking: 30 minutes on their problem                      │
│             Unity: co-create the proposal; use "we"                  │
├──────────────────────────────────────────────────────────────────────┤
│ PROVE       Authority: steel-man + name your own weakness            │
│             Social proof: similar peers with results                 │
├──────────────────────────────────────────────────────────────────────┤
│ COMMIT      Ladder: read → prototype → present → commit              │
│             Scarcity: real window, real loss; no fake deadlines      │
├──────────────────────────────────────────────────────────────────────┤
│ DEFEND      Separate the gift, the relationship, and the deadline    │
│             from the merits of the decision                          │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You need to move a technical decision through people who do not report to you | You want a negotiation playbook for a live counterparty; read [Never Split the Difference](never-split-the-difference-voss.md) |
| You want to recognize manipulation by vendors, stakeholders, or internal politics | You want a general leadership model; read [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) |
| You are preparing behavioral answers about influence and stakeholder alignment | You need a technical architecture reference; this book is not that |

## Related

| Document | Connection |
|---|---|
| [Staff Engineer (Larson)](staff-engineer-larson.md) | The role context where influence without authority is the job |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | Organizational awareness and influence at staff level |
| [Never Split the Difference](never-split-the-difference-voss.md) | Tactical negotiation; complements reciprocity and concession |
| [Thinking, Fast and Slow](thinking-fast-and-slow-kahneman.md) | The cognitive shortcuts that make the principles work |
| [Influence and Persuasion (HBR)](influence-and-persuasion-hbr.md) | A shorter, overlapping collection; read this book first |
| [Pitch Anything](pitch-anything-klaff.md) | Frame control in high-stakes presentations |
| [The McKinsey Way](the-mckinsey-way-rasiel.md) | Fact-based, structured communication that amplifies authority |
| [Influence without authority](../../Leadership/principal-engineer-skills/03-influence-without-authority.md) | The repository's applied playbook |
| [Technical vision](../../Leadership/principal-engineer-skills/01-technical-vision.md) | Turning a direction into a coalition |
| [RFC writing](../../Leadership/principal-engineer-skills/02-rfc-writing.md) | The document that carries the argument |

## Confidence Check

- [ ] 1 — I recognize the seven principles
- [ ] 2 — I can explain the three resistance diagnoses
- [ ] 3 — I can draw the give-prove-commit model
- [ ] 4 — I can choose a lever for a real stakeholder
- [ ] 5 — I can defend the ethical line under pressure

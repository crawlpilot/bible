# Pitch Anything

> **One-line tension.** The room decides whether your idea is worth hearing before it decides whether the idea is good. Frame control wins that first decision.

**Book card:** Oren Klaff · 2011 · Persuasion and executive communication · **Tier C** · **60 sec / 10 min / 45 min**
**Best for:** Principal engineers pitching a platform bet, an RFC, or a vision to executives; behavioral answers about buy-in.
**Skip if:** You need live negotiation tactics under resistance; read [Never Split the Difference](never-split-the-difference-voss.md) first.
**Prerequisites:** [Influence (Cialdini)](influence-cialdini.md) · [Staff Engineer (Larson)](staff-engineer-larson.md)

> [!NOTE]
> Klaff's claim is narrow: a pitch is filtered by primitive threat detection before the analysis is evaluated. The book is a field manual for that filter, not a substitute for a strong idea.

## The 60-Second Version

### The Problem the Book Answers

An engineer's pitch is comprehensive, precise, caveat-rich, and logical. It is also filtered out before the logic is evaluated: detail reads as noise, caveats as weakness, and a request for approval as low status.

Klaff raised over $400 million using this method. Every message reaches the crocodile brain first, which asks only whether it is a threat, familiar, simple enough to summarise, and novel enough to matter.

### The Central Claim

The brain has three layers: neocortex for analysis, midbrain for social evaluation, and croc brain for survival. Every message passes the croc brain first. Frame, not content, decides what the room notices and what feels reasonable.

### The Mechanism in Three Moves

1. **Set the frame in the first 90 seconds.** Establish time, status, and novelty before content. After that, you operate inside someone else's frame.
2. **Build desire before justification.** Story creates tension, intrigue holds attention, prizing makes the outcome scarce. The hookpoint must arrive before minute 20.
3. **Ask for a binary decision while desire is open.** A clear yes or a clear reason why not beats "let me think about it". Never chase.

### The Strongest Counterargument

The method can read as manipulation. Klaff's defense: frame control always happens; the alternative is someone else's frame. The ethical line is a real prize and an idea that survives the analyst frame. That frame is correct before an audit board; STRONG is for decisions, not design review.

### One Sentence

Win the first 90 seconds with a frame, create desire before detail, and ask before minute 20.

> [!IMPORTANT]
> Desire precedes justification. If the room is not leaning in before you explain the design, the design will not rescue the pitch.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Capital raised | Over $400M | Klaff's stated track record; the method is field-tested. |
| Frame window | 90 sec | After this, the room's frame controls what feels reasonable. |
| Hookpoint deadline | 20 min | Interest does not last beyond 20 minutes; the ask must land inside it. |
| STRONG steps | 6 | Frame, story, intrigue, prize, hookpoint, decision. |
| Frame types | 6 | Power, time, analyst, intrigue, prize, moral authority. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[First 90 seconds] -->|sets| B[Frame]
    B -->|earns| C[Story: three beats]
    C -->|opens| D[Intrigue loops]
    D -->|creates| E[Prize and hookpoint]
    E -->|by minute 20| F{Binary ask}
    F -->|desire present| G[Decision]
    F -->|analyst frame| D

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B,C,D write
    class E storage
    class F risk
    class G read
```

The sequence is the model. The analyst branch is the failure path; return to intrigue with a micro-answer, not a full technical detour.

## The 10-Minute Tour

### Cluster 1 — The Filter and the Six-Step Pitch

The croc brain tests threat, familiarity, simplicity, and novelty or emotion. A technical pitch fails all four: no urgency, low-status presenter, dense content, suppressed emotion. Pass the filter, then earn the neocortex.

| STRONG step | Mechanism | Engineer's move |
|---|---|---|
| **S** — Setting the frame | Sets what feels reasonable | Bounded agenda, hard stop |
| **T** — Telling the story | Creates context | Was, changed, must be true |
| **R** — Revealing the intrigue | Open loops hold attention | Defer the counterintuitive finding |
| **O** — Offering the prize | Makes you scarce | Real scarcity: expertise, window, cohort |
| **N** — Nailing the hookpoint | Peak desire before reasons | Before minute 20; ask immediately |
| **G** — Getting a decision | Forces a position | Binary commitment or stated blocker |

The story ends at maximum tension. Klaff's payment example: designed in 2019 for 10K transactions per day, now 80K per day after 8× growth in 18 months, with three incidents last quarter traced to the design. Redesign next quarter on your terms, or as emergency surgery during an outage.

| Frame | Controls | Break it with |
|---|---|---|
| Power | Whose reality dominates | Stop, silence, "Let me give you a moment"; or the take-away move |
| Time | Urgency and lost opportunity | Hard stop; answer "bottom line" with three more minutes of context |
| Analyst | Shifts desire into audit | Validate, answer in one sentence, promise the appendix, return to the narrative |
| Intrigue | Attention past the novelty threshold | Counterintuitive facts, deferred reveals, surprising numbers, name-drop mysteries |
| Prize | Positions you as scarce | "Teams that want early access should tell me by Friday", not "I hope you'll approve" |
| Moral authority | Decision as organisational obligation | Separate your interest from the merit; name the cost of inaction |

The analyst frame is most dangerous because it feels like rigour. Symptoms: "how did you arrive at that number", "what about the edge case", "send the spreadsheet", eyes on laptops. Once auditing, the room is not buying.

### Cluster 2 — Status, Neediness, and the Big Idea

Status is local. The **local star** has the most relevant expertise in this context, not the most senior title. Establish it early: 18 months in the problem, 40 experiments, non-public findings.

Neediness kills the frame: restating after silence, "does that make sense", accommodating interruptions, following up twice, apologising for your time. Articulate your BATNA first so you are not pitching from scarcity. **Three no's:** "not sure yet", "need more information", then the real objection.

The **Big Idea**: for [audience], who are [dissatisfied or facing this challenge], my idea is [what it is]; unlike [alternative], it [differentiator]. Klaff's observability version runs 60 words: for teams owning 40+ microservices and spending 20–30% of time on incident response, it unifies trace, metric, and log correlation; unlike per-team patchwork, it gives any engineer one pane of glass within 5 minutes. It passes the filter without implementation detail.

**Hot cognition:** novel framing, status signal, emotional hook, logical support, ask. Engineers run the reverse and activate analysis before desire.

<details>
<summary>Reference tour — frame scripts, beta traps, status behaviour, full pitch stack</summary>

**Frame-setting.** "Thank you for making time — I know you're busy" and "I'll try to be brief" surrender the frame. Open instead: "I'll cover three things in 20 minutes. At the end you'll know whether this is relevant. Let's start."

**Beta traps** force a low-status position, usually disguised as courtesy: "let me catch everyone up on context", "walk us through your slides", "we only have 10 minutes", "let me add [senior person]", meeting in their territory, "how is this different from similar proposals", and "fill out the intake form". Reframe ten minutes: "Ten minutes is tight. I'll spend 5 on context and the idea; if it lands, we schedule 20 this week. If not, you've lost 5 minutes." For a deck request, send a one-page summary, not the deck without context.

**Alpha:** on time, specific availability, gentle humour at the situation, pause, speak last, disagree specifically. **Beta:** apologise, accommodate every schedule change, open with what they want, "does that make sense", adjust after first pushback, visible anxiety.

**Prize moves:** one migration of support; the path closes in 8 weeks; the 6-week window before payment expertise disperses; qualify ("works best for teams that have done X"); walk to Q2 at a different cost; $2.3M by Q4. Never chase: let the phone check, answer a derail briefly, let them leave.

**20-minute stack:** 0–2 frame; 2–7 story; 7–12 idea, intrigue, prize; 12–17 mechanism, proof; 17–20 prize, hookpoint; 20 ask. Auth: 5K to 120K users per day, three incidents in 90 days; the seam cut response 60%; three teams asked, two supported this quarter.

**Guards:** prizing becomes arrogance; 20 minutes means deleting 40 minutes of content, not summarising; every loop closes; weak ideas collapse; audit boards deserve the analyst frame.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Croc-brain filter | Opening any executive pitch | The room's job is technical validation | Novelty without substance |
| STRONG | A meeting must end in a decision | A design review needs full audit | Detail before desire |
| Frame control | Status or agenda is contested | A peer session needs equal footing | Dominance reads as insecurity |
| Prizing | Capacity or a window is genuinely scarce | You are replaceable and scarcity is invented | Fake scarcity destroys trust |
| Tension loops | Attention must survive past five minutes | You cannot close the loop in the session | An unclosed promise costs credibility |
| Binary ask | A real decision is available | No authority or real choice exists | A forced binary produces resentment |

## Apply It

### Scenario 1 — The Phone Check

> **Predict:** Ten minutes in, the VP who called the meeting checks their phone. Do you speed up, pause, or name it?

<details>
<summary>Reveal the model answer</summary>

Do not speed up; that treats the room's attention as your problem. Stop, hold silence, then say: "Let me give you a moment — this seems important." You reframe their rudeness as consideration and take the power frame back without aggression.

If it is chronic and no decision is at stake, use the take-away move: "If there are more pressing priorities, I'm happy to reschedule when we can give this the attention it deserves."

**What earns the point:** naming the behaviour without attacking the person, and preserving the option to walk away.

</details>

### Scenario 2 — Ten Minutes on the Calendar

> **Choose:** The exec says, "We only have 10 minutes — give us the highlights." What do you do?

| Option | Choice |
|---|---|
| **A** | Compress the 20-minute pitch into 10 minutes |
| **B** | Decline the meeting and ask for 20 minutes |
| **C** | Offer 5 minutes of context and the core idea, then schedule 20 minutes if it lands |
| **D** | Send the deck and let them read it first |

<details>
<summary>Reveal the answer</summary>

**C.** A and B accept the other party's frame. D lets them pre-judge without context. C respects their time, tests interest cheaply, and preserves a path to the full pitch: "Ten minutes is tight. I'll spend 5 on context and the core idea; if it lands, we schedule 20 this week. If not, you've lost 5 minutes."

**What earns the point:** changing the shape of the meeting instead of compressing the content.

</details>

### Checkpoint — Why the Data-First Pitch Fails

<details>
<summary>Your data is correct and the room is still unmoved. What went wrong?</summary>

The pitch never passed the croc brain's four filters. It offered no urgency, the presenter signalled low status, the content could not be reduced to one sentence, and emotion was stripped out for precision. The neocortex never evaluated the data because the older layer had marked it as noise.

The fix is sequencing: novelty and status first, then stakes, then the minimum technical detail that earns credibility.

</details>

### Interview Question — The Pitch That Failed

> **Interviewer:** "Tell me about a time you pitched something and it failed. What did you do differently?"

<details>
<summary>Model answer</summary>

I treated the meeting as a technical review and opened with the architecture. The room entered the analyst frame within five minutes, audited the design, found gaps I had not prepared for, and deferred. I had surrendered the frame, answered questions nobody asked, and filled silence with more detail.

The next attempt opened with a bounded agenda and a hard stop, told the story in three beats ending at the forcing event, and held one counterintuitive finding as a tension loop until the scope was clear. The ask was binary and named a real constraint. The decision landed.

**What earns the point:** naming the failed mechanism, not just the outcome, and showing a specific behavioural change.

</details>

## Flashcards

<details>
<summary>1. What are the three brain layers, and what does the croc brain test?</summary>

Neocortex (analysis), midbrain (social evaluation), crocodile brain (survival). It tests threat, familiarity, simplicity, and novelty or emotion. Every message is filtered there first.

</details>

<details>
<summary>2. What does STRONG stand for?</summary>

Setting the frame, Telling the story, Revealing the intrigue, Offering the prize, Nailing the hookpoint, Getting a decision. Six steps, in that order.

</details>

<details>
<summary>3. Name the six frames.</summary>

Power, time, analyst, intrigue, prize, and moral authority. Each controls a different part of what the room treats as important or reasonable.

</details>

<details>
<summary>4. What is the hookpoint, and when must it land?</summary>

The moment of peak desire, before the audience has every reason to want the outcome. It must arrive within 20 minutes. If it has not landed by minute 18, compress and ask.

</details>

<details>
<summary>5. What is prizing, and what kills it?</summary>

Prizing makes you the scarce resource the audience is qualifying for, not the petitioner. Neediness kills it: chasing, over-explaining, accommodating interruptions, following up more than once. Articulate your BATNA before the pitch.

</details>

## One-Screen Cheat Card

```text
┌─────────────────────────────────────────────────────────────────┐
│ PITCH ANYTHING — THE ONE-SCREEN MODEL                           │
├─────────────────────────────────────────────────────────────────┤
│ FILTER   Croc brain first: threat · familiar · simple · novel   │
│ WINDOWS  90 sec to set the frame · 20 min to the hookpoint      │
├─────────────────────────────────────────────────────────────────┤
│ STRONG   S Frame → T Story (3 beats) → R Intrigue → O Prize     │
│          → N Hookpoint → G Binary decision                      │
├─────────────────────────────────────────────────────────────────┤
│ FRAMES   Power · Time · Analyst · Intrigue · Prize · Moral      │
│ BREAK    Analyst: micro-answer, return to narrative             │
│          Power: stop, silence, name the interruption            │
│          Time: hard stop; context before the bottom line        │
├─────────────────────────────────────────────────────────────────┤
│ STATUS   Local star: most relevant expertise in this room       │
│ NEED     BATNA first; never chase; expect three no's            │
│ ETHICS   Real prize, real scarcity, idea survives the audit     │
└─────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You must move a platform bet or RFC through executives | You need live negotiation tactics; read [Never Split the Difference](never-split-the-difference-voss.md) |
| Your pitches are accurate and still lose to simpler proposals | You want the psychology behind compliance; read [Influence (Cialdini)](influence-cialdini.md) first |
| You are preparing an answer about a failed pitch or buy-in | You need structured problem solving; read [The McKinsey Way](the-mckinsey-way-rasiel.md) |

## Related

| Document | Connection |
|---|---|
| [Influence (Cialdini)](influence-cialdini.md) | The principles Klaff's frames exploit; both end at the same ethical test |
| [Never Split the Difference](never-split-the-difference-voss.md) | Tactical execution after the frame is set |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | The role context where pitching is part of the job |
| [The McKinsey Way](the-mckinsey-way-rasiel.md) | MECE structure and answer-first communication |
| [Influence without authority](../../Leadership/principal-engineer-skills/03-influence-without-authority.md) | The applied playbook for decisions without a title |
| [Executive communication](../../ProjectManagement/stakeholder/01-exec-communication.md) | Meeting shape and message discipline for senior audiences |

## Confidence Check

- [ ] 1 — I recognize the croc brain, frames, and STRONG
- [ ] 2 — I can explain why data-first pitches fail
- [ ] 3 — I can draw the six-step pitch sequence
- [ ] 4 — I can reframe a beta trap and deliver a binary ask
- [ ] 5 — I can diagnose a failed pitch and name what I would change

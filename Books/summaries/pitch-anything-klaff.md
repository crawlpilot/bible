# Pitch Anything

> **One-line tension.** The room decides whether your idea is worth hearing before it decides whether the idea is good. Frame control wins that first decision.

**Book card:** Oren Klaff · 2011 · Persuasion and executive communication · **Tier C** · **60 sec / 10 min / 45 min**
**Best for:** Principal engineers pitching a platform bet, an RFC, or a technical vision to executives; behavioral answers about buy-in and failed pitches.
**Skip if:** You need live negotiation tactics under resistance; read [Never Split the Difference](never-split-the-difference-voss.md) first.
**Prerequisites:** [Influence (Cialdini)](influence-cialdini.md) · [Staff Engineer (Larson)](staff-engineer-larson.md)

> [!NOTE]
> Klaff's claim is narrow: a pitch is filtered by primitive threat detection before the analysis is evaluated. The book is a field manual for that filter, not a substitute for a strong idea. The methods amplify a good pitch; they cannot rescue a bad one.

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] STRONG and the six frames
- [ ] The toolkit
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the filter, the six moves, and the 20-minute rule |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Set a frame, build a story, and survive a beta trap |
| 45 min | [The toolkit](#the-toolkit) | Diagnose a failing pitch and choose the right frame reset |

## The 60-Second Version

### The Problem the Book Answers

An engineer's pitch is comprehensive, precise, caveat-rich, and logically sound. It is also filtered out before the logic is evaluated. The audience reads detail as noise, caveats as weakness, and a request for approval as low status.

Klaff raised over $400 million using this method. His explanation: every message reaches the crocodile brain first, and that layer only asks whether the message is a threat, familiar, simple enough to summarise, and novel enough to matter.

### The Central Claim

The brain has three layers: the neocortex for analysis, the midbrain for social evaluation, and the croc brain for survival. Every message passes the croc brain first. Frame, not content, decides what the room notices, how it interprets the message, and what feels reasonable.

### The Mechanism in Three Moves

1. **Set the frame in the first 90 seconds.** Establish time, status, and novelty before the content. After that window, you operate inside someone else's frame.
2. **Build desire before justification.** Story creates tension, intrigue holds attention, and prizing makes the outcome scarce. The hookpoint of peak desire must arrive before minute 20.
3. **Ask for a binary decision while desire is open.** A clear yes-or-no, or a clear reason why not, beats "let me think about it". Never chase.

### The Strongest Counterargument

The method can read as manipulation. Klaff's defense is that frame control is always happening; the alternative is to leave the frame to someone else. The ethical line is that the prize must be real and the idea must survive the analyst frame. That frame is also correct in a technical review board whose job is to validate rather than be persuaded. STRONG is for pitching decisions, not for rigorous design review.

### One Sentence

Win the first 90 seconds with a frame, create desire before detail, and ask for a decision before minute 20.

> [!IMPORTANT]
> Desire precedes justification. If the room is not leaning in before you explain the design, the design will not rescue the pitch.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Capital raised | Over $400M | Klaff's stated track record; the method is presented as field-tested. |
| Frame window | 90 sec | After this, the room's frame controls what feels reasonable. |
| Hookpoint deadline | 20 min | Genuine interest does not last beyond 20 minutes; the ask must land inside it. |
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

The sequence is the model: each move earns the right to the next. The analyst branch is the failure path; return to intrigue with a micro-answer, not a full technical detour.

## The 10-Minute Tour

### Cluster 1 — The Filter and STRONG

The croc brain applies four tests: is this a threat, is it familiar or boring, can it be reduced to a simple summary, and is there novelty or emotion. A technical pitch fails all four at once: no urgency, low-status presenter, dense content, suppressed emotion. Pass the filter first, then earn the neocortex.

| STRONG step | Mechanism | Engineer's move |
|---|---|---|
| **S** — Setting the frame | Controls what is noticed and what feels reasonable | Open with a bounded agenda and a hard stop, not an apology |
| **T** — Telling the story | Creates the emotional context for the ask | The world as it was, what changed, what must now be true |
| **R** — Revealing the intrigue | Open loops the croc brain cannot ignore | Withhold the counterintuitive finding until the scope lands |
| **O** — Offering the prize | Makes you the scarce resource, not the petitioner | Name real scarcity of expertise, window, or cohort |
| **N** — Nailing the hookpoint | Peak desire before the reasons | Reach it before minute 20; ask immediately after |
| **G** — Getting a decision | Forces a position instead of a polite deferral | Ask for a binary commitment or a stated blocker |

The story ends at maximum tension. Klaff's payment example: a service designed in 2019 for 10K transactions per day, now at 80K per day after 8× growth in 18 months, with three incidents in the last quarter traced to the 2019 design. The question is whether to redesign on your terms next quarter or as emergency surgery during an outage.

### Cluster 2 — The Six Frames

| Frame | What it controls | Break it with |
|---|---|---|
| Power | Whose reality dominates the room | Stop, use silence, then "Let me give you a moment — this seems important"; or use the take-away move |
| Time | Urgency and the cost of lost opportunity | Open with a hard stop; defend "just give us the bottom line" with three more minutes of context |
| Analyst | Shifts the room from desiring to auditing | Validate the question, give a one-sentence answer, promise the appendix, return to the narrative |
| Intrigue | Sustains attention past the novelty threshold | Counterintuitive facts, deferred reveals, surprising numbers, name-drop mysteries |
| Prize | Positions you as the scarce, desirable resource | Replace "I hope you'll approve" with "teams that want early access should tell me by Friday" |
| Moral authority | Frames the decision as an organisational obligation | Separate your personal interest from the proposal's merit and name the cost of inaction |

The analyst frame is the most dangerous for engineers because it feels like rigour. Once the audience is auditing, it is no longer buying. The response is a micro-answer, not a full specification.

### Cluster 3 — Status, Neediness, and the Big Idea

Status is local. The **local star** is not the most senior person in the room; it is the person with the most relevant expertise in this context. Establish that dimension early: 18 months in the problem space, 40 experiments, and specific non-public findings.

Neediness is the frame-killer: restating after silence, asking "does that make sense", accommodating every interruption, following up more than once, apologising for your time. Articulate your BATNA before the pitch so you are not pitching from scarcity. The **three no's rule**: the first no means "not sure yet", the second means "need more information", and the third is the real objection worth engaging.

A genuinely new idea needs the four-part **Big Idea**: for [target audience], who are [dissatisfied with or facing this challenge], my idea is [what it is], unlike [existing alternative] it [key differentiator]. Klaff's observability example runs 60 words: for teams owning 40+ microservices and spending 20–30% of their time on incident response, the platform provides unified trace, metric, and log correlation; unlike the per-team patchwork, it gives any engineer a single pane of glass within 5 minutes. It passes the filter without explaining implementation.

**Hot cognition** is the sequence behind this: novel framing, status signal, emotional hook, logical support, then the ask. The typical engineer runs the reverse order and activates analysis before desire.

<details>
<summary>Reference tour — frame scripts, beta traps, status behaviour, full pitch stack</summary>

**Frame-setting lines**

```text
WRONG: "Thank you so much for making time — I know you're all busy..."
WRONG: "I'll try to be brief..."
WRONG: "Feel free to ask questions at any time..."
RIGHT: "I'll cover three things in the next 20 minutes. At the end, you'll know
        exactly whether this is relevant to you. Let's get started."
```

**Beta traps** force a low-status position, usually disguised as courtesy or process.

| Trap | What it does |
|---|---|
| "Let me catch everyone up on context" | Casts you as the room's briefing subordinate |
| "Walk us through your slides" | Hands pacing control to the audience |
| "We only have 10 minutes" | Forces compression before desire exists |
| "Let me add [senior person] to this call" | Resets status mid-pitch in the newcomer's favour |
| Their territory and seating | Encodes you as the visitor |
| "How is this different from similar proposals?" | Makes you define yourself relative to alternatives |
| "Fill out the intake form first" | Frames you as one of many requests |

Reframe rather than comply. For ten minutes: "Ten minutes is tight for the decision you'll need to make. I'll spend 5 minutes on context and the core idea. If it's interesting, we schedule 20 minutes this week. If not, you've lost 5 minutes." For a deck request: send a one-page summary, because the deck needs the context you will set in the room.

| Alpha behaviour | Beta behaviour |
|---|---|
| Start and end on time regardless of who is present | Apologise for your time or presence |
| Give specific availability ("Tuesday 2pm or Thursday morning") | Accommodate every schedule change |
| Make gentle fun of the situation, not the person | Open with what the audience wants to hear |
| Pause before answering | Ask "does that make sense?" |
| Speak last in a debate | Adjust after the first pushback |
| Disagree specifically | Let preparation show as anxiety |

**Prizing language**

```text
"I hope you'll consider approving this"
→ "Teams that want early access should let me know by Friday"

"I really need your support"
→ "This succeeds with or without this team — the question is whether you
   want to shape the outcome or inherit it"

"Is there anything I can do to get you comfortable?"
→ "What would need to be true for this team to be the right partner?"

"I'm available whenever works for you"
→ "I have Tuesday at 2pm or Thursday morning — which works?"
```

**The 20-minute stack:** 0–2 frame and status; 2–7 story in three beats; 7–12 Big Idea, intrigue, and prize signal; 12–17 minimum mechanism and social proof; 17–20 prize and hookpoint; minute 20 binary ask. Klaff's auth example: built in 2020 for 5K users per day, now 120K per day, three incidents in 90 days traceable to the design. The seam approach cut incident response time by 60%. Three teams asked to join the first cohort; two can be supported this quarter.

**Guards:** prizing tips into arrogance when it signals contempt; cutting to 20 minutes means deleting content, not summarising the 40 minutes you brought; every intrigue loop must close; the frames collapse if the idea is weak; the analyst frame is correct before an audit board.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Croc-brain filter | Opening any executive pitch | The room's job is technical validation | Novelty without substance; the idea fails on inspection |
| STRONG | A meeting must end in a decision | A design review needs full technical audit | Detail before desire; the analyst frame takes over |
| Frame control | Status or agenda is contested | A peer working session needs equal footing | Dominance reads as insecurity |
| Prizing | Capacity, expertise, or a window is genuinely scarce | You are replaceable and the scarcity is invented | Fake scarcity destroys trust |
| Tension loops | Attention must survive past five minutes | You cannot close the loop in the session | An unclosed promise costs credibility |
| Binary ask | A real decision is available | No authority or no real choice exists | A forced binary produces resentment |

## Apply It

### Scenario 1 — The Phone Check

> **Predict:** Ten minutes in, the VP who called the meeting checks their phone. Do you speed up, pause, or name it?

<details>
<summary>Reveal the model answer</summary>

Do not speed up; that treats the room's attention as your problem. Stop, hold silence, then say: "Let me give you a moment — this seems like it might be important." You reframe their rudeness as your consideration and take the power frame back without aggression.

If it is chronic and no decision is at stake, use the take-away move: "I want to make sure this is a good use of everyone's time. If there are more pressing priorities, I'm happy to reschedule when we can give this the attention it deserves." The offer must be genuine.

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

**C.** A and B both accept the other party's frame. D lets them pre-judge without the context you would set in the room. C reframes the constraint: it respects their time, tests interest at low cost, and preserves a path to the full pitch. The script from the book: "Ten minutes is tight for the decision you'll need to make. I'll spend 5 minutes on context and show you the core idea. If it's interesting, we schedule 20 minutes this week. If not, you've lost 5 minutes."

**What earns the point:** changing the shape of the meeting instead of compressing the content.

</details>

### Checkpoint — Why the Data-First Pitch Fails

<details>
<summary>Your data is correct and the room is still unmoved. What went wrong?</summary>

The pitch never passed the croc brain's four filters. It offered no urgency, the presenter signalled low status, the content could not be reduced to one sentence, and the emotion was stripped out in favour of precision. The neocortex never got a chance to evaluate the data because the older layer had marked the message as background noise.

The fix is sequencing, not more evidence: novelty and status first, then emotional stakes, then the minimum technical detail that earns credibility.

</details>

### Interview Question — The Pitch That Failed

> **Interviewer:** "Tell me about a time you pitched something and it failed. What did you do differently?"

<details>
<summary>Model answer</summary>

I treated the meeting as a technical review and opened with the architecture. The room went into the analyst frame within five minutes: they audited the design, found gaps I had not prepared for, and deferred the decision. I had surrendered the frame at the start, answered questions nobody had asked yet, and signalled neediness by filling every silence with more detail.

I changed the next attempt: a bounded agenda and a hard stop, the story in three beats ending at the forcing event, and one counterintuitive finding held as a tension loop until the scope was clear. The ask was binary and named a real resource constraint. The decision landed in that meeting.

**What earns the point:** naming the failed mechanism, not just the outcome, and showing a specific behavioural change.

</details>

## Flashcards

<details>
<summary>1. What are the three brain layers, and what does the croc brain test?</summary>

Neocortex (analysis), midbrain (social evaluation), crocodile brain (survival). The croc brain tests threat, familiarity, simplicity, and novelty or emotion. Every message is filtered there first.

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

The moment of peak desire, before the audience has been given every reason to want the outcome. It must arrive within 20 minutes. If it has not landed by minute 18, compress and ask.

</details>

<details>
<summary>5. What is prizing, and what kills it?</summary>

Prizing makes you the scarce resource the audience is qualifying for, not the petitioner. Neediness kills it: chasing, over-explaining, accommodating every interruption, following up more than once. Articulate your BATNA before the pitch.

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
| [Influence (Cialdini)](influence-cialdini.md) | The principles Klaff's frames exploit; both books end at the same ethical test |
| [Never Split the Difference](never-split-the-difference-voss.md) | Tactical execution after the frame is set |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | The role context where pitching is part of the job |
| [The McKinsey Way](the-mckinsey-way-rasiel.md) | MECE structure and answer-first communication for the story and Big Idea |
| [Influence without authority](../../Leadership/principal-engineer-skills/03-influence-without-authority.md) | The applied playbook for moving decisions without a title |
| [Technical vision](../../Leadership/principal-engineer-skills/01-technical-vision.md) | Turning the pitch into a durable direction |
| [Executive communication](../../ProjectManagement/stakeholder/01-exec-communication.md) | Meeting shape and message discipline for senior audiences |

## Confidence Check

- [ ] 1 — I recognize the croc brain, frames, and STRONG
- [ ] 2 — I can explain why data-first pitches fail
- [ ] 3 — I can draw the six-step pitch sequence
- [ ] 4 — I can reframe a beta trap and deliver a binary ask
- [ ] 5 — I can diagnose a failed pitch and name what I would change

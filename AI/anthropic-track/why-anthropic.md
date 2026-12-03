# Why Anthropic: Mission, Safety and Values Prep

**Purpose:** prepare for the "why Anthropic", values and mission questions that come up in the recruiter screen, the hiring manager round and the behavioral round.
**Status:** Facts below are sourced (as of 2026-12-03). Every `[YOUR VIEW]` marker needs your own words. A memorized answer reads as memorized, and Anthropic interviewers weigh honesty heavily.

---

## 1. What they're actually testing

| Signal | What a strong answer shows | What a weak answer looks like |
|---|---|---|
| Mission alignment | You've thought about why safety matters *to the engineering you'd do* | "AI is the future and Claude is the best model" |
| Honesty and calibration | You state real views, including disagreements, with reasons | Uncritical praise; agreeing with everything |
| Low ego, collaboration | You care about the outcome more than credit | Stories that are all "I" with no team |
| Judgment under uncertainty | You can hold "this could go very well or very badly" without dismissing either | Doom or hype, nothing in between |

---

## 2. Facts to know cold (with sources)

### Responsible Scaling Policy (RSP)
- **RSP v3.0 was announced 2026-02-24** ([Anthropic](https://www.anthropic.com/news/responsible-scaling-policy-v3)).
- Mechanisms, per [GovAI's analysis (Mar 2026)](https://www.governance.ai/analysis/anthropics-rsp-v3-0-how-it-works-whats-changed-and-some-reflections):
    - Capability thresholds in revised risk categories: "high-stakes sabotage" was added, chem/bio was split into novel and non-novel, and the AI R&D thresholds were merged into one.
    - The escalating ASL ladder was dropped. Only the next level's mitigations are specified in advance.
    - Unilateral commitments are separated from industry-wide recommendations.
- Transparency: Risk Reports every 3–6 months, external review in some cases, and a public, nonbinding Frontier Safety Roadmap ([Anthropic](https://www.anthropic.com/news/responsible-scaling-policy-v3)).
- **What changed and the criticism:** v3 dropped the earlier pause commitment and moved higher-level mitigations from commitments to recommendations. Anthropic cited ambiguous thresholds and the collective-action problem. GovAI and others argued this weakens trust and relies on self-reporting ([GovAI](https://www.governance.ai/analysis/anthropics-rsp-v3-0-how-it-works-whats-changed-and-some-reflections)).

> **Expect this question:** *"What do you think of the RSP v3 changes?"* There is no safe canned answer. Have a real position with a reason and an acknowledgement of the other side. `[YOUR VIEW]`

### Constitutional AI
- Training approach from Anthropic's 2022 paper: the model critiques and revises its own outputs against a written set of principles, then is trained with RL from AI feedback (RLAIF) instead of relying only on human preference labels ([paper](https://arxiv.org/abs/2212.08073)).
- Engineering angle you can speak to: it turns a policy ("be helpful, honest, harmless") into a **specification that drives a pipeline**. That is the same move as policy-as-code in release gates.

### Interpretability and alignment research
- Know one recent Anthropic research result well enough to explain it in 2 minutes and say why it matters to production systems. `[YOUR PICK: read 1–2 posts at anthropic.com/research and note the title and date here]`

---

## 3. Your answers (fill these in, out loud, then write them down)

### "Why Anthropic?" (60–90 seconds)
Structure: **personal reason → what you saw → what you'd build.**
1. *Personal:* `[YOUR VIEW: a moment that made AI safety or reliability real to you. Your OTel/Temporal work on auditability and governance is a natural bridge: "I've spent years building systems where you can prove what happened and why."]`
2. *What you saw:* `[YOUR VIEW: something specific Anthropic did, such as a policy, a paper, or a product decision, and why it mattered to you]`
3. *What you'd build:* `[YOUR VIEW: tie to the role, e.g. "agent infrastructure where safety is a property of the platform, not of each team's diligence": the same leverage argument as your OTel story]`

### "What's the biggest risk from AI?" / "Do you think AI could be dangerous?"
- Give a calibrated view with a mechanism, not a slogan. `[YOUR VIEW]`
- Bridge to what engineers control: evals, sandboxing, monitoring, access control, staged rollouts. See [`../../HLD/designs/llm-evaluation-platform.md`](../../HLD/designs/llm-evaluation-platform.md) and [`../../HLD/designs/agent-execution-platform.md`](../../HLD/designs/agent-execution-platform.md).

### "Tell me about a time you put safety or correctness ahead of speed"
- Use a real story (story bank slot 10). Candidates from your Body_Of_Work: the 4-week dual-emit parity phase in the OTel migration, and enforcing maker ≠ checker in code. `[CONFIRM which is truest]`

### "What would you disagree with Anthropic about?"
- They want an honest, reasoned disagreement, delivered respectfully. `[YOUR VIEW]`

### "Why leave [current company]?"
- Forward-looking, no complaints. `[YOUR VIEW]`

---

## 4. Questions to ask them
- "How do safety requirements show up in day-to-day engineering decisions on this team? Can you give me a recent example where they changed a design?"
- "What does a principal engineer here own that nobody else would?"
- "How do you decide when an internal tool or platform is reliable enough for research teams to depend on?"
- "What's something the team believed a year ago that it no longer believes?"

---

## 5. Rules for the room
- **No AI assistance in interviews or take-homes** unless explicitly allowed. This is stated in Anthropic's candidate guidance, as reported by [Educative](https://www.educative.io/guide/anthropic-interview-process).
- Say "I don't know" when you don't. Calibration is the signal.
- Don't over-claim familiarity with research you skimmed. Pick one thing and know it properly.

# My Story Bank

Real stories from my own career, built for principal/staff loops at FAANG and Anthropic. Unlike [`../sstar-examples/`](../sstar-examples/), which are templates with placeholder companies, every story here must be **true and mine**.

**How to use this folder**
1. Fill every `[CONFIRM: …]` marker in a story. Facts only you know: your role, who pushed back, what went wrong.
2. Rehearse the 30-second version out loud until it is under 40 seconds.
3. Rehearse the full SSTAR in 3–4 minutes, then the deep-dive table cold.
4. Aim for **8–10 stories** covering the theme matrix below. Each story should cover 2–3 themes, so no theme depends on a single story.

---

## Stories

| # | Story | Status | Primary themes |
|---|---|---|---|
| 01 | [Observability migration: CloudWatch → OpenTelemetry](01-otel-observability-migration.md) | Draft, needs `[CONFIRM]` | Influence without authority, org leverage, cost |
| 02 | [Durable maker-checker workflow on Temporal](02-temporal-maker-checker.md) | Draft, needs `[CONFIRM]` | Technical bet, simplification, compliance |
| 03 | [Global metrics platform on Thanos: vision and phased rollout](03-thanos-metrics-platform-vision.md) | Draft, needs `[CONFIRM]` | Technical vision, ambiguity, phased delivery |
| 03b | `[needed]` A failure or a decision you reversed | Not started | Failure, ownership, learning |
| 04 | `[needed]` A conflict with a peer, PM or leader | Not started | Disagree and commit, conflict |
| 05 | `[needed]` Someone you grew (mentoring, a promotion, a hard feedback conversation) | Not started | Developing others |
| 06 | `[needed]` A production incident you led | Not started | Ownership under pressure, bias for action |
| 07 | `[optional]` A second ambiguity story (03 covers this theme) | Not started | Ambiguity |
| 08 | `[needed]` Saying no / stopping a project | Not started | Judgment, prioritization |
| 09 | `[optional]` Raising the hiring or quality bar | Not started | Insist on high standards |
| 10 | `[optional]` A time you put safety or correctness above speed | Not started | Anthropic values, integrity |

---

## Theme coverage matrix

✅ covered by a drafted story · ◐ partially · ✗ gap

| Theme | What it maps to | 01 OTel | 02 Temporal | 03 Thanos | Gap? |
|---|---|---|---|---|---|
| Influence without authority | Meta, Google leadership; Amazon *Earn Trust* | ✅ | ◐ | ✅ | |
| Technical judgment / big bet | All; Amazon *Are Right, A Lot* | ✅ | ✅ | ✅ | |
| Cost / doing more with less | Amazon *Frugality* | ✅ | | ◐ | |
| Dive deep | Amazon *Dive Deep*; Anthropic project deep dive | ✅ | ✅ | ✅ | |
| Long-term thinking | Amazon *Think Big*; Google strategy | ✅ | ◐ | ✅ | |
| Simplification | Amazon *Invent and Simplify* | ◐ | ✅ | | |
| Quality / standards | Amazon *Insist on the Highest Standards* | ◐ | ✅ | ◐ | |
| **Failure / mistake** | All loops; Anthropic honesty | ◐ reflection only | ◐ reflection only | ◐ reflection only | **✗ need story 03b** |
| **Conflict / disagree and commit** | Amazon *Have Backbone*; Meta | | ◐ only if true | | **✗ need story 04** |
| **Developing others** | Amazon *Hire and Develop*; Google leadership | | | | **✗ need story 05** |
| **Pressure / incident** | Amazon *Bias for Action*, *Ownership* | | | | **✗ need story 06** |
| **Ambiguity** | Google, Meta staff+ signal | ◐ | | ✅ | covered by 03 |
| Customer focus | Amazon *Customer Obsession* | | ◐ (business users) | ◐ (internal teams) | ◐ |
| Why this company / mission | Anthropic; all | | | | separate note (plan step 3) |

**Reading the matrix:** the three Body_Of_Work projects are strong *technical* and *vision* stories. They are thin on the *people* themes (conflict, failure, developing others, incidents) that decide behavioral rounds. The failure, conflict, growth and incident stories are the priority.

---

## What I need to write stories 03–08

One line each is enough to start. Claude can draft the SSTAR from it and mark what to confirm.

- **Failure:** a project, launch or design that went wrong, and what you owned.
- **Conflict:** a disagreement with a peer engineer, PM, manager or another team. What was at stake and how it ended.
- **Growth:** someone you mentored, gave hard feedback to, or helped get promoted.
- **Incident:** an outage or security issue you led or were central to.
- **Ambiguity:** a problem nobody owned that you picked up.
- **Saying no:** a project you stopped, descoped or redirected.

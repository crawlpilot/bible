# SSTAR Examples

> Nine principal-engineer-calibrated behavioral stories written in Situation, Strategy, Task, Action, Result format, each with interviewer probes. Use them as structures to adapt to your own experience, not as scripts to recite.

## Documents

| File | Story theme | What it covers | Why it matters |
|---|---|---|---|
| [incident-commander-pe-story.md](incident-commander-pe-story.md) | Incident leadership | A checkout payment SEV-1 that escalates to SEV-0, splitting incident commander from technical lead, mitigating before root cause, and executive communication. | The highest-frequency senior behavioral question; demonstrates judgment under time pressure and quantified SLO stakes. |
| [security-incident-technical-lead.md](security-incident-technical-lead.md) | Security crisis | Exposed API key making 4.2 million requests to a PII endpoint, parallel containment/investigation/communication tracks, and GDPR/CCPA notification decisions. | Tests cross-functional crisis leadership with Legal, CISO, and engineering, where scope is unknown and disclosure has consequences. |
| [building-consensus-on-architectural-decision.md](building-consensus-on-architectural-decision.md) | Influence and decision-making | Service mesh versus shared library, a three-month stalemate, criteria-first evaluation, an ADR, and disagree-and-commit. | Shows how to break a tie between strong engineers without losing the team. |
| [driving-technical-standard-without-authority.md](driving-technical-standard-without-authority.md) | Influence without authority | Standardizing OpenTelemetry across 12 teams using four observability stacks, with cost data, a phased path, and a low-friction instrumentation library. | The canonical "influenced without authority" story, sustained over multiple quarters. |
| [technical-debt-negotiation-with-product.md](technical-debt-negotiation-with-product.md) | Negotiation and business framing | A 14 TB PostgreSQL layer with 38 tables serving 22 product surfaces, translated into incident cost and velocity tax, funded as 20 percent capacity for six months. | Demonstrates translating technical risk into a business case product leaders can approve. |
| [stopping-wrong-direction-project.md](stopping-wrong-direction-project.md) | Technical courage | A transformer recommendation rewrite nine months and $1.4M into a slipping timeline, assessed honestly, stopped, and replaced with a cheaper path. | Tests intellectual honesty and sunk-cost courage, which most candidates cannot show. |
| [monolith-to-microservices-migration.md](monolith-to-microservices-migration.md) | Multi-year execution | A 2.1-million-line Java monolith across 14 teams, a strangler-fig extraction of order management, and a migration platform built for reuse. | Shows architectural sequencing, rollback at every phase, and influence across org boundaries. |
| [platform-roadmap-and-stakeholder-buyin.md](platform-roadmap-and-stakeholder-buyin.md) | Vision and stakeholder buy-in | A two-year developer-experience roadmap anchored on DORA metrics, with a 47-minute deploy cycle, 23 percent CI flakiness, and phased funding. | Demonstrates 2-3 year technical vision translated into business outcomes and defended quarterly. |
| [mentoring-struggling-senior-engineer.md](mentoring-struggling-senior-engineer.md) | Coaching and development | A senior engineer passed over twice for staff, diagnosed through observation, and coached over 6-12 months toward cross-team influence. | Covers growing people at or near your level, not just juniors, which is the principal-level version of the question. |

## Reading Order

1. [incident-commander-pe-story.md](incident-commander-pe-story.md) — the clearest calibration for PE scope and quantified stakes.
2. [security-incident-technical-lead.md](security-incident-technical-lead.md) — adds cross-functional and regulatory complexity.
3. [building-consensus-on-architectural-decision.md](building-consensus-on-architectural-decision.md) — moves from crisis to deliberate influence.
4. [driving-technical-standard-without-authority.md](driving-technical-standard-without-authority.md) — extends influence across many teams over time.
5. [technical-debt-negotiation-with-product.md](technical-debt-negotiation-with-product.md) — practices business framing and negotiation.
6. [stopping-wrong-direction-project.md](stopping-wrong-direction-project.md) — adds courage and sunk-cost judgment.
7. [monolith-to-microservices-migration.md](monolith-to-microservices-migration.md) — the long-horizon architecture story.
8. [platform-roadmap-and-stakeholder-buyin.md](platform-roadmap-and-stakeholder-buyin.md) — the vision and funding story.
9. [mentoring-struggling-senior-engineer.md](mentoring-struggling-senior-engineer.md) — finishes with people development.

## How to Use This Section

- Read one story, close the file, and rewrite it in your own facts; the company names and metrics here are illustrative templates, not your history.
- For each story, be able to state the situation in 30 seconds, the strategy in one sentence, and the result with two numbers.
- Rehearse the follow-up probes out loud; the interviewer will push on what you personally did versus the team.
- Build a story matrix: map each of your real experiences to influence, conflict, incident, ambiguity, scale, and people development so no prompt is uncovered.
- Produce a one-page outline per story with stakes, decision, trade-off, result, and what you would do differently.

## Gap List

- The stories use anonymized companies and illustrative numbers; every figure must be replaced with verified personal experience before use.
- No story centers on a genuine failure or reversal where the outcome was negative and the learning changed subsequent behavior.
- No story covers hiring, org design, or performance calibration, which are common principal-engineer probes.
- No story involves conflict with a peer principal or a decision you did not own, where the final call went against you.

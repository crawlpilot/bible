# Story 02 — Durable Maker-Checker Workflow on Temporal

**Source project:** [`Body_Of_Work/maker-checker-temporal-workflow.md`](../../Body_Of_Work/maker-checker-temporal-workflow.md)
**Status:** Draft. Every `[CONFIRM: …]` marker is a fact only you know. Replace or delete it before you rehearse.
**Primary themes:** Technical judgment on a new dependency · Simplifying a fragile system · Data quality / compliance
**Secondary themes:** Dive deep · Disagree and commit · Operational ownership

> **Honesty rule.** Every number and every person in this story must be real. If a figure is an estimate, say "roughly" in the room.

---

## The 30-second version

*"We mapped our catalog to competitor products through an automated matcher, then a human maker, then an independent auditor. A process could take days. It was built as a 9-state database state machine with cron jobs, and it lost state on crashes. The audit trail was only 78% complete. I made the case for modelling each mapping as a Temporal workflow. Timeout logic went from about 400 lines of cron and polling to about 15. Audit completeness went to 100%, and adding a state dropped from about 3 days to about 4 hours."*

---

## Version A — "Tell me about a time you introduced a new technology / made a significant technical bet"

### S — Situation
- Business: competitive intelligence. Product mappings feed price comparison and assortment decisions. `[CONFIRM: volume — mappings per day/week, number of analysts]`
- Process: automated match (UPC/GTIN, fuzzy title, attributes, image) → Mapping Analyst (maker) → Audit Analyst (checker), with SLAs of 48h and 24h per human step.
- Existing system: REST calls between services + a DB-backed state machine (9 states), cron jobs to detect SLA breaches, retry logic scattered across services, audit reconstructed by joining 6 tables.
- Pain: crashes mid-transition lost state; SLA breaches detected up to ~15 minutes late; audit trail ~78% complete, which is a compliance problem. `[CONFIRM: was there a specific audit finding or incident that forced the issue?]`
- My role: `[CONFIRM: title; did you own this system or come in from outside?]`

### S — Strategy
Reframe the problem. We had not built a broken state machine. We were **rebuilding a workflow engine by hand, badly**: durable state, timers, retries, history. The choice was to keep paying that tax in every new feature or adopt a system whose whole job is durable execution.

I evaluated options with the team `[CONFIRM: which ones you actually considered — e.g. hardening the DB state machine, AWS Step Functions, Camunda, Temporal]` and argued for Temporal because:
- Human steps that wait for days map directly to signals + `Workflow.await` with a timer. No sweeper jobs.
- Event history gives a tamper-evident audit log as a by-product.
- The workflow code *is* the state machine: readable, unit-testable, versioned.

The cost I named up front: **a new stateful cluster to operate, and a programming model (determinism) the team didn't know.**

### T — Task
- Make the build-vs-adopt decision and get it accepted. `[CONFIRM: who had to agree — EM, architecture review, SRE/ops who would run the cluster?]`
- Design the workflow, identity/idempotency and audit model.
- Get the team productive on Temporal's determinism rules without production incidents.

### A — Action
1. **Wrote an ADR comparing the DB state machine to Temporal**, with the operational cost on the page, not hidden. `[CONFIRM: managed Temporal Cloud or self-hosted?]`
2. **Designed for correctness first:**
   - One workflow per product mapping lifecycle; workflow ID = product ID, so a duplicate start is idempotent.
   - Maker ≠ Checker enforced in the signal handler (the 4-eyes rule lives in code, not in policy docs).
   - Two-layer audit: Temporal history as the tamper-evident record, plus an application-level trail for business reasons and free-text comments.
3. **Taught the determinism rules explicitly**: no system clock, random or I/O in workflow code; all side effects in activities. `[CONFIRM: did you write a checklist, run a session, add a replay test in CI?]`
4. **Built the operational story before launch**: alerts on schedule-to-start latency, stuck-in-state counts per SLA, auto-mapping rate and audit rejection rate; a runbook for querying, signalling and (last resort) terminating a workflow.
5. `[CONFIRM: how you migrated in-flight mappings from the old system — drain, dual-run, or cutover?]`

### R — Result
| Metric | Before | After |
|---|---|---|
| Audit trail completeness | ~78% | 100% (event-sourced) |
| SLA breach detection | up to ~15 min late (cron) | exact (durable timer) |
| Timeout logic | ~400 lines (cron + polling + DLQ) | ~15 lines |
| Time to add a workflow state | ~3 days (migration + code) | ~4 hours |
| Crash recovery | manual | automatic replay |

- **Organizational result:** `[CONFIRM: did other teams adopt Temporal afterwards? did it become the standard for long-running processes?]`

### Reflection
*"The real risk was never Temporal itself. It was a team writing non-deterministic workflow code without realising it. Next time I'd add replay tests to CI on day one, not after the first workflow version change."* `[CONFIRM or replace with your real lesson]`

---

## Version B — "Tell me about a time you disagreed with your team / someone pushed back"

Use only if it's true: `[CONFIRM: did anyone argue to just harden the DB state machine, or object to running another cluster?]`
Spine: their concern (operational burden, a niche skill set) was **legitimate**. I didn't argue it away. I priced it into the ADR, `[CONFIRM: what concession — managed service? an on-call runbook? a time-boxed pilot on one flow?]`, and we agreed on a reversible pilot before committing.

---

## Deep-dive script

| Likely probe | Your answer in one line |
|---|---|
| How does Temporal survive a worker crash? | Event-sourced history; the worker replays workflow code against recorded events without re-running activities |
| What breaks determinism? Give an example. | `System.currentTimeMillis()`, `Random`, iterating an unordered map, calling a service from workflow code; use `Workflow.currentTimeMillis()`, side-effect APIs and activities |
| How do you change a workflow while thousands are in flight? | `Workflow.getVersion` branches, or new task queue/worker version; replay tests against recorded histories |
| Two signals arrive at once (approve + reject)? | Signals are processed in receive order; the handler validates state, so the second is rejected as invalid |
| What is your Temporal cluster's failure mode? | `[CONFIRM: managed vs self-hosted; persistence store (Cassandra/Postgres); what you monitored]` |
| History size limits for long workflows? | Keep history small (one lifecycle per workflow), `continueAsNew` if a loop grows; large payloads go to blob storage by reference |
| Why not Step Functions? | `[CONFIRM: your real reason — e.g. code-first state machine and testability vs JSON ASL, or human-wait pricing/limits]` |
| How would this scale to 100× mappings? | Workers scale horizontally per task queue; matching activities are the hot path, so give them separate queues and rate limits; Temporal shards by workflow ID |
| What went wrong? | `[CONFIRM: pick one real thing]` |

---

## Question → this story

| Question | Use version |
|---|---|
| Introduced a new technology / technical bet | A |
| Simplified a complex system | A |
| Disagreement / pushback | B (only if true) |
| Ensured quality or compliance | A (audit completeness, 4-eyes in code) |
| Project deep dive | Deep-dive script |

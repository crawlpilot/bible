# Architecture Decision Records

> **A decision without a record is a rumour with a deadline.**
>
> ADRs capture a decision, the forces behind it, the alternatives rejected, and the consequences accepted. They are the audit trail of architectural judgment — and a principal engineer is expected to write them, review them, and retire them.

**Reading time:** 60 seconds for the index, 45 minutes to run a review.

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The index](#adr-index) | The decisions on record and their status |
| **⏱️ 10 minutes** | [ADR-003](adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) or [ADR-006](adr-006-ai-platform-gateway-vector-store-eval.md) | A worked decision with alternatives and costs |
| **🧠 45 minutes** | [The review guide](adr-review-and-socialisation.md) + [the supersession example](adr-supersession-example.md) | How a decision is made, defended, and retired |

### 🧭 Your Progress

- [ ] Read one accepted ADR
- [ ] Read the AI platform proposal
- [ ] Run the 45-minute review procedure
- [ ] Supersede one decision with evidence
- [ ] Write your own ADR

---

## ADR Index

| ADR | Title | Status |
|---|---|---|
| [ADR-001](adr-observability-stack-selection.md) | Observability stack: OpenTelemetry + Grafana + Honeycomb | Accepted |
| [ADR-002](adr-kafka-parallel-consumer-lmax-rocksdb.md) | Kafka parallel consumer with LMAX Disruptor + RocksDB | Accepted |
| [ADR-003](adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) | Deployment platform: VM vs EC2 ASG vs EKS | Accepted |
| [ADR-004](adr-cicd-dora-deployment-planning.md) | CI/CD deployment planning aligned to DORA metric SLAs | Accepted |
| [ADR-005](adr-vela-internal-registry-secrets-manager-migration.md) | Vela build pipeline + internal registry + AWS Secrets Manager migration | Accepted |
| [ADR-006](adr-006-ai-platform-gateway-vector-store-eval.md) | Shared AI platform: gateway, `pgvector`, evaluation harness | Proposed |

### Supporting Documents

| Document | What it is | Use it for |
|---|---|---|
| [ADR review and socialisation](adr-review-and-socialisation.md) | The 45-minute review, the twelve questions, and adoption without a mandate | Running a review that ends in a decision |
| [ADR supersession example](adr-supersession-example.md) | A worked pair: one Redis cluster superseded by three, with the evidence | Learning how a decision is retired |

---

## Reading Order

1. [ADR-003](adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) — platform choice with cost, operations, and team constraints.
2. [ADR-001](adr-observability-stack-selection.md) — build vs buy for observability.
3. [ADR-002](adr-kafka-parallel-consumer-lmax-rocksdb.md) — performance-driven design with a clear bottleneck.
4. [ADR-004](adr-cicd-dora-deployment-planning.md) — connecting delivery metrics to process design.
5. [ADR-005](adr-vela-internal-registry-secrets-manager-migration.md) — a migration with security and blast-radius concerns.
6. [ADR-006](adr-006-ai-platform-gateway-vector-store-eval.md) — a proposal with three sub-decisions, costs, and reversal conditions.
7. [The supersession example](adr-supersession-example.md) — what happens when a reversal condition fires.

---

## How to Use This Section

- Read the Context and Alternatives first; the Decision is the least transferable part.
- Ask: what would have changed the decision? A good ADR names the reversal condition.
- Use the template in [CONTRIBUTING.md](../../CONTRIBUTING.md) for new ADRs.
- Keep the index and status current; superseded ADRs stay, with a link to the replacement.
- Run the review with the decider in the room; a proposal ratified later is a fait accompli.
- Report the success metric at 30 and 90 days. An accepted ADR with no follow-up is a wish.

---

## The One-Page Rule

| Section | Maximum | What it must contain |
|---|---:|---|
| Context | 150 words | The forces, with numbers |
| Decision | 100 words | What changes, in the active voice |
| Alternatives | 3 rows | Why each was rejected |
| Consequences | 2 lists | What gets easier, what gets harder |
| Reversal condition | 1 sentence | The observable that would change the decision |

The design doc is an appendix. The ADR is the decision.

---

## Gap Status

| Gap | Status | Where it now lives |
|---|---|---|
| ADRs for AI platform decisions (gateway, vector store, eval tooling) | Closed | [ADR-006](adr-006-ai-platform-gateway-vector-store-eval.md) |
| A superseded-example ADR | Closed | [Supersession example](adr-supersession-example.md) |
| A short guide on ADR review and socialisation | Closed | [ADR review](adr-review-and-socialisation.md) |

### What Is Still Open

| Gap | Why it matters | Next step |
|---|---|---|
| A rejected ADR with a full record | The index has accepted and proposed records, but no rejection | Add one decision the organisation declined, with the reason |
| ADR tooling and automation | The process is manual | Add a CI check for status, links, and one-page length |
| Decision cadence by domain | No guidance on how often to revisit each class of decision | Add a review cadence table |

---

## Related

- [Architecture review playbook](../architecture-review-playbook.md) — the technical interrogation a proposal must survive
- [RFC index](../rfcs/README.md) — proposals that need cross-team alignment before an ADR
- [Service consolidation](../microservices/service-consolidation.md) — a decision that often needs a scorecard and a review
- [Migration runbook](../db-design/migration-runbook.md) — the reversal conditions for schema decisions
- [Architecture](../README.md) — the section home

---

### Confidence Check

- [ ] 1 — I can read an ADR's forces and alternatives
- [ ] 2 — I can name the reversal condition
- [ ] 3 — I can run the 45-minute review
- [ ] 4 — I can record an objection and still commit
- [ ] 5 — I can supersede a decision with evidence

---

*Calibrated to: Principal Engineer influence work — a one-page decision, a named decider, a recorded objection, and a metric that proves the decision worked.*

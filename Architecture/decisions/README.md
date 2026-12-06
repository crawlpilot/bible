# Architecture Decision Records

> ADRs capture a decision, the forces behind it, the alternatives rejected, and the consequences accepted. They are the audit trail of architectural judgment — and a principal engineer is expected to write them well.

## ADR Index

| ADR | Title | Status |
|---|---|---|
| [ADR-001](adr-observability-stack-selection.md) | Observability stack: OpenTelemetry + Grafana + Honeycomb | Accepted |
| [ADR-002](adr-kafka-parallel-consumer-lmax-rocksdb.md) | Kafka parallel consumer with LMAX Disruptor + RocksDB | Accepted |
| [ADR-003](adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) | Deployment platform: VM vs EC2 ASG vs EKS | Accepted |
| [ADR-004](adr-cicd-dora-deployment-planning.md) | CI/CD deployment planning aligned to DORA metric SLAs | Accepted |
| [ADR-005](adr-vela-internal-registry-secrets-manager-migration.md) | Vela build pipeline + internal registry + AWS Secrets Manager migration | Accepted |

## Reading Order

1. [ADR-003](adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) — platform choice with cost, operations, and team constraints.
2. [ADR-001](adr-observability-stack-selection.md) — build vs buy for observability.
3. [ADR-002](adr-kafka-parallel-consumer-lmax-rocksdb.md) — performance-driven design with a clear bottleneck.
4. [ADR-004](adr-cicd-dora-deployment-planning.md) — connecting delivery metrics to process design.
5. [ADR-005](adr-vela-internal-registry-secrets-manager-migration.md) — a migration with security and blast-radius concerns.

## How to Use This Section

- Read the Context and Alternatives first; the Decision is the least transferable part.
- Ask: what would have changed the decision? A good ADR names the reversal condition.
- Use the template in [CONTRIBUTING.md](../../CONTRIBUTING.md) for new ADRs.
- Keep the index and status current; superseded ADRs stay, with a link to the replacement.

## Gap List

- ADRs for AI platform decisions (gateway, vector store, eval tooling)
- A superseded-example ADR to show how decisions evolve
- A short guide on ADR review and socialisation

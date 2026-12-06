# Modern Security Patterns

> Identity-centric and adversary-aware security for cloud-native systems: zero trust, workload identity, threat modeling, and software supply chain integrity. Read zero trust first, then the threat-modeling file.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [01-zero-trust-spiffe-mtls.md](01-zero-trust-spiffe-mtls.md) | NIST 800-207 zero-trust principles, Google BeyondCorp, SPIFFE workload identity, SPIRE, mTLS in Kubernetes, and ZTNA. | Replaces perimeter security with per-request identity, which is the default architecture for cloud and remote work. |
| [02-threat-modeling-supply-chain.md](02-threat-modeling-supply-chain.md) | STRIDE with data-flow diagrams, DREAD scoring, OWASP Top 10 2021 with vulnerable code, and SLSA, Sigstore, and SBOM practices. | Threat modeling is a design-review activity, and supply chain compromise is now a board-level risk. |

## Reading Order

1. [01-zero-trust-spiffe-mtls.md](01-zero-trust-spiffe-mtls.md) — establishes the identity model that modern controls depend on.
2. [02-threat-modeling-supply-chain.md](02-threat-modeling-supply-chain.md) — applies an adversarial lens to the design and its build pipeline.

## How to Use This Section

- Draw a data-flow diagram with trust boundaries before naming controls; controls without a boundary model are decoration.
- Run STRIDE per element on one real design, then rank with DREAD and keep only the threats you will actually mitigate.
- For zero trust, write the identity, authentication, and authorization path for one service-to-service call, including certificate rotation and failure behavior.
- Map your build pipeline from commit to deploy and identify where an attacker could inject code, artifacts, or credentials.
- Produce a threat model as a one-page appendix to an RFC, with owners and tracking for each mitigation.

## Gap List

- No cloud IAM and Kubernetes admission-control file, which are where zero-trust policy is actually enforced.
- No incident response playbook specific to a supply chain compromise, including provenance investigation and revocation.
- No secrets-in-CI/CD design covering short-lived credentials, OIDC federation, and build isolation.
- No data-classification or privacy-engineering file to connect threat modeling to regulatory obligations.

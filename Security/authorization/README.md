# Authorization

> How systems decide what an authenticated principal may do, and how they protect the API and secret material that enforces those decisions. Read the policy-model file first, then the operational security file.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [01-rbac-abac-rebac-opa.md](01-rbac-abac-rebac-opa.md) | RBAC schemas, ABAC, Google Zanzibar-style ReBAC, OPA/Rego policy-as-code, decision latency, and FAANG-scale authorization architecture. | The core modeling decision behind every multi-tenant or enterprise permission system. |
| [02-api-security-secrets.md](02-api-security-secrets.md) | API keys, HMAC request signing, mTLS, OAuth client credentials, Vault and AWS Secrets Manager, KMS envelope encryption, and rotation. | Authorization is only as strong as the credentials and secrets protecting the API surface. |

## Reading Order

1. [01-rbac-abac-rebac-opa.md](01-rbac-abac-rebac-opa.md) — choose the policy model before designing the enforcement point.
2. [02-api-security-secrets.md](02-api-security-secrets.md) — secure the keys, tokens, and service identities that call the policy decision point.

## How to Use This Section

- Start from the access question, not the model: who, does what, on which resource, under which condition, and at what latency.
- Write ten representative authorization checks for your product, then test whether RBAC, ABAC, or ReBAC expresses them without exceptions.
- Design the decision path end to end: token validation, policy lookup, cache, audit log, and failure behavior if the policy store is down.
- For secrets, list every credential in the system, its owner, rotation interval, storage location, and blast radius if leaked.
- Produce a short authorization decision record: model, enforcement point, cache TTL, audit requirements, and migration plan.

## Gap List

- No policy-testing or rollout file covering shadow mode, canary policies, and regression tests for permission changes.
- No multi-tenant isolation design that covers noisy-neighbor, data-residency, and cross-tenant authorization bugs.
- No incident playbook for a compromised service credential or an authorization bypass.
- No treatment of fine-grained authorization at the database row or column level.

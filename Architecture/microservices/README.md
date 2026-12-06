# Microservices Architecture

> Patterns for service decomposition, sidecars, and service-to-service communication. This folder currently focuses on the sidecar model that underpins service mesh, observability, and identity.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [sidecar-pattern-envoy-otel-consul.md](sidecar-pattern-envoy-otel-consul.md) | Sidecar architecture with Envoy (traffic), OpenTelemetry (telemetry), and Consul (discovery/identity); lifecycle, failure modes, and trade-offs | Explains how mTLS, retries, tracing, and service discovery are implemented without changing application code |

## Related

- [Service mesh pattern](../../CloudArchitecture/patterns/service-mesh.md) — platform-level view
- [Distributed systems](../distributed-systems/README.md) — failure detection, timeouts, retries
- [Zero trust](../../Security/modern-patterns/01-zero-trust-spiffe-mtls.md) — identity foundation
- [Kubernetes](../../technologies/kubernetes/README.md) — the deployment substrate

## How to Use This Section

- Trace one request through the sidecar: inbound, auth, route, retry, telemetry, outbound.
- Be able to explain the latency and failure cost of adding a hop.
- Compare sidecar, ambient mesh, and library-based approaches.
- Know when a monolith or a modular service is the better answer.

## Gap List

- API gateway and service discovery deep dives
- Saga orchestration vs choreography with a worked failure
- Ambient mesh / sidecar-less architectures
- Service decomposition heuristics with team topology

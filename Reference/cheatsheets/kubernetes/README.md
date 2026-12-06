# Kubernetes — Quick Reference

**Coverage:** Kubernetes 1.29+ (Gateway API, native sidecars, `kubectl debug`). Managed offerings (EKS, GKE, AKS) differ in control-plane details, not in the object model.

Kubernetes is a **declarative reconciliation system**: you submit desired state, controllers compare it to actual state, and the control loop converges. Most production bugs are either a wrong desired state or a controller that cannot converge because of resources, permissions, or scheduling.

---

## Core Objects

| Object | Purpose | Scope |
|---|---|---|
| **Pod** | Smallest deployable unit; one or more containers | Namespaced |
| **Deployment** | Stateless replicated pods with rolling updates | Namespaced |
| **StatefulSet** | Stable identity, ordered rollout, per-pod storage | Namespaced |
| **DaemonSet** | One pod per node (or selected nodes) | Namespaced |
| **Job / CronJob** | Run to completion / on a schedule | Namespaced |
| **Service** | Stable virtual IP and load balancing to pods | Namespaced |
| **Ingress / Gateway** | HTTP routing from outside the cluster | Namespaced |
| **ConfigMap / Secret** | Configuration and sensitive data | Namespaced |
| **PersistentVolumeClaim** | Request for durable storage | Namespaced |
| **Namespace** | Logical isolation and quota boundary | Cluster |
| **Node** | Worker machine | Cluster |
| **RBAC objects** | Who can do what | Cluster/namespaced |

---

## File Index

| File | Contents |
|---|---|
| [01-kubectl.md](01-kubectl.md) | Contexts, get/describe/logs/exec, apply/diff, rollout, debug, auth |
| [02-workloads.md](02-workloads.md) | Deployments, StatefulSets, DaemonSets, Jobs, probes, resources, autoscaling |
| [03-networking-config-storage.md](03-networking-config-storage.md) | Services, Ingress/Gateway, DNS, NetworkPolicy, ConfigMaps, Secrets, PVCs |
| [04-debugging.md](04-debugging.md) | Pod states, events, logs, image pulls, OOM, DNS, service and ingress failures |
| [05-operations.md](05-operations.md) | Rollouts, drain, taints, affinity, quotas, RBAC, upgrades, backup, cost |

---

## The Reconciliation Loop

```text
Desired state (YAML in etcd)
        │
        ▼
Controller observes actual state
        │
        ├── matches? → do nothing
        └── differs? → take action (create/delete/update)
                │
                ▼
        Status updated; loop repeats
```

**Consequences:**

- `kubectl apply` is not "run this once"; it records desired state and controllers act asynchronously.
- A pod that keeps crashing is a controller retrying forever. `CrashLoopBackOff` is the backoff, not the root cause.
- Deleting a pod managed by a Deployment does not scale it down; the ReplicaSet recreates it.
- `kubectl delete pod` is a reconciliation event, not a stop command.

---

## Key Rules

1. **Set requests and limits.** No requests means the scheduler cannot place pods well; no limits means one pod can starve a node.
2. **Readiness gates traffic; liveness restarts; startup protects slow boots.** Do not use liveness as a readiness substitute.
3. **Never use `latest` tags in production.** Pin digests or immutable tags; otherwise rollbacks are ambiguous.
4. **Use `kubectl apply` with server-side apply or GitOps.** Manual `edit`/`patch` drifts from source control.
5. **One concern per container.** Sidecars for proxies/logging; init containers for setup.
6. **Stateful workloads need a StatefulSet and a headless Service.** Deployments do not give stable identity.
7. **NetworkPolicy is default-allow without a policy.** Apply a default-deny and then allow explicitly.
8. **Secrets are base64, not encrypted by default.** Enable encryption at rest and use an external secret manager.
9. **PDBs protect availability during voluntary disruptions.** Without one, a drain can take every replica.
10. **Upgrade the control plane before nodes, and respect version skew.** Do not jump minor versions.

---

## Minimal Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders-api
  namespace: prod
spec:
  replicas: 3
  selector:
    matchLabels:
      app: orders-api
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: orders-api
    spec:
      containers:
        - name: api
          image: registry.example.com/orders-api:1.4.2
          ports:
            - containerPort: 8080
          resources:
            requests:
              cpu: 250m
              memory: 256Mi
            limits:
              cpu: "1"
              memory: 512Mi
          readinessProbe:
            httpGet:
              path: /health/ready
              port: 8080
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /health/live
              port: 8080
            periodSeconds: 10
          securityContext:
            runAsNonRoot: true
            readOnlyRootFilesystem: true
            allowPrivilegeEscalation: false
            capabilities:
              drop: ["ALL"]
```

---

## Version Notes

| Version | Change that matters |
|---|---|
| 1.24 | Dockershim removed; containerd/CRI-O |
| 1.25 | PodSecurity admission stable; PSP removed |
| 1.26 | `kubectl events`; CPU manager improvements |
| 1.27 | Node swap alpha; `kubectl apply --prune` improvements |
| 1.29 | Native sidecars (`restartPolicy: Always` init containers) |
| 1.30 | Gateway API v1.0; structured authorization |
| 1.31 | `kubectl debug` improvements; AppArmor stable |

---

## Related

- [Kubernetes deep dive](../../../technologies/kubernetes/README.md) — control plane, scheduling, networking, storage
- [CI/CD](../../../Development/ci-cd/README.md) — deployment pipelines and progressive delivery
- [Rate limiter HLD](../../../HLD/designs/rate-limiter.md) — sidecar and gateway deployment patterns

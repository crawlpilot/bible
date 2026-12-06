# Kubernetes — Operations

---

## Rollouts and Rollbacks

```bash
# Apply a new image
kubectl set image deployment/orders-api api=registry.example.com/orders-api:1.4.3

# Watch until complete
kubectl rollout status deployment/orders-api --timeout=300s

# History and rollback
kubectl rollout history deployment/orders-api
kubectl rollout undo deployment/orders-api
kubectl rollout undo deployment/orders-api --to-revision=4

# Pause to canary a subset, then resume
kubectl rollout pause deployment/orders-api
kubectl rollout resume deployment/orders-api
```

| Strategy | Behavior | Use |
|---|---|---|
| `RollingUpdate` | Replace pods gradually | Stateless services |
| `Recreate` | Kill all, then create | Single-writer, incompatible versions |

**Rollback is only as good as your backward compatibility.** A rollback restores the previous pod spec, not the database schema. Migrations must be expand/contract (add column, dual-write, backfill, switch reads, remove old) so old and new versions coexist.

---

## Drain, Cordon, and PDBs

```bash
# Stop scheduling new pods
kubectl cordon node-1

# Evict pods (respects PDBs)
kubectl drain node-1 --ignore-daemonsets --delete-emptydir-data --timeout=300s

# Return to service
kubectl uncordon node-1
```

| Flag | Meaning |
|---|---|
| `--ignore-daemonsets` | DaemonSet pods are not evicted (they run on the node) |
| `--delete-emptydir-data` | Allows eviction of pods with emptyDir |
| `--force` | Evicts pods not managed by a controller; dangerous |
| `--timeout` | Fails instead of hanging forever |

**Drain respects PDBs.** If a PDB requires 2 available pods and only 2 exist, drain blocks. Scale up first or temporarily adjust the PDB with a documented reason.

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: orders-api
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: orders-api
```

---

## Taints and Tolerations

```bash
# Taint a node
kubectl taint nodes gpu-1 dedicated=gpu:NoSchedule

# Remove the taint (trailing dash)
kubectl taint nodes gpu-1 dedicated=gpu:NoSchedule-

# Show taints
kubectl get nodes -o custom-columns='NAME:.metadata.name,TAINTS:.spec.taints'
```

| Effect | Behavior |
|---|---|
| `NoSchedule` | New pods without toleration are not scheduled |
| `PreferNoSchedule` | Soft preference |
| `NoExecute` | Existing pods without toleration are evicted |

```yaml
tolerations:
  - key: dedicated
    operator: Equal
    value: gpu
    effect: NoSchedule
```

**Taints repel; tolerations allow, they do not attract.** A toleration lets a pod run on a tainted node but does not force it there. Combine with node affinity for dedicated workloads.

---

## Affinity and Topology Spread

```yaml
# Require a node pool
affinity:
  nodeAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
      nodeSelectorTerms:
        - matchExpressions:
            - key: pool
              operator: In
              values: ["general"]
    preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 100
        preference:
          matchExpressions:
            - key: zone
              operator: In
              values: ["us-east-1a"]
```

```yaml
# Spread replicas across zones
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: topology.kubernetes.io/zone
    whenUnsatisfiable: DoNotSchedule
    labelSelector:
      matchLabels:
        app: orders-api
```

| Constraint | Guarantee | Failure mode |
|---|---|---|
| `nodeAffinity` required | Hard node match | Pods Pending |
| `nodeAffinity` preferred | Soft preference | Uneven placement |
| `podAntiAffinity` required | No co-location | Pending if no eligible node |
| `topologySpreadConstraints` | Balanced across topology | Pending with `DoNotSchedule` |
| `PodTopologySpread` | Zone/rack balance | Skew exceeds `maxSkew` |

**Use `topologySpreadConstraints` for zone balance.** `podAntiAffinity` with `requiredDuringScheduling` is brittle: adding a replica can make the next one unschedulable.

---

## ResourceQuota and LimitRange

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: prod-quota
  namespace: prod
spec:
  hard:
    requests.cpu: "40"
    requests.memory: 80Gi
    limits.cpu: "80"
    limits.memory: 160Gi
    pods: "200"
    services.loadbalancers: "4"
    persistentvolumeclaims: "50"
```

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: defaults
  namespace: prod
spec:
  limits:
    - type: Container
      default:
        cpu: 500m
        memory: 512Mi
      defaultRequest:
        cpu: 100m
        memory: 128Mi
      max:
        cpu: "4"
        memory: 8Gi
      min:
        cpu: 50m
        memory: 64Mi
```

| Object | Scope | Purpose |
|---|---|---|
| `ResourceQuota` | Namespace | Cap aggregate requests/limits/objects |
| `LimitRange` | Namespace | Default/min/max per container or PVC |

**Quota is enforced at admission.** A Deployment that exceeds quota creates pods that are rejected; the Deployment shows `FailedCreate` events. Check `kubectl describe resourcequota -n prod`.

---

## RBAC

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: orders-api
  namespace: prod
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: orders-reader
  namespace: prod
rules:
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: orders-reader
  namespace: prod
subjects:
  - kind: ServiceAccount
    name: orders-api
    namespace: prod
roleRef:
  kind: Role
  name: orders-reader
  apiGroup: rbac.authorization.k8s.io
```

| Object | Scope | Use |
|---|---|---|
| `Role` / `RoleBinding` | Namespace | App permissions |
| `ClusterRole` / `ClusterRoleBinding` | Cluster | Controllers, cluster-wide read |
| `ServiceAccount` | Namespace | Pod identity |
| `ClusterRoleBinding` + `system:serviceaccounts` | Cluster | Avoid; too broad |

**Least privilege:** start with no permissions, add `get/list/watch` on specific resources, avoid `*` verbs and resources. Use `kubectl auth can-i --as=system:serviceaccount:prod:orders-api` to verify.

**Service account tokens are mounted by default.** Disable if not needed:

```yaml
spec:
  automountServiceAccountToken: false
```

Cloud identity: EKS IRSA, GKE Workload Identity, AKS Workload Identity. Prefer short-lived federated credentials over static keys.

---

## Admission Control

| Layer | What it does | Example |
|---|---|---|
| **RBAC** | Authorizes the request | Can this user create a pod? |
| **PodSecurity admission** | Enforces pod security standards | `restricted` namespace |
| **Mutating webhook** | Changes the object | Inject sidecar, defaults |
| **Validating webhook** | Accepts/rejects | Policy, image allowlist |
| **Policy engine** | Declarative cluster policy | Kyverno, OPA Gatekeeper |

```yaml
# Namespace-level PodSecurity
metadata:
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

**Admission webhooks are a production dependency.** A failing webhook with `failurePolicy: Fail` can block all deployments. Monitor webhook latency and errors; use `failurePolicy: Ignore` only with a clear risk decision.

---

## Cluster Upgrades

```text
1. Read the release notes and deprecation guide.
2. Back up etcd (self-managed) and critical PVCs.
3. Upgrade the control plane one minor version at a time.
4. Upgrade kubelet/container runtime on nodes (drain, upgrade, uncordon).
5. Upgrade add-ons: CNI, CoreDNS, ingress, CSI, metrics-server.
6. Run conformance and workload smoke tests.
7. Keep the control plane and nodes within supported version skew.
```

| Rule | Detail |
|---|---|
| No minor skips | 1.28 → 1.29 → 1.30, not 1.28 → 1.30 |
| Control plane first | Nodes can be one minor behind |
| Kubelet skew | Within 3 minor versions of API server (check docs) |
| Drain one node at a time | Respect PDBs and capacity |
| Test in staging | Same add-ons and workload shapes |

Managed clusters automate the control plane; you still own node pool upgrades and add-on compatibility.

---

## Backup and Disaster Recovery

### etcd (self-managed)

```bash
# Snapshot
ETCDCTL_API=3 etcdctl snapshot save /backup/etcd-$(date +%F).db \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key

# Verify
etcdctl snapshot status /backup/etcd-2026-12-06.db --write-out=table

# Restore (stop API server first; follow the exact runbook)
etcdctl snapshot restore /backup/etcd-2026-12-06.db \
  --data-dir=/var/lib/etcd-restore
```

### Workloads and volumes

| Tool | What it backs up | Notes |
|---|---|---|
| **Velero** | Objects + PV snapshots | Cluster and namespace restore |
| **CSI snapshots** | Persistent volumes | Storage-class dependent |
| **Database-native** | Logical/physical DB backups | Most reliable for databases |
| **GitOps repo** | Desired state | Not runtime data |

**Define RTO and RPO.** A backup you have never restored is a hope, not a recovery plan. Test restore quarterly in an isolated cluster.

---

## Observability

| Signal | Tool | What to alert on |
|---|---|---|
| Metrics | Prometheus, kube-state-metrics, node-exporter | SLO burn, saturation, restarts |
| Logs | Loki, ELK, CloudWatch | Errors, crash loops, auth failures |
| Traces | Tempo, Jaeger, OTel | Latency, error rate, dependency |
| Events | Kubernetes events | Scheduling, eviction, probe failures |
| Audit | API server audit log | Privilege changes, secret access |

**Four golden signals per service:** latency, traffic, errors, saturation. Add Kubernetes-specific signals: pod restarts, pending pods, unavailable replicas, PDB violations, certificate expiry.

```bash
# Quick cluster health
kubectl get nodes
kubectl get pods -A --field-selector status.phase!=Running
kubectl get events --sort-by=.lastTimestamp | tail -20
kubectl top nodes
```

---

## Cost and Capacity

| Lever | Effect | Risk |
|---|---|---|
| Right-size requests (VPA) | Frees reserved capacity | Too low → eviction/throttle |
| Bin packing | Higher utilization | Fragmentation, noisy neighbors |
| Spot/preemptible nodes | 60–90% cheaper | Interruptions; use PDBs |
| Cluster autoscaler / Karpenter | Match capacity to demand | Scale-up latency |
| Namespace quotas | Prevents runaway spend | Blocks legitimate growth |
| Idle workload cleanup | Removes waste | Deleting something still needed |

**Cost is driven by requests, not usage.** A pod requesting 4 CPU and using 0.2 CPU reserves 4 CPU. Right-sizing requests is the highest-leverage cost action.

```bash
# Requests vs allocatable per node
kubectl describe node <node> | sed -n '/Allocated resources:/,/Events:/p'

# Pod resource usage
kubectl top pods -A --sort-by=cpu
kubectl top pods -A --sort-by=memory
```

---

## Multi-Tenancy

| Isolation layer | Mechanism | Strength |
|---|---|---|
| Namespace | Logical separation | Weak alone |
| RBAC | Who can access what | Strong for API access |
| ResourceQuota | Fair share | Prevents noisy neighbor |
| NetworkPolicy | Traffic isolation | Strong if CNI enforces |
| PodSecurity | Workload hardening | Strong for pod specs |
| Node pools | Physical isolation | Strongest, highest cost |
| Separate clusters | Full isolation | Highest cost, strongest |

**Namespaces are not a security boundary by themselves.** A pod with `hostPath` or privileged mode can escape. Use PSA `restricted`, NetworkPolicy, and dedicated node pools for hostile tenants.

---

## GitOps

```text
Git repo (desired state)
   │
   ▼
Argo CD / Flux (reconciler)
   │  diff + sync
   ▼
Kubernetes cluster
```

| Principle | Practice |
|---|---|
| Git is the source of truth | No `kubectl edit` in production |
| Every change is reviewed | PR + CI validation |
| Drift is detected | Reconciliation alerts |
| Rollback is a revert | Git revert, not manual undo |
| Secrets are external | Sealed Secrets/External Secrets |

**GitOps does not replace admission control.** A malicious manifest merged to Git still needs policy checks (Kyverno/OPA) and RBAC.

---

## Operational Runbooks to Have

1. **Node NotReady** — cordon, drain if possible, check kubelet/runtime, replace.
2. **API server unavailable** — control plane health, etcd, certificates, LB.
3. **DNS outage** — CoreDNS pods, NetworkPolicy, node-local DNS.
4. **Image registry outage** — cached images, mirror, rollback.
5. **Certificate expiry** — API server, ingress, webhook certs.
6. **etcd disk full** — compaction, defrag, expand, snapshot.
7. **Quota exhaustion** — identify namespace, raise or clean up.
8. **Persistent volume failure** — CSI controller, attachment, restore.
9. **Runaway workload** — scale down, quota, network policy, kill switch.
10. **Cluster upgrade rollback** — restore etcd snapshot, rebuild nodes.

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| No PDBs | Drain causes outage | PDB below replica count |
| Drain with `--force` | Orphaned state | Fix controller/node |
| No etcd backup | Unrecoverable control plane | Snapshot + restore drill |
| Untested restore | False confidence | Quarterly restore test |
| Cluster-admin for apps | Blast radius | Namespaced Role |
| Webhook `failurePolicy: Fail` unmonitored | Deployments blocked | Monitor, canary, timeout |
| Requests = limits for everything | Waste | Right-size with VPA data |
| No quota | One team consumes cluster | ResourceQuota per namespace |
| Upgrade all nodes at once | Capacity outage | One at a time, PDB |
| No cost visibility | Surprise bill | Namespace labels, showback |

---

## Related

- [kubectl](01-kubectl.md)
- [Workloads](02-workloads.md)
- [Networking, config, and storage](03-networking-config-storage.md)
- [Debugging](04-debugging.md)
- [CI/CD](../../../Development/ci-cd/README.md)

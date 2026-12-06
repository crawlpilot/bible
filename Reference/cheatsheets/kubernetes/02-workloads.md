# Kubernetes — Workloads

---

## Pod Lifecycle

```text
Pending → ContainerCreating → Running → Succeeded
                              │
                              ├── Failed
                              └── CrashLoopBackOff (restart loop)
```

| Phase | Meaning |
|---|---|
| `Pending` | Accepted, not scheduled or images not pulled |
| `Running` | At least one container running |
| `Succeeded` | All containers exited 0 (Jobs) |
| `Failed` | At least one container exited non-zero |
| `Unknown` | Node unreachable |

**Phases are coarse.** `kubectl describe pod` shows container states (`Waiting`, `Running`, `Terminated`) and the reason (`CrashLoopBackOff`, `ImagePullBackOff`, `OOMKilled`).

---

## Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders-api
spec:
  replicas: 3
  revisionHistoryLimit: 5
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
      terminationGracePeriodSeconds: 30
      containers:
        - name: api
          image: registry.example.com/orders-api:1.4.2
          ports:
            - name: http
              containerPort: 8080
          env:
            - name: DB_URL
              valueFrom:
                secretKeyRef:
                  name: orders-db
                  key: url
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
              port: http
            periodSeconds: 5
            failureThreshold: 3
          livenessProbe:
            httpGet:
              path: /health/live
              port: http
            periodSeconds: 10
            failureThreshold: 3
          lifecycle:
            preStop:
              exec:
                command: ["sh", "-c", "sleep 5"]
```

| Field | Guidance |
|---|---|
| `replicas` | At least 3 for production; spread across zones |
| `maxSurge` / `maxUnavailable` | `1` / `0` for zero-downtime; `0` / `1` to save resources |
| `revisionHistoryLimit` | 5–10; old ReplicaSets cost little but clutter |
| `terminationGracePeriodSeconds` | > app shutdown time + preStop sleep |
| `minReadySeconds` | Wait before marking available; catches flapping |

**Selector is immutable.** Changing `spec.selector` requires deleting and recreating the Deployment. Plan labels up front.

### Graceful shutdown

```text
1. Pod marked Terminating; removed from Service endpoints.
2. preStop hook runs (e.g., sleep 5 to let load balancers drain).
3. SIGTERM sent to PID 1.
4. App stops accepting new work, finishes in-flight requests.
5. After terminationGracePeriodSeconds, SIGKILL.
```

If the app exits immediately on SIGTERM while a load balancer still sends traffic, users see 502s. The preStop sleep covers endpoint propagation; the app must handle SIGTERM.

---

## StatefulSet

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
spec:
  serviceName: postgres-headless
  replicas: 3
  podManagementPolicy: OrderedReady
  updateStrategy:
    type: RollingUpdate
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
        - name: postgres
          image: postgres:16
          ports:
            - containerPort: 5432
          volumeMounts:
            - name: data
              mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
    - metadata:
        name: data
      spec:
        accessModes: ["ReadWriteOnce"]
        storageClassName: fast-ssd
        resources:
          requests:
            storage: 100Gi
```

| Property | Guarantee |
|---|---|
| Stable name | `postgres-0`, `postgres-1`, `postgres-2` |
| Stable DNS | `postgres-0.postgres-headless.ns.svc.cluster.local` |
| Stable storage | PVC per pod, retained across reschedules |
| Ordered rollout | 0 → 1 → 2, reverse for deletion |
| Ordered scaling | Scale up one at a time; scale down highest ordinal first |

**StatefulSet does not make your database highly available.** It gives identity and storage. Replication, failover, and split-brain handling are the application's (or operator's) job.

Use a **headless Service** (`clusterIP: None`) for stable per-pod DNS. A normal Service load-balances and hides pod identity.

---

## DaemonSet

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-exporter
spec:
  selector:
    matchLabels:
      app: node-exporter
  template:
    metadata:
      labels:
        app: node-exporter
    spec:
      tolerations:
        - key: node-role.kubernetes.io/control-plane
          effect: NoSchedule
      containers:
        - name: node-exporter
          image: prom/node-exporter:v1.8.2
          ports:
            - containerPort: 9100
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              cpu: 200m
              memory: 128Mi
```

DaemonSets run one pod per eligible node. Use them for log shippers, metrics agents, CNI, and storage daemons. Control-plane nodes are tainted; add tolerations only if the daemon must run there.

---

## Jobs and CronJobs

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migrate
spec:
  completions: 1
  parallelism: 1
  backoffLimit: 3
  activeDeadlineSeconds: 600
  ttlSecondsAfterFinished: 3600
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: registry.example.com/migrate:1.4.2
          args: ["up"]
```

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: nightly-report
spec:
  schedule: "0 2 * * *"          # 02:00 UTC daily
  timeZone: "UTC"
  concurrencyPolicy: Forbid      # Allow | Forbid | Replace
  startingDeadlineSeconds: 300
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 3
  suspend: false
  jobTemplate:
    spec:
      backoffLimit: 2
      template:
        spec:
          restartPolicy: OnFailure
          containers:
            - name: report
              image: registry.example.com/report:2.1.0
```

| Field | Meaning |
|---|---|
| `completions` | Successful pods required |
| `parallelism` | Pods running concurrently |
| `backoffLimit` | Retries before Job fails |
| `activeDeadlineSeconds` | Hard timeout for the Job |
| `ttlSecondsAfterFinished` | Auto-delete finished Job |
| `concurrencyPolicy` | `Forbid` prevents overlapping runs |
| `startingDeadlineSeconds` | Missed schedule tolerance |

**CronJob is not a scheduler with exactly-once semantics.** It can miss a run if the controller is down past the deadline, and it can run twice if a Job succeeds but the status update is lost. Make jobs idempotent.

---

## Probes

```yaml
startupProbe:
  httpGet:
    path: /health/startup
    port: 8080
  periodSeconds: 5
  failureThreshold: 30      # up to 150s to boot

readinessProbe:
  httpGet:
    path: /health/ready
    port: 8080
  periodSeconds: 5
  timeoutSeconds: 2
  failureThreshold: 3

livenessProbe:
  httpGet:
    path: /health/live
    port: 8080
  periodSeconds: 10
  timeoutSeconds: 2
  failureThreshold: 3
```

| Probe | Failure action | Purpose |
|---|---|---|
| **Startup** | Restart container | Protect slow boot; disables other probes until success |
| **Readiness** | Remove from Service endpoints | Stop traffic without restart |
| **Liveness** | Restart container | Recover from deadlock/hang |

**Do not point liveness at a dependency.** If the database is down, restarting every app pod makes the outage worse. Liveness should check the process itself; readiness can check dependencies.

**Probe anti-patterns:**

- Liveness and readiness hitting the same deep endpoint.
- `initialDelaySeconds` too short for JVM/Spring Boot; use a startup probe.
- `failureThreshold: 1` causing restarts on a single GC pause.
- Readiness that never fails; traffic goes to a broken pod.

---

## Resources and QoS

```yaml
resources:
  requests:
    cpu: 250m          # 0.25 CPU
    memory: 256Mi
  limits:
    cpu: "1"           # 1 CPU
    memory: 512Mi
```

| QoS class | Condition | Eviction priority |
|---|---|---|
| **Guaranteed** | Every container has CPU and memory requests = limits | Last |
| **Burstable** | At least one request, not Guaranteed | Middle |
| **BestEffort** | No requests or limits | First |

**CPU is compressible; memory is not.** Exceeding a CPU limit throttles; exceeding a memory limit triggers the OOM killer (exit code 137).

| Symptom | Cause | Fix |
|---|---|---|
| High latency, low CPU usage | CPU throttling (`container_cpu_cfs_throttled_seconds_total`) | Raise CPU limit or remove it |
| Pod restarts with 137 | OOMKilled | Raise memory limit; fix leak |
| Pod evicted | Node memory/ephemeral storage pressure | Set requests; raise node capacity |
| Pending, `Insufficient cpu` | Requests exceed allocatable | Lower requests or add nodes |

**Requests are for scheduling; limits are for enforcement.** Setting requests far below actual usage causes overcommit and eviction. Setting limits far above requests wastes capacity guarantees.

---

## Init Containers and Sidecars

```yaml
spec:
  initContainers:
    - name: wait-for-db
      image: busybox:1.36
      command: ["sh", "-c", "until nc -z postgres 5432; do sleep 2; done"]

    # Native sidecar (Kubernetes 1.29+): runs for the pod's lifetime
    - name: log-shipper
      image: registry.example.com/fluent-bit:3.1
      restartPolicy: Always
  containers:
    - name: api
      image: registry.example.com/orders-api:1.4.2
```

| Type | Runs | Use |
|---|---|---|
| **Init container** | Sequentially, before app containers | Setup, migrations, wait-for-dependency |
| **Native sidecar** | Starts with pod, stays running, stops after app | Proxies, log shippers, agents |
| **Ephemeral container** | Injected at debug time | Troubleshooting without restart |

**Init containers must terminate.** A hanging init container keeps the pod in `Init:0/1` forever. Always bound waits with a timeout.

---

## Autoscaling

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: orders-api
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: orders-api
  minReplicas: 3
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
        - type: Percent
          value: 100
          periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Pods
          value: 1
          periodSeconds: 60
```

| Autoscaler | Scales | Use |
|---|---|---|
| **HPA** | Pod replicas | Stateless services, queue workers |
| **VPA** | Pod CPU/memory requests | Right-sizing; not with HPA on the same metric |
| **Cluster Autoscaler / Karpenter** | Nodes | Cluster capacity |
| **KEDA** | Pods from event sources | Kafka lag, SQS depth, cron |

**HPA needs metrics-server** for CPU/memory; custom metrics need Prometheus Adapter or KEDA. HPA also needs requests set; utilization is a percentage of requests.

**Scale-down is asymmetric on purpose.** A 300s stabilization window prevents flapping. Scale-up can be immediate; scale-down should be slow.

---

## PodDisruptionBudget

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: orders-api
spec:
  minAvailable: 2          # or maxUnavailable: 1
  selector:
    matchLabels:
      app: orders-api
```

A PDB limits **voluntary** disruptions (drain, node upgrade, descheduler). It does not protect against crashes or node failures.

| Setting | Meaning | Use |
|---|---|---|
| `minAvailable: 2` | At least 2 pods remain | Fixed floor |
| `maxUnavailable: 1` | At most 1 pod down | Percentage-friendly |
| `unhealthyPodEvictionPolicy` | Evict unhealthy pods regardless | Avoid stuck drains |

**PDB with `minAvailable` equal to replicas blocks all drains.** Set it below the replica count and ensure the Deployment can surge.

---

## Security Context

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  runAsGroup: 10001
  fsGroup: 10001
  seccompProfile:
    type: RuntimeDefault
containers:
  - name: api
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
```

| Control | Why |
|---|---|
| `runAsNonRoot` | Prevents UID 0 |
| `readOnlyRootFilesystem` | Blocks runtime tampering |
| `allowPrivilegeEscalation: false` | Blocks setuid binaries |
| `drop: ALL` | Removes Linux capabilities |
| `seccompProfile: RuntimeDefault` | Limits syscalls |
| `fsGroup` | Correct volume ownership |

**PodSecurity admission** enforces `privileged`, `baseline`, or `restricted` per namespace. Use `restricted` for application namespaces; run system components in dedicated namespaces with explicit exceptions.

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| No resource requests | Poor scheduling, eviction | Set requests from observed p95 |
| Liveness checks a dependency | Cascading restarts | Liveness = process only |
| Readiness always true | Traffic to unready pods | Real dependency check |
| `latest` image | Non-reproducible rollouts | Pin digest |
| No PDB | Drain takes all replicas | PDB below replica count |
| HPA without requests | HPA cannot compute utilization | Set requests |
| Stateful app in a Deployment | Lost identity/storage on reschedule | StatefulSet |
| Init container without timeout | Pod stuck in Init | Bound the wait |
| `terminationGracePeriodSeconds` too short | In-flight requests dropped | Exceed shutdown time |
| CronJob not idempotent | Duplicate side effects | Idempotency key |

---

## Related

- [kubectl](01-kubectl.md)
- [Networking, config, and storage](03-networking-config-storage.md)
- [Debugging](04-debugging.md)
- [Operations](05-operations.md)

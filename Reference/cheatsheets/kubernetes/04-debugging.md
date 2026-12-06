# Kubernetes — Debugging

Debugging Kubernetes is mostly answering one question: **which layer failed?**

```text
Scheduled? → Image pulled? → Container started? → Probe passed? → Traffic routed? → Dependency healthy?
```

Each layer has a different command and a different owner. Guessing wastes more time than checking in order.

---

## Triage Flow

```mermaid
flowchart TD
    A[Pod not working] --> B{Phase?}
    B -->|Pending| C[Scheduling: resources, taints, affinity, PVC]
    B -->|ContainerCreating| D[Volumes, image pull, CNI]
    B -->|Running but not Ready| E[Probes, app startup, dependencies]
    B -->|CrashLoopBackOff| F[Logs --previous, exit code, OOM]
    B -->|Running and Ready| G[Service, endpoints, NetworkPolicy, Ingress]
    C --> H[kubectl describe pod / events]
    D --> H
    E --> I[kubectl logs, exec, describe]
    F --> I
    G --> J[endpointslices, curl from pod, ingress]
```

---

## First Commands

```bash
# What is the pod doing?
kubectl get pod <pod> -o wide
kubectl describe pod <pod>

# Recent events, newest last
kubectl get events --sort-by=.lastTimestamp
kubectl events --for pod/<pod>

# Container logs (current and previous)
kubectl logs <pod> --tail=200
kubectl logs <pod> --previous --tail=200

# Resource usage
kubectl top pod <pod>
kubectl top node

# Node conditions
kubectl describe node <node>
```

**`describe` first, logs second.** `describe` shows scheduling, image, mounts, probe failures, and events. Logs show application behavior. Most `Pending` and `ContainerCreating` problems have no logs at all.

---

## Pod States and Reasons

| State / Reason | Meaning | First check |
|---|---|---|
| `Pending` | Not scheduled | `describe`: insufficient CPU/memory, taints, affinity, PVC |
| `ContainerCreating` | Scheduled, setting up | Volume mount, image pull, CNI, secret/config |
| `ImagePullBackOff` | Image cannot be pulled | Image name/tag, registry auth, network |
| `ErrImagePull` | Pull failed | Same as above |
| `CrashLoopBackOff` | Container exits repeatedly | `logs --previous`, exit code, command |
| `OOMKilled` | Memory limit exceeded | Exit 137, memory limit, heap settings |
| `CreateContainerConfigError` | Config/secret missing | ConfigMap/Secret name/key |
| `RunContainerError` | Container runtime failed | Entrypoint, permissions, runtime logs |
| `Completed` | Exited 0 | Expected for Jobs |
| `Error` | Exited non-zero | Logs, exit code |
| `Evicted` | Node pressure | Node disk/memory, requests |
| `Terminating` (stuck) | Finalizer or grace period | Finalizers, PDB, `kubelet` |
| `Unknown` | Node unreachable | Node status, network |

### Exit codes

| Code | Signal | Meaning |
|---|---|---|
| 0 | — | Success |
| 1 | — | Application error |
| 137 | SIGKILL (128+9) | OOMKilled or forced kill |
| 143 | SIGTERM (128+15) | Graceful termination |
| 139 | SIGSEGV (128+11) | Segfault |
| 126 | — | Command not executable |
| 127 | — | Command not found |

```bash
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[*].lastState.terminated.exitCode}'
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[*].lastState.terminated.reason}'
```

---

## Pending Pods

```bash
kubectl describe pod <pod> | sed -n '/Events:/,$p'
```

| Event message | Cause | Fix |
|---|---|---|
| `Insufficient cpu` | Requests exceed allocatable | Lower requests, add nodes, free capacity |
| `Insufficient memory` | Same for memory | Same |
| `node(s) had untolerated taint` | Taint without toleration | Add toleration or remove taint |
| `node(s) didn't match Pod's node affinity` | Affinity too strict | Relax affinity |
| `node(s) didn't match pod anti-affinity` | Anti-affinity conflict | Relax rules or add nodes |
| `persistentvolumeclaim not found` | PVC missing | Create PVC |
| `pod has unbound immediate PersistentVolumeClaims` | No PV/provisioner | Check StorageClass, capacity |
| `exceeded quota` | ResourceQuota | Raise quota or lower requests |
| `no nodes available` | Cluster empty/unavailable | Check nodes |

```bash
# What is allocatable vs requested?
kubectl describe node <node> | sed -n '/Allocated resources:/,/Events:/p'

# Are PVCs bound?
kubectl get pvc -n <ns>

# Are nodes ready and schedulable?
kubectl get nodes
kubectl describe node <node> | grep -A5 Conditions
```

---

## Image Pull Failures

```bash
kubectl describe pod <pod> | grep -A10 Events
```

| Message | Cause | Fix |
|---|---|---|
| `manifest unknown` | Tag does not exist | Fix tag/digest |
| `pull access denied` | Private registry, no auth | `imagePullSecrets` |
| `unauthorized` | Expired/invalid credentials | Refresh secret |
| `dial tcp ... timeout` | Network/registry unreachable | Check egress, DNS, proxy |
| `x509: certificate signed by unknown authority` | Private CA | Add CA to node/containerd |
| `toomanyrequests` | Registry rate limit | Authenticate, cache, mirror |

```bash
# Create a pull secret
kubectl create secret docker-registry regcred \
  --docker-server=registry.example.com \
  --docker-username=deployer \
  --docker-password="$TOKEN" \
  --docker-email=ops@example.com

# Reference it
spec:
  imagePullSecrets:
    - name: regcred
```

**Pin digests in production:** `image: registry.example.com/api@sha256:...`. Tags can be moved; digests cannot.

---

## CrashLoopBackOff

```bash
# Previous container logs (the one that crashed)
kubectl logs <pod> --previous --tail=200

# Exit code and reason
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[0].lastState.terminated}'

# Events
kubectl describe pod <pod> | sed -n '/Events:/,$p'
```

| Cause | Evidence | Fix |
|---|---|---|
| App error on startup | Stack trace in logs | Fix config/code |
| Missing env/config | `CreateContainerConfigError` | Add ConfigMap/Secret key |
| Wrong command/entrypoint | `exec format error`, 126/127 | Fix Dockerfile/command |
| OOMKilled | Exit 137, `reason: OOMKilled` | Raise memory limit; fix leak |
| Liveness probe kills it | Probe failures in events | Fix probe or startup time |
| Permission denied | `permission denied` in logs | `runAsUser`, file ownership |
| Dependency unavailable | Connection refused | Wait/retry, init container |
| Read-only filesystem | `EROFS` | Add writable `emptyDir` |

**Backoff:** 10s, 20s, 40s, ... capped at 5 minutes. The container is not restarting continuously; it is waiting. Fix the cause, then delete the pod to reset the backoff.

---

## OOMKilled

```bash
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
# OOMKilled

kubectl top pod <pod> --containers
```

| Cause | Fix |
|---|---|
| Memory limit too low | Raise limit; measure p99 working set |
| JVM heap not container-aware | `-XX:MaxRAMPercentage=75` |
| Go GC not limited | `GOMEMLIMIT`, `GOGC` |
| Leak | Heap/profile; restart is not a fix |
| Sidecar memory | Set sidecar requests/limits |

**Set the memory limit above the runtime's own limit.** A JVM with `-Xmx512m` in a 512Mi container will be OOMKilled by non-heap memory. Leave 20–30% headroom.

---

## Running but Not Ready

```bash
kubectl describe pod <pod> | grep -A20 Conditions
kubectl describe pod <pod> | grep -A10 Readiness
kubectl logs <pod> --tail=100
kubectl exec -it <pod> -- curl -v localhost:8080/health/ready
```

| Cause | Fix |
|---|---|
| App still starting | Startup probe, `initialDelaySeconds` |
| Dependency down | Readiness should fail; fix dependency |
| Wrong probe path/port | Correct path/port |
| Probe timeout too short | Raise `timeoutSeconds` |
| TLS/self-signed | Probe scheme `HTTPS`, `insecureSkipVerify` |
| Readiness depends on write access | Separate liveness/readiness |

**Not Ready is correct behavior when a dependency is down.** The problem is the dependency, not the probe.

---

## Service and Ingress Failures

```bash
# Endpoints: should list ready pod IPs
kubectl get endpointslices -l kubernetes.io/service-name=<svc>

# Service and pod labels
kubectl get svc <svc> --show-labels
kubectl get pods -l <selector> --show-labels

# Test from inside the cluster
kubectl run -it --rm netshoot --image=nicolaka/netshoot --restart=Never -- \
  curl -v http://<svc>.<ns>.svc.cluster.local:<port>/health

# Ingress status and events
kubectl describe ingress <ingress>
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --tail=100
```

| Symptom | Cause | Fix |
|---|---|---|
| No endpoints | Selector mismatch | Match labels |
| No endpoints | Pods not Ready | Fix readiness |
| No endpoints | Wrong `targetPort` name | Name ports consistently |
| Connection refused | App listens on `127.0.0.1` | Listen on `0.0.0.0` |
| Timeout | NetworkPolicy | Allow ingress/egress |
| 502 from Ingress | Upstream not ready/port wrong | Check Service/endpoints |
| 504 from Ingress | Upstream timeout | Raise proxy timeout; fix latency |
| 404 from Ingress | Path/host mismatch | Check `pathType`, host |
| TLS error | Secret missing/wrong namespace | Fix secret |

---

## DNS Failures

```bash
kubectl exec -it <pod> -- cat /etc/resolv.conf
kubectl exec -it <pod> -- nslookup <svc>.<ns>.svc.cluster.local
kubectl run -it --rm dns-test --image=busybox:1.36 --restart=Never -- \
  nslookup kubernetes.default.svc.cluster.local
```

| Cause | Fix |
|---|---|
| Default-deny egress without DNS | Allow UDP/TCP 53 to kube-system |
| `ndots:5` search latency | Use FQDN with trailing dot; tune `ndots` |
| CoreDNS down | Check `kube-system` CoreDNS pods |
| Wrong namespace | Use fully qualified name |
| NetworkPolicy blocks DNS | Add DNS egress rule |

**DNS is the first casualty of default-deny egress.** If every service lookup fails after a NetworkPolicy change, check DNS before anything else.

---

## Node Problems

```bash
kubectl get nodes
kubectl describe node <node> | grep -A10 Conditions
kubectl get pods -A --field-selector spec.nodeName=<node>
```

| Condition | Meaning | Fix |
|---|---|---|
| `MemoryPressure` | Node low on memory | Evict/raise capacity |
| `DiskPressure` | Node low on disk | Clean images/logs, expand disk |
| `PIDPressure` | Too many processes | Find fork bomb/leak |
| `NetworkUnavailable` | CNI not ready | Check CNI pods |
| `Ready=False` | Kubelet not reporting | SSH: kubelet, container runtime, disk |
| `Ready=Unknown` | Node unreachable | Network/cloud provider |

```bash
# On the node
systemctl status kubelet
journalctl -u kubelet -n 200 --no-pager
systemctl status containerd
df -h
free -m
```

**Do not delete a node object to "fix" NotReady.** It can orphan pods and volumes. Fix kubelet/runtime or let the cloud controller replace the node.

---

## Evicted Pods

```bash
kubectl get pods -A --field-selector status.phase=Failed
kubectl describe pod <evicted-pod> | grep -A5 "Status:"
```

| Eviction reason | Cause | Fix |
|---|---|---|
| `MemoryPressure` | Node memory exhausted | Set requests; raise capacity |
| `DiskPressure` | Node disk full | Clean images/logs; expand |
| `EphemeralStorage` | EmptyDir/logs exceed limit | Set `ephemeral-storage` limits |
| `PIDPressure` | Process limit | Fix leak/fork bomb |

Evicted pods remain in `Failed` until deleted. Use `kubectl delete pod --field-selector status.phase=Failed` in a cleanup job, not blindly in production.

---

## Stuck Terminating

```bash
kubectl get pod <pod> -o yaml | grep -A5 finalizers
kubectl get pod <pod> -o jsonpath='{.metadata.deletionGracePeriodSeconds}'
```

| Cause | Fix |
|---|---|
| Finalizer not removed | Fix the controller/CRD; remove finalizer as last resort |
| `terminationGracePeriodSeconds` long | Wait or lower |
| PDB blocks eviction | Adjust PDB or wait |
| Kubelet unreachable | Node recovery; force delete only if node is gone |
| Volume detach stuck | Check CSI controller/attachment |

`kubectl delete pod --force --grace-period=0` removes the API object but does not guarantee the container stopped. Use it only when the node is confirmed gone.

---

## RBAC and Admission Failures

```bash
kubectl auth can-i create pods --namespace=prod
kubectl auth can-i '*' '*' --as=system:serviceaccount:prod:deployer
kubectl describe rolebinding <binding> -n prod
kubectl describe clusterrolebinding <binding>
```

| Error | Cause | Fix |
|---|---|---|
| `forbidden: User ... cannot ...` | RBAC | Add Role/ClusterRole binding |
| `admission webhook ... denied` | Validating webhook | Check webhook logs/policy |
| `pod security admission: restricted` | PSA violation | Fix securityContext |
| `failed quota: ...` | ResourceQuota | Raise quota |
| `LimitRange` rejection | Min/max constraints | Adjust requests/limits |
| `no matches for kind` | CRD not installed | Install CRD/operator |

**RBAC errors name the verb and resource.** Read the message literally; it usually tells you exactly which permission is missing.

---

## Control Plane and Cluster-Wide Issues

```bash
kubectl get componentstatuses          # deprecated but quick
kubectl get pods -n kube-system
kubectl logs -n kube-system kube-apiserver-<node> --tail=100
kubectl get --raw='/readyz?verbose'
kubectl get --raw='/livez?verbose'
kubectl api-resources
```

| Symptom | Check |
|---|---|
| `kubectl` times out | API server, load balancer, auth |
| All pods fail to schedule | Scheduler, nodes, quotas |
| Services stop resolving | CoreDNS, kube-proxy/CNI |
| New pods stuck ContainerCreating | CNI, CSI, image pull |
| `etcdserver: request timed out` | etcd disk latency, compaction |
| Certificate errors | API server cert expiry, CA |

Managed clusters hide the control plane; use the provider's control-plane logs and status. Do not assume you can SSH into it.

---

## Debug Checklist

```text
1. kubectl get pod -o wide            → phase, node, IP
2. kubectl describe pod               → events, conditions, mounts, probes
3. kubectl logs --previous            → crash cause
4. exit code / reason                 → OOM, SIGTERM, app error
5. kubectl get events --sort-by=...   → cluster-level cause
6. kubectl top pod/node               → resource pressure
7. endpointslices                     → traffic path
8. curl/nslookup from a debug pod     → network/DNS
9. kubectl auth can-i                 → permission
10. node conditions                   → infrastructure
```

---

## Common Mistakes

| Mistake | Why it hurts | Better |
|---|---|---|
| Only reading current logs | Crash cause is in the previous container | `--previous` |
| Restarting before reading events | Loses evidence | `describe` first |
| Blaming the app for Pending | Scheduling/resource issue | Check events |
| Raising memory limit without profiling | Hides leak | Profile, then raise |
| Deleting pods to "fix" | Controller recreates them | Fix desired state |
| Ignoring readiness | Traffic to broken pods | Real readiness probe |
| Debugging Ingress before Service | Wrong layer | Endpoints first |
| Force-deleting stuck pods | Orphans state | Fix finalizer/node |
| Assuming NetworkPolicy works | CNI may not enforce | Verify CNI |
| No `--namespace` | Wrong namespace | Set context namespace |

---

## Related

- [kubectl](01-kubectl.md)
- [Workloads](02-workloads.md)
- [Networking, config, and storage](03-networking-config-storage.md)
- [Operations](05-operations.md)

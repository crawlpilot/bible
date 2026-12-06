# kubectl — Command Reference

Set a namespace once to avoid `-n` on every command:

```bash
kubectl config set-context --current --namespace=prod
```

---

## Contexts and Configuration

```bash
# List contexts and current context
kubectl config get-contexts

# Switch cluster/user/namespace
kubectl config use-context prod-us-east-1

# Inspect the merged kubeconfig
kubectl config view --minify

# Set a namespace on the current context
kubectl config set-context --current --namespace=prod

# Use a specific kubeconfig
KUBECONFIG=~/.kube/prod.yaml kubectl get pods

# Merge multiple kubeconfigs
KUBECONFIG=~/.kube/dev.yaml:~/.kube/prod.yaml kubectl config view --flatten

# Cluster and client version
kubectl version --short
kubectl cluster-info
```

**Contexts are the guardrail.** Use separate contexts per cluster, never `kubectl` against production with a default dev context. Tools like `kubectx`/`kubens` make switching explicit.

---

## Reading Resources

```bash
# List pods with node and IP
kubectl get pods -o wide

# All namespaces
kubectl get pods -A

# Label selector
kubectl get pods -l app=orders-api,tier=backend

# Field selector (limited fields: metadata.name, status.phase, spec.nodeName)
kubectl get pods --field-selector status.phase=Running
kubectl get pods --field-selector spec.nodeName=node-1

# Show labels
kubectl get pods --show-labels

# Sort by restart count (jsonpath)
kubectl get pods --sort-by='.status.containerStatuses[0].restartCount'

# Custom columns
kubectl get pods -o custom-columns='NAME:.metadata.name,NODE:.spec.nodeName,STATUS:.status.phase'

# JSONPath
kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.podIP}{"\n"}{end}'

# Watch
kubectl get pods -w

# Describe: events, conditions, container states, mounts
kubectl describe pod orders-api-7d9f8c6b5-abcde

# Events, newest last
kubectl get events --sort-by=.lastTimestamp
kubectl events --for pod/orders-api-7d9f8c6b5-abcde

# YAML/JSON
kubectl get deployment orders-api -o yaml
kubectl get pod orders-api-7d9f8c6b5-abcde -o json
```

**`kubectl get all` is not everything.** It covers pods, services, deployments, replicasets, statefulsets, daemonsets, jobs, cronjobs, and replica controllers — not configmaps, secrets, PVCs, ingress, or RBAC.

```bash
# Discover resources
kubectl api-resources
kubectl api-resources --namespaced=true
kubectl api-resources --api-group=apps

# Field documentation
kubectl explain deployment.spec.strategy
kubectl explain deployment.spec.strategy --recursive
kubectl explain pod.spec.containers.resources
```

---

## Logs, Exec, and Files

```bash
# Logs
kubectl logs orders-api-7d9f8c6b5-abcde
kubectl logs -f orders-api-7d9f8c6b5-abcde
kubectl logs --tail=200 orders-api-7d9f8c6b5-abcde
kubectl logs --since=10m orders-api-7d9f8c6b5-abcde
kubectl logs --previous orders-api-7d9f8c6b5-abcde   # crashed container
kubectl logs -c istio-proxy orders-api-7d9f8c6b5-abcde
kubectl logs -l app=orders-api --max-log-requests=10

# Exec
kubectl exec -it orders-api-7d9f8c6b5-abcde -- sh
kubectl exec -it orders-api-7d9f8c6b5-abcde -c api -- env

# Copy files
kubectl cp orders-api-7d9f8c6b5-abcde:/tmp/dump.txt ./dump.txt
kubectl cp ./config.yaml orders-api-7d9f8c6b5-abcde:/tmp/config.yaml

# Port-forward (local 8080 → pod 8080)
kubectl port-forward pod/orders-api-7d9f8c6b5-abcde 8080:8080

# Port-forward a service (load balances across pods)
kubectl port-forward svc/orders-api 8080:80

# Attach to a running process's stdin/stdout
kubectl attach -it orders-api-7d9f8c6b5-abcde
```

**`kubectl cp` requires `tar` in the container.** Distroless images do not have it. Use `kubectl exec` with a stream or an object-store upload instead.

---

## Applying and Diffing

```bash
# Apply a manifest
kubectl apply -f deployment.yaml

# Apply a directory
kubectl apply -f manifests/

# Apply a Kustomize overlay
kubectl apply -k overlays/prod

# Preview without applying
kubectl diff -f deployment.yaml

# Server-side apply (tracks field ownership)
kubectl apply --server-side --field-manager=deploy-bot -f deployment.yaml

# Render Kustomize without applying
kubectl kustomize overlays/prod

# Delete
kubectl delete -f deployment.yaml
kubectl delete pod orders-api-7d9f8c6b5-abcde

# Delete with a grace period (last resort)
kubectl delete pod orders-api-7d9f8c6b5-abcde --grace-period=0 --force

# Replace (delete + recreate; causes downtime)
kubectl replace --force -f deployment.yaml
```

| Command | Semantics | Use |
|---|---|---|
| `apply` | Declarative, records last-applied | Normal workflow |
| `create` | Imperative, fails if exists | One-off/bootstrap |
| `replace` | Replaces the whole object | Recovery, immutable fields |
| `patch` | Partial update | Automation, small changes |
| `edit` | Opens editor | Debugging, not source control |
| `diff` | Shows server vs file | Pre-deploy check |

**`--force` and `--grace-period=0` skip graceful termination.** They can corrupt stateful workloads and leave orphaned resources. Use only when a pod is stuck on a node that is already gone.

---

## Rollouts and Scaling

```bash
# Watch a rollout
kubectl rollout status deployment/orders-api

# History
kubectl rollout history deployment/orders-api
kubectl rollout history deployment/orders-api --revision=3

# Undo to the previous revision
kubectl rollout undo deployment/orders-api

# Undo to a specific revision
kubectl rollout undo deployment/orders-api --to-revision=3

# Restart all pods (rolling)
kubectl rollout restart deployment/orders-api

# Pause/resume a rollout
kubectl rollout pause deployment/orders-api
kubectl rollout resume deployment/orders-api

# Scale
kubectl scale deployment/orders-api --replicas=6

# Autoscale (requires metrics-server)
kubectl autoscale deployment/orders-api --min=3 --max=12 --cpu-percent=70

# Check HPA status
kubectl get hpa orders-api -o yaml
```

**`rollout restart` is not a rollback.** It recreates pods with the same image. Use `undo` to change the spec back.

---

## Waiting and Readiness

```bash
# Wait for a pod to be Ready
kubectl wait --for=condition=Ready pod/orders-api-7d9f8c6b5-abcde --timeout=120s

# Wait for a deployment to finish rolling out
kubectl wait --for=condition=Available deployment/orders-api --timeout=300s

# Wait for a Job
kubectl wait --for=condition=Complete job/db-migrate --timeout=600s

# Wait for deletion
kubectl wait --for=delete pod/orders-api-7d9f8c6b5-abcde --timeout=60s
```

`kubectl wait` blocks until the condition is true **or the timeout expires**. It is the right primitive for CI/CD gates; `sleep` is not.

---

## Debugging Pods

```bash
# Ephemeral debug container in an existing pod (shares namespaces)
kubectl debug -it orders-api-7d9f8c6b5-abcde \
  --image=busybox:1.36 --target=api -- sh

# Copy a pod and change its command (does not touch the original)
kubectl debug orders-api-7d9f8c6b5-abcde \
  --copy-to=orders-api-debug --container=api -- sh

# Debug a node
kubectl debug node/node-1 -it --image=busybox -- sh

# Throwaway pod for network tests
kubectl run netshoot --rm -it --image=nicolaka/netshoot --restart=Never -- bash

# Check DNS from inside the cluster
kubectl run dns-test --rm -it --image=busybox:1.36 --restart=Never -- \
  nslookup orders-api.prod.svc.cluster.local
```

**`kubectl debug` is preferable to installing tools in production images.** Distroless and scratch images have no shell; ephemeral containers attach to the pod's namespaces without restarting it.

---

## Nodes and Scheduling

```bash
# Node status, capacity, allocatable
kubectl get nodes -o wide
kubectl describe node node-1

# Resource usage (requires metrics-server)
kubectl top nodes
kubectl top pods -A --sort-by=memory

# Mark unschedulable
kubectl cordon node-1

# Evict pods and mark unschedulable
kubectl drain node-1 --ignore-daemonsets --delete-emptydir-data

# Return to service
kubectl uncordon node-1

# Taints
kubectl taint nodes node-1 dedicated=gpu:NoSchedule
kubectl taint nodes node-1 dedicated=gpu:NoSchedule-

# Show taints and labels
kubectl get nodes -o custom-columns='NAME:.metadata.name,TAINTS:.spec.taints'
```

**`drain` respects PodDisruptionBudgets.** If a PDB blocks eviction, drain waits. Use `--timeout` and investigate rather than `--force`.

---

## RBAC and Identity

```bash
# Can I do this?
kubectl auth can-i create pods
kubectl auth can-i delete deployments --namespace=prod
kubectl auth can-i '*' '*' --all-namespaces

# As another user/service account
kubectl auth can-i list secrets --as=system:serviceaccount:prod:deployer
kubectl auth can-i get pods --as=alice

# Who am I?
kubectl auth whoami

# Service account token (short-lived)
kubectl create token deployer -n prod --duration=1h

# Inspect roles and bindings
kubectl get roles,rolebindings -n prod
kubectl get clusterroles,clusterrolebindings
kubectl describe clusterrole view
```

**`can-i` checks authorization, not admission.** A webhook or PodSecurity policy can still reject the request after RBAC allows it.

---

## Output and Automation

```bash
# JSONPath: pod name and restart count
kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.containerStatuses[0].restartCount}{"\n"}{end}'

# Custom columns with wide output
kubectl get pods -o custom-columns='NAME:.metadata.name,READY:.status.containerStatuses[*].ready,RESTARTS:.status.containerStatuses[*].restartCount'

# Server-side dry run
kubectl apply --dry-run=server -f deployment.yaml

# Client-side dry run (no API call)
kubectl apply --dry-run=client -f deployment.yaml

# Export a clean manifest (strip runtime fields)
kubectl get deployment orders-api -o yaml \
  | kubectl-neat > orders-api.yaml
```

`--dry-run=server` validates admission and defaulting; `client` only validates locally. Use server-side in CI when the cluster is reachable.

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Wrong context | Changes in the wrong cluster | `kubectl config current-context` before writes |
| `kubectl edit` in production | Drift from Git | GitOps or `apply` from source |
| `delete pod` to "stop" a Deployment | Pod is recreated | Scale to 0 or delete the Deployment |
| `--force` on a stuck pod | Orphaned volumes/state | Fix the node; avoid force |
| `kubectl get all` | Misses secrets, PVCs, ingress | Use `api-resources` |
| No `--namespace` | Operates on `default` | Set context namespace |
| Applying `latest` image | Non-reproducible rollouts | Pin digest/tag |
| Ignoring `kubectl diff` | Surprise changes | Diff before apply |
| `drain` without PDB | Full outage | Add PDBs; check evictions |
| Reading logs only from the current container | Misses crash cause | `--previous` |

---

## Related

- [Workloads](02-workloads.md)
- [Networking, config, and storage](03-networking-config-storage.md)
- [Debugging](04-debugging.md)
- [Operations](05-operations.md)

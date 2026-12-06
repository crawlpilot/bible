# Kubernetes — Networking, Configuration, and Storage

---

## Services

A Service gives pods a stable virtual IP and DNS name. Pods are ephemeral; the Service selector tracks ready endpoints.

```yaml
apiVersion: v1
kind: Service
metadata:
  name: orders-api
  namespace: prod
spec:
  type: ClusterIP
  selector:
    app: orders-api
  ports:
    - name: http
      port: 80          # Service port
      targetPort: http  # container port name or number
```

```bash
kubectl get svc orders-api
kubectl get endpointslices -l kubernetes.io/service-name=orders-api
kubectl describe svc orders-api
```

| Type | Reachable from | Use | Cost |
|---|---|---|---|
| `ClusterIP` | Inside cluster | Internal service-to-service | Free |
| `NodePort` | Any node IP:30000–32767 | Dev, legacy ingress | Free |
| `LoadBalancer` | Internet/VPC | Public or private LB | Cloud LB cost |
| `ExternalName` | Inside cluster | CNAME to external DNS | Free |
| Headless (`clusterIP: None`) | Inside cluster | Stable pod DNS, StatefulSets | Free |

### Headless Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres-headless
spec:
  clusterIP: None
  selector:
    app: postgres
  ports:
    - port: 5432
      targetPort: 5432
```

DNS returns one A/AAAA record per ready pod: `postgres-0.postgres-headless.prod.svc.cluster.local`. Clients must handle multiple IPs; there is no virtual IP or load balancing.

### LoadBalancer details

```yaml
spec:
  type: LoadBalancer
  externalTrafficPolicy: Local   # preserve client IP; only nodes with pods receive traffic
  sessionAffinity: None
  ports:
    - port: 443
      targetPort: 8443
```

`externalTrafficPolicy: Local` avoids an extra hop and preserves source IP, but traffic to a node without a local pod is dropped. `Cluster` spreads traffic but SNATs the source.

### Port naming

Name container ports and reference the name in the Service:

```yaml
containers:
  - name: api
    ports:
      - name: http
        containerPort: 8080
```

Named ports survive port changes and make Ingress/Service definitions readable. A mismatch between `targetPort` name and the container port name produces an empty endpoint set.

---

## DNS

```text
<service>.<namespace>.svc.cluster.local
<pod-ip-dashes>.<namespace>.pod.cluster.local
```

| Query | Resolves |
|---|---|
| `orders-api` | Same namespace |
| `orders-api.prod` | Service in `prod` |
| `orders-api.prod.svc.cluster.local` | Fully qualified |
| `postgres-0.postgres-headless.prod.svc.cluster.local` | StatefulSet pod |

```bash
# Inspect resolver config
kubectl exec -it deploy/orders-api -- cat /etc/resolv.conf

# Test DNS
kubectl run -it --rm dns-test --image=busybox:1.36 --restart=Never -- \
  nslookup orders-api.prod.svc.cluster.local
```

**`ndots:5` is a common latency trap.** A name with fewer than 5 dots triggers search-domain attempts before the absolute name. Use FQDN with a trailing dot (`orders-api.prod.svc.cluster.local.`) or tune `dnsConfig.options`.

```yaml
spec:
  dnsPolicy: ClusterFirst
  dnsConfig:
    options:
      - name: ndots
        value: "2"
```

---

## Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: orders
  namespace: prod
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    nginx.ingress.kubernetes.io/proxy-body-size: "10m"
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - api.example.com
      secretName: api-tls
  rules:
    - host: api.example.com
      http:
        paths:
          - path: /orders
            pathType: Prefix
            backend:
              service:
                name: orders-api
                port:
                  number: 80
```

| `pathType` | Semantics |
|---|---|
| `Exact` | Exact path match |
| `Prefix` | Path element prefix (`/orders` matches `/orders/1`, not `/ordersfoo`) |
| `ImplementationSpecific` | Controller-defined |

**Ingress is a routing spec, not a load balancer.** The cluster needs an ingress controller (NGINX, ALB, Traefik, Envoy Gateway). `ingressClassName` selects it.

**TLS secret must be in the same namespace as the Ingress** and contain `tls.crt` and `tls.key`. cert-manager can issue and renew it.

---

## Gateway API

Gateway API is the successor to Ingress: role-oriented, expressive, and portable across implementations.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: public
  namespace: infra
spec:
  gatewayClassName: cilium
  listeners:
    - name: https
      port: 443
      protocol: HTTPS
      tls:
        mode: Terminate
        certificateRefs:
          - name: api-tls
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: orders
  namespace: prod
spec:
  parentRefs:
    - name: public
      namespace: infra
  hostnames:
    - api.example.com
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /orders
      backendRefs:
        - name: orders-api
          port: 80
```

| Object | Owner | Purpose |
|---|---|---|
| `GatewayClass` | Infra/platform | Which controller implements gateways |
| `Gateway` | Infra/platform | Listener, TLS, addresses |
| `HTTPRoute` | App team | Host/path routing to Services |

Gateway API supports header matching, traffic splitting, redirects, and cross-namespace references (`ReferenceGrant`). Prefer it for new platforms; Ingress remains widely supported.

---

## NetworkPolicy

By default, all pods can talk to all pods. NetworkPolicy is additive allow-listing, enforced by the CNI (Calico, Cilium, Antrea). **If the CNI does not support it, the policy is silently ignored.**

```yaml
# Default deny all ingress and egress in the namespace
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: prod
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
```

```yaml
# Allow orders-api to receive traffic from the ingress controller
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: orders-api-allow-ingress
  namespace: prod
spec:
  podSelector:
    matchLabels:
      app: orders-api
  policyTypes:
    - Ingress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: ingress-nginx
        - podSelector:
            matchLabels:
              app: frontend
      ports:
        - protocol: TCP
          port: 8080
```

```yaml
# Allow DNS egress (required after default-deny egress)
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: prod
spec:
  podSelector: {}
  policyTypes:
    - Egress
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
```

**Default-deny egress breaks DNS first.** Always add the DNS rule before debugging application connectivity.

| Selector | Matches |
|---|---|
| `podSelector` | Pods in the policy's namespace |
| `namespaceSelector` | All pods in matching namespaces |
| `namespaceSelector` + `podSelector` in one `from` entry | Pods matching both |
| Separate `from` entries | OR semantics |
| `ipBlock` | CIDR, with `except` |

---

## ConfigMaps

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: orders-config
  namespace: prod
data:
  LOG_LEVEL: info
  FEATURE_FLAGS: "checkout_v2,fast_search"
  app.yaml: |
    server:
      port: 8080
    timeout: 5s
```

```bash
kubectl create configmap orders-config --from-literal=LOG_LEVEL=info
kubectl create configmap app-config --from-file=app.yaml
kubectl get configmap orders-config -o yaml
```

| Consumption | Updates propagate? | Use |
|---|---|---|
| `envFrom` / `env.valueFrom` | No (requires pod restart) | Simple settings |
| Volume mount | Yes, eventually (~1 min) | Files, config reload |
| `subPath` mount | No | Single file, no updates |

**ConfigMap size limit is 1 MiB.** Large configs belong in a volume, object store, or a dedicated config service.

Mark immutable ConfigMaps to avoid accidental updates and reduce API server load:

```yaml
immutable: true
```

---

## Secrets

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: orders-db
  namespace: prod
type: Opaque
stringData:
  url: postgresql://orders:password@postgres:5432/orders
```

```bash
kubectl create secret generic orders-db \
  --from-literal=url='postgresql://...' \
  --namespace=prod

kubectl get secret orders-db -o jsonpath='{.data.url}' | base64 -d
```

| Fact | Implication |
|---|---|
| `data` is base64, not encryption | Anyone with read access can decode |
| Secrets are namespace-scoped | Cross-namespace access needs copying or an operator |
| Env vars expose secrets to processes and crash dumps | Prefer volume mounts |
| `kubectl describe` hides values | Logs and `exec` do not |
| etcd stores secrets | Enable encryption at rest |

**Production secret management:** External Secrets Operator, Sealed Secrets, Vault Agent Injector, or cloud secret managers. Do not commit plaintext Secrets to Git.

```yaml
# ExternalSecret (External Secrets Operator)
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: orders-db
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: orders-db
  data:
    - secretKey: url
      remoteRef:
        key: prod/orders/db
        property: url
```

---

## Volumes and Persistent Storage

```yaml
# Ephemeral scratch space
volumes:
  - name: cache
    emptyDir:
      sizeLimit: 1Gi

# ConfigMap as files
volumes:
  - name: config
    configMap:
      name: orders-config

# Persistent claim
volumes:
  - name: data
    persistentVolumeClaim:
      claimName: orders-data
```

| Volume | Lifetime | Use |
|---|---|---|
| `emptyDir` | Pod lifetime | Cache, scratch, sidecar sharing |
| `hostPath` | Node lifetime | Node agents only; security risk |
| `configMap` / `secret` | Object lifetime | Configuration |
| `projected` | Pod lifetime | Combine multiple sources |
| `persistentVolumeClaim` | Independent of pod | Databases, uploads, state |

### PV, PVC, StorageClass

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: orders-data
  namespace: prod
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd
  resources:
    requests:
      storage: 100Gi
```

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd
provisioner: ebs.csi.aws.com
parameters:
  type: gp3
  iops: "6000"
  throughput: "250"
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
```

| Access mode | Meaning | Common backend |
|---|---|---|
| `ReadWriteOnce` (RWO) | One node read-write | EBS, GCE PD, local |
| `ReadOnlyMany` (ROX) | Many nodes read-only | NFS, some CSI |
| `ReadWriteMany` (RWX) | Many nodes read-write | EFS, CephFS, NFS |
| `ReadWriteOncePod` (RWOP) | One pod read-write | CSI with support |

**RWO is per node, not per pod.** Two pods on the same node can mount the same RWO volume; pods on different nodes cannot.

| Setting | Guidance |
|---|---|
| `reclaimPolicy: Retain` | Keep data after PVC deletion; safer for databases |
| `reclaimPolicy: Delete` | Default for dynamic provisioning; data is lost |
| `volumeBindingMode: WaitForFirstConsumer` | Schedule pod first, then provision in the right zone |
| `allowVolumeExpansion` | Enables online resize (backend-dependent) |

### StatefulSet storage

```yaml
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

Each replica gets its own PVC (`data-postgres-0`, `data-postgres-1`, ...). Deleting the StatefulSet does not delete the PVCs by default; that is intentional.

---

## Debugging Connectivity

```bash
# Does the Service have endpoints?
kubectl get endpointslices -l kubernetes.io/service-name=orders-api

# Is the pod ready? (not-ready pods are removed from endpoints)
kubectl get pods -l app=orders-api

# Test from inside the cluster
kubectl run -it --rm netshoot --image=nicolaka/netshoot --restart=Never -- \
  curl -v http://orders-api.prod.svc.cluster.local/health

# Check DNS
kubectl run -it --rm dns-test --image=busybox:1.36 --restart=Never -- \
  nslookup orders-api.prod.svc.cluster.local

# Check NetworkPolicy (if CNI supports it)
kubectl get networkpolicy -n prod
kubectl describe networkpolicy -n prod
```

| Symptom | Likely cause |
|---|---|
| Service has no endpoints | Selector mismatch, pods not ready, wrong port name |
| Connection refused | Wrong `targetPort`, app not listening on `0.0.0.0` |
| Timeout | NetworkPolicy, security group, wrong service |
| DNS fails | Default-deny egress without DNS rule, `ndots` |
| 502/504 from Ingress | Pod not ready, wrong port, upstream timeout |
| Works from pod, not from Ingress | Ingress backend/port/class misconfigured |

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Service selector mismatch | No endpoints | Match labels exactly |
| `targetPort` name typo | No endpoints | Name container ports |
| Readiness never fails | Traffic to broken pods | Real readiness check |
| Default-deny egress without DNS | All name resolution fails | Allow UDP/TCP 53 |
| NetworkPolicy without CNI support | Policy silently ignored | Verify CNI |
| Secrets in Git | Credential leak | External secrets |
| `hostPath` for app data | Node-bound, security risk | PVC |
| RWO volume for multiple nodes | Mount failure | RWX or per-pod PVC |
| `reclaimPolicy: Delete` for DB | Data loss on PVC delete | `Retain` |
| Ingress TLS secret in wrong namespace | Certificate not found | Same namespace |

---

## Related

- [kubectl](01-kubectl.md)
- [Workloads](02-workloads.md)
- [Debugging](04-debugging.md)
- [Operations](05-operations.md)

# Amazon Web Services in Action, 2nd Edition

> **One-line tension.** Twenty managed services, one bill, and the design question that survives every AWS release: which boundary, which failure domain, and what does it cost at 10×.

**Book card:** Andreas Wittig and Michael Wittig · Manning, 2018 (2nd edition) · Cloud architecture · **Tier B** · **60 sec / 10 min / 45 min**
**Best for:** AWS system design rounds, landing-zone and VPC reviews, failure-domain and cost questions.
**Skip if:** You need current prices, quotas, or instance types. This is a 2018 baseline; use it for the decision structure and verify the numbers against current AWS documentation.
**Prerequisites:** [AWS service map](../../CloudArchitecture/aws/README.md) · [VPC networking](../../CloudArchitecture/aws/vpc-networking.md) · [IAM](../../CloudArchitecture/aws/iam.md)

### Your Progress

- [ ] 60-second version
- [ ] The book's operating model
- [ ] The four tour clusters
- [ ] The decision toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the three boundaries every AWS design must draw |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Choose a network layout, compute type, data service, and failure strategy |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend blast radius, AZ failure arithmetic, and cost choices under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

AWS documentation explains what each service does. It does not explain how to wire services together, which failure domain a choice creates, or why one design beats another. The gap appears in review: a candidate lists services and cannot say what happens when an AZ or a quota fails.

### The Central Claim

The cloud is a different building model, not a different data center. Infrastructure is code, managed services replace self-operated ones, and hardware failure is normal operation. Every choice trades operational burden, blast radius, and cost.

### The Mechanism in Three Moves

1. **Draw the boundary.** Account, VPC, subnet tier, security group, and IAM role define what can reach what.
2. **Choose the managed primitive.** Compute, storage, database, and queue follow from the access pattern and the failure the business can tolerate.
3. **Design for failure and cost.** Multi-AZ capacity, idempotent retries, queue decoupling, purchasing model, and quota headroom are part of the design.

### The Strongest Counterargument

The book is a 2018 snapshot. Instance types, prices, and quotas have moved. Its durable content is the decision structure and the failure arithmetic, not the price sheet. Verify every number before quoting it.

### One Sentence

Put every workload behind a boundary you can audit, a failure domain you can survive, and a bill you can explain.

> [!IMPORTANT]
> The central decision: choose the failure domain first, then the managed service that fits inside it. A service list is not an architecture.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Infrastructure layers | 3 | Region, Availability Zone, edge location. Each is a different failure domain. |
| S3 storage classes | 7 | Durability, availability, minimum storage duration, and retrieval time drive the archival choice. |
| EC2 purchasing options | 6 | On-Demand, Reserved, Savings Plans, Spot, Dedicated Host, and the baseline define the cost curve. |
| Fault-tolerance principles | 6 | Accept failure, idempotency, retry with jitter, circuit breaker, graceful degradation, chaos testing. |
| Cost levers | 4 | Right-sizing, purchasing model, idle resources, storage tier. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Workload and SLA] -->|defines| B[Account, VPC, IAM]
    B -->|permits| C[Compute choice]
    C -->|reads and writes| D[Managed data service]
    D -->|decoupled by| E[Queue and events]
    E -->|observed by| F[CloudWatch and cost]
    G[AZ failure] -.->|breaks| D
    G -.->|drains| E

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B,C write
    class D storage
    class E,F read
    class G risk
```

The solid path is the build order. The dotted edge is the test every design must pass: when one AZ disappears, what keeps serving?

### The Three Hard Problems

| Problem | The naive answer | The principal answer |
|---|---|---|
| Where the boundary sits | One account, one VPC, security groups open to CIDR ranges | Account per environment, three subnet tiers, security groups that reference other security groups |
| How to survive an AZ | Two AZs with the same capacity as one | Provision 2× per AZ or set the ASG minimum to 2 per AZ; make clients retry through a 60–120 s RDS failover |
| How to use Spot safely | Move batch to Spot and hope | Buffer work in SQS, make every consumer idempotent, use a mixed-fleet ASG, handle the 2-minute warning |

## The 10-Minute Tour

Read the four clusters in order. Each has a decision table and a collapsed reference with the service numbers, configuration rules, and failure details.

### Cluster 1 — Boundary: Accounts, Network, Identity (Chapters 1, 3, 4, 6)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Global infrastructure | Region, AZ, edge location; 150+ edge locations in the 2018 baseline | Placing any workload | Treating an AZ as a rack, or a region as a backup |
| Shared responsibility | AWS secures the cloud; you secure what you put in it | Any compliance or security review | Assuming managed services remove your configuration duty |
| IAM evaluation | Implicit deny, explicit allow, explicit deny wins, SCP caps the account | Every API call | Granting a role `*` because the policy is hard to model |
| VPC layout | `/16` VPC, three `/24` subnet tiers per AZ, route tables per tier | Every production workload | Putting the database in a public subnet |
| Security group chaining | ALB SG → app SG → database SG | Any multi-tier service | Opening the database to a CIDR range |
| CloudFormation | Template as the spec; change sets before apply; drift is an incident | Repeatable infrastructure | Console changes that bypass the template |

<details>
<summary>Reference tour — global infrastructure, EC2, CloudFormation, IAM, VPC</summary>

#### Global infrastructure and pricing

| Layer | Definition | Failure behavior |
|---|---|---|
| Region | Independent geographic deployment such as `us-east-1` or `eu-west-1` | A failure in one region does not affect another |
| Availability Zone | Isolated data center group inside a region, with distinct power and network | The unit of redundancy for multi-AZ designs |
| Edge location | CDN point of presence for CloudFront and Route 53 DNS; 150+ globally | Serves cached content and DNS, not compute |

AWS bills consumption, not hardware. EC2 is per second on Linux and hourly on Windows; S3 charges per GB stored plus per request; RDS charges per instance-hour plus storage. Data transfer is free inside an AZ, $0.01/GB across AZs, $0.02–0.09/GB across regions, and $0.09/GB to the internet for the first 10 TB. The 12-month free tier includes 750 h/month of `t2.micro`, 5 GB of S3, and 20 GB of RDS.

**Shared responsibility.** AWS owns physical infrastructure, network hardware, the hypervisor, and patching of managed services such as the RDS engine and the Lambda runtime. You own guest OS patching on EC2, IAM configuration, VPC and security group design, application security, encryption at rest and in transit, access logging, and compliance controls. AWS patches the RDS engine; you are still responsible for not leaving the database in a public subnet.

#### EC2

| Family | Optimized for | Examples | Use case |
|---|---|---|---|
| General purpose (T, M) | Balanced CPU and RAM | `t3.medium`, `m6g.large` | Web and application servers |
| Compute optimized (C) | High CPU | `c6i.2xlarge` | Batch, ML inference, gaming |
| Memory optimized (R, X) | High RAM | `r6g.8xlarge`, `x2idn` | In-memory databases, analytics |
| Storage optimized (I, D) | NVMe SSD or HDD | `i4i.xlarge`, `d2.8xlarge` | Distributed file systems, data warehouses |
| Accelerated (P, G, Inf) | GPU or FPGA | `p4d.24xlarge`, `g5.xlarge` | ML training, rendering |
| High memory (u-) | 3–24 TB RAM | `u-24tb1.metal` | SAP HANA, in-memory databases |

Graviton is AWS's ARM processor: 20% cheaper per vCPU-hour and up to 40% better price-performance than x86 equivalents, for workloads without x86-only dependencies. The book's sizing heuristic starts at `m6g.large` (2 vCPU, 8 GB) and scales vertically to `m6g.4xlarge` (16 vCPU, 64 GB) before horizontal scaling.

Three AMI types: AWS-managed (Amazon Linux 2023, Ubuntu, Windows Server), Marketplace images from vendors, and custom golden AMIs with pre-installed agents, hardening, and compliance controls. Golden AMIs are built monthly through EC2 Image Builder (Packer is the open-source alternative) with the CloudWatch agent, SSM agent, certificates, and patches baked in. They remove per-instance bootstrap time and enforce consistency.

Lifecycle: `Pending → Running → [Stopping → Stopped → Pending]` or `Shutting-down → Terminated`. Stop and start moves the instance to a new host and changes the public IP. Reboot keeps the host and the IP. Hibernate saves memory to EBS and requires an encrypted root volume and less than 150 GB of RAM. Terminate deletes the root EBS volume by default and always loses instance-store data.

| Purchasing option | Discount | Commitment | Interruption risk | Use case |
|---|---|---|---|---|
| On-Demand | 0% | None | None | Unpredictable or short-term |
| Reserved, 1 year, no upfront | ~30% | 1 year | None | Steady-state baseline |
| Reserved, 3 years, all upfront | ~60% | 3 years | None | Long-lived, cost-sensitive |
| Compute Savings Plans | Up to 66% | 1–3 years | None | Flexible, covers Lambda, Fargate, and EC2 |
| Spot | Up to 90% | None | 2-minute warning | Fault-tolerant batch and stateless workers |
| Dedicated Host | Higher | 1–3 years optional | None | Windows or SQL Server licensing, compliance |

Spot strategy: buffer work in SQS, run a mixed-fleet ASG with an On-Demand base plus Spot capacity, and never put leader nodes, databases, stateful services, or latency-sensitive user paths on Spot.

User data runs once at first launch as root and should stay minimal; long bootstrap scripts slow autoscaling because time-to-healthy grows. Instance metadata is served at `169.254.169.254`. IMDSv1 is vulnerable to SSRF; enforce IMDSv2, which requires a `PUT` request for a session token, through instance metadata options or an organization SCP.

Placement groups: cluster for lowest latency on the same rack (requires enhanced networking and can fail on insufficient capacity), spread for maximum isolation, and partition for rack-aware systems such as Kafka, Cassandra, and HDFS.

#### CloudFormation and the CLI

The CLI shape is `aws <service> <operation> [--options]`. Operational commands from the book:

```bash
aws ec2 describe-instances --filters "Name=instance-state-name,Values=running"
aws s3 sync ./dist s3://my-bucket/ --delete
aws cloudformation deploy --template-file template.yaml --stack-name my-stack
aws sts get-caller-identity
```

Named profiles in `~/.aws/credentials` switch accounts and roles through `AWS_PROFILE` or `--profile`; `aws-vault` stores credentials securely in production.

A template has six section families: `Parameters` (inputs), `Mappings` (static lookup tables), `Conditions` (conditional resources), `Resources` (required), `Outputs` (exports), plus the template version and description. Intrinsic functions: `!Ref` for a parameter or resource ID, `!GetAtt` for an attribute, `!Sub` for string substitution, `!If` for a conditional value, and `!ImportValue` for an export from another stack.

```bash
aws cloudformation create-change-set --stack-name my-stack --template-body file://template.yaml
aws cloudformation describe-change-set --change-set-name my-change-set
aws cloudformation execute-change-set --change-set-name my-change-set
```

Stack policies block replacement of critical resources: `{"Statement": [{"Effect": "Deny", "Action": "Update:Replace", "Resource": "LogicalResourceId/MyRDSInstance"}]}`. Drift detection reports configuration that diverged from the template; treat drift as a compliance incident. Custom resources invoke Lambda during create, update, or delete for resources CloudFormation does not support natively, such as a DNS record, a Datadog monitor, or a Slack notification.

#### IAM

| Identity type | Use case |
|---|---|
| IAM user | A human with long-term credentials; avoid for applications |
| IAM group | A collection of users sharing policies |
| IAM role | Assumed by services, users, or external identities; temporary credentials |
| IAM policy | JSON document defining permissions |

Evaluation: start with implicit deny, evaluate all applicable policies, an explicit allow overrides the implicit deny, an explicit deny overrides every allow including resource-policy allows, and an SCP can block an action that IAM allows. Policy types are identity-based, resource-based (S3 bucket, KMS key, Lambda), permissions boundaries (a maximum), and SCPs (organization guardrails).

Least privilege is the default: grant only the task's needs, review unused permissions with AWS Access Analyzer, and tighten as patterns stabilize. IRSA lets EKS pods assume an IAM role through an OIDC provider with no long-term credentials. Instance profiles give EC2 instances a role; the application reads temporary credentials from IMDS, so no credentials live in code or config.

#### VPC

CIDR rules: do not overlap on-premises ranges, use RFC 1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), and prefer one `10.0.0.0/16` per VPC (65,536 IPs). AWS reserves 5 IPs per subnet: the first four and the last one.

```text
VPC 10.0.0.0/16
  Public   per AZ: 10.0.0.0/24, 10.0.1.0/24, 10.0.2.0/24   (254 usable each)
  Private  per AZ: 10.0.10.0/24, 10.0.11.0/24, 10.0.12.0/24
  Data     per AZ: 10.0.20.0/24, 10.0.21.0/24, 10.0.22.0/24
```

Public subnets hold ALBs, NAT gateways, and bastions, with `0.0.0.0/0` routed to an internet gateway. Private subnets hold EC2, ECS, and EKS, with egress only through a NAT gateway in the same AZ. Data subnets hold RDS, ElastiCache, and OpenSearch with no default route.

| Dimension | Security group | NACL |
|---|---|---|
| Level | Instance or ENI | Subnet |
| State | Stateful; return traffic is automatic | Stateless; allow inbound and outbound explicitly |
| Rules | Allow only | Allow and deny |
| Evaluation | All rules evaluated | Numbered order, first match wins |
| Default | Deny inbound, allow outbound | Allow all |

Chain security groups instead of using CIDR ranges: the ALB group allows 443 from `0.0.0.0/0`, the app group allows 8080 from the ALB group, and the database group allows 5432 from the app group. The chain survives IP changes and keeps the database unreachable from the internet.

NAT gateway is managed, highly available within an AZ, scales from 5 to 45 Gbps, and costs $0.045/hour plus $0.045/GB. A NAT instance is an EC2 host you patch and scale yourself; use it only to save cost in development. Run one NAT gateway per AZ so an AZ failure does not remove egress and cross-AZ transfer charges do not accumulate.

</details>

### Cluster 2 — Data Services (Chapters 2, 7–12)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| S3 object storage | Flat buckets, strong read-after-write consistency since December 2020, 11 nines durability | Any durable blob, static asset, or backup | Treating it as a file system with append or partial writes |
| EBS block storage | Network volumes with IOPS and throughput set independently on `gp3` | Database and OS volumes | Using `gp2` and paying more for coupled IOPS |
| RDS | Managed engine with Multi-AZ durability and asynchronous read replicas | Relational workloads with transactions | Using the standby for reads |
| DynamoDB | Partition-key access with provisioned or on-demand capacity | Predictable key-value access at scale | Adding an LSI after table creation |
| ElastiCache | Redis or Memcached for sessions and object cache | Read-heavy paths with tolerance for a cache miss | No stampede protection on a hot key |
| SQS | Queue with visibility timeout, long polling, and FIFO option | Decoupling producers from consumers | Setting the visibility timeout shorter than the work |

<details>
<summary>Reference tour — WordPress stack, S3, EBS, RDS, DynamoDB, ElastiCache, SQS</summary>

#### The WordPress stack (Chapter 2)

`Internet → ELB → EC2 (WordPress, PHP, Apache) → RDS MySQL (Multi-AZ)`, with EBS for uploads and ElastiCache for session and object cache. Four lessons: the CloudFormation template is the specification and drift is risk; resource dependencies are ordered automatically (EC2 waits for RDS, the ELB waits for EC2) and `DependsOn` is only for what cannot be inferred; a failed stack rolls back atomically; `Outputs` export the ELB DNS name and RDS endpoint for other stacks.

#### S3

Object keys sharing a prefix land on the same partition. AWS automatically partitions at 3,500 PUT/s and 5,500 GET/s per prefix. Modern S3 handles most workloads without prefix tricks, but the history explains why random prefixes were once mandatory.

| Storage class | Durability | Availability | Minimum storage | Use case |
|---|---|---|---|---|
| Standard | 11 nines | 99.99% | None | Hot data |
| Intelligent-Tiering | 11 nines | 99.9% | 30 days | Unknown access pattern |
| Standard-IA | 11 nines | 99.9% | 30 days | Infrequent access, millisecond retrieval |
| One Zone-IA | 11 nines | 99.5% | 30 days | Recreatable, infrequent data |
| Glacier Instant Retrieval | 11 nines | 99.9% | 90 days | Archive with millisecond retrieval |
| Glacier Flexible Retrieval | 11 nines | 99.99% | 90 days | Archive with minutes-to-hours retrieval |
| Glacier Deep Archive | 11 nines | 99.99% | 180 days | 7–10 year archive, 12-hour retrieval |

Lifecycle example: Standard for 0–30 days, Standard-IA for 30–90 days, Glacier after 90 days, delete at 730 days. Versioning creates a new version per PUT and a delete marker per DELETE, so you recover by removing the marker or restoring a version. MFA Delete requires MFA to delete versions or disable versioning. Every version is billed; expire non-current versions with a lifecycle rule.

Block Public Access at the account level overrides policies that grant public access; disable it only for a deliberate public website bucket. Encryption options: SSE-S3 with AWS-managed keys at no cost, SSE-KMS with customer-managed keys, CloudTrail audit, rotation, and $0.03 per 10,000 KMS API calls, SSE-C where the customer supplies the key per request, and DSSE-KMS with two independent keys. A bucket policy can deny unencrypted PUTs with `"StringNotEquals": {"s3:x-amz-server-side-encryption": "aws:kms"}`. Regulated data uses SSE-KMS.

Presigned URLs grant temporary access without exposing credentials, for example `generate_presigned_url('get_object', Params={'Bucket': 'my-bucket', 'Key': 'private-file.pdf'}, ExpiresIn=3600)`. A presigned PUT lets a client upload directly to S3 and bypass the backend; S3 handles multipart upload above 100 MB, up to 5 TB per object. Cross-region replication requires versioning on both buckets, lags seconds to minutes, and serves disaster recovery, data residency, and read-latency goals.

#### EBS and instance store

| Type | Use case | Max IOPS | Max throughput | Latency |
|---|---|---|---|---|
| `gp3` | General-purpose root volume | 16,000 | 1,000 MB/s | Low |
| `gp2` | Legacy general purpose | 16,000 burst | 250 MB/s | Low |
| `io2` Block Express | High-performance database | 256,000 | 4,000 MB/s | Sub-millisecond |
| `io1` | Legacy high-performance | 64,000 | 1,000 MB/s | Sub-millisecond |
| `st1` | Throughput-optimized HDD | 500 | 500 MB/s | Higher |
| `sc1` | Cold HDD, lowest cost | 250 | 250 MB/s | Highest |

Use `gp3` by default: cheaper than `gp2`, with IOPS and throughput configured independently of volume size, and upgradeable with no downtime. `io2` is for Oracle, SQL Server, high-transaction PostgreSQL, or any workload needing consistent sub-millisecond I/O; its durability is 99.999%, one extra nine over `gp3`.

Snapshots are incremental, stored in S3 under AWS management, restorable into any AZ in the region, and copyable across regions. Fast Snapshot Restore pre-warms volumes at $0.75 per AZ-hour per snapshot. Instance store is physically attached NVMe: millions of IOPS and 19 GB/s on some types, but data is lost on stop, terminate, or hardware failure. It suits scratch data, replicated systems such as Kafka and Cassandra, and ML training staging. Families with instance store include `i4i`, `i3`, `d2`, `d3`, and `h1`, and volumes cannot be added after launch.

#### RDS

Multi-AZ replicates synchronously at the block level to a standby in another AZ. The standby is not readable and does not appear in the console. On failure, the DNS record moves to the standby; failover takes 60–120 seconds and the application must retry through the connection reset. Multi-AZ is durability and availability, not read scaling.

Read replicas are asynchronous, up to 5 per primary for MySQL and PostgreSQL, and readable. They scale reads but are eventually consistent; a replica can be promoted to a standalone primary for disaster recovery or migration. Cross-region replicas reduce read latency and support disaster recovery. Replication lag is the metric that decides whether a read can go to a replica; route balance and inventory checks to the primary.

Parameter groups hold engine configuration such as `max_connections` and `innodb_buffer_pool_size`; static parameters need a reboot, dynamic ones apply immediately. Option groups enable engine features such as Oracle Transparent Data Encryption or the MySQL memcached plugin. Never ship the default parameter group: tune at least `max_connections`, `slow_query_log`, and buffer sizes.

Security: keep RDS in a data subnet, allow only the application security group, enable encryption at creation (it cannot be turned on later without a snapshot restore), require SSL with `rds.force_ssl = 1`, and use IAM database authentication where an SDK-generated token replaces a password and stays valid for 15 minutes.

#### DynamoDB

Capacity arithmetic from the book for 1 million users, 10 reads and 1 write per user per day:

```text
Read QPS:  (1,000,000 × 10) / 86,400 = 116 RPS → 116 RCU, or 58 RCU eventually consistent
Write QPS: (1,000,000 × 1)  / 86,400 =  12 WPS → 12 WCU at 1 KB items
Peak with 3× headroom: 348 RCU and 36 WCU provisioned, with Auto Scaling for variance
```

A local secondary index must be created with the table, shares throughput and the 10 GB partition limit with the base table, and serves queries on the same partition key with a different sort key. For a hot key such as `status=PENDING`, add a random suffix `status=PENDING#3` across 1–10 shards and scatter-gather on read.

#### ElastiCache

Session flow: on login, store `{userId, roles, cart, expires}` at `session:{sid}` with `EX 1800`, return the session cookie, then validate each request by reading the key, returning 401 on nil, and refreshing the TTL. Sub-millisecond access removes a database read per authenticated request and TTL cleans up expired sessions.

Cache stampede: when a hot key expires, thousands of requests miss together and hit the database. Two fixes: probabilistic early expiration, refreshing when `current_time > expiry - random(0, 10)`, or a distributed lock on miss so one request refreshes while the rest wait and retry.

#### SQS

Visibility timeout hides a message from other consumers after receipt. If the consumer crashes before deleting, the message reappears when the timeout ends. Set the timeout to 6× the expected processing time.

Long polling waits up to 20 seconds for a message instead of returning immediately, cutting empty receives by 99% and lowering cost and latency. Standard queues offer best-effort ordering with possible duplicates. FIFO queues give strict ordering within a Message Group ID and exactly-once processing inside a 5-minute deduplication window. For ordering, use FIFO, use Kinesis with shard-level ordering, or carry a sequence number and handle reordering in the consumer.

</details>

### Cluster 3 — Architecture and Failure (Chapters 13–16)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Multi-AZ HA | Active-active compute in two AZs; active-passive RDS | Any production service | Sizing each AZ for half the peak |
| Auto Scaling | Target tracking, step, scheduled, and predictive policies | Variable load | EC2 health checks alone on a web tier |
| Async decoupling | SQS between producer and worker, queue-depth scaling | Bursty or long-running work | Synchronous calls that block the user for 30 s |
| Fault tolerance | Idempotency, retry with jitter, circuit breaker, degradation, chaos | Every remote call | Retrying without jitter or an idempotency key |

<details>
<summary>Reference tour — multi-AZ, ASG, CloudWatch, ELB, decoupling, scaling, fault tolerance</summary>

#### Multi-AZ and capacity arithmetic

Deploy across at least two AZs. EC2 and ECS are active-active; RDS Multi-AZ is active-passive because the standby serves nothing. The constraint: if one of two AZs fails, the survivor must carry 100% of traffic.

```text
Normal:  2 AZs × 4 instances = 8 total; load per instance = X/8
Failure: 4 instances carry X; each survivor handles 2× normal load
Rule:    provision for 2× peak per AZ, or set the ASG minimum to 2 per AZ
```

ASG health checks: EC2 health checks confirm the instance is running and basic checks pass; ELB health checks confirm the application endpoint responds. Use ELB health checks in production, because an instance can be EC2-healthy while returning 500s.

| Scaling policy | Behavior | Use case |
|---|---|---|
| Target tracking | Holds a metric at target, such as 60% CPU or 1,000 ALB requests per target | Most workloads |
| Step scaling | Adds or removes capacity in steps at alarm thresholds | Distinct load bands |
| Scheduled | Changes capacity on a schedule | Predictable business-hours load |
| Predictive | Pre-scales from a forecast | Recurring spikes |

Target tracking is preferred: AWS runs the controller and you declare the metric. Scale-in protection keeps long-running batch instances alive during scale-in. Lifecycle hooks run code at `Pending:Wait` before service and `Terminating:Wait` before termination, which is where you install software, register with service discovery, drain connections, and flush state. Instance warmup holds new instances out of the metrics so they do not trigger another scale-out.

#### CloudWatch

Metrics come from every service by default, from `PutMetricData`, or from the CloudWatch agent. Resolution is 1 minute standard and 1 second high resolution at extra cost. Retention is 1 second for 3 hours, 1 minute for 15 days, 5 minutes for 63 days, and 1 hour for 15 months.

The Embedded Metric Format emits structured logs from which CloudWatch extracts custom metrics with no extra API call and no cost beyond log storage:

```python
print(json.dumps({
    "_aws": {"Timestamp": 1719000000000, "CloudWatchMetrics": [
        {"Namespace": "MyApp", "Dimensions": [["Service"]],
         "Metrics": [{"Name": "OrderCount", "Unit": "Count"}]}
    ]},
    "Service": "OrderService",
    "OrderCount": 42
}))
```

Alarms transition `OK → ALARM → INSUFFICIENT_DATA` and can notify SNS, scale an ASG, or stop, terminate, or reboot EC2. Composite alarms combine conditions with AND/OR to cut noise; anomaly detection learns a metric's normal band. Logs are organized into groups and streams, with retention from 1 day to indefinite; the default is indefinite, so set retention to control cost. Logs Insights queries across groups, subscription filters stream to Kinesis, Lambda, or OpenSearch, and metric filters turn log patterns into metrics.

| Service | Critical metric | Alarm |
|---|---|---|
| EC2 | `CPUUtilization` | Above 80% sustained 5 minutes |
| RDS | `DatabaseConnections` | Above 80% of `max_connections` |
| ALB | `TargetResponseTime` | P99 above 500 ms |
| Lambda | `Errors` | Above 1% error rate |
| SQS | `ApproximateAgeOfOldestMessage` | Above 60 s, consumer falling behind |
| DynamoDB | `ThrottledRequests` | Above zero |

#### ELB

ALB is Layer 7 for HTTP, HTTPS, and gRPC, routes by path, host, header, query string, or source IP, targets instances, ECS tasks, Lambda, or IP addresses, supports sticky sessions, WebSocket, HTTP/2, and WAF integration. NLB is Layer 4 for TCP, UDP, and TLS, preserves the source IP, adds sub-millisecond latency because it does not terminate connections, provides a static IP per AZ that can be an Elastic IP, and handles millions of connections per second.

Decision rules: HTTP or HTTPS to ALB; source-IP preservation, UDP, static IP, or PrivateLink to NLB; gRPC to ALB with HTTP/2; non-HTTP protocols such as MQTT to NLB. ALB does not preserve the source IP, so read `X-Forwarded-For`. Deregistration delay (connection draining) stops new requests and waits up to 300 seconds for in-flight requests; do not set it to 0 unless requests are trivially short.

#### Async decoupling

Synchronous: the web server calls the image processor and blocks while the user waits 30 seconds. Asynchronous: the web server enqueues a job in SQS, returns 202 immediately, a worker polls, processes, and updates status. Benefits: jobs survive a dead processor, load levels between tiers, each tier scales on its own metric, and SQS retries failures up to the DLQ threshold. Scale workers on `ApproximateNumberOfMessagesVisible`; scale in when the queue drains.

#### Scaling

| Dimension | Vertical | Horizontal |
|---|---|---|
| Mechanism | Larger instance | More instances |
| Downtime | Yes, stop and start | No, rolling |
| Limit | Largest size in the family | Nearly unlimited |
| Cost | Linear per instance | Linear but distributed |
| State | Easier, one instance | Harder, stateless required |
| Suitable for | Database primaries, single-node services | Web tier, stateless workers |

Stateless design is the prerequisite: sessions in ElastiCache or DynamoDB, files in S3 or EFS, global cache in Redis, configuration in environment variables or Parameter Store. Database scaling goes vertical first, then read replicas, then sharding. Sharding is the last resort: choose a key with even distribution and no cross-shard queries, implement it in the application, and accept that migrations become expensive.

#### Fault tolerance

1. **Accept failure.** Disks, instances, AZs, and regions fail; design for recovery rather than prevention.
2. **Idempotency.** `POST /order` creates a new order on every retry; `PUT /order/{idempotency-key}` creates once and no-ops after. Store client-generated UUID keys in DynamoDB and use a conditional write for at-most-once creation.
3. **Retry with exponential backoff and jitter.** `sleep_time = (2 ** attempt) + random.uniform(0, 1)`. Without jitter, clients synchronize and create a thundering herd.
4. **Circuit breaker.** Closed passes requests, open fails fast, half-open probes. Libraries: Resilience4j for Java, pybreaker for Python. AWS has no native breaker; implement it in code or a service mesh such as App Mesh or Istio.
5. **Graceful degradation.** Search down shows "search unavailable" instead of 500; recommendations down shows popular items; payments slow queues the request and shows "processing".
6. **Chaos engineering.** Terminate random instances, use AWS Fault Injection Service to stop instances, throttle APIs, or inject latency, and run game days to measure real RTO and RPO.

AZ failure runbook: ALB health checks detect unhealthy targets in about 30 seconds and stop routing; the ASG launches replacements in the surviving AZs in 2–5 minutes; RDS fails over in 60–120 seconds. Actual RTO for full capacity is 2–5 minutes. Run an AZ failure game day quarterly.

</details>

### Cluster 4 — Operations, Security, and Cost (Chapters 5, 17–20)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Elastic Beanstalk | PaaS over CloudFormation for a code ZIP | Small teams and internal tools | Complex multi-service architectures |
| ECS and Fargate | Task definitions, task roles, service autoscaling | Container workloads | Long-lived credentials in the image |
| KMS envelope encryption | Data key encrypts data; CMK encrypts the data key | Every regulated data store | Making the CMK policy broad |
| Organizations and SCPs | Account per environment, SCP guardrails | Multi-team governance | One account for every environment |
| Cost governance | Right-sizing, purchasing, idle cleanup, storage tier, tags | Every bill | Cost attribution without tags |

<details>
<summary>Reference tour — Beanstalk, containers, KMS, IAM at scale, quotas, cost, reference patterns</summary>

#### Elastic Beanstalk

Beanstalk is PaaS on top of CloudFormation: you supply a ZIP, it manages EC2, the ASG, the ELB, CloudWatch alarms, and deployment. Web server environments use an ALB plus ASG; worker environments poll SQS and run scheduled tasks.

| Deployment policy | Downtime | Speed | Safety |
|---|---|---|---|
| All at once | Brief | Fastest | Lowest; all instances replaced at once |
| Rolling | None | Slow | Medium; a percentage at a time |
| Rolling with additional batch | None | Slowest | High; adds capacity first |
| Immutable | None | Slow | Highest; new ASG, then traffic shift |
| Blue/green | None | Controlled | Highest; swap environment URLs |

Use rolling with additional batch in staging and immutable or blue/green in production; all-at-once belongs in development. `.ebextensions` config files customize the environment, for example writing an nginx `client_max_body_size 20M` file and reloading nginx. Beanstalk limits control over networking, security, and IAM; complex architectures use CloudFormation, CDK, or Terraform directly.

#### Containers

A task definition specifies image, CPU and memory, port mappings, environment variables, logging, volumes, and the task IAM role. A minimal definition sets `"cpu": "512"`, `"memory": "1024"`, a `taskRoleArn`, a container image, `containerPort`, environment, and the `awslogs` driver with a log group and stream prefix.

Fargate is serverless: AWS manages the hosts, you size each task, and you pay more per task with no cluster operations. The EC2 launch type means you manage instance types and scaling, which costs less at sustained utilization and more in operations. ECR is the private registry, integrates natively with ECS and EKS, scans images on push with Clair, and should expire old images with lifecycle policies. ECS service autoscaling targets CPU, memory, or a custom metric such as queue depth; target tracking at 60% CPU adds and removes tasks.

#### KMS and TLS

KMS stores keys centrally and never releases plaintext key material. A customer-managed key is created and audited by you in CloudTrail; an AWS-managed key such as `aws/s3` is free and less controllable. CMKs can rotate annually while old material remains for decryption.

Envelope encryption: the application requests a data key, KMS returns a plaintext key and an encrypted copy wrapped by the CMK, the application encrypts data with the plaintext key, stores the ciphertext plus the encrypted key, and discards the plaintext key. Decryption sends the encrypted key to KMS and gets the plaintext key back. The CMK never touches the data, KMS handles only small key operations, and rotation re-wraps the data key without re-encrypting the data. Keep key policies narrow.

TLS: terminate at the ALB with a free, auto-renewing ACM certificate; enforce SSL on RDS with `rds.force_ssl`; enable in-transit encryption on ElastiCache Redis at cluster creation; require HTTPS on S3 with the `aws:SecureTransport` condition. ACM certificates cannot be exported, so non-AWS services use Let's Encrypt.

#### IAM at organization scale

Cross-account access: create a role in the production account whose trust policy allows the developer account, attach a permissions policy, assume it with `aws sts assume-role --role-arn arn:aws:iam::AccountA:role/DevRole`, receive credentials valid 1–12 hours, and call production APIs. Developers never hold long-term production credentials and every action is in CloudTrail.

An SCP can deny `ec2:RunInstances` outside approved regions with a `StringNotEquals` condition on `ec2:Region`, enforcing data sovereignty across an OU. The book's organization layout: a management account for billing only; a security OU with a security tooling account (GuardDuty, Security Hub, CloudTrail aggregation) and a log archive account; an infrastructure OU with shared services (Route 53, ECR, artifact registries); and a workload OU with dev, staging, and production accounts. Separate accounts contain blast radius: a compromised dev account cannot touch production, and bucket names cannot collide.

#### Quotas and cost

Quotas to request before an event, not during one: EC2 running vCPUs per region (32–64 by default depending on account age), Lambda concurrent executions (1,000), API Gateway requests per second (10,000), and load balancers per region (50). Plan 6–8 weeks ahead for high-traffic events.

Four cost levers: right-sizing with CloudWatch and Compute Optimizer; matching the purchasing model to the workload (Reserved or Savings Plans for steady state, On-Demand for variable, Spot for fault-tolerant batch); removing idle resources such as unattached EBS volumes, idle RDS instances, old snapshots, and cross-AZ transfer, which Trusted Advisor finds; and storage tier optimization with S3 Intelligent-Tiering, RDS storage autoscaling, and Glacier for old backups. Cost Explorer visualizes spend by service, account, region, and tag. Budgets alert on cost, on usage (for example, Spot usage dropping and On-Demand rising), and on RI coverage below 80%.

Tag every resource with `Environment`, `Team`, `Project`, and `CostCenter`, and enforce the tags with Config rules or SCPs. Trusted Advisor checks cost, performance, security, fault tolerance, and service limits; the full check set requires Business or Enterprise support at $100+/month.

#### Reference patterns and interview material

Three-tier web architecture: Route 53 for DNS, latency routing, and health checks; CloudFront for CDN, Lambda@Edge, WAF, and TLS; ALB for path routing and target groups; EC2, ECS, or EKS in private subnets; ElastiCache for sessions; S3 for assets and uploads; SQS plus a worker fleet; and Aurora with a writer and readers in data subnets. CloudWatch covers metrics, logs, and alarms; IAM roles are least privilege per service.

Event-driven microservices: service A publishes to an EventBridge bus, a rule routes to Lambda for fast synchronous work, SQS plus workers for heavy async work, and Step Functions for multi-step workflows. Every failure path ends in a DLQ with monitoring and an alert.

Data lake: sources feed Kinesis Firehose into an S3 raw zone, a Glue crawler discovers schema into the Glue Data Catalog, Athena queries S3 with SQL, QuickSight builds dashboards, and Glue ETL or EMR Spark writes a processed zone in Parquet or ORC.

Decision framework: understand the requirement (throughput, latency, consistency, durability, scale, cost), identify the managed service, design for failure, then measure and iterate. Services to know cold: VPC, IAM, EC2/ECS/Lambda, Aurora/DynamoDB, S3, CloudWatch, SQS/SNS/EventBridge, ALB/CloudFront, and CloudFormation.

The book's thesis: "The cloud is not just a different data center — it is a different way of building systems. Infrastructure as code, managed services instead of self-operated ones, and assuming hardware failure as normal operation are the mental shifts that separate engineers who use the cloud from engineers who architect with it."

| Pattern | Services | Key parameter |
|---|---|---|
| Multi-AZ HA | ASG, ALB, RDS Multi-AZ | At least 2 AZs; ELB health checks |
| Async decoupling | SQS, Lambda or EC2 workers | Visibility timeout = 6× processing time |
| Event fan-out | SNS to multiple SQS queues | Filter policies per subscriber |
| Caching | ElastiCache Redis | Cache-aside, TTL, `allkeys-lru` eviction |
| Big data ingest | Kinesis Firehose to S3 | Buffer 128 MB or 300 s |
| Serverless API | API Gateway and Lambda | Concurrency limit, warm-up, DLQ |
| Container platform | ECS Fargate or EKS | Task roles, no hardcoded credentials |
| Secret management | Secrets Manager and KMS | Rotation enabled, no environment-variable secrets |
| Compliance audit | CloudTrail and AWS Config | Multi-region, all services, S3 with Object Lock |
| Cost governance | Budgets, Cost Explorer, tags | Alert at 80% of budget |

</details>

## The Toolkit

| Decision | Default | Choose differently when | Failure mode |
|---|---|---|---|
| Network layout | One `/16` VPC, three `/24` tiers per AZ | Peered or shared VPCs across accounts | Overlapping CIDRs block VPN and peering |
| Compute | Managed containers or Lambda; EC2 for control | GPU, licensing, or kernel-level needs | Choosing EC2 for everything raises operations cost |
| Relational data | RDS Multi-AZ with read replicas | Global write scaling needs Aurora or sharding | Standby treated as a read replica |
| Key-value data | DynamoDB on-demand for spiky, provisioned for steady | Known steady throughput with cost targets | Hot partition throttling |
| Object storage | S3 Standard with lifecycle rules | Archive after 30–90 days | Versioning without expiry grows the bill |
| Decoupling | SQS between tiers | Fan-out to many subscribers needs SNS or EventBridge | Visibility timeout shorter than the work duplicates messages |
| Availability | Two or three AZs, 2× capacity per AZ | Single-AZ only for dev | Two AZs sized for half peak fail at the worst time |
| Cost | Savings Plans for baseline, Spot for batch | Compliance or licensing needs Dedicated Hosts | Spot on stateful primaries loses data every interruption |

### Choose the Purchasing Mix

> **Question:** A steady-state web tier runs 24/7. A fault-tolerant image pipeline runs in bursts and can lose a worker at any time. Which purchasing mix fits both?

| Option | Choice |
|---|---|
| **A** | All On-Demand for maximum flexibility |
| **B** | Three-year all-upfront Reserved Instances for every instance |
| **C** | Compute Savings Plans for the web baseline, Spot with a mixed-fleet ASG for the pipeline |
| **D** | Dedicated Hosts for both tiers to reduce noisy neighbors |

<details>
<summary>Reveal the answer</summary>

**C.** Savings Plans cover the steady baseline at up to 66% and apply across EC2, Lambda, and Fargate, so the commitment does not lock a specific family. The pipeline is interruption-tolerant, so Spot at up to 90% with a 2-minute warning, SQS buffering, idempotent workers, and an On-Demand base in the ASG is the correct fit. All On-Demand leaves the steady baseline at full price. Three-year all-upfront Reserved overcommits a bursty tier and locks the family. Dedicated Hosts are for licensing and compliance, not for price.

</details>

## Apply It

**Answer skeleton:** boundary → failure domain → managed primitive → decoupling → operations and cost.

### Scenario 1 — The Three-Tier VPC

> **Predict:** A team puts the ALB, EC2, and RDS in one public subnet, opens the database group to `10.0.0.0/16`, and runs a single NAT gateway. Which three failures does this design invite?

<details>
<summary>Reveal the model answer</summary>

First, the database is reachable from the internet path and from every host in the VPC; a single compromised instance reaches the data. Put RDS in a data subnet with no default route and allow only the application security group on 5432. Second, one NAT gateway is one AZ: when that AZ fails, private-subnet egress stops and the surviving AZ cannot reach the internet. Run one NAT gateway per AZ and route each private subnet to the local one. Third, a `/16` CIDR allow on the database bypasses least privilege and breaks when the VPC is peered with an overlapping range; reference the application security group instead.

**What earns the point:** naming the blast radius, the AZ-scoped NAT, and the security-group chain rather than listing services.

</details>

### Scenario 2 — The Image Pipeline on Spot

> **Predict:** Workers take 5 minutes per image, the SQS visibility timeout is 30 seconds, and the ASG is 100% Spot. What happens during a Spot interruption?

<details>
<summary>Reveal the model answer</summary>

The 30-second visibility timeout expires long before the 5-minute job finishes, so a second worker picks up the same message and the image is processed twice. Set the timeout to 6× the expected processing time, about 30 minutes, and make the write idempotent with an image ID key so a duplicate is a no-op. A 100% Spot fleet loses capacity on every interruption; keep an On-Demand base in a mixed-fleet ASG, handle the 2-minute warning by stopping the pickup of new work and finishing the current job, and route poison messages to a DLQ after a bounded number of receives.

**What earns the point:** the visibility-timeout arithmetic plus idempotency, not just "use Spot with a queue."

</details>

### Scenario 3 — The AZ Failure

> **Predict:** A service runs 8 instances across 2 AZs, 4 in each, and RDS Multi-AZ. One AZ loses power. Walk through what the user sees.

<details>
<summary>Reveal the model answer</summary>

The ALB health check marks the 4 targets in the failed AZ unhealthy within about 30 seconds and stops routing to them. The 4 survivors now carry 2× their normal load, so latency rises unless the ASG was provisioned for 2× peak or has a minimum of 2 per AZ. RDS fails over to the standby in 60–120 seconds; connections reset and the application must retry, otherwise users see 500s for the failover window. The ASG launches replacements in the surviving AZs in 2–5 minutes. Full capacity returns in 2–5 minutes, which is the RTO the game day should verify.

**What earns the point:** the timings and the 2× capacity rule, plus the client retry requirement.

</details>

## The 45-Minute Defense

### Checkpoint 1 — Multi-AZ Versus Read Replica

<details>
<summary>Why can the RDS Multi-AZ standby not serve reads?</summary>

Multi-AZ replicates synchronously at the block level to a standby that exists for durability and failover. The standby is not readable and is not exposed as an endpoint; the DNS name moves to it only during failover. Read replicas use asynchronous replication, are readable, and are eventually consistent, which is why they scale reads but do not replace Multi-AZ for availability.

</details>

### Checkpoint 2 — The Boundary

<details>
<summary>Why does the book prefer security-group references over CIDR ranges?</summary>

A reference to the application security group expresses "only this application may connect," survives IP changes from autoscaling and redeployment, and keeps the database unreachable from anything else. A CIDR range grants every host in the range, which is a larger blast radius and breaks when the network is renumbered or peered.

</details>

### Interview Simulator

#### Question 1 — Walk me through a VPC design for a three-tier service.

<details>
<summary>Model answer</summary>

One `/16` VPC, for example `10.0.0.0/16`, split into three `/24` tiers per AZ: public for the ALB and NAT gateways, private for application instances or tasks, and data for RDS and ElastiCache. AWS reserves 5 IPs per subnet, so each `/24` yields 254 usable addresses. The public route table sends `0.0.0.0/0` to the internet gateway; private subnets send it to a NAT gateway in the same AZ; data subnets have no default route. Security groups chain: ALB allows 443 from the internet, the app allows 8080 only from the ALB group, the database allows 5432 only from the app group. Two or three AZs, one NAT per AZ, and VPC flow logs to the log archive account.

**What earns the point:** the three tiers, per-AZ NAT, and the security-group chain with a reason for each.

</details>

#### Question 2 — How do you run a batch pipeline at a 90% discount without losing work?

<details>
<summary>Model answer</summary>

Use Spot for the worker tier, never for the database or a leader. Buffer work in SQS so an interruption only delays a message, set the visibility timeout to 6× the processing time, and make the handler idempotent with a client-generated key stored through a DynamoDB conditional write. Run a mixed-fleet ASG with an On-Demand base so capacity survives a Spot shortage, handle the 2-minute interruption notice by finishing the current item and stopping new pickups, and send poison messages to a DLQ with an alarm. Scale workers on queue depth, not CPU.

**What earns the point:** idempotency and the interruption path, not only "Spot is cheap."

</details>

#### Question 3 — An AZ fails during peak. What does the user see, and what must be true?

<details>
<summary>Model answer</summary>

The ALB detects unhealthy targets in about 30 seconds and stops routing to the failed AZ. The surviving AZ must carry 100% of traffic, so each AZ needs 2× peak capacity or an ASG minimum of 2. RDS fails over in 60–120 seconds and connections reset, so the client retries with backoff and jitter. The ASG replaces lost instances in 2–5 minutes, which is the RTO. The user sees elevated latency during the shift and brief errors during the database failover, not an outage, if all of that is true.

**What earns the point:** separating detection, failover, and replacement timing, and naming the 2× rule.

</details>

### Spot the Mistake

> **Scenario:** A candidate proposes one account for all environments, a single NAT gateway, the default RDS parameter group, a 30-second SQS visibility timeout for 5-minute jobs, and Spot for the production database.

<details>
<summary>Reveal the errors</summary>

1. One account removes the blast-radius boundary; a compromised dev principal can reach production. Use account per environment with SCPs.
2. One NAT gateway is AZ-scoped; its AZ failure removes egress for every private subnet. Run one per AZ.
3. The default parameter group leaves `max_connections`, slow query logging, and buffer sizes untuned, which surfaces as connection exhaustion under load.
4. A 30-second visibility timeout duplicates every 5-minute job. Use 6× the processing time and idempotent handlers.
5. Spot gives a 2-minute warning and is unsuitable for a stateful database. Use On-Demand or Reserved with Multi-AZ.

</details>

### Teach-Back

> **Explain the shared responsibility boundary using RDS and EC2, without notes.**

<details>
<summary>Model answer</summary>

AWS secures the cloud: physical facilities, network hardware, the hypervisor, and patching of the managed engine. For RDS, AWS patches the database engine, but you still choose the subnet, the security group, encryption at creation, and whether the instance is publicly reachable. For EC2, you own the guest operating system, its patches, the installed agents, and the application. In both cases you own IAM, data classification, encryption keys, and audit logging. The boundary is not about who is at fault; it is about which control you must configure and prove.

</details>

## Failure Modes

| Misapplication | What the user sees | Fix |
|---|---|---|
| Single NAT gateway | Egress stops for every private subnet when one AZ fails | One NAT gateway per AZ, with per-AZ routes |
| Database open to a CIDR | A single compromised host reaches the data tier | Security-group references and a data subnet with no default route |
| Default parameter group | Connection exhaustion and slow queries under peak | Tune `max_connections`, `slow_query_log`, and buffers |
| Visibility timeout below the work time | Duplicate processing and double writes | 6× processing time plus an idempotency key |
| Spot on stateful primaries | Data loss every interruption | On-Demand or Reserved with Multi-AZ |
| Console changes outside CloudFormation | Drift, unreviewed exposure, failed rebuilds | Change sets, drift detection, and drift treated as an incident |
| IMDSv1 left enabled | SSRF yields temporary credentials | Enforce IMDSv2 through metadata options or an SCP |
| Quotas not raised | Launch failures during a traffic event | Request increases 6–8 weeks ahead |
| Versioning without lifecycle | Storage cost grows with every object version | Expire non-current versions |

## Flashcards

<details>
<summary>1. What are the three infrastructure layers, and which is the unit of redundancy?</summary>

Region, Availability Zone, and edge location. The AZ is the unit of redundancy for multi-AZ designs; regions are independent, and edge locations serve CloudFront and Route 53.

</details>

<details>
<summary>2. Where is the shared responsibility line for RDS?</summary>

AWS patches the database engine and owns the physical infrastructure. You own the subnet and security group, encryption at creation, IAM access, credentials, and audit logging.

</details>

<details>
<summary>3. In what order does IAM evaluate a request?</summary>

Implicit deny, then all applicable policies; an explicit allow overrides the implicit deny; an explicit deny overrides every allow; an SCP can block an action that IAM allows.

</details>

<details>
<summary>4. Why three subnet tiers?</summary>

Public for ALBs and NAT gateways, private for compute with egress through NAT, and data for databases with no internet route. The tiers keep the data plane unreachable from the internet path.

</details>

<details>
<summary>5. What consistency does S3 provide, and what is the per-prefix limit?</summary>

Strong read-after-write consistency for all operations since December 2020. AWS partitions at 3,500 PUT/s and 5,500 GET/s per prefix.

</details>

<details>
<summary>6. Multi-AZ or read replica for availability?</summary>

Multi-AZ: synchronous block-level replication to a non-readable standby with 60–120 second failover. Read replicas are asynchronous, readable, and eventually consistent; they scale reads, not availability.

</details>

<details>
<summary>7. What visibility timeout should an SQS consumer use?</summary>

Six times the expected processing time. Shorter timeouts duplicate work while the first consumer is still processing; longer timeouts delay redelivery after a crash.

</details>

<details>
<summary>8. When is Spot appropriate?</summary>

Fault-tolerant, stateless work buffered by a queue, with idempotent handlers, a mixed-fleet ASG, and handling for the 2-minute interruption warning. Never for databases, leaders, stateful services, or latency-sensitive user paths.

</details>

<details>
<summary>9. What are the four cost levers?</summary>

Right-sizing, purchasing model, removing idle resources, and storage tier optimization, governed by consistent tags and budgets.

</details>

<details>
<summary>10. Why build a golden AMI every month?</summary>

It bakes in security patches, the CloudWatch and SSM agents, certificates, and compliance hardening, so every instance starts consistent and time-to-healthy stays short.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ AWS IN ACTION — THE ONE-SCREEN MODEL                                 │
├──────────────────────────────────────────────────────────────────────┤
│ 3 LAYERS    Region · AZ · Edge location                              │
│ 3 MOVES     Boundary → managed primitive → failure and cost          │
│ 1 TEST      What happens when one AZ disappears?                     │
├──────────────────────────────────────────────────────────────────────┤
│ BOUNDARY                                                             │
│ Account per environment; SCP guardrails; CloudTrail to log archive   │
│ VPC /16; three /24 tiers per AZ; 5 IPs reserved per subnet           │
│ SG chain: ALB → app → data; never open the DB to a CIDR              │
│ IMDSv2 enforced; no long-term credentials in code                    │
├──────────────────────────────────────────────────────────────────────┤
│ COMPUTE AND DATA                                                     │
│ EC2: family by profile; Graviton 20% cheaper per vCPU-hour           │
│ Purchasing: Savings Plans 66% · Reserved 30–60% · Spot 90%           │
│ S3: 11 nines; strong since 2020; 3,500 PUT / 5,500 GET per prefix     │
│ EBS: gp3 default; io2 256K IOPS; instance store is ephemeral         │
│ RDS: Multi-AZ 60–120 s failover; 5 read replicas; lag decides reads  │
│ DynamoDB: 116 RCU / 12 WCU for 1M users; shard hot keys              │
├──────────────────────────────────────────────────────────────────────┤
│ FAILURE                                                              │
│ Two AZs active-active; 2× peak per AZ or min ASG 2                   │
│ SQS: visibility 6× work; long poll 20 s; FIFO 5-min dedupe           │
│ Retry with jitter; idempotency key; circuit breaker; degrade         │
│ AZ RTO 2–5 min (ALB 30 s · RDS 60–120 s · ASG 2–5 min)               │
├──────────────────────────────────────────────────────────────────────┤
│ COST                                                                 │
│ 4 levers: right-size · purchase · remove idle · tier storage         │
│ Tags: Environment · Team · Project · CostCenter; alert at 80%        │
│ Quotas: vCPU, Lambda 1,000, API GW 10,000 rps; ask 6–8 weeks early   │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing for an AWS design round or a landing-zone review | You need current prices, quotas, or instance types; verify against AWS documentation |
| You need the failure-domain and cost arithmetic behind a service list | You want a certification study guide; this is a design book |
| You want the operational detail behind S3, RDS, SQS, IAM, and VPC decisions | You need deep internals of one service; use the technology deep dives |

## Related

| Document | Connection |
|---|---|
| [AWS service map](../../CloudArchitecture/aws/README.md) | The per-service deep dives this book connects |
| [VPC networking](../../CloudArchitecture/aws/vpc-networking.md) | Subnets, routes, security groups, and NAT in more detail |
| [IAM](../../CloudArchitecture/aws/iam.md) | Policy evaluation, roles, and least privilege |
| [RDS and Aurora](../../CloudArchitecture/aws/rds-aurora.md) | Multi-AZ, replicas, and failover behavior |
| [S3](../../CloudArchitecture/aws/s3.md) | Storage classes, lifecycle, and replication |
| [CloudWatch](../../CloudArchitecture/aws/cloudwatch.md) | Metrics, alarms, logs, and the operational metrics from Chapter 13 |
| [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) | The security and recovery principles behind the AWS controls |
| [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | Turning CloudWatch metrics and logs into SLOs and incident practice |

## Confidence Check

- [ ] 1 — I recognize the services and the three infrastructure layers
- [ ] 2 — I can explain the shared responsibility boundary and the VPC tiers
- [ ] 3 — I can draw the build order from boundary to operations
- [ ] 4 — I can choose a compute, data, and purchasing option with a reason
- [ ] 5 — I can defend the AZ-failure arithmetic and the cost levers under follow-ups

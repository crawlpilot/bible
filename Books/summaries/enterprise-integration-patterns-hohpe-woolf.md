# Enterprise Integration Patterns: Designing, Building, and Deploying Messaging Solutions

> **One-line tension.** Sixty-five patterns, one question that decides the architecture: does the caller need an answer inside the request?

**Book card:** Gregor Hohpe & Bobby Woolf · Addison-Wesley, 2003 · Messaging architecture · **Tier B** · **60 sec / 10 min / 45 min**
**Best for:** Integration design, event-driven architecture rounds, decoupling legacy systems, and any interview that asks how two services should talk.
**Skip if:** You need a product implementation guide; the patterns are protocol-level and the product names have moved on.
**Prerequisites:** [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) · [The Software Architect Elevator](software-architect-elevator-hohpe.md) · [Kafka deep dive](../../technologies/kafka/README.md)

> [!NOTE]
> The book was written against JMS and SOAP. The pattern names survived because every cloud messaging service implements them; the products, limits, and prices did not. Verify a limit before quoting it in a design review.

### Your Progress

- [ ] 60-second version
- [ ] The four primitives
- [ ] The routing decisions
- [ ] The reliability layer
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the integration-style decision and the four primitives |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Route a scenario to a style, a topology, and a reliability pattern |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend choreography, orchestration, and delivery guarantees under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

A function call becomes a network boundary: the callee may be down, the call may happen twice, the schema may drift, and the caller may wait forever. Synchronous calls turn that into coupled availability.

### The Central Claim

Integration style is the architectural decision; patterns are the vocabulary. Choose sync or async first, then topology, then delivery guarantee. Topology decides who owns routing, how consumers scale, and whether a new consumer needs a producer change.

### The Mechanism in Three Moves

1. **Choose the style.** Synchronous REST or gRPC when the user is waiting; a queue when work can wait; a log when replay matters; pub/sub for fire-and-forget fan-out.
2. **Choose the contract and topology.** Point-to-point for commands, publish-subscribe for events; command, event, or document; a schema registry for evolution.
3. **Make delivery safe.** At-least-once plus an idempotent receiver, a monitored dead-letter channel, and an outbox or saga where two writes must agree.

### The Strongest Counterargument

The catalog is from 2003, written for brokers and SOAP. Some patterns are now platform features, and the product mapping ages badly. The decision order and failure catalogue survive, which is why cloud documentation still uses the names.

### One Sentence

Decide sync or async first, choose the channel topology second, and make every consumer safe to call twice.

> [!IMPORTANT]
> No pattern fixes a wrong integration style. The style is the decision that is expensive to reverse.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Patterns | 65 | The catalog. The decision framework matters more than memorising all of it. |
| Load-bearing primitives | 4 | Message, channel, pipes and filters, message bus. Every pattern builds on these. |
| Channel topologies | 2 | Point-to-point or publish-subscribe. This choice propagates through the whole design. |
| Delivery guarantees | 3 | At-most-once, at-least-once, exactly-once. The middle one is the default and forces idempotency. |
| Payload ceiling | 256 KB | The SQS and SNS limit that forces the Claim Check pattern; Kafka's default is 1 MB. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Integration need] -->|chooses style| B[Sync call or async message]
    B -->|chooses topology| C[Point-to-point or pub-sub]
    C -->|chooses contract| D[Command, event, or document]
    D -->|adds reliability| E[Idempotent receiver and DLQ]
    E -->|adds visibility| F[Wire tap and message store]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B write
    class C storage
    class D read
    class E risk
    class F read
```

The left-to-right order is the decision order, and each decision constrains the next. Blue is the requirement, green the style, orange the topology, purple the contract, red the reliability gate. Getting the style wrong cannot be repaired by a better router.

## The 10-Minute Tour

| Cluster | Patterns | Question it answers |
|---|---|---|
| Primitives | Message types, channels, pipes and filters, bus | What is actually moving, and through what? |
| Routing | Router, filter, recipient list, splitter, aggregator, resequencer, process manager | Which service handles this message, and in what order? |
| Transformation | Translator, envelope, enricher, content filter, claim check, normalizer, canonical model | How does the message survive contact with another domain? |
| Reliability | Competing consumers, durable subscriber, idempotent receiver, DLQ, transactional client | What happens on a duplicate, a failure, or a restart? |
| Operations | Wire tap, message store, message history, control bus | How do you see and steer the system? |

### Cluster 1 — The Four Primitives

| Primitive | What it is | The decision it forces |
|---|---|---|
| Message | A discrete data packet | Command, event, or document, because each implies a different consumer contract |
| Channel | The pipe the message travels through | Point-to-point or publish-subscribe |
| Pipes and filters | Independently deployable processing stages | Where each failure is handled and retried |
| Message bus | A shared backbone decoupling all senders from all receivers | Whether routing lives in the bus or in each service |

| Message type | Semantics | Consumer contract | Cloud form |
|---|---|---|---|
| Command Message | "Do this thing" | Exactly one consumer must execute it | SQS FIFO, gRPC unary |
| Event Message | "This thing happened" | Zero or more consumers react independently | Kafka topic, SNS, EventBridge |
| Document Message | "Here is the data" | The consumer decides what to do | S3 event notification, Claim Check pointer |

| Channel type | Semantics | Cloud form | Use when |
|---|---|---|---|
| Point-to-point | One sender, one receiver; competing consumers allowed | SQS, Azure Storage Queue, RabbitMQ queue | Command processing, task distribution |
| Publish-subscribe | One sender, N receivers | SNS, Kafka topic, Pub/Sub topic, Service Bus topic | Event notification, fan-out, audit |

The nuance that breaks designs: SQS is point-to-point, SNS is pub-sub, and Kafka is pub-sub with consumer groups acting point-to-point inside the group. Publishing a command to a topic lets several consumers execute it independently, which is the most common EIP anti-pattern in the book.

CloudEvents is the modern event envelope: `specversion`, `type`, `source`, `id`, `time`, `datacontenttype`, `data`. EventBridge, Event Grid, and Eventarc accept it natively.

### Cluster 2 — Routing and Workflow

| Pattern | Mechanism | Cloud form | Misuse |
|---|---|---|---|
| Content-Based Router | Inspect content, send to one of N channels | EventBridge rules (300 per bus, 5 targets per rule), Kafka Streams `branch()` | Routing on a field that changes often, making the router a domain coupling point |
| Message Filter | Pass matching messages, discard the rest | SNS filter policy (5 attributes), consumer-side filtering | Confusing it with a router; a filter does not choose a different channel |
| Recipient List | Copy to a runtime list of recipients | SNS fan-out to SQS, EventBridge multiple targets | A static list that no one owns |
| Splitter | One multi-item message into N messages | Lambda republishing SQS records, `flatMapValues()` | Splitting when the consumer needs the batch atomically |
| Aggregator | N related messages into one | Kafka Streams windowed aggregation, Step Functions map and wait | No completion condition: time, count, or predicate |
| Resequencer | Restore order before processing | Kafka partition key, SQS FIFO message group | Resequencing before making consumers order-tolerant |
| Process Manager | Coordinate a multi-step, multi-service workflow | Step Functions, Temporal, Conductor | Using it for a two-step flow that one consumer handles |

The most examined trade-off at principal level is choreography against orchestration.

| Dimension | Choreography | Orchestration |
|---|---|---|
| Coupling | Services know only events | Services know the orchestrator |
| Visibility | No single view of workflow state | Full state in one place; dashboards are trivial |
| Failure handling | Each service compensates by publishing events | Orchestrator drives compensation |
| Testing | Hard; must simulate the event chain | Easier; mock services, test the orchestrator |
| Team autonomy | High; teams need only the event schema | Lower; teams implement callbacks |
| Scalability | Excellent; no central bottleneck | Orchestrator can bottleneck at extreme scale |
| Debugging | Reconstruct state from the log | Query orchestrator state |
| Use when | Simple, stable, high-volume reactions | Complex, long-running, audited workflows |

The recommendation: orchestration for payments, order fulfilment, and document processing; choreography for notification triggers, cache invalidation, and audit logging. Uber built Cadence, now Temporal, because choreography across 500+ microservices became undebuggable. Step Functions is the managed equivalent, with Standard workflows running up to 1 year and Express workflows up to 5 minutes.

> **Predict:** A five-step payment flow fails at step four. In choreography, where is the state of the workflow?

<details>
<summary>Reveal</summary>

Nowhere and everywhere. Each service holds its own local state, and the workflow state exists only as a reconstruction from the event log across five or more topics. That is exactly the debuggability problem that pushed Uber to a durable orchestrator.

</details>

### Cluster 3 — Contract and Transformation

| Pattern | Mechanism | Cloud form | Failure it prevents |
|---|---|---|---|
| Message Translator | Convert one format to another | Kafka Connect SMT, EventBridge Input Transformer | Domain models leaking across bounded contexts |
| Envelope Wrapper | Add transport metadata around the payload | CloudEvents, API Gateway mapping | Routing infrastructure parsing business payloads |
| Content Enricher | Fetch and add external data | Lambda enricher, Kafka Streams stream-table join | A consumer calling a synchronous API in the hot path |
| Content Filter | Remove sensitive or unnecessary fields | Lambda projection, `mapValues()` | PII reaching an analytics lake |
| Claim Check | Replace a large payload with a pointer | S3 pointer `{bucket, key, checksum}` | Broker rejection above the size limit |
| Normalizer | Route formats through translators to one shape | Schema Registry with Avro, Glue Schema Registry | Every consumer parsing every historical format |
| Canonical Data Model | One shared model for the integration layer | Central schema plus translators | N×M translators becoming N+M |

The canonical-model arithmetic is the argument: N systems and M schemas produce N×M translators; a shared model produces N translators into it and M translators out of it. Schema evolution has four strategies, each with a cost.

| Strategy | Mechanism | Trade-off |
|---|---|---|
| Version in topic name | `orders-v1`, `orders-v2` | Simple; needs consumer migration and dual-write during cutover |
| Version in header | `schema-version: 2` | No topic migration; consumers handle several versions in code |
| Registry compatibility | BACKWARD, FORWARD, FULL | Automated enforcement; an incompatible change breaks the build |
| Additive only | Add optional fields; never remove or rename | Simplest operationally; the schema accumulates legacy fields |

Compatibility direction matters: BACKWARD lets a new schema read old data, so update consumers first; FORWARD lets an old schema read new data, so update producers first; FULL is safe in both directions and is the requirement for long-lived coexistence. Claim Check thresholds: SQS and SNS cap at 256 KB, Kafka's default `message.max.bytes` is 1 MB, and the message should carry a SHA-256 checksum so the consumer does not have to trust the object store alone.

### Cluster 4 — Reliability and Operations

Delivery semantics decide what "safe" means.

| Guarantee | What it means | Risk | Cloud default |
|---|---|---|---|
| At-most-once | May lose, never duplicates | Data loss | SNS without an SQS buffer |
| At-least-once | May duplicate, never loses | Double processing | SQS, Kafka default |
| Exactly-once | No loss, no duplicates | Highest complexity | Kafka EOS, SQS FIFO with deduplication ID |

At-least-once is the default, so the idempotent receiver is the most important correctness pattern in the book.

| Mechanism | How it works | Cloud implementation | Trade-off |
|---|---|---|---|
| Idempotency key plus database | Store processed IDs; check before work | DynamoDB conditional write `attribute_not_exists(messageId)` | One read and write per message |
| Redis SETNX | Set if absent with a TTL | `SET messageId "1" NX EX 86400` | Sub-millisecond; loses durability on restart |
| Database upsert | Insert, ignore conflict | PostgreSQL `ON CONFLICT DO NOTHING` | Native and safe; slightly slower |
| Outbox deduplication | Key outbox rows by idempotency ID | DynamoDB partition key = idempotency key | Combines with the outbox for end-to-end exactly-once |

Stripe is the reference implementation: every API call accepts an `Idempotency-Key`, the key and response are cached, duplicates return the cached response, and the key expires after 24 hours. Its critical payment path uses Kafka exactly-once semantics.

The rest of the reliability layer:

| Pattern | Mechanism | Operational requirement |
|---|---|---|
| Competing Consumers | N consumers on one queue; each message goes to one | Scale to the partition count, not past it |
| Durable Subscriber | Consumer can go offline and resume | Kafka committed offsets; SQS retention of 1 minute to 14 days |
| Dead Letter Channel | Park messages after N failed receives | Alarm on depth; carry topic, exception, timestamp; define re-drive |
| Transactional Client | Publish and database write agree | Kafka transactions, or the outbox table |
| Wire Tap | Copy traffic without touching the main flow | MirrorMaker, CloudWatch subscription filters |
| Message Store | Persist for audit and replay | Kafka retention, EventStoreDB, S3 plus Athena |
| Message History | Track the path a message took | W3C `traceparent`, correlation IDs, X-Ray or Jaeger |
| Control Bus | Change routing or pause consumers without redeploy | ConfigMap plus reload, feature flags, Kafka Admin API |

The DLQ detail interviewers probe: the queue is not a fix, it is an inbox. A DLQ with no alarm, no context, and no re-drive process is a silent data-loss channel. SQS moves a message after `maxReceiveCount` failed receives, commonly 3; Kafka needs an application-level publisher to a `.DLQ` topic; EventBridge Archive keeps failed events for replay.

### Cluster 5 — Patterns After the Book

| Pattern | Problem solved | Implementation | Trade-off |
|---|---|---|---|
| Transactional Outbox | Database write and publish must agree | Outbox table plus CDC or a polling publisher | CDC is fast and DB-coupled; polling is simple and slower |
| Inbox | Exactly-once consumption | Inbox table keyed by message ID | Storage and polling cost |
| Event Sourcing | Audit, temporal query, replay | EventStoreDB, Kafka plus snapshots | Storage growth and snapshot management |
| CQRS | Read and write scale differently | Separate write model and event-updated read model | Eventual consistency and code complexity |
| CDC | Turn database writes into events without app changes | Debezium to Kafka, DMS to Kinesis | Depends on binlog format and table keys |
| Sidecar | Cross-cutting messaging concerns without app code | Envoy in Istio or Linkerd | Operational complexity and about 1 ms per hop |

The dual-write bug is the reason the outbox exists: `db.save(order)` then `kafka.publish(...)` is not atomic, and the publish can fail silently after the database commits. The fix writes the order and an outbox row in one transaction; a separate publisher reads unsent rows and marks them sent only after the broker acknowledges. Polling costs 100 ms to 1 s of latency and little complexity; CDC costs under 100 ms and a Debezium cluster tied to the database engine. Use polling by default, CDC when the latency budget is under 100 ms or the application cannot be changed.

CDC fails on tables without a primary key, on DDL changes that break the connector, and under write bursts that outrun binlog shipping.

<details>
<summary>Reference index — 40 patterns named in the summary</summary>

#### Message construction

**Command Message.** "Do this thing," with an outcome the sender cares about. One and only one consumer should execute it, so use a point-to-point channel. SQS FIFO gives ordering and a deduplication ID; gRPC gives a unary call with an asynchronous reply queue. Publishing a command to a topic is the anti-pattern.

**Event Message.** "This thing happened." The sender does not care who reacts. Events are immutable facts: never update or delete one, emit a corrective event. LinkedIn's activity feed, the origin of Kafka, was exactly this insight.

**Document Message.** A self-contained payload, common in ETL and data pipelines. S3 objects with event notifications are the canonical form. Keep bodies small; above 64 KB, and certainly above the 256 KB SQS and SNS limits, use Claim Check.

**Request-Reply.** A synchronous-looking exchange over an asynchronous channel. The requester sets a reply-to address; the responder sends the result there. Correlation Identifier is the UUID that lets the requester match reply to request. This is how API Gateway plus SQS handles long-running invocations.

**Correlation Identifier.** A UUID attached to a request and echoed in the reply, or propagated through every event and trace so a multi-step workflow can be reconstructed.

**Message Expiration.** A TTL after which the message is discarded or dead-lettered. SQS `MessageRetentionPeriod` runs from 1 minute to 14 days; Kafka uses `log.retention.ms`. Use it when a stale message is worse than no message, such as price quotes or location updates.

#### Channels

**Point-to-Point Channel.** One sender, one receiver, with competing consumers allowed. SQS, Azure Storage Queue, RabbitMQ. Use it for commands and task distribution.

**Publish-Subscribe Channel.** One sender, N independent receivers. SNS, Kafka topics, Pub/Sub, Service Bus topics. Use it for events, fan-out, and audit.

**Message Bus.** A shared backbone: every service publishes, every service subscribes to what it needs, and no service calls another directly. EventBridge offers 90+ native integrations; Kafka is the replayable log version; NATS JetStream trades ecosystem for lower operational overhead.

**Pipes and Filters.** Independently deployable stages connected by channels. Kafka Streams makes topics the pipes and processors the filters; Step Functions makes transitions the pipes; Beam calls them PTransforms and PCollections; EventBridge Pipes chains source, filter, enrichment, and target natively. Name the filters explicitly and say where each failure is handled.

**Dead Letter Channel.** Holds messages that failed N receives so a poison pill cannot block the main channel. SQS moves after `maxReceiveCount` (commonly 3); Kafka needs an application-level `.DLQ` topic; EventBridge Archive replays failed rule invocations. Operate it with an alarm on depth, such as `ApproximateNumberOfMessagesNotVisible`, and carry the original topic, exception, and timestamp in the message.

**Durable Subscriber.** A consumer that goes offline and still receives what was sent. Kafka committed offsets in `__consumer_offsets`, SQS retention up to 14 days, SNS plus an SQS buffer because SNS alone is fire-and-forget.

#### Routing

**Content-Based Router.** Inspects the message and sends it to one of N channels. EventBridge rules, Kafka Streams `branch()`, SNS filter policies. Do not route on a field that changes often, or the router becomes a coupling point to the domain model.

**Message Filter.** Passes messages that match a predicate and discards the rest. One channel in, one channel out, unlike a router.

**Recipient List.** Copies the message to a runtime list of recipients. SNS to N SQS queues, or EventBridge with multiple targets. The list can live in a registry such as DynamoDB, which is how multi-tenant notification systems fan out. Meta routes one activity event to push, badge, email, and feed consumers this way, at a scale that needs partitioned Kafka rather than SNS.

**Splitter.** One message with N items becomes N messages. A Lambda reads a batch from SQS and republishes each item; `flatMapValues()` does it in Kafka Streams. Use it when upstream sends bulk payloads and downstream works per item.

**Aggregator.** Collects related messages into one, and needs a completion condition: time-based tumbling window, exact count, or a predicate or "done" message. Kafka Streams windowed aggregation, Step Functions map-and-wait, or a DynamoDB row updated per part.

**Resequencer.** Restores order before processing. Kafka gives order within a partition through the offset; SQS FIFO gives it within a message group. Retries, parallel producers, and rebalancing break ordering, so make consumers order-tolerant first and resequence only when order is proven necessary.

**Process Manager (Saga).** Coordinates steps across services and time. Step Functions gives explicit states, transitions, retries, and wait states; Temporal gives durable workflow code that survives process crashes; Conductor gives a JSON workflow DSL. The saga replaces two-phase commit with local transactions plus compensating actions, so the complexity moves from lock management to compensation design.

#### Transformation

**Message Translator.** Converts between formats at a bounded-context boundary. Kafka Connect single-message transforms handle field renames, casts, and timestamp formats with no custom code; EventBridge Input Transformer does JSON-path extraction and templating; a Lambda handles the rest.

**Envelope Wrapper and Unwrapper.** Wraps the payload in transport metadata and removes it at the destination. CloudEvents is the standard envelope; API Gateway request mapping is the HTTP version. Use it when routing needs source, type, or schema version that the payload does not carry.

**Content Enricher.** Adds data from another source. A Lambda enriches from DynamoDB, RDS, or an API; a Kafka Streams stream-table join enriches every event from a compacted KTable. Keep enrichment data in a low-latency store; never call a synchronous API from a consumer in the hot path.

**Content Filter.** Removes sensitive or unnecessary fields. At Stripe, payment events pass through a filter that strips CVV, full card numbers, and raw bank account numbers and replaces them with tokenised references before analytics sees them.

**Claim Check.** Replaces a large payload with a pointer and stores the payload externally. The producer writes to S3 and publishes `{bucket, key, checksum}`; the consumer fetches it. The checksum lets the consumer verify integrity without trusting the store alone.

**Normalizer.** Routes each input format through the right translator so every consumer sees one canonical shape. Schema Registry with Avro, Glue Schema Registry with Avro, JSON Schema, or Protobuf.

**Canonical Data Model.** One shared model for the integration layer, which turns N×M translators into N+M. Enforce it with a registry; the alternative is a translator per pair, which nobody maintains.

#### Endpoints

**Competing Consumers.** Multiple instances read one queue and each message goes to exactly one, giving natural load balancing. SQS plus Lambda scales on queue depth, up to 1,000 concurrent functions per queue; SQS plus ECS scales on `ApproximateNumberOfMessagesVisible`; a Kafka consumer group assigns each partition to one consumer. You cannot have more active consumers than partitions, so size partitions from peak throughput.

**Idempotent Receiver.** A consumer that can process the same message twice without a wrong result. The four implementations are the idempotency key with a conditional write, Redis SETNX with a TTL, a database upsert, and an outbox keyed by idempotency ID.

**Transactional Client.** Makes publish and database write atomic. Kafka transactions wrap topic writes and offset commits; the transactional outbox moves the atomicity into one database transaction and publishes afterwards.

#### System management

**Wire Tap.** A non-intrusive copy of the message stream for monitoring or audit. MirrorMaker replicates to a monitoring cluster; CloudWatch subscription filters stream matching logs; Datadog forwards and parses. Google exposes a dead-letter topic per subscription; Meta's Scribe taps every service's message flow.

**Message Store.** A queryable persistence layer for audit, replay, and debugging. Kafka itself can be the store; EventStoreDB adds projections; S3 plus Athena archives topics for SQL audit. In an event-sourced system the store is the primary data store, and read models are derived from it.

**Message History.** Tracks which systems a message passed through. W3C TraceContext (`traceparent`), `X-Correlation-ID` and `X-Request-ID` on every call and message header, and Jaeger, X-Ray, or CloudWatch Insights to reconstruct the path.

**Control Bus.** A separate channel for operating the messaging system: pause consumers, change routing, update configuration. ConfigMap plus a reloader, feature flags such as AppConfig or LaunchDarkly, or the Kafka Admin API.

#### Modern additions

**Transactional Outbox.** One transaction writes the business row and an outbox row; a publisher sends unsent rows and marks them after the broker acknowledges. Never dual-write.

**Inbox Pattern.** A table keyed by message ID makes consumption idempotent and, paired with the outbox, gives end-to-end exactly-once.

**Event Sourcing.** Persist the sequence of events as the source of truth and derive state from it. Gives audit and temporal query; costs storage growth and snapshot management. The repository's [domain events](../../LLD/design-patterns/modern/31-domain-events.md) page covers the modelling detail.

**CQRS.** Separate the write model from the read model and update the read side from events. Gives independent scaling; costs eventual consistency and code complexity.

**Saga, choreography and orchestration.** Local transactions plus compensations replace two-phase commit. Choreography publishes compensating events; orchestration drives them from a process manager.

**Change Data Capture.** Treats the database log (MySQL binlog, Postgres WAL, MongoDB oplog) as an event stream. Debezium ships it to Kafka. It beats the outbox when the application cannot change or latency must be under 100 ms; it fails on keyless tables, DDL churn, and write bursts.

**Sidecar and Service Mesh.** Move retries, circuit breaking, and mTLS out of application code and into a proxy such as Envoy. Costs operational complexity and about 1 ms per hop.

</details>

<details>
<summary>Reference tables — cloud mapping, style comparison, interview mapping</summary>

**Cloud-native mapping**

| EIP concept | AWS | Azure | GCP | OSS |
|---|---|---|---|---|
| Point-to-Point Channel | SQS | Service Bus Queue | Pub/Sub single subscriber | RabbitMQ queue |
| Pub-Sub Channel | SNS | Service Bus Topic | Pub/Sub Topic | Kafka topic |
| Message Bus | EventBridge | Event Grid | Eventarc | Kafka plus Schema Registry |
| Dead Letter Channel | SQS DLQ | Service Bus DLQ | Pub/Sub dead-letter topic | Kafka DLQ topic |
| Message Store | S3 plus Athena | Event Hubs Capture | BigQuery | EventStoreDB |
| Wire Tap | CloudWatch Logs | Azure Monitor | Cloud Logging | Kafka Mirror |
| Competing Consumers | SQS plus Lambda or ECS | Service Bus plus Functions | Pub/Sub plus Cloud Run | RabbitMQ competing consumers |

**Where schema enforcement lives**

| Location | Benefit | Cost |
|---|---|---|
| At producer | Bad data is caught at the source; consumers always receive valid messages | Schema registration and deployment friction |
| Consumer | Flexible; the consumer decides what is valid | Bad data reaches every consumer before rejection |
| Central registry | One source of truth and automated compatibility checks | Operational dependency; registry availability blocks producers |

**Integration style comparison**

| Dimension | REST/HTTP | gRPC | Async queue | Event stream |
|---|---|---|---|---|
| Coupling | Temporal and runtime | Temporal and proto contract | Temporal only | Fully decoupled |
| Latency | 10–100 ms | 1–10 ms | 100 ms–1 s | milliseconds to seconds |
| Throughput | 10K–100K RPS | 100K+ RPS | 100K msg/s per queue | 1M+ msg/s |
| Ordering | None | None | FIFO within a group | Partition-ordered |
| Delivery | At-most-once | At-most-once | At-least-once | At-least-once or EOS |
| Replay | No | No | DLQ only | Full retention window |
| Backpressure | Client waits or times out | Client waits or times out | Queue absorbs bursts | Consumer lag |
| Schema | OpenAPI | Protobuf compatibility | Manual or registry | Registry with Avro |
| Use when | User-facing CRUD | Low-latency internal RPC | Workflows, retries, task queues | Audit, analytics, replay, event sourcing |

**Synchronous request-reply against async correlation**

| Dimension | Sync REST or gRPC | Queue plus reply-to |
|---|---|---|
| Latency | Milliseconds | 100 ms to seconds |
| Temporal coupling | Both services must be up | Sender can be offline when the reply arrives |
| Client complexity | Simple | Must manage correlation state |
| Failure handling | A timeout is clear | Must handle no reply, late reply, partial failure |
| Scalability | Bounded by server capacity | Load-levelled by the queue |
| Use when | User-facing, under 500 ms | Background jobs, payments, long workflows |

**Interview question to pattern**

| Question | Patterns |
|---|---|
| Decouple two services sharing a database | Message Channel, Event Message, Transactional Outbox |
| Process a payment reliably across three services | Saga, Idempotent Receiver, Dead Letter Channel |
| Notification system for 100M users | Recipient List, Competing Consumers, Dead Letter Channel |
| Payload above the queue limit | Claim Check |
| Ensure a message is processed once | Idempotent Receiver plus a deduplication key |
| Route events by content | Content-Based Router, Message Filter |
| Design an order pipeline | Pipes and Filters, Process Manager, Splitter, Aggregator |
| Debug a message-driven system | Wire Tap, Message Store, Message History |
| Choreography or orchestration | Process Manager against event-driven choreography |
| Evolve a schema without breaking consumers | Canonical Data Model, Message Translator, Schema Registry |

</details>

## The Toolkit

| Decision | Default | Choose differently when | Failure mode |
|---|---|---|---|
| Sync or async | Sync for user-facing calls under 500 ms | Work can wait, or load is bursty: queue or stream | Timeout cascades and temporal coupling |
| Channel topology | Point-to-point for commands | Independent consumers need every event: pub-sub | A command on a topic executes twice |
| Delivery guarantee | At-least-once plus an idempotent receiver | Loss is unacceptable and the cost is funded: exactly-once | Dedup assumed but never implemented |
| Ordering | Order-tolerant consumers | Strict per-entity order: partition key or FIFO group | A resequencer bolted on at scale |
| Payload size | Keep bodies small | Above 256 KB: Claim Check with a checksum | Broker rejection or silent truncation |
| Workflow style | Orchestration for complex, long-running flows | Simple, stable, high-volume reactions: choreography | Workflow state spread across five topics |
| Schema change | Additive fields plus a registry | Breaking change: version the topic and dual-write | Consumer outage on deploy |
| Database to downstream | Outbox plus a polling publisher | Sub-100 ms latency or no app change: CDC | Dual-write loses events after commit |

### Choose the Integration

> **Question:** Order placement must check inventory and take payment across three services, with an audit trail and compensation on failure. Which design?

| Option | Choice |
|---|---|
| **A** | A REST call chain from order to inventory to payment, with retries |
| **B** | Choreographed events: order publishes, inventory and payment react and compensate by event |
| **C** | Orchestrated saga: outbox for the order write, idempotent steps keyed by payment ID, DLQ, correlation ID through every event |
| **D** | CDC from the order database directly into payment |

<details>
<summary>Reveal the answer</summary>

**C.** Payments need visible workflow state for audit and explicit compensation; the outbox closes the dual-write gap; idempotent steps make retries safe; the DLQ contains poison messages; the correlation ID makes the trace reconstructable. A fails on partial failure and has no compensation. B is defensible for simple flows but leaves state scattered across topics, which is the auditability problem. D couples payment to the order schema and skips the business step boundaries.

</details>

## Apply It

**Answer skeleton:** style → topology → message contract → delivery guarantee → failure path → observability.

### Scenario 1 — Notifications for 100 Million Users

> **Predict:** A breaking-news event must reach push, email, and in-app feeds. Which patterns, and where does the burst go?

<details>
<summary>Reveal the model answer</summary>

An activity event goes to EventBridge, which fans out by Recipient List to a push queue, an email queue, and a badge queue. Each queue drives Competing Consumers, with Lambda scaling on depth. Push messages carry a TTL, because a stale notification is worse than none. Three failed deliveries go to a DLQ with an alarm. Large payloads use Claim Check.

The trade-off to state: SQS plus Lambda over direct Kafka consumers because notification traffic is bursty and Lambda scales without pre-provisioned partitions. Meta delivers about 10 billion notifications a day through this shape, with custom queue infrastructure rather than SQS.

**What earns the point:** the TTL and the DLQ alarm, not just "fan out".

</details>

### Scenario 2 — Payment Across Three Services

> **Predict:** A payment must debit an account, reserve inventory, and send a receipt. Where is the atomic boundary, and what happens when step three fails?

<details>
<summary>Reveal the model answer</summary>

The only atomic boundary is one database transaction: write the payment and an outbox row together. The outbox publisher emits `PaymentInitiated`. A Step Functions orchestrator runs fraud check, inventory reservation, debit, and receipt, each an idempotent receiver keyed by `payment_id` plus step name. A failure triggers compensations in reverse order. A correlation identifier propagates through every event and trace. Failures after retries go to a DLQ with context.

Why orchestration here: regulators need the workflow state, compensation is explicit, and Step Functions keeps an execution history as the audit trail. Stripe orchestrates the payment lifecycle and choreographs downstream reactions such as invoicing and webhooks.

**What earns the point:** naming the outbox as the atomic boundary and the compensation order.

</details>

### Scenario 3 — Database to Search Index

> **Predict:** The product catalog lives in a relational database and must stay searchable. Outbox, CDC, or dual-write?

<details>
<summary>Reveal the model answer</summary>

CDC from the database log into Kafka, then a consumer that enriches with the category taxonomy, normalises against a `Product-v2` schema, and updates Elasticsearch. The write model stays relational; the read model is the index: CQRS. Dual-write is excluded because the database and index can diverge.

The consistency position: the index is eventually consistent. That is acceptable for search relevance, not for stock availability, which must read the transactional store. If the application can be changed cheaply and sub-100 ms latency is not required, an outbox with a polling publisher is simpler than a Debezium cluster.

**What earns the point:** stating which read path tolerates staleness and which does not.

</details>

<details>
<summary>Two more worked scenarios — order pipeline and analytics</summary>

**Order management.** A bulk CSV lands in S3 and triggers Lambda: Document Message plus Claim Check, because a 10 MB file exceeds the 256 KB SQS limit. The Lambda splits rows into one `OrderLine` event each. ECS workers consume them as competing consumers. A DynamoDB aggregator waits for every line before emitting `OrderComplete`. A Step Functions process manager moves the order through pending, validated, allocated, shipped, delivered.

**Real-time analytics.** Raw clickstream arrives on `raw-events`. A filter removes invalid and bot traffic; a content filter strips PII; a wire tap mirrors everything to S3 for cold audit; a splitter emits page-view, session-update, and conversion events; Kafka Streams windowed aggregation computes 1-minute, 5-minute, and 1-hour buckets; results go to a `metrics` topic for the dashboard. LinkedIn runs 5+ trillion events a day through this shape, with each filter an independently deployable service.

</details>

## The 45-Minute Defense

### Checkpoint 1 — Delivery

<details>
<summary>Why does at-least-once delivery force an idempotent receiver?</summary>

At-least-once means the broker retries until it receives an acknowledgement, and an acknowledgement can be lost after the work succeeded. The duplicate is therefore not an edge case; it is the normal outcome of a network failure at the wrong moment. The consumer must make the second delivery a no-op, using an idempotency key, a conditional write, or an upsert. Exactly-once at the broker does not remove the need at the boundary where a side effect leaves the system.

</details>

### Checkpoint 2 — Orchestration

<details>
<summary>When does an orchestrator become the wrong choice?</summary>

When the flow is simple, stable, and extremely high volume. Every step then pays the orchestrator's latency and availability, and the orchestrator becomes both a bottleneck and a single point of failure. For notification triggers or cache invalidation, choreography keeps the coupling at the event schema and scales with the consumers. Reverse the choice when the flow grows compensation branches, needs an audit view, or runs for minutes to days.

</details>

### Checkpoint 3 — Topology

<details>
<summary>What breaks when a command is published to a pub-sub topic?</summary>

Every subscriber receives it and may act independently, so the command executes more than once with different side effects. The sender also loses the one-consumer contract that made retries and outcomes meaningful. Commands belong on point-to-point channels; events belong on pub-sub.

</details>

### Interview Simulator

#### Question 1 — Two services share a database. How do you decouple them?

<details>
<summary>Model answer</summary>

Stop reading each other's tables; publish an event when the owning service commits. The commit and the event must be atomic, so write to an outbox table in the same transaction and publish from it with a polling publisher or CDC. Consumers get an idempotent receiver keyed by event ID. The schema becomes a published contract with a registry and additive-only evolution, and failed consumers land in a monitored DLQ.

</details>

**What earns the point:** the outbox, because it names the dual-write failure the interviewer is testing.

#### Question 2 — Design a payment flow across three services.

<details>
<summary>Model answer</summary>

Orchestrated saga. One transaction writes the payment row and the outbox row; the publisher emits the initiation event. The orchestrator calls fraud, inventory, and ledger, each idempotent on `payment_id` plus step name. Failures trigger compensations in reverse order. A correlation ID propagates through events and traces. Messages that exhaust retries go to a DLQ with topic, exception, and timestamp, and an alarm fires. The audit trail is the orchestrator's execution history.

</details>

**What earns the point:** compensation in reverse order and the audit trail.

#### Question 3 — Choreography or orchestration?

<details>
<summary>Model answer</summary>

Orchestration when the workflow is complex, long-running, regulated, or needs one visible state; choreography when reactions are simple, stable, and high volume and teams should stay autonomous. The cost of choreography is debuggability and compensation spread across services. The cost of orchestration is coupling to the coordinator and a potential bottleneck. Many systems use both: orchestrate the money path, choreograph the downstream notifications.

</details>

**What earns the point:** the split answer, not a religion.

### Spot the Mistake

> **Scenario:** A candidate decouples checkout with a Kafka topic, publishes `ChargeCard` to it, dedups on the order ID only in the payment service, has no DLQ alarm, and publishes to Kafka after the database commit.

<details>
<summary>Reveal the errors</summary>

1. `ChargeCard` is a command on a pub-sub topic; several consumers can charge the card. Use a point-to-point channel.
2. Dedup on order ID alone is too coarse: retries of different steps collide. Key on order ID plus step.
3. A DLQ without an alarm and a re-drive process is silent data loss.
4. Publishing after the commit is a dual-write: a crash between them loses the event. Use the outbox.

</details>

### Interviewer Interrupt

> **Interviewer:** "Kafka gives exactly-once. Why do you still need idempotency?"

<details>
<summary>Model answer</summary>

Because exactly-once holds inside the Kafka transaction boundary, not at the side effect. The moment the consumer writes to a database, calls a payment API, or sends an email, the duplicate can reappear through a retry after a successful external call. I keep the idempotency key at the effect boundary: Kafka transactions protect the read-process-write loop inside Kafka, and the receiver protects everything outside it.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Command published to a topic | Several consumers execute it; duplicate side effects | Point-to-point channel or a shared consumer group |
| Dual write to database and broker | Event lost or phantom event after a partial failure | Transactional Outbox |
| Idempotency assumed from the broker | Duplicate charge, email, or shipment | Idempotent receiver at the effect boundary |
| DLQ with no alarm or owner | Messages accumulate and disappear from view | Alarm on depth, carry context, define re-drive |
| CDC on a keyless table | Rows cannot be identified or ordered | Add a primary key or use the outbox |
| Choreography for a complex flow | State scattered across topics; compensation ad hoc | Orchestrate the complex path |
| Unbounded payload in the broker | Publish fails at the limit, or the broker pages | Claim Check with a checksum |

## Flashcards

<details>
<summary>1. What are the four load-bearing primitives?</summary>

Message, message channel, pipes and filters, and message bus. Every other pattern composes them.

</details>

<details>
<summary>2. Point-to-point or publish-subscribe?</summary>

Point-to-point for commands: one consumer must execute. Publish-subscribe for events: zero or more consumers react independently. SQS is point-to-point; SNS is pub-sub; Kafka is pub-sub with point-to-point behaviour inside a consumer group.

</details>

<details>
<summary>3. Why is idempotency the foundation of reliability?</summary>

At-least-once delivery is the default, so duplicates are normal rather than exceptional. The consumer must be safe to call twice, usually through an idempotency key and a conditional write.

</details>

<details>
<summary>4. What does the Transactional Outbox fix?</summary>

The dual-write problem: a database commit and a broker publish cannot both be atomic. Write the business row and an outbox row in one transaction, then publish from the outbox and mark it sent after the acknowledgement.

</details>

<details>
<summary>5. When do you use Claim Check?</summary>

When the payload exceeds the channel limit: 256 KB for SQS and SNS, 1 MB by default for Kafka. Store the payload in S3 and publish a pointer with a bucket, key, and SHA-256 checksum.

</details>

<details>
<summary>6. What are the three delivery guarantees?</summary>

At-most-once may lose and never duplicates; at-least-once may duplicate and never loses; exactly-once promises neither, at the highest complexity. Exactly-once is a broker boundary, not a side-effect guarantee.

</details>

<details>
<summary>7. Choreography or orchestration?</summary>

Orchestration for complex, long-running, audited workflows with explicit compensation. Choreography for simple, stable, high-volume reactions and high team autonomy. Many systems use both on different paths.

</details>

<details>
<summary>8. What does a Content-Based Router do that a Message Filter does not?</summary>

A router sends a message to one of several channels; a filter passes or discards on a single channel. Routing on a volatile field couples the router to the domain model.

</details>

<details>
<summary>9. What completion conditions does an Aggregator need?</summary>

Time-based (a tumbling window), count-based (exactly N messages), or condition-based (a done message or predicate). Without one, it waits forever.

</details>

<details>
<summary>10. What does CDC require, and when does it fail?</summary>

It reads the database log: MySQL binlog, Postgres WAL, or MongoDB oplog. It fails on tables without a primary key, on DDL changes that break the connector, and when binlog shipping lags under write bursts.

</details>

## One-Screen Cheat Card

```text
┌─────────────────────────────────────────────────────────────────────┐
│ ENTERPRISE INTEGRATION PATTERNS — THE ONE-SCREEN MODEL              │
├─────────────────────────────────────────────────────────────────────┤
│ 65 PATTERNS · 4 PRIMITIVES · 2 TOPOLOGIES · 3 GUARANTEES            │
│ PRIMITIVES  Message · Channel · Pipes and filters · Bus             │
│ ORDER       Style → Topology → Contract → Reliability → Visibility  │
├─────────────────────────────────────────────────────────────────────┤
│ STYLE                                                               │
│ Sync REST/gRPC   user waiting, under 500 ms                         │
│ Queue            work can wait, retries, load levelling             │
│ Log (Kafka)      replay, audit, many consumers                      │
│ Pub/sub          fire-and-forget fan-out                            │
├─────────────────────────────────────────────────────────────────────┤
│ MESSAGE CONTRACT                                                    │
│ Command   "do this"    exactly one consumer, point-to-point         │
│ Event     "happened"   zero or more, immutable, pub-sub             │
│ Document  "here it is" self-contained; Claim Check above 256 KB     │
├─────────────────────────────────────────────────────────────────────┤
│ RELIABILITY                                                         │
│ At-least-once is the default → idempotent receiver                  │
│ Key + conditional write · Redis SETNX · upsert · outbox key         │
│ Outbox = one transaction for row + event; publish after commit      │
│ DLQ = alarm + context + re-drive, not a dumping ground              │
├─────────────────────────────────────────────────────────────────────┤
│ WORKFLOW                                                            │
│ Orchestrate  complex, long, audited; visible state, compensation    │
│ Choreograph  simple, stable, high volume; loose, hard to debug      │
├─────────────────────────────────────────────────────────────────────┤
│ CANONICAL MODEL  N×M translators → N+M; registry enforces           │
│ CDC              binlog → Kafka; under 100 ms; needs primary keys   │
└─────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are choosing between REST, queues, streams, and pub-sub for a design | You need product configuration steps; use the cloud provider documentation |
| You need the vocabulary for sagas, idempotency, and dead letters under interview follow-ups | You want a modern implementation guide; read *Building Event-Driven Microservices* instead |
| You are untangling a monolith that shares one database across services | You need streaming internals such as watermarks and windowing; read DDIA Chapter 11 |

## Related

| Document | Connection |
|---|---|
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | Replication, logs, stream time, and the consistency theory behind messaging |
| [The Software Architect Elevator](software-architect-elevator-hohpe.md) | The same author on architecture decisions and organisational constraints |
| [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | Traces and correlation IDs for multi-hop message flows |
| [Saga pattern](../../LLD/design-patterns/modern/26-saga.md) | The full implementation detail behind the process manager |
| [Transactional Outbox](../../LLD/design-patterns/modern/28-outbox-pattern.md) | The outbox schema, publisher, and CDC variants |
| [CQRS](../../LLD/design-patterns/modern/25-cqrs.md) | Read-model projection and eventual consistency |
| [Notification platform](../../HLD/designs/notification-platform.md) | The 100M-user fan-out designed end to end |
| [Kafka deep dive](../../technologies/kafka/README.md) | Partitions, consumer groups, retention, and exactly-once semantics |

## Confidence Check

- [ ] 1 — I recognize the pattern names
- [ ] 2 — I can explain the four primitives and the two topologies
- [ ] 3 — I can draw the decision order from requirement to reliability
- [ ] 4 — I can choose a style, a topology, and a delivery guarantee for a scenario
- [ ] 5 — I can defend the choice against a duplicate, a failure, and a schema change

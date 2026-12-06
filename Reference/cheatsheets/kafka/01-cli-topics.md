# Kafka CLI — Topics, Partitions, and Metadata

All examples use `--bootstrap-server`. On Windows, use `kafka-topics.bat`; the flags are identical.

Set a shell variable once:

```bash
BOOTSTRAP="broker1:9092,broker2:9092,broker3:9092"
```

---

## Topic CRUD

```bash
# List topics
kafka-topics.sh --bootstrap-server $BOOTSTRAP --list

# Create with explicit partitions and replication
kafka-topics.sh --bootstrap-server $BOOTSTRAP \
  --create --topic orders.events \
  --partitions 24 --replication-factor 3 \
  --config retention.ms=604800000 \
  --config min.insync.replicas=2 \
  --config compression.type=producer

# Create with broker defaults
kafka-topics.sh --bootstrap-server $BOOTSTRAP \
  --create --topic audit.events --partitions 12 --replication-factor 3

# Describe one topic (partition leaders, replicas, ISR)
kafka-topics.sh --bootstrap-server $BOOTSTRAP --describe --topic orders.events

# Describe only under-replicated or unavailable partitions
kafka-topics.sh --bootstrap-server $BOOTSTRAP --describe --under-replicated-partitions
kafka-topics.sh --bootstrap-server $BOOTSTRAP --describe --unavailable-partitions

# Add partitions (cannot reduce, and cannot change the key-to-partition mapping)
kafka-topics.sh --bootstrap-server $BOOTSTRAP \
  --alter --topic orders.events --partitions 48

# Delete a topic (requires delete.topic.enable=true, the default)
kafka-topics.sh --bootstrap-server $BOOTSTRAP --delete --topic orders.events

# List topics with internal topics included
kafka-topics.sh --bootstrap-server $BOOTSTRAP --list --exclude-internal=false
```

**Adding partitions breaks key ordering.** The partitioner computes `hash(key) % partitions`; increasing the count moves keys to new partitions. Do it during a maintenance window, or start with headroom (e.g., 2× expected peak).

---

## Topic Configuration

```bash
# Show overridden and default configs
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --describe --entity-type topics --entity-name orders.events

# Show only overrides
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --describe --entity-type topics --entity-name orders.events --all

# Alter one or more configs
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --alter --entity-type topics --entity-name orders.events \
  --add-config 'retention.ms=2592000000,min.insync.replicas=2,max.message.bytes=2097152'

# Remove an override (fall back to broker default)
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --alter --entity-type topics --entity-name orders.events \
  --delete-config retention.ms
```

### Configs that change behavior

| Config | Default | What it controls | Guidance |
|---|---|---|---|
| `retention.ms` | 604800000 (7d) | Time-based retention | Match replay/backfill requirements |
| `retention.bytes` | -1 | Size cap per partition | Use with time retention for bounded disk |
| `cleanup.policy` | `delete` | `delete` or `compact` | `compact` for changelogs, state, dedup tables |
| `min.insync.replicas` | 1 | Minimum ISR for `acks=all` | Set 2 with RF=3 |
| `max.message.bytes` | 1048588 | Max record batch size | Raise only with broker/producer alignment |
| `compression.type` | `producer` | Final compression | `producer` keeps client choice; `zstd` for cost |
| `segment.bytes` | 1073741824 | Log segment size | 1 GB default; smaller segments speed deletion |
| `segment.ms` | 604800000 | Max segment age | Compaction needs segments to roll |
| `message.timestamp.type` | `CreateTime` | Event vs broker time | `LogAppendTime` for ingestion-time semantics |
| `delete.retention.ms` | 86400000 | Tombstone retention in compacted topics | Must exceed consumer downtime |

**Compacted topics retain the last value per key, not a time window.** Tombstones (null values) are kept for `delete.retention.ms` so consumers can observe deletes.

---

## Partition Reassignment

```bash
# 1. Generate a plan to move partitions to specific brokers
cat > topics.json <<'EOF'
{"topics":[{"topic":"orders.events"}],"version":1}
EOF

cat > brokers.json <<'EOF'
{"broker1":[],"broker2":[],"broker3":[],"broker4":[]}
EOF

kafka-reassign-partitions.sh --bootstrap-server $BOOTSTRAP \
  --topics-to-move-json-file topics.json \
  --broker-list "1,2,3,4" --generate > reassignment.json

# 2. Review the proposed assignment, then execute with a throttle
kafka-reassign-partitions.sh --bootstrap-server $BOOTSTRAP \
  --reassignment-json-file reassignment.json --execute \
  --throttle 50000000   # 50 MB/s per broker

# 3. Verify progress
kafka-reassign-partitions.sh --bootstrap-server $BOOTSTRAP \
  --reassignment-json-file reassignment.json --verify

# 4. Cancel if it is saturating the cluster
kafka-reassign-partitions.sh --bootstrap-server $BOOTSTRAP \
  --reassignment-json-file reassignment.json --cancel
```

**Throttle matters.** An unthrottled reassignment can saturate replication and cause ISR shrinkage. Start at 10–50 MB/s per broker, watch ISR, then raise.

---

## Leader Election and Unclean Recovery

```bash
# Prefer the preferred replica as leader (balance after failover)
kafka-leader-election.sh --bootstrap-server $BOOTSTRAP \
  --election-type preferred --all-topic-partitions

# Elect a specific replica for one partition
kafka-leader-election.sh --bootstrap-server $BOOTSTRAP \
  --election-type preferred --topic orders.events --partition 3

# UNCLEAN: only when no in-sync replica is available; may lose data
kafka-leader-election.sh --bootstrap-server $BOOTSTRAP \
  --election-type unclean --topic orders.events --partition 3
```

`--election-type unclean` is a data-loss operation. Prefer waiting for a replica to return, or restore from a backup.

---

## Inspect the Log on Disk

```bash
# Dump segment contents (index, batch metadata, records)
kafka-dump-log.sh --files /var/kafka-logs/orders.events-0/00000000000000000000.log \
  --print-data-log --deep-iteration

# Check the max offset and timestamps
kafka-run-class.sh kafka.tools.GetOffsetShell \
  --bootstrap-server $BOOTSTRAP --topic orders.events --time -1
kafka-run-class.sh kafka.tools.GetOffsetShell \
  --bootstrap-server $BOOTSTRAP --topic orders.events --time -2

# Newer helper: earliest/latest offsets per partition
kafka-get-offsets.sh --bootstrap-server $BOOTSTRAP --topic orders.events --time -1
kafka-get-offsets.sh --bootstrap-server $BOOTSTRAP --topic orders.events --time -2
```

`--time -1` = latest, `--time -2` = earliest. These are useful for capacity math: `latest - earliest` is the retained record count per partition.

---

## Delete Records (rewind a partition)

```bash
cat > offsets.json <<'EOF'
{"partitions":[
  {"topic":"orders.events","partition":0,"offset":150000},
  {"topic":"orders.events","partition":1,"offset":150000}
],"version":1}
EOF

kafka-delete-records.sh --bootstrap-server $BOOTSTRAP \
  --offset-json-file offsets.json
```

This lowers the log start offset. Consumers below it get `OffsetOutOfRange` and must reset. It is not a substitute for retention policy.

---

## KRaft and Cluster Metadata

```bash
# Is this cluster KRaft or ZooKeeper?
kafka-broker-api-versions.sh --bootstrap-server $BOOTSTRAP | head

# Controller quorum status (KRaft)
kafka-metadata-quorum.sh --bootstrap-server $BOOTSTRAP describe --status
kafka-metadata-quorum.sh --bootstrap-server $BOOTSTRAP describe --replication

# Cluster ID and broker list
kafka-cluster.sh cluster-id --bootstrap-server $BOOTSTRAP
kafka-broker-api-versions.sh --bootstrap-server $BOOTSTRAP

# Describe broker configs
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --describe --entity-type brokers --entity-name 1 --all

# Dynamic broker config change
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --alter --entity-type brokers --entity-name 1 \
  --add-config 'log.retention.hours=168'
```

### KRaft roles

```properties
# Combined broker + controller (small clusters only)
process.roles=broker,controller
node.id=1
controller.quorum.voters=1@host1:9093,2@host2:9093,3@host3:9093

# Dedicated controller
process.roles=controller
node.id=4
controller.quorum.voters=1@host1:9093,2@host2:9093,3@host3:9093

# Dedicated broker
process.roles=broker
node.id=5
controller.quorum.voters=1@host1:9093,2@host2:9093,3@host3:9093
```

Use **3 or 5 controllers** with dedicated nodes in production. A single combined node is a development setup, not a production topology.

---

## ACLs and Quotas (quick commands)

```bash
# Allow a principal to read a topic
kafka-acls.sh --bootstrap-server $BOOTSTRAP \
  --add --allow-principal User:svc-orders \
  --operation Read --topic orders.events

# Allow a consumer group
kafka-acls.sh --bootstrap-server $BOOTSTRAP \
  --add --allow-principal User:svc-orders \
  --operation Read --group orders-consumer

# List ACLs
kafka-acls.sh --bootstrap-server $BOOTSTRAP --list

# Client quotas: 10 MB/s producer, 20 MB/s consumer
kafka-configs.sh --bootstrap-server $BOOTSTRAP \
  --alter --entity-type clients --entity-name svc-orders \
  --add-config 'producer_byte_rate=10485760,consumer_byte_rate=20971520'
```

ACLs require a configured authorizer (`allow.everyone.if.no.acl.found=false`). Test with a principal that should be denied, not only one that should be allowed.

---

## Common Failures

| Symptom | Likely cause | Check |
|---|---|---|
| `TopicAuthorizationException` | Missing ACL or wrong principal | `kafka-acls.sh --list`, broker authorizer logs |
| `InvalidReplicationFactorException` | RF > broker count | `kafka-broker-api-versions.sh` |
| `NotEnoughReplicasException` | ISR below `min.insync.replicas` | `--describe --under-replicated-partitions` |
| `OffsetOutOfRangeException` | Consumer offset below log start | Retention/delete-records; reset offsets |
| `UnknownTopicOrPartitionException` | Topic not created or metadata stale | `--list`, controller logs |
| Reassignment stuck | Throttle too low or broker down | `--verify`, ISR, disk, network |
| Leader election loops | Broker flapping or disk failure | Broker logs, `UnderReplicatedPartitions` |

---

## Related

- [Produce and consume](02-produce-consume.md)
- [Operations and tuning](03-operations-tuning.md)
- [Patterns and reliability](04-patterns-and-reliability.md)

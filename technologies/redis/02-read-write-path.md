# Redis — Read/Write Path and Internals

**Scope:** What happens between a client sending a command and receiving a reply: parsing, key lookup, execution, persistence, replication, expiry, eviction, and cluster redirects.

---

## 1. Command Lifecycle

```text
Client ──TCP──► event loop (epoll)
                  │
                  ├─ read query buffer
                  ├─ RESP parser (inline or multibulk)
                  ├─ lookup command in command table
                  ├─ arity / ACL / OOM checks
                  ├─ execute (data structure operation)
                  ├─ propagate to AOF + replicas (if write)
                  └─ write reply to output buffer
```

### RESP protocol

Redis uses **RESP** (REdis Serialization Protocol):

```text
+OK\r\n                  simple string
-ERR message\r\n         error
:1000\r\n                integer
$5\r\nhello\r\n          bulk string
*2\r\n$3\r\nGET\r\n$3\r\nkey\r\n   array
```

RESP is simple, human-readable, and pipelinable. Clients can send many commands without waiting for replies; the server processes them in order and streams replies back.

### Command table

Each command has:

- Name, arity, flags (read/write, admin, denyoom, pubsub).
- Key positions (for cluster slot routing and ACL).
- A function pointer.

Unknown commands, wrong arity, and ACL violations are rejected before touching data.

---

## 2. Read Path

```text
GET user:42
  │
  ├─ hash lookup in the main dict: O(1)
  ├─ check expiry dict: is the key expired?
  │    ├─ yes → delete (lazy), return nil
  │    └─ no  → continue
  ├─ resolve value encoding (SDS string, listpack, etc.)
  └─ write bulk string reply
```

**Key lookup details:**

- The main dict uses chained hashing with incremental rehash. Lookups are O(1) average, O(n) worst case under adversarial hash collisions (Redis uses SipHash with a random seed to prevent this).
- The expiry dict is separate; a key with a TTL has an entry there. Expiry is checked on access.
- Values are stored as `robj` with a type and encoding. Small collections use compact encodings (listpack/intset); large ones use heap structures.

**Read-only replicas:** a `GET` on a replica can return stale data. The replica applies the primary's command stream in order, so it is consistent with a point in time, but not with the primary's latest write. `WAIT` on the primary does not make the replica read-your-writes for a different client.

**Read scaling:** add replicas for read throughput, but remember:

- Replication is async; lag grows with write volume and network issues.
- A replica that falls too far behind triggers a full resync (fork + RDB transfer), which costs the primary.
- Read-your-writes requires sticky routing to the primary or a version token.

---

## 3. Write Path

```text
SET user:42 "{...}" EX 3600
  │
  ├─ execute: update dict, set expiry
  ├─ mark dirty (server.dirty++)
  ├─ append to AOF buffer (if enabled)
  ├─ propagate to replication backlog → replicas
  └─ reply +OK
```

**Ordering:** Redis executes the command, then propagates it. AOF and replication see the same logical command stream, which is why an AOF replay or a replica apply produces the same state.

**AOF append:**

- The command is appended to `server.aof_buf` in memory.
- `flushAppendOnlyFile` writes it to the OS page cache, then fsyncs according to `appendfsync`.
- `everysec`: a background fsync runs once per second. If the disk stalls, Redis can block writes for up to 2 seconds (the "AOF fsync delay" problem).
- `always`: fsync per write; throughput drops sharply.

**Replication propagation:**

- Writes go to the replication backlog (a ring buffer) and are sent to replicas.
- Replicas apply commands in order and acknowledge offsets.
- A replica can be configured to serve stale reads (`replica-serve-stale-data yes`) or to return errors when the link is down.

**Write amplification:** a single write may touch:

1. The dataset (memory).
2. The AOF buffer (memory + disk).
3. The replication backlog (memory) and each replica's socket buffer (memory + network).
4. The keyspace notification channel (if enabled).
5. A client-side cache invalidation message (if tracking enabled).

At high write rates, the replication backlog and output buffers can consume significant memory. Monitor `mem_clients_normal`, `mem_clients_slaves`, and `repl_backlog_size`.

---

## 4. Expiry

Redis uses two mechanisms together:

### Lazy expiry

On access, check the expiry dict. If expired, delete the key and return nil. This guarantees an expired key is never returned, at the cost of leaving expired keys in memory until accessed.

### Active expiry

`serverCron` runs 10 times per second and samples keys with TTLs:

```text
repeat:
  sample 20 random keys from the expires dict
  delete expired ones
  if > 25% were expired, repeat (bounded by time)
```

This is probabilistic: a large number of expired keys can remain for a while, especially if they are never accessed. In Cluster, each master expires its own keys; replicas do not expire independently — they wait for a `DEL` from the primary to keep the dataset consistent.

**TTL precision:** millisecond TTLs are available (`PX`, `EXPIRE ... PX`), but active expiry granularity is 100 ms. Do not build a scheduler that depends on exact millisecond expiry.

**Expiry and persistence:**

- RDB stores the absolute expiry time; expired keys are skipped on load.
- AOF stores `DEL` commands when keys expire (or the `EXPIRE` command with an absolute timestamp in the rewrite).
- A replica does not expire keys on its own; it applies the primary's `DEL`.

---

## 5. Eviction

When `maxmemory` is reached, the eviction policy decides what to remove:

| Policy | Behavior | Use |
|---|---|---|
| `noeviction` | Reject writes with OOM | Default; use when Redis is a store, not a cache |
| `allkeys-lru` | Evict least recently used | General cache |
| `allkeys-lfu` | Evict least frequently used | Skewed access patterns |
| `volatile-lru` | LRU among keys with TTL | Mixed cache + persistent keys |
| `volatile-lfu` | LFU among keys with TTL | Mixed, frequency-aware |
| `volatile-random` | Random among keys with TTL | Simple, uniform |
| `volatile-ttl` | Evict soonest-to-expire | TTL-heavy workloads |
| `allkeys-random` | Random across all keys | Uniform access |

**LRU/LFU are approximated, not exact.** Redis samples `maxmemory-samples` keys (default 5) and evicts the best candidate. Increasing to 10 improves accuracy at a small CPU cost. Exact LRU would require a global list and pointer updates on every access — too expensive.

**LFU details:** an 8-bit counter with probabilistic increment and a decay period (`lfu-decay-time`, default 1 minute). This adapts to changing access patterns without unbounded counters.

**Eviction is not free:** deleting a large key (millions of elements) blocks the event loop. Use `UNLINK` (background free) instead of `DEL` for big keys. Redis 4+ has `lazyfree-lazy-eviction`, `lazyfree-lazy-expire`, and `lazyfree-lazy-server-del` to move freeing to a background thread.

---

## 6. Transactions and Lua

### MULTI/EXEC

```text
MULTI
INCR counter
LPUSH queue item
EXEC
```

- Commands are queued, then executed sequentially without interleaving.
- **No rollback:** if one command fails at runtime (e.g., wrong type), the others still execute. Redis transactions are atomicity of execution, not of success.
- `WATCH key` provides optimistic locking: if the key changes before `EXEC`, the transaction aborts.

### Lua scripting

```lua
-- Atomic check-and-set
local current = redis.call('GET', KEYS[1])
if current == false then
  redis.call('SET', KEYS[1], ARGV[1])
  return 1
end
return 0
```

- The whole script executes atomically on the single thread.
- `KEYS` and `ARGV` are passed explicitly; keys must be declared so Cluster can route the script.
- **Scripts must be fast.** A loop over 1M keys blocks every other client. Redis has `busy-reply-threshold` (default 5 s) and `SCRIPT KILL` only works if the script has not written.
- **Functions** (Redis 7) are a persistent alternative to `EVAL` scripts, with better deployment semantics.

**Cluster constraint:** all keys in a script or transaction must hash to the same slot. Use hash tags (`{user:42}:a`, `{user:42}:b`) or redesign the operation.

---

## 7. Blocking Commands

Commands like `BLPOP`, `BRPOP`, `BLMOVE`, and `XREAD BLOCK` block the client, not the server:

- The client is parked in a wait list for the key.
- When a push happens, the waiting client is served.
- The event loop continues serving other clients.
- A blocked client consumes a connection and a small amount of memory; millions of blocked clients are a problem.

**Use case:** job queues. A worker blocks on `BLPOP queue 30`; a producer pushes. The 30-second timeout prevents indefinite hangs. For reliable delivery (acknowledgement, retries, consumer groups), use Streams instead of lists.

---

## 8. Cluster Redirects

```text
Client → Node A: GET user:42
Node A: slot 5474 is owned by Node B
Node A → Client: -MOVED 5474 10.0.0.2:6379
Client → Node B: GET user:42
Node B → Client: value
```

- **MOVED:** permanent redirect; the client updates its slot map.
- **ASK:** temporary redirect during slot migration; the client sends `ASKING` then the command to the target, without updating its map.
- **TRYAGAIN:** the slot is being migrated; retry after a short delay.

**Smart clients** cache the slot map and pipeline commands to the right node. Dumb clients pay a redirect per key, which doubles latency.

**Multi-key commands** (`MGET`, `MSET`, `SUNIONSTORE`, Lua) fail with `CROSSSLOT` if keys map to different slots. Hash tags are the standard workaround.

---

## 9. End-to-End Latency Budget

| Stage | Typical |
|---|---:|
| Network RTT (same AZ) | 100–300 µs |
| Event loop wakeup + parse | 20–50 µs |
| Command execution (GET/SET) | 5–20 µs |
| Reply write | 10–30 µs |
| **Total p50** | **~150–400 µs** |
| **Total p99 (same AZ)** | **< 1 ms** |

At 100K ops/s, the server spends most of its time in the kernel and network, not in command execution. This is why **pipelining** has such a large effect: it amortizes RTT and syscall overhead across many commands.

---

## 10. FAANG Interview Callout

**Likely questions and the answer shape:**

1. **"Why is Redis fast if it is single-threaded?"** In-memory data structures, no locks, no context switches, efficient event loop, O(1)/O(log n) operations. The bottleneck is usually the network, not CPU.
2. **"What blocks Redis?"** Big keys, `KEYS *`, `FLUSHALL`, long Lua scripts, fork pauses, AOF fsync stalls, slow consumers filling output buffers.
3. **"How does expiry work?"** Lazy on access plus active sampling 10×/s; replicas wait for the primary's `DEL`.
4. **"How do you make a check-and-set atomic?"** `SET NX`, `WATCH/MULTI/EXEC`, or a Lua script; in Cluster, all keys must share a slot.
5. **"What happens when memory is full?"** Eviction policy; `noeviction` returns OOM; LRU/LFU are sampled approximations; big-key deletion can block.

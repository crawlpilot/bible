# CRDTs and Conflict Resolution

## The Core Problem (Start Here)

Suppose two people edit the same shared shopping cart offline — Alice on a plane, Bob in a subway tunnel — then reconnect. Alice added "milk"; Bob added "bread". When they sync, both additions should survive. This is easy: just union the two sets.

Now suppose Alice added "milk" and Bob *removed* "milk" while offline. Who wins? Without additional information, you can't know. **Concurrent conflicting updates are the fundamental challenge of distributed data.**

Most systems avoid this by forcing all writes through a single leader (no concurrent writes to the same data). But that limits availability: if the leader is unreachable, you can't write. CRDTs offer an alternative: **design your data structure so that any two replicas can always be merged, and the merge is always correct — regardless of order or timing.**

```
Alice's replica:  { milk, eggs }
Bob's replica:    { milk, bread }   (concurrent edit, no coordination)
After merge:      { milk, eggs, bread }  ← correct, no conflicts
```

---

## The Conflict Problem: Four Approaches

| Approach | Description | Data Loss? | Coordination Required? |
|---|---|---|---|
| **Single-leader** | All writes go through one node | No | Yes (bottleneck) |
| **Last-Write-Wins (LWW)** | Higher timestamp wins | Yes (losing write) | No |
| **Operational Transformation (OT)** | Transform conflicting operations | No | Yes (central server) |
| **CRDTs** | Merge function defined by data structure | No | No |

---

## Last-Write-Wins (LWW)

### How It Works

Each value carries a timestamp. On conflict, the higher timestamp wins.

```
Node A writes:  x = "hello"  at t=100
Node B writes:  x = "world"  at t=99   (concurrent, Bob's clock is slightly behind)
After sync:     x = "hello"  ← "world" is silently discarded
```

### When LWW Is Acceptable

- **Immutable data** (append-only logs, audit events) — no real conflicts
- **Cache invalidation** — losing an intermediate state is fine
- **Single-writer per key** — no real concurrency on that key

### When LWW Is Not Acceptable

- **Counters** — both nodes increment; LWW picks one, losing the other increment
- **User edits** — silent data loss breaks user trust
- **Financial records** — losing a debit is a serious bug

**Cassandra uses LWW by default** for its regular column types. With sufficient application discipline (single writer per key, idempotent writes), this is workable. For mutable multi-writer data, use Cassandra's CRDT column types instead.

---

## Operational Transformation (OT)

### The Google Docs Approach

OT was the foundation for Google Wave and early Google Docs. The idea: don't just apply operations, *transform* them relative to concurrent operations so they remain consistent.

```
Document: "hello"
User A: insert "!" at position 5  → "hello!"
User B: insert " world" at position 5  → "hello world"

Both applied naively → different results depending on order.

With OT:
  If B's op arrives first: A's op must be transformed to insert at position 11
  Result: "hello world!" regardless of arrival order
```

**Why OT is hard:** The transformation function `transform(opA, opB)` must be defined for every pair of operation types. With rich documents (insert, delete, format, move), this combinatorial explosion makes OT notoriously difficult to implement correctly. OT also typically requires a central server to serialize operations.

**Google's replacement:** Google Docs now uses a different approach (partly CRDT-based with a central sequencer) for better reliability.

---

## CRDTs: Mathematical Foundation

### What Makes a Data Structure a CRDT

A CRDT (Conflict-free Replicated Data Type) is a data structure that satisfies one of two equivalent definitions:

**State-based CRDT (CvRDT):** The state forms a **join-semilattice**:
- There is a partial order on states
- Any two states have a **least upper bound (LUB)** — the "merge" operation
- The state only ever moves up the lattice (monotonically grows)

```
Integer max CRDT:     {1, 5, 3} → max = 5
                       {1, 5, 3, 7} → max = 7   (monotonically grows)

merge(state_A, state_B) = LUB = element-wise max
```

**Op-based CRDT (CmRDT):** Operations are commutative — applying them in any order gives the same result.

```
Commutative:     add(milk) then add(bread) = add(bread) then add(milk)  ✓
Not commutative: "set counter to 5" then "add 3" ≠ "add 3" then "set to 5"  ✗
```

**Key property:** CRDTs guarantee **Strong Eventual Consistency (SEC)**: any two replicas that have received the same set of updates (in any order) will be in the same state.

---

## CRDT Types: Counters

### G-Counter (Grow-only Counter)

**Problem:** A single integer can't be safely incremented on multiple nodes (two nodes each add 1 → you need to know it's been incremented twice, not once).

**Solution:** Each node maintains its own counter; the total is the sum.

```
State:  { node1: 5, node2: 3, node3: 2 }
Value:  5 + 3 + 2 = 10

Node 1 increments:  state = { node1: 6, node2: 3, node3: 2 }  value = 11
Node 2 increments:  state = { node1: 5, node2: 4, node3: 2 }  value = 11

Merge (LUB = element-wise max):
  { node1: max(6,5), node2: max(3,4), node3: max(2,2) }
= { node1: 6, node2: 4, node3: 2 }   value = 12  ✓
```

### PN-Counter (Positive-Negative Counter)

Combines two G-Counters: one for increments (P), one for decrements (N).

```
Value = sum(P) - sum(N)
P state: { node1: 10, node2: 3 }
N state: { node1: 2,  node2: 1 }
Value = 13 - 3 = 10
```

**Merge:** merge P and N separately (element-wise max on each).

**Production use:** Redis CRDT (Redis Enterprise), distributed like/dislike counts, inventory reservation counts.

---

## CRDT Types: Sets

### G-Set (Grow-only Set)

Only supports `add`. Elements are never removed. Merge = union.

```
Node A: { apple, banana }
Node B: { banana, cherry }
Merge:  { apple, banana, cherry }  ← union
```

### 2P-Set (Two-Phase Set)

Adds a tombstone set: elements can be added or removed, but once removed, they can never be re-added.

```
Add-set A: { apple, banana }
Remove-set R: { apple }
Value: A - R = { banana }

Merge: union both add-sets, union both remove-sets.
Limitation: Can't re-add "apple" after it's in R.
```

### OR-Set (Observed-Remove Set)

The most practical set CRDT. Each `add` operation creates a unique tag. Removing an element removes all its tags seen so far — but a concurrent `add` creates a new tag that survives.

```
Node A adds "milk":  milk gets tag (A, 1)   set = { (milk, A1) }
Node B removes "milk":  removes observed tags → removes (A, 1)
Concurrent: Node A adds "milk" again with tag (A, 2)

After merge:  (A, 1) was removed; (A, 2) survived → milk is in the set
```

**This resolves the classic add-remove conflict: the latest add wins, even under concurrency.**

**Production use:** Amazon shopping cart (Dynamo paper), Riak Sets, collaborative element lists.

---

## CRDT Types: Registers

### LWW-Register (Last-Write-Wins Register)

A single value with a timestamp. On merge, higher timestamp wins. The simplest possible register — but has data loss as shown earlier.

### MV-Register (Multi-Value Register)

Stores all concurrent values as "siblings" — doesn't silently discard any. The application or user resolves the conflict.

```
Node A writes: x = "red"   with version [A:1, B:0]
Node B writes: x = "blue"  with version [A:0, B:1]   (concurrent)

Merge: x has siblings: { "red", "blue" }
Application: show both to user, ask them to pick → or custom merge logic
```

**Production:** Riak CRDT registers. Dynamo's "shopping cart siblings" — the app merges by presenting both carts to the user, who resolves the conflict (or the app takes the union).

---

## CRDT Types: Sequences (Text Editing)

### RGA (Replicated Growable Array)

Enables collaborative text editing without a central server. Each character insertion includes a globally unique identifier and a reference to the preceding character.

```
Document: ""
Alice inserts "H" after start:  [H(alice,1)]
Bob inserts "i" after start (concurrent): [i(bob,1)]

Merge conflict: both inserted after "start"
Resolution: total order on IDs (e.g., alice < bob alphabetically)
Result: [H(alice,1), i(bob,1)] → "Hi"
```

**Production:** Figma's multiplayer editing, some versions of collaborative code editors. Alternative: YATA algorithm (used in Yjs, the library behind many collaborative editors including VS Code Live Share).

---

## CRDT vs. Consensus: When to Use Each

| Scenario | CRDT | Consensus (Raft/Paxos) | Why |
|---|---|---|---|
| Distributed counter (likes, views) | ✓ G-Counter | ✗ Overkill | CRDT handles concurrent increments; no coordination needed |
| Shopping cart merging | ✓ OR-Set | ✗ Latency cost | Cart can be eventually consistent; merge is semantically correct |
| Collaborative text editing | ✓ RGA/YATA | ✗ Latency | Sub-ms merge without network roundtrip |
| Bank account balance (overdraft prevention) | ✗ Need invariant enforcement | ✓ Consensus | CRDTs can't enforce "balance ≥ 0" across concurrent decrements |
| User profile (name, email) | LWW or ✓ MV-Register | ✗ Overkill | Single writer per field; LWW acceptable |
| Leader election, locks | ✗ Not designed for this | ✓ Required | Requires strong consistency guarantees |
| Inventory (must not oversell) | ✗ No invariant enforcement | ✓ Required | Need to enforce count ≥ 0 |

**The core limitation of CRDTs:** They can only express monotonically growing or commutative state. They cannot enforce **invariants** (like "balance ≥ 0") across concurrent conflicting operations without coordination.

---

## Production Deployments

| System | CRDT Type | Use Case |
|---|---|---|
| **Amazon Dynamo** | Vector clock + OR-Set merge | Shopping cart, add wins on conflict |
| **Riak** | G-Counter, PN-Counter, OR-Set, MV-Register | First major OSS CRDT database |
| **Redis Enterprise (Redis CRDT)** | G-Counter, PN-Counter, OR-Set, LWW-Register | Multi-region Redis with conflict resolution |
| **Figma** | CRDT sequence (custom) | Real-time multiplayer design editing |
| **Apple Notes** | CRDT (proprietary) | Offline editing sync on Apple devices |
| **Apache Cassandra** | Counter column (PN-Counter semantics) | Distributed counters |
| **Yjs / Automerge** | CRDT libraries | Collaborative editors (VS Code, Notion-style apps) |

---

## Checkpoint — The CRDT Test

<details>
<summary>Why can a G-Counter be merged with element-wise max but a plain integer cannot?</summary>

Because the plain integer has lost the information about **who** incremented. Two nodes each add 1 to the value 5, and both arrive at 6 — merging 6 and 6 gives 6, losing one increment. The G-Counter keeps a per-node slot, so the merge can see `{node1: 6, node2: 5}` and `{node1: 5, node2: 6}` and take `{6, 6}` = 12. The state carries the provenance that makes the merge correct.

</details>

<details>
<summary>What does an OR-Set do that a 2P-Set cannot?</summary>

It allows an element to be re-added after removal. A 2P-Set keeps a tombstone forever, so `remove("milk")` makes `"milk"` unaddable. An OR-Set tags every add with a unique identifier and removes only the tags it has observed, so a concurrent or later add creates a new tag that survives the remove. The cost is metadata per element.

</details>

<details>
<summary>Why can no CRDT enforce "inventory must not go negative"?</summary>

Because the invariant spans **concurrent** operations on shared state, and a CRDT merges without coordination. Two replicas each see 1 unit and each accept a sale; the merge is a valid CRDT state with −1. Enforcing the invariant requires one of the two operations to block or fail, which is exactly the coordination the CRDT was designed to avoid.

</details>

---

## Interview Simulator

### Q1. "Two users edit a document offline. How do you merge the changes?"

<details>
<summary>Model answer</summary>

It depends on what "document" means to the user. For a shopping cart, an OR-Set: concurrent adds both survive and a remove only removes what it observed. For text, a sequence CRDT such as RGA or YATA, where each character carries an identifier and a reference to its predecessor, so insertions merge into a deterministic order. For a single-valued field, a multi-value register that surfaces both siblings rather than silently picking one. The choice is driven by what the product can tolerate losing.

</details>

**What earns the point:** matching the CRDT type to the user-visible merge semantics.

### Q2. "Design a distributed counter for likes at 100M events/day."

<details>
<summary>Model answer</summary>

100M/day is about 1,157/s average, so the counter is not the bottleneck; coordination would be. A G-Counter per region, merged by element-wise max, gives a coordination-free total. The read is the sum of the slots, which can be computed at the edge or in a materialized view. The trade is metadata proportional to the number of replicas, and a total that is eventually consistent. If the product needs an exact live number, the counter is the wrong abstraction; a sampled or approximate count is honest.

</details>

**What earns the point:** the rate arithmetic and the metadata cost.

### Q3. "What is the difference between a G-Set and an OR-Set?"

<details>
<summary>Model answer</summary>

A G-Set only adds; merge is union and elements are never removed. An OR-Set supports removal by tagging each add and removing only the observed tags, so a concurrent add survives. Use a G-Set for immutable membership such as a blocklist of hashed identifiers that only grows, and an OR-Set when users can remove and re-add, such as cart items or team members.

</details>

**What earns the point:** the tombstone problem and the tag.

### Q4. "Why can't you use a CRDT to prevent overselling?"

<details>
<summary>Model answer</summary>

Because the invariant is a constraint across concurrent writes, and a CRDT's merge function is total — it must accept both states. A reservation system needs one side to fail, which means a quorum, a lock, or a conditional write. The usual architecture is consensus for the reservation and a CRDT for the soft state around it: view counts, recommendations, cart contents.

</details>

**What earns the point:** invariant enforcement versus merge totality.

### Q5. "Where does the metadata cost show up in production?"

<details>
<summary>Model answer</summary>

In storage and in the merge path. A G-Counter has one slot per replica, so a 20-region deployment stores 20 counters per key. An OR-Set stores a tag per add, so a heavily edited set grows without bound unless tags are garbage-collected after all replicas have observed them. The operational work is compaction and a bounded replica set, and it is the reason many teams use a CRDT library rather than hand-rolling one.

</details>

**What earns the point:** per-replica slots and tag garbage collection.

---

## Flashcards

<details>
<summary>What is strong eventual consistency?</summary>

Any two replicas that have received the same set of updates, in any order, are in the same state.
</details>

<details>
<summary>What mathematical structure defines a state-based CRDT?</summary>

A join-semilattice: a partial order where any two states have a least upper bound, which is the merge.
</details>

<details>
<summary>What does a G-Counter store per node?</summary>

Its own increment count; the value is the sum of all slots and the merge is element-wise max.
</details>

<details>
<summary>How does a PN-Counter work?</summary>

It combines two G-Counters, one for increments and one for decrements; the value is sum(P) − sum(N).
</details>

<details>
<summary>What is a 2P-Set's limitation?</summary>

An element can never be re-added after removal, because the tombstone is permanent.
</details>

<details>
<summary>How does an OR-Set resolve add-remove concurrency?</summary>

Each add gets a unique tag; a remove deletes only the tags it observed, so a concurrent add survives.
</details>

<details>
<summary>What is a multi-value register?</summary>

A register that keeps all concurrent values as siblings for the application or user to resolve.
</details>

<details>
<summary>What does RGA use to order concurrent inserts?</summary>

A globally unique identifier per character plus a reference to the preceding character, ordered deterministically.
</details>

<details>
<summary>Why is OT harder to implement than a sequence CRDT?</summary>

The transform function must be defined for every pair of operation types, and it typically needs a central server.
</details>

<details>
<summary>What is the core limitation of CRDTs?</summary>

They cannot enforce invariants across concurrent operations; that requires coordination.
</details>

<details>
<summary>When is LWW acceptable?</summary>

For immutable or append-only data, cache invalidation, and single-writer keys where concurrent writes do not carry distinct intent.
</details>

<details>
<summary>What is the split in a typical architecture?</summary>

CRDTs for soft state such as carts, counts, and presence; consensus for hard state such as money and inventory.
</details>

---

## One-Minute Recall

1. What property makes two replica states mergeable without coordination?
2. What does a G-Counter merge with?
3. What does an OR-Set tag?
4. What can a CRDT never enforce?
5. Where do you use consensus instead?

<details>
<summary>Answers</summary>

1. A join-semilattice for state-based CRDTs, or commutative operations for op-based ones. 2. Element-wise max per node slot. 3. Every add, so a remove only removes observed adds. 4. An invariant across concurrent operations, such as a non-negative balance. 5. Money, inventory, locks, and leader election.

</details>

---

## Teach-Back Challenge

Explain to a product manager, without notes, why the shopping cart can merge conflicts automatically but the checkout cannot.

<details>
<summary>Model answer</summary>

The cart is a set of items, and adding an item on two devices has an obvious merge: keep both. Removing an item is the only tricky case, and we resolve it by tracking which specific add the remove was responding to, so a newer add survives. Checkout is different because it enforces a rule — we must not sell the last unit twice. Two warehouses cannot both decide they sold it and merge afterwards; one of them has to be told no before the sale is confirmed. That requires a short conversation between the systems, which costs a few milliseconds and can fail if the network breaks, and that is the price of not overselling.

</details>

### Confidence Check

- [ ] 1 — I recognize the CRDT types
- [ ] 2 — I can explain the merge property
- [ ] 3 — I can pick a type for a use case
- [ ] 4 — I can defend the invariant limitation
- [ ] 5 — I can design the soft/hard state split

---

## Cross-References

- [replication-patterns.md](./replication-patterns.md) — multi-leader conflict detection
- [time-and-causality.md](./time-and-causality.md) — vector clocks used in OR-Set tags
- [multi-region-distribution.md](./multi-region-distribution.md) — CRDTs for globally distributed data

---

## FAANG Interview Application

**Likely questions:**
- "Two users edit a document offline and come back online. How do you merge the changes?"
- "Design a distributed counter for a 'likes' feature at 100M events/day. How do you avoid coordination?"
- "What's the difference between a G-Set and an OR-Set? When would you use each?"
- "Why can't you use a CRDT to enforce 'don't sell more inventory than you have'?"

**What interviewers evaluate:**
- Do you understand when CRDTs apply and when they don't?
- Can you explain the mathematical invariant (join-semilattice / commutative operations)?
- Do you know real-world examples (Dynamo shopping cart, Figma, Riak)?
- Can you reason about the invariant-enforcement limitation?

**Principal-level signal:**
> "CRDTs are an architectural choice that trades invariant enforcement for availability. For a shopping cart, losing a 'remove item' operation is less bad than making the cart unavailable during a partition — so an OR-Set is the right call. For inventory management, you cannot oversell, so you need coordination (2PC or Paxos-based locks). The insight is: identify which operations need invariant enforcement and which don't. Often you can use CRDTs for the 'soft state' (UI, notifications, counts) and consensus for the 'hard state' (financial records, inventory)."

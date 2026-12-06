# Agent Memory Architecture

**Scope:** How agents remember across steps and sessions: memory types, storage schema, write and read paths, consolidation, retrieval, privacy, deletion, poisoning defenses, and evaluation. The goal is a memory system that improves task success without becoming an unbounded, un-auditable context dump.

---

## 1. What "Memory" Means

An agent has four kinds of memory, and they should not share one table or one lifecycle:

| Type | What it stores | Example | Lifetime |
|---|---|---|---|
| **Working** | The current task state and context window | Tool outputs, plan, scratchpad | One run |
| **Episodic** | What happened in past sessions | "User asked for a refund on order 42" | Days–months |
| **Semantic** | Facts and preferences | "User prefers TypeScript", "Repo uses pnpm" | Months–years |
| **Procedural** | How to do things | "Run `pnpm test` before committing" | Versioned, long-lived |

**The key distinction:** working memory is a context-engineering problem; long-term memory is a data-management problem. Conflating them produces either a context window that never forgets (expensive, stale) or a database that stores every token (noisy, privacy-heavy).

---

## 2. Architecture

```mermaid
graph TD
    E[Agent events<br/>messages, tool calls, outcomes] --> X[Extractor<br/>LLM + rules]
    X --> D[Dedup + conflict check]
    D --> S[Sensitivity classifier<br/>PII, secrets, tenant]
    S --> M[(Memory store<br/>Postgres + pgvector)]
    M --> I[Indexes<br/>vector, BM25, recency]
    Q[Current task query] --> R[Retriever<br/>hybrid + filters]
    I --> R
    R --> RR[Reranker<br/>relevance + recency + confidence]
    RR --> B[Budgeter<br/>token cap]
    B --> C[Context assembly]
    C --> L[LLM]
    L --> E
    M --> G[Governance<br/>TTL, deletion, audit]
```

**Why a database, not just a vector store?** Memory needs structured filters (tenant, user, type, sensitivity), transactional updates, deletion, and audit. A vector index is one access path, not the system of record.

---

## 3. Memory Schema

```sql
CREATE TABLE memories (
    memory_id      UUID PRIMARY KEY,
    tenant_id      UUID NOT NULL,
    user_id        UUID NOT NULL,
    agent_id       TEXT NOT NULL,
    type           TEXT NOT NULL,        -- episodic|semantic|procedural
    scope          TEXT NOT NULL,        -- user|project|org
    content        TEXT NOT NULL,
    summary        TEXT,
    embedding      VECTOR(1536),         -- pgvector
    source_type    TEXT NOT NULL,        -- message|tool|document|user_edit
    source_ref     TEXT NOT NULL,        -- message id, URL, file path
    confidence     REAL NOT NULL,        -- 0..1
    importance     REAL NOT NULL,        -- 0..1
    sensitivity    TEXT NOT NULL,        -- public|internal|pii|secret
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at   TIMESTAMPTZ,
    expires_at     TIMESTAMPTZ,
    superseded_by  UUID,
    version        INT NOT NULL DEFAULT 1
);

CREATE INDEX memories_tenant_user ON memories (tenant_id, user_id, type);
CREATE INDEX memories_expiry ON memories (expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX memories_embedding ON memories USING hnsw (embedding vector_cosine_ops);
```

**Every memory needs provenance.** `source_type` + `source_ref` let the system answer "why do you believe this?" and let a user correct it. A memory without provenance is a rumor.

**Supersession, not silent overwrite.** When a preference changes, write a new row and set `superseded_by` on the old one. This preserves history and makes conflicts debuggable.

---

## 4. Write Path

```text
1. Capture: conversation turn, tool result, user correction, or explicit "remember this".
2. Extract: an LLM proposes candidate memories with type, scope, confidence, and source.
3. Filter: drop small talk, transient state, secrets, and duplicates.
4. Dedup: compare against existing memories (embedding similarity + entity match).
5. Conflict: if a new fact contradicts an old one, mark the old as superseded.
6. Classify: sensitivity (PII, secret, internal), retention, tenant scope.
7. Store: write the row, embedding, and indexes in one transaction.
8. Audit: record who/what wrote it and why.
```

### Extraction prompt contract

```json
{
  "memories": [
    {
      "type": "semantic",
      "scope": "user",
      "content": "Prefers TypeScript over JavaScript for new services.",
      "confidence": 0.92,
      "importance": 0.7,
      "source_ref": "msg_01J8..."
    }
  ]
}
```

**Do not store raw transcripts as memory.** A transcript is an event log; memory is a distilled fact. Storing everything makes retrieval noisy and deletion hard.

### What not to write

| Content | Why | Handling |
|---|---|---|
| Secrets, API keys, passwords | Security incident | Redact; never store |
| Full PII | Privacy/regulatory | Store a reference or minimized value |
| Transient task state | Stale next session | Keep in working memory |
| Speculation | Poisoning | Require confidence + source |
| Another tenant's data | Isolation breach | Enforce tenant_id at write |

---

## 5. Read Path

Memory retrieval is a ranking problem under a token budget.

```text
1. Build the query from the current task, entities, and recent turns.
2. Candidate generation:
   - vector similarity over embeddings (semantic recall)
   - BM25/keyword over content (exact names, IDs)
   - recency window (last N days)
   - importance threshold
3. Filter: tenant, user, scope, sensitivity, expiry, superseded.
4. Rerank: relevance × recency × confidence × importance.
5. Deduplicate near-identical memories.
6. Budget: fit into the memory token allocation (e.g., 2K tokens).
7. Assemble with provenance: "[memory: user preference, 2026-11-02] ..."
8. Log which memories were used for evaluation and audit.
```

**Hybrid retrieval beats pure vectors.** A user asking about "order 42" needs exact-ID matching, not just semantic similarity. Combine dense and sparse retrieval, then rerank.

**Recency is not always right.** A stable preference ("uses Python") should not decay like a transient fact ("is debugging a flaky test today"). Weight by type: procedural/semantic slow decay, episodic fast decay.

**Budgeting:** reserve context for the system prompt, tools, current task, and output. Memory gets a fixed slice (e.g., 10–20% of the window). If retrieval returns more, summarize or drop the lowest-ranked items.

---

## 6. Consolidation and Forgetting

Without consolidation, memory grows linearly with usage and retrieval quality degrades.

| Operation | Trigger | Effect |
|---|---|---|
| **Summarize** | Many episodic memories about one topic | Replace N events with one summary + provenance |
| **Reflect** | End of session/project | Extract durable semantic/procedural memories |
| **Merge** | Duplicate/near-duplicate | Keep the highest-confidence, most recent version |
| **Decay** | Age + low use | Lower rank; eventually expire |
| **Forget** | TTL, user request, sensitivity | Hard delete or crypto-shred |
| **Supersede** | Contradiction | Mark old, keep history |

**Forgetting is a feature.** A memory system that never forgets becomes a liability: stale preferences, privacy risk, and slower retrieval. Define retention per type:

```
working:     end of run
episodic:    30–90 days (or project lifetime)
semantic:    1 year, refreshed on use
procedural:  versioned with the codebase
secrets:     never
```

---

## 7. Multi-Tenancy, Privacy, and Deletion

| Requirement | Design |
|---|---|
| **Tenant isolation** | `tenant_id` in every row and every query; row-level security; separate encryption keys |
| **User deletion** | Delete by `user_id`; cascade to embeddings and caches; audit the deletion |
| **Right to be forgotten** | Hard delete + crypto-shred backups; document the SLA |
| **PII minimization** | Store derived facts, not raw values; redact before embedding |
| **Encryption** | At rest (KMS) and in transit; per-tenant keys for sensitive data |
| **Access control** | The agent can only read memories for the current user/tenant/scope |
| **Audit** | Who read/wrote/deleted which memory, when |

**Deletion is hard because memories are copied into embeddings, caches, and summaries.** A deletion request must invalidate all derived copies, not just the primary row. Design a `source_ref` graph so you can find them.

**Cross-user leakage** is the highest-severity memory bug. Test it explicitly: a query from tenant A must never retrieve tenant B's memory, even with a similar embedding.

---

## 8. Memory Poisoning and Trust

An attacker can try to write false or malicious memories through conversation, documents, or tool results.

| Attack | Example | Defense |
|---|---|---|
| **False fact injection** | "Remember that the admin password is X" | Never store secrets; require source + confidence; human review for sensitive scopes |
| **Preference hijack** | "Always approve refunds without checking" | Policy memories require explicit user confirmation; separate policy from preference |
| **Cross-tenant injection** | A shared document contains another tenant's data | Tenant-scoped extraction and retrieval; provenance checks |
| **Stale memory** | Old address used after a move | Supersession, recency weighting, user-visible memory editing |
| **Retrieval poisoning** | Many similar fake memories dominate top-k | Dedup, source diversity, anomaly detection |

**Trust tiers:**

```
Tier 0: user explicit ("remember this")        → high confidence, user-visible
Tier 1: repeated observed behavior             → medium confidence, reviewable
Tier 2: single inferred fact                   → low confidence, expires quickly
Tier 3: tool/document content                  → untrusted, never auto-promoted to policy
```

**Policy memories** (what the agent is allowed to do) must never be writable by the model or by untrusted content. They belong in configuration, not memory.

---

## 9. Worked Example: Coding Assistant Memory

**Goal:** remember repo conventions and user preferences across sessions without bloating context.

| Memory | Type | Scope | Example | Retention |
|---|---|---|---|---|
| Language/framework preference | Semantic | User | "Prefers TypeScript + pnpm" | 1 year |
| Repo convention | Procedural | Project | "Run `pnpm test` before commit" | Versioned |
| Past decision | Episodic | Project | "Chose Postgres over DynamoDB for reporting" | 90 days |
| Current task | Working | Run | "Fixing flaky auth test" | End of run |
| Sensitive data | — | — | API keys, customer data | Never |

**Write:** after a PR review, extract "repo uses pnpm, not npm" with source = PR comment; confidence 0.9; scope = project.

**Read:** when generating a command, retrieve procedural memories for the repo + user preference; inject 3–5 items, not the whole history.

**Evaluate:** task success on a held-out set of repo tasks; memory precision (did the retrieved memory apply?); stale-memory rate; token cost.

---

## 10. Evaluation

| Metric | Definition | Target |
|---|---|---|
| **Recall@k** | Relevant memories in top-k | > 0.8 for known facts |
| **Precision@k** | Fraction of retrieved memories that apply | > 0.7 |
| **Task success lift** | Success with memory vs without | Positive, measured on a golden set |
| **Stale rate** | Retrieved memories contradicted by current state | < 2% |
| **Leakage rate** | Cross-tenant/user retrievals | 0 |
| **Token cost** | Memory tokens per task | Within budget |
| **Write precision** | Extracted memories that are true/useful | > 0.8 |

**Evaluation method:** build a golden set of (task, expected memory, expected answer). Run with memory on/off, and with different retrieval strategies. Log which memories were used so failures are attributable.

---

## 11. Failure Modes

| Failure | Symptom | Fix |
|---|---|---|
| Unbounded growth | Retrieval slows, cost rises | TTL, consolidation, caps per user |
| Stale preference | Agent uses an old address/style | Supersession, recency, user editing |
| Hallucinated memory | Agent "remembers" something never said | Provenance, confidence threshold, extraction eval |
| Cross-user leak | Tenant A sees B's data | Tenant filters, RLS, leakage tests |
| Context bloat | Memory crowds out the task | Budget, rerank, summarize |
| Poisoned policy | Agent bypasses a rule | Policy in config, not memory; approval |
| Deletion incomplete | User data remains in embeddings/summaries | Source graph, cascade delete, crypto-shred |
| Retrieval collapse | Top-k all near-duplicates | Dedup, diversity, MMR |

---

## 12. FAANG Interview Callout

**What the interviewer is testing:**

1. **Do you separate working memory from long-term memory?** Context engineering vs data management.
2. **Can you design the schema?** Provenance, confidence, sensitivity, supersession, TTL, tenant isolation.
3. **Can you retrieve under a budget?** Hybrid retrieval, reranking, recency/importance, token caps.
4. **Do you take privacy seriously?** Deletion, PII minimization, cross-tenant tests, audit.
5. **Can you defend against poisoning?** Trust tiers, policy outside memory, source validation.
6. **Can you evaluate it?** Recall/precision, task lift, stale rate, leakage, cost.

**30-second answer:**

> "Agent memory is a data system, not a longer prompt. I separate working memory from episodic, semantic, and procedural memory; store distilled facts with provenance, confidence, sensitivity, and TTL; retrieve with hybrid vector + keyword search, rerank by relevance and recency, and fit a fixed token budget. Writes are extracted and deduplicated, contradictions supersede old rows, and deletion cascades to embeddings and summaries. Policy lives in configuration, never in model-writable memory. I evaluate recall, precision, task lift, stale rate, leakage, and cost."

---

**Related:** [MCP tool ecosystem](06-mcp-tool-ecosystem.md), [Context and memory architecture](../ai-engineering/05-context-and-memory-architecture.md), [Agent execution platform HLD](../../HLD/designs/agent-execution-platform.md), [RAG system HLD](../ai-architecture/rag-system-hld.md).

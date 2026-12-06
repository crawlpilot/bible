# 05 — Context and Memory Architecture

> **Key insight.** A context window is not a bucket you fill until the model complains. It is a **budget** with a marginal cost, a latency cost, and an attention cost. Past a certain length, more context makes answers worse, not better. Principal-level design decides what enters the window, in what order, and what is deliberately left out.

---

## Why More Context Is Not Better

Three independent effects:

1. **Cost.** Input tokens are billed on every call. A 100K-token prompt at $3/M input costs $0.30 per call; an 8K prompt costs $0.024. At 1M calls/month, that is $300K versus $24K.
2. **Latency.** Prefill scales with input length. A 100K-token prefill can add seconds before the first output token, even on fast hardware.
3. **Attention dilution.** Models do not attend uniformly across a long context. Information in the middle of a long prompt is recalled less reliably than information at the start or end ("lost in the middle"). Irrelevant context acts as noise and increases hallucination.

Advertised context length is a capability ceiling, not an operating point. Most production systems should run far below it.

---

## The Context Budget

Start with the model's limit, then set a **working budget** based on cost and latency targets. Example for an interactive support assistant on a 200K-context model:

| Component | Budget (tokens) | Notes |
|---|---:|---|
| System policy + persona | 1,500 | Stable prefix; cacheable |
| Tool definitions | 3,000 | Only tools relevant to the route |
| User profile / entitlements | 500 | Structured, not prose |
| Retrieved documents | 12,000 | 8 chunks × 1,500 tokens |
| Conversation summary | 2,000 | Compacted older turns |
| Recent turns (verbatim) | 6,000 | Last 4–6 turns |
| Output reserve | 4,000 | Max completion |
| Safety headroom | 3,000 | Absorbs retrieval variance |
| **Working total** | **32,000** | 16% of the model limit |

The working budget is a product decision. A coding agent may need 100K+; a classification call needs 2K. Write it down and enforce it in code.

### Budget enforcement

- **Count tokens before the call** with the provider's tokenizer, not an estimate.
- **Allocate per component**; when a component overflows, apply its policy (truncate, summarize, drop lowest-ranked chunks).
- **Never silently truncate the system prompt or the user's question.** Truncate retrieved context first, oldest history second.
- **Log the breakdown** in the trace (`tokens.system`, `tokens.retrieved`, `tokens.history`, etc.). Context bloat is invisible without it.

---

## Six Levers

| Lever | What it does | When to use | Cost |
|---|---|---|---|
| **Select** | Retrieve only relevant chunks; filter by tenant, date, permissions | Always | Retrieval latency |
| **Rank** | Rerank candidates; keep top-k by relevance | When recall is high but precision is low | 50–150 ms |
| **Compress** | Summarize history, extract facts, prune tool output | Long conversations, large tool results | Extra model call or CPU |
| **Isolate** | Give subagents only their task context | Multi-step agents, multi-document synthesis | Orchestration complexity |
| **Cache** | Reuse stable prefixes (prompt cache) | Long system/tool prefixes | Provider support |
| **Order** | Put instructions at the start and the question at the end; put key evidence near the question | Always | Free |

### Ordering matters

A reliable pattern for RAG:

```
[system policy] [tool definitions] [output schema]
[retrieved evidence, ranked, with source labels]
[conversation summary]
[recent turns]
[user question]
[reminder: answer only from evidence, cite sources]
```

Putting the question last and a short instruction reminder after the evidence improves adherence. Putting the system policy first makes it cacheable and establishes the instruction hierarchy.

---

## RAG vs Long Context

They are not competitors; they are different points on a cost/recall curve.

| Dimension | RAG | Long context |
|---|---|---|
| Corpus size | 10M+ documents | Fits in the window |
| Cost per query | Low (8–20K tokens) | High (50–200K tokens) |
| Latency | Retrieval 50–200 ms + small prefill | Prefill seconds |
| Recall | Depends on index, chunking, rerank | High if the answer is in the window |
| Freshness | Index pipeline latency | Immediate |
| Citations | Natural (chunk IDs) | Harder (model must quote) |
| Multi-document synthesis | Limited by top-k | Strong within the window |
| Failure mode | Misses the right chunk | Distracted by irrelevant text |

**Decision rule:**

- Large, changing corpus with many queries → **RAG**, with reranking and citation checks.
- Small, stable corpus and deep synthesis → **long context**, with a token budget.
- High-stakes answer where a miss is expensive → **hybrid**: retrieve broadly, rerank, include the top 2–3 full documents, and require citations.

Long context does not remove the need for retrieval at scale. It changes the unit of retrieval from "chunk" to "document."

---

## Memory Architecture

Memory is not "store the chat." It is a set of stores with different lifetimes, retrieval rules, and privacy constraints.

| Type | What it holds | Lifetime | Store | Retrieval |
|---|---|---|---|---|
| **Working** | Current turn, scratchpad, tool results | One request | In-process / Redis | Direct |
| **Episodic** | Conversation turns, events, decisions | Session to 90 days | Postgres + object store | Recency window + summary |
| **Semantic** | Facts, preferences, entities, relationships | Long-lived | Postgres + vector index | Similarity + filters |
| **Procedural** | Instructions, skills, tool contracts | Versioned | Git / prompt registry | Loaded by route |

### Write policy: what deserves to be remembered?

Do not store every utterance. Extract structured memories with a schema:

```json
{
  "type": "preference",
  "subject": "user",
  "key": "contact_channel",
  "value": "email",
  "confidence": 0.92,
  "source_trace": "tr_01J...",
  "created_at": "2026-12-06T10:00:00Z",
  "expires_at": null
}
```

Rules:

- **Explicit beats inferred.** "Email me, don't call" is a fact; a guess from tone is not.
- **Confidence threshold.** Below ~0.8, ask or do not store.
- **Source every memory.** It must be auditable and deletable.
- **User-visible memory.** Let users inspect, edit, and delete what the system remembers.
- **Contradiction handling.** A new value supersedes the old one with a timestamp; do not keep both active.

### Retrieval scoring

A practical ranking function:

```
score = α × similarity(query, memory)
      + β × recency_decay(age, half_life)
      + γ × importance(memory)
      + δ × frequency_of_use
```

Typical starting weights: α = 0.6, β = 0.2, γ = 0.15, δ = 0.05. Tune on an eval set of "should this memory be recalled?" cases. Always apply a hard filter for tenant and user before scoring.

### Forgetting

Memory without deletion is a compliance and quality liability.

- **TTL** by type: session 24 h, preferences 1 year, sensitive data 30 days.
- **Supersession** when facts change.
- **User deletion** cascades to episodic, semantic, vector, and trace stores.
- **Decay** old, unused memories rather than recalling them forever.

---

## Conversation Compaction

Long conversations must be compacted before they hit the budget. A reliable algorithm:

1. **Trigger** when history exceeds 60% of its allocation.
2. **Summarize** the oldest 50% into a structured summary:
   - Decisions made
   - Facts established (with sources)
   - Open questions
   - User preferences and constraints
   - Actions taken and their results
3. **Pin** critical facts verbatim (order IDs, amounts, deadlines) outside the summary.
4. **Keep** the last 4–6 turns verbatim.
5. **Verify** that the summary does not contradict pinned facts; re-summarize if it does.

```
Before: 18 turns ≈ 14,000 tokens
After:  summary 1,800 + pinned facts 400 + last 6 turns 6,000 ≈ 8,200 tokens
Savings: ~41%, with decisions and constraints preserved
```

Compaction is lossy. Evaluate it: ask questions whose answers were only in the compacted region and measure recall. A summary that drops the user's refund amount is worse than no summary.

---

## Multi-Agent Context Isolation

The orchestrator should not accumulate every subagent's raw context. That is how a 200K window becomes a 180K junk drawer.

```
Orchestrator context:
  plan + task states + compressed results + citations

Subagent context:
  one task + the minimum evidence + output schema

Subagent returns:
  { result, confidence, evidence_ids, tokens_used }
```

Rules:

- **Pass a task, not the transcript.** Summarize what the subagent needs.
- **Return structured results, not prose.** The orchestrator can merge structured outputs.
- **Cap subagent context** (e.g., 32K) and enforce it.
- **Never share mutable memory** between subagents without a merge protocol.
- **Attribute evidence** so the orchestrator can cite without re-reading everything.

---

## Failure Modes

| Failure | Symptom | Detection | Mitigation |
|---|---|---|---|
| Context poisoning | Confident wrong answer from a bad source | Groundedness eval, source review | Provenance labels, source allowlist, retrieval filters |
| Distraction | Model ignores the key chunk | Answer-correctness slice | Rerank, reduce k, put evidence near the question |
| Contradiction | Two chunks disagree; model picks wrong one | Contradiction detection, human review | Recency/authority ranking, conflict resolution rule |
| Stale memory | Old preference overrides new instruction | Memory eval, user complaint | Supersession, TTL, explicit-over-inferred |
| Cross-user leak | Another user's memory appears | Adversarial retrieval tests, audit | Hard tenant/user filter before scoring |
| Summary drift | Compaction loses a critical fact | Recall test on compacted history | Pin facts, structured summary, verify |
| Budget overflow | Silent truncation of the question | Token-breakdown trace | Enforce allocation; truncate retrieved first |
| Cache staleness | Old prefix reused after policy change | Cache key includes prompt version | Version every cacheable prefix |

---

## Metrics

| Metric | Target | Notes |
|---|---|---|
| Context tokens / request (p95) | Within working budget | Breakdown by component |
| Retrieval precision@k | > 0.7 for top 5 | Labelled query set |
| Retrieval recall@k | > 0.9 for k = 20 | Before rerank |
| Empty retrieval rate | < 1% | Index/filter health |
| Groundedness score | > 0.9 on sampled answers | Judge or NLI |
| Compaction ratio | 30–50% reduction | With recall preserved |
| Memory hit rate | Task-dependent | Recalled memory that was used |
| Memory precision | > 0.8 | Recalled memory that was relevant |
| Contradiction rate | < 2% | Human-audited sample |
| Cross-tenant leak tests | 0 successes | Run continuously |

---

## Worked Example: Support Agent with 32K Budget

**Request.** "Why was I charged twice, and when will the refund arrive?"

**Context assembly:**

| Component | Tokens | Content |
|---|---:|---|
| System policy | 1,400 | Tone, escalation, refund rules |
| Tools | 2,200 | `get_orders`, `get_payments`, `create_refund`, `escalate` |
| User profile | 300 | Plan, locale, contact preference |
| Account facts | 500 | Order 8821, duplicate charge detected |
| Retrieved policy | 3,800 | Refund policy v3, duplicate-charge runbook |
| Conversation summary | 900 | Prior turn: user reported the charge |
| Current turn | 120 | The question |
| Output reserve | 1,500 | Answer + citation |
| **Total** | **10,720** | Well inside budget |

The agent does not need 100K tokens. It needs the right 10K. The retrieval layer selected two policy chunks and one runbook; the account facts came from a tool call, not from a document. The answer cites both.

---

## Anti-Patterns

1. **"Just use the 1M context model."** Cost, latency, and attention dilution do not disappear because the window is larger.
2. **Stuffing every retrieved chunk.** Top-50 retrieval without reranking is noise.
3. **Summarizing without pinning facts.** Compaction drops the one number that mattered.
4. **Memory as a transcript dump.** Retrieval quality collapses; privacy risk rises.
5. **Sharing one context across subagents.** Context pollution and runaway token growth.
6. **No token breakdown.** You cannot optimize what you do not measure.
7. **Prompt cache without versioning.** A policy change reuses a stale prefix.
8. **Trusting memory over the current instruction.** Explicit user intent wins; memory is a prior.

---

## FAANG Interview Callout

> **"How do you decide what goes into the context window?"**
>
> "I set a working budget well below the model limit based on cost and latency targets, then allocate it per component: system, tools, retrieval, memory, history, output, headroom. Retrieval is selected and reranked; history is compacted with pinned facts; tool output is truncated or summarized. I log the token breakdown in every trace, because context bloat is invisible otherwise. The ordering puts policy first for caching and the question last for adherence. More context is not the goal — the right context is."

> **"RAG or long context?"**
>
> "It depends on corpus size, query volume, freshness, and how expensive a miss is. For a 10M-document corpus with high query volume, RAG is the only economic option: retrieval plus reranking keeps the prompt under 20K tokens. For a small, stable corpus and a synthesis task, long context can be better because it avoids retrieval misses. For high-stakes answers I use a hybrid: retrieve broadly, rerank, include the top two full documents, and require citations. Long context changes the unit of retrieval; it does not remove the need for it."

> **"How do you design memory for a multi-turn assistant?"**
>
> "I separate working, episodic, semantic, and procedural memory. Working memory is the current request. Episodic is the conversation, compacted with a structured summary and pinned facts. Semantic memory is extracted facts with confidence, source, and expiry, retrieved by a weighted score of similarity, recency, importance, and frequency. Procedural memory is versioned prompts and tool contracts. Writes are explicit and confidence-gated, users can inspect and delete, and every retrieval is filtered by tenant and user before scoring. The hard part is forgetting, not remembering."

---

## Related

- [Context engineering](../prompt-engineering/05-context-engineering.md) — prompting-level techniques
- [Vector retrieval patterns](../llm-applications/vector-retrieval-patterns.md) — retrieval mechanics
- [RAG system HLD](../ai-architecture/rag-system-hld.md) — end-to-end retrieval design
- [Agent workflows](../agent-workflows/02-agentic-loops-and-token-management.md) — token management in loops
- [Eval-driven development](02-eval-driven-development.md) — measuring retrieval and memory quality

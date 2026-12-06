# 06 — Model Selection, Routing, and Economics

> **Key insight.** Model selection is not "which model is smartest." It is an optimization over **quality per dollar per successful task**, subject to latency, context, modality, and compliance constraints. The best model on a public benchmark is often the wrong choice for your workload.

---

## The Selection Axes

| Axis | Questions to ask | How to measure |
|---|---|---|
| **Task quality** | Does it pass my golden set? On which slices does it fail? | Offline evals with CIs |
| **Reliability** | Schema validity, refusal behaviour, instruction adherence under long context | Contract tests, pass^k |
| **Latency** | TTFT and tokens/s at my prompt sizes and concurrency | Load test against the provider |
| **Cost** | Blended cost per successful task, including retries and failures | Token accounting + eval success rate |
| **Context** | Effective context, not advertised | Needle-in-haystack at my lengths |
| **Modality** | Text, image, audio, video, tool use | Task-specific tests |
| **Control** | Temperature, seed, structured output, fine-tuning, pinned versions | Provider docs + experiments |
| **Compliance** | Data residency, retention, zero-retention endpoints, certifications | Contract and security review |
| **Availability** | Rate limits, regional capacity, status history | Provider SLA + your own probes |
| **Ecosystem** | SDK quality, observability hooks, support | Engineering judgment |

A leaderboard measures a model on someone else's distribution. Your eval set measures it on yours.

---

## The Selection Process

1. **Shortlist 3–5 models** across tiers (frontier, mid, small/open-weight) that satisfy hard constraints (region, modality, context).
2. **Run the golden set** on each with the same prompt, tools, and retrieval. Report pass rate with confidence intervals per slice.
3. **Measure cost per successful task**, not cost per token:
   ```
   cost_per_success = (cost_per_request + failure_cost × (1 − success_rate)) / success_rate
   ```
4. **Plot the Pareto frontier** of quality vs cost and quality vs p95 latency. Eliminate dominated models.
5. **Run a canary** on 5–10% of traffic; compare online judge scores, user signals, latency, and cost.
6. **Pin the version** and record the decision in an ADR with the eval evidence.

### Worked comparison

Assume 2,000 input and 500 output tokens per request, and a human escalation cost of $5 per failure.

| Model | Price in/out ($/M) | Cost/request | Success | Cost per success (model only) | Cost per success incl. failure |
|---|---|---:|---:|---:|---:|
| A (small) | 0.20 / 0.80 | $0.0008 | 72% | $0.0011 | $1.945 |
| B (mid) | 1.00 / 5.00 | $0.0045 | 88% | $0.0051 | $0.687 |
| C (frontier) | 5.00 / 25.00 | $0.0225 | 95% | $0.0237 | $0.287 |

Model A looks 28× cheaper per request. Once failure cost is included, **C is nearly 7× cheaper per successful outcome**. This is the calculation that changes the decision — and the one candidates usually skip.

If failures are cheap (a draft email), A or B wins. If failures require a human or lose a customer, C wins. The model is not the variable that matters most; the **failure cost** is.

---

## Routing

Routing sends each request to the cheapest model likely to succeed. It is the highest-leverage cost lever after caching.

```mermaid
flowchart LR
    R[Request] --> CL[Complexity classifier<br/>or rules]
    CL -->|simple| S[Small model]
    CL -->|medium| M[Mid model]
    CL -->|hard| F[Frontier model]
    S --> V{Confidence / validation}
    V -->|pass| OUT[Response]
    V -->|fail| M
    M --> V2{Confidence / validation}
    V2 -->|pass| OUT
    V2 -->|fail| F
    F --> OUT
    F -.->|error / timeout| FB[Fallback provider]
```

### Routing strategies

| Strategy | How | Pros | Cons |
|---|---|---|---|
| **Static by task** | Route intent X to model Y | Simple, predictable | Ignores per-request difficulty |
| **Rule-based** | Length, language, tool count, tenant tier | Transparent | Brittle thresholds |
| **Classifier** | Small model predicts difficulty/success | Adaptive | Classifier cost + errors |
| **Cascade** | Try small; escalate on low confidence or validation failure | Strong cost/quality | Latency on escalation; needs confidence signal |
| **Fallback** | Primary → secondary on error/timeout | Resilience | Not a cost lever |
| **A/B** | Split traffic to compare | Causal quality measurement | Requires traffic and stats |

### Confidence signals for cascades

- Schema validation failure
- Low logprob / entropy (if available)
- Self-reported uncertainty (weak, but useful as one signal)
- Retrieval score below threshold
- Judge score below threshold (adds latency; use for async or high-stakes)
- Tool error or empty result
- Output too short/long for the intent

**Rule:** only escalate on a signal that is calibrated. If the small model says "I'm unsure" on 40% of easy requests, the cascade costs more than it saves.

### Worked routing economics

1M requests/month, 2K input + 500 output:

| Segment | Share | Model | Cost/request | Monthly cost |
|---|---:|---|---:|---:|
| Simple | 60% | small | $0.0008 | $480 |
| Medium | 30% | mid | $0.0045 | $1,350 |
| Hard | 10% | frontier | $0.0225 | $2,250 |
| **Routed total** | | | | **$4,080** |
| All-frontier | 100% | frontier | $0.0225 | $22,500 |

**82% saving**, provided the router's quality matches the all-frontier baseline on the golden set. That proviso is the entire engineering problem.

---

## The Cost Model

```
cost_per_request =
    input_tokens  / 1e6 × input_price
  + output_tokens / 1e6 × output_price
  + cached_input_tokens / 1e6 × cached_input_price
  + retries × expected_cost
  + retrieval_cost (embedding + ANN + rerank)
  + tool_cost (API calls, compute)
  + observability_cost (trace storage, judge sampling)
  + infrastructure_cost (gateway, queue, cache) / requests
```

### Where the money actually goes

| Lever | Typical impact | Effort |
|---|---:|---|
| Shorter prompts / fewer chunks | 20–50% input reduction | Low |
| Prompt/prefix caching | 30–90% of cached input | Low |
| Output length control | 20–60% output reduction | Low |
| Model routing | 40–80% blended reduction | Medium |
| Semantic caching | 10–30% call elimination | Medium |
| Fine-tuning a smaller model | 50–90% on narrow tasks | High |
| Self-hosting | Workload-dependent; often not cheaper below high utilization | High |
| Distillation | 5–20× cheaper at similar quality on narrow tasks | Very high |

Order matters: optimize the prompt and context before buying a bigger discount. Most teams skip the first three and jump to fine-tuning.

### Price tiers (order of magnitude, verify current sheets)

| Tier | Input ($/M) | Output ($/M) | Typical use |
|---|---:|---:|---|
| Small / open-weight | 0.05–0.50 | 0.20–2 | Classification, extraction, routing, simple chat |
| Mid | 0.50–3 | 1.50–15 | General assistant, RAG, coding |
| Frontier | 3–15 | 15–75 | Hard reasoning, agent planning, high-stakes |
| Self-hosted 7–8B | GPU amortization | GPU amortization | High-volume narrow tasks |
| Self-hosted 70B+ | GPU amortization | GPU amortization | Data residency, high sustained volume |

Do not quote exact prices in an interview without saying "as of my last check." Prices move quarterly.

---

## Caching

| Type | Mechanism | Hit rate | Savings | Risk |
|---|---|---|---:|---|
| **Exact match** | Hash of normalized request | 5–20% | Full call | Stale answer; tenant leakage if key is wrong |
| **Semantic** | Embedding similarity above threshold (e.g., 0.95) | 10–30% | Full call | False hit answers a different question |
| **Prefix / prompt cache** | Provider caches a stable prefix | 50–90% of prefix | Input tokens only | Prefix changes invalidate the cache |
| **KV cache (self-host)** | Reuse attention state across requests | Depends on shared prefix | Prefill compute | Memory pressure; eviction |

Rules:

- Cache key includes tenant, model, prompt version, and relevant params. Never share a cache across tenants.
- Semantic cache threshold tuning is an eval problem: measure false-hit rate on a labelled set of near-duplicate questions.
- Invalidate on policy/document/prompt changes; version the key.
- Never cache responses that contain user-specific or time-sensitive data unless the key includes the user and the TTL is short.

---

## Self-Host vs API: The Break-Even

Self-hosting is an infrastructure business, not a cost hack. The break-even depends on utilization, model size, and how you value ops time.

**Illustrative calculation:**

```
Demand: 1M requests/day × 500 output tokens = 500M output tokens/day
Average = 5,787 output tok/s; peak 3× = 17,361 tok/s

70B model on 8×H100 with vLLM, high batch: ~3,000–5,000 output tok/s per replica
Replicas for peak: 17,361 / 4,000 ≈ 4.3 → 5 replicas = 40 H100s
GPU cost at $2/GPU-hour: 40 × $2 × 730 = $58,400/month
Plus: ops, failover, idle capacity, storage, networking → $70–90K/month
```

Compare with API cost for the same volume at, say, $5/M output and $1/M input:

```
Input:  1M × 2,000 × 30 = 60B tokens/month × $1/M = $60,000
Output: 1M × 500 × 30   = 15B tokens/month × $5/M = $75,000
Total API ≈ $135,000/month
```

At this volume, self-hosting can be cheaper — if utilization is high and the team can operate it. At 10% of this volume, the API is almost always cheaper. The decision also depends on data residency, model customization, and latency control, which may override pure cost.

---

## Latency Levers

| Lever | Effect | Trade-off |
|---|---|---|
| Streaming | Improves perceived latency (TTFT) | Does not reduce total time |
| Smaller model | Lower TTFT and higher throughput | Quality risk; mitigate with routing |
| Shorter output | Linear reduction in decode time | May truncate useful content |
| Prompt caching | Lower prefill time | Prefix must be stable |
| Speculative decoding | 1.5–3× decode speed | Extra memory; workload-dependent |
| Quantization (INT8/FP8/INT4) | Lower memory, faster decode | Quality loss; validate on your evals |
| Batching (self-host) | Higher throughput | Higher queueing latency |
| Parallel tool calls | Hides tool latency | Cost and complexity |
| Regional deployment | Lower network RTT | More infrastructure |

---

## Unit Economics and FinOps

| Metric | Formula | Why |
|---|---|---|
| Cost per active user / month | Total AI cost / MAU | Product viability |
| Cost per successful task | Total cost / successful outcomes | The only fair model comparison |
| Gross margin | (Revenue − AI cost) / Revenue | Board-level metric |
| Token budget per session | Max input + output + tools | Prevents runaway sessions |
| Cost per tenant | Sum by `tenant.id` | Chargeback and abuse detection |
| Cache savings | (Uncached cost − cached cost) / uncached cost | Proves the optimization |

Controls:

- **Hard caps** per request, session, user, and tenant.
- **Budget alerts** at 50/80/100% of monthly forecast.
- **Downgrade policy**: when a tenant exceeds budget, route to a cheaper model or require an upgrade — do not silently absorb the cost.
- **Anomaly detection** on tokens per request and requests per user.
- **Showback/chargeback** dashboards by feature and team.

---

## Build vs Buy Decision

| Option | Best when | Avoid when |
|---|---|---|
| **Frontier API** | Hard reasoning, low volume, fastest time to market | High volume with simple tasks; strict data residency |
| **Mid-tier API** | Most production chat/RAG | Task needs frontier reasoning |
| **Small/open-weight API** | Classification, extraction, routing | Long-context synthesis, complex tool use |
| **Self-hosted open-weight** | High sustained volume, data control, customization | Low utilization, small team, no GPU ops |
| **Fine-tuned small model** | Narrow, high-volume task with labelled data | Distribution shifts; no eval set; scarce data |
| **Distilled model** | You have a strong teacher and lots of unlabeled inputs | Quality bar is absolute; latency budget is tight |

---

## Anti-Patterns

1. **Choosing by benchmark.** Public scores do not predict your task.
2. **Comparing cost per token.** Compare cost per successful task, including failures.
3. **Ignoring failure cost.** A 72%-accurate model can be the most expensive system in the company.
4. **Routing without calibration.** A cascade that escalates 40% of easy requests loses money and latency.
5. **Caching across tenants.** A compliance incident waiting to happen.
6. **Self-hosting to save money at 5% utilization.** You are buying a data center, not a discount.
7. **Fine-tuning before prompting and retrieval.** Most quality problems are context problems.
8. **No token budget.** One agent loop can cost more than a month of chat.
9. **No price monitoring.** Providers change prices; your model may silently become unprofitable.
10. **Optimizing quality without a cost ceiling.** A 2-point gain for 10× cost is usually a product regression.

---

## FAANG Interview Callout

> **"How would you cut inference cost by 10× without hurting quality?"**
>
> "I would work the levers in order of effort. First, measure cost per successful task, not per token, so I know where the money actually goes. Then shrink the prompt: fewer retrieved chunks, reranked, with a token budget and a breakdown in the trace. Add prefix caching for the stable system/tool block and semantic caching for repeated questions, keyed by tenant and prompt version. Route by difficulty: a classifier sends simple requests to a small model, with a calibrated confidence check and escalation. Cap output length and tool loops. Only then consider fine-tuning a smaller model on the narrow high-volume slice. Each step is validated on the golden set, and the canary compares quality, latency, and cost. If quality drops on any slice beyond its confidence interval, the optimization does not ship."

> **"How do you choose between a frontier API and self-hosting?"**
>
> "I model the break-even at my actual utilization, not at peak theoretical throughput. Self-hosting has a fixed GPU cost, so the unit cost falls with utilization; APIs are linear. At low or spiky volume the API wins. At high sustained volume, self-hosting can win, but I add 20–40% for ops, failover, and idle capacity. Then I weigh the non-cost factors: data residency, model customization, latency control, and whether we want to run a GPU fleet. The decision is an ADR with the volume assumptions and a revisit trigger, not a one-time religious argument."

> **"A cheaper model looks 28× cheaper per request but quality is 72% vs 95%. What do you do?"**
>
> "I compute cost per successful outcome including the cost of failure. If a failure requires a $5 human escalation, the frontier model can be nearly 7× cheaper per success despite costing 28× more per call. If failures are cheap and recoverable, the small model may win. Then I look for a middle path: route the easy 60% to the small model, keep the hard 40% on the frontier, and measure the blended quality on the golden set. The decision is about the failure cost and the routing accuracy, not the sticker price."

---

## Related

- [AI engineering stack](01-ai-engineering-stack.md) — where routing and budgets sit
- [Eval-driven development](02-eval-driven-development.md) — how to compare models fairly
- [AI gateway and platform](08-ai-gateway-and-platform.md) — implementing routing and quotas
- [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) — GPU capacity and batching
- [Inference patterns](../llm-engineering/04-inference-patterns.md) — vLLM, quantization, speculative decoding

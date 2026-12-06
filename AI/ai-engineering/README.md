# AI Engineering — Building Reliable Systems on Probabilistic Models

> Most AI failures in production are not model failures. They are **engineering failures**: no eval set, no trace, no guardrail, no cost budget, no fallback. This section covers the discipline that sits between a model API and a product that can be trusted.

This is the layer that turns "we have a prompt that works in a demo" into "we have a system with a measured quality bar, a rollback path, and a cost per request we can defend."

---

## AI Engineering vs ML Engineering vs Prompt Engineering

| Discipline | Core question | Primary artifact | Success metric |
|---|---|---|---|
| **ML research** | Can we improve the model? | Paper, training run | Benchmark delta |
| **ML engineering** | Can we train and serve models repeatably? | Training pipeline, feature store, model registry | Training cost, model freshness, serving SLO |
| **AI engineering** | Can we build a reliable product on top of models we do not control? | Eval suite, orchestration, guardrails, traces, gateway | Task success rate at target cost and latency |
| **Prompt engineering** | Can we elicit the right behaviour from one model call? | Prompt, examples, schema | Single-call quality |

AI engineering is a **systems discipline**. The model is one dependency — often a remote, versioned, non-deterministic dependency with a natural-language interface and a per-token bill. The job is to make the whole system observable, evaluable, safe, and economical.

---

## The Core Loop

Every production AI feature runs this loop. Skipping a step is how demos become incidents.

```mermaid
flowchart LR
    A[Define the task<br/>and the failure cost] --> B[Build a golden set<br/>100-500 labelled cases]
    B --> C[Establish a baseline<br/>prompt + model + retrieval]
    C --> D[Run offline evals<br/>quality, latency, cost]
    D --> E{Good enough?}
    E -- No --> F[Error analysis<br/>taxonomy + frequency]
    F --> G[Targeted intervention<br/>prompt, retrieval, tools, fine-tune]
    G --> D
    E -- Yes --> H[Ship behind a flag<br/>canary + online evals]
    H --> I[Monitor traces, quality, cost<br/>and drift]
    I --> J[Turn production failures<br/>into new eval cases]
    J --> D
```

**The flywheel:** production failures become eval cases; eval cases justify interventions; interventions are gated by the same evals. A team without this loop is guessing.

---

## Reading Order

| # | Document | What you will be able to do |
|---|---|---|
| 01 | [The AI Engineering Stack](01-ai-engineering-stack.md) | Explain the architecture, the reliability model, and where each concern lives |
| 02 | [Eval-Driven Development](02-eval-driven-development.md) | Build a golden set, choose graders, compute confidence intervals, gate a release |
| 03 | [LLM Observability and Tracing](03-llm-observability-and-tracing.md) | Instrument a request end to end and debug a bad answer from a trace |
| 04 | [Guardrails and AI Security](04-guardrails-and-ai-security.md) | Threat-model prompt injection, tool abuse, data exfiltration, and excessive agency |
| 05 | [Context and Memory Architecture](05-context-and-memory-architecture.md) | Budget a context window, design memory, and decide RAG vs long context |
| 06 | [Model Selection, Routing, and Economics](06-model-selection-routing-and-economics.md) | Choose a model on your own evals and cut cost without losing quality |
| 07 | [Structured Outputs and Tool Contracts](07-structured-outputs-and-tool-contracts.md) | Turn free text into a typed, validated, retry-safe contract |
| 08 | [AI Gateway and Platform](08-ai-gateway-and-platform.md) | Design the shared layer for keys, quotas, routing, caching, and cost attribution |
| 09 | [AI-Assisted Software Engineering](09-ai-assisted-software-engineering.md) | Roll out coding agents to an engineering org without lowering the bar |

**Fast path for an AI infra interview:** 01 → 02 → 03 → 04 → 08, then the three HLDs: [LLM serving](../../HLD/designs/llm-serving-system-chatgpt.md), [agent execution platform](../../HLD/designs/agent-execution-platform.md), [eval platform](../../HLD/designs/llm-evaluation-platform.md).

**Runnable lab:** [Eval Harness Lab](labs/eval-harness/README.md) — a dependency-free Node harness with a 12-case golden set, deterministic graders, a safety gate, a Wilson confidence interval, and a JSON report. Run `npm test`, `npm run eval`, and `npm run gate`; use it as the concrete reference for 02.

**Fast path for an applied AI product interview:** 01 → 02 → 05 → 06 → 07, then [RAG HLD](../ai-architecture/rag-system-hld.md).

---

## Maturity Model

Use this to locate a team — and to answer "what would you improve first?"

| Level | Characteristics | Failure signature |
|---|---|---|
| **L0 — Demo** | One prompt, manual testing, no traces | Works on the presenter's laptop |
| **L1 — Internal** | Prompt templates, logs, a few hand-checked cases | Quality regressions found by users |
| **L2 — Production** | Golden set, CI evals, tracing, guardrails, fallback | Can detect and roll back a regression |
| **L3 — Optimized** | Model routing, caching, cost budgets, online evals | Unit economics are known and defended |
| **L4 — Platform** | Shared gateway, eval service, observability, policy-as-code | Many teams ship AI without rebuilding the plumbing |

Most companies claiming "AI in production" are at L1. A principal engineer's job is usually to move L1 → L2, not to chase L4 tooling.

---

## The Numbers That Matter

These are the budgets a principal engineer is expected to reason about. Ranges are typical for consumer and enterprise products; always re-derive for the specific system.

| Metric | Interactive chat | RAG answer | Agent task |
|---|---|---|---|
| Time to first token (p95) | 300–800 ms | 800 ms–2 s | 1–5 s |
| Full response (p95) | 3–8 s | 5–15 s | 30 s–10 min |
| Input tokens / request | 1–4K | 4–20K | 10–100K cumulative |
| Output tokens / request | 100–800 | 200–1,500 | 1–10K cumulative |
| Cost / request (order of magnitude) | $0.001–0.02 | $0.01–0.10 | $0.10–5.00 |
| Eval set size for a release gate | 100–300 | 300–1,000 | 50–300 tasks |
| Trace sampling (full payloads) | 5–20% | 5–20% | 10–50% |

The point is not the exact numbers. The point is that **every AI feature has a token, latency, and cost budget**, and the design must fit inside it.

---

## The Five Questions Every AI Design Must Answer

1. **What is the task and what does failure cost?** A wrong recipe is annoying; a wrong payment is a lawsuit. The failure cost sets the eval bar, the guardrail strength, and the human-in-the-loop threshold.
2. **How do we know quality changed?** A versioned golden set, a calibrated grader, and a release gate. Without this, every prompt change is a coin flip.
3. **What happens when the model is wrong, slow, or down?** Validation, retries, fallback models, degraded modes, and a kill switch.
4. **What is the cost per request and per user?** Tokens in, tokens out, retries, retrieval, tool calls, and infrastructure. A feature that is 2% better and 10× more expensive is usually a regression.
5. **What can the system do that it should not?** Tool permissions, data access, irreversible actions, and prompt injection. Capability without containment is a liability.

---

## Anti-Patterns This Section Will Help You Avoid

- **Vibes-based evaluation.** "It feels better" is not a release criterion. Build the set before you build the feature.
- **One aggregate score.** A single number hides the failures that matter. Slice by intent, difficulty, language, and safety category.
- **LLM-as-judge without calibration.** A judge that agrees with humans 60% of the time is a random number generator with good grammar.
- **Prompt-only security.** Instructions cannot enforce permissions. Authorization belongs in code, not in a system prompt.
- **Long context as a substitute for retrieval.** At scale it is slower, more expensive, and less precise. Use it deliberately, not by default.
- **Unbounded agents.** Every loop needs a step limit, a token budget, a timeout, and an exit condition.
- **No cost attribution.** If you cannot say which feature and tenant generated the bill, you cannot defend the feature.
- **Silent model upgrades.** A provider changing a model behind a stable alias is a production change. Pin versions and re-run evals.

---

## Related Sections

- [AI overview](../README.md) — the full AI map
- [LLM engineering](../llm-engineering/README.md) — transformers, fine-tuning, inference, deployment
- [Agent workflows](../agent-workflows/README.md) — agent loops, orchestration, reliability
- [Prompt engineering](../prompt-engineering/README.md) — prompting techniques and context engineering
- [RAG system HLD](../ai-architecture/rag-system-hld.md) — retrieval at 10M documents
- [LLM evaluation platform HLD](../../HLD/designs/llm-evaluation-platform.md) — evals as a service at frontier-lab scale
- [Agent execution platform HLD](../../HLD/designs/agent-execution-platform.md) — sandboxed tool use at 5M sessions/day
- [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) — inference, batching, KV cache, GPU scheduling
- [ML platform architecture](../ml-systems/ml-platform-architecture.md) — feature store, registry, training, serving

---

## Gap List

Tracked in [IMPROVEMENT_PLAN.md](../../IMPROVEMENT_PLAN.md). Highest-value additions:

- Worked eval harness with runnable code (pytest + judge + CI gate)
- Trace schema and OpenTelemetry GenAI attribute reference
- Prompt-injection red-team lab with concrete payloads and defenses
- Cost model spreadsheet for a 1M-request/month feature
- Case study: a quality regression caught by online evals before users noticed

---

## FAANG Interview Callout

> **"How do you make a probabilistic system reliable?"**
>
> "You don't make the model deterministic. You make the *system* reliable around it. Four layers: first, constrain the output with schemas and tools so the model can only produce valid actions. Second, evaluate every change against a versioned golden set with confidence intervals, and gate the release on it. Third, instrument every request as a trace — retrieval, tool calls, tokens, latency, cost — so a bad answer is debuggable in minutes. Fourth, contain the blast radius: least-privilege tools, human approval for irreversible actions, fallback models, and a kill switch. The model is allowed to be wrong; the system is not allowed to be unobservable."

> **"How is AI engineering different from ML engineering?"**
>
> "ML engineering optimizes the model and the training pipeline. AI engineering optimizes the product around a model you usually don't control — often a third-party API that can change under you. The core artifacts are different: evals instead of training metrics, traces instead of feature pipelines, guardrails instead of model cards, and unit economics instead of GPU utilization. The overlap is real, but the failure modes and the on-call runbook are different."

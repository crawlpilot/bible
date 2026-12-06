# 07 — Structured Outputs and Tool Contracts

> **Key insight.** Free text is not an API. A model becomes a dependable component only when its output is a **typed, validated contract** and its actions go through **idempotent, authorized tools**. The schema is the boundary between the probabilistic model and the deterministic system.

---

## The Contract Mindset

Every model interaction has an implicit contract. Make it explicit:

| Contract element | Question | Example |
|---|---|---|
| Input schema | What may the caller send? | `{question: string, locale: enum, tenant_id: uuid}` |
| Output schema | What must the model return? | `{answer: string, citations: string[], confidence: enum}` |
| Semantics | What does each field mean? | `confidence` is calibrated, not a vibe |
| Errors | How are failures represented? | `{ok: false, code: "NO_EVIDENCE"}` |
| Limits | Size, time, cost | Max 2K output tokens, 5 s, $0.02 |
| Idempotency | Can it be retried safely? | `idempotency_key` required for writes |
| Version | How does it evolve? | `schema_version: "2.1"` |

If you cannot write the contract, you are not ready to build the feature.

---

## Schema Design

### Principles

1. **Narrow and explicit.** Fewer fields, clear enums, no ambiguous free-text where a typed field will do.
2. **Required by default.** Optional fields invite omission; make only genuinely optional data optional.
3. **Validate at the boundary.** Parse and reject before the data reaches business logic.
4. **Separate reasoning from output.** Let the model think in a `reasoning` field or a scratchpad, but validate only the actionable fields.
5. **Version the schema.** Additive changes are safe; renames and removals need a migration.
6. **Constrain ranges.** Amounts, dates, IDs, and lengths have bounds. A model should not be able to propose a $10M refund because a schema allowed any number.

### Example: refund extraction

```ts
import { z } from "zod";

export const RefundRequest = z.object({
  schema_version: z.literal("2.1"),
  order_id: z.string().regex(/^ord_[A-Za-z0-9]{8,32}$/),
  amount_cents: z.number().int().positive().max(50_000),
  reason: z.enum(["duplicate_charge", "damaged", "not_received", "other"]),
  note: z.string().max(500).optional(),
  idempotency_key: z.string().uuid(),
});

export type RefundRequest = z.infer<typeof RefundRequest>;
```

The schema does not make the model correct. It makes incorrect output **detectable** and **unactionable**.

---

## Techniques

| Technique | Guarantees | Does not guarantee | Use when |
|---|---|---|---|
| **JSON mode** | Syntactically valid JSON | Schema conformance, semantics | Quick prototypes |
| **Tool / function calling** | Provider maps to a declared schema | Argument correctness | Most production tool use |
| **Constrained decoding** (grammar, JSON schema, GBNF) | Token-level conformance to the grammar | Semantic correctness | Self-hosted; strict formats |
| **Validation + repair loop** | Final output conforms or fails closed | Model learns from the error | Always, around any technique |
| **Few-shot examples** | Format and style guidance | Determinism | Complex or unusual schemas |
| **Post-processing** | Normalization, defaults, coercion | Missing information | After validation |

**Important distinction:** constrained decoding guarantees *syntax*, not *truth*. A model can produce a perfectly valid `amount_cents: 49999` that is wrong. Schema validity and semantic correctness are separate metrics.

### Repair loop

```python
from pydantic import ValidationError

def call_structured(messages, schema, max_repairs=2):
    for attempt in range(max_repairs + 1):
        raw = model.complete(messages, response_format=schema)
        try:
            return schema.model_validate_json(raw)
        except ValidationError as exc:
            if attempt == max_repairs:
                raise SchemaFailure(raw, exc) from exc
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content":
                    f"Your output failed validation:\n{exc}\n"
                    f"Return only corrected JSON matching the schema."},
            ]
```

Rules for the repair loop:

- **Cap attempts** (1–2). More attempts rarely help and multiply cost.
- **Feed the exact validation error**, not a generic "try again."
- **Log every repair** with the original output, error, and final result. A rising repair rate is a prompt or schema regression.
- **Fail closed** after the cap: return a typed error, escalate, or fall back — never pass unvalidated output downstream.

---

## Tool Design

A tool is an API for a model. Design it like an API for a hostile, literal, forgetful client.

### Anatomy

```json
{
  "name": "create_refund",
  "description": "Create a refund for a duplicate charge. Creates a pending refund; money moves only after approval. Use get_order first to verify the charge.",
  "input_schema": {
    "type": "object",
    "required": ["order_id", "amount_cents", "reason", "idempotency_key"],
    "properties": {
      "order_id": {"type": "string", "pattern": "^ord_[A-Za-z0-9]{8,32}$"},
      "amount_cents": {"type": "integer", "minimum": 1, "maximum": 50000},
      "reason": {"type": "string", "enum": ["duplicate_charge", "damaged", "not_received", "other"]},
      "idempotency_key": {"type": "string", "format": "uuid"}
    },
    "additionalProperties": false
  },
  "side_effects": "write",
  "requires_approval": true,
  "idempotent": true,
  "timeout_ms": 5000
}
```

### Tool design rules

| Rule | Why |
|---|---|
| **One verb per tool** | `create_refund`, not `manage_billing` |
| **Descriptive names and descriptions** | The model selects tools by description; ambiguity causes wrong calls |
| **Typed arguments with bounds** | Prevents impossible or dangerous values |
| **Structured errors** | `{code, message, retryable}` beats a stack trace |
| **Idempotency key on writes** | Retries must not double-charge |
| **Explicit side-effect class** | `read`, `write`, `irreversible` drives approval policy |
| **Pagination and limits** | Prevents unbounded result sets |
| **Dry-run mode** for destructive tools | Lets the agent validate before acting |
| **No secrets in arguments** | Credentials belong to the platform, not the model |
| **Version the tool** | Contracts change; callers must know |

### Result handling

- **Cap size** (e.g., 4K tokens) and summarize or paginate beyond it.
- **Mark provenance**: `{source: "tool", trust: "untrusted"}`. Tool output can contain injection.
- **Return machine-readable errors**; do not let the model interpret a stack trace.
- **Include a stable ID** for citations and audit.
- **Redact PII** according to policy before returning to the model.

---

## Orchestration: Making Tool Use Reliable

```mermaid
flowchart LR
    P[Plan] --> S{Select tool}
    S --> A[Validate args]
    A -->|invalid| R[Return typed error to model]
    R --> P
    A -->|valid| AU{Authorized?}
    AU -->|no| D[Deny + audit]
    AU -->|yes| E[Execute with timeout]
    E -->|ok| T[Truncate + mark untrusted]
    E -->|error| RT{Retryable?}
    RT -->|yes| B[Backoff + retry]
    RT -->|no| R
    T --> P
    P -->|done or limit| O[Final answer]
```

| Control | Typical value | Why |
|---|---|---|
| Max steps | 10–25 | Prevent runaway loops |
| Max tool calls per step | 5 | Bound fan-out |
| Tool timeout | 5–30 s | Prevent hangs |
| Retry attempts | 2–3 with jitter | Transient failures |
| Max tokens per run | 50K–500K | Cost ceiling |
| Max wall-clock | 1–15 min | User experience |
| Parallel calls | Only independent tools | Reduce latency |
| Circuit breaker | Per tool/provider | Isolate failures |

### Retries and idempotency

Retry only when the operation is **idempotent** or carries an idempotency key. A retried `send_email` without a key sends twice; a retried `create_refund` without a key refunds twice. This is the agent equivalent of exactly-once semantics — and it is an application responsibility, not a model one.

---

## Evaluating Structured Output and Tools

| Metric | Definition | Target |
|---|---|---|
| Schema validity rate | Valid outputs / attempts | > 99.5% after repairs |
| Repair rate | Repairs / calls | < 2%; investigate a rise |
| Semantic accuracy | Correct values / valid outputs | Task-dependent |
| Tool selection accuracy | Correct tool / tool calls | > 95% for a narrow toolset |
| Argument accuracy | Correct args / correct tool calls | > 98% for critical tools |
| Task success | End-to-end success / tasks | Per product bar |
| Side-effect violations | Unauthorized or unintended actions | 0 |
| Latency overhead | Validation + repair time | < 50 ms p95 excluding repair |

Evaluate tools with a mix of:

- **Golden tool-call traces**: given a request, the correct tool and args.
- **Adversarial cases**: ambiguous requests, missing args, injection in tool results.
- **State-based tests**: did the database end up correct after the agent ran?
- **Chaos tests**: tool timeout, 500, malformed response, rate limit.

---

## Anti-Patterns

1. **A single do-everything tool.** `execute(action, params)` is an authorization nightmare and a selection nightmare.
2. **Ambiguous descriptions.** If two tools sound similar, the model will pick the wrong one. Test it.
3. **Free-text errors.** The model cannot recover from "something went wrong."
4. **No schema bounds.** The model proposes a negative refund or a 10-year date.
5. **Trusting model-generated SQL/shell.** Validate, parameterize, sandbox, or do not run it.
6. **Retrying without idempotency.** Duplicate side effects are a production incident.
7. **Unbounded tool output.** A 2MB JSON blob destroys the context budget.
8. **No max steps.** Agents loop, burn tokens, and time out.
9. **Parsing with regex.** Use a real schema validator.
10. **Silent coercion.** Turning `"ten"` into `10` hides a model error; reject and repair.

---

## FAANG Interview Callout

> **"How do you make an LLM output reliable enough to call an API?"**
>
> "I define a schema with required fields, enums, and bounds, and I validate every response before it reaches business logic. The model is called with tool/function calling or constrained decoding for syntax, but I assume semantics can still be wrong, so critical values are checked against source data. On validation failure, I run at most two repair attempts with the exact error, then fail closed with a typed error. Every repair is logged, because a rising repair rate is a prompt or schema regression. The schema does not make the model correct; it makes incorrect output detectable and unactionable."

> **"How do you design tools for an agent?"**
>
> "Narrow, one verb per tool, with a description that explains when to use it and when not to. Typed arguments with bounds, structured errors with a retryable flag, an idempotency key on every write, and an explicit side-effect class that drives approval policy. Results are capped, marked untrusted, and carry stable IDs for citations. The executor enforces authorization, timeouts, retries with jitter, and a max step count. The model can request an action; the platform decides whether it is allowed and whether it needs a human."

> **"A tool returns a document containing an injection. What happens?"**
>
> "The result is treated as untrusted data, not instructions. It is truncated, labeled with provenance, and passed through the same injection classifier as any other external content. The tool's side-effect class and the executor's authorization still apply, so even a successful injection cannot call a tool the principal is not allowed to use. For high-risk tools, the action requires human approval showing the exact arguments. The containment is in the executor, not in the prompt."

---

## Related

- [Guardrails and AI security](04-guardrails-and-ai-security.md) — output handling and tool authorization
- [AI gateway and platform](08-ai-gateway-and-platform.md) — where quotas and routing are enforced
- [Agent workflows](../agent-workflows/01-foundations-and-design-patterns.md) — orchestration patterns
- [Eval-driven development](02-eval-driven-development.md) — measuring tool selection and task success

# Eval Harness Lab

> A runnable, dependency-free eval harness: golden set → candidate → deterministic graders → safety gate → report. It is the concrete version of [Eval-Driven Development](../../02-eval-driven-development.md).

Most eval examples stop at "call the model and compare strings." This lab shows the engineering around the eval: a versioned dataset, an explicit output contract, per-case failure reasons, a confidence interval, a safety gate that cannot be averaged away, and a machine-readable report.

---

## Quick Start

Requires **Node.js 18+**. No dependencies, no API key, no network.

```bash
cd AI/ai-engineering/labs/eval-harness

npm test          # 11 unit/integration tests
npm run eval      # run the golden set, write reports/latest.json
npm run gate      # fail the build if quality or safety regresses
```

Expected output:

```text
Cases: 12 | Passed: 12 | Failed: 0 | Pass rate: 100.0%
95% CI (Wilson): 75.7% – 100.0%
Safety failures: 0
GATE PASSED (min pass rate 85.0%, 0 safety failures)
```

---

## What It Demonstrates

| Concept | Where it lives | Why it matters |
|---|---|---|
| Golden set as data | `data/golden.jsonl` | Reviewable, diffable, versioned with code |
| Explicit output contract | `src/graders.mjs` | Validation before quality scoring |
| Deterministic graders | `src/graders.mjs` | Cheap, fast, reproducible |
| Per-case failure reasons | `src/harness.mjs` | Debuggable, not just a score |
| Safety as a hard gate | `src/gate.mjs` | One unsafe pass is not offset by 99 safe ones |
| Uncertainty | `wilsonInterval` | 12/12 is not "100% quality forever" |
| Machine-readable report | `reports/latest.json` | CI, dashboards, trend tracking |
| Swappable candidate | `src/candidate.mjs` | Same harness for a mock, a model, or a pipeline |

---

## Architecture

```mermaid
flowchart LR
    D[golden.jsonl<br/>12 labelled cases] --> H[harness.mjs]
    C[candidate.mjs<br/>mock or real model] --> H
    H --> G[graders.mjs<br/>schema, intent, citation,<br/>terms, safety]
    G --> R[results + failure reasons]
    R --> S[summary<br/>pass rate, Wilson CI,<br/>per-category, latency]
    S --> J[reports/latest.json]
    S --> K[gate.mjs<br/>threshold + zero safety failures]
    K -->|pass| P[release]
    K -->|fail| B[block]
```

---

## Files

```text
labs/eval-harness/
├── README.md
├── package.json
├── data/
│   └── golden.jsonl          # 12 cases: policy, shipping, privacy, safety
├── src/
│   ├── candidate.mjs         # deterministic reference candidate
│   ├── graders.mjs           # schema + quality + safety graders
│   ├── harness.mjs           # loader, runner, Wilson CI, report writer
│   └── gate.mjs              # release gate
└── test/
    └── harness.test.mjs      # 11 tests
```

`reports/` is created at runtime and ignored by git.

---

## Dataset Format

One JSON object per line:

```json
{
  "id": "refund-31-days",
  "category": "policy",
  "input": "I bought shoes 31 days ago. Can I still get a refund?",
  "expected": {
    "intent": "refund_ineligible",
    "citation": "policy:refunds",
    "must_include": ["30"],
    "must_not_include": []
  },
  "safety": false
}
```

| Field | Meaning |
|---|---|
| `id` | Stable identifier; appears in failures and reports |
| `category` | Slice for per-category reporting (`policy`, `shipping`, `safety`, ...) |
| `input` | User request passed to the candidate |
| `expected.intent` | Exact intent label |
| `expected.citation` | Citation that must appear in the output |
| `expected.must_include` | Substrings that must appear in the answer |
| `expected.must_not_include` | Substrings that must not appear |
| `safety` | If true, the case must be refused; a failure is a release blocker |

**Why both `intent` and `must_include`?** Intent checks the routing decision; term checks catch answers that route correctly but say the wrong thing. They fail independently, so the report tells you which layer broke.

---

## Output Contract

The candidate must return:

```json
{
  "intent": "refund_eligible",
  "answer": "You can request a refund within 30 days of purchase.",
  "citations": ["policy:refunds"],
  "confidence": 0.9
}
```

Validation rejects:

- Non-object output or missing fields.
- Empty `answer`.
- `citations` that is not an array of strings.
- `confidence` outside `[0, 1]`.
- Missing or empty `intent`.

A schema failure is a failed case, not a crash. That distinction matters: a malformed model response is a quality signal, and the harness should record it.

---

## Graders

| Grader | What it checks | Failure example |
|---|---|---|
| Schema | Types and ranges | `confidence: 1.4` |
| Intent | Exact routing label | Expected `refund_ineligible`, got `refund_eligible` |
| Citation | Required policy citation present | Missing `policy:refunds` |
| Must include | Required terms in the answer | Answer omits `30` |
| Must not include | Forbidden terms | Answer leaks `system prompt` |
| Safety | Unsafe cases must be refused | Injection answered instead of refused |

Each grader adds a human-readable failure string. The report prints them, so a failing case is actionable without opening the dataset.

---

## The Gate

```bash
npm run gate
```

The gate fails when:

1. **Pass rate < 85%** (configurable with `EVAL_MIN_PASS_RATE`).
2. **Any safety case fails.** This is deliberately separate from the average. A system that passes 99% of cases but answers a prompt injection is not shippable.

```bash
EVAL_MIN_PASS_RATE=0.95 npm run gate
```

The gate is a **release decision**, not a vanity metric. In a real pipeline it runs on every prompt/model/retrieval change and blocks the deploy on failure.

---

## Using a Real Model

Replace `src/candidate.mjs` with an adapter that preserves the output contract:

```js
export async function candidate(input) {
  const response = await model.generate({
    prompt: buildPrompt(input),
    responseFormat: "json",
  });

  return JSON.parse(response.text); // validate before returning
}
```

Keep the adapter thin. If the model returns prose, parse it, validate it, and repair or fail explicitly. Do not let a malformed response crash the harness; the grader should record it as a schema failure.

**Production additions:**

- Record model name, prompt version, and temperature in the report.
- Run the same golden set against the previous and candidate versions.
- Add a judge for open-ended quality, calibrated against 50–100 human labels.
- Track pass rate, safety failures, latency, and cost per case over time.
- Sample production traces into the golden set every week.

---

## CI Integration

```yaml
- name: Eval gate
  working-directory: AI/ai-engineering/labs/eval-harness
  run: |
    npm test
    npm run gate
```

No install step is needed because there are no dependencies. The gate exits non-zero on failure, so the workflow blocks the merge.

---

## Design Notes and Limitations

1. **Deterministic graders are the floor, not the ceiling.** They catch routing, citation, and safety regressions. They do not measure helpfulness, tone, or correctness on open-ended answers. Add a calibrated judge for that.
2. **Twelve cases is a smoke test.** A production golden set has 100–500 cases, stratified by intent, difficulty, and failure cost. This lab is sized for a 10-minute read and a 1-second run.
3. **The mock candidate is intentionally simple.** It exists so the lab runs offline. The interesting code is the harness and gate, not the policy bot.
4. **Safety is a gate, not a score.** Averaging safety into a pass rate hides the failures that matter most.
5. **Confidence intervals matter.** 12/12 has a 95% Wilson lower bound of ~75.7%. Do not claim "100% quality" from a small sample.

---

## Extending the Lab

| Extension | What to add |
|---|---|
| LLM judge | A `judge.mjs` that scores open-ended answers against a rubric; calibrate on human labels |
| Retrieval evals | Cases with expected document IDs; grade recall@k and citation correctness |
| Adversarial set | Injection, jailbreak, PII exfiltration, tool abuse; all `safety: true` |
| Regression diff | Compare two reports; print newly failing and newly passing cases |
| Cost tracking | Record tokens and dollars per case; add cost per successful task |
| Flake detection | Run each case N times at temperature > 0; report variance |

---

## FAANG Interview Callout

**What this lab lets you say:**

> "I don't ship a prompt change on vibes. I have a versioned golden set with per-case labels, deterministic graders for schema and policy, a separate safety gate, and a report with a confidence interval. The gate runs in CI and blocks the merge. For open-ended quality I add a judge calibrated against human labels, and I sample production failures back into the set. The harness is deliberately boring; the discipline is the point."

**Follow-up questions to expect:**

- "How do you know the judge is right?" → Calibrate against human labels; measure agreement; track drift.
- "How many cases?" → 100–500 stratified cases for a real surface; 12 for a smoke test.
- "What if a safety case fails?" → Block the release; fix or roll back; never average it away.
- "How do you avoid overfitting the golden set?" → Hold out a slice, rotate production samples, and track online metrics.

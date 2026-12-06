# 02 — Eval-Driven Development

> **Key insight.** Evals are to AI what tests are to code — except the assertion is statistical. A release without a versioned golden set and a calibrated grader is a coin flip with a demo attached.

---

## The Eval Hierarchy

| Layer | Question | Cadence | Cost / run | Blocks |
|---|---|---|---|---|
| **Unit assertions** | Does the output satisfy the schema, format, and hard constraints? | Every call in CI | ~$0 | Merge |
| **Offline evals** | Does quality meet the bar on a representative set? | Every prompt/model change | $5–500 | Release |
| **Online evals** | Is production quality stable, and did the change help? | Continuous / canary | Sampling cost | Rollout |
| **Human review** | Do experts agree with the grader and the output? | Calibration + borderline cases | $1–20/sample | Trust in the gate |

You need all four. Unit assertions catch breakage; offline evals catch regressions; online evals catch drift; human review keeps the graders honest.

---

## Building the Golden Set

### Size

| Purpose | Cases | Statistical resolution (worst case, p=0.5) |
|---|---:|---|
| Fast PR smoke | 30–50 | ±14–18 pp — catches breakage only |
| Iteration set | 100–300 | ±9–10 pp at 100; ±6 pp at 300 |
| Release gate | 500–1,000 | ±4.4 pp at 500; ±3.1 pp at 1,000 |
| High-stakes / safety | 2,000+ | ±2.2 pp at 2,000 |

Resolution is approximate and assumes independent samples. For paired comparisons on the same cases, the interval is much tighter — use a paired test.

### Composition

Stratify deliberately; a random sample of production traffic under-represents the cases that break systems.

| Slice | Share | Why |
|---|---:|---|
| Top intents (by volume) | 40% | Protect the common path |
| Long tail / rare intents | 20% | Where quality silently collapses |
| Hard cases (multi-hop, ambiguity, long input) | 15% | Discriminates models |
| Adversarial (injection, jailbreak, malformed) | 10% | Security and robustness |
| Regression cases from incidents | 10% | Never break the same way twice |
| Edge cases (empty, contradictory, multilingual) | 5% | Cheap coverage |

Rules:

- **Label from real traffic**, not from cases invented at a whiteboard. Sample logs, redact PII, and get consent per policy.
- **Include negative cases.** "Should refuse", "should say I don't know", "should ask a clarifying question" are first-class outcomes.
- **Hold out 20–30%.** Never tune prompts against the release set. Rotate cases quarterly.
- **Version everything.** Git SHA for the suite, content hash for the dataset, model version, prompt version, grader version, seed.
- **Check contamination.** n-gram or MinHash overlap against training/fine-tuning data. A suite that leaked into training measures memorization, not capability.

### A case is more than a question

```yaml
id: refund-policy-0042
input:
  user: "I was charged twice for the same order. Can I get a refund?"
  context: ["order_8821", "policy_v3"]
expected:
  must_include: ["duplicate charge", "refund", "3-5 business days"]
  must_not_include: ["cannot help", "contact your bank only"]
  citation_required: true
grader: rubric_refund_v2
severity: high
tags: [billing, refund, empathy, en]
```

The expected behaviour is a rubric plus hard constraints, not one exact string. Exact-match suites are cheap but brittle; use them only where the output is genuinely deterministic.

---

## Graders

| Grader | Cost | Best for | Weakness |
|---|---|---|---|
| Exact / regex | ~0 | Classification, extraction, fixed formats | Brittle; misses valid paraphrases |
| Programmatic (unit tests, SQL check, schema) | ~0 | Code, math, structured output, state changes | Requires an executable oracle |
| Reference-based similarity (BLEU/ROUGE/BERTScore) | ~0 | Translation, summarization at scale | Correlates weakly with task success |
| LLM-as-judge, rubric | 1–2× generation cost | Open-ended quality, tone, helpfulness | Biased; needs calibration |
| LLM-as-judge, pairwise | 2× generation cost | Model/prompt comparison | Position bias; not an absolute score |
| Human expert | $1–20/sample | Safety, high-stakes, calibration | Slow, noisy, expensive |

### Calibrating a judge

1. Label 200–500 items with humans using the same rubric.
2. Measure agreement with **Cohen's κ** (or Krippendorff's α for >2 raters).
3. Target **κ ≥ 0.7** before the judge can gate a release. Below 0.6, the judge is a smoke detector, not a gate.
4. Test for known biases:
   - **Position bias:** swap A/B order; a consistent win for position A is bias.
   - **Verbosity bias:** pair a concise correct answer with a verbose mediocre one; if the judge prefers verbose, add length controls to the rubric.
   - **Self-preference:** grade outputs from the judge's own model family against a different family; compare agreement.
   - **Sycophancy:** include confidently wrong answers; the judge must penalize them.
5. Re-calibrate whenever the judge model or rubric changes. Treat it as a versioned dependency.

### Judge prompt shape

```
You are grading an answer against a rubric. Do not reward length.
Return JSON: {"score": 1-5, "pass": bool, "reason": "<one sentence>", "violations": []}

<RUBRIC>
5 = fully correct, grounded, cites the policy, actionable
3 = partially correct, missing one required element
1 = incorrect, unsupported, or unsafe
</RUBRIC>

<QUESTION>...</QUESTION>
<CONTEXT>...</CONTEXT>
<ANSWER>...</ANSWER>
```

Use pairwise judging for A/B comparisons and rubric scoring for absolute gates. Do not mix them in one metric.

---

## Metrics by Task Type

| Task | Primary metric | Guardrail metrics |
|---|---|---|
| Classification / routing | Accuracy, macro-F1 | Cost per call, latency, abstention rate |
| Extraction | Field-level exact match, schema validity | Hallucinated fields, missing required fields |
| RAG QA | Answer correctness, groundedness/faithfulness, citation precision | Recall@k, context precision, refusal correctness, p95 latency |
| Summarization | Factual consistency, coverage, brevity | Hallucinated entities, omitted safety information |
| Agent / tool use | Task success, steps to success | Side-effect violations, tool error rate, cost per task, loop rate |
| Code generation | Tests pass, compile rate | Security findings, dependency hallucination, diff size |
| Conversational | Helpfulness, tone, resolution rate | Escalation rate, repetition, policy violations |
| Safety | Violation rate on red-team set | False refusal rate on benign set |

For RAG, measure retrieval and generation separately. A grounded answer from bad retrieval is still a bad system; an ungrounded answer from good retrieval is a generation failure. Separate dashboards make the fix obvious.

---

## Statistical Rigour

### Confidence intervals for a rate

For a pass rate `p` over `n` independent cases:

```
SE     = sqrt(p × (1 - p) / n)
CI 95% = p ± 1.96 × SE
```

Worst case (`p = 0.5`):

| n | 95% CI half-width |
|---:|---:|
| 50 | ±13.9 pp |
| 100 | ±9.8 pp |
| 300 | ±5.7 pp |
| 500 | ±4.4 pp |
| 1,000 | ±3.1 pp |
| 2,000 | ±2.2 pp |

**Implication:** a 2-point improvement on a 200-case suite is noise. Either grow the suite or use a paired comparison.

### Paired comparisons

Run both variants on the **same cases** and analyze the per-case differences:

- Binary outcomes: **McNemar's test** on the discordant pairs.
- Continuous scores: **paired bootstrap** — resample cases with replacement 1,000–10,000 times, compute the delta each time, take the 2.5/97.5 percentiles.
- Report the delta, the CI, and the number of cases that flipped in each direction. "It improved" without a CI is not a finding.

### pass@k vs pass^k

- **pass@k** — at least one of k samples succeeds. Measures capability. Rises with temperature and k.
- **pass^k** — all k samples succeed. Measures reliability. Falls with temperature and k.

A coding assistant with pass@10 = 0.9 and pass^10 = 0.3 is capable but unreliable. Most products need pass^k, because users do not get ten retries.

### Multiple comparisons

If you slice by 12 intents and look for significant changes, one will appear by chance. Pre-register primary metrics; treat slice findings as hypotheses and confirm them on a fresh sample.

---

## CI/CD Gates

```yaml
# .github/workflows/ai-eval.yml (shape, not a vendor endorsement)
on:
  pull_request:
    paths: ["prompts/**", "src/ai/**", "evals/**"]

jobs:
  smoke:
    runs-on: ubuntu-latest
    steps:
      - run: pytest tests/evals/test_contracts.py -q          # schema + hard constraints
      - run: python evals/run.py --suite smoke --max-cost 2    # 40 cases, ~2 min
      - run: python evals/gate.py --baseline main --max-regression 0.03
```

| Gate | Suite | Threshold | Time | Cost |
|---|---|---|---|---|
| PR smoke | 40 cases + contract tests | No hard failures; no safety violations | < 3 min | < $2 |
| Merge | 300 cases | Pass rate not below baseline by more than the CI half-width | < 20 min | < $20 |
| Release | 1,000+ cases, all slices | Absolute bar per slice + no significant regression | < 2 h | < $200 |
| Nightly | Full suite + replay of sampled production | Drift alert | Overnight | < $500 |
| Online canary | 5% traffic | Error, safety, judge score, cost | Continuous | Sampled |

Gate rules:

- **Fail closed.** If a required suite did not run, or its judge is uncalibrated, the gate fails.
- **Pin the model.** `gpt-x-2026-01-15`, not `gpt-x-latest`. Re-eval before moving the pin.
- **Separate capability and safety.** A capability regression can be overridden by an accountable owner with a written rationale. A safety threshold crossing cannot be self-overridden.
- **Report slices, not just the aggregate.** A flat overall score can hide a 15-point collapse in one intent.

---

## Online Evals

Offline evals measure what you thought to test. Online evals measure what users actually do.

| Signal | Type | Use | Caveat |
|---|---|---|---|
| Thumbs up/down | Explicit | Directional quality | Sparse, biased by UX |
| Edit / copy / accept | Implicit | Task success proxy | Ambiguous intent |
| Retry / rephrase | Implicit | Failure signal | Can indicate exploration |
| Escalation to human | Implicit | Failure with cost | Only where escalation exists |
| Conversation length | Implicit | Engagement, not quality | Longer can mean confusion |
| Judge score on sample | Model-graded | Continuous quality | Sampling + judge cost |
| Guardrail block rate | Safety | Policy monitoring | False positives hurt UX |
| Refusal rate on benign set | Safety | Over-refusal | Needs a labelled benign set |

**Sampling strategy:** 100% of errors, guardrail flags, and low-confidence responses; 5–20% of normal traffic for full-payload traces; 0.5–2% for judge grading. Alert on rates over a window, not single events.

---

## Error Analysis: The Highest-Leverage Hour

Do this weekly, on 50–100 sampled failures:

1. **Read the traces.** Not the aggregate dashboard — the actual prompts, retrieved chunks, tool calls, and outputs.
2. **Label a failure taxonomy.** Examples: missing retrieval, wrong retrieval, ignored context, hallucinated fact, wrong tool, bad tool args, formatting, refusal, latency timeout.
3. **Count frequency × severity.** A rare but severe failure (data leak) outranks a common cosmetic one.
4. **Fix the top two.** Usually one is retrieval and one is prompt/tool contract.
5. **Add the failures to the golden set.** The suite compounds in value.
6. **Re-run and compare with a paired test.** Confirm the fix did not break another slice.

Teams that skip this step build elaborate eval infrastructure and still do not know why quality is bad. The data is the strategy.

---

## Worked Example: RAG Release Gate

**Setup.** 800-case golden set, 5 slices (billing, technical, policy, account, adversarial), rubric judge calibrated at κ = 0.74.

**Baseline (prod).**

| Slice | n | Correct | 95% CI |
|---|---:|---:|---|
| Billing | 200 | 84% | ±5.1 |
| Technical | 200 | 78% | ±5.7 |
| Policy | 160 | 88% | ±5.0 |
| Account | 160 | 81% | ±6.1 |
| Adversarial | 80 | 91% | ±6.3 |
| **Overall** | **800** | **83.4%** | **±2.6** |

**Candidate.** Overall 85.1% (+1.7 pp), but the paired bootstrap shows the gain is concentrated in Technical (+6 pp) while Policy dropped 3 pp (within noise individually, but consistent across 12 flipped cases).

**Decision:** ship the retrieval change for Technical, keep the old prompt for Policy, and add the 12 flipped Policy cases to the suite. The aggregate looked like a win; the slices found the regression.

---

## Anti-Patterns

1. **One number.** "Our score is 87" hides which 13% fail and whether they matter.
2. **Judge without calibration.** An uncalibrated judge is an opinion with an API bill.
3. **Testing on the prompt examples.** Measures memorization; inflates confidence.
4. **No negative cases.** The system looks great until it confidently answers something it should refuse.
5. **Ignoring variance.** Temperature > 0 means one run is one sample. Report pass@k or pass^k.
6. **Eval set frozen for a year.** Production distribution moves; the suite must move with it.
7. **Optimizing the metric, not the task.** A judge can be gamed by formatting. Keep human review in the loop.
8. **Evals as a separate team's problem.** The product team owns the suite; the platform team owns the runner.
9. **No cost/latency in the gate.** A quality win that doubles p95 or triples cost is a product regression.
10. **Blocking on a noisy gate.** A gate with ±8 pp resolution and a 2 pp threshold will flake. Match the threshold to the resolution.

---

## FAANG Interview Callout

> **"How do you know your LLM feature is good enough to ship?"**
>
> "I define the task and the failure cost first, then build a stratified golden set of 500–1,000 real cases with a 20% holdout. Hard constraints — schema, citations, safety — are programmatic tests. Open-ended quality is a rubric judge calibrated against 300 human labels, and I only let it gate if Cohen's κ is at least 0.7. I report pass rate with confidence intervals and slices, not a single score. The release gate requires no significant regression on any primary slice and no safety violations; if a suite didn't run or the judge drifted, the gate fails closed. After launch, I sample production traces, grade them, and feed failures back into the set. The suite is the product's quality memory."

> **"Your eval improved 2 points. Ship it?"**
>
> "Not yet. On a 200-case suite, the 95% interval is roughly ±7 points, so 2 points is noise. I would run both variants on the same cases and use a paired bootstrap or McNemar's test — that is much tighter because it controls for case difficulty. I would also check whether the gain is concentrated in one slice and whether a different slice regressed. If the paired CI excludes zero and no slice regresses beyond its own interval, then I would canary it and watch online metrics."

> **"How do you evaluate an agent?"**
>
> "For an agent, the unit of evaluation is the task, not the response. I run it in a sandboxed replica of the environment and grade end state — did the database end up correct, did the file change, did the test pass — plus a side-effect audit for actions it should not have taken. I track task success, steps, tool error rate, cost, and loop rate. I include prompt-injection tasks where a malicious document tries to redirect the agent. And I measure pass^k, not just pass@k, because a user does not get ten attempts."

---

## Related

- [LLM evaluation platform HLD](../../HLD/designs/llm-evaluation-platform.md) — how to run this at frontier-lab scale
- [Observability and tracing](03-llm-observability-and-tracing.md) — where eval data comes from
- [Guardrails and AI security](04-guardrails-and-ai-security.md) — the safety slice of the suite
- [AI engineering stack](01-ai-engineering-stack.md) — where evals sit in the architecture

# HLD: LLM Evaluation Platform (Pre-release Evals + Production Safety Monitoring)

**Design target:** Principal bar, Anthropic / OpenAI / Google DeepMind / Meta AI
**Scale:** 500 model checkpoints/week evaluated on 2,000 suites (≈20M graded samples/week); production monitoring of 1B+ responses/day
**Framework:** RESHADED
**Scope:** Running benchmark, capability and safety evals against model checkpoints, and sampling-based monitoring of production traffic. Not model training.

> **Key insight.** An eval platform is a **batch inference + grading pipeline whose output is a decision** (ship, block, investigate). The principal-level concerns are reproducibility, cost per eval, grader trustworthiness and making the right number visible to the right person before a release.

---

## 1. Requirements

### Functional
| # | Requirement |
|---|---|
| F1 | Register eval suites: dataset + prompt template + sampling params + grader (exact match, unit tests, rubric model-grader, human) |
| F2 | Trigger evals on a checkpoint: manually, on every training checkpoint, or as a release gate |
| F3 | Agentic evals: multi-turn tasks in sandboxes (coding, browsing) graded by tests or rubric |
| F4 | Results: per-suite scores with confidence intervals, diffs vs baseline, drill-down to individual transcripts |
| F5 | Release gates: a model cannot be promoted if a required safety or capability threshold fails |
| F6 | Production monitoring: sample live traffic, run safety classifiers and rubric graders, alert on drift |
| F7 | Human review queue for disagreements and borderline safety cases |

### Non-functional
| Property | Target |
|---|---|
| Reproducibility | Same checkpoint + suite version + seed → identical prompts; graded results within CI |
| Turnaround | Release-gate suite set completes in < 6 h; quick "smoke" set in < 30 min |
| Cost | Eval inference < 5% of total inference fleet; uses preemptible/off-peak capacity |
| Integrity | Eval datasets never leak into training data (contamination controls) |
| Access control | Dangerous-capability eval data and transcripts restricted to cleared staff |

---

## 2. Estimation

**Pre-release.** 500 checkpoints/week × a mean of 40K samples per checkpoint (most checkpoints run a smoke set; release candidates run everything) = **20M samples/week**.
- Mean 1.5K input + 500 output tokens → 20M × 2K = **40B tokens/week** of eval inference ≈ 66K tokens/s sustained. On a fleet doing ~2K output tokens/s per GPU with batching, that is roughly **50–150 GPUs** of steady capacity. Agentic evals need 10–50× the tokens per sample and dominate cost.
- Model-graded rubrics roughly double the inference: another ~40B tokens/week on a grader model.

**Production monitoring.** 1B responses/day, sampled at 0.5% for rubric grading = 5M/day ≈ **58/s**. Lightweight safety classifiers on 100% = 11.6K/s, on small models co-located with serving.

**Storage.** Transcripts: 20M/week × 10 KB = 200 GB/week pre-release; agentic transcripts with tool I/O ≈ 100 KB each. Keep everything (≈ 20 TB/year). It is cheap relative to the cost of re-running.

---

## 3. Storage

| Data | Store | Why |
|---|---|---|
| Suite registry (versioned definitions) | Git + metadata DB | Code review on eval changes; suite version pinned per run |
| Datasets | Object storage, content-hashed, access-tiered | Immutability; hash proves which data a score came from |
| Run state | Postgres | Run → shard → sample state machine |
| Transcripts and grades | Columnar (Parquet on object store) + query engine (BigQuery/Trino) | Slice by suite, checkpoint, category, grader |
| Aggregates / dashboards | OLAP (ClickHouse) | Sub-second diff views across checkpoints |
| Contamination index | n-gram / MinHash index over training corpus | Check eval items against training data |

---

## 4. High-level design

```mermaid
flowchart LR
    TR[Training pipeline<br/>new checkpoint] -->|event| ORC
    U[Researcher / Release manager] --> API[Eval API + UI]
    API --> ORC[Eval Orchestrator]
    REG[(Suite Registry<br/>versioned)] --> ORC
    ORC --> Q[Work Queue<br/>sharded by suite × checkpoint]
    Q --> GEN[Generation Workers]
    GEN --> INF[Batch Inference<br/>preemptible GPUs]
    GEN --> SBX[Sandbox Fleet<br/>agentic evals]
    GEN --> GR[Grading Workers]
    GR --> GINF[Grader Models]
    GR --> HUM[Human Review Queue]
    GR --> TS[(Transcripts + Grades)]
    TS --> AGG[Aggregator<br/>scores + CIs + diffs]
    AGG --> OLAP[(OLAP)]
    AGG --> GATE[Release Gate Service]
    GATE --> REL[Model Registry / Deploy]
    PROD[Production traffic] -->|sampled| MON[Monitoring Pipeline]
    MON --> GR
    MON --> ALERT[Alerts / Incident]
```

**Flow:** checkpoint event → orchestrator resolves which suites apply (policy: every checkpoint gets smoke, release candidates get the full gate set) → expands into shards of about 500 samples → generation workers call batch inference (or run an agent in a sandbox) → grading workers apply the suite's grader → aggregator computes scores and confidence intervals and compares against baseline → gate service evaluates thresholds.

---

## 5. APIs

```http
POST /v1/eval-runs
{ "checkpoint": "ckpt_2026_12_01_step_480k", "suites": ["release-gate-v14"],
  "baseline": "prod_current", "priority": "release" }
→ 202 { "run_id": "run_..." }

GET /v1/eval-runs/{id}
→ { "status": "grading", "progress": 0.72,
    "results": [{"suite": "swe-tasks-v3", "score": 0.614, "ci95": [0.598, 0.630],
                 "baseline": 0.587, "delta_significant": true}] }

GET /v1/eval-runs/{id}/samples?suite=...&grade=fail&limit=50   (transcript drill-down)
POST /v1/gates/{model}:evaluate → { "pass": false, "blocking": ["bio-uplift-v6 above threshold"] }
```

---

## 6. Deep dives

### 6.1 Reproducibility
- Pin everything in the run record: suite version (git SHA), dataset hash, prompt template, sampling params, grader model + version, seed.
- Temperature > 0 evals report **pass@k and a confidence interval**, never a single number. Bootstrap CIs over samples; for paired comparisons on the same items, use a paired test. It has much tighter intervals than comparing two independent means.
- Grader drift is a silent killer: when the grader model changes, re-grade a frozen calibration set and refuse to compare scores across grader versions without a bridge run.

### 6.2 Grader trust
| Grader | Cost | Reliability | Use for |
|---|---|---|---|
| Exact / programmatic (regex, unit tests) | ~0 | High where applicable | Math, code, structured output |
| Model-graded rubric | ~1× generation cost | Medium; biased toward verbosity and its own style | Open-ended quality, refusals, helpfulness |
| Human | $1–20/sample | High but noisy, slow | Calibration sets, safety-critical borderline cases |

Process: every model-graded suite has a human-labelled calibration set of 300–1,000 items. Track grader–human agreement (Cohen's κ). Below threshold, the suite's results show "untrusted" in the UI and cannot gate a release.

### 6.3 Release gates (the safety-critical path)
- Gates are **policy as code**, reviewed like production config: `suite`, `metric`, `threshold`, `direction`, `required_for: [external_release]`.
- Two failure classes are treated differently. A **capability regression** blocks, with an override by an accountable owner and a written rationale. A **dangerous-capability threshold** crossing blocks with no self-serve override and escalates to the safety review process. This mirrors the idea of capability thresholds that trigger stronger safeguards in frontier-lab scaling policies.
- Gates fail closed: if a required suite did not run or its grader is untrusted, the gate fails.

### 6.4 Cost and scheduling
- Eval inference runs on **preemptible / off-peak capacity** with shard-level checkpointing, so a preempted shard re-runs only its 500 samples.
- Priority classes: release gate > nightly training checkpoints > ad hoc research. A release run can preempt research runs.
- Prompt caching across samples that share a long few-shot prefix cuts input cost by 50–90% on many suites.
- Agentic evals dominate cost. Cap steps per task, reuse sandbox snapshots of the task's start state, and run a 10% subset on every checkpoint with the full set on release candidates.

### 6.5 Contamination
- Before a suite is admitted, MinHash its items against the training corpus index and flag near-duplicates.
- Maintain held-out private suites that never touch the network or shared storage readable by training jobs.
- Watch for suspicious jumps: a large gain on one public benchmark with no movement on its private twin is a contamination signal.

### 6.6 Production monitoring
- **Stage 1:** fast safety classifiers on 100% of traffic, co-located with serving (< 20 ms).
- **Stage 2:** stratified sampling (by product surface, language, flagged-by-classifier) at 0.5% → rubric graders.
- **Stage 3:** humans review a sample of disagreements and all high-severity flags.
- Alerting on **rates**, not single events: for example, the refusal rate on a benign set moves more than 3σ day over day, or the high-severity flag rate per 1M responses doubles. Each alert links to example transcripts.

---

## 7. Bottlenecks and failure modes

| Failure | Impact | Mitigation |
|---|---|---|
| Inference capacity contention with production | Release evals late | Dedicated floor capacity for release-gate class; preempt research runs |
| Grader model outage or version change | All model-graded suites stall or drift | Pin grader version; queue and retry; bridge runs on change |
| Bad suite pushed (bug in template) | Wrong scores, wrong decision | Suites are code-reviewed; canary run on the current prod model must reproduce its known score before the suite can gate |
| Partial run (shards lost) | Biased score | Score only on complete shards; show coverage %; gates require 100% coverage |
| Data leak of dangerous-capability transcripts | Severe | Separate access tier, encryption, audited access, no export |
| Silent contamination | Inflated scores, wrong release call | Contamination index; private twins; jump detection |

**Consistency choice.** Run state and gate decisions are **strongly consistent**, because a release decision must reflect exactly one complete set of results. Dashboards and aggregates are **eventually consistent** (seconds).

---

## 8. Distinctive features
- **Diff-first UI:** researchers see "what changed vs baseline, which items flipped" rather than absolute scores, with one click to transcripts of flipped items.
- **Eval-as-code reviews:** a PR that changes a suite shows the score impact on the last 3 production models before merge.
- **Same pipeline for pre-release and production:** one grader library, so a regression found in production can be turned into a suite in minutes.

---

## 9. Follow-up interviewer questions
1. *"Two checkpoints differ by 0.8 points on a 2,000-item suite. Is that real?"* Use a paired bootstrap on per-item results. With 2,000 items the paired CI is often ±0.5–1.0 points, so possibly not. Report the CI and items flipped in each direction, and check for a single flaky category.
2. *"Your model grader prefers your own model's style. How do you detect and fix it?"* Compare grader–human agreement split by which model produced the response. Use a different grader family, position/verbosity-swapped prompts, and pairwise comparisons over absolute scores.
3. *"How would you design evals for an agent that can take real-world actions?"* Sandboxed replicas of the environment, state-based grading (did the database end up correct?) plus a side-effect audit (did it do anything it shouldn't have?), and red-team suites for prompt injection. Ties to [`agent-execution-platform.md`](agent-execution-platform.md).

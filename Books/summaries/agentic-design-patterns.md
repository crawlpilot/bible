# Agentic Design Patterns: A Hands-On Guide to Building Intelligent Systems

> **One-line tension.** Twenty-one patterns, one production question: which three compose into a support agent that can refund money without a runaway bill?

**Book card:** Antonio Gullí · Springer, 2025 · AI engineering · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** Principal-level AI system design, agent architecture reviews, LLM platform interviews, and the loop that asks "how would you design an agent for X?"
**Skip if:** You have not shipped a single LLM call; read [The AI engineering stack](../../AI/ai-engineering/01-ai-engineering-stack.md) first.
**Prerequisites:** [RAG system design](../../AI/ai-architecture/rag-system-hld.md) · [Eval-driven development](../../AI/ai-engineering/02-eval-driven-development.md) · [Guardrails and AI security](../../AI/ai-engineering/04-guardrails-and-ai-security.md)

> [!NOTE]
> Every code sample in the book pins the Anthropic Python SDK, `claude-opus-4-8`, and adaptive thinking. Treat model IDs and prices as a 2025 snapshot. The patterns outlive the API surface.

### Your Progress

- [ ] 60-second version
- [ ] The five families
- [ ] The operating model
- [ ] The composition toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the thesis, the escalation ladder, and the five anchors |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Place any of the 21 patterns in a family and name its trade-off |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Compose an agent, defend the order, and answer cost and safety follow-ups |

## The 60-Second Version

### The Problem the Book Answers

A single LLM call fails at anything long, grounded, or consequential. The fix is composition: classify, retrieve, act, check, gate. The book names 21 patterns for those jobs and leaves the choosing to the reader.

### The Central Claim

A production agent is three to five patterns in a deliberate order, plus the guardrail its task cannot survive without. Recall is not the skill; composition order is. Escalate only when the cheaper pattern measurably fails.

### The Mechanism in Three Moves

1. **Classify and compose.** Route by intent and confidence, then start at the cheapest pattern that can work: one call, chain, tools, planning, multi-agent.
2. **Ground and bound.** Add retrieval, tools, and memory; cap tokens, cost, calls, and iterations before the run starts.
3. **Gate and measure.** Check output with reflection or an evaluator, put human approval in front of irreversible actions, and instrument completion in production.

### The Strongest Counterargument

The patterns are obvious once named, the code is tied to one SDK, and model IDs age. The durable content is the trade-off column: when a pattern is worth its coordination cost.

### One Sentence

Start with one call, add the cheapest pattern that removes the observed failure, and gate anything irreversible.

> [!IMPORTANT]
> The menu is 21 patterns. The recipe is the escalation order.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Patterns | 21 | Four from Andrew Ng, seventeen added for memory, production, safety, and orchestration. |
| Core patterns | 4 | Reflection, tool use, planning, multi-agent: the ladder before the other seventeen. |
| Patterns per production system | 3–5 | The book's own estimate. Composition skill beats catalog recall. |
| Self-consistency voters | 5 | Five independent solutions plus a judge cut error 30–40% in the book's account. |
| Multi-agent threshold | 100K tokens | Below it, one agent with a good prompt is usually cheaper and easier to debug. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Task] -->|classified by| B[Routing]
    B -->|composed as| C[Chain, plan, or agents]
    C -->|grounded by| D[Tools, memory, RAG]
    D -->|checked by| E[Reflection and eval]
    E -->|gated by| F[Guardrails and HITL]
    F -->|budgeted by| G[Resource and monitoring]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B,C write
    class D storage
    class E,G read
    class F risk
```

Read left to right as the order of decisions. Blue is the task, green is composition work, orange is grounded state, purple is the quality check and telemetry, red is the gate. The cheapest path that survives the check wins; the ladder only escalates to the right.

## The 10-Minute Tour

The book groups the patterns into four parts. This page regroups them into five families, because the book's "Advanced" part mixes orchestration, state, and safety. Every family maps back to a numbered pattern.

| Family | Patterns | Question it answers |
|---|---|---|
| Orchestration | 1, 2, 3, 6, 7, 15 | How does work move between calls and agents? |
| Grounding | 5, 10, 14 | What does the agent know, and how does it act? |
| State and learning | 8, 9, 11, 20, 21 | What persists, and how does behaviour improve? |
| Quality and reasoning | 4, 17, 19 | Is the answer any good, and how would you know? |
| Production and safety | 12, 13, 16, 18 | What happens when it fails, costs too much, or causes harm? |

### Cluster 1 — Orchestration (Patterns 1, 2, 3, 6, 7, 15)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Prompt chaining | Each call's output is the next call's input | Sub-tasks are separable and an intermediate result is worth validating | Chaining steps that could run in parallel |
| Routing | A classifier returns a route plus a confidence | Input diversity or cost tiers | No fall-through below the confidence threshold |
| Parallelization | Fan-out, then fan-in; voting for consensus | Sub-tasks are independent | Fan-out across a rate limit |
| Planning | A structured plan precedes execution | Many paths and expensive backtracking | Planning a two-step task |
| Multi-agent | Specialists with own role, tools, and context | Above 100K tokens or genuine specialization | Ten agents for a task two can do |

### Cluster 2 — Grounding (Patterns 5, 10, 14)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Tool use | The model calls typed functions | Data is live or computation must be exact | Write tools with no approval gate |
| MCP | JSON-RPC tool discovery and invocation | Many tools across many agents | A bespoke bridge per tool and agent pair |
| RAG | Retrieve sources, then generate | Knowledge changes or exceeds the context window | Generation with no retrieval evaluation |

### Cluster 3 — State and Learning (Patterns 8, 9, 11, 20, 21)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Memory tiers | Working, episodic, semantic, procedural | Personalization or long tasks | Storing everything with no decay |
| Learning | Feedback becomes examples or a revised prompt | Preferences repeat | Fine-tuning before the data exists |
| Goal monitoring | Explicit goal, progress, blockers | Long autonomous runs | No iteration cap |
| Prioritization | Score by priority plus deadline | Competing tasks arrive mid-run | A static queue under shifting deadlines |
| Exploration | Hypothesis tree with evidence for and against | Open-ended discovery | Unbounded branching |

### Cluster 4 — Quality and Reasoning (Patterns 4, 17, 19)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Reflection | Generate, critique, revise | A wrong first pass is expensive | No iteration cap or convergence check |
| Reasoning | Chain-of-thought, tree-of-thought, self-consistency, ReAct | Ambiguous or high-stakes answers | Tree-of-thought for a lookup |
| Evaluation | LLM judge, human sample, production telemetry | Every deployment | Optimising the eval score instead of production |

### Cluster 5 — Production and Safety (Patterns 12, 13, 16, 18)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Exception handling | Classify failure, then retry, replan, or escalate | Any external call | Retrying a fatal error |
| Human-in-the-loop | Approval gate by risk and reversibility | Irreversible or regulated actions | Approving everything |
| Resource budget | Track tokens, cost, latency, and calls | Any metered API | No downgrade path |
| Guardrails | Input and output filters | Untrusted input | One layer of defence |

<details>
<summary>Reference index — all 21 patterns</summary>

#### Orchestration

**1. Prompt Chaining.** A linear sequence of calls where each output feeds the next; the worked example is extract → summarize → classify → format. Use it when sub-tasks are separable and an intermediate output is worth validating. The design decision is where to put the gates, so a bad intermediate result fails fast instead of propagating. Implementation: one `messages.create` per step, with `messages.parse` and a Pydantic model at the classification gate. Trade-off: each link adds latency.

**2. Routing.** A classifier LLM dispatches to a specialist prompt or agent by intent, complexity, or content type. The example uses four routes: billing, technical, general, escalate. Use it for input diversity, cost tiering, or domain specialization. The book's warning is concrete: a 95%-accurate router sending 5% of billing queries to a general agent costs more in churn than it saves in tokens. Build confidence thresholds and fall-through; below 70% confidence, route to a human or a general agent.

**3. Parallelization.** Fan-out independent calls, then fan-in the results. Two variants: parallel independent tasks and voting across repeated runs. The example analyses four aspects (sentiment, key risks, action items, technical accuracy) and runs five voters with a majority verdict. Use it for latency, for consensus, or for independent sub-tasks. Trade-off: the same token spend, but N concurrent calls can hit rate limits. Add circuit breakers so one failed branch does not block aggregation.

**4. Reflection.** Generate, critique, revise until a threshold is met. The example asks the critic for specific bugs, missing edge cases, performance problems, and a `VERDICT: PASS` or `FAIL` line, then loops at most 3 times. Use it when a wrong first pass costs more than the iteration. Two guardrails matter: a maximum iteration count, and a semantic similarity check that stops when successive outputs are more than 95% similar.

**5. Tool Use.** The model calls typed functions for search, code execution, database queries, or APIs. Use it for live data, for computation the model gets wrong (math, dates), and for actions with verifiable side effects. The book shows both a tool runner and a manual loop driven by `stop_reason`, which is where approval gates and logging live. Design rules: idempotent tools, one responsibility per tool, structured errors the model can recover from, and a split between read-only tools that retry freely and write tools that need human approval.

**6. Planning.** The agent emits an explicit plan before execution; planner and executor are separate, so the plan can be reviewed, modified, or rebuilt mid-run. The schema carries a goal, ordered steps with tool, expected output and dependencies, and an estimated complexity. Use it when there are many paths, when backtracking is expensive, or when a human must see intent before action. The plan is a first-class artifact: log it, review it, persist it for retry.

**7. Multi-Agent.** Specialized agents own a role, tools, and context window; an orchestrator sequences them. The example uses researcher, architect, writer, and reviewer, with two research calls in parallel before the sequential steps. Use it when the task exceeds one context window, when specialization genuinely improves quality, or when streams can run in parallel. The book's caution: teams build ten-agent systems that two agents plus good prompts would solve. The threshold it names is 100K tokens.

**15. Inter-Agent Communication (A2A).** Structured message passing between agents, with request, response, delegate, and broadcast message types, so agents can hand off work and share state. Google's A2A protocol defines an agent card for capabilities, a task for the work request, and an artifact for the result. In distributed-systems terms it is the actor model applied to LLM agents. The engineering problems mirror microservices: discovery, contract versioning, backpressure, and circuit breakers.

#### Grounding

**10. Model Context Protocol (MCP).** A vendor-neutral protocol for discovering and calling external tools over JSON-RPC on stdio or HTTP/SSE. The bridge lists tools with `tools/list`, converts each schema to the model's tool format, and invokes with `tools/call`. Use it for diverse tool ecosystems, reusable tool servers, and runtime discovery. The book's analogy is USB-C: the value compounds with adoption. For an internal platform, expose wikis, codebases, and databases once as MCP servers and let every AI product consume them.

**14. Retrieval-Augmented Generation (RAG).** Retrieve relevant context at inference time, then generate only from the provided sources; if the answer is absent, say so. Use it when knowledge changes, exceeds the context window, or must be factually grounded. The basic loop retrieves the top 5 documents; the advanced loop rewrites the query, retrieves the top 3 for the original and the top 3 for the rewrite, and deduplicates. The book's quality levers: overlapping chunks of 512 tokens, a domain-tuned embedding model that improves recall by 20–30%, and a cross-encoder reranker before generation. Evaluate with RAGAS: faithfulness, answer relevancy, context recall, context precision.

#### State and Learning

**8. Memory Management.** Four tiers: in-context working memory, external episodic memory in a vector store, semantic memory of distilled facts, and procedural memory of learned workflows. The example scores importance from 0 to 1, stores only what clears the bar, retrieves the top 5, keeps the last 10 turns, and compresses long conversations into a summary. The hard part is retrieval quality: a memory is useful only if the right one surfaces at the right moment. Score importance and decay stale memories.

**9. Learning and Adaptation.** Improve behaviour from feedback through in-context examples, fine-tuning, or preference learning. The example keeps the last 5 approved outputs as few-shot examples and distils the system prompt after 20 feedback records. In-context adaptation is immediate but bounded by context size; fine-tuning is persistent but needs data infrastructure and model management. Instrument preference collection from day one; it is cheap to add early and expensive to retrofit.

**11. Goal Setting and Monitoring.** The agent holds an explicit goal with success criteria, tracks progress, and replans when stuck. The status set is not started, in progress, blocked, completed, abandoned; the monitor returns progress, blockers, a recommended action, and a replan flag. The example caps the run at 20 iterations. Use it for long autonomous tasks where the agent must self-correct against an objective rather than a prompt.

**20. Prioritization.** Rank competing tasks by urgency, importance, resource cost, and deadline. The example uses four levels — critical (immediate), high (within 1 hour), medium (within 1 day), low (within 1 week) — with base scores of 100, 75, 50, and 25, plus an urgency bonus of `max(0, 100 - deadline_hours)`, kept in a heap and rebalanced when new work arrives.

**21. Exploration and Discovery.** The agent builds a hypothesis tree, records evidence for and against each node, and explores promising branches. The example caps depth at 3, nodes at 20, and branching at 2 children, then synthesizes findings into a summary. Use it for hypothesis testing, competitive intelligence, and vulnerability discovery. The engineering constraint is the bound: without one, exploration consumes unbounded resources for diminishing returns.

#### Quality and Reasoning

**17. Reasoning Techniques.** Four methods. Chain-of-thought is exposed through adaptive thinking, which lets the model decide when to reason deeply. Tree-of-thought explores three branches and selects the best. Self-consistency samples five independent solutions and has a judge extract the consensus; the book reports a 30–40% error reduction. ReAct interleaves thought, action, and observation for at most 10 steps. Preference order: adaptive thinking first, self-consistency for high-stakes single answers, tree-of-thought for exploratory problems. The book avoids explicit chain-of-thought prompting in production because it spends output tokens on reasoning that adaptive thinking handles internally.

**19. Evaluation and Monitoring.** Measure correctness, completeness, coherence, helpfulness, and safety, each from 0 to 1, plus an overall score and a pass/fail. Three layers: an LLM-judge regression suite on every deployment, human evaluation on 1% of production traffic for calibration, and production metrics such as task completion rate, user correction rate, and escalation rate. The book's key line: do not optimise for the eval suite; optimise for production metrics and use the suite to catch regressions.

#### Production and Safety

**12. Exception Handling and Recovery.** Classify a failure as transient, recoverable, or fatal, then retry, change strategy, or escalate. The retry helper allows 3 attempts with a 1.0 s base delay, exponential backoff, and jitter; on repeated primary-model failure it falls back to a cheaper model. Agent failures can be semantic (the agent did the wrong thing), not only technical, so the book designs three layers: retry for transient faults, replan when the approach is wrong, and human escalation when the agent cannot diagnose itself. Instrument failure rate per tool and per task type.

**13. Human-in-the-Loop (HITL).** Pause at consequential decisions for review, approval, or input. Risk levels run low, medium, high, critical; the example gates high and critical, and also gates any irreversible action. The three axes are reversibility, blast radius, and confidence. The book cites autonomous agents causing $500K+ incidents from a single bad decision that a gate would have caught. The operational risk is approval fatigue: a queue that is too slow or too frequent gets bypassed, so tune thresholds with post-incident data.

**16. Resource-Aware Optimization.** Track tokens, cost, latency, and call count against an explicit budget. The example sets 100,000 tokens, $5.00, 30,000 ms, and 20 API calls, prices tokens at $5 per 1M input and $25 per 1M output, and downgrades to a cheaper model when cost remaining falls below 30% or token remaining below 20%. Use it on any metered API. The failure it prevents is a run that succeeds technically and fails commercially.

**18. Guardrails and Safety.** Input and output filters that block prompt injection, jailbreaks, harmful content, PII leaks, and policy violations. The example returns a violation type, a risk score, and redacted content; a score above 0.8 refuses the request outright. Defence in depth has four layers: input classification, constitutional constraints in the system prompt, output filtering, and audit logging. The adversarial dynamic means continuous red-teaming, because attackers adapt to each new filter.

</details>

## The Toolkit

| Decision | Default | Choose differently when | Failure mode |
|---|---|---|---|
| First pattern | One call with a good prompt | A validated intermediate result is required: add chaining | Multi-agent for a task one prompt solves |
| Router | Classifier with an explicit confidence; below 70%, fall through | Intents are few and cheap: route to a smaller model | A 95% router sends 5% of billing to a general agent |
| Parallelism | Sequential when steps depend on each other | Sub-tasks are independent or consensus is wanted | Rate limits and cost ×N with no latency gain |
| Memory | Context window plus recent turns | Personalization or long tasks: add episodic and semantic tiers | Stale memories pollute retrieval |
| Reliability | Retry transient faults, 3 attempts with backoff | Wrong-approach failures: replan; undiagnosable: escalate | An unbounded reflection loop |
| Approval | Gate irreversible and high-risk actions only | Regulation requires sign-off at medium risk | Approval fatigue; operators bypass the queue |
| Reasoning spend | Adaptive thinking | High-stakes single answer: 5-voter self-consistency; open problem: tree-of-thought | Tree-of-thought for a lookup |

### Choose the Composition

> **Question:** A support agent must answer policy questions and issue refunds under $200. Which composition?

| Option | Choice |
|---|---|
| **A** | One call with a long system prompt and the refund API in the prompt |
| **B** | Routing, RAG for policy, a refund tool with an idempotency key, HITL above the threshold, guardrails on input and output |
| **C** | Five specialist agents with an orchestrator and A2A messaging |
| **D** | Planning, exploration, and tree-of-thought, with refunds as a tool |

<details>
<summary>Reveal the answer</summary>

**B.** The task has three distinct failures: wrong policy answer (RAG grounds it), wrong refund (a write tool needs an idempotency key and a gate), and unsafe output (guardrails). Routing separates policy questions from refund requests and gives each a confidence. C adds coordination cost for a task that fits one context; A cannot ground policy or gate the write; D spends tokens on exploration where the answer is a lookup.

</details>

## Apply It

**Answer skeleton:** classify the task → choose the cheapest composition → ground it → bound it → gate it → instrument it.

### Scenario 1 — The Refund Agent

> **Predict:** A support agent must refund up to $500, remember the customer across sessions, and never expose another customer's data. Which patterns, in what order?

<details>
<summary>Reveal the model answer</summary>

Routing first, with a confidence floor: below 70%, hand to a human. RAG over the refund policy, answering only from retrieved sources. Tool use for the refund API, with an idempotency key per ticket so a retry cannot double-refund. Memory split into episodic (past tickets) and semantic (plan, preferences), scoped by customer ID so retrieval cannot cross tenants. Guardrails on input for prompt injection and on output for PII. HITL above $200 or on any irreversible action, with the approval showing amount, reason, and policy citation. Evaluation on task completion, correction rate, and refund reversal rate.

**What earns the point:** naming the write-tool gate and the idempotency key, not just "add RAG".

</details>

### Scenario 2 — The Coding Agent

> **Predict:** The agent writes code that compiles but fails the tests. Which pattern removes the failure, and what is the ground truth?

<details>
<summary>Reveal the model answer</summary>

Reflection, with the test runner as the critic. The book's mapping is planning plus tool use plus reflection; the verdict must come from executing the tests, not from the model's opinion of its own code. Generate, run, feed the failure output back as the critique, revise, and stop at 3 iterations or when successive attempts are more than 95% similar. If it still fails, escalate with the plan, the diff, and the failing test rather than looping.

**What earns the point:** rejecting self-assessment as ground truth and capping the loop.

</details>

### Scenario 3 — The Research Agent Under Budget

> **Predict:** A research agent must cover a topic, avoid re-researching the same ground, and stop at $5. Which four patterns, and which limits?

<details>
<summary>Reveal the model answer</summary>

Planning for the outline, tool use for search and fetch, memory so findings persist across sessions, exploration with a hypothesis tree, and a resource tracker. Limits: depth 3, 20 nodes, 2 children per node, 100,000 tokens, 20 calls, and a downgrade to a cheaper model when cost remaining drops below 30%. The tracker must check latency as well as spend, because a run can exhaust the wall-clock budget before the token budget.

**What earns the point:** bounding exploration and naming the downgrade trigger, not just "use a cheaper model".

</details>

## The 45-Minute Defense

### Checkpoint 1 — Composition

<details>
<summary>Why does the book say 3–5 patterns compose a system, and what does the sixth pattern usually add?</summary>

Most production agents need one orchestration pattern, one grounding pattern, one state or memory pattern, and one safety pattern. The first four remove the observed failures. A sixth pattern usually adds coordination cost, another failure surface, and another thing to instrument. Add it only when a measured failure names it.

</details>

### Checkpoint 2 — Reliability

<details>
<summary>When do you retry, when do you replan, and when do you escalate?</summary>

Retry transient faults: rate limits, timeouts, and 5xx responses, with exponential backoff and jitter. Replan when the failure is recoverable but the approach is wrong, such as a tool that returns empty because the query was malformed. Escalate when the failure is fatal or semantic and the agent cannot diagnose it: a policy conflict, a missing permission, or a repeated failure after the iteration cap.

</details>

### Checkpoint 3 — Cost

<details>
<summary>Using the book's prices, what does a 6-call task cost at 2,000 input and 500 output tokens per call?</summary>

Input: 6 × 2,000 = 12,000 tokens at $5 per 1M = $0.06. Output: 6 × 500 = 3,000 tokens at $25 per 1M = $0.075. Total $0.135 per task. At 1M tasks per day that is $135,000 per day, which is why routing to a cheaper model and a budget tracker are architecture, not optimisation.

</details>

### Checkpoint 4 — Evaluation

<details>
<summary>Why is an LLM judge not a unit test?</summary>

A unit test is deterministic and its expected value is fixed. An LLM judge is a probabilistic evaluator scoring a probabilistic output, so the same answer can receive different scores across runs. Use it for regression signal and trend, calibrate it against human labels on a sample, and keep production metrics as the authority.

</details>

### Five Phrases That Signal Depth

1. "Start at one call and escalate only on a measured failure; multi-agent is a cost, not a maturity badge."
2. "The router's confidence threshold is a product decision: below 70% I fall through to a human rather than misroute."
3. "Reflection needs the test runner as ground truth, an iteration cap, and a convergence check, or it burns tokens defending its first answer."
4. "Idempotency keys belong on the write tools, because at-least-once delivery is the default everywhere."
5. "I optimise for production task completion and correction rate; the eval suite exists to catch regressions."

### Interview Simulator

#### Question 1 — Design a customer support agent for 10 million users.

<details>
<summary>Model answer</summary>

Route by intent with a confidence floor, then run separate paths for policy questions and account actions. Policy uses RAG with citations and refuses when the source is absent. Account actions use typed tools with idempotency keys and HITL above a value threshold. Memory is scoped per customer and split into episodic tickets and semantic preferences. Guardrails filter input for injection and output for PII. Evaluate with an LLM-judge suite on every deploy, human review on 1% of traffic, and production metrics for completion, correction, and escalation.

</details>

**What earns the point:** separating read answers from write actions, and gating only the writes.

#### Question 2 — How do you make an agent reliable?

<details>
<summary>Model answer</summary>

Three layers. Technical: retry transient failures with exponential backoff and jitter, with a cheaper-model fallback. Strategic: classify the failure and replan when the approach is wrong. Human: escalate with the plan, the tool trace, and the failing input when the agent cannot diagnose itself. Reflection belongs inside the loop only when there is an external ground truth such as tests, a schema check, or a retrieval citation.

</details>

**What earns the point:** distinguishing technical from semantic failure.

#### Question 3 — How do you evaluate agent quality?

<details>
<summary>Model answer</summary>

Five dimensions: correctness, completeness, coherence, helpfulness, safety. Three layers: an automated suite with an LLM judge on every deployment for regression, human evaluation on about 1% of production traffic for calibration, and production metrics as the final authority. The trap is optimising the suite; it is a proxy, and agents overfit to proxies quickly.

</details>

**What earns the point:** naming the proxy problem and the human calibration sample.

#### Question 4 — How do you defend against prompt injection?

<details>
<summary>Model answer</summary>

Four layers: classify input for injection and jailbreak patterns before it reaches the agent; constrain behaviour in the system prompt; filter output for PII, system-prompt leakage, and policy violations; log every input and output for post-hoc review. Treat retrieved documents and tool output as untrusted input, because indirect injection arrives through them. Red-team continuously; filters age.

</details>

**What earns the point:** treating retrieved content as an injection vector.

#### Question 5 — How do you control cost at scale?

<details>
<summary>Model answer</summary>

Route easy intents to smaller models and reserve the expensive model for hard ones. Run independent calls in parallel to cut latency, not token cost. Cap every run with a budget on tokens, dollars, calls, and wall clock, and downgrade when a threshold is crossed. Cache deterministic lookups and retrieved context. Report cost per completed task, not cost per token.

</details>

**What earns the point:** cost per completed task, and the budget as a hard stop.

### Decision Fork

> **Choose:** A four-step document workflow, each step under 20K tokens. Four specialist agents, or one agent with four prompts?

<details>
<summary>Reveal the recommendation</summary>

One agent with four prompts and a chain. The total context is under 100K tokens, the steps are sequential, and specialization does not add quality that a good per-step prompt cannot. Add specialist agents only when a step needs its own tool set and context isolation, or when the work genuinely runs in parallel. Reverse this if one step's context crowds out another's, which shows up as quality loss on the later steps.

</details>

### Spot the Mistake

> **Scenario:** A candidate designs a 10-agent system for invoice extraction, runs reflection until it passes, puts human approval on every tool call, and routes with a classifier that has no confidence field.

<details>
<summary>Reveal the errors</summary>

1. Ten agents for a bounded extraction task: coordination cost with no quality gain. Start with a chain, then one extraction agent with tools.
2. Reflection with no iteration cap or convergence check: unbounded cost and a model that converges on its own first answer.
3. Approval on every tool call: approval fatigue, then bypass. Gate writes above a value or risk threshold.
4. A router without confidence: no fall-through, so misroutes become silent quality loss.

</details>

### Interviewer Interrupt

> **Interviewer:** "Your router is 95% accurate. Ship it?"

<details>
<summary>Model answer</summary>

Not on the aggregate number. I need the confusion matrix and the cost of each error. If 5% of billing queries land in general, the churn cost may exceed the token saving. I add a confidence floor below 70% that falls through to a human or a generalist, monitor the misroute rate per intent, and only then decide whether the router pays for itself.

</details>

### Teach-Back

> **Prompt:** Explain the escalation ladder without naming a model or a vendor.

<details>
<summary>Model answer</summary>

Start with one call and a good prompt. If an intermediate result needs validation, chain calls and put gates between them. If the task needs live data or exact computation, add typed tools. If the path is unknown and backtracking is expensive, plan first and execute the plan. If the work exceeds one context window or needs genuine specialization, split it across agents. Each step buys capability with coordination cost, so you climb only when the step below fails on a measured case.

</details>

### One-Minute Recall

<details>
<summary>Six numbers — recall them before scrolling</summary>

21 patterns. 4 core patterns. 3–5 patterns per production system. 5 self-consistency voters for a 30–40% error reduction. 100K tokens as the multi-agent threshold. 70% routing confidence as the fall-through line.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Start with multi-agent | Coordination, tracing, and prompt surface grow faster than quality | Start with one call; escalate on a measured failure |
| Reflection with no cap | Cost climbs while the model converges on its first answer | Max 3 iterations plus a 95% similarity stop |
| HITL on every action | Operators rubber-stamp, so the gate stops gating | Gate by reversibility, blast radius, and confidence |
| RAG without retrieval evaluation | Confident answers from the wrong chunk | RAGAS metrics, citations, and a refusal path |
| Unbounded exploration or budget | A run that succeeds technically and fails commercially | Depth, node, token, call, and wall-clock caps |
| Router with no confidence | Silent misroutes at the tail | Confidence floor with human fall-through |

## Flashcards

<details>
<summary>1. How many patterns, and how many are Andrew Ng's core four?</summary>

21 patterns. The four core are reflection, tool use, planning, and multi-agent; the other 17 cover memory, production, safety, and advanced orchestration.

</details>

<details>
<summary>2. What is the escalation ladder?</summary>

Single call → prompt chain → tool use → planning → multi-agent. Each step buys capability with coordination cost; climb only on a measured failure.

</details>

<details>
<summary>3. What routing confidence triggers fall-through?</summary>

Below 70%, route to a human or a general agent. A 95%-accurate router still misroutes 5% of queries, and the tail is where the cost lives.

</details>

<details>
<summary>4. What does parallelization trade?</summary>

The same token spend for lower latency, with N concurrent calls that can hit rate limits. Cost ×N, latency ÷N.

</details>

<details>
<summary>5. What two guardrails does reflection need?</summary>

A maximum iteration count and a convergence check: stop when successive outputs are more than 95% similar. The book's loop uses 3 iterations.

</details>

<details>
<summary>6. Which tools need human approval?</summary>

Write tools and irreversible actions. Read-only tools can retry freely; idempotent write tools still need an approval gate above a risk or value threshold.

</details>

<details>
<summary>7. Why is the plan a first-class artifact?</summary>

It can be logged, reviewed by a human before execution, persisted for retry, and rebuilt when a step fails. It separates what to do from how to do it.

</details>

<details>
<summary>8. When is multi-agent justified?</summary>

Above 100K tokens, when specialization genuinely improves quality, or when work streams truly parallelise. Not when two agents plus prompts would do.

</details>

<details>
<summary>9. Name the four memory tiers.</summary>

In-context working memory, external episodic memory in a vector store, semantic memory of distilled facts, and procedural memory of learned workflows.

</details>

<details>
<summary>10. What are the three recovery layers?</summary>

Retry transient faults with backoff, replan when the approach is wrong, and escalate to a human when the agent cannot diagnose itself.

</details>

<details>
<summary>11. What are the RAG quality numbers?</summary>

Overlapping chunks of 512 tokens, a domain-tuned embedding model worth 20–30% recall, a cross-encoder reranker, and RAGAS metrics: faithfulness, answer relevancy, context recall, context precision.

</details>

<details>
<summary>12. What are the three evaluation layers?</summary>

An LLM-judge suite on every deployment, human review on 1% of production traffic, and production metrics: task completion, user correction, and escalation rate.

</details>

<details>
<summary>13. What does the resource budget track?</summary>

Tokens, dollars, latency, and call count. The book's example caps 100,000 tokens, $5.00, 30 seconds, and 20 calls, and downgrades below 30% cost or 20% token remaining.

</details>

<details>
<summary>14. What is the reasoning preference order?</summary>

Adaptive thinking first, self-consistency for high-stakes single answers, tree-of-thought for exploratory problems. Explicit chain-of-thought prompting wastes output tokens in production.

</details>

<details>
<summary>15. What is the guardrail refusal threshold?</summary>

A risk score above 0.8 refuses outright; below it, redacted content can proceed. Defence in depth uses four layers, not one filter.

</details>

## One-Screen Cheat Card

```text
┌───────────────────────────────────────────────────────────────────────┐
│ AGENTIC DESIGN PATTERNS — THE ONE-SCREEN MODEL                        │
├───────────────────────────────────────────────────────────────────────┤
│ 21 PATTERNS · 4 CORE · 3-5 PER SYSTEM                                 │
│ CORE  Reflection · Tool use · Planning · Multi-agent                  │
│ ORDER One call → chain → tools → plan → multi-agent                   │
├───────────────────────────────────────────────────────────────────────┤
│ FIVE FAMILIES                                                         │
│ Orchestration   1 chain · 2 route · 3 parallel · 6 plan · 7 agents    │
│ Grounding       5 tools · 10 MCP · 14 RAG                             │
│ State           8 memory · 9 learn · 11 goals · 20 priority · 21 explore│
│ Quality         4 reflect · 17 reason · 19 evaluate                   │
│ Production      12 recover · 13 HITL · 16 budget · 18 guardrails      │
├───────────────────────────────────────────────────────────────────────┤
│ DECISION NUMBERS                                                      │
│ Router fall-through        below 70% confidence                       │
│ Self-consistency           5 voters, 30-40% error reduction           │
│ Reflection cap             3 iterations, 95% similarity stop          │
│ Multi-agent threshold      100K tokens                                │
│ Budget example             100K tokens · $5 · 30 s · 20 calls         │
│ Guardrail refusal          risk score above 0.8                       │
├───────────────────────────────────────────────────────────────────────┤
│ RELIABILITY LADDER   retry transient → replan → escalate to human      │
│ WRITE PATH           idempotency key + approval gate + audit log       │
│ EVAL                  judge suite → 1% human → production metrics       │
└───────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are designing an agent and need to justify why three patterns and not ten | You need model-training depth; read an ML systems text instead |
| You want the composition vocabulary for an AI system design interview | You want a vendor-neutral protocol specification; read the MCP and A2A specs |
| You need production patterns for cost, evaluation, and human approval | You have not built a single tool-calling loop; start with the AI engineering stack |

## Related

| Document | Connection |
|---|---|
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | Idempotency, event time, and derived views behind agent memory and logs |
| [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | Routing, dead letters, and idempotent receivers for A2A and tool calls |
| [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) | Defence in depth and the human approval gate |
| [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | Telemetry for agent traces, tool latency, and eval drift |
| [Agent workflows — foundations](../../AI/agent-workflows/01-foundations-and-design-patterns.md) | The repository's worked agent loops |
| [Agent memory architecture](../../AI/agent-workflows/07-agent-memory-architecture.md) | Memory tiers, retrieval, and decay in practice |
| [LLM evaluation platform](../../HLD/designs/llm-evaluation-platform.md) | The system that runs the eval suite |
| [Model selection, routing, and economics](../../AI/ai-engineering/06-model-selection-routing-and-economics.md) | The cost model behind the routing decision |

## Confidence Check

- [ ] 1 — I recognize the 21 pattern names
- [ ] 2 — I can explain the escalation ladder and the five families
- [ ] 3 — I can draw the operating model from memory
- [ ] 4 — I can compose an agent and justify each pattern in the order
- [ ] 5 — I can defend the cost, safety, and evaluation choices under follow-ups

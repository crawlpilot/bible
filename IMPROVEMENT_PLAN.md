# Improvement Plan — Deep Review, AI Engineering Expansion, and Documentation Repair

> **Status:** Phase 1 complete; Phase 2 in progress (reference cheatsheets, five distributed-systems failure scenarios, and two learning-experience pilots done). Health check: **0 errors, 0 warnings** across 746 checked Markdown files.
> **Scope of the audit:** all Markdown content, directory structure, indexes, links, duplicates, and content depth.
> **Quality standard:** [CONTRIBUTING.md](CONTRIBUTING.md). **Health check:** `node scripts/repo-health.mjs`.

---

## 1. Executive Summary

The repository is **content-rich but navigation-poor and unevenly governed**. It has genuinely deep material — 15 technology deep-dives (12 at audit start), 40+ design patterns, 25 DSA playbooks, strong AI/LLM HLDs, and real production stories — but it lacked three things a principal engineer would never ship without:

1. **A front door.** The root README was 13 repeated lines of `# bible`.
2. **A quality and navigation system.** Many directories had no index; links were broken; duplicates were ambiguous.
3. **The AI engineering discipline layer.** The AI section covered models, prompting, and agents, but not evals, observability, guardrails, context economics, routing, gateways, or AI-assisted SDLC — the work most AI engineering roles actually hire for.

This pass fixed the front door, added a 10-document AI engineering section, added the missing core testing and AI-code-review practices, repaired structural defects, and created a repeatable health check and contribution standard. The remaining backlog is prioritized below.

---

## 2. Audit Method

| Check | What was measured |
|---|---|
| Structure | 641 Markdown files at audit start; directory depth; missing READMEs |
| Depth | Line counts per file and per section; smallest and largest documents |
| Navigation | Every relative Markdown link resolved; orphan files; index coverage |
| Duplication | Content hashes, duplicate numeric prefixes, competing chapter sets |
| Accuracy | Section READMEs compared against actual files (e.g., claimed designs) |
| Content sampling | Read representative files in every major section to calibrate quality |
| AI coverage | Keyword and topic scan across the AI section for missing disciplines |

**Baseline:** 641 documents, ~19,000 lines, 49 health-check errors, 160 warnings, 28 directories with content but no README.

---

## 3. Scorecard

| Section | Content depth | Navigation | Freshness | Main gap |
|---|---|---|---|---|
| AI / ML | ★★★★★ | ★★★★☆ | ★★★★☆ | Discipline layer, eval harness, MCP, and agent memory added; next: judge calibration, GPU scheduling |
| HLD | ★★★★★ | ★★★★★ | ★★★★☆ | Classic set complete; next: search/typeahead, payment ledger, crawler |
| LLD | ★★★★★ | ★★★★☆ | ★★★★☆ | Pattern numbering collisions across subfolders; system-components index |
| technologies | ★★★★★ | ★★★★☆ | ★★★★★ | Priority deep dives complete; HBase/ScyllaDB/Spanner are lower priority |
| Architecture | ★★★★★ | ★★★★★ | ★★★★★ | All 14 gap items closed: isolation and write skew, connection pooling, event-sourced schemas, migration runbook, contract testing, gateway and discovery, consolidation, CAP/PACELC, quorum mechanics, linearizability testing, multi-region topology, AI platform ADR, supersession example, ADR review. Next: multi-region cost model, schema-registry operations |
| Development | ★★★★☆ | ★★★★☆ | ★★★★☆ | Testing strategy added; no API versioning/performance docs |
| Security | ★★★☆☆ | ★★★☆☆ → ★★★★☆ | ★★★☆☆ | AI security labs, supply chain, more hands-on exercises |
| Leadership | ★★★★☆ | ★★★★☆ | ★★★★☆ | Story bank needs real input; subfolder indexes added |
| DSA | ★★★★★ | ★★★★☆ | ★★★★★ | Practical drill set can expand; system-design-ds index |
| Books | ★★★★☆ | ★★★☆☆ → ★★★★☆ | ★★★★☆ | Missing summaries for several essential books; Grokking OOD PDF not summarized |
| Reference | ★★★★☆ | ★★★★☆ | ★★★★☆ | Kafka, SQL, Kubernetes, HTTP added; needs Git/Docker and a glossary |
| CloudArchitecture | ★★★★☆ | ★★★★☆ | ★★★★☆ | AWS deep, GCP/Azure thinner |

---

## 4. Findings

### P0 — Fixed in this pass

| # | Finding | Evidence | Resolution |
|---|---|---|---|
| 1 | Root README was unusable | 13 lines, all `# bible` | Rebuilt with repo map, learning paths, AI track, interview-day index, status |
| 2 | No content standard | No CONTRIBUTING, templates, or definition of done | Added [CONTRIBUTING.md](CONTRIBUTING.md) with templates and review rules |
| 3 | AI section lacked the discipline layer | No evals, observability, guardrails, routing, gateway, or AI-SDLC coverage as a system | Added [AI/ai-engineering](AI/ai-engineering/README.md), 10 documents |
| 4 | 49 health errors | 16 broken links, 4 duplicate prefixes, near-empty files | Fixed links; renumbered booking and DORA files; health check added |
| 5 | HLD README was inaccurate | Claimed URL shortener, Twitter, WhatsApp, Uber, Netflix designs and a `blogs/` folder that do not exist | Rebuilt with the actual designs, case studies, trade-offs, and gaps |
| 6 | No automated doc check | Link rot and missing indexes were invisible | Added `scripts/repo-health.mjs` (Node, no dependencies) |

### P1 — Next

| # | Finding | Impact | Planned fix |
|---|---|---|---|
| 7 | Classic HLD set is thin | The most common interview prompts are missing | ✅ Added URL shortener, news feed, chat, ride matching, notification, video streaming, and rate limiter |
| 8 | Priority technology deep dives were missing | The most-asked technologies had no deep dive | ✅ Added Redis, PostgreSQL, and DynamoDB (6 files each) |
| 9 | Eval guidance is conceptual | No runnable harness to practice with | ✅ Added `AI/ai-engineering/labs/eval-harness/` (Node, no deps, 11 tests, safety gate, CI example) |
| 10 | MCP and agent memory are shallow | Agent platform interviews probe tool permissions and memory | ✅ Added `06-mcp-tool-ecosystem.md` and `07-agent-memory-architecture.md` |
| 11 | Reference is Redis-only | No quick reference for Kafka, SQL, Kubernetes, HTTP | ✅ Added Kafka, SQL, Kubernetes, and HTTP cheatsheets |
| 12 | 28 directories lacked indexes | Content was undiscoverable | Section indexes added in this pass (verify with health check) |
| 13 | Book list has gaps | Essential books are unsummarized | Add Clean Architecture, Accelerate, Database Internals, Understanding Distributed Systems, An Elegant Puzzle |

### P2 — Later

| # | Finding | Impact | Planned fix |
|---|---|---|---|
| 14 | No docs CI | Health check is manual | ✅ Added `.github/workflows/docs-health.yml` (health check + eval tests + release gate) |
| 15 | No glossary | Acronyms vary across sections | Add `Reference/glossary.md` |
| 16 | No case-study template | Case studies vary in structure | Add a case-study template to CONTRIBUTING |
| 17 | DSA practical drills are six | Good, but could cover more role-specific rounds | Add file system, log aggregator, token-budget batcher, consistent-hash ring |
| 18 | AI content ages quickly | Model names and prices drift | Add a quarterly freshness review with a "verified on" date |
| 19 | Some long files lack a table of contents | Navigation cost in 800+ line documents | Add TOCs to files over 400 lines |
| 20 | No progress tracker | Learning paths are static | Add a lightweight checklist or tracker per path |

---

## 5. What Changed in This Pass

### New governance and navigation

- **Root `README.md`**: repo map, 12-week and 4-week learning paths, AI engineering track, interview-day index, status dashboard, conventions.
- **`CONTRIBUTING.md`**: quality bar, templates (HLD, trade-off, technology, ADR, SSTAR, process), writing and linking rules, AI-assistance policy, definition of done.
- **`scripts/repo-health.mjs`**: checks broken links, missing READMEs, duplicate prefixes, placeholders, near-empty files, and orphans. Supports `--strict` and `--quiet`.

### New AI engineering content

- `AI/ai-engineering/README.md` — discipline map, reading paths, maturity model, numbers, interview callout.
- `01-ai-engineering-stack.md` — architecture, principles, worked capacity/cost/latency example, failure modes, build vs buy.
- `02-eval-driven-development.md` — golden sets, graders and calibration, statistics, CI gates, online evals, error analysis, worked RAG gate.
- `03-llm-observability-and-tracing.md` — trace model, OTel GenAI attributes, sampling, PII, metrics, SLOs, debugging workflow, tooling.
- `04-guardrails-and-ai-security.md` — OWASP LLM Top 10, direct/indirect injection, defense in depth, tool capabilities, data protection, red teaming, incident response.
- `05-context-and-memory-architecture.md` — context budgets, six levers, RAG vs long context, memory types and lifecycle, compaction, multi-agent isolation.
- `06-model-selection-routing-and-economics.md` — selection process, cost per successful task, routing, caching, self-host break-even, FinOps.
- `07-structured-outputs-and-tool-contracts.md` — schema design, repair loops, tool contracts, orchestration, evaluation.
- `08-ai-gateway-and-platform.md` — gateway architecture, quotas, resilience, caching, cost attribution, security, capacity, build vs buy.
- `09-ai-assisted-software-engineering.md` — coding-agent fit, SDLC integration, review checklist, productivity measurement, risks, rollout plan.
- `AI/ml-systems/ml-platform-architecture.md` — feature store, training, registry, serving, monitoring, governance, capacity.

### AI section integration

- Rebuilt `AI/README.md` with paths for applied AI, AI infra, model engineering, and a 48-hour sprint; added an interview question map.
- Added indexes for `ai-architecture`, `llm-applications`, `ml-systems`, `resources`, `skills`.
- Expanded the Anthropic track with a round map, two-week plan, four HLDs to know cold, and an honest gap list.

### Engineering best practices

- `Development/best-practices/08-testing-strategy.md` — test portfolio, contracts, property/mutation testing, flaky tests, CI budgets, distributed and AI testing.
- `Development/code-review/08-ai-generated-code-checklist.md` — author responsibilities, reviewer checklist, AI-specific red flags, review language.
- Updated section indexes and `CLAUDE.md` (AI modes, governance, quality bar).

### Structural repairs

- Renumbered booking-system deep dives to `01a/02a/03a`, fixed the README and overview table of contents.
- Renumbered `07-dora-metrics.md` to `08-dora-metrics.md` and added the missing dependency-management row to the CI/CD index.
- Fixed broken links in AI retrieval docs, the LLD adapter reference, the DDIA summary, and the vector-DB Redis reference.
- Fixed the practical-coding README to point at the actual solution files (not a non-existent `solutions/` directory).
- Rebuilt the HLD README with accurate content and gap list.

### Phase 1 classic HLDs (complete)

Seven single-file designs, each following RESHADED with capacity math, Mermaid diagrams, API contracts, two to four deep dives, failure modes, consistency per operation, and interview follow-ups:

- `HLD/designs/url-shortener.md` — code allocation, 301 vs 302, 500K rps cache hierarchy, abuse quarantine.
- `HLD/designs/news-feed.md` — hybrid push/pull fanout, two-stage ranking, deletion semantics, stable cursors.
- `HLD/designs/chat-system.md` — per-conversation sequencing, at-least-once + dedup, multi-device sync, presence, E2EE costs.
- `HLD/designs/ride-matching.md` — H3 geo index, one-active-ride invariant, ETA scoring, surge control loop.
- `HLD/designs/notification-platform.md` — policy precedence, dedup keys, priority isolation, provider failover, deliverability.
- `HLD/designs/video-streaming.md` — chunked transcode, per-title encoding, CDN/ABR, DRM, storage tiering.
- `HLD/designs/rate-limiter.md` — token bucket, local/global hybrid, bounded overshoot, fail-open vs fail-closed.

### Phase 1 technology deep dives (complete: Redis, PostgreSQL, DynamoDB)

Six files under `technologies/redis/`, following the established template:

- `README.md` — decision drivers, use cases, anti-patterns, production numbers, interview callout.
- `01-architecture.md` — event loop, encodings (SDS, dict, skiplist, listpack, quicklist, rax), memory model, replication, cluster, persistence.
- `02-read-write-path.md` — command lifecycle, expiry, eviction, AOF/replication propagation, Lua, blocking commands, cluster redirects.
- `03-trade-offs-and-alternatives.md` — CAP/PACELC, durability, vs Memcached/DynamoDB/Cassandra/PostgreSQL/Kafka, decision flowchart.
- `04-tuning-guide.md` — sizing, config, OS tuning, hot/big keys, stampede, cluster sizing, monitoring, anti-patterns.
- `05-production-and-research.md` — origin, companies, operational failure patterns, interview questions.

Six files under `technologies/postgresql/`:

- `README.md` — decision drivers, use cases, anti-patterns, production numbers, interview callout.
- `01-architecture.md` — process model, pages/TOAST, MVCC, WAL, buffer pool, indexes, partitioning, replication, extensions.
- `02-read-write-path.md` — planner/executor, heap/index access, visibility, vacuum/bloat, checkpoints, locks, isolation.
- `03-trade-offs-and-alternatives.md` — CAP/PACELC, sync vs async, scaling ladder, vs MySQL/DynamoDB/Cassandra/Spanner/MongoDB/ClickHouse.
- `04-tuning-guide.md` — memory, WAL/checkpoints, autovacuum, planner, pooling, indexes, monitoring, anti-patterns, worked sizing.
- `05-production-and-research.md` — POSTGRES/SSI papers, companies, vacuum/failover/upgrade lessons, the GitLab incident, interview questions.

Six files under `technologies/dynamodb/`:

- `README.md` — decision drivers, use cases, anti-patterns, production numbers, interview callout.
- `01-architecture.md` — partitioning, three-AZ replication, capacity model, GSI/LSI, streams, DAX, global tables, limits.
- `02-read-write-path.md` — request lifecycle, RCU/WCU math, conditional writes, transactions, index propagation, throttling.
- `03-trade-offs-and-alternatives.md` — CAP/PACELC, cost model, vs Cassandra/MongoDB/PostgreSQL/Bigtable/Cosmos/Firestore.
- `04-tuning-guide.md` — key design, capacity planning, GSI strategy, retries, monitoring, anti-patterns, worked design.
- `05-production-and-research.md` — Dynamo/DynamoDB papers, operational failure patterns, interview questions.

### Runnable eval harness lab

`AI/ai-engineering/labs/eval-harness/` — a dependency-free Node lab that turns the eval guidance into working code:

- `data/golden.jsonl` — 12 labelled cases across policy, shipping, privacy, general, and safety.
- `src/graders.mjs` — schema, intent, citation, include/exclude, and safety graders.
- `src/harness.mjs` — loader, runner, per-case failure reasons, Wilson 95% CI, category breakdown, JSON report.
- `src/gate.mjs` — release gate: pass-rate threshold plus a hard zero-safety-failure rule.
- `src/candidate.mjs` — deterministic reference candidate; replace with a model adapter.
- `test/harness.test.mjs` — 11 tests covering graders, the full golden set, the gate, and the CI math.
- `README.md` — quick start, data contract, gate semantics, real-model adapter, CI snippet, limitations.

Verified locally: `node --test` passes 11/11; `node src/gate.mjs` passes 12/12 with zero safety failures.

---

## 6. Roadmap

### Phase 0 — Foundation (complete)

**Goal:** a usable entry point, a quality standard, a health check, and the AI discipline layer.

**Acceptance criteria:**

- [x] Root README explains what the repo is, how to use it, and where to start.
- [x] CONTRIBUTING defines the bar and templates.
- [x] Health check runs and reports actionable errors.
- [x] AI engineering section covers evals, observability, security, context, routing, tools, gateway, and AI SDLC.
- [x] HLD README matches reality.
- [x] No broken links in the sections touched.

### Phase 1 — Interview-critical content (complete)

**Goal:** fill the highest-frequency gaps.

| Task | Status | Acceptance criteria | Effort |
|---|---|---|---|
| Classic HLDs: URL shortener, news feed, chat, ride matching | ✅ Complete | Each follows RESHADED; capacity math; 2 diagrams; 5 failure modes; 3 follow-ups | 2–3 days each |
| Notification platform + rate limiter + video streaming HLDs | ✅ Complete | Fanout, preferences, dedup, rate limits; ties to LLD components | 1–2 days each |
| PostgreSQL deep dive (6 files) | ✅ Complete | Architecture, MVCC/vacuum, indexes, replication, tuning, production | 2–3 days |
| Redis deep dive (6 files) | ✅ Complete | Data structures, persistence, cluster, caching patterns, tuning, production | 2–3 days |
| DynamoDB deep dive (6 files) | ✅ Complete | Partitioning, adaptive capacity, indexes, streams, tuning, production | 2 days |
| Eval harness lab | ✅ Complete | Runnable tests + judge-ready graders + safety gate + CI example; README explains the loop | 2 days |
| MCP and agent memory deep dives | ✅ Complete | MCP permissions/threat model/gateway; memory schema, retrieval, consolidation, deletion, poisoning | 2 days |

**Exit criteria:** a candidate can prepare for a standard FAANG loop using only the repo, and every new file is indexed and passes the health check.

**Status:** Complete. All eight Phase 1 tasks are done, the new files are linked from their section indexes, and the health check passes.

### Phase 2 — Depth and practice (1–2 months)

| Task | Acceptance criteria |
|---|---|
| Reference cheatsheets | ✅ Complete: Kafka, SQL, Kubernetes, HTTP (+ Redis) |
| Distributed-systems failure scenarios | ✅ Complete: [five worked scenarios](Architecture/distributed-systems/failure-scenarios.md) with timeline, detection, blast radius, mitigation, recovery, trade-off |
| Learning experience redesign | ✅ Pilots complete: [URL shortener](HLD/designs/url-shortener.md), [news feed](HLD/designs/news-feed.md), [chat system](HLD/designs/chat-system.md), [ride matching](HLD/designs/ride-matching.md), [rate limiter](HLD/designs/rate-limiter.md), [video streaming](HLD/designs/video-streaming.md), [notification platform](HLD/designs/notification-platform.md), and [ad click aggregator](HLD/designs/ad-click-aggregator.md) use the three-speed format; rules in [AGENTS.md](AGENTS.md); rollout in [LEARNING_SYSTEM.md](LEARNING_SYSTEM.md) |
| DSA practical drills 7–10 | File system, log aggregator, token-budget batcher, consistent-hash ring; tested |
| Book summaries | Clean Architecture, Accelerate, Database Internals, Understanding Distributed Systems, An Elegant Puzzle |
| Grokking OOD summary | Chapter-level, with LLD connections |
| AI security lab | 10 injection payloads, defenses, and a scoring harness |
| Case-study template + 2 new case studies | Consistent structure; real incident timeline |

### Phase 2.5 — Learning experience (in progress)

**Goal:** make the depth learnable at 60 seconds, 10 minutes, and 45 minutes without deleting content.

| Task | Status |
|---|---|
| Define the page architecture, visual grammar, and voice | ✅ [AGENTS.md](AGENTS.md) |
| Write the rollout plan, metrics, and anti-patterns | ✅ [LEARNING_SYSTEM.md](LEARNING_SYSTEM.md) |
| Pilot on eight flagship HLDs | ✅ [URL shortener](HLD/designs/url-shortener.md) + [News feed](HLD/designs/news-feed.md) + [Chat system](HLD/designs/chat-system.md) + [Ride matching](HLD/designs/ride-matching.md) + [Rate limiter](HLD/designs/rate-limiter.md) + [Video streaming](HLD/designs/video-streaming.md) + [Notification platform](HLD/designs/notification-platform.md) + [Ad click aggregator](HLD/designs/ad-click-aggregator.md) |
| Apply the format to Architecture | ✅ [Review playbook](Architecture/architecture-review-playbook.md), [Service decomposition](Architecture/microservices/service-decomposition.md), [Saga orchestration vs choreography](Architecture/microservices/saga-orchestration-vs-choreography.md), [Schema and index design](Architecture/db-design/schema-and-index-design.md) |
| Apply the format to Body of Work | ✅ [Case-study playbook](Body_Of_Work/case-study-playbook.md), [Template](Body_Of_Work/case-study-template.md), [Thanos case study](Body_Of_Work/thanos-global-metrics-platform.md) |
| Book summaries learning redesign | ✅ Audit, plan, checker, and DDIA pilot: [Books/summaries/LEARNING_REDESIGN.md](Books/summaries/LEARNING_REDESIGN.md), [scripts/books-health.mjs](scripts/books-health.mjs), [DDIA](Books/summaries/designing-data-intensive-applications-kleppmann.md) at 100%. Remaining pilots: Influence, The Staff Engineer's Path, A Philosophy of Software Design |
| Convert the next three flagship HLDs | 🔲 |
| Retrofit the interaction toolkit onto url-shortener, news-feed, chat-system, and ad-click-aggregator | 🔲 |
| Convert section hubs to learning paths | 🔲 |
| Convert technology deep dives (Kafka, ClickHouse, Redis first) | 🔲 |
| Add a structural learning-format check to CI | 🔲 |
| Measure 60-second recall and 7-day flashcard retention | 🔲 |

**Definition of done for each pilot:** the page has a 30-second version, five numbers, a ≤7-node diagram, one traced request, three hard problems, four checkpoints, five interview questions, ten flashcards, the full interaction set, a whiteboard drill, and a cheat card. The health check passes and the page is linked from both HLD indexes.

### Phase 3 — Maintenance (quarterly)

| Task | Acceptance criteria |
|---|---|
| Link and index health | `node scripts/repo-health.mjs --strict` passes |
| Content freshness | Model names, prices, and benchmarks verified; "verified on" dates updated |
| AI section review | New eval/observability/security developments added or old claims corrected |
| Learning path review | Paths reflect current interview formats and repo contents |
| Dead content review | Remove or archive superseded docs; no orphan files |

---

## 7. Backlog by Section

### AI

- LLM-judge extension and judge calibration set for the harness
- GPU fleet scheduling HLD
- Safety classifier serving in the streaming path
- Training data pipeline with contamination controls
- AI-native architecture patterns (human-in-the-loop, event-driven AI)
- Production AI incident post-mortems
- Model/price freshness table with verification dates

### HLD

- Search/typeahead, payment ledger, web crawler (next priority)
- Distributed cache, file sync, metrics platform (P2)
- More post-mortem-style case studies
- A "design review" rubric for evaluating a candidate's design

### technologies

- HBase, ScyllaDB, Spanner (lower priority)
- A decision record for each "we chose X over Y" story

### Development

- API versioning and evolution
- Performance engineering and capacity planning
- Supply-chain security (SBOM, SLSA, dependency confusion)

### Security

- AI security labs and red-team exercises
- Supply-chain threat modeling
- Secrets management deep dive
- Incident response for data breaches

### Leadership

- Fill the story bank with real, quantified stories
- More conflict and ambiguity stories
- A promotion packet / PE calibration guide

### Reference

- Git and Docker/Compose cheatsheets
- Glossary of acronyms
- One-page interview-day checklist

---

## 8. Maintenance System

1. **Every change:** run `node scripts/repo-health.mjs`. Fix errors before merging.
2. **Every new document:** add it to the section README in the same change.
3. **Every month:** review warnings (orphans, missing READMEs, placeholders) and burn them down.
4. **Every quarter:** freshness review of AI content, model prices, benchmarks, and links.
5. **Every phase:** update the scorecard and status table in the root README.

### Health-check policy

| Result | Action |
|---|---|
| Errors > 0 | Block merge |
| Missing README | Create one before adding more files to that directory |
| Duplicate prefix | Renumber or use a letter suffix (`01a-`) |
| Placeholder | Replace with content or mark as a tracked gap |
| Orphan | Link from an index or delete |

---

## 9. Success Metrics

| Metric | Baseline | Current | Target |
|---|---:|---:|---:|
| Health-check errors | 49 | **0** | 0 |
| Health-check warnings | 160 | **0** | 0 |
| Directories without README | 28 | **0** | 0 |
| Broken relative links | 16 | **0** | 0 |
| AI engineering documents | 0 | **10** | 10 |
| Runnable AI labs | 0 | **1** | 1 |
| MCP + agent-memory deep dives | 0 | **2** | 2 |
| Reference cheatsheet sets | 1 (Redis) | **5** | 5 |
| Classic HLD designs | 0 of 7 priority | **7 of 7** | 7 of 7 |
| Priority technology stubs | 3 | **0** | 0 |
| Docs with a section index | ~70% | ~100% | 100% |
| Time to find a topic from root README | > 3 clicks | ≤ 2 clicks | ≤ 2 clicks |

---

## 10. Principles for Future Work

1. **Depth over count.** A 40-line stub that looks complete is worse than an honest gap.
2. **One canonical document per topic.** Link, do not duplicate. If a doc is superseded, say so.
3. **Numbers or it did not happen.** Every design claim gets an estimate, a source, or a calculation.
4. **Failure modes are mandatory.** Happy-path architecture is a demo, not a design.
5. **Index before add.** A document no one can find is not content.
6. **AI content has a shelf life.** Date the claims that depend on model versions or prices.
7. **Practice, not prose.** Every section should end with something the reader can do: a drill, a design, a story, a review.

---

## 11. How to Contribute to This Plan

1. Pick a task from Phase 1 or the section backlog.
2. Open an issue or note it in a PR description; state the acceptance criteria.
3. Follow [CONTRIBUTING.md](CONTRIBUTING.md) and the matching template.
4. Update the section README and this plan's status.
5. Run the health check and include the result in the PR.

# Improvement Plan — Deep Review, AI Engineering Expansion, and Documentation Repair

> **Status:** Phase 0 complete; Phases 1–3 planned. Health check: **0 errors, 0 warnings** across 684 Markdown files.
> **Scope of the audit:** all Markdown content, directory structure, indexes, links, duplicates, and content depth.
> **Quality standard:** [CONTRIBUTING.md](CONTRIBUTING.md). **Health check:** `node scripts/repo-health.mjs`.

---

## 1. Executive Summary

The repository is **content-rich but navigation-poor and unevenly governed**. It has genuinely deep material — 12 technology deep-dives, 40+ design patterns, 25 DSA playbooks, strong AI/LLM HLDs, and real production stories — but it lacked three things a principal engineer would never ship without:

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
| AI / ML | ★★★★☆ | ★★★☆☆ → ★★★★☆ | ★★★★☆ | Discipline layer added; still needs runnable eval harness and MCP depth |
| HLD | ★★★★☆ | ★★★☆☆ → ★★★★☆ | ★★★★☆ | Classic interview designs are thin (URL shortener, feed, chat, ride matching) |
| LLD | ★★★★★ | ★★★★☆ | ★★★★☆ | Pattern numbering collisions across subfolders; system-components index |
| technologies | ★★★★★ | ★★★★☆ | ★★★★☆ | PostgreSQL, Redis, DynamoDB are stubs despite high interview frequency |
| Architecture | ★★★★☆ | ★★★☆☆ → ★★★★☆ | ★★★★☆ | Distributed-systems index; RFC/ADR examples |
| Development | ★★★★☆ | ★★★★☆ | ★★★★☆ | Testing strategy added; no API versioning/performance docs |
| Security | ★★★☆☆ | ★★★☆☆ → ★★★★☆ | ★★★☆☆ | AI security labs, supply chain, more hands-on exercises |
| Leadership | ★★★★☆ | ★★★★☆ | ★★★★☆ | Story bank needs real input; subfolder indexes added |
| DSA | ★★★★★ | ★★★★☆ | ★★★★★ | Practical drill set can expand; system-design-ds index |
| Books | ★★★★☆ | ★★★☆☆ → ★★★★☆ | ★★★★☆ | Missing summaries for several essential books; Grokking OOD PDF not summarized |
| Reference | ★★☆☆☆ | ★★★☆☆ | ★★★☆☆ | Only Redis cheatsheets; needs Kafka, SQL, Kubernetes, HTTP |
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
| 7 | Classic HLD set is thin | The most common interview prompts are missing | Add URL shortener, news feed, chat, ride matching, notification, video streaming, rate limiter |
| 8 | PostgreSQL, Redis, DynamoDB are stubs | Three of the most-asked technologies have no deep dive | Add 6-file deep dives using the established template |
| 9 | Eval guidance is conceptual | No runnable harness to practice with | Add `AI/ai-engineering/labs/eval-harness/` with pytest, judge, CI gate |
| 10 | MCP and agent memory are shallow | Agent platform interviews probe tool permissions and memory | Add MCP tool ecosystem and memory deep dives |
| 11 | Reference is Redis-only | No quick reference for Kafka, SQL, Kubernetes, HTTP | Add cheatsheets under `Reference/cheatsheets/` |
| 12 | 28 directories lacked indexes | Content was undiscoverable | Section indexes added in this pass (verify with health check) |
| 13 | Book list has gaps | Essential books are unsummarized | Add Clean Architecture, Accelerate, Database Internals, Understanding Distributed Systems, An Elegant Puzzle |

### P2 — Later

| # | Finding | Impact | Planned fix |
|---|---|---|---|
| 14 | No docs CI | Health check is manual | Add GitHub Actions workflow running `repo-health.mjs` and Markdown lint |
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

### Phase 1 — Interview-critical content (next 2–4 weeks)

**Goal:** fill the highest-frequency gaps.

| Task | Acceptance criteria | Effort |
|---|---|---|
| Classic HLDs: URL shortener, news feed, chat, ride matching | Each follows RESHADED; capacity math; 2 diagrams; 5 failure modes; 3 follow-ups | 2–3 days each |
| Notification platform + rate limiter HLDs | Fanout, preferences, dedup, rate limits; ties to LLD components | 1–2 days each |
| PostgreSQL deep dive (6 files) | Architecture, MVCC/vacuum, indexes, replication, tuning, production | 2–3 days |
| Redis deep dive (6 files) | Data structures, persistence, cluster, caching patterns, tuning, production | 2–3 days |
| DynamoDB deep dive (6 files) | Partitioning, adaptive capacity, indexes, streams, tuning, production | 2 days |
| Eval harness lab | Runnable pytest + judge + CI gate; README explains the loop | 2 days |
| MCP and agent memory deep dives | Tool permissions, server trust, memory schema, retrieval, deletion | 2 days |

**Exit criteria:** a candidate can prepare for a standard FAANG loop using only the repo, and every new file is indexed and passes the health check.

### Phase 2 — Depth and practice (1–2 months)

| Task | Acceptance criteria |
|---|---|
| Reference cheatsheets | Kafka, SQL, Kubernetes, HTTP, Redis (expand) |
| Distributed-systems failure scenarios | 5 worked scenarios with timeline, detection, mitigation |
| DSA practical drills 7–10 | File system, log aggregator, token-budget batcher, consistent-hash ring; tested |
| Book summaries | Clean Architecture, Accelerate, Database Internals, Understanding Distributed Systems, An Elegant Puzzle |
| Grokking OOD summary | Chapter-level, with LLD connections |
| AI security lab | 10 injection payloads, defenses, and a scoring harness |
| Case-study template + 2 new case studies | Consistent structure; real incident timeline |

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

- Runnable eval harness (highest priority)
- GPU fleet scheduling HLD
- Safety classifier serving in the streaming path
- Training data pipeline with contamination controls
- MCP tool ecosystem and permissions
- Agent memory deep dive (schema, retrieval, deletion)
- AI-native architecture patterns (human-in-the-loop, event-driven AI)
- Production AI incident post-mortems
- Model/price freshness table with verification dates

### HLD

- URL shortener, news feed, chat, ride matching, notification platform, video streaming, rate limiter
- More post-mortem-style case studies
- A "design review" rubric for evaluating a candidate's design

### technologies

- PostgreSQL, Redis, DynamoDB (priority)
- HBase, ScyllaDB, Spanner (lower priority)
- A decision record for each "we chose X over Y" story

### Development

- API versioning and evolution
- Performance engineering and capacity planning
- Supply-chain security (SBOM, SLSA, dependency confusion)
- Docs-as-code CI workflow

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

- Kafka, SQL, Kubernetes, HTTP cheatsheets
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
| Classic HLD designs | 0 of 7 priority | 0 of 7 | 7 of 7 |
| Priority technology stubs | 3 | 3 | 0 |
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

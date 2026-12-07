# The Principal Engineer Bible

A working knowledge base for **Principal / Staff Engineer** interviews at FAANG and FAANG-adjacent companies (Meta, Google, Amazon, Apple, Netflix, Microsoft, Uber, Stripe, Anthropic, OpenAI). It is not a link dump. Every section is written to be defended in an interview: concrete numbers, explicit trade-offs, failure modes, and a stated recommendation.

**~190,000 lines across 746 documents.** Built for depth, not coverage theatre.

[![Docs health](https://github.com/crawlpilot/bible/actions/workflows/docs-health.yml/badge.svg)](https://github.com/crawlpilot/bible/actions/workflows/docs-health.yml)

---

## Start Here

| If you have... | Read this |
|---|---|
| **12 weeks** | [12-Week Principal Track](#12-week-principal-track) |
| **4 weeks** | [4-Week Sprint](#4-week-sprint) |
| **2 days before the loop** | [Interview Day Index](#interview-day-index) |
| **An AI/LLM interview** | [AI Engineering Track](#ai-engineering-track) |
| **60 seconds** | [URL shortener](HLD/designs/url-shortener.md), [News feed](HLD/designs/news-feed.md), [Chat / messaging](HLD/designs/chat-system.md), [Ride matching](HLD/designs/ride-matching.md), [Rate limiter](HLD/designs/rate-limiter.md), [Video streaming](HLD/designs/video-streaming.md), [Notification platform](HLD/designs/notification-platform.md), or [Ad click aggregator](HLD/designs/ad-click-aggregator.md) - see the three-speed format |
| **10 minutes** | [Repo Map](#repo-map) + the section README closest to your weak spot |

The repo is a set of **indexed sections**. Each section README tells you what exists, what is thin, and the order to read it. Start at the index, not at a random file.

---

## Repo Map

| Section | What it covers | Files | Depth |
|---|---|---:|---|
| **[AI](AI/README.md)** | AI engineering, LLM systems, agents, prompting, fine-tuning, inference, evals, guardrails | 48 | ★★★★★ |
| **[HLD](HLD/README.md)** | System design at scale: RESHADED designs, case studies, trade-offs, cloud patterns | 61 | ★★★★★ |
| **[LLD](LLD/README.md)** | OOP/SOLID, 40+ design patterns, OOD problems, DDD, system components | 105 | ★★★★★ |
| **[technologies](technologies/README.md)** | Per-technology deep dives: architecture, internals, tuning, production, papers | 100 | ★★★★★ |
| **[Architecture](Architecture/README.md)** | ADRs, RFCs, distributed systems, DDD, microservices, DB design | 43 | ★★★★★ |
| **[Development](Development/README.md)** | CI/CD, code review, testing, observability, incidents, engineering standards | 103 | ★★★★☆ |
| **[Security](Security/README.md)** | AuthN/AuthZ, cryptography, zero trust, threat modeling, pentesting | 18 | ★★★☆☆ |
| **[Leadership](Leadership/README.md)** | SSTAR stories, PE skills, manager frameworks, influence, vision | 28 | ★★★★☆ |
| **[ProjectManagement](ProjectManagement/README.md)** | OKRs, estimation, roadmaps, metrics, stakeholder comms | 31 | ★★★★☆ |
| **[DSA](DSA/README.md)** | 25 pattern playbooks, practical coding drills, system-design data structures | 57 | ★★★★★ |
| **[Books](Books/README.md)** | Chapter-level summaries with actionable takeaways | 30 | ★★★★☆ |
| **[CloudArchitecture](CloudArchitecture/README.md)** | AWS/Azure services, cloud patterns, multi-cloud | 45 | ★★★★☆ |
| **[languages](languages/README.md)** | Java, Kotlin, Python internals and idioms | 21 | ★★★★☆ |
| **[Reference](Reference/cheatsheets/README.md)** | Command and API cheatsheets: Redis, Kafka, SQL, Kubernetes, HTTP | 34 | ★★★★★ |
| **[research_papers](research_papers/README.md)** | Foundational paper summaries | 3 | ★★☆☆☆ |
| **[Body_Of_Work](Body_Of_Work/README.md)** | Real production programs written as evidence: Thanos, OTel migration, maker-checker, plus the case-study method and template | 6 | ★★★★☆ |

Depth legend: ★★★★★ = deep, defensible, production-grade · ★★★☆☆ = usable but has gaps · ★★☆☆☆ = index/stub.

---

## Learning Paths

### 12-Week Principal Track

Assumes 10–12 hours/week and an existing senior engineering background.

| Week | Theme | Primary material | Deliverable |
|---|---|---|---|
| 1 | Design fundamentals | [HLD/README](HLD/README.md), [RESHADED designs](HLD/designs/) | 1 timed HLD (45 min, no notes) |
| 2 | Storage & data modeling | [technologies/](technologies/README.md) pick 2; [DSA/system-design-ds](DSA/system-design-ds/README.md) | Decision memo: SQL vs NoSQL for a real system |
| 3 | Distributed systems | [Architecture/distributed-systems](Architecture/distributed-systems/README.md) | Explain Raft + idempotency on a whiteboard |
| 4 | Messaging & streaming | [Kafka](technologies/kafka/README.md), [Flink](technologies/flink/README.md), [RabbitMQ](technologies/rabbitmq/README.md) | Design an event-driven order pipeline |
| 5 | AI engineering I | [AI/ai-engineering](AI/ai-engineering/README.md) 01–04 | Eval + observability plan for an LLM feature |
| 6 | AI engineering II | [AI/ai-engineering](AI/ai-engineering/README.md) 05–09, [RAG HLD](AI/ai-architecture/rag-system-hld.md) | Design a production RAG or agent platform |
| 7 | LLD & code quality | [LLD/design-patterns](LLD/design-patterns/README.md), [Development/best-practices](Development/best-practices/README.md) | 1 timed LLD + 1 code review |
| 8 | Reliability & operations | [Development/processes](Development/processes/README.md), [SLO guide](HLD/designs/slo-design-guide.md) | Write an SLO + incident runbook |
| 9 | Security | [Security/README](Security/README.md), [zero trust](Security/modern-patterns/01-zero-trust-spiffe-mtls.md) | Threat model a service end to end |
| 10 | Leadership & influence | [Leadership/principal-engineer-skills](Leadership/principal-engineer-skills/README.md) | Draft a 2-page technical vision |
| 11 | Behavioral | [Leadership/my-stories](Leadership/my-stories/README.md), [SSTAR examples](Leadership/sstar-examples/README.md) | 6 stories with quantified results |
| 12 | Mock loops | [Interview Day Index](#interview-day-index), [DSA practical coding](DSA/practical-coding/README.md) | 2 full mocks + gap list |

### 4-Week Sprint

| Week | Focus |
|---|---|
| 1 | [HLD designs](HLD/designs/) + [trade-offs](HLD/trade-offs/README.md): one design per day, 45 minutes timed |
| 2 | [AI/ai-engineering](AI/ai-engineering/README.md) + one AI infra HLD; [LLM serving](HLD/designs/llm-serving-system-chatgpt.md) |
| 3 | [LLD](LLD/README.md) + [DSA patterns](DSA/README.md) + [practical coding](DSA/practical-coding/README.md) |
| 4 | [Leadership](Leadership/README.md) + [Development/processes](Development/processes/README.md) + full mocks |

### AI Engineering Track

For AI application/infra roles (Anthropic, OpenAI, Google DeepMind, Meta AI, applied AI teams):

1. **Foundations** — [AI engineering stack](AI/ai-engineering/01-ai-engineering-stack.md) → [LLM internals](AI/llm-engineering/01-transformer-architecture.md) → [inference](AI/llm-engineering/04-inference-patterns.md)
2. **Build loop** — [evals](AI/ai-engineering/02-eval-driven-development.md) → [observability](AI/ai-engineering/03-llm-observability-and-tracing.md) → [guardrails](AI/ai-engineering/04-guardrails-and-ai-security.md)
3. **System design** — [context & memory](AI/ai-engineering/05-context-and-memory-architecture.md) → [model routing](AI/ai-engineering/06-model-selection-routing-and-economics.md) → [AI gateway](AI/ai-engineering/08-ai-gateway-and-platform.md)
4. **Production** — [RAG HLD](AI/ai-architecture/rag-system-hld.md) → [agent platform](HLD/designs/agent-execution-platform.md) → [eval platform](HLD/designs/llm-evaluation-platform.md) → [LLM serving](HLD/designs/llm-serving-system-chatgpt.md)
5. **Practice** — [practical coding](DSA/practical-coding/README.md) + [Anthropic track](AI/anthropic-track/README.md) + [my stories](Leadership/my-stories/README.md)

---

## Interview Day Index

The five documents to skim the morning of a loop:

1. [DSA universal playbook](DSA/README.md) — recognition and edge-case checklist
2. [HLD trade-offs](HLD/trade-offs/README.md) — the comparisons interviewers probe
3. [AI engineering stack](AI/ai-engineering/01-ai-engineering-stack.md) — if the role touches AI
4. [Principal engineer scope](Leadership/principal-engineer-skills/05-principal-engineer-scope.md) — calibration
5. [Your SSTAR stories](Leadership/my-stories/README.md) — quantified, rehearsed

---

## The Quality Bar

Every document in this repo is expected to meet the standard below. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full checklist and templates.

- **Concrete numbers.** QPS, storage, latency, node counts, cost per request. "Fast" and "scalable" are not answers.
- **Explicit trade-offs.** A table with both sides, a recommendation, and the condition that would change it.
- **Failure modes.** What breaks, how you detect it, what the blast radius is, and how you recover.
- **Interview framing.** What the interviewer is testing and what a strong answer sounds like.
- **No orphan claims.** Every non-obvious assertion is backed by reasoning, a production example, or a paper.
- **Navigable.** Every directory has a README; every document is linked from an index; no broken links.

If a document does not meet the bar, it is marked as a stub in its section README rather than presented as complete.

---

## How to Use This Repo

1. **Read actively.** After each design, close the file and reproduce the diagram and the three key decisions from memory.
2. **Drill out loud.** HLD and behavioral rounds are spoken exams. Time yourself.
3. **Write.** Add an ADR, a trade-off, or a story after each mock. The repo is a practice surface, not a museum.
4. **Track gaps.** Every section README ends with a gap list. Work the list, not the table of contents.

---

## The Learning Layer

The repo is being converted from a reference manual into a **three-speed learning system**:

| Time | What you get |
|---|---|
| **60 seconds** | Tension, five numbers, a five-node diagram, and the three hard problems |
| **10 minutes** | Requirements, math, write/read paths, APIs, and checkpoints |
| **45 minutes** | Deep dives, failure modes, 10× scale, a whiteboard drill, interview questions, and flashcards |

Start with the reference implementations: [URL shortener](HLD/designs/url-shortener.md), [News feed](HLD/designs/news-feed.md), [Chat / messaging](HLD/designs/chat-system.md), [Ride matching](HLD/designs/ride-matching.md), [Rate limiter](HLD/designs/rate-limiter.md), [Video streaming](HLD/designs/video-streaming.md), [Notification platform](HLD/designs/notification-platform.md), and [Ad click aggregator](HLD/designs/ad-click-aggregator.md). The page rules are in [AGENTS.md](AGENTS.md); the rollout plan, metrics, and anti-patterns are in [LEARNING_SYSTEM.md](LEARNING_SYSTEM.md).

### Your Learning Path

- [ ] [URL shortener](HLD/designs/url-shortener.md) — cache hierarchy, hot keys, code allocation
- [ ] [News feed](HLD/designs/news-feed.md) — hybrid fanout, ranking funnel, read-time deletion
- [ ] [Chat / messaging](HLD/designs/chat-system.md) — per-conversation order, dedup, multi-device sync
- [ ] [Ride matching](HLD/designs/ride-matching.md) — geospatial index, assignment invariant, surge
- [ ] [Rate limiter](HLD/designs/rate-limiter.md) — local vs global, overshoot, failure policy
- [ ] [Video streaming](HLD/designs/video-streaming.md) — transcode pipeline, CDN/ABR, DRM, egress economics
- [ ] [Notification platform](HLD/designs/notification-platform.md) — policy precedence, dedup, priority isolation, provider failover
- [ ] [Ad click aggregator](HLD/designs/ad-click-aggregator.md) — streaming, exactly-once, rollups

> [!TIP]
> The depth is not going away. The layer changes the order, the visual weight, and the recall loop so you can load the model before the details.

---

## Repository Status

| Area | State | Next action |
|---|---|---|
| AI engineering discipline layer | ✅ Added (10 docs + runnable eval harness) | Keep evals/observability examples current |
| AI/LLM HLDs | ✅ Strong (serving, agent platform, eval platform, RAG) | Add GPU fleet scheduling + safety classifier serving |
| Technologies | ✅ Strong (15 deep dives; priority stubs complete) | Add HBase, ScyllaDB, Spanner as needed |
| Classic HLD designs | ✅ Strong (7 added; URL shortener + news feed + chat + ride matching + rate limiter + ad click are learning-format references) | Add search/typeahead and payment ledger |
| Distributed systems | ✅ Deep content, ✅ five worked failure scenarios | Add Jepsen-style validation notes |
| Development best practices | ✅ Strengthened (testing, AI code review) | Add API versioning and performance engineering |
| DSA | ✅ Strong playbooks | Expand practical coding drill set |
| Reference cheatsheets | ✅ Kafka, SQL, Kubernetes, HTTP (+ Redis) | Add Git, Docker, and a glossary |
| Security | ✅ Good depth | Add supply-chain and AI security labs |

The maintained backlog lives in [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md). It records the audit, the priorities, and the acceptance criteria for each phase.

---

## Conventions

- **File naming:** `NN-kebab-case.md` inside a numbered series; descriptive kebab-case otherwise.
- **Designs:** `HLD/designs/<system>/` for multi-file designs, `HLD/designs/<system>.md` for single-file designs.
- **ADRs:** `Architecture/decisions/adr-<decision>.md`, numbered in the [ADR index](Architecture/decisions/README.md).
- **Links:** relative Markdown links only. CI-style link checking is described in [CONTRIBUTING.md](CONTRIBUTING.md).
- **Diagrams:** Mermaid preferred; ASCII acceptable when it renders better in a terminal.
- **Learning format:** flagship pages follow the three-speed contract in [AGENTS.md](AGENTS.md).

---

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). The short version:

1. Pick an item from [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md).
2. Follow the matching template (design, technology, ADR, trade-off, story).
3. Meet the quality bar; add yourself to the section index.
4. Run the link and index checks in CONTRIBUTING before opening a PR.

---

## Related

- **Content system and page structure:** [AGENTS.md](AGENTS.md)
- **Learning system, rollout, and metrics:** [LEARNING_SYSTEM.md](LEARNING_SYSTEM.md)
- **Instructions for AI assistants:** [CLAUDE.md](CLAUDE.md)
- **Improvement audit and roadmap:** [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md)
- **Content standards:** [CONTRIBUTING.md](CONTRIBUTING.md)

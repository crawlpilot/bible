# Anthropic Interview Track

Everything in this repo that targets Anthropic's loop, in the order to use it. FAANG prep (HLD, LLD, behavioral) still applies. This track adds the parts Anthropic weighs differently.

| Round (as publicly reported) | What to use | Status |
|---|---|---|
| Recruiter + hiring manager | [`why-anthropic.md`](why-anthropic.md): mission, RSP, Constitutional AI, your answers | Facts sourced; your views to fill |
| Coding: practical, multi-level | [`../../DSA/practical-coding/`](../../DSA/practical-coding/): 6 drills, tested solutions, tracker | Ready to drill |
| System design: AI infra | [`agent-execution-platform.md`](../../HLD/designs/agent-execution-platform.md), [`llm-evaluation-platform.md`](../../HLD/designs/llm-evaluation-platform.md), [`llm-serving-system-chatgpt.md`](../../HLD/designs/llm-serving-system-chatgpt.md), [`rag-system-hld.md`](../ai-architecture/rag-system-hld.md) | Ready |
| System design: classic distributed | [`../../HLD/designs/`](../../HLD/designs/), [`../../Architecture/distributed-systems/`](../../Architecture/distributed-systems/) | Classic prompts still thin (see gap audit) |
| Project deep dive | Deep-dive tables in [`../../Leadership/my-stories/`](../../Leadership/my-stories/) | 2 stories drafted |
| Behavioral / values | [`../../Leadership/my-stories/README.md`](../../Leadership/my-stories/README.md) theme matrix | 6 stories need input |

**Background reading already in the repo:** [`../llm-engineering/`](../llm-engineering/) (transformers, inference), [`../agent-workflows/`](../agent-workflows/) (agent loops, reliability), [`../prompt-engineering/02-claude-best-practices.md`](../prompt-engineering/02-claude-best-practices.md).

**Next designs to add:** GPU inference fleet scheduling (multi-model, multi-tenant, preemption), safety classifier serving in the streaming path, training data pipeline with contamination controls.

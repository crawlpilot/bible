# AI Skills

> Distilled engineering heuristics that apply to AI-assisted work. Short, opinionated, and meant to be applied rather than admired.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [andrej_karpathy_skills.md](andrej_karpathy_skills.md) | Behavioral guidelines for LLM-assisted coding: think before coding, simplicity first, surgical changes, goal-driven execution | Reduces the most common failure mode of coding agents: plausible over-engineering |

## How to Use This Section

- Read this before configuring a coding agent or writing a repository `AGENTS.md`.
- Turn the guidelines into review questions: Did the agent state assumptions? Is the diff minimal? Is success verifiable?
- Pair with [AI-assisted software engineering](../ai-engineering/09-ai-assisted-software-engineering.md) for the organizational rollout.
- Revisit after a sprint and note which guideline would have prevented a specific defect.

## Gap List

- Repository `AGENTS.md` template with build/test/review commands
- Prompt patterns for planning and verification
- Examples of agent diffs that violate each guideline
- A checklist for reviewing agent-generated tests

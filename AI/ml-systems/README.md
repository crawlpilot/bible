# ML Systems

> The platform side of AI: training, features, registry, serving, monitoring, and the trade-offs of running models yourself. This is the layer that turns a model into a repeatable production capability.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [ml-platform-architecture.md](ml-platform-architecture.md) | Feature store (offline/online, point-in-time correctness), training orchestration, experiment tracking, model registry, serving patterns, monitoring, governance, capacity | The consistency contract between training and serving; the core platform design |
| [ml-observability-monitoring.md](ml-observability-monitoring.md) | Four monitoring layers, data/concept drift, silent degradation, delayed labels, alerting | Models fail silently; this is how you detect it |
| [ollama-local-models-finetuning.md](ollama-local-models-finetuning.md) | Ollama internals, quantization (GGUF/Q4/Q8), LoRA/QLoRA, local vs cloud decision | When to run locally: residency, latency, cost, customization |

## Reading Order

1. [ML platform architecture](ml-platform-architecture.md) — the system map
2. [ML observability](ml-observability-monitoring.md) — how it fails
3. [Ollama and local models](ollama-local-models-finetuning.md) — a concrete deployment option
4. [Model selection and economics](../ai-engineering/06-model-selection-routing-and-economics.md) — build vs buy
5. [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) — inference at scale

## How to Use This Section

- For any ML design, state the feature freshness SLA and the training-serving skew test.
- Ask where labels come from and how delayed they are; that determines detection latency.
- Decide build vs buy explicitly, with utilization numbers.
- Treat the model registry as the source of truth; no deploy without a version and a rollback target.

## Gap List

- Worked point-in-time join example with SQL
- Feature store comparison (Feast, Vertex, SageMaker, Tecton)
- Training pipeline code (Ray/Kubeflow) with checkpointing
- Model card and governance template
- Cost model for a 50K QPS feature store and serving fleet

# ML Platform Architecture — Feature Store, Training, Registry, Serving

> **Key insight.** An ML platform is not a pile of tools. It is a **contract between training and serving**: the same feature definition must produce the same value online and offline, at the same point in time, with lineage from a prediction back to the data and model that produced it. Most "model quality" incidents are actually platform consistency incidents.

---

## What the Platform Owns

| Capability | Question it answers | Primary artifact |
|---|---|---|
| Data ingestion | Where does training data come from? | Versioned datasets, lineage |
| Feature store | How is a feature defined and served consistently? | Feature definitions, offline/online stores |
| Training orchestration | Can we reproduce a training run? | Pipeline, config, checkpoint |
| Experiment tracking | Which run produced this model? | Metrics, params, artifacts |
| Model registry | What is deployed, where, and why? | Versioned model + approval |
| Serving | How do we serve batch, real-time, and streaming predictions? | Endpoints, batch jobs |
| Monitoring | Is the model still right? | Drift, quality, bias metrics |
| Governance | Who approved this, and what data touched it? | Model card, audit trail |

The platform is a **product for ML engineers**. If it is harder to use than a notebook and a cron job, teams will bypass it.

---

## Architecture

```mermaid
flowchart LR
    SRC[Sources: DB, logs, events] --> ING[Ingestion<br/>batch + stream]
    ING --> OFF[(Offline store<br/>warehouse / Parquet)]
    ING --> ON[(Online store<br/>Redis / Cassandra)]
    OFF --> TF[Training pipeline<br/>feature retrieval + point-in-time join]
    TF --> TR[Training jobs<br/>GPU / distributed]
    TR --> EXP[Experiment tracking]
    TR --> REG[(Model registry)]
    REG --> DEP[Deployment<br/>batch / real-time / streaming]
    ON --> DEP
    DEP --> MON[Monitoring<br/>drift, quality, bias]
    MON --> ALERT[Alerts / retraining trigger]
    ALERT --> TF
    DEP --> LOG[(Prediction logs)]
    LOG --> OFF
```

### The consistency contract

```
Training:  feature_value = f(entity, event_timestamp)
Serving:   feature_value = f(entity, request_timestamp)
```

If those two expressions can diverge, the model is trained on a distribution it will never see in production. That is **training-serving skew**, and it is the platform's core responsibility.

---

## Feature Store

### Why a feature store

Without one:

- Every team re-implements the same aggregations.
- Offline features are computed in Spark, online features in a service, and they disagree.
- Point-in-time correctness is ignored, leaking future data into training.
- Feature discovery is tribal knowledge; duplicate work proliferates.

### Offline store

| Property | Design |
|---|---|
| Storage | Parquet on object store + warehouse (BigQuery/Snowflake/ClickHouse) |
| Layout | Partition by event date; cluster by entity ID |
| Retrieval | Point-in-time join: latest value with `event_ts <= label_ts` |
| Backfill | Recompute from raw events; versioned feature definitions |
| Retention | 1–3 years depending on label window; raw events longer |

**Point-in-time correctness** is non-negotiable. A feature computed with data that arrived after the label timestamp leaks the future and inflates offline metrics. The join must be `AS OF` the label time, not the latest value.

### Online store

| Property | Design |
|---|---|
| Storage | Redis / Cassandra / DynamoDB; low-latency KV |
| Latency | p99 < 10 ms at 100K QPS |
| Freshness | Streaming features < 1 min; batch features hourly/daily |
| Schema | Entity key → feature vector, versioned |
| TTL | Per feature; stale features must not be served silently |
| Fallback | Default value + `feature_missing` flag; never block the request |

### Feature definition

```yaml
name: user_30d_order_count
entity: user_id
dtype: int64
offline:
  source: orders
  aggregation: count
  window: 30d
  timestamp_column: order_created_at
online:
  sink: redis
  freshness: 5m
owner: growth-ml
description: Number of orders in the trailing 30 days, excluding cancellations.
```

The definition is code-reviewed like an API. Changing it is a breaking change for every model that depends on it; version it and migrate deliberately.

### Freshness SLAs

| Feature class | Freshness | Examples |
|---|---|---|
| Static | Days | User profile, merchant category |
| Batch | 1–24 h | Daily aggregates, risk scores |
| Streaming | Seconds–minutes | Session counts, recent transactions |
| Real-time | Per request | Cart value, current location |

A model's quality is bounded by the freshness of its features. Document the SLA; alert when it is missed.

---

## Training Orchestration

| Concern | Design |
|---|---|
| Pipeline | DAG of data validation → feature retrieval → train → evaluate → register |
| Reproducibility | Pin code SHA, data snapshot, feature versions, hyperparameters, seed, environment image |
| Compute | GPU pool with queueing; preemptible for experiments; reserved for production retrains |
| Checkpointing | Every N steps; resume on preemption; keep the best and the last |
| Distributed | Data parallel (DDP/FSDP) for most; model parallel for large models |
| Data validation | Schema, distribution, null rate, label leakage checks before training |
| Evaluation | Holdout + slice metrics + calibration + fairness checks |
| Artifacts | Model weights, preprocessing, tokenizer, config, eval report, signature |

A training run without a data snapshot is not reproducible, even if the code is pinned. The data is part of the artifact.

---

## Model Registry

| Field | Why |
|---|---|
| Model ID + version | Immutable identity |
| Training run ID | Lineage to data, code, and hyperparameters |
| Artifact URI + checksum | Integrity |
| Signature (input/output schema) | Safe serving |
| Metrics + eval report | Promotion evidence |
| Stage | `staging`, `canary`, `production`, `archived` |
| Approvals | Who promoted it and why |
| Rollback target | Previous production version |
| Model card | Intended use, limitations, bias, eval data |

Promotion is a **reviewed change**, not a file copy. A model that cannot be rolled back in one step is not production-ready.

---

## Serving Patterns

| Pattern | Latency | Use | Design notes |
|---|---|---|---|
| **Batch** | Hours | Churn scores, daily recommendations | Spark/Ray; write to warehouse/KV |
| **Real-time** | 10–100 ms | Fraud, ranking, personalization | Feature fetch + model inference in one SLO |
| **Streaming** | 100 ms–seconds | Event-driven decisions | Flink/Kafka; stateful features |
| **Edge** | < 10 ms | On-device | Quantized model; limited features |

### Real-time request path

```
request → auth → feature fetch (online store, 5–10 ms)
        → preprocessing → model inference (5–50 ms)
        → postprocessing → response
        → async prediction log
```

The p99 budget must include feature fetch. A 5 ms model behind a 50 ms feature lookup is a 55 ms system.

### Deployment strategies

- **Shadow:** run the new model on live traffic without serving its output; compare.
- **Canary:** 1–5% traffic; guardrail metrics; auto-rollback.
- **A/B:** statistical comparison with pre-registered metrics.
- **Multi-armed bandit:** for recommendation/ranking, with guardrails.
- **Interleaving:** for ranking, more sensitive than A/B at small samples.

---

## Monitoring

| Layer | Metric | Alert |
|---|---|---|
| Data | Null rate, schema, range, freshness | Threshold breach |
| Features | Distribution drift (PSI/KL), missing rate | PSI > 0.2 or missing > 1% |
| Predictions | Score distribution, positive rate | 3σ shift day over day |
| Outcomes | Accuracy, AUC, calibration, business KPI | Degradation beyond CI |
| Fairness | Group-level performance | Disparity beyond policy |
| System | Latency, error rate, saturation | SLO burn |
| Lineage | Model version, feature version | Unexpected change |

**Label delay** is the hard part. Fraud labels arrive weeks later; click labels in minutes. Use proxy metrics and delayed-label pipelines; do not wait for ground truth to detect a problem.

### Drift is not always a problem

A shift in the input distribution may be benign (seasonality) or harmful (new fraud pattern). Alert on **performance degradation** where labels exist, and on **distribution change** as a leading indicator to investigate. Retrain triggers should combine both.

---

## Governance

- **Lineage:** every prediction can be traced to model version, feature versions, and input data snapshot.
- **Model cards:** intended use, training data, eval results, limitations, bias analysis.
- **Access control:** who can promote, who can view sensitive features, who can export.
- **PII:** minimize, hash, retain per policy, support deletion across features and logs.
- **Audit:** immutable record of promotions, rollbacks, and config changes.
- **Retention:** model artifacts, prediction logs, and training data per regulatory policy.

---

## Capacity and Cost

**Assumptions:** 50K prediction QPS, 200 features per request, 10 KB feature vector, 1M models in registry (most archived).

| Component | Sizing | Notes |
|---|---|---|
| Online feature store | 6-node Redis cluster, 64 GB each | ~100K ops/s per node; replicate |
| Real-time serving | 20 × 8 vCPU / 1 GPU (N+2) | Autoscale on QPS and p99 |
| Batch scoring | 100-node Spark/Ray cluster, ephemeral | Spot instances |
| Training | 32–64 GPUs, queue + preemption | Reserved for production retrains |
| Registry metadata | Postgres HA | Small; artifact store in S3 |
| Prediction logs | Kafka → lake, 50K × 1 KB = 50 MB/s | Sample if needed |

Cost control: spot for batch/training, reserved for serving, feature TTLs to bound storage, model archival, and per-team quotas.

---

## Build vs Buy

| Capability | Build | Buy | Default |
|---|---|---|---|
| Feature store | High control, high cost | Managed (Vertex, SageMaker, Feast + Redis) | Managed/OSS until scale forces custom |
| Training orchestration | Kubeflow/Ray/Airflow | Vertex/SageMaker/Databricks | Use the cloud-native option |
| Experiment tracking | MLflow | W&B | MLflow for cost; W&B for UX |
| Model registry | MLflow/custom | Vertex/SageMaker | Use the serving platform's registry |
| Serving | KServe/Triton/vLLM | Vertex/SageMaker | Triton/KServe for multi-framework |
| Monitoring | Evidently + Grafana | Arize/Fiddler | Start OSS; buy for scale |

The platform should be **boring**. Differentiated value comes from models and data, not from a bespoke feature store.

---

## Failure Modes

| Failure | Impact | Mitigation |
|---|---|---|
| Training-serving skew | Offline metrics lie; production quality drops | Shared feature definitions; skew tests; shadow |
| Future leakage | Inflated offline AUC | Point-in-time joins; label-time audit |
| Stale online features | Wrong predictions | Freshness SLA; `feature_missing` flag; alert |
| Registry drift | Unknown model in production | Immutable versions; deploy only from registry |
| Feature backfill breaks | Models trained on different data | Versioned definitions; reproducible backfills |
| No rollback | Prolonged incident | Keep previous artifact; one-step rollback |
| Label delay hides regression | Slow detection | Proxy metrics; delayed-label pipeline |
| GPU contention | Retrains late | Priority queue; reserved capacity |
| PII in features/logs | Compliance incident | Minimization, hashing, retention, deletion |

---

## Interview Callout

> **"Design an ML platform for 50 teams."**
>
> "It is a consistency and lineage system, not a tool catalog. Data lands in a lake and a warehouse; a feature store defines features once and materializes them offline and online with point-in-time correctness. Training pipelines pin code, data snapshot, feature versions, and environment, and write to an experiment tracker and model registry. Serving pulls features from the online store with a p99 under 10 ms and loads only registry-approved models. Every prediction is logged with model and feature versions, so monitoring can separate data drift from model drift. Promotion is a reviewed change with canary and one-step rollback. Governance covers lineage, model cards, PII, and audit. The platform's success metric is the fraction of models that can be reproduced and rolled back, not the number of tools it offers."

> **"How do you prevent training-serving skew?"**
>
> "One feature definition, two materializations, and a test that compares them. The offline join is point-in-time correct; the online store is keyed by entity and served with a freshness SLA. I run a skew job that samples entities, computes the feature from raw events, and compares it to the online value within tolerance. If they diverge, the feature does not ship. I also log feature versions with every prediction so a regression can be traced to a specific materialization."

> **"Your offline AUC is 0.92 and production is 0.71. What do you check?"**
>
> "First, leakage: was the offline join using data after the label timestamp? Second, skew: are the online features computed the same way, with the same freshness? Third, population: is production traffic different from the training sample, and did the model see that segment? Fourth, labels: is the production label definition the same as training? Fifth, calibration: AUC can hold while the score distribution shifts. I would compare feature distributions and slice metrics before retraining, because retraining on a leaky pipeline just reproduces the problem."

---

## Related

- [AI engineering stack](../ai-engineering/01-ai-engineering-stack.md) — where the model sits in the product
- [Model selection and economics](../ai-engineering/06-model-selection-routing-and-economics.md) — serving cost trade-offs
- [ML observability](ml-observability-monitoring.md) — monitoring deep dive
- [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) — inference-specific serving
- [Feature store in the technologies index](../../technologies/README.md) — storage choices

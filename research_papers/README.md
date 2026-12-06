# Research Papers

> Deep dives on papers that changed how production systems are built, written to connect the original contribution to interview design questions. Read the paper first, then use the summary to recover the argument, numbers, and limitations.

## Documents

| File | Paper | What it covers | Interview connection |
|---|---|---|---|
| [spanner-googles-globally-distributed-database.md](spanner-googles-globally-distributed-database.md) | Spanner: Google's Globally-Distributed Database (OSDI 2012) | TrueTime and clock uncertainty, Paxos groups, externally consistent transactions, SQL over sharded data, placement, and the production systems it runs. | The reference answer for global strong consistency, multi-region design, and why CAP is not a simple two-way choice. |
| [attention-is-all-you-need.md](attention-is-all-you-need.md) | Attention Is All You Need (NeurIPS 2017) | RNN limitations, scaled dot-product and multi-head self-attention, positional encoding, encoder/decoder blocks, and complexity trade-offs. | The architecture behind every LLM design question, from KV-cache memory to batching and inference latency. |

## Reading Order

1. [spanner-googles-globally-distributed-database.md](spanner-googles-globally-distributed-database.md) — read before any multi-region or global-consistency design; it gives you the TrueTime argument and its assumptions.
2. [attention-is-all-you-need.md](attention-is-all-you-need.md) — read before AI infrastructure or LLM serving designs; it explains where the compute and memory actually go.

## How to Use This Section

- Read the abstract, the problem statement, and the evaluation before the full paper; then read the summary to check what you missed.
- For each paper, write the one idea that survived into production, the assumption it depends on, and the cost it accepts.
- Connect Spanner to the HLD trade-offs on consistency and multi-region, and the Transformer to KV-cache, context-window, and GPU capacity estimates.
- Be able to explain the paper in five minutes to a strong senior engineer, including one limitation the authors acknowledge.
- Produce a one-page "paper to design decision" note: what it changes in your architecture, and when you would not use it.

## Gap List

- Only two papers are covered; Dynamo, Bigtable, MapReduce, Kafka, Raft, and Zanzibar are referenced across the repository but have no dedicated deep dive here.
- No guidance on how to read a systems paper efficiently, including which sections to skim and which claims to verify.
- No follow-up reading list that traces each paper's descendants and the production systems that replaced or extended it.
- No worked critique of either paper's limitations, which is how interviewers test whether you understand rather than recite.

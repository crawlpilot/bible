# Grokking Summaries

> Summaries of the Grokking series plus a Linux reference, kept separate from the general book summaries because they are structured as interview courses. Use the basic volume to build the framework, the advanced volume for infrastructure depth, and the Linux volume as a reference.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [grokking-system-design-interview.md](grokking-system-design-interview.md) | The seven-step design framework, requirements and estimation, building blocks, and 15 production-scale case studies with interview mapping. | The fastest way to build a repeatable structure for a 45-minute design interview. |
| [grokking-advanced-system-design-interview.md](grokking-advanced-system-design-interview.md) | Dynamo, Cassandra, Kafka, GFS/HDFS, and ZooKeeper studied from their papers, plus the distributed systems patterns they share. | Moves from drawing components to explaining why the infrastructure is built that way. |
| [linux-ubuntu-bible.md](linux-ubuntu-bible.md) | Linux history and architecture, kernel internals, boot, permissions, processes, networking, storage, systemd, monitoring, hardening, performance tuning, containers, and quick-reference cards. | Production diagnosis and infrastructure design assume Linux fluency that interviews rarely teach explicitly. |

## Reading Order

1. [grokking-system-design-interview.md](grokking-system-design-interview.md) — learn the framework before collecting more case studies.
2. [grokking-advanced-system-design-interview.md](grokking-advanced-system-design-interview.md) — add the infrastructure internals that principal interviews probe.
3. [linux-ubuntu-bible.md](linux-ubuntu-bible.md) — keep as a reference and drill the sections tied to incidents you have actually seen.

## How to Use This Section

- Practice the seven-step framework on three unfamiliar prompts before reading the case studies; compare your structure, not your component list.
- For each advanced system, write the design goal, the key mechanism, the failure it tolerates, and the cost it accepts.
- Use the Linux reference for incident drills: process stuck in D state, disk full, OOM kill, DNS failure, and a service that will not start under systemd.
- Convert each case study into a 10-minute whiteboard outline with estimation, API, data model, bottleneck, and failure mode.
- Cross-check the summaries against the repository's own designs and trade-offs; the courses simplify, and interviewers probe the simplifications.

## Gap List

- No summary of the Grokking Object-Oriented Design course, even though its PDF is in the repository.
- No errata or age note for the Linux material, whose package, systemd, and Ubuntu LTS details change between releases.
- No drill set or timed exercises for the case studies; the summaries explain designs but do not test recall under interview conditions.
- No mapping from each Grokking case study to the corresponding repository design or trade-off file.

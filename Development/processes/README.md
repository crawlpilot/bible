# Engineering Processes

> The operating processes that keep production systems reliable: SLOs, observability, incident response, on-call, capacity planning, launch review, change management, and debt management. Read the reliability foundation first, then the processes that depend on it.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [slo-definition-process.md](slo-definition-process.md) | The SLA/SLO/SLI/error-budget hierarchy, SLI formulas by service type, target setting, burn-rate alerting, and review cadence. | SLOs are the shared language between engineering and product for reliability investment. |
| [observability-incident-continuous-improvement.md](observability-incident-continuous-improvement.md) | Metrics, logs, traces, and events; diagnostic workflows; alert design and anti-patterns; the incident cycle; blameless post-mortems; tooling. | A system you cannot debug in production is not production-ready, and this is the longest treatment of the loop. |
| [incident-response-playbook.md](incident-response-playbook.md) | SEV-0 through SEV-4 definitions, incident commander and technical lead roles, mitigation hierarchy, escalation, and status communication. | The operational document you actually use at 3 a.m., and a frequent behavioral interview source. |
| [post-mortem-template.md](post-mortem-template.md) | When a post-mortem is required, the blameless principle, a fill-in template, root-cause and contributing-factor sections, and action-item tracking. | Turns an incident into systemic change instead of a blame exercise. |
| [on-call-rotation-design.md](on-call-rotation-design.md) | Follow-the-sun, primary/secondary, and business-hours coverage models; rotation sizing, escalation, compensation, and burnout metrics. | On-call health determines whether reliability work is sustainable and whether engineers stay. |
| [capacity-planning.md](capacity-planning.md) | Resource inventory, demand forecasting, headroom versus provisioning lead time, load-to-resource mapping, bottleneck identification, event and data-growth models, and anti-patterns. | Prevents the outage that happens because capacity was ordered after it was needed. |
| [production-readiness-review.md](production-readiness-review.md) | The pre-launch PRR gate across architecture, observability, alerting and on-call, capacity, failure handling, security, and rollout, plus anti-patterns and sign-off. | Catches missing observability, failure handling, and ownership before customers do. |
| [change-management-process.md](change-management-process.md) | Risk as blast radius times reversibility, standard/normal/emergency/major change categories, database migration safety, change windows, rollback protocol, and communication. | Most outages are caused by change; the process makes risk visible and reversible. |
| [technical-debt-management.md](technical-debt-management.md) | Debt categories (deliberate, invisible, inadvertent), leading and lagging metrics, inventory and prioritization, payback patterns, stakeholder communication, and anti-patterns. | Makes debt a managed investment rather than an invisible drag on velocity and reliability. |

## Reading Order

1. [slo-definition-process.md](slo-definition-process.md) — defines the target every other process protects.
2. [observability-incident-continuous-improvement.md](observability-incident-continuous-improvement.md) — explains how you know the target is at risk.
3. [incident-response-playbook.md](incident-response-playbook.md) — defines what happens when it is breached.
4. [post-mortem-template.md](post-mortem-template.md) — converts the incident into learning and tracked action.
5. [on-call-rotation-design.md](on-call-rotation-design.md) — makes the response model sustainable.
6. [capacity-planning.md](capacity-planning.md) — prevents saturation before it becomes an incident.
7. [production-readiness-review.md](production-readiness-review.md) — gates new services against all of the above.
8. [change-management-process.md](change-management-process.md) — controls the risk introduced by every deployment.
9. [technical-debt-management.md](technical-debt-management.md) — addresses the slow-burning cause behind many incidents.

## How to Use This Section

- Adopt one process at a time; start with SLOs and observability, because incident and capacity decisions depend on them.
- For each process, write the trigger, owner, required artifacts, exit criteria, and escalation path before writing tooling.
- Run a tabletop incident using the playbook, then grade detection, mitigation, communication, and follow-through.
- Produce a launch packet for one real service: SLO, dashboards, alerts, runbooks, capacity estimate, rollback plan, and on-call owner.
- Review the process set quarterly and delete steps that no longer change a decision; process debt is as real as code debt.

## Gap List

- No release-engineering or deployment-pipeline process file, despite deployment being the most common change event.
- No chaos-engineering or game-day process to validate failure assumptions before they are tested in production.
- No error-budget policy template that states exactly what happens when a service exhausts its budget.
- No ownership and team-topology process for assigning services, on-call, and escalation paths across an organization.

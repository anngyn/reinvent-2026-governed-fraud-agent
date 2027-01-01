---
title: "Production checklist"
weight: 50
chapter: false
pre: "<b>5. </b>"
---

- Every DuckDB workgroup enforces `max-dpu-count`, alarms on DPU use, and counts failed queries, since each failure costs about three successful probes.
- Probes are fixed SQL with execution parameters, and every query is polled for its real status.
- Execution roles include `glue:GetCatalog` for Iceberg.
- Every runtime has a workload identity template, and resource policies deny the role when the identity doesn't match.
- CloudTrail goes to CloudWatch Logs, so you can count sessions per `onBehalfOf.subject`.
- Each PR gets an owner-tagged branch with a TTL, the migration user owns its tables, and the CI session name stays constant.
- Card actions run under Dogwood policies whose properties are **Verified** and whose replays you've read, after a log-only period. Amounts come from tools, not from the agent.

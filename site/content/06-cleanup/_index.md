---
title: "Clean up"
weight: 60
chapter: false
pre: "<b>6. </b>"
---

[`cleanup.sh`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/06-cleanup/cleanup.sh) deletes branches (as their owner), the cluster, both runtimes, the template and provider (`aws iam delete-workload-identity-template --workload-identity-template-arn …` and `delete-workload-identity-provider`, CLI 2.44+), the role, the Glue database, the workgroup, and both buckets. Greenlight's results bucket is versioned: empty it in the console before deleting it. Also remove the EC2 host you used for `psql`.

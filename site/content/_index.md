---
title: "Build a Governed Fraud-Investigation Agent"
weight: 1
chapter: false
---

![Build a governed fraud agent on AWS](ws-00-cover.jpg)

The [re:Invent 2026 recap](https://builder.aws.com/content/3NzcYQ68OuiHgH6odI4zHM5KWL8/reinvent-2026-recap-agents-are-the-new-super-users-of-cloud-infrastructure) argued that agents are the new super users of cloud infrastructure. This workshop puts that argument to work. You build one fraud-investigation agent and harden it with four of the launches, one module per problem:

| Module | Problem | Launch |
|---|---|---|
| 1 | One alert fans out into a burst of queries | Amazon Athena powered by DuckDB |
| 2 | A shared role hides which agent acted | IAM agent and workload identity on AgentCore Runtime |
| 3 | Agents and PRs share one staging database | Aurora PostgreSQL database branching |
| 4 | Rules in a prompt can be talked around | AWS Greenlight for Agents |

All four are in preview. I ran every module in a fresh lab account in December 2026, and this version shows what actually came back, including the places where my first draft, written from the docs alone, was wrong.

I wrote the first draft of this workshop from the documentation. Then I ran it, and several things didn't work as written: a Glue permission the role needed, a CLI flag that doesn't exist, a CloudTrail query that printed nothing. The biggest surprise was Greenlight. On its first pass it left out both of my main rules, because my procedure never said how long a case lasts.

**Level:** 300+. You should be comfortable with the AWS CLI, IAM policies, Python, and SQL.

**Code:** every file referenced here is in [github.com/anngyn/reinvent-2026-governed-fraud-agent](https://github.com/anngyn/reinvent-2026-governed-fraud-agent).

**Time and cost:** about 3 hours. You pay for Athena DPUs, a Serverless v2 Aurora cluster that pauses at 0 ACU, short-lived branches, AgentCore Runtime sessions, Bedrock calls, a small EC2 host for `psql`, and S3. Module 6 removes everything.

The whole run cost **$0.37** in AWS usage according to Cost Explorer (28–30 December 2026), all covered by the new account's credits. RDS was $0.21 of it, VPC $0.06, AgentCore $0.04, and Cost Explorer's own API calls $0.04.

![Workshop architecture](ws-01-architecture.jpg)

## Architecture


The agent, `fraud_investigator`, runs on AgentCore Runtime. For an alert on a card it:

1. Runs parallel, parameterized probes against an Iceberg table through an Athena DuckDB workgroup (Module 1).
2. Writes a case report to an S3 bucket that only this agent's identity can write to, although another agent shares its IAM role (Module 2).
3. Stores cases in Aurora PostgreSQL, whose schema changes are tested on a branch per pull request (Module 3).
4. Freezes cards and issues refunds only as Dogwood policies allow, which Greenlight writes and proves (Module 4).

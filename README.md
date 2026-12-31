# A governed fraud-investigation agent on AWS (re:Invent 2026 previews)

Code for the Builder Center workshop *"Workshop (Level 300+): Build a Governed Fraud-Investigation
Agent with re:Invent 2026 Launches"*. Each folder is one module. Everything here was run in a
lab account in `us-east-2` in December 2026. Account IDs are replaced with `<ACCOUNT_ID>`.

All four services are in preview and may change.

**Workshop site:** https://anngyn.github.io/reinvent-2026-governed-fraud-agent/ (source in `site/`, built with Hugo and the relearn theme).

| Folder | Module | What it shows |
|---|---|---|
| `01-athena-duckdb/` | Athena powered by DuckDB | DPU-capped workgroup, 2M-row Iceberg table, parameterized fan-out probes |
| `02-agent-identity/` | IAM agent and workload identity | Strands agent on AgentCore Runtime V2; a second agent shares the role and is denied by the bucket |
| `03-aurora-branching/` | Aurora PostgreSQL branching | Owner-tagged branch per PR, IAM auth, schema grants a migration user really needs |
| `fraud-governance/` | AWS Greenlight for Agents | Rule documents, a No Target schema, and the verified Dogwood policy set (version 1) |
| `06-cleanup/` | Clean up | Deletes everything the workshop creates |

## Requirements

- AWS CLI **2.44 or later** (2.36 lacks `aws rds create-branch` and the IAM workload identity commands), boto3 1.45+
- Python 3.13 and [uv](https://docs.astral.sh/uv/), `jq`
- A host inside the VPC for `psql` (Module 3)
- For Greenlight: Rust 1.97.1, `dogwood-cli` 1.1.0, and a coding agent (Kiro CLI, Claude Code, or Codex)
- A Bedrock model you can call. On a new account, check quotas first: tokens per day can start at 0.

```bash
export AWS_REGION=us-east-2
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export DATA_BUCKET=fraud-lab-data-$ACCOUNT_ID CASE_BUCKET=fraud-lab-cases-$ACCOUNT_ID
```

## Module 1

```bash
cd 01-athena-duckdb
# create the workgroup (see the article, 1.1), then run each statement of load.sql:
./run_sql.sh "<statement>"
python -c "import investigate, json; print(json.dumps(investigate.fan_out('card-00042')))"
```

## Module 2

1. Create the provider and template (article, 2.1).
2. Create `AgentExecutionRole` from `iam/agent-execution-trust.json` and `iam/agent-execution-policy.json`
   (replace `<ACCOUNT_ID>`, Region and bucket names).
3. Build `agent/` into an arm64 zip, upload it, and run `agent/create_runtime.py`. Do the same for
   `report_helper/`.
4. Apply `iam/case-bucket-policy.json` to the case bucket.
5. `python invoke.py <runtime ARN>` for each runtime. `fraud_investigator` writes to `cases/`;
   `report_helper`, with the same role, is denied.

The agent reads `MODEL_ID` (default `us.anthropic.claude-haiku-4-5-20251001-v1:0`) and `CASE_BUCKET`
from its environment.

## Module 3

Create the parent cluster (article, 3.1), run `schema.sql` on it as the master user, attach
`branch-owner-policy.json` to your CI and coding-agent roles, then create a branch and run
`pr-128-migration.sql` on it with an IAM auth token.

## Module 4

From `fraud-governance/`, start your coding agent with the Greenlight plugin and type
`govern my agent`. Choose No Target and give it `tools.json` as the schema. `policy-v1.dw` and
`policies-v1.md` are the version I approved after three rounds; the article explains each round.

## Clean up

```bash
AWS_REGION=us-east-2 ./06-cleanup/cleanup.sh
```

Empty and delete Greenlight's versioned results bucket (`greenlight-results-<account>-<region>`)
in the console, and remove the host you used for `psql`.

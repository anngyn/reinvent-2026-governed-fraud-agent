---
title: "Prerequisites"
weight: 5
chapter: false
pre: "<b></b>"
---

- A sandbox account and an admin profile for setup. **Region `us-east-2`**, where all four previews overlap (Aurora branching is only in Ohio, Frankfurt, and Mumbai).
- **AWS CLI 2.44 or later.** My 2.36 had neither `aws rds create-branch` nor the `aws iam *-workload-identity-*` commands. boto3 1.45 has all the APIs.
- Python 3.13, [uv](https://docs.astral.sh/uv/), `jq`, and a Mac or Linux machine with a coding agent (Kiro CLI, Claude Code, or Codex) for Greenlight.
- **A Bedrock model you can actually call.** On a new account, check this first: Amazon Ergo was "not available for this account", Claude needed the Anthropic use case form, and every model's tokens-per-day quota was 0 until a support case raised it. The agent reads `MODEL_ID` and defaults to Claude Haiku 4.5.

```bash
export AWS_REGION=us-east-2
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export DATA_BUCKET=fraud-lab-data-$ACCOUNT_ID CASE_BUCKET=fraud-lab-cases-$ACCOUNT_ID
aws s3 mb s3://$DATA_BUCKET && aws s3 mb s3://$CASE_BUCKET
```

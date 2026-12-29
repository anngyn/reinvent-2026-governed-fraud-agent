#!/usr/bin/env bash
# Deletes everything the workshop creates. Needs AWS CLI 2.44 or later (older versions
# don't have the delete-branch or delete-workload-identity-* commands).
# Usage: AWS_REGION=us-east-2 ./cleanup.sh
set -uo pipefail
export AWS_REGION=${AWS_REGION:-us-east-2}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
DATA_BUCKET=fraud-lab-data-$ACCOUNT_ID
CASE_BUCKET=fraud-lab-cases-$ACCOUNT_ID
run() { echo "+ $*"; "$@" || echo "  (failed or already gone)"; }

echo "== Module 3: branches, then the cluster (no final snapshot: lab data only)"
for b in $(aws rds describe-branches --db-cluster-identifier fraud-cases \
             --query 'Branches[].BranchName' --output text 2>/dev/null); do
  # delete-branch takes the cluster and the branch NAME; there is no --branch-arn.
  # Run it as the principal that created the branch: the branch-owner policy only lets
  # the same ${aws:userid} (role + session name) delete it.
  run aws rds delete-branch --db-cluster-identifier fraud-cases --branch-name "$b"
done
run aws rds delete-db-instance --db-instance-identifier fraud-cases-1
run aws rds wait db-instance-deleted --db-instance-identifier fraud-cases-1
run aws rds delete-db-cluster --db-cluster-identifier fraud-cases --skip-final-snapshot

echo "== Module 2: runtimes, template, provider, role"
for id in $(aws bedrock-agentcore-control list-agent-runtimes \
              --query 'agentRuntimes[?agentRuntimeName==`fraud_investigator` || agentRuntimeName==`report_helper`].agentRuntimeId' \
              --output text); do
  run aws bedrock-agentcore-control delete-agent-runtime --agent-runtime-id "$id"
done
run aws iam delete-workload-identity-template \
  --workload-identity-template-arn "arn:aws:iam::$ACCOUNT_ID:workload-identity-template/fraud-runtimes"
run aws iam delete-workload-identity-provider \
  --workload-identity-provider-arn "arn:aws:iam::$ACCOUNT_ID:workload-identity-provider/fraud-lab"
run aws iam delete-role-policy --role-name AgentExecutionRole --policy-name fraud-agent
run aws iam delete-role --role-name AgentExecutionRole

echo "== Module 1: tables and workgroup (DROP TABLE removes catalog entries only)"
run aws glue delete-database --name fraud_lab
run aws athena delete-work-group --work-group fraud-agent-wg --recursive-delete-option

echo "== Buckets (versioned Greenlight bucket needs its versions removed first)"
run aws s3 rb "s3://$DATA_BUCKET" --force
run aws s3 rb "s3://$CASE_BUCKET" --force
echo "Greenlight's results bucket greenlight-results-$ACCOUNT_ID-$AWS_REGION is versioned and"
echo "expires its objects on its own; empty it in the S3 console (Empty) before deleting it."

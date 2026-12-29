#!/usr/bin/env bash
# usage: ./run_sql.sh "SQL" [execution-parameters...]
set -euo pipefail
SQL="$1"; shift
ARGS=(--work-group fraud-agent-wg
      --query-execution-context Catalog=AwsDataCatalog,Database=fraud_lab
      --query-string "$SQL")
[ $# -gt 0 ] && ARGS+=(--execution-parameters "$@")
QID=$(aws athena start-query-execution "${ARGS[@]}" --query QueryExecutionId --output text)
while :; do
  STATE=$(aws athena get-query-execution --query-execution-id "$QID" \
          --query QueryExecution.Status.State --output text)
  case "$STATE" in
    SUCCEEDED) aws athena get-query-results --query-execution-id "$QID" --query "ResultSet.Rows[].Data[].VarCharValue" --output text; exit 0;;
    FAILED|CANCELLED) aws athena get-query-execution --query-execution-id "$QID" \
          --query QueryExecution.Status.AthenaError; exit 1;;
  esac
  sleep 1
done

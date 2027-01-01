---
title: "An analytics engine built for fan-out"
weight: 10
chapter: false
pre: "<b>1. </b>"
---

A human analyst runs one query, reads it, and runs the next. The agent fires a burst of them per alert. Athena powered by DuckDB sizes serverless workers per query, and your data stays in S3 and the Glue Data Catalog.

## 1.1 A DuckDB workgroup with a hard compute cap

On a DuckDB workgroup, `BytesScannedCutoffPerQuery` is accepted but **not enforced**, so the brake on a runaway query is a DPU limit. `EnforceWorkGroupConfiguration` stops clients from overriding it.

```bash
aws athena create-work-group --name fraud-agent-wg --configuration '{
  "EngineVersion": { "SelectedEngineVersion": "DuckDB" },
  "EnforceWorkGroupConfiguration": true,
  "EngineConfiguration": { "Classifications": [
    { "Name": "athena-execution-properties",
      "Properties": { "min-dpu-count": "0.25", "max-dpu-count": "16" } } ] } }'
```

This worked as written. `get-work-group` showed `EffectiveEngineVersion: DuckDB` and managed query results turned on, so no results bucket is needed. Things to know:

- Without an engine version, automatic selection runs engine v3 and never picks DuckDB.
- The first DuckDB workgroup creates the `AWSServiceRoleForAmazonAthena` service-linked role, so you need `iam:CreateServiceLinkedRole`.
- DPU values are multiples of 0.25 (multiples of 4 above 16). A query spreads across workers only when `max-dpu-count` is 8 or more.

## 1.2 Load the table, and the trap in `StartQueryExecution`

[`run_sql.sh`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/01-athena-duckdb/run_sql.sh) starts a query and polls it. The polling matters: **`StartQueryExecution` returns success for invalid SQL.** I sent `SELEC nonsense FROM nowhere`; the CLI exited 0 with a query ID, and only polling showed `FAILED: syntax error at or near "SELEC"`.

In DuckDB a database is a schema. Run `CREATE SCHEMA fraud_lab` without a database in the query context, then create an Iceberg v2 table (DuckDB can't write v1) and load 2 million synthetic rows. The full SQL is in [`load.sql`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/01-athena-duckdb/load.sql):

```sql
INSERT INTO fraud_lab.transactions
  SELECT i,
         'card-' || lpad(CAST(i % 5000 AS VARCHAR), 5, '0'),
         'm-'    || CAST(i % 800 AS VARCHAR),
         CAST(round(random() * 900 + 1, 2) AS DECIMAL(12,2)),
         CASE WHEN random() < 0.97 THEN 'US' ELSE 'BR' END,
         'dev-'  || CAST((i % 5000) * 3 + (i // 5000) % 3 AS VARCHAR),
         TIMESTAMP '2026-11-01 00:00:00' + to_seconds(CAST((i * 1297) % 2592000 AS BIGINT))
  FROM range(2000000) t(i)
```

`range()` and `to_seconds()` work on Athena DuckDB, and the load took 2.4 seconds. My first version had two bugs that only real data showed:

- `i % 2592000` (seconds in a month) with 2 million rows stopped on November 24, so a "last 24 hours" probe found nothing. Multiplying by 1297 spreads rows over the whole month.
- `(i * 7) % 12000` for device IDs made every card share devices with four others, so the "shared devices" probe flagged everyone. Now each card has three devices of its own.

Synthetic data also has no fraud in it. `load.sql` adds four rows: `card-00042` in Brazil, Portugal, and Nigeria within two hours on one device, `dev-99001`, which `card-03117` also used.

## 1.3 Never let the agent write SQL values

Card IDs and merchant names come from untrusted input, so bind them with **execution parameters**. DuckDB workgroups don't support `PREPARE`/`EXECUTE`.

```bash
./run_sql.sh "SELECT country, count(*) AS n, sum(amount) AS total FROM transactions
              WHERE card_id = ? AND ts >= ? GROUP BY country" \
  "'card-00042'" "TIMESTAMP '2026-11-20 00:00:00'"
```

I tried `'x' OR 1=1` and a subquery as values. Both were refused before running:

```
Execution parameter 1 must be a single constant value, such as 1, 'abc' or CAST('2014-07-05' AS DATE)
```

Keep the model away from SQL text for a second reason: DuckDB SQL can read any S3 path the role can read (`read_parquet('s3://...')`), and those reads bypass Glue and Lake Formation permissions.

## 1.4 The fan-out tool

[`investigate.py`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/01-athena-duckdb/investigate.py) starts three fixed probes at once (velocity in 24 hours, countries in 7 days, cards sharing a device) and polls them together with `BatchGetQueryExecution`. The model chooses the card; it never sees SQL. The core is short:

```python
started = {
    name: athena.start_query_execution(
        WorkGroup=WORKGROUP, QueryExecutionContext=CTX,
        QueryString=sql, ExecutionParameters=params(card),
    )["QueryExecutionId"]
    for name, (sql, params) in PROBES.items()
}
# then poll batch_get_query_execution until each is SUCCEEDED, FAILED or CANCELLED
```

`fan_out("card-00042")` returned in about 5 seconds:

| Probe | Result |
|---|---|
| `velocity_24h` | 20 transactions, $9,858.12 |
| `countries_7d` | US 83, BR 2, PT 1, NG 1 |
| `shared_devices` | `card-03117`, 3 transactions |

`fan_out("card-00042; DROP TABLE x")` failed in the input check before any query started.

**What an alert costs.** `Statistics.DpuConsumedInMillis` appears a minute or two after a query ends. Each probe ran at 1 DPU and consumed 490–615 DPU-milliseconds, so one alert is about 1.6 DPU-seconds. The surprise was failures: my two failed queries ran at **4 DPUs and consumed about 1,600 DPU-milliseconds each**, roughly three times a successful probe. An agent that retries bad SQL pays more per failure than per answer. In CloudWatch, `ProcessedBytes` is always 0 for DuckDB; use `DataScannedInBytes`.

**My take.** I'd put it behind an agent, but only through fixed probes like these. Letting the model write SQL is risky twice over: injection, and DuckDB's ability to read any S3 path the role can read. I'd alarm on two numbers per alert: DPU-milliseconds, and failed queries, because each failure cost me about three successful probes.

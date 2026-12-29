# investigate.py
import time
import boto3

WORKGROUP = "fraud-agent-wg"
CTX = {"Catalog": "AwsDataCatalog", "Database": "fraud_lab"}

PROBES = {
    "velocity_24h": (
        "SELECT count(*) AS txns, sum(amount) AS total FROM transactions "
        "WHERE card_id = ? AND ts >= TIMESTAMP '2026-11-30 00:00:00' - INTERVAL 1 DAY",
        lambda card: [f"'{card}'"],
    ),
    "countries_7d": (
        "SELECT country, count(*) AS n FROM transactions "
        "WHERE card_id = ? AND ts >= TIMESTAMP '2026-11-23 00:00:00' GROUP BY country",
        lambda card: [f"'{card}'"],
    ),
    "shared_devices": (
        "SELECT t2.card_id, count(*) AS n FROM transactions t1 "
        "JOIN transactions t2 ON t1.device_id = t2.device_id AND t1.card_id <> t2.card_id "
        "WHERE t1.card_id = ? GROUP BY t2.card_id ORDER BY n DESC LIMIT 10",
        lambda card: [f"'{card}'"],
    ),
}


def _check_card(card_id: str) -> str:
    # Parameters already block injection; this gives the model a clear error.
    if not (card_id.startswith("card-") and card_id[5:].isdigit()):
        raise ValueError(f"invalid card id: {card_id!r}")
    return card_id


def fan_out(card_id: str, athena=None, timeout_s: int = 60) -> dict:
    athena = athena or boto3.client("athena")
    card = _check_card(card_id)
    started = {
        name: athena.start_query_execution(
            WorkGroup=WORKGROUP, QueryExecutionContext=CTX,
            QueryString=sql, ExecutionParameters=params(card),
        )["QueryExecutionId"]
        for name, (sql, params) in PROBES.items()
    }
    pending, results, deadline = dict(started), {}, time.time() + timeout_s
    while pending and time.time() < deadline:
        batch = athena.batch_get_query_execution(QueryExecutionIds=list(pending.values()))
        for qe in batch["QueryExecutions"]:
            name = next(n for n, q in pending.items() if q == qe["QueryExecutionId"])
            state = qe["Status"]["State"]
            if state == "SUCCEEDED":
                rows = athena.get_query_results(QueryExecutionId=qe["QueryExecutionId"])
                results[name] = [[c.get("VarCharValue") for c in r["Data"]]
                                 for r in rows["ResultSet"]["Rows"]]
                pending.pop(name)
            elif state in ("FAILED", "CANCELLED"):
                results[name] = {"error": qe["Status"].get("AthenaError", {})}
                pending.pop(name)
        time.sleep(0.5)
    for name in pending:
        results[name] = {"error": "timeout"}
    return results

from bedrock_agentcore import BedrockAgentCoreApp  # must come first

import json
import os
from datetime import datetime, timezone

import boto3

CASE_BUCKET = os.environ["CASE_BUCKET"]  # fraud-lab-cases-<ACCOUNT_ID>
app = BedrockAgentCoreApp()


@app.entrypoint
def handler(payload, context):
    key = f"cases/{payload.get('card_id')}/{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-report-helper.json"
    try:
        boto3.client("s3").put_object(Bucket=CASE_BUCKET, Key=key, Body=json.dumps(payload).encode())
        return {"result": f"wrote s3://{CASE_BUCKET}/{key}"}
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    app.run()

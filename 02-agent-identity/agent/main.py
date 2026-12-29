# main.py
from bedrock_agentcore import BedrockAgentCoreApp  # must come first

import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from strands import Agent, tool
from strands.models import BedrockModel

import investigate

CASE_BUCKET = os.environ["CASE_BUCKET"]  # fraud-lab-cases-<ACCOUNT_ID>
app = BedrockAgentCoreApp()


@tool
def investigate_card(card_id: str) -> dict:
    """Run the standard fraud probes for one card in parallel and return the results."""
    return investigate.fan_out(card_id, athena=boto3.client("athena"))


@tool
def file_case_report(card_id: str, verdict: str, summary: str) -> str:
    """Save a case report for a card. verdict is one of: fraud, suspicious, clear."""
    key = f"cases/{card_id}/{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}.json"
    boto3.client("s3").put_object(
        Bucket=CASE_BUCKET, Key=key,
        Body=json.dumps({"card_id": card_id, "verdict": verdict, "summary": summary}).encode(),
    )
    return f"s3://{CASE_BUCKET}/{key}"


SYSTEM = (
    "You investigate card fraud alerts. Always call investigate_card first, "
    "reason over the probe results, then call file_case_report exactly once. "
    "Never invent numbers that the probes did not return."
)


@app.entrypoint
def handler(payload, context):
    agent = Agent(
        model=BedrockModel(model_id=os.environ.get("MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")),
        tools=[investigate_card, file_case_report],
        system_prompt=SYSTEM,
    )
    result = agent(f"Alert: {payload.get('alert')}. Card: {payload.get('card_id')}")
    return {"result": str(result)}


if __name__ == "__main__":
    app.run()

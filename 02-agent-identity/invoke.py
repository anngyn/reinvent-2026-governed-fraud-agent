# invoke.py
import json, sys, uuid
import boto3

arn = sys.argv[1]
dp = boto3.client("bedrock-agentcore")
resp = dp.invoke_agent_runtime(
    agentRuntimeArn=arn,
    runtimeSessionId=str(uuid.uuid4()),
    payload=json.dumps({"alert": "3 countries in 2 hours", "card_id": "card-00042"}).encode(),
)
print(resp["response"].read().decode())

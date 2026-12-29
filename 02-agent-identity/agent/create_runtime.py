# create_runtime.py
import os
import boto3

acct, region = os.environ["ACCOUNT_ID"], os.environ["AWS_REGION"]
ctl = boto3.client("bedrock-agentcore-control", region_name=region)

resp = ctl.create_agent_runtime(
    agentRuntimeName="fraud_investigator",
    agentRuntimeArtifact={"codeConfiguration": {
        "code": {"s3": {"bucket": f"fraud-lab-data-{acct}", "prefix": "agent/fraud_investigator.zip"}},
        "runtime": "PYTHON_3_13",
        "entryPoint": ["main.py"],
    }},
    networkConfiguration={"networkMode": "PUBLIC"},
    environmentVariables={"CASE_BUCKET": f"fraud-lab-cases-{acct}", "MODEL_ID": os.environ.get("MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")},
    roleArn=f"arn:aws:iam::{acct}:role/AgentExecutionRole",
    platformVersion="V2",
    workloadIdentityTemplateArn=f"arn:aws:iam::{acct}:workload-identity-template/fraud-runtimes",
)
print(resp["agentRuntimeArn"], resp["status"])

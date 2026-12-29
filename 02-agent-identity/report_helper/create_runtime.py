# create_runtime.py
import os
import boto3

acct, region = os.environ["ACCOUNT_ID"], os.environ["AWS_REGION"]
ctl = boto3.client("bedrock-agentcore-control", region_name=region)

resp = ctl.create_agent_runtime(
    agentRuntimeName="report_helper",
    agentRuntimeArtifact={"codeConfiguration": {
        "code": {"s3": {"bucket": f"fraud-lab-data-{acct}", "prefix": "agent/report_helper.zip"}},
        "runtime": "PYTHON_3_13",
        "entryPoint": ["main.py"],
    }},
    networkConfiguration={"networkMode": "PUBLIC"},
    environmentVariables={"CASE_BUCKET": f"fraud-lab-cases-{acct}"},
    roleArn=f"arn:aws:iam::{acct}:role/AgentExecutionRole",
    platformVersion="V2",
    workloadIdentityTemplateArn=f"arn:aws:iam::{acct}:workload-identity-template/fraud-runtimes",
)
print(resp["agentRuntimeArn"], resp["status"])

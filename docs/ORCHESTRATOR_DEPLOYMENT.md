# Orchestrator Agent Deployment Guide

## Overview
The orchestrator agent coordinates workflow between data, matching, and categorization agents by invoking their deployed runtimes via boto3.

## Architecture
- **Pattern**: Runtime invocations (not embedded Strands)
- **Communication**: boto3 `invoke_agent_runtime` API calls
- **Deployment**: From `/source` directory with all agents packaged together

## Deployment Steps

### 1. Update Orchestrator Code
Edit `/source/orchestrator_agentcore.py` to use boto3 invocations:

```python
import boto3

# Agent runtime ARNs (without /runtime-endpoint/DEFAULT suffix)
DATA_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/data_agent_agentcore-ID"
MATCHING_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/matching_agent_agentcore-ID"
CATEGORIZATION_AGENT_ARN = "arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/categorization_agent-ID"

bedrock_client = boto3.client('bedrock-agentcore', region_name='us-east-1')

@tool
def data_agent(s3_document_package_uri: str) -> str:
    payload = {"s3_document_package_uri": s3_document_package_uri}
    response = bedrock_client.invoke_agent_runtime(
        agentRuntimeArn=DATA_AGENT_ARN,
        payload=json.dumps(payload).encode('utf-8')
    )
    return response['response'].read().decode('utf-8')
```

### 2. Deploy from Source Directory
```bash
cd /path/to/source
agentcore launch --agent orchestrator_agentcore
```

**Important**: Deploy from `/source` directory, NOT from `/source/agents/orchestrator_agent/`

### 3. Configure IAM Permissions

#### Data Agent Role
```bash
aws iam put-role-policy \
  --role-name AmazonBedrockAgentCoreSDKRuntime-us-east-1-<ID> \
  --policy-name S3DeductionBucketAccess \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::trade-promotion-deductions-*",
        "arn:aws:s3:::trade-promotion-deductions-*/*"
      ]
    }]
  }'
```

#### Matching Agent Role
```bash
aws iam put-role-policy \
  --role-name AmazonBedrockAgentCoreSDKRuntime-us-east-1-<ID> \
  --policy-name DynamoDBDeductionAccess \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:Query"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:*:table/trade-promotion-deductions"
    }]
  }'
```

## Testing

### Test Script
```python
import boto3
import json
from botocore.config import Config

config = Config(read_timeout=300)
client = boto3.client('bedrock-agentcore', region_name='us-east-1', config=config)

payload = {"s3_document_package_uri": "s3://bucket/path/"}
response = client.invoke_agent_runtime(
    agentRuntimeArn='arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/orchestrator_agentcore-ID',
    payload=json.dumps(payload).encode('utf-8')
)

print(response['response'].read().decode('utf-8'))
```

### Verify Agent Invocations
Check log groups for activity:
```bash
# Data agent logs (should have today's date)
aws logs describe-log-streams \
  --log-group-name /aws/bedrock-agentcore/runtimes/data_agent_agentcore-ID-DEFAULT \
  --order-by LastEventTime --descending --max-items 1

# Matching agent logs
aws logs describe-log-streams \
  --log-group-name /aws/bedrock-agentcore/runtimes/matching_agent_agentcore-ID-DEFAULT \
  --order-by LastEventTime --descending --max-items 1
```

## Common Issues

### Issue: "No endpoint or agent found with qualifier 'DEFAULT'"
**Cause**: ARN includes `/runtime-endpoint/DEFAULT` suffix  
**Fix**: Use runtime ARN only: `arn:aws:bedrock-agentcore:region:account:runtime/agent-id`

### Issue: S3 Access Denied
**Cause**: Data agent role lacks S3 permissions  
**Fix**: Add S3 policy to data agent execution role

### Issue: DynamoDB Access Denied
**Cause**: Matching agent role lacks DynamoDB permissions  
**Fix**: Add DynamoDB policy to matching agent execution role

### Issue: Timeout after 60 seconds
**Cause**: Default boto3 timeout too short  
**Fix**: Use `Config(read_timeout=300)` when creating boto3 client

## Configuration Files

### Orchestrator Config Location
- Main config: `/source/.bedrock_agentcore.yaml`
- Agent-specific: `/source/agents/orchestrator_agent/config.json`
- Prompt: `/source/agents/orchestrator_agent/orchestrator_prompt.txt`

### Finding Execution Role ARNs
```python
import yaml
config = yaml.safe_load(open('/path/to/source/.bedrock_agentcore.yaml'))
print(config['agents']['data_agent_agentcore']['aws']['execution_role'])
```

## Verification Checklist
- [ ] Orchestrator code uses boto3 `invoke_agent_runtime`
- [ ] ARNs do NOT include `/runtime-endpoint/DEFAULT`
- [ ] Deployed from `/source` directory
- [ ] Data agent has S3 permissions
- [ ] Matching agent has DynamoDB permissions
- [ ] Test script uses 300s timeout
- [ ] Sub-agent log groups show recent activity

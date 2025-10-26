# AgentCore Deployment Guide

This guide explains how to deploy the Trade Promotion Deduction agents to AWS using Amazon Bedrock AgentCore.

## Prerequisites

1. **AWS Account** with Bedrock access
2. **AWS CLI** configured with credentials
3. **Python 3.10+** installed
4. **AgentCore CLI** installed:
   ```bash
   pip install bedrock-agentcore-starter-toolkit
   ```

## Infrastructure Setup

### 1. Deploy DynamoDB Tables and S3 Bucket

```bash
cd deployment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Deploy infrastructure
cdk bootstrap
cdk deploy --require-approval never

# Populate tables with sample data
python3 populate_tables.py
```

This creates:
- 5 DynamoDB tables (deductions, campaigns, config, matching results, categorization results)
- S3 bucket with sample documents
- All necessary IAM roles and permissions

### 2. Deploy Agents to AgentCore

Run the automated deployment script:

```bash
./deploy_agents.sh
```

Or deploy manually:

```bash
cd source

# Deploy each agent
agentcore configure --entrypoint orchestrator_agentcore.py --non-interactive
agentcore launch

agentcore configure --entrypoint data_agent_agentcore.py --non-interactive
agentcore launch

agentcore configure --entrypoint matching_agent_agentcore.py --non-interactive
agentcore launch

agentcore configure --entrypoint categorization_agent_agentcore.py --non-interactive
agentcore launch
```

## Deployed Agents

After deployment, you'll have 4 serverless agents:

1. **orchestrator_agentcore** - Coordinates the workflow
2. **data_agent_agentcore** - Extracts and processes documents
3. **matching_agent_agentcore** - Performs three-way matching
4. **categorization_agent_agentcore** - Classifies deductions

## Testing

### Check Agent Status

```bash
agentcore status --agent orchestrator_agentcore
```

### Invoke Orchestrator

```bash
agentcore invoke '{"s3_document_package_uri": "s3://trade-promotion-deductions-ACCOUNT-REGION/deduction_document_packages/anyretailer_inc/"}'
```

Replace `ACCOUNT` and `REGION` with your AWS account ID and region.

### View Logs

```bash
aws logs tail /aws/bedrock-agentcore/runtimes/orchestrator_agentcore-*/DEFAULT \
  --log-stream-name-prefix "2025/10/17/[runtime-logs]" --follow
```

## Observability

**GenAI Observability Dashboard:**
https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-observability/agent-core

Features:
- Real-time agent invocations
- Performance metrics
- Error tracking
- Token usage
- Latency analysis

## Architecture

```
Frontend (React)
    ↓
Orchestrator Agent (AgentCore)
    ↓
┌───────────────┬──────────────────┬─────────────────────┐
│               │                  │                     │
Data Agent   Matching Agent   Categorization Agent
    ↓               ↓                    ↓
DynamoDB Tables (5 tables)
```

## Agent Communication

Agents communicate through:
- **AgentCore Runtime** - Serverless execution
- **Memory Service** - Short-term memory (30-day retention)
- **DynamoDB** - Persistent storage
- **S3** - Document storage

## Cost Optimization

- Agents scale to zero when not in use
- Pay per invocation
- ARM64 containers for cost efficiency
- Short-term memory with automatic cleanup

## Cleanup

To remove all deployed agents:

```bash
# Delete each agent
agentcore delete --agent orchestrator_agentcore
agentcore delete --agent data_agent_agentcore
agentcore delete --agent matching_agent_agentcore
agentcore delete --agent categorization_agent_agentcore

# Delete infrastructure
cd deployment
cdk destroy
```

## Troubleshooting

### Agent fails to start
Check CloudWatch Logs for errors:
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/AGENT_NAME-*/DEFAULT \
  --log-stream-name-prefix "2025/10/17/[runtime-logs]" --since 10m
```

### Missing dependencies
Ensure `requirements.txt` includes:
```
bedrock-agentcore
strands-agents
boto3>=1.34.0
botocore>=1.34.0
```

### Permission errors
Verify IAM roles have:
- Bedrock model access
- DynamoDB read/write
- S3 read access
- CloudWatch Logs write

## Next Steps

1. Configure frontend to use AgentCore endpoint
2. Set up CI/CD pipeline for automated deployments
3. Add monitoring alerts
4. Implement API Gateway for external access
5. Enable long-term memory for production use

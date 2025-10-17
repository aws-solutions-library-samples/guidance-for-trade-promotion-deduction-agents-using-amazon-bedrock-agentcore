# Quick Start Guide

## Deploy Everything in 3 Steps

### 1. Deploy Infrastructure (DynamoDB + S3)

```bash
cd deployment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap
cdk deploy --require-approval never
python3 populate_tables.py
```

### 2. Deploy Agents to AgentCore

```bash
cd ..
pip install bedrock-agentcore-starter-toolkit
./deploy_agents.sh
```

### 3. Test the System

```bash
cd source
agentcore invoke '{"s3_document_package_uri": "s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/anyretailer_inc/"}'
```

## What Gets Deployed

**Infrastructure:**
- 5 DynamoDB tables
- S3 bucket with sample documents
- IAM roles and policies

**Agents (Serverless on AgentCore):**
- Orchestrator Agent
- Data Agent
- Matching Agent
- Categorization Agent

**Features:**
- Auto-scaling
- Built-in observability
- Short-term memory
- CloudWatch Logs integration

## View Results

**Observability Dashboard:**
https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#gen-ai-observability/agent-core

**Check Agent Status:**
```bash
agentcore status --agent orchestrator_agentcore
```

## Architecture

```
S3 Documents → Orchestrator → [Data, Matching, Categorization] → DynamoDB
```

All agents run serverless with automatic scaling and pay-per-use pricing.

## Next Steps

- See `AGENTCORE_DEPLOYMENT.md` for detailed deployment guide
- See `frontend/BACKEND_INTEGRATION.md` for frontend setup
- See `README.md` for full documentation

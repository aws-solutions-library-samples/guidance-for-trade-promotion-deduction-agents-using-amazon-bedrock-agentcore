# Deployment Guide

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured
- Python 3.9+
- Node.js 16+
- AWS CDK installed (`npm install -g aws-cdk`)

## Step 1: Deploy Backend Infrastructure

```bash
cd deployment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cdk bootstrap  # First time only
cdk deploy
```

This creates:
- DynamoDB tables
- S3 buckets for documents
- IAM roles and policies

## Step 2: Deploy AgentCore Agents

```bash
cd ../source
pip install -r requirements-agentcore.txt

# Deploy all agents
agentcore launch orchestrator_agentcore
agentcore launch data_agent_agentcore
agentcore launch matching_agent_agentcore
agentcore launch categorization_agent_agentcore
```

**Note**: Save the Agent ARNs from the output.

## Step 3: Update Configuration

Update `source/agentcore.yaml` with your Agent ARNs:

```yaml
agents:
  orchestrator:
    arn: <your-orchestrator-arn>
  data_agent:
    arn: <your-data-agent-arn>
  matching_agent:
    arn: <your-matching-agent-arn>
  categorization_agent:
    arn: <your-categorization-agent-arn>
```

## Step 4: Populate Reference Data

```bash
cd ../deployment
python populate_tables.py
```

## Step 5: Deploy Frontend

```bash
cd ../frontend-infrastructure
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy
```

**Note**: Save the CloudFront URL from the output.

## Step 6: Configure Frontend

Update `frontend/.env`:

```bash
REACT_APP_AWS_REGION=us-east-1
REACT_APP_USER_POOL_ID=<from-cdk-output>
REACT_APP_USER_POOL_CLIENT_ID=<from-cdk-output>
REACT_APP_IDENTITY_POOL_ID=<from-cdk-output>
REACT_APP_ORCHESTRATOR_ARN=<your-orchestrator-arn>
```

## Step 7: Build and Deploy Frontend

```bash
cd ../frontend
npm install
npm run build
aws s3 sync build/ s3://<frontend-bucket-name>/
aws cloudfront create-invalidation --distribution-id <distribution-id> --paths "/*"
```

## Step 8: Upload Sample Documents

```bash
cd ../scripts
./setup_test_env.sh
```

## Step 9: Create Cognito User

```bash
./setup_cognito.sh
```

Follow prompts to create a test user.

## Step 10: Test the Solution

1. Navigate to CloudFront URL
2. Sign in with Cognito credentials
3. Select a test scenario
4. Click "Start Processing"
5. View results

## Verification

Check that all components are working:

```bash
# Check DynamoDB tables
aws dynamodb list-tables

# Check AgentCore agents
agentcore list

# Check S3 buckets
aws s3 ls

# Check CloudFront distribution
aws cloudfront list-distributions
```

## Cleanup

To remove all resources:

```bash
cd deployment
cdk destroy

cd ../frontend-infrastructure
cdk destroy

# Delete AgentCore agents
agentcore delete orchestrator_agentcore
agentcore delete data_agent_agentcore
agentcore delete matching_agent_agentcore
agentcore delete categorization_agent_agentcore
```

## Troubleshooting

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues and solutions.

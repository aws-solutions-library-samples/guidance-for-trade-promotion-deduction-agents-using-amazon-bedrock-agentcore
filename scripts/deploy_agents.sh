#!/bin/bash
# Deploy all Trade Promotion Deduction agents to AWS AgentCore

set -e

# Model ID can be overridden: BEDROCK_MODEL_ID=us.anthropic.claude-sonnet-4-6 ./deploy_agents.sh
export BEDROCK_MODEL_ID="${BEDROCK_MODEL_ID:-us.anthropic.claude-sonnet-4-6}"

echo "🚀 Deploying Trade Promotion Deduction Agents to AWS AgentCore"
echo "================================================================"
echo "🤖 Model: ${BEDROCK_MODEL_ID}"

# Update DynamoDB config table
echo ""
echo "📝 Updating DynamoDB configuration..."
python3 update_config_table.py
echo "✅ Configuration updated"

# Update IAM policies for AgentCore execution roles
echo ""
echo "🔐 Updating IAM policies..."
python3 update_iam_policies.py
echo "✅ IAM policies updated"

cd source

# Deploy Orchestrator Agent
echo ""
echo "📦 Deploying Orchestrator Agent..."
agentcore configure --entrypoint orchestrator_agentcore.py --non-interactive
agentcore launch
echo "✅ Orchestrator Agent deployed"

# Deploy Data Agent
echo ""
echo "📦 Deploying Data Agent..."
agentcore configure --entrypoint data_agent_agentcore.py --non-interactive
agentcore launch
echo "✅ Data Agent deployed"

# Deploy Matching Agent
echo ""
echo "📦 Deploying Matching Agent..."
agentcore configure --entrypoint matching_agent_agentcore.py --non-interactive
agentcore launch
echo "✅ Matching Agent deployed"

# Deploy Categorization Agent
echo ""
echo "📦 Deploying Categorization Agent..."
agentcore configure --entrypoint categorization_agent_agentcore.py --non-interactive
agentcore launch
echo "✅ Categorization Agent deployed"

echo ""
echo "🎉 All agents deployed successfully!"
echo ""
echo "Check status with:"
echo "  agentcore status --agent orchestrator_agentcore"
echo "  agentcore status --agent data_agent_agentcore"
echo "  agentcore status --agent matching_agent_agentcore"
echo "  agentcore status --agent categorization_agent_agentcore"
echo ""
echo "Invoke orchestrator with:"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "YOUR_ACCOUNT_ID")
AWS_REGION="${AWS_REGION:-us-east-1}"
echo "  agentcore invoke '{\"s3_document_package_uri\": \"s3://trade-promotion-deductions-${ACCOUNT_ID}-${AWS_REGION}/deduction_document_packages/anyretailer_inc/\"}'"

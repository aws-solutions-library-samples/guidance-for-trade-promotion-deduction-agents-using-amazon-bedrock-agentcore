#!/bin/bash
set -e

# ============================================
# CONFIGURATION
# ============================================
AWS_REGION="us-east-1"
STACK_PREFIX="tpd-guidance-$(date +%s)"
BEDROCK_MODEL_ID="${BEDROCK_MODEL_ID:-us.anthropic.claude-sonnet-4-6}"

# ============================================
# ENVIRONMENT SETUP
# ============================================
echo "============================================"
echo "Trade Promotion Deduction - One-Click Deploy"
echo "============================================"
export AWS_REGION="us-east-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Account ID: $ACCOUNT_ID"
echo "Region: $AWS_REGION"
echo "Model: $BEDROCK_MODEL_ID"
echo ""

# ============================================
# INSTALL DEPENDENCIES
# ============================================
echo "Step 1: Installing dependencies..."

# Install Python build tools
pip install --upgrade pip

# Install AWS CDK
npm install -g aws-cdk

# Install backend deployment dependencies
echo "Installing CDK deployment dependencies..."
cd deployment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..

# Install AgentCore dependencies
echo "Installing AgentCore dependencies..."
pip install -r source/requirements-agentcore.txt

# Install frontend dependencies
echo "Installing frontend dependencies..."
cd frontend
npm install
cd ..

echo "✅ Dependencies installed"
echo ""

# ============================================
# CDK BOOTSTRAP
# ============================================
echo "Step 2: Checking CDK bootstrap..."
CDK_BOOTSTRAP_STACK=$(aws cloudformation describe-stacks --region $AWS_REGION --query "Stacks[?StackName=='CDKToolkit'].StackName" --output text 2>/dev/null || echo "")
if [ -z "$CDK_BOOTSTRAP_STACK" ] || [ "$CDK_BOOTSTRAP_STACK" == "None" ]; then
    echo "CDK bootstrap not found. Running cdk bootstrap..."
    cd deployment
    source .venv/bin/activate
    cdk bootstrap aws://$ACCOUNT_ID/$AWS_REGION
    cd ..
else
    echo "CDK already bootstrapped in $AWS_REGION"
fi
echo ""

# ============================================
# DEPLOY BACKEND INFRASTRUCTURE
# ============================================
echo "Step 3: Deploying backend infrastructure (S3, DynamoDB)..."
cd deployment
source .venv/bin/activate
cdk deploy --require-approval never
echo "✅ Backend infrastructure deployed"

# Wait for resources
echo "Waiting for resources to be ready..."
sleep 10

# Populate DynamoDB tables
echo "Step 4: Populating DynamoDB tables with reference data..."
python3 populate_tables.py
echo "✅ DynamoDB tables populated"
cd ..
echo ""

# ============================================
# ENABLE BEDROCK MODEL ACCESS
# ============================================
echo "Step 5: Verifying Bedrock model access..."
# Check if model is accessible (this will fail if not enabled)
aws bedrock get-foundation-model --model-identifier anthropic.claude-3-5-sonnet-20241022-v2:0 --region $AWS_REGION > /dev/null 2>&1 || {
    echo "⚠️  WARNING: Bedrock model access may not be enabled."
    echo "Please enable Claude 3.5 Sonnet v2 in the Bedrock console for region $AWS_REGION"
    echo "Continuing deployment..."
}
echo ""

# ============================================
# DEPLOY AGENTS TO AGENTCORE
# ============================================
echo "Step 6: Deploying agents to Bedrock AgentCore..."
export BEDROCK_MODEL_ID
cd scripts
python3 update_config_table.py
cd ../source

# Deploy orchestrator
echo "Deploying Orchestrator Agent..."
agentcore configure --entrypoint orchestrator_agentcore.py --non-interactive
agentcore launch

# Deploy data agent
echo "Deploying Data Agent..."
agentcore configure --entrypoint data_agent_agentcore.py --non-interactive
agentcore launch

# Deploy matching agent
echo "Deploying Matching Agent..."
agentcore configure --entrypoint matching_agent_agentcore.py --non-interactive
agentcore launch

# Deploy categorization agent
echo "Deploying Categorization Agent..."
agentcore configure --entrypoint categorization_agent_agentcore.py --non-interactive
agentcore launch

cd ..
echo "✅ All agents deployed"
echo ""

# ============================================
# DEPLOY FRONTEND
# ============================================
echo "Step 7: Building and deploying frontend..."
cd frontend
npm run build
cd ..

cd frontend-infrastructure
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk deploy --require-approval never
cd ..
echo "✅ Frontend deployed"
echo ""

# ============================================
# SETUP COGNITO (Authentication)
# ============================================
echo "Step 8: Setting up Cognito Identity Pool..."
ORCHESTRATOR_AGENT_NAME=$(agentcore status --agent orchestrator_agentcore 2>/dev/null | grep -o 'arn:aws:bedrock-agentcore[^ ]*' || echo "")

IDENTITY_POOL_ID=$(aws cognito-identity create-identity-pool \
  --identity-pool-name "TPD-Pool-${ACCOUNT_ID}" \
  --allow-unauthenticated-identities \
  --region $AWS_REGION \
  --query 'IdentityPoolId' --output text 2>/dev/null || echo "EXISTING")

if [ "$IDENTITY_POOL_ID" != "EXISTING" ]; then
    ROLE_NAME="Cognito_TPD_Unauth_${ACCOUNT_ID}"
    TRUST_POLICY="{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Principal\":{\"Federated\":\"cognito-identity.amazonaws.com\"},\"Action\":\"sts:AssumeRoleWithWebIdentity\",\"Condition\":{\"StringEquals\":{\"cognito-identity.amazonaws.com:aud\":\"$IDENTITY_POOL_ID\"},\"ForAnyValue:StringLike\":{\"cognito-identity.amazonaws.com:amr\":\"unauthenticated\"}}}]}"
    aws iam create-role --role-name $ROLE_NAME --assume-role-policy-document "$TRUST_POLICY" 2>/dev/null || true
    POLICY_DOC="{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"bedrock-agentcore:InvokeAgentRuntime\",\"Resource\":\"*\"}]}"
    aws iam put-role-policy --role-name $ROLE_NAME --policy-name "AgentCoreInvokePolicy" --policy-document "$POLICY_DOC"
    ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${ROLE_NAME}"
    aws cognito-identity set-identity-pool-roles --identity-pool-id $IDENTITY_POOL_ID --roles unauthenticated=$ROLE_ARN --region $AWS_REGION
    echo "✅ Cognito Identity Pool created: $IDENTITY_POOL_ID"
else
    echo "Cognito Identity Pool already exists"
fi
echo ""

# ============================================
# VALIDATION
# ============================================
echo "Step 9: Validating deployment..."

# Check CDK stack
STACK_STATUS=$(aws cloudformation describe-stacks --stack-name TradePromotionDeductionStack --query 'Stacks[0].StackStatus' --output text --region $AWS_REGION 2>/dev/null || echo "NOT_FOUND")
echo "Backend stack status: $STACK_STATUS"

# Check DynamoDB tables
TABLES=$(aws dynamodb list-tables --region $AWS_REGION --query "TableNames[?contains(@, 'trade-promotion')]" --output text)
echo "DynamoDB tables: $TABLES"

# Check S3 bucket
BUCKET_NAME="trade-promotion-deductions-${ACCOUNT_ID}-${AWS_REGION}"
aws s3 ls s3://$BUCKET_NAME/ > /dev/null 2>&1 && echo "S3 bucket: $BUCKET_NAME ✅" || echo "S3 bucket: NOT FOUND ❌"

# Check frontend
FRONTEND_STATUS=$(aws cloudformation describe-stacks --stack-name FrontendStack --query 'Stacks[0].StackStatus' --output text --region $AWS_REGION 2>/dev/null || echo "NOT_FOUND")
echo "Frontend stack status: $FRONTEND_STATUS"

if [ "$STACK_STATUS" == "CREATE_COMPLETE" ] || [ "$STACK_STATUS" == "UPDATE_COMPLETE" ]; then
    echo ""
    echo "============================================"
    echo "🎉 Deployment completed successfully!"
    echo "============================================"
    CLOUDFRONT_URL=$(aws cloudformation describe-stacks --stack-name FrontendStack --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontURL`].OutputValue' --output text --region $AWS_REGION 2>/dev/null || echo "N/A")
    echo "Frontend URL: $CLOUDFRONT_URL"
    echo ""
    echo "To invoke the orchestrator:"
    echo "  agentcore invoke '{\"s3_document_package_uri\": \"s3://${BUCKET_NAME}/deduction_document_packages/anyretailer_inc/\"}'"
else
    echo ""
    echo "⚠️  Deployment may have issues. Check CloudFormation console for details."
    exit 1
fi

#!/bin/bash
set -e

REGION="us-east-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AGENT_ARN="arn:aws:bedrock-agentcore:${REGION}:${ACCOUNT_ID}:runtime/orchestrator_agentcore-Cxk3Kn5sS3"

echo "Creating Cognito Identity Pool for AgentCore access..."

# Create identity pool
IDENTITY_POOL_ID=$(aws cognito-identity create-identity-pool \
  --identity-pool-name "TradePromotionDeductionPool" \
  --allow-unauthenticated-identities \
  --region $REGION \
  --query 'IdentityPoolId' --output text)

echo "Identity Pool ID: $IDENTITY_POOL_ID"

# Create IAM role for unauthenticated users
ROLE_NAME="Cognito_TradePromotionUnauth_Role"
TRUST_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "cognito-identity.amazonaws.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {"cognito-identity.amazonaws.com:aud": "$IDENTITY_POOL_ID"},
      "ForAnyValue:StringLike": {"cognito-identity.amazonaws.com:amr": "unauthenticated"}
    }
  }]
}
EOF
)

aws iam create-role --role-name $ROLE_NAME --assume-role-policy-document "$TRUST_POLICY" 2>/dev/null || true

# Attach policy to invoke AgentCore
POLICY_DOC=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "bedrock-agentcore:InvokeAgentRuntime",
    "Resource": "$AGENT_ARN"
  }]
}
EOF
)

aws iam put-role-policy \
  --role-name $ROLE_NAME \
  --policy-name "AgentCoreInvokePolicy" \
  --policy-document "$POLICY_DOC"

ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${ROLE_NAME}"

# Set identity pool roles
aws cognito-identity set-identity-pool-roles \
  --identity-pool-id $IDENTITY_POOL_ID \
  --roles unauthenticated=$ROLE_ARN \
  --region $REGION

echo ""
echo "✅ Setup complete!"
echo ""
echo "Add to frontend/.env:"
echo "REACT_APP_IDENTITY_POOL_ID=$IDENTITY_POOL_ID"

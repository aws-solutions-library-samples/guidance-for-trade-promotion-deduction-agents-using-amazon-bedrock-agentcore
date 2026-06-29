#!/bin/bash
set -e

REGION="us-east-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AGENT_ID="${AGENTCORE_ORCHESTRATOR_ID:?Set AGENTCORE_ORCHESTRATOR_ID env var to your deployed orchestrator agent ID}"
AGENT_ARN="arn:aws:bedrock-agentcore:${REGION}:${ACCOUNT_ID}:runtime/${AGENT_ID}"

echo "Setting up Cognito authentication for AgentCore access..."

# Create User Pool
USER_POOL_ID=$(aws cognito-idp create-user-pool \
  --pool-name "TradePromotionDeductionUsers" \
  --auto-verified-attributes email \
  --username-attributes email \
  --policies "PasswordPolicy={MinimumLength=8,RequireUppercase=true,RequireLowercase=true,RequireNumbers=true,RequireSymbols=false}" \
  --region $REGION \
  --query 'UserPool.Id' --output text)

echo "User Pool ID: $USER_POOL_ID"

# Create User Pool Client
USER_POOL_CLIENT_ID=$(aws cognito-idp create-user-pool-client \
  --user-pool-id $USER_POOL_ID \
  --client-name "TradePromotionDeductionApp" \
  --explicit-auth-flows ALLOW_USER_SRP_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --region $REGION \
  --query 'UserPoolClient.ClientId' --output text)

echo "User Pool Client ID: $USER_POOL_CLIENT_ID"

# Create Identity Pool (authenticated only)
IDENTITY_POOL_ID=$(aws cognito-identity create-identity-pool \
  --identity-pool-name "TradePromotionDeductionPool" \
  --no-allow-unauthenticated-identities \
  --cognito-identity-providers ProviderName="cognito-idp.${REGION}.amazonaws.com/${USER_POOL_ID}",ClientId="${USER_POOL_CLIENT_ID}",ServerSideTokenCheck=true \
  --region $REGION \
  --query 'IdentityPoolId' --output text)

echo "Identity Pool ID: $IDENTITY_POOL_ID"

# Create IAM role for authenticated users
ROLE_NAME="Cognito_TradePromotionAuth_Role"
TRUST_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "cognito-identity.amazonaws.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {"cognito-identity.amazonaws.com:aud": "$IDENTITY_POOL_ID"},
      "ForAnyValue:StringLike": {"cognito-identity.amazonaws.com:amr": "authenticated"}
    }
  }]
}
EOF
)

aws iam create-role --role-name $ROLE_NAME --assume-role-policy-document "$TRUST_POLICY" 2>/dev/null || true

# Attach policy to invoke AgentCore (scoped to specific agent ARN)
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

# Set identity pool roles (authenticated only)
aws cognito-identity set-identity-pool-roles \
  --identity-pool-id $IDENTITY_POOL_ID \
  --roles authenticated=$ROLE_ARN \
  --region $REGION

echo ""
echo "✅ Setup complete!"
echo ""
echo "Add to frontend/.env:"
echo "REACT_APP_AWS_REGION=$REGION"
echo "REACT_APP_USER_POOL_ID=$USER_POOL_ID"
echo "REACT_APP_USER_POOL_CLIENT_ID=$USER_POOL_CLIENT_ID"
echo "REACT_APP_IDENTITY_POOL_ID=$IDENTITY_POOL_ID"
echo ""
echo "Create a test user:"
echo "  aws cognito-idp admin-create-user --user-pool-id $USER_POOL_ID --username user@example.com --temporary-password TempPass1 --region $REGION"

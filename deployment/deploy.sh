#!/bin/bash

set -e

echo "Starting Trade Promotion Deduction deployment..."

# Activate virtual environment
source .venv/bin/activate

# Deploy CDK stack
echo "Deploying CDK stack..."
cdk deploy --require-approval never

# Wait a moment for resources to be fully available
echo "Waiting for resources to be ready..."
sleep 10

# Check if tables are already populated
check_table_populated() {
    local table_name=$1
    local count=$(aws dynamodb scan --table-name "$table_name" --select "COUNT" --query "Count" --output text 2>/dev/null || echo "0")
    echo $count
}

campaigns_count=$(check_table_populated "${CAMPAIGNS_TABLE:-trade-promotion-campaigns}")
config_count=$(check_table_populated "${CONFIG_TABLE:-tpd-config}")

if [ "$campaigns_count" -gt 0 ] && [ "$config_count" -gt 0 ]; then
    echo "DynamoDB tables already contain data (campaigns: $campaigns_count, config: $config_count). Skipping population."
else
    echo "Populating DynamoDB tables with reference data..."
    python populate_tables.py
fi

# Upload sample documents to S3
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION="${AWS_REGION:-us-east-1}"
BUCKET="trade-promotion-deductions-${ACCOUNT_ID}-${REGION}"

echo "Creating S3 bucket (if not exists)..."
aws s3 mb "s3://${BUCKET}" --region "$REGION" 2>/dev/null || true

echo "Uploading sample documents to S3..."
SCENARIOS="scenario1_perfect_match scenario2_high_variance scenario3_missing_agreement anyretailer_inc"
for scenario in $SCENARIOS; do
    aws s3 sync ../assets/sample_documents/ "s3://${BUCKET}/deduction_document_packages/${scenario}/" --region "$REGION"
done
echo "✅ Sample documents uploaded to all scenario paths"

echo "Deployment completed successfully!"

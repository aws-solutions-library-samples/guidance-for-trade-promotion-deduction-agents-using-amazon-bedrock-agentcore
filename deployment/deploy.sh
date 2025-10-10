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

campaigns_count=$(check_table_populated "trade-promotion-campaigns")
config_count=$(check_table_populated "tpd-config")

if [ "$campaigns_count" -gt 0 ] && [ "$config_count" -gt 0 ]; then
    echo "DynamoDB tables already contain data (campaigns: $campaigns_count, config: $config_count). Skipping population."
else
    echo "Populating DynamoDB tables with reference data..."
    python populate_tables.py
fi

echo "Deployment completed successfully!"

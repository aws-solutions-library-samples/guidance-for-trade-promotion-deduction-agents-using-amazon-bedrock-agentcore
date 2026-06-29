#!/usr/bin/env python3
"""
Setup AgentCore Gateway for trade promotion agents using AWS API
"""
import os
import boto3
import json

REGION = os.environ.get('AWS_REGION', 'us-east-1')
ACCOUNT_ID = boto3.client('sts').get_caller_identity()['Account']

client = boto3.client('bedrock-agentcore', region_name=REGION)

# Define Lambda tools configuration
lambda_config = {
    "arn": f"arn:aws:lambda:{REGION}:{ACCOUNT_ID}:function:trade-promotion-data-agent",
    "tools": [
        {
            "name": "data_agent",
            "description": "Extract and process deduction data from S3 document package",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "s3_document_package_uri": {"type": "string"}
                },
                "required": ["s3_document_package_uri"]
            }
        }
    ]
}

# Create Gateway resource
try:
    response = client.create_gateway(
        gatewayName='trade-promotion-agents',
        targetSource=json.dumps(lambda_config),
        executionRoleArn=f'arn:aws:iam::{ACCOUNT_ID}:role/trade-promotion-lambda-role',
        targetType='lambda'
    )
    print(f"Gateway created: {response}")
except Exception as e:
    print(f"Error: {e}")
    print("\nAvailable operations:")
    print([op for op in dir(client) if not op.startswith('_')])


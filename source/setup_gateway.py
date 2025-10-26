#!/usr/bin/env python3
"""
Setup AgentCore Gateway for trade promotion agents using AWS API
"""
import boto3
import json

client = boto3.client('bedrock-agentcore', region_name='us-east-1')

# Define Lambda tools configuration
lambda_config = {
    "arn": "arn:aws:lambda:us-east-1:782267171941:function:trade-promotion-data-agent",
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
        executionRoleArn='arn:aws:iam::782267171941:role/trade-promotion-lambda-role',
        targetType='lambda'
    )
    print(f"Gateway created: {response}")
except Exception as e:
    print(f"Error: {e}")
    print("\nAvailable operations:")
    print([op for op in dir(client) if not op.startswith('_')])


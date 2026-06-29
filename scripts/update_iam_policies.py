#!/usr/bin/env python3
"""Update AgentCore IAM roles with least-privilege policies"""

import boto3
import json
import os
import sys

ACCOUNT_ID = os.environ.get("AWS_ACCOUNT_ID") or boto3.client('sts').get_caller_identity()['Account']
REGION = os.environ.get("AWS_REGION", "us-east-1")

# Load model ID from shared config, allow env var override
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_MODEL_CONFIG_PATH = os.path.join(_SCRIPT_DIR, '..', 'source', 'model_config.json')
with open(_MODEL_CONFIG_PATH) as _f:
    _DEFAULT_MODEL_ID = json.load(_f)['default_model_id']
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", _DEFAULT_MODEL_ID)

def _model_arns():
    """Return Bedrock model resource ARNs for IAM policies.
    
    Cross-region inference IDs (us.*, eu.*, global.*) use inference-profile ARNs.
    In-region IDs (anthropic.*) use foundation-model ARNs.
    """
    arns = []
    if MODEL_ID.startswith(("us.", "eu.", "au.", "global.")):
        arns.append(f"arn:aws:bedrock:{REGION}:{ACCOUNT_ID}:inference-profile/{MODEL_ID}")
        base_id = MODEL_ID.split(".", 1)[1]
        arns.append(f"arn:aws:bedrock:*::foundation-model/{base_id}")
    else:
        arns.append(f"arn:aws:bedrock:{REGION}::foundation-model/{MODEL_ID}")
    return arns

# Agent IDs from .bedrock_agentcore.yaml
# Update these after running `agentcore launch` for each agent
AGENT_IDS = {
    "orchestrator": os.environ.get("ORCHESTRATOR_AGENT_ID", "YOUR_ORCHESTRATOR_AGENT_ID"),
    "data": os.environ.get("DATA_AGENT_ID", "YOUR_DATA_AGENT_ID"),
    "matching": os.environ.get("MATCHING_AGENT_ID", "YOUR_MATCHING_AGENT_ID"),
    "categorization": os.environ.get("CATEGORIZATION_AGENT_ID", "YOUR_CATEGORIZATION_AGENT_ID")
}

def get_orchestrator_policy():
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "DynamoDBAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:PutItem",
                    "dynamodb:GetItem",
                    "dynamodb:UpdateItem",
                    "dynamodb:Query",
                    "dynamodb:Scan"
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-deductions",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-deductions/index/*",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-campaigns",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-campaigns/index/*",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-matching-results",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-categorization-results",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/AgentWorkflowStatus",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/tpd-config"
                ]
            },
            {
                "Sid": "BedrockModelAccess",
                "Effect": "Allow",
                "Action": "bedrock:InvokeModel",
                "Resource": _model_arns()
            },
            {
                "Sid": "BedrockAgentInvocation",
                "Effect": "Allow",
                "Action": "bedrock:InvokeAgent",
                "Resource": [
                    f"arn:aws:bedrock:{REGION}:{ACCOUNT_ID}:agent/{AGENT_IDS['data']}",
                    f"arn:aws:bedrock:{REGION}:{ACCOUNT_ID}:agent/{AGENT_IDS['matching']}",
                    f"arn:aws:bedrock:{REGION}:{ACCOUNT_ID}:agent/{AGENT_IDS['categorization']}"
                ]
            },
            {
                "Sid": "CloudWatchLogs",
                "Effect": "Allow",
                "Action": [
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT_ID}:log-group:/aws/agentcore/orchestrator-agent:*"
            },
            {
                "Sid": "XRayTracing",
                "Effect": "Allow",
                "Action": [
                    "xray:PutTraceSegments",
                    "xray:PutTelemetryRecords"
                ],
                "Resource": "*",
                "Condition": {
                    "StringEquals": {
                        "aws:RequestedRegion": REGION
                    }
                }
            }
        ]
    }

def get_data_agent_policy():
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "S3DocumentAccess",
                "Effect": "Allow",
                "Action": [
                    "s3:GetObject",
                    "s3:ListBucket",
                    "s3:HeadBucket"
                ],
                "Resource": [
                    f"arn:aws:s3:::trade-promotion-deductions-{ACCOUNT_ID}-{REGION}",
                    f"arn:aws:s3:::trade-promotion-deductions-{ACCOUNT_ID}-{REGION}/*"
                ],
                "Condition": {
                    "StringLike": {
                        "s3:prefix": "deduction_document_packages/*"
                    }
                }
            },
            {
                "Sid": "DynamoDBAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:PutItem",
                    "dynamodb:GetItem",
                    "dynamodb:Query"
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-deductions",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/tpd-config"
                ]
            },
            {
                "Sid": "BedrockModelAccess",
                "Effect": "Allow",
                "Action": "bedrock:InvokeModel",
                "Resource": _model_arns()
            },
            {
                "Sid": "CloudWatchLogs",
                "Effect": "Allow",
                "Action": [
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT_ID}:log-group:/aws/agentcore/data-agent:*"
            }
        ]
    }

def get_matching_agent_policy():
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "DynamoDBReadAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:Query",
                    "dynamodb:Scan"
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-campaigns",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/trade-promotion-campaigns/index/*",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/tpd-config"
                ]
            },
            {
                "Sid": "BedrockModelAccess",
                "Effect": "Allow",
                "Action": "bedrock:InvokeModel",
                "Resource": _model_arns()
            },
            {
                "Sid": "CloudWatchLogs",
                "Effect": "Allow",
                "Action": [
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT_ID}:log-group:/aws/agentcore/matching-agent:*"
            }
        ]
    }

def get_categorization_agent_policy():
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "DynamoDBReadAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:Query"
                ],
                "Resource": f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/tpd-config"
            },
            {
                "Sid": "BedrockModelAccess",
                "Effect": "Allow",
                "Action": "bedrock:InvokeModel",
                "Resource": _model_arns()
            },
            {
                "Sid": "CloudWatchLogs",
                "Effect": "Allow",
                "Action": [
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT_ID}:log-group:/aws/agentcore/categorization-agent:*"
            }
        ]
    }

def update_role_policy(role_name, policy_name, policy_document):
    """Update inline policy for IAM role"""
    iam = boto3.client('iam')
    
    try:
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName=policy_name,
            PolicyDocument=json.dumps(policy_document)
        )
        print(f"✓ Updated {role_name} with policy {policy_name}")
        return True
    except Exception as e:
        print(f"✗ Failed to update {role_name}: {str(e)}")
        return False

def main():
    print(f"Updating IAM policies for AgentCore agents")
    print(f"Account: {ACCOUNT_ID}, Region: {REGION}")
    print(f"Model: {MODEL_ID}\n")
    
    # AgentCore-managed role names from .bedrock_agentcore.yaml
    # Role names are resolved at deploy time via environment or config
    role_suffix_orchestrator = os.environ.get("AGENTCORE_ROLE_SUFFIX_ORCHESTRATOR", "")
    role_suffix_data = os.environ.get("AGENTCORE_ROLE_SUFFIX_DATA", "")
    role_suffix_matching = os.environ.get("AGENTCORE_ROLE_SUFFIX_MATCHING", "")
    role_suffix_categorization = os.environ.get("AGENTCORE_ROLE_SUFFIX_CATEGORIZATION", "")

    policies = {
        f"AmazonBedrockAgentCoreSDKRuntime-us-east-1-{role_suffix_orchestrator}": ("OrchestratorPolicy", get_orchestrator_policy()),
        f"AmazonBedrockAgentCoreSDKRuntime-us-east-1-{role_suffix_data}": ("DataAgentPolicy", get_data_agent_policy()),
        f"AmazonBedrockAgentCoreSDKRuntime-us-east-1-{role_suffix_matching}": ("MatchingAgentPolicy", get_matching_agent_policy()),
        f"AmazonBedrockAgentCoreSDKRuntime-us-east-1-{role_suffix_categorization}": ("CategorizationAgentPolicy", get_categorization_agent_policy())
    }
    
    success_count = 0
    for role_name, (policy_name, policy_doc) in policies.items():
        if update_role_policy(role_name, policy_name, policy_doc):
            success_count += 1
    
    print(f"\n{success_count}/{len(policies)} policies updated successfully")
    
    if success_count < len(policies):
        sys.exit(1)

if __name__ == "__main__":
    main()

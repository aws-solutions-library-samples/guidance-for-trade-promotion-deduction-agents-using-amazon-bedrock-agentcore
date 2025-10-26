# IAM Policy Templates - Least Privilege

## Orchestrator Agent Policy

Replace `ACCOUNT_ID`, `REGION`, and agent IDs with actual values.

```json
{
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
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/trade-promotion-deductions",
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/trade-promotion-deductions/index/*",
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/trade-promotion-campaigns",
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/tpd-config"
      ]
    },
    {
      "Sid": "BedrockModelAccess",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": [
        "arn:aws:bedrock:REGION::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
        "arn:aws:bedrock:REGION::foundation-model/anthropic.claude-3-5-haiku-20241022-v1:0"
      ]
    },
    {
      "Sid": "BedrockAgentInvocation",
      "Effect": "Allow",
      "Action": "bedrock:InvokeAgent",
      "Resource": [
        "arn:aws:bedrock:REGION:ACCOUNT_ID:agent/DATA_AGENT_ID",
        "arn:aws:bedrock:REGION:ACCOUNT_ID:agent/MATCHING_AGENT_ID",
        "arn:aws:bedrock:REGION:ACCOUNT_ID:agent/CATEGORIZATION_AGENT_ID"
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
      "Resource": "arn:aws:logs:REGION:ACCOUNT_ID:log-group:/aws/agentcore/orchestrator-agent:*"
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
          "aws:RequestedRegion": "REGION"
        }
      }
    }
  ]
}
```

## Data Agent Policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "S3DocumentAccess",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::trade-promotion-deductions-ACCOUNT_ID-REGION",
        "arn:aws:s3:::trade-promotion-deductions-ACCOUNT_ID-REGION/*"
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
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/trade-promotion-deductions",
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/tpd-config"
      ]
    },
    {
      "Sid": "BedrockModelAccess",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:REGION::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0"
    },
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:REGION:ACCOUNT_ID:log-group:/aws/agentcore/data-agent:*"
    }
  ]
}
```

## Matching Agent Policy

```json
{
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
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/trade-promotion-campaigns",
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/trade-promotion-campaigns/index/*",
        "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/tpd-config"
      ]
    },
    {
      "Sid": "BedrockModelAccess",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:REGION::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0"
    },
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:REGION:ACCOUNT_ID:log-group:/aws/agentcore/matching-agent:*"
    }
  ]
}
```

## Categorization Agent Policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DynamoDBReadAccess",
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:Query"
      ],
      "Resource": "arn:aws:dynamodb:REGION:ACCOUNT_ID:table/tpd-config"
    },
    {
      "Sid": "BedrockModelAccess",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:REGION::foundation-model/anthropic.claude-3-5-haiku-20241022-v1:0"
    },
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:REGION:ACCOUNT_ID:log-group:/aws/agentcore/categorization-agent:*"
    }
  ]
}
```

## Notes

- Replace all placeholder values before deployment
- Each agent has minimal permissions for its function
- XRay wildcard is acceptable (AWS service requirement)
- S3 access restricted to specific prefix
- DynamoDB access scoped to specific tables and indexes
- Bedrock access limited to specific model versions
- CloudWatch logs scoped to agent-specific log groups

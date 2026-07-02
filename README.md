# Guidance for Trade Promotion Deduction Agents using Amazon Bedrock AgentCore

## Table of Contents

1. [Overview](#overview)
    - [Cost](#cost)
2. [Prerequisites](#prerequisites)
    - [Operating System](#operating-system)
3. [Automated Deployment](#automated-deployment)
4. [Manual Deployment](#manual-deployment)
5. [Deployment Validation](#deployment-validation)
6. [Running the Guidance](#running-the-guidance)
7. [Next Steps](#next-steps)
8. [Cleanup](#cleanup)
9. [Notices](#notices)
10. [FAQ, known issues, additional considerations, and limitations](#faq-known-issues-additional-considerations-and-limitations)
11. [Authors](#authors)

## Overview

### Why did we build this Guidance?

Trade promotion deductions are a significant challenge for consumer packaged goods (CPG) manufacturers, with billions of dollars in deductions processed annually. Manual validation of these deductions is time-consuming, error-prone, and requires significant human resources. This Guidance automates the validation process using AI agents that can:

- Extract data from multiple document types (deal sheets, invoices, scan-back reports)
- Perform three-way matching against campaign agreements and sales data
- Validate amounts with configurable variance thresholds
- Categorize deductions for proper accounting treatment
- Provide audit trails for compliance

### Architecture

![Architecture Diagram](docs/architecture-diagram.jpg)

This architecture diagram shows how multi-agent orchestration on **Amazon Bedrock AgentCore** automates three-way matching validation for trade promotion deductions.

The system uses a multi-agent architecture built on **Amazon Bedrock AgentCore** with the **Strands** framework:

1. **[Orchestrator Agent](docs/orchestrator-agent.md)** - Coordinates the workflow between specialized agents
2. **[Data Agent](docs/data-agent.md)** - Extracts and validates data from S3 document packages
3. **[Matching Agent](docs/matching-agent.md)** - Performs three-way matching and amount verification
4. **[Categorization Agent](docs/categorization-agent.md)** - Classifies deductions for accounting purposes

**Data Flow:**
1. Documents uploaded to S3 trigger the orchestrator
2. Data agent extracts structured data from documents
3. Matching agent validates against DynamoDB campaign data
4. Categorization agent assigns proper accounting categories
5. Results stored in DynamoDB with complete audit trail
6. Frontend displays validation results and recommendations

### Cost

_You are responsible for the cost of the AWS services used while running this Guidance. As of May 2026, the cost for running this Guidance with the default settings in the US East (N. Virginia) region is approximately $450-600 per month for processing 10,000 deductions._

_We recommend creating a [Budget](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) through [AWS Cost Explorer](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/) to help manage costs. Prices are subject to change. For full details, refer to the pricing webpage for each AWS service used in this Guidance._

### Sample Cost Table

The following table provides a sample cost breakdown for deploying this Guidance with the default parameters in the US East (N. Virginia) Region for one month processing 10,000 deductions.

| AWS service  | Dimensions | Cost [USD] |
| ----------- | ------------ | ------------ |
| Amazon Bedrock AgentCore | 4 agent runtimes, 10,000 invocations | $400.00 |
| Amazon Bedrock (Claude Sonnet 4) | ~50M input tokens, ~5M output tokens | $150.00 |
| Amazon DynamoDB | 5 tables, 10,000 reads/writes per month | $5.00 |
| Amazon S3 | 10GB storage, 10,000 GET/PUT requests | $2.50 |
| Amazon Cognito | 100 active users per month | $0.00 |
| Amazon CloudWatch Logs | 10GB logs per month | $5.00 |
| **Total estimated cost** | | **$562.50/month** |

## Prerequisites

> ⚠️ **Authentication Required:** The deployment uses Amazon Cognito User Pools for authentication. Users must sign in before invoking the AgentCore agents. Run `scripts/setup_cognito.sh` to create the User Pool, Identity Pool, and associated IAM roles. Unauthenticated access is not permitted.

### Operating System

These deployment instructions are optimized to work on **macOS, Linux, and Windows with WSL2**. The deployment uses Python 3.11+ and requires the following tools:

**Required Software:**
- Python 3.11 or higher
- AWS CLI v2
- Git
- Node.js 18+ and npm (for frontend)
- AWS CDK (`npm install -g aws-cdk`)

**Installation Commands (macOS/Linux):**
```bash
# Install Python dependencies
pip3 install --upgrade pip
pip3 install bedrock-agentcore strands-agents boto3

# Install AWS CLI v2
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Install Node.js (for frontend)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs
```

### AWS Account Requirements

**Required AWS Services:**
- Amazon Bedrock (Claude Sonnet 4 available by default)
- Amazon Bedrock AgentCore
- Amazon DynamoDB
- Amazon S3
- Amazon Cognito
- Amazon CloudFront
- AWS IAM with permissions to create roles and policies

**Service Enablement:**
1. Enable Amazon Bedrock in US East (N. Virginia) region
2. Enable Bedrock AgentCore

**IAM Permissions Required:**
- Full access to Bedrock, DynamoDB, S3, Cognito, IAM, CloudWatch Logs
- Ability to create and attach IAM roles and policies

### Supported Regions

This Guidance is currently supported in the following AWS Regions where Amazon Bedrock AgentCore is available:
- US East (N. Virginia) - us-east-1 (recommended)
- US West (Oregon) - us-west-2

## Automated Deployment

For automated deployment, a one-click deploy script (`deploy.sh`) is available. This script automates all deployment steps including dependency installation, infrastructure creation, agent deployment, frontend build, and validation.

**Usage:**

```bash
# Clone the repository
git clone https://github.com/aws-solutions-library-samples/guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore.git
cd guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore

# Make the script executable and run it
chmod +x deploy.sh
./deploy.sh
```

**What the script does:**
- Installs all required dependencies (Python, Node.js, AWS CDK, AgentCore CLI)
- Bootstraps CDK if needed
- Deploys backend infrastructure (S3 bucket, DynamoDB tables)
- Populates DynamoDB tables with reference data
- Deploys all 4 agents to Bedrock AgentCore
- Builds and deploys the React frontend via CloudFront
- Configures Cognito Identity Pool for authentication
- Validates the deployment was successful

**Environment:**
- Designed for AWS CodeBuild environments running Amazon Linux 2023
- Can also be run on Amazon Linux 2023 EC2 instances or local Linux/macOS environments
- Requires AWS CLI configured with appropriate credentials

**Note:** For a detailed understanding of each deployment step, see the [Manual Deployment](#manual-deployment) section below.

## Manual Deployment

1. **Clone the repository**
   ```bash
   git clone https://github.com/aws-solutions-library-samples/guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore.git
   cd guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore
   ```

2. **Set up Python environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r source/requirements-agentcore.txt
   ```

3. **Configure AWS credentials**
   ```bash
   aws configure
   # Enter your AWS Access Key ID, Secret Access Key, and default region (us-east-1)
   ```

4. **Deploy backend infrastructure (S3 + DynamoDB)**
   ```bash
   cd deployment
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cdk deploy --require-approval never
   ```

5. **Populate DynamoDB tables with reference data**
   ```bash
   python3 populate_tables.py
   cd ..
   ```

6. **Deploy the agents**
   ```bash
   cd scripts
   ./deploy_agents.sh
   cd ..
   ```
   This script will:
   - Deploy the Orchestrator Agent
   - Deploy the Data Agent
   - Deploy the Matching Agent
   - Deploy the Categorization Agent
   
   Each deployment takes approximately 2-3 minutes.

7. **Capture agent ARNs**
   ```bash
   cd source
   agentcore status
   ```
   Note the Agent ARN for the orchestrator (format: `arn:aws:bedrock-agentcore:us-east-1:ACCOUNT_ID:runtime/orchestrator_agentcore-XXXXX`)

8. **Deploy the frontend**
   ```bash
   cd ../frontend
   cp .env.example .env
   # Edit .env with your deployed resource IDs (from agentcore status and CDK outputs)
   npm install
   npm run build
   ```

9. **Deploy frontend to CloudFront**
   ```bash
   cd ../frontend-infrastructure
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cdk deploy --require-approval never
   # Then sync the built frontend:
   aws s3 sync ../frontend/build/ s3://$(aws cloudformation describe-stacks --stack-name TradePromotionFrontendStack --query 'Stacks[0].Outputs[?OutputKey==`BucketName`].OutputValue' --output text)/
   aws cloudfront create-invalidation --distribution-id $(aws cloudformation describe-stacks --stack-name TradePromotionFrontendStack --query 'Stacks[0].Outputs[?OutputKey==`DistributionId`].OutputValue' --output text) --paths "/*"
   ```

## Deployment Validation

1. **Verify CloudFormation stacks** (if using CDK deployment)
   ```bash
   aws cloudformation describe-stacks --stack-name TradePromotionDeductionStack
   ```
   Status should show `CREATE_COMPLETE`.

2. **Verify agent deployments**
   ```bash
   cd source
   agentcore status
   ```
   All 4 agents should show status `Ready - Agent deployed and endpoint available`.

3. **Verify DynamoDB tables**
   ```bash
   aws dynamodb list-tables
   ```
   Should show tables: `trade-promotion-deductions`, `trade-promotion-campaigns`, `tpd-config`, `trade-promotion-matching-results`, `trade-promotion-categorization-results`

4. **Verify S3 bucket**
   ```bash
   aws s3 ls | grep trade-promotion-deductions
   ```
   Should show bucket: `trade-promotion-deductions-ACCOUNT_ID-us-east-1`

5. **Test agent invocation**
   ```bash
   cd source
   agentcore invoke '{"s3_uri": "s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1/deduction_document_packages/scenario1_perfect_match/"}'
   ```
   Should return successful processing response with matching results.

## Running the Guidance

### Test Scenarios

The Guidance includes three pre-configured test scenarios:

**Scenario 1: Perfect Match**
- Location: `s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1/deduction_document_packages/scenario1_perfect_match/`
- Expected Result: Auto-matched (4/4 criteria passed)
- Description: All data aligns perfectly across deal sheet, invoice, and scan-back report

**Scenario 2: High Variance**
- Location: `s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1/deduction_document_packages/scenario2_high_variance/`
- Expected Result: Manual review required (2/4 criteria passed)
- Description: Amount variance exceeds threshold, requires human validation

**Scenario 3: Missing Agreement**
- Location: `s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1/deduction_document_packages/scenario3_missing_agreement/`
- Expected Result: Rejected (1/4 criteria passed)
- Description: No matching campaign agreement found

### Running via CLI

```bash
cd source
agentcore invoke '{
  "s3_uri": "s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1/deduction_document_packages/scenario1_perfect_match/"
}'
```

**Expected Output:**
```
[ORCHESTRATOR] ✅ SUCCESS: Data extraction complete
[ORCHESTRATOR] ✅ SUCCESS: Matching complete (91.5% confidence)
[ORCHESTRATOR] ✅ SUCCESS: Auto-matched with campaign CAMP-2024-MEGAMART-001
[ORCHESTRATOR] ✅ SUCCESS: Categorization complete (85% confidence)
[ORCHESTRATOR] ✅ SUCCESS: Workflow completed successfully
```

### Running via Frontend

1. Open browser to the CloudFront URL (from deployment outputs)
2. Sign in with Cognito credentials
3. Select a pre-configured scenario OR upload your own deduction documents
4. Click "Process Deductions"
5. View real-time agent logs and validation results

**Expected Frontend Display:**
- Criteria Passed: 4/4
- Match Confidence: 91.5%
- Auto-Match Eligible: YES
- All validation checks showing green checkmarks

### Interpreting Results

**Matching Criteria:**
1. **Three-Way Match** - Deal sheet, invoice, and sales data align
2. **Amount Verification** - Calculated amount matches actual deduction within threshold
3. **Agreement Match** - Campaign agreement found with 85%+ confidence
4. **Sales Match** - Sales data validates promotion execution with 75%+ confidence

**Status Values:**
- `auto_matched` - All criteria passed, no review needed
- `manual_review` - 2-3 criteria passed, requires human validation
- `rejected` - 0-1 criteria passed, deduction invalid

## Next Steps

### Customization Options

1. **Adjust Variance Thresholds**
   - Edit `tpd-config` DynamoDB table
   - Modify `amount_verification_rules` item
   - Set retailer-specific thresholds

2. **Add Custom Document Types**
   - Update `tools/data_tools.py`
   - Add new document processor functions
   - Update data agent prompt

3. **Integrate with ERP Systems**
   - Add API Gateway endpoints
   - Create Lambda functions for ERP integration
   - Update orchestrator to trigger ERP updates

4. **Enhanced Categorization**
   - Train custom classification model
   - Update categorization agent prompt
   - Add industry-specific categories

5. **Multi-Region Deployment**
   - Deploy agents in additional regions
   - Configure cross-region DynamoDB replication
   - Update frontend for region selection

## Cleanup

1. **Destroy AgentCore agents**
   ```bash
   cd source
   agentcore configure --entrypoint orchestrator_agentcore.py
   agentcore destroy
   
   agentcore configure --entrypoint data_agent_agentcore.py
   agentcore destroy
   
   agentcore configure --entrypoint matching_agent_agentcore.py
   agentcore destroy
   
   agentcore configure --entrypoint categorization_agent_agentcore.py
   agentcore destroy
   ```

2. **Delete DynamoDB tables**
   ```bash
   aws dynamodb delete-table --table-name trade-promotion-deductions
   aws dynamodb delete-table --table-name trade-promotion-campaigns
   aws dynamodb delete-table --table-name tpd-config
   aws dynamodb delete-table --table-name trade-promotion-matching-results
   aws dynamodb delete-table --table-name trade-promotion-categorization-results
   ```

3. **Empty and delete S3 bucket**
   ```bash
   aws s3 rm s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1 --recursive
   aws s3 rb s3://trade-promotion-deductions-ACCOUNT_ID-us-east-1
   ```

4. **Delete Cognito resources**
   ```bash
   aws cognito-idp delete-user-pool --user-pool-id YOUR_USER_POOL_ID
   aws cognito-identity delete-identity-pool --identity-pool-id YOUR_IDENTITY_POOL_ID
   ```

5. **Delete IAM roles and policies**
   ```bash
   aws iam delete-role-policy --role-name Cognito_TradePromotionAuth_Role --policy-name AgentCoreInvokePolicy
   aws iam delete-role --role-name Cognito_TradePromotionAuth_Role
   ```

## Security Considerations

This sample code is intended for demonstration and educational purposes. When adapting for production use, consider the following:

- **File upload validation:** The frontend file upload service (`frontend/src/services/upload.js`) does not enforce file type, file size, or content validation before uploading to S3. In production, implement server-side validation to restrict accepted file types (e.g., PDF, CSV, XLSX only), enforce maximum file size limits, and scan uploaded content for malware to prevent cost amplification and abuse.

- **Input sanitization:** The AgentCore agents process user-provided S3 URIs. In production, add additional input validation and rate limiting at the API layer to prevent unauthorized resource access or denial-of-service via excessive invocations.

- **Authentication:** This sample requires Cognito User Pool authentication. For production, consider adding MFA, IP-based access controls, and session timeout policies appropriate to your security requirements.

- **IAM least privilege:** The deployment scripts create IAM policies scoped to specific resources. Review and further restrict these policies based on your organization's security standards before deploying to production.

- **Test user creation:** After deployment, create test users via the AWS CLI:
  ```bash
  aws cognito-idp admin-create-user --user-pool-id <USER_POOL_ID> --username <EMAIL> --region us-east-1
  aws cognito-idp admin-set-user-password --user-pool-id <USER_POOL_ID> --username <EMAIL> --password <YOUR_PASSWORD> --permanent --region us-east-1
  ```

## FAQ, known issues, additional considerations, and limitations

### Known Issues

**Issue: "Amount verification rules configuration not found"**
- **Cause:** DynamoDB config table not populated or IAM permissions missing
- **Resolution:** Run `python3 update_config_table.py` and verify IAM role has DynamoDBFullAccess

**Issue: Frontend shows "403 Forbidden" when invoking agent**
- **Cause:** Cognito role lacks permissions to invoke AgentCore
- **Resolution:** Update Cognito authenticated role with AgentCore invoke permissions

**Issue: Agent shows old code after redeployment**
- **Cause:** AgentCore runtime doesn't automatically restart
- **Resolution:** Run `agentcore destroy` then `agentcore launch` to force fresh deployment

### Additional Considerations

- **Cost Management:** AgentCore runtimes are billed per hour even when idle. Consider destroying agents when not in use for development.
- **Data Privacy:** This Guidance processes financial data. Ensure S3 buckets have encryption enabled and proper access controls.
- **Scalability:** Current configuration handles ~10,000 deductions/month. For higher volumes, consider implementing SQS queues and batch processing.
- **Model Selection:** Claude Sonnet 4 (default) provides best accuracy. The model is configurable via the `BEDROCK_MODEL_ID` environment variable.

### Limitations

- Maximum document package size: 10MB
- Maximum concurrent agent invocations: 10 per account (can be increased via service quota request)
- Supported document formats: Markdown, plain text (PDF/image support requires additional OCR integration)
- Matching confidence requires minimum 75% for sales data, 85% for agreement match

For any feedback, questions, or suggestions, please use the issues tab under this repo.

## Notices

*Customers are responsible for making their own independent assessment of the information in this Guidance. This Guidance: (a) is for informational purposes only, (b) represents AWS current product offerings and practices, which are subject to change without notice, and (c) does not create any commitments or assurances from AWS and its affiliates, suppliers or licensors. AWS products or services are provided "as is" without warranties, representations, or conditions of any kind, whether express or implied. AWS responsibilities and liabilities to its customers are controlled by AWS agreements, and this Guidance is not part of, nor does it modify, any agreement between AWS and its customers.*

## Authors

- AWS Solutions Architects
- Amazon Bedrock AgentCore Team

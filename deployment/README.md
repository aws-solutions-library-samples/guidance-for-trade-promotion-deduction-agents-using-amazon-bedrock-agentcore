
# Trade Promotion Deduction Agents - CDK Deployment

This CDK project deploys the infrastructure for the Trade Promotion Deduction Agents using Amazon Bedrock.

## Infrastructure Components

### S3 Bucket
- **Name**: `trade-promotion-deductions-{account}-{region}`
- **Purpose**: Store trade promotion deduction documents and packages
- **Sample Data**: Includes sample documents in `deduction_document_packages/anyretailer_inc/`

### DynamoDB Tables

#### 1. Trade Promotion Deductions Table
- **Name**: `trade-promotion-deductions`
- **Primary Key**: `deduction_id`
- **Purpose**: Store processed trade promotion deduction data
- **GSIs**: 
  - `retailer-gsi` (retailer_name_gsi, created_timestamp)
  - `manufacturer-gsi` (manufacturer_gsi, created_timestamp)

#### 2. Campaigns Table
- **Name**: `trade-promotion-campaigns`
- **Primary Key**: `campaign_id`
- **Purpose**: Store trade promotion campaign reference data
- **GSIs**:
  - `retailer-campaigns-gsi` (retailer_id, created_date)
  - `manufacturer-campaigns-gsi` (manufacturer_id, created_date)

#### 3. Configuration Table
- **Name**: `tpd-config`
- **Primary Key**: `config_key`
- **Purpose**: Store system configuration and reference data

#### 4. Matching Results Table
- **Name**: `trade-promotion-matching-results`
- **Primary Key**: `matching_id`
- **Purpose**: Store matching agent results with timestamps
- **GSI**: `retailer-matching-gsi` (retailer_name, created_timestamp)

#### 5. Categorization Results Table
- **Name**: `trade-promotion-categorization-results`
- **Primary Key**: `categorization_id`
- **Purpose**: Store categorization agent results with timestamps
- **GSI**: `retailer-categorization-gsi` (retailer_name, created_timestamp)

## Deployment Steps

### Prerequisites
- AWS CLI configured with appropriate permissions
- Python 3.8 or later
- Node.js and npm (for CDK)

### Setup Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate.bat
pip install -r requirements.txt
```

### Deploy Infrastructure

```bash
# Synthesize CloudFormation template
cdk synth

# Deploy the stack
cdk deploy

# Populate reference tables with sample data
python populate_tables.py
```

### Deployment Outputs

After successful deployment, the following outputs will be available:
- `S3BucketName`: Name of the created S3 bucket
- `DeductionsTableName`: Name of the deductions table
- `CampaignsTableName`: Name of the campaigns table
- `ConfigTableName`: Name of the configuration table
- `MatchingResultsTableName`: Name of the matching results table
- `CategorizationResultsTableName`: Name of the categorization results table

## Useful Commands

- `cdk ls` - List all stacks in the app
- `cdk synth` - Emit the synthesized CloudFormation template
- `cdk deploy` - Deploy this stack to your default AWS account/region
- `cdk diff` - Compare deployed stack with current state
- `cdk destroy` - Remove the deployed stack and resources
- `cdk docs` - Open CDK documentation

## Cleanup

To remove all deployed resources:

```bash
cdk destroy
```

**Note**: This will delete all data in the DynamoDB tables and S3 bucket.

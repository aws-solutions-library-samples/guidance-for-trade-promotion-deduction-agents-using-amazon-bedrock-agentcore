# Data Agent

## Overview

The Data Agent is responsible for extracting, validating, and storing structured information from trade promotion deduction documents. It serves as the entry point for the deduction processing workflow, transforming unstructured documents into actionable data.

## Purpose

In trade promotion management, deductions arrive in various formats - PDFs, spreadsheets, scanned documents, and email attachments. The Data Agent automates the extraction of critical information from these documents, eliminating manual data entry and reducing processing time from hours to seconds.

## Key Capabilities

### 1. Document Retrieval
- Connects to Amazon S3 to retrieve deduction document packages
- Handles multiple document types in a single package
- Supports various file formats (PDF, Excel, images, text)

### 2. Intelligent Data Extraction
- Uses Amazon Bedrock's Claude Sonnet model for document understanding
- Extracts structured fields including:
  - **Deduction Information**: Deduction ID, reference numbers, total amount
  - **Business Partners**: Retailer name, manufacturer details
  - **Promotion Details**: Promotion name, type, period, discount terms
  - **Product Information**: SKUs, units sold, unit costs
  - **Supporting Documents**: Invoice references, deal sheet numbers

### 3. Data Validation
- Validates extracted data against expected formats
- Checks for completeness and consistency
- Flags missing or ambiguous information
- Ensures numeric fields are properly formatted

### 4. Persistent Storage
- Stores structured data in Amazon DynamoDB
- Generates unique deduction IDs for tracking
- Creates audit trail with timestamps
- Enables downstream agents to access validated data

## Technical Architecture

### Input
- **S3 URI**: Location of deduction document package
- **Document Types**: Deduction claim forms, promotion agreements, sales reports, invoices

### Processing
```
1. Retrieve documents from S3
2. Analyze each document with Claude Sonnet
3. Extract structured fields using prompt engineering
4. Validate data completeness and format
5. Generate unique deduction ID
6. Store in DynamoDB with status='stored'
```

### Output
- **DynamoDB Record**: Complete deduction record with all extracted fields
- **Deduction ID**: Unique identifier for downstream processing
- **Status**: 'stored' indicates successful extraction
- **Metadata**: Document count, processing timestamp, S3 references

## Prompt Engineering

The Data Agent uses a carefully crafted system prompt that:
- Defines the expected output schema
- Provides examples of valid data formats
- Specifies validation rules
- Handles edge cases (missing data, multiple values)
- Ensures consistent field naming

### Key Prompt Sections
1. **Role Definition**: Establishes the agent as a data extraction specialist
2. **Output Schema**: JSON structure with all required fields
3. **Validation Rules**: Numeric formats, date ranges, required fields
4. **S3 Bucket Validation**: Ensures documents are from authorized sources
5. **Error Handling**: Instructions for incomplete or ambiguous data

## Integration Points

### Upstream
- **User Interface**: Receives S3 URI from frontend
- **Orchestrator Agent**: Invoked as first step in workflow

### Downstream
- **DynamoDB**: Stores extracted data for other agents
- **Matching Agent**: Provides deduction data for validation
- **Categorization Agent**: Supplies data for classification

## Performance Characteristics

- **Processing Time**: 15-20 seconds for typical 3-document package
- **Accuracy**: 95%+ field extraction accuracy with Claude Sonnet
- **Throughput**: Can process hundreds of deductions concurrently
- **Cost**: ~$0.02 per deduction (Bedrock API calls + DynamoDB writes)

## Error Handling

### Common Scenarios
1. **Missing Documents**: Logs warning, extracts available data
2. **Unreadable Text**: Attempts OCR, flags for manual review
3. **Ambiguous Values**: Extracts multiple possibilities, notes uncertainty
4. **Invalid S3 Path**: Returns error, prevents processing

### Recovery Mechanisms
- Retries on transient S3 or DynamoDB errors
- Partial extraction when some documents fail
- Detailed error logging for troubleshooting

## Best Practices

### Document Preparation
- Store related documents in single S3 prefix
- Use consistent naming conventions
- Ensure documents are text-searchable (not scanned images)
- Include all supporting documentation in package

### Prompt Optimization
- Regularly review extraction accuracy
- Update prompt with new document formats
- Add examples for edge cases
- Test with diverse document samples

### Monitoring
- Track extraction success rate
- Monitor processing time trends
- Alert on validation failures
- Review flagged deductions

## Sample Output

```json
{
  "deduction_id": "DED-2025-001234",
  "status": "stored",
  "retailer_name": "AnyRetailer Inc",
  "manufacturer_name": "Consumer Goods Corp",
  "total_deduction_amount": 10000.00,
  "units_sold": 10000,
  "promotion_name": "Summer Savings Event",
  "promotion_type": "Volume Discount",
  "promotion_period": "2025-06-01 to 2025-06-30",
  "product_sku": "SKU-12345",
  "deal_sheet_reference": "DS-2025-Q2-001",
  "deduction_reference": "INV-789456",
  "supporting_documents": [
    {
      "type": "deduction_claim",
      "s3_key": "deduction_document_packages/scenario1/claim.pdf"
    },
    {
      "type": "promotion_agreement",
      "s3_key": "deduction_document_packages/scenario1/agreement.pdf"
    },
    {
      "type": "sales_report",
      "s3_key": "deduction_document_packages/scenario1/sales.xlsx"
    }
  ],
  "created_at": "2025-10-19T10:30:00Z"
}
```

## Configuration

### Environment Variables
- `DYNAMODB_TABLE`: Target table for deduction records
- `S3_BUCKET_ALLOWLIST`: Authorized S3 buckets for document retrieval
- `BEDROCK_MODEL`: Claude model version (default: claude-sonnet-4)

### IAM Permissions Required
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::trade-promotion-deductions-*/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/TradePromotionDeductions"
    },
    {
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude-*"
    }
  ]
}
```

## Metrics and Monitoring

### Key Metrics
- **Extraction Success Rate**: Percentage of successful extractions
- **Average Processing Time**: Time per document package
- **Field Completeness**: Percentage of required fields populated
- **Validation Failure Rate**: Deductions flagged for review

### CloudWatch Logs
- Document retrieval events
- Extraction progress updates
- Validation warnings
- DynamoDB write confirmations

## Future Enhancements

1. **Multi-Language Support**: Extract data from non-English documents
2. **OCR Integration**: Handle scanned/image-based documents
3. **Confidence Scoring**: Provide confidence levels per extracted field
4. **Incremental Processing**: Update existing records with new documents
5. **Custom Field Mapping**: Support customer-specific field requirements

## Related Documentation

- [Orchestrator Agent](orchestrator-agent.md)
- [Matching Agent](matching-agent.md)
- [Categorization Agent](categorization-agent.md)
- [System Architecture](architecture.md)
- [Deployment Guide](deployment.md)

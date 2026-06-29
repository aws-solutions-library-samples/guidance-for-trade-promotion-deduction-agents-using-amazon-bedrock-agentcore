# Matching Agent

## Overview

The Matching Agent performs comprehensive validation of trade promotion deductions through three-way matching - comparing deduction claims against promotion agreements, sales records, and supporting documentation. It calculates confidence scores and determines whether deductions qualify for automatic approval.

## Purpose

Trade promotion deductions must be validated against multiple data sources to prevent fraud, errors, and overpayments. The Matching Agent automates this validation process, applying business rules and AI-powered analysis to make accurate approval decisions in seconds rather than hours.

## Key Capabilities

### 1. Three-Way Matching

#### Agreement Matching
- Searches for promotion agreements matching the deduction claim
- Validates customer name, promotion period, and terms
- Calculates confidence score based on field alignment
- **Threshold**: 85% confidence required for auto-approval

#### Sales Data Matching
- Compares claimed units against historical sales records
- Validates sales patterns for the promotion period
- Checks product SKU alignment
- **Threshold**: 75% confidence required for auto-approval

#### Deduction Validation
- Cross-references deduction documentation
- Verifies invoice numbers and references
- Confirms supporting document completeness

### 2. Amount Verification

Performs precise financial validation:
```
Expected Deduction = Units Sold × Unit Cost × Discount Percentage
Variance = |Actual Amount - Expected Amount| / Expected Amount × 100%
```

- Calculates expected deduction based on agreement terms
- Compares against claimed amount
- **Threshold**: ≤5% variance required for auto-approval

### 3. Confidence Scoring

Uses AI to calculate match confidence based on:
- **Exact Matches**: Customer name, SKU, dates (100% weight)
- **Fuzzy Matches**: Similar names, overlapping periods (70-90% weight)
- **Partial Matches**: Related products, approximate dates (50-70% weight)
- **No Match**: Missing or contradictory data (0% weight)

### 4. Decision Logic

Determines final status based on validation results:
- **auto_matched**: All criteria passed, automatic approval
- **requires_review**: Some criteria failed, manual review needed
- **rejected**: Critical criteria failed, automatic rejection

## Technical Architecture

### Input
- **Deduction ID**: From Data Agent
- **DynamoDB Data**: Extracted deduction information
- **Reference Data**: Promotion agreements, sales history

### Processing
```
1. Retrieve deduction record from DynamoDB
2. Search for matching promotion agreement
3. Calculate agreement match confidence
4. Query sales data for validation
5. Calculate sales match confidence
6. Perform amount verification calculation
7. Evaluate all criteria against thresholds
8. Determine final decision (auto/review/reject)
9. Update DynamoDB with matching results
```

### Output
```json
{
  "matching_results": {
    "three_way_match": {
      "agreement_match": {
        "status": "found",
        "confidence": 91.5,
        "matched_agreement": {...}
      },
      "sales_match": {
        "status": "found",
        "confidence": 78.0
      },
      "deduction_match": {
        "status": "valid",
        "confidence": 95.0
      }
    },
    "amount_verification": {
      "requested_amount": 10000.00,
      "estimated_amount": 10000.00,
      "variance_percentage": 0.0,
      "variance_threshold": 5.0,
      "verification_status": "approved"
    },
    "final_decision": {
      "status": "auto_matched",
      "criteria_passed": "4/4",
      "confidence_level": "high",
      "requires_review": false,
      "reason": "All matching criteria met"
    }
  }
}
```

## Validation Criteria

### Criterion 1: Amount Verification
- **Rule**: Variance ≤ 5%
- **Calculation**: |(Actual - Expected) / Expected| × 100%
- **Pass**: 0.0% variance
- **Impact**: Critical - automatic rejection if failed

### Criterion 2: Agreement Match
- **Rule**: Confidence ≥ 85%
- **Factors**: Customer name (40%), promotion period (30%), terms (30%)
- **Pass**: 91.5% confidence
- **Impact**: Critical - requires review if failed

### Criterion 3: Sales Match
- **Rule**: Confidence ≥ 75%
- **Factors**: Volume alignment (50%), SKU match (30%), timing (20%)
- **Pass**: 78% confidence
- **Impact**: High - requires review if failed

### Criterion 4: Document Validation
- **Rule**: All required documents present and valid
- **Checks**: Completeness, readability, consistency
- **Pass**: All documents verified
- **Impact**: Medium - may proceed with warnings

## Matching Algorithms

### Fuzzy Name Matching
Uses Levenshtein distance and phonetic algorithms:
- "AnyRetailer Inc" vs "Any Retailer Incorporated" → 95% match
- "ABC Corp" vs "ABC Corporation" → 98% match
- "XYZ Ltd" vs "XYZ Limited" → 97% match

### Date Range Overlap
Calculates promotion period alignment:
```
Overlap = (Overlapping Days / Total Promotion Days) × 100%
```
- Full overlap → 100%
- Partial overlap → 50-99%
- No overlap → 0%

### Volume Validation
Compares claimed units against historical patterns:
```
Expected Range = Average Sales ± (2 × Standard Deviation)
Confidence = 100% if within range, decreases with distance
```

## Performance Characteristics

- **Processing Time**: 20-25 seconds per deduction
- **Accuracy**: 98%+ correct approval/rejection decisions
- **False Positive Rate**: <1% (incorrect approvals)
- **False Negative Rate**: <3% (incorrect rejections)
- **Throughput**: Hundreds of concurrent validations
- **Cost**: ~$0.03 per deduction (Bedrock + DynamoDB queries)

## Error Handling

### Missing Agreement
- Searches alternative agreement sources
- Checks for similar promotions
- If not found: Status = "requires_review"

### Incomplete Sales Data
- Uses available data for partial validation
- Reduces confidence score proportionally
- Flags for manual verification

### Calculation Errors
- Logs detailed error information
- Defaults to "requires_review" status
- Alerts operations team

## Best Practices

### Agreement Data Management
- Maintain complete promotion agreement database
- Include all historical agreements for reference
- Update agreement terms promptly
- Archive expired agreements with retention policy

### Sales Data Quality
- Ensure timely sales data updates
- Validate data completeness before matching
- Handle data gaps gracefully
- Monitor data freshness

### Threshold Tuning
- Review false positive/negative rates monthly
- Adjust thresholds based on business risk tolerance
- A/B test threshold changes
- Document threshold rationale

### Monitoring
- Track match confidence distributions
- Alert on unusual rejection rates
- Review borderline cases (70-85% confidence)
- Analyze manual review outcomes

## Configuration

### Matching Thresholds
```python
THRESHOLDS = {
    "agreement_match_confidence": 85.0,  # Minimum for auto-approval
    "sales_match_confidence": 75.0,      # Minimum for auto-approval
    "amount_variance_percent": 5.0,      # Maximum acceptable variance
    "document_completeness": 100.0       # All required docs must be present
}
```

### Fuzzy Matching Parameters
```python
FUZZY_MATCH_CONFIG = {
    "name_similarity_threshold": 0.85,   # Levenshtein ratio
    "date_overlap_minimum": 0.70,        # 70% period overlap
    "sku_exact_match_required": True,    # No fuzzy matching for SKUs
    "amount_tolerance_percent": 0.01     # 1% rounding tolerance
}
```

### IAM Permissions Required
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:Query",
        "dynamodb:UpdateItem"
      ],
      "Resource": [
        "arn:aws:dynamodb:*:*:table/TradePromotionDeductions",
        "arn:aws:dynamodb:*:*:table/PromotionAgreements",
        "arn:aws:dynamodb:*:*:table/SalesData"
      ]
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
- **Auto-Approval Rate**: Percentage of deductions auto-approved
- **Average Confidence Score**: Mean confidence across all matches
- **Variance Distribution**: Histogram of amount variances
- **Manual Review Rate**: Percentage requiring human review
- **Processing Time**: P50, P95, P99 latencies

### CloudWatch Alarms
- Agreement match confidence < 50% (potential data issue)
- Sales match failures > 20% (data quality problem)
- Amount variance > 10% (potential fraud)
- Processing time > 60 seconds (performance degradation)

### Dashboards
- Real-time matching statistics
- Confidence score trends
- Threshold breach analysis
- Manual review queue depth

## Sample Scenarios

### Scenario 1: Perfect Match (Auto-Approval)
```
Agreement Match: 91.5% ✓
Sales Match: 78.0% ✓
Amount Variance: 0.0% ✓
Documents: Complete ✓
Decision: auto_matched
```

### Scenario 2: High Variance (Manual Review)
```
Agreement Match: 88.0% ✓
Sales Match: 82.0% ✓
Amount Variance: 25.0% ✗
Documents: Complete ✓
Decision: requires_review
Reason: Amount variance exceeds 5% threshold
```

### Scenario 3: Missing Agreement (Rejection)
```
Agreement Match: Not found ✗
Sales Match: N/A
Amount Variance: N/A
Documents: Complete ✓
Decision: rejected
Reason: No matching promotion agreement found
```

## Integration Points

### Upstream
- **Data Agent**: Receives deduction ID and extracted data
- **Orchestrator**: Invoked after data extraction completes

### Downstream
- **Categorization Agent**: Provides validation results for classification
- **DynamoDB**: Updates deduction record with matching results
- **Manual Review Queue**: Routes borderline cases to human reviewers

## Future Enhancements

1. **Machine Learning Models**: Train custom models on historical decisions
2. **Anomaly Detection**: Identify unusual patterns suggesting fraud
3. **Dynamic Thresholds**: Adjust thresholds based on risk profiles
4. **Multi-Currency Support**: Handle international deductions
5. **Blockchain Verification**: Immutable audit trail for high-value deductions

## Related Documentation

- [Data Agent](data-agent.md)
- [Categorization Agent](categorization-agent.md)
- [Orchestrator Agent](orchestrator-agent.md)
- [Validation Rules](validation-rules.md)
- [Threshold Configuration](threshold-config.md)

# Categorization Agent

## Overview

The Categorization Agent is the final decision-maker in the trade promotion deduction workflow. It analyzes validation results from the Matching Agent, applies business rules, and determines the appropriate action: automatic approval, manual review, or rejection.

## Purpose

Not all deductions follow the same path. Some qualify for immediate payment, others require supervisor review, and some must be rejected. The Categorization Agent ensures each deduction is routed correctly based on confidence scores, validation results, and business policies.

## Key Capabilities

### 1. Decision Classification

Categorizes deductions into three outcomes:

#### Auto-Matched (Automatic Approval)
- All validation criteria passed
- High confidence scores across all checks
- No anomalies or red flags
- Ready for immediate payment processing

#### Requires Review (Manual Review)
- Some criteria passed, others borderline
- Medium confidence scores (70-85%)
- Unusual patterns detected
- Routed to supervisor queue

#### Rejected (Automatic Rejection)
- Critical criteria failed
- Low confidence scores (<70%)
- Missing required documentation
- Potential fraud indicators

### 2. Confidence Level Assessment

Assigns overall confidence based on validation results:
- **High**: All criteria passed with strong scores (>85%)
- **Medium**: Most criteria passed, some borderline (70-85%)
- **Low**: Multiple criteria failed or weak scores (<70%)

### 3. Reason Generation

Provides clear, actionable explanations:
- "All matching criteria met - deduction auto-matched and flagged as valid"
- "Amount variance of 25% exceeds threshold - requires supervisor review"
- "No matching promotion agreement found - deduction rejected"

### 4. Routing Logic

Determines next steps based on classification:
- **Auto-Matched**: Route to payment processing system
- **Requires Review**: Add to manual review queue with priority
- **Rejected**: Send rejection notification to retailer

## Technical Architecture

### Input
- **Deduction ID**: From Matching Agent
- **Matching Results**: Three-way match confidence scores
- **Amount Verification**: Variance calculation results
- **Validation Status**: Pass/fail for each criterion

### Processing
```
1. Retrieve matching results from DynamoDB
2. Evaluate each validation criterion
3. Count criteria passed vs. total criteria
4. Calculate overall confidence level
5. Apply business rules for classification
6. Generate human-readable reason
7. Determine routing destination
8. Update DynamoDB with final decision
9. Trigger downstream actions (payment/review/notification)
```

### Output
```json
{
  "status": "auto_matched",
  "criteria_passed": "4/4",
  "confidence_level": "high",
  "requires_review": false,
  "auto_match": true,
  "reason": "All matching criteria met - deduction auto-matched and flagged as valid",
  "routing": {
    "destination": "payment_processing",
    "priority": "standard",
    "sla_hours": 24
  },
  "categorization_timestamp": "2025-10-19T10:35:00Z"
}
```

## Decision Matrix

### Auto-Matched Criteria
All of the following must be true:
- ✓ Amount variance ≤ 5%
- ✓ Agreement match confidence ≥ 85%
- ✓ Sales match confidence ≥ 75%
- ✓ All required documents present

**Result**: Automatic approval, payment within 24 hours

### Requires Review Criteria
Any of the following:
- Amount variance 5-15%
- Agreement match confidence 70-85%
- Sales match confidence 60-75%
- Minor document issues

**Result**: Manual review queue, 48-hour SLA

### Rejected Criteria
Any of the following:
- Amount variance > 15%
- Agreement match confidence < 70%
- Sales match confidence < 60%
- No matching agreement found
- Critical document missing

**Result**: Automatic rejection, retailer notification

## Business Rules Engine

### Rule 1: Perfect Match Fast-Track
```python
if (amount_variance == 0.0 and 
    agreement_confidence >= 90.0 and 
    sales_confidence >= 80.0):
    return "auto_matched", priority="expedited"
```

### Rule 2: High-Value Review
```python
if deduction_amount > 50000.00:
    if confidence_level == "medium":
        return "requires_review", priority="high"
```

### Rule 3: Repeat Offender Flag
```python
if retailer_rejection_rate > 0.20:  # 20% rejection rate
    return "requires_review", priority="high", flag="repeat_offender"
```

### Rule 4: New Retailer Caution
```python
if retailer_deduction_count < 5:  # First 5 deductions
    if confidence_level != "high":
        return "requires_review", priority="standard"
```

### Rule 5: Seasonal Promotion Validation
```python
if promotion_type == "seasonal" and amount_variance > 3.0:
    return "requires_review", reason="Seasonal promotion variance check"
```

## Performance Characteristics

- **Processing Time**: 8-10 seconds per deduction
- **Accuracy**: 99%+ correct routing decisions
- **Auto-Approval Rate**: 60-70% (varies by data quality)
- **Manual Review Rate**: 25-35%
- **Rejection Rate**: 5-10%
- **Throughput**: Thousands of concurrent categorizations
- **Cost**: ~$0.01 per deduction (Bedrock + DynamoDB updates)

## Error Handling

### Missing Matching Results
- Defaults to "requires_review" status
- Logs error for investigation
- Alerts operations team

### Ambiguous Criteria
- Applies conservative decision (review vs. approve)
- Documents ambiguity in reason field
- Flags for rule refinement

### System Failures
- Implements retry logic with exponential backoff
- Falls back to manual review queue
- Maintains audit trail of failures

## Best Practices

### Rule Management
- Document all business rules with rationale
- Version control rule changes
- A/B test new rules before full deployment
- Review rule effectiveness quarterly

### Threshold Optimization
- Monitor auto-approval accuracy
- Adjust thresholds based on false positive/negative rates
- Balance automation vs. risk tolerance
- Consider seasonal variations

### Reason Quality
- Use clear, non-technical language
- Provide actionable next steps
- Include specific values that triggered decision
- Avoid jargon in retailer-facing messages

### Monitoring
- Track categorization distribution (auto/review/reject)
- Alert on unusual shifts in distribution
- Review manual override patterns
- Analyze rejected deduction characteristics

## Configuration

### Decision Thresholds
```python
CATEGORIZATION_CONFIG = {
    "auto_approval": {
        "amount_variance_max": 5.0,
        "agreement_confidence_min": 85.0,
        "sales_confidence_min": 75.0,
        "document_completeness_min": 100.0
    },
    "manual_review": {
        "amount_variance_max": 15.0,
        "agreement_confidence_min": 70.0,
        "sales_confidence_min": 60.0
    },
    "rejection": {
        "amount_variance_max": 15.0,  # Exceeding triggers rejection
        "agreement_confidence_min": 70.0,  # Below triggers rejection
        "critical_document_missing": True
    }
}
```

### Routing Configuration
```python
ROUTING_CONFIG = {
    "auto_matched": {
        "destination": "payment_processing_api",
        "sla_hours": 24,
        "notification": "retailer_approval_email"
    },
    "requires_review": {
        "destination": "manual_review_queue",
        "sla_hours": 48,
        "priority_rules": {
            "high_value": "amount > 50000",
            "repeat_offender": "rejection_rate > 0.20",
            "new_retailer": "deduction_count < 5"
        }
    },
    "rejected": {
        "destination": "rejection_notification_service",
        "notification": "retailer_rejection_email",
        "appeal_window_days": 30
    }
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
        "dynamodb:UpdateItem",
        "dynamodb:Query"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/TradePromotionDeductions"
    },
    {
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "sqs:SendMessage"
      ],
      "Resource": [
        "arn:aws:sqs:*:*:payment-processing-queue",
        "arn:aws:sqs:*:*:manual-review-queue",
        "arn:aws:sqs:*:*:rejection-notification-queue"
      ]
    }
  ]
}
```

## Metrics and Monitoring

### Key Metrics
- **Auto-Approval Rate**: Percentage of deductions auto-approved
- **Manual Review Rate**: Percentage requiring human review
- **Rejection Rate**: Percentage automatically rejected
- **Override Rate**: Manual reviews that reverse categorization
- **Processing Time**: Time to categorize after matching completes

### CloudWatch Alarms
- Auto-approval rate drops below 50% (data quality issue)
- Rejection rate exceeds 15% (systemic problem)
- Manual review queue depth > 1000 (capacity issue)
- Processing time > 30 seconds (performance degradation)

### Dashboards
- Real-time categorization distribution
- Confidence level trends
- Routing destination breakdown
- SLA compliance tracking

## Sample Scenarios

### Scenario 1: Perfect Match
```
Input:
  Amount Variance: 0.0%
  Agreement Confidence: 91.5%
  Sales Confidence: 78.0%
  Documents: Complete

Output:
  Status: auto_matched
  Criteria Passed: 4/4
  Confidence Level: high
  Routing: payment_processing
  Reason: All matching criteria met
```

### Scenario 2: Borderline Case
```
Input:
  Amount Variance: 8.0%
  Agreement Confidence: 82.0%
  Sales Confidence: 73.0%
  Documents: Complete

Output:
  Status: requires_review
  Criteria Passed: 2/4
  Confidence Level: medium
  Routing: manual_review_queue
  Reason: Amount variance of 8% exceeds 5% threshold
```

### Scenario 3: Clear Rejection
```
Input:
  Amount Variance: N/A
  Agreement Confidence: Not found
  Sales Confidence: N/A
  Documents: Complete

Output:
  Status: rejected
  Criteria Passed: 0/4
  Confidence Level: low
  Routing: rejection_notification
  Reason: No matching promotion agreement found
```

## Integration Points

### Upstream
- **Matching Agent**: Receives validation results
- **Orchestrator**: Invoked as final workflow step

### Downstream
- **Payment Processing System**: Receives auto-approved deductions
- **Manual Review Queue**: Receives borderline cases
- **Notification Service**: Sends approval/rejection emails
- **Analytics Platform**: Logs all decisions for reporting

## Audit and Compliance

### Audit Trail
Every categorization decision includes:
- Timestamp of decision
- Input criteria values
- Applied business rules
- Final classification
- Routing destination
- User/system that triggered override (if applicable)

### Compliance Requirements
- SOX compliance for financial decisions
- Audit trail retention: 7 years
- Decision explainability for disputes
- Override authorization tracking

## Future Enhancements

1. **Machine Learning Classification**: Train models on historical decisions
2. **Risk Scoring**: Assign risk scores to each deduction
3. **Predictive Analytics**: Forecast approval likelihood before full processing
4. **Dynamic Rules**: Adjust rules based on real-time fraud patterns
5. **Multi-Tier Review**: Route complex cases to specialized reviewers
6. **Automated Appeals**: Handle retailer appeals with AI assistance

## Related Documentation

- [Data Agent](data-agent.md)
- [Matching Agent](matching-agent.md)
- [Orchestrator Agent](orchestrator-agent.md)
- [Business Rules Configuration](business-rules.md)
- [Manual Review Process](manual-review.md)

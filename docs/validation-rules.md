# Validation Rules

## Overview

This document defines the comprehensive validation rules used by the Trade Promotion Deduction system to ensure accuracy, prevent fraud, and maintain compliance. These rules are applied by the Matching Agent during the three-way matching process.

## Validation Criteria

The system evaluates four primary criteria to determine if a deduction qualifies for automatic approval:

### 1. Amount Verification
### 2. Agreement Match
### 3. Sales Data Match
### 4. Document Validation

Each criterion has specific thresholds and calculation methods detailed below.

---

## 1. Amount Verification

### Purpose
Validates that the claimed deduction amount matches the expected amount based on promotion terms and actual sales volume.

### Calculation
```
Expected Deduction = Units Sold × Unit Cost × Discount Percentage
Variance = |Actual Amount - Expected Amount| / Expected Amount × 100%
```

### Thresholds

| Variance Range | Status | Action |
|---------------|--------|--------|
| 0% - 5% | ✅ Approved | Auto-approval eligible |
| 5.01% - 15% | ⚠️ Review Required | Manual review queue |
| > 15% | ❌ Rejected | Automatic rejection |

### Examples

#### Example 1: Perfect Match (0% Variance)
```
Units Sold: 10,000
Unit Cost: $5.00
Discount: 20%
Expected: 10,000 × $5.00 × 20% = $10,000
Actual Claimed: $10,000
Variance: 0%
Result: ✅ APPROVED
```

#### Example 2: Minor Variance (3% Variance)
```
Units Sold: 5,000
Unit Cost: $8.00
Discount: 15%
Expected: 5,000 × $8.00 × 15% = $6,000
Actual Claimed: $6,180
Variance: |6,180 - 6,000| / 6,000 × 100% = 3%
Result: ✅ APPROVED
```

#### Example 3: High Variance (25% Variance)
```
Units Sold: 2,000
Unit Cost: $10.00
Discount: 10%
Expected: 2,000 × $10.00 × 10% = $2,000
Actual Claimed: $2,500
Variance: |2,500 - 2,000| / 2,000 × 100% = 25%
Result: ❌ REJECTED
```

### Special Cases

#### Rounding Tolerance
- Variances < 1% may be due to rounding
- System applies 0.5% tolerance for rounding differences
- Example: $10,000.49 vs $10,000.00 = 0.0049% (approved)

#### Multi-Product Deductions
- Calculate expected amount per product
- Sum all products for total expected
- Apply variance threshold to total

#### Tiered Discounts
- Use weighted average discount rate
- Calculate based on volume tiers achieved
- Document tier breakpoints in agreement

---

## 2. Agreement Match

### Purpose
Validates that a valid promotion agreement exists and matches the deduction claim details.

### Matching Factors

| Factor | Weight | Description |
|--------|--------|-------------|
| Customer Name | 40% | Exact or fuzzy match of retailer name |
| Promotion Period | 30% | Date range overlap with claim period |
| Discount Terms | 30% | Discount percentage and type match |

### Confidence Calculation
```
Agreement Confidence = (Customer Match × 0.40) + 
                      (Period Match × 0.30) + 
                      (Terms Match × 0.30)
```

### Thresholds

| Confidence Range | Status | Action |
|-----------------|--------|--------|
| 85% - 100% | ✅ Strong Match | Auto-approval eligible |
| 70% - 84% | ⚠️ Weak Match | Manual review required |
| < 70% | ❌ No Match | Automatic rejection |

### Customer Name Matching

#### Exact Match (100%)
```
Claim: "AnyRetailer Inc"
Agreement: "AnyRetailer Inc"
Match Score: 100%
```

#### Fuzzy Match (95%)
```
Claim: "AnyRetailer Inc"
Agreement: "Any Retailer Incorporated"
Match Score: 95% (Levenshtein distance + phonetic)
```

#### Partial Match (70%)
```
Claim: "AnyRetailer Inc"
Agreement: "AnyRetailer Corporation"
Match Score: 70% (Different suffix)
```

#### No Match (0%)
```
Claim: "AnyRetailer Inc"
Agreement: "DifferentRetailer Corp"
Match Score: 0%
```

### Promotion Period Matching

#### Full Overlap (100%)
```
Claim Period: 2025-06-01 to 2025-06-30
Agreement Period: 2025-06-01 to 2025-06-30
Overlap: 30 days / 30 days = 100%
```

#### Partial Overlap (75%)
```
Claim Period: 2025-06-15 to 2025-07-15
Agreement Period: 2025-06-01 to 2025-06-30
Overlap: 16 days / 30 days = 53%
Adjusted Score: 75% (within tolerance)
```

#### No Overlap (0%)
```
Claim Period: 2025-08-01 to 2025-08-31
Agreement Period: 2025-06-01 to 2025-06-30
Overlap: 0 days
Match Score: 0%
```

### Discount Terms Matching

#### Exact Match (100%)
```
Claim: 20% volume discount
Agreement: 20% volume discount
Match Score: 100%
```

#### Close Match (90%)
```
Claim: 20% discount
Agreement: 20% off-invoice discount
Match Score: 90% (Same rate, different type)
```

#### Mismatch (0%)
```
Claim: 20% discount
Agreement: 15% discount
Match Score: 0%
```

---

## 3. Sales Data Match

### Purpose
Validates that claimed sales volume aligns with historical sales patterns and actual transaction records.

### Matching Factors

| Factor | Weight | Description |
|--------|--------|-------------|
| Volume Alignment | 50% | Claimed units vs historical average |
| SKU Match | 30% | Product SKU exact match |
| Timing Validation | 20% | Sales occurred during promotion period |

### Confidence Calculation
```
Sales Confidence = (Volume Match × 0.50) + 
                  (SKU Match × 0.30) + 
                  (Timing Match × 0.20)
```

### Thresholds

| Confidence Range | Status | Action |
|-----------------|--------|--------|
| 75% - 100% | ✅ Valid | Auto-approval eligible |
| 60% - 74% | ⚠️ Questionable | Manual review required |
| < 60% | ❌ Invalid | Automatic rejection |

### Volume Validation

Uses statistical analysis to detect anomalies:

```
Expected Range = Average Sales ± (2 × Standard Deviation)
```

#### Within Expected Range (100%)
```
Historical Average: 10,000 units/month
Standard Deviation: 1,000 units
Expected Range: 8,000 - 12,000 units
Claimed: 10,000 units
Result: 100% confidence (within 1 SD)
```

#### Above Expected Range (70%)
```
Historical Average: 10,000 units/month
Standard Deviation: 1,000 units
Expected Range: 8,000 - 12,000 units
Claimed: 15,000 units
Result: 70% confidence (3 SD above, requires review)
```

#### Far Outside Range (0%)
```
Historical Average: 10,000 units/month
Standard Deviation: 1,000 units
Expected Range: 8,000 - 12,000 units
Claimed: 50,000 units
Result: 0% confidence (extreme outlier, likely fraud)
```

### SKU Validation

#### Exact Match (100%)
```
Claim SKU: "SKU-12345"
Sales Record SKU: "SKU-12345"
Match Score: 100%
```

#### No Match (0%)
```
Claim SKU: "SKU-12345"
Sales Record SKU: "SKU-67890"
Match Score: 0%
```

### Timing Validation

#### Sales Within Promotion Period (100%)
```
Promotion: 2025-06-01 to 2025-06-30
Sales Dates: 2025-06-05, 2025-06-12, 2025-06-20
Result: 100% (all sales during promotion)
```

#### Partial Sales Outside Period (60%)
```
Promotion: 2025-06-01 to 2025-06-30
Sales Dates: 2025-05-28, 2025-06-15, 2025-07-05
Result: 60% (1 of 3 sales outside period)
```

---

## 4. Document Validation

### Purpose
Ensures all required supporting documents are present, readable, and consistent.

### Required Documents

| Document Type | Required | Purpose |
|--------------|----------|---------|
| Deduction Claim Form | ✅ Yes | Primary claim details |
| Promotion Agreement | ✅ Yes | Terms and conditions |
| Sales Report | ✅ Yes | Volume validation |
| Invoice/Receipt | ⚠️ Conditional | High-value claims (>$50K) |
| Proof of Payment | ⚠️ Conditional | Disputed claims |

### Validation Checks

#### Completeness (40%)
- All required documents present
- No missing pages or sections
- File sizes within acceptable range

#### Readability (30%)
- Text is extractable (not scanned images)
- OCR quality score > 90%
- No corrupted files

#### Consistency (30%)
- Amounts match across documents
- Dates align with promotion period
- Customer names consistent

### Thresholds

| Completeness | Status | Action |
|-------------|--------|--------|
| 100% | ✅ Complete | Auto-approval eligible |
| 80% - 99% | ⚠️ Incomplete | Manual review required |
| < 80% | ❌ Insufficient | Automatic rejection |

---

## Combined Decision Logic

### Auto-Approval Criteria
All of the following must be true:
```
✅ Amount Variance ≤ 5%
✅ Agreement Confidence ≥ 85%
✅ Sales Confidence ≥ 75%
✅ Document Completeness = 100%
```

### Manual Review Criteria
Any of the following:
```
⚠️ Amount Variance 5% - 15%
⚠️ Agreement Confidence 70% - 84%
⚠️ Sales Confidence 60% - 74%
⚠️ Document Completeness 80% - 99%
```

### Automatic Rejection Criteria
Any of the following:
```
❌ Amount Variance > 15%
❌ Agreement Confidence < 70%
❌ Sales Confidence < 60%
❌ Document Completeness < 80%
❌ No matching agreement found
❌ Critical document missing
```

---

## Business Rules

### Rule 1: High-Value Threshold
```python
if deduction_amount > 50000:
    require_additional_approval = True
    require_invoice_documentation = True
```

### Rule 2: New Retailer Caution
```python
if retailer_deduction_count < 5:
    if confidence_level != "high":
        route_to_manual_review = True
```

### Rule 3: Repeat Offender Flag
```python
if retailer_rejection_rate > 0.20:  # 20% rejection rate
    flag_for_enhanced_review = True
    notify_fraud_team = True
```

### Rule 4: Seasonal Promotion Variance
```python
if promotion_type == "seasonal":
    amount_variance_threshold = 3.0  # Stricter 3% threshold
```

### Rule 5: Multi-Product Validation
```python
if product_count > 10:
    require_detailed_breakdown = True
    apply_aggregate_validation = True
```

---

## Fraud Detection Rules

### Red Flags

#### Amount Anomalies
- Variance > 50% (extreme overpayment claim)
- Round numbers only (e.g., exactly $10,000, $25,000)
- Amounts just below approval thresholds

#### Pattern Anomalies
- Multiple claims same day from same retailer
- Identical amounts across different promotions
- Claims submitted immediately after promotion ends

#### Document Anomalies
- Metadata inconsistencies (creation dates, authors)
- Duplicate documents across claims
- Poor quality scans (potential tampering)

### Fraud Score Calculation
```
Fraud Score = (Amount Anomaly × 0.40) + 
              (Pattern Anomaly × 0.35) + 
              (Document Anomaly × 0.25)
```

| Fraud Score | Action |
|------------|--------|
| 0 - 30 | Normal processing |
| 31 - 60 | Enhanced review |
| 61 - 100 | Fraud investigation |

---

## Threshold Configuration

### Default Thresholds
```yaml
validation_thresholds:
  amount_verification:
    auto_approve_max: 5.0      # 5% variance
    manual_review_max: 15.0    # 15% variance
    
  agreement_match:
    auto_approve_min: 85.0     # 85% confidence
    manual_review_min: 70.0    # 70% confidence
    
  sales_match:
    auto_approve_min: 75.0     # 75% confidence
    manual_review_min: 60.0    # 60% confidence
    
  document_validation:
    auto_approve_min: 100.0    # 100% complete
    manual_review_min: 80.0    # 80% complete
```

### Threshold Tuning Guidelines

#### Conservative (Low Risk Tolerance)
```yaml
amount_verification:
  auto_approve_max: 3.0        # Stricter 3%
agreement_match:
  auto_approve_min: 90.0       # Higher 90%
sales_match:
  auto_approve_min: 80.0       # Higher 80%
```

#### Aggressive (High Automation)
```yaml
amount_verification:
  auto_approve_max: 8.0        # Looser 8%
agreement_match:
  auto_approve_min: 80.0       # Lower 80%
sales_match:
  auto_approve_min: 70.0       # Lower 70%
```

---

## Monitoring and Compliance

### Key Metrics
- **False Positive Rate**: Incorrect auto-approvals
- **False Negative Rate**: Incorrect rejections
- **Manual Review Rate**: Percentage requiring human review
- **Override Rate**: Manual reviews reversing system decision

### Audit Requirements
- All validation decisions logged with timestamps
- Threshold values recorded per decision
- Manual overrides require justification
- 7-year retention for compliance

### Continuous Improvement
- Monthly review of threshold effectiveness
- A/B testing of threshold changes
- Analysis of manual override patterns
- Feedback loop from fraud investigations

---

## Related Documentation

- [Matching Agent](matching-agent.md)
- [Categorization Agent](categorization-agent.md)
- [Threshold Configuration](threshold-config.md)
- [Fraud Detection](fraud-detection.md)

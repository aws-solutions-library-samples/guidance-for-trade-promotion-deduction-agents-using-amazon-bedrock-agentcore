# Amount Verification Configuration

Updated DynamoDB `tpd-config` table with amount verification rules:

## Retailer-Specific Rules

### MegaMart Retail
- Variance Threshold: 5%
- Amount Limit: $50,000

### AnyRetailer
- Variance Threshold: 50%
- Amount Limit: $25,000

### Default (all other retailers)
- Variance Threshold: 10%
- Amount Limit: $50,000

## Purpose
These rules control automatic approval thresholds for trade promotion deductions:
- **Variance Threshold**: Maximum allowed percentage difference between actual and expected deduction amounts
- **Amount Limit**: Maximum deduction amount that can be auto-approved

## Scenario 1 Impact
With MegaMart Retail rules (5% variance, $50K limit), scenario 1 should now auto-approve:
- Actual: $10,000
- Expected: $10,000
- Variance: 0% ✓ (under 5%)
- Amount: $10,000 ✓ (under $50,000)

# Trade Promotion Deduction Agents Test Plan

## Test Scenario 1: Perfect Match (Auto-Approval)

### Test Objective
Validate complete workflow for a perfect match scenario using AgentCore CLI invocation.

### Test Command
```bash
cd ./guidance-for-trade-promotion-deduction-agents-using-amazon-bedrock-agentcore-main/source
agentcore invoke '{"s3_document_package_uri": "s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/scenario1_perfect_match/"}'
```

### Expected Test Data
- **S3 Location**: `s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/scenario1_perfect_match/`
- **Documents**: 6 files (2 Deal Sheets, 2 Scan Back Reports, 2 Billback Invoices)
- **Retailer**: MegaMart Retail
- **Promotion**: "New Year Clean Start" (20% Off)
- **Amount**: $10,000
- **Units**: 10,000

### Expected Agent Log Outputs

#### 1. Data Agent Validation
**Expected Log Pattern**: 
```
[DATA_AGENT] ✅ EXTRACTION_COMPLETE: TPD-MEG-YYYYMMDD-XXXXXXXX | documents=processed | status=stored
```

**Validation Criteria**:
- ✅ Log shows successful document processing
- ✅ Deduction ID format: TPD-MEG-YYYYMMDD-XXXXXXXX
- ✅ Status indicates data stored in DynamoDB
- ✅ No extraction errors

#### 2. Matching Agent Validation
**Expected Log Pattern**:
```
[MATCHING_AGENT] ✅ MATCH_COMPLETE: criteria=4/4 | confidence=high | status=auto_matched
```

**Validation Criteria**:
- ✅ Criteria shows 4/4 (all validation checks passed)
- ✅ Confidence level: high
- ✅ Status: auto_matched (not manual_review)
- ✅ No matching failures

#### 3. Categorization Agent Validation
**Expected Log Pattern**:
```
[CATEGORIZATION_AGENT] ✅ CATEGORY_COMPLETE: type=Promotional_Allowances | confidence=70%
```

**Validation Criteria**:
- ✅ Category type: Promotional_Allowances
- ✅ Confidence percentage shown
- ✅ No categorization errors
- ✅ No "confidence scoring failed" warnings

#### 4. Orchestrator Agent Validation
**Expected Log Pattern**:
```
[ORCHESTRATOR] ✅ WORKFLOW_COMPLETE: TPD-MEG-YYYYMMDD-XXXXXXXX | status=processed | agents=3
```

**Validation Criteria**:
- ✅ Workflow completion confirmed
- ✅ All 3 agents executed (agents=3)
- ✅ Status: processed
- ✅ Consistent deduction ID across workflow

### Expected Response Structure
The final response should contain:
- Deduction processing results
- Matching validation results
- Categorization results
- Overall workflow status

### Error Conditions to Check (Should NOT appear)
- ❌ No "Document Validation Failed" errors
- ❌ No "Confidence scoring failed" warnings  
- ❌ No "AccessDeniedException" errors
- ❌ No agent timeout errors
- ❌ No mixed/malformed log messages
- ❌ No "criteria=partial" in matching results

### Performance Validation
- ✅ Total execution time: <3 minutes
- ✅ No agent failures or exceptions
- ✅ Clean log output with proper agent attribution
- ✅ Successful completion message

### Test Execution Steps
1. Navigate to source directory
2. Execute agentcore invoke command with scenario1 S3 URI
3. Monitor console output for agent log patterns
4. Verify all expected log patterns appear
5. Check final response for success indicators
6. Validate no error conditions present

### Pass/Fail Criteria
**PASS**: 
- All 4 agent log patterns appear correctly
- No error conditions present
- Workflow completes successfully
- Response indicates auto-matched status

**FAIL**: 
- Any expected log pattern missing or malformed
- Any error conditions present
- Workflow fails or times out
- Manual review required instead of auto-match

### CloudWatch Logs Verification
After test execution, verify logs in:
```bash
aws logs tail /aws/bedrock-agentcore/runtimes/orchestrator_agentcore-I0g6Ge8xM5-DEFAULT --log-stream-name-prefix "2025/10/21/[runtime-logs]" --since 5m
```

Expected log sequence:
1. `[ORCHESTRATOR] 🔄 PROCESSING: Starting workflow`
2. `[DATA_AGENT] ✅ EXTRACTION_COMPLETE:`
3. `[MATCHING_AGENT] ✅ MATCH_COMPLETE:`
4. `[CATEGORIZATION_AGENT] ✅ CATEGORY_COMPLETE:`
5. `[ORCHESTRATOR] ✅ WORKFLOW_COMPLETE:`

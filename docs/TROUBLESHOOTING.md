# Troubleshooting Guide

## Common Issues

### 1. AgentCore Deployment Failures

**Issue**: `agentcore launch` fails with permission errors

**Solution**:
```bash
# Ensure you have the correct IAM permissions
aws sts get-caller-identity

# Check AgentCore CLI version
agentcore --version

# Re-authenticate if needed
mwinit -f
```

### 2. Frontend Not Loading

**Issue**: CloudFront returns 403 errors

**Solution**:
- Check S3 bucket policy allows CloudFront access
- Verify CloudFront distribution is deployed
- Check CloudFront origin settings point to correct S3 bucket
- Invalidate CloudFront cache: `aws cloudfront create-invalidation --distribution-id <id> --paths "/*"`

### 3. Cognito Authentication Fails

**Issue**: Cannot sign in to web UI

**Solution**:
- Verify Cognito User Pool and Identity Pool are created
- Check user exists: `aws cognito-idp list-users --user-pool-id <pool-id>`
- Confirm user is verified
- Check frontend `.env` has correct Cognito IDs

### 4. Agent Invocation Errors

**Issue**: "Agent endpoint not available" errors

**Solution**:
```bash
# Check agent status
agentcore list

# View agent logs
aws logs tail /aws/bedrock-agentcore/runtimes/<agent-name> --follow

# Redeploy agent if needed
agentcore launch <agent-name>
```

### 5. DynamoDB Access Denied

**Issue**: Agents cannot read/write to DynamoDB

**Solution**:
- Check IAM role attached to AgentCore has DynamoDB permissions
- Verify table names match configuration
- Check table exists: `aws dynamodb describe-table --table-name trade-promotion-deductions`

### 6. S3 Document Upload Fails

**Issue**: Cannot upload documents to S3

**Solution**:
- Verify S3 bucket exists and is accessible
- Check IAM permissions for S3 PutObject
- Ensure bucket policy allows uploads
- Verify S3 URI format: `s3://bucket-name/path/`

### 7. Workflow Stuck in Processing

**Issue**: Workflow doesn't complete

**Solution**:
```bash
# Check CloudWatch Logs for errors
aws logs filter-log-events \
  --log-group-name /aws/bedrock-agentcore/runtimes/orchestrator_agentcore-<id>-DEFAULT \
  --start-time $(date -u -d '10 minutes ago' +%s)000

# Check DynamoDB for partial results
aws dynamodb get-item \
  --table-name trade-promotion-deductions \
  --key '{"deduction_id":{"S":"<deduction-id>"}}'
```

### 8. Incorrect Matching Results

**Issue**: Three-way matching shows wrong status

**Solution**:
- Check reference data in DynamoDB config tables
- Verify matching thresholds in `config/tpd_config.json`
- Review matching agent logs for calculation details
- Ensure sample documents have correct data format

### 9. Session ID Not Tracking

**Issue**: Web UI shows stale results

**Solution**:
- Hard refresh browser (Ctrl+Shift+R / Cmd+Shift+R)
- Check browser console for errors
- Verify `workflow_session_id` is in DynamoDB items
- Clear browser cache and cookies

### 10. CDK Deployment Fails

**Issue**: `cdk deploy` errors

**Solution**:
```bash
# Bootstrap CDK (first time)
cdk bootstrap aws://<account-id>/<region>

# Check CDK version
cdk --version

# Update CDK if needed
npm install -g aws-cdk@latest

# Check for stack drift
cdk diff
```

## Debugging Tips

### Enable Verbose Logging

Add to agent code:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Monitor CloudWatch Logs

```bash
# Tail logs in real-time
aws logs tail /aws/bedrock-agentcore/runtimes/<agent-name> --follow --format short

# Search for errors
aws logs filter-log-events \
  --log-group-name /aws/bedrock-agentcore/runtimes/<agent-name> \
  --filter-pattern "ERROR"
```

### Check Agent Configuration

```bash
# View agent details
agentcore describe <agent-name>

# Check agent runtime status
aws bedrock-agentcore describe-agent-runtime --agent-runtime-arn <arn>
```

### Validate DynamoDB Data

```bash
# Scan table
aws dynamodb scan --table-name trade-promotion-deductions --limit 5

# Check specific item
aws dynamodb get-item \
  --table-name trade-promotion-deductions \
  --key '{"deduction_id":{"S":"<id>"}}'
```

## Getting Help

- Check [AWS Documentation](https://docs.aws.amazon.com/bedrock/)
- Review [AgentCore Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- Open GitHub issue with logs and error details

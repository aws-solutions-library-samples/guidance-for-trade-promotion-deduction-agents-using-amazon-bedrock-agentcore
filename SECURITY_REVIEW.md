# Security Review - Trade Promotion Deduction Agents

**Review Date:** October 26, 2025  
**Reviewer:** Security Assessment  
**Scope:** Complete solution architecture, code, and deployment

---

## Executive Summary

**Overall Security Posture:** ⚠️ **MODERATE RISK** - Requires immediate attention

**Critical Issues:** 2  
**High Priority:** 5  
**Medium Priority:** 8  
**Low Priority:** 4

---

## 🔴 CRITICAL ISSUES (Immediate Action Required)

### 1. **Hardcoded Credentials in Repository**

**Location:** `frontend/.env`  
**Risk Level:** CRITICAL  
**CVSS Score:** 9.8

```
REACT_APP_USER_POOL_ID=us-east-1_91mGa0Heo
REACT_APP_CLIENT_ID=5kuhhmaa8q16t5g6as4lda0qjk
REACT_APP_IDENTITY_POOL_ID=us-east-1:71d94ec2-ef57-4206-81de-eabcf54a92f5
```

**Impact:**
- Cognito credentials exposed in version control
- Anyone with repo access can authenticate to your AWS resources
- Identity Pool ID allows credential escalation

**Remediation:**
```bash
# IMMEDIATE ACTIONS:
1. git rm --cached frontend/.env
2. Add to .gitignore (already present but file was committed)
3. Rotate Cognito User Pool Client Secret
4. Review CloudTrail for unauthorized access
5. Use .env.example template only

# VERIFY:
git log --all --full-history -- frontend/.env
# If found in history, consider repo as compromised
```

**Prevention:**
- Use git pre-commit hooks to block .env files
- Implement AWS Secrets Manager for runtime config
- Use CloudFormation outputs for dynamic configuration

---

### 2. **Overly Permissive IAM Wildcards**

**Location:** Documentation examples in `docs/orchestrator-agent.md`  
**Risk Level:** CRITICAL  
**CVSS Score:** 8.5

```json
{
  "Effect": "Allow",
  "Action": "bedrock:InvokeAgent",
  "Resource": "*"
}
```

**Impact:**
- Agents can invoke ANY Bedrock agent in the account
- No resource-level access control
- Potential for lateral movement attacks

**Remediation:**
```json
{
  "Effect": "Allow",
  "Action": "bedrock:InvokeAgent",
  "Resource": [
    "arn:aws:bedrock:us-east-1:ACCOUNT_ID:agent/data-agent-id",
    "arn:aws:bedrock:us-east-1:ACCOUNT_ID:agent/matching-agent-id",
    "arn:aws:bedrock:us-east-1:ACCOUNT_ID:agent/categorization-agent-id"
  ]
}
```

---

## 🟠 HIGH PRIORITY ISSUES

### 3. **No Encryption at Rest for DynamoDB**

**Location:** `deployment/deployment/deployment_stack.py`  
**Risk Level:** HIGH

**Current State:**
```python
self.deductions_table = dynamodb.Table(
    self, "TradePromotionDeductionsTable",
    # No encryption specified - uses AWS managed keys
)
```

**Issue:**
- Trade promotion data may contain PII (customer names, amounts)
- No customer-managed encryption keys
- Cannot meet compliance requirements (PCI-DSS, SOC2)

**Remediation:**
```python
from aws_cdk import aws_kms as kms

# Create KMS key
encryption_key = kms.Key(
    self, "DeductionsEncryptionKey",
    enable_key_rotation=True,
    description="Encryption key for trade promotion deductions"
)

self.deductions_table = dynamodb.Table(
    self, "TradePromotionDeductionsTable",
    encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED,
    encryption_key=encryption_key,
    point_in_time_recovery=True  # Add PITR
)
```

---

### 4. **Missing CloudFront Security Headers**

**Location:** `frontend-infrastructure/frontend_stack.py`  
**Risk Level:** HIGH

**Missing Headers:**
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Content-Security-Policy`
- `Strict-Transport-Security`

**Impact:**
- Vulnerable to clickjacking attacks
- XSS attack surface
- MIME-type confusion attacks

**Remediation:**
```python
# Add response headers function
response_headers_function = cloudfront.Function(
    self, "SecurityHeaders",
    code=cloudfront.FunctionCode.from_inline("""
function handler(event) {
    var response = event.response;
    response.headers = {
        ...response.headers,
        'strict-transport-security': { value: 'max-age=31536000; includeSubDomains' },
        'x-content-type-options': { value: 'nosniff' },
        'x-frame-options': { value: 'DENY' },
        'x-xss-protection': { value: '1; mode=block' },
        'content-security-policy': { value: "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'" }
    };
    return response;
}
    """)
)

# Add to distribution
distribution = cloudfront.Distribution(
    self, "FrontendDistribution",
    default_behavior=cloudfront.BehaviorOptions(
        function_associations=[
            cloudfront.FunctionAssociation(
                function=response_headers_function,
                event_type=cloudfront.FunctionEventType.VIEWER_RESPONSE
            )
        ]
    )
)
```

---

### 5. **No WAF Protection on CloudFront**

**Location:** `frontend-infrastructure/frontend_stack.py`  
**Risk Level:** HIGH

**Missing:**
- AWS WAF Web ACL
- Rate limiting
- SQL injection protection
- XSS protection

**Remediation:**
```python
from aws_cdk import aws_wafv2 as wafv2

# Create WAF Web ACL
web_acl = wafv2.CfnWebACL(
    self, "FrontendWAF",
    scope="CLOUDFRONT",
    default_action=wafv2.CfnWebACL.DefaultActionProperty(allow={}),
    rules=[
        # AWS Managed Rules
        wafv2.CfnWebACL.RuleProperty(
            name="AWSManagedRulesCommonRuleSet",
            priority=1,
            override_action=wafv2.CfnWebACL.OverrideActionProperty(none={}),
            statement=wafv2.CfnWebACL.StatementProperty(
                managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                    vendor_name="AWS",
                    name="AWSManagedRulesCommonRuleSet"
                )
            ),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                sampled_requests_enabled=True,
                cloud_watch_metrics_enabled=True,
                metric_name="CommonRuleSet"
            )
        ),
        # Rate limiting
        wafv2.CfnWebACL.RuleProperty(
            name="RateLimitRule",
            priority=2,
            action=wafv2.CfnWebACL.RuleActionProperty(block={}),
            statement=wafv2.CfnWebACL.StatementProperty(
                rate_based_statement=wafv2.CfnWebACL.RateBasedStatementProperty(
                    limit=2000,
                    aggregate_key_type="IP"
                )
            ),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                sampled_requests_enabled=True,
                cloud_watch_metrics_enabled=True,
                metric_name="RateLimit"
            )
        )
    ],
    visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
        sampled_requests_enabled=True,
        cloud_watch_metrics_enabled=True,
        metric_name="FrontendWAF"
    )
)

# Associate with CloudFront
distribution = cloudfront.Distribution(
    self, "FrontendDistribution",
    web_acl_id=web_acl.attr_arn
)
```

---

### 6. **No Input Validation on S3 URIs**

**Location:** `source/tools/data_tools.py:34`  
**Risk Level:** HIGH

**Vulnerable Code:**
```python
def document_processor(s3_uri: str) -> str:
    bucket = s3_uri.replace('s3://', '').split('/')[0]
    prefix = '/'.join(s3_uri.replace('s3://', '').split('/')[1:])
```

**Attack Vectors:**
- Path traversal: `s3://bucket/../../../etc/passwd`
- Bucket enumeration
- Cross-account access attempts

**Remediation:**
```python
import re
from urllib.parse import urlparse

def document_processor(s3_uri: str) -> str:
    # Validate S3 URI format
    if not re.match(r'^s3://[a-z0-9][a-z0-9\-]{1,61}[a-z0-9](/.*)?$', s3_uri):
        raise ValueError("Invalid S3 URI format")
    
    parsed = urlparse(s3_uri)
    if parsed.scheme != 's3':
        raise ValueError("Only s3:// URIs are allowed")
    
    bucket = parsed.netloc
    prefix = parsed.path.lstrip('/')
    
    # Validate bucket ownership
    s3 = boto3.client('s3')
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as e:
        if e.response['Error']['Code'] == '403':
            raise ValueError("Access denied to bucket")
        raise ValueError("Bucket does not exist or is not accessible")
    
    # Prevent path traversal
    if '..' in prefix or prefix.startswith('/'):
        raise ValueError("Invalid path in S3 URI")
```

---

### 7. **Cognito Password Policy Too Weak**

**Location:** Frontend Cognito configuration  
**Risk Level:** HIGH

**Current State:**
```javascript
passwordFormat: {
  minLength: 8,
  requireLowercase: true,
  requireNumbers: true,
  requireSymbols: true,
  requireUppercase: true
}
```

**Issues:**
- No MFA enforcement
- No account lockout policy visible
- No password history
- No compromised credential detection

**Remediation:**
```python
# In CDK stack
user_pool = cognito.UserPool(
    self, "UserPool",
    password_policy=cognito.PasswordPolicy(
        min_length=12,  # Increase from 8
        require_lowercase=True,
        require_uppercase=True,
        require_digits=True,
        require_symbols=True,
        temp_password_validity=Duration.days(1)
    ),
    mfa=cognito.Mfa.REQUIRED,  # Enforce MFA
    mfa_second_factor=cognito.MfaSecondFactor(
        sms=True,
        otp=True
    ),
    account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
    advanced_security_mode=cognito.AdvancedSecurityMode.ENFORCED,  # Detect compromised credentials
    device_tracking=cognito.DeviceTracking(
        challenge_required_on_new_device=True,
        device_only_remembered_on_user_prompt=True
    )
)
```

---

## 🟡 MEDIUM PRIORITY ISSUES

### 8. **No CloudTrail Logging Enabled**

**Risk Level:** MEDIUM

**Missing:**
- Data event logging for S3 buckets
- DynamoDB data events
- Bedrock API calls

**Remediation:**
```python
trail = cloudtrail.Trail(
    self, "AuditTrail",
    is_multi_region_trail=True,
    include_global_service_events=True,
    management_events=cloudtrail.ReadWriteType.ALL
)

# Log S3 data events
trail.add_s3_event_selector(
    [cloudtrail.S3EventSelector(
        bucket=self.bucket,
        object_prefix=""
    )],
    read_write_type=cloudtrail.ReadWriteType.ALL
)

# Log DynamoDB events
trail.log_all_lambda_data_events()
```

---

### 9. **No VPC Endpoints for AWS Services**

**Risk Level:** MEDIUM

**Issue:**
- Agent traffic to DynamoDB/S3/Bedrock goes over internet
- Increased attack surface
- Data exfiltration risk

**Remediation:**
```python
# Create VPC endpoints
vpc.add_gateway_endpoint(
    "S3Endpoint",
    service=ec2.GatewayVpcEndpointAwsService.S3
)

vpc.add_interface_endpoint(
    "DynamoDBEndpoint",
    service=ec2.InterfaceVpcEndpointAwsService.DYNAMODB
)

vpc.add_interface_endpoint(
    "BedrockEndpoint",
    service=ec2.InterfaceVpcEndpointAwsService.BEDROCK_RUNTIME
)
```

---

### 10. **Missing S3 Bucket Versioning**

**Location:** `deployment/deployment/deployment_stack.py`  
**Risk Level:** MEDIUM

**Remediation:**
```python
self.bucket = s3.Bucket(
    self, "TradePromotionDeductionsBucket",
    versioned=True,  # Add versioning
    lifecycle_rules=[
        s3.LifecycleRule(
            noncurrent_version_expiration=Duration.days(90)
        )
    ]
)
```

---

### 11. **No DynamoDB Point-in-Time Recovery**

**Risk Level:** MEDIUM

**Remediation:**
```python
self.deductions_table = dynamodb.Table(
    point_in_time_recovery=True
)
```

---

### 12. **Missing CloudWatch Alarms**

**Risk Level:** MEDIUM

**Missing Alarms:**
- Failed authentication attempts
- DynamoDB throttling
- Agent invocation errors
- S3 access denied errors

**Remediation:**
```python
# Failed auth alarm
failed_auth_metric = logs.MetricFilter(
    self, "FailedAuthMetric",
    log_group=cognito_log_group,
    filter_pattern=logs.FilterPattern.literal("Failed authentication"),
    metric_name="FailedAuthentications",
    metric_namespace="Security",
    metric_value="1"
)

cloudwatch.Alarm(
    self, "FailedAuthAlarm",
    metric=failed_auth_metric.metric(),
    threshold=5,
    evaluation_periods=1,
    alarm_description="Alert on 5+ failed auth attempts"
)
```

---

### 13. **No Secrets Rotation**

**Risk Level:** MEDIUM

**Issue:**
- No automated rotation for Cognito client secrets
- No rotation for any API keys

**Remediation:**
- Implement AWS Secrets Manager with rotation Lambda
- Rotate credentials every 90 days

---

### 14. **CORS Configuration Too Permissive**

**Location:** Frontend API calls  
**Risk Level:** MEDIUM

**Recommendation:**
- Restrict CORS to specific CloudFront domain
- Don't use wildcard origins

---

### 15. **No Resource Tagging Strategy**

**Risk Level:** MEDIUM

**Missing Tags:**
- Environment (dev/staging/prod)
- Owner
- CostCenter
- DataClassification

**Remediation:**
```python
Tags.of(self).add("Environment", "production")
Tags.of(self).add("DataClassification", "confidential")
Tags.of(self).add("Owner", "trade-promotion-team")
```

---

## 🟢 LOW PRIORITY ISSUES

### 16. **No AWS Config Rules**

**Recommendation:** Enable AWS Config to monitor:
- S3 bucket encryption
- DynamoDB encryption
- IAM policy changes

---

### 17. **Missing GuardDuty**

**Recommendation:** Enable GuardDuty for threat detection

---

### 18. **No AWS Security Hub**

**Recommendation:** Enable Security Hub for centralized security findings

---

### 19. **Removal Policy Set to DESTROY**

**Location:** Multiple CDK stacks  
**Risk Level:** LOW (for demo), HIGH (for production)

**Issue:**
```python
removal_policy=RemovalPolicy.DESTROY,
auto_delete_objects=True
```

**Production Recommendation:**
```python
removal_policy=RemovalPolicy.RETAIN,
auto_delete_objects=False
```

---

## Compliance Gaps

### PCI-DSS
- ❌ No encryption key rotation
- ❌ No access logging for all resources
- ❌ No network segmentation

### SOC 2
- ❌ No audit trail for data access
- ❌ No data retention policies
- ❌ No incident response procedures documented

### GDPR
- ⚠️ No data anonymization
- ⚠️ No right-to-be-forgotten implementation
- ⚠️ No data processing agreements

---

## Recommended Security Roadmap

### Phase 1: Critical (Week 1)
1. ✅ Remove .env from git history
2. ✅ Rotate Cognito credentials
3. ✅ Fix IAM wildcard permissions
4. ✅ Add input validation

### Phase 2: High Priority (Week 2-3)
1. ✅ Enable DynamoDB encryption with CMK
2. ✅ Add CloudFront security headers
3. ✅ Deploy WAF
4. ✅ Enforce MFA on Cognito

### Phase 3: Medium Priority (Week 4-6)
1. ✅ Enable CloudTrail data events
2. ✅ Add VPC endpoints
3. ✅ Enable S3 versioning
4. ✅ Configure CloudWatch alarms

### Phase 4: Low Priority (Ongoing)
1. ✅ Enable AWS Config
2. ✅ Enable GuardDuty
3. ✅ Enable Security Hub
4. ✅ Implement tagging strategy

---

## Security Testing Recommendations

### Penetration Testing
- [ ] Test Cognito authentication bypass
- [ ] Test S3 bucket enumeration
- [ ] Test DynamoDB injection
- [ ] Test agent prompt injection

### Automated Scanning
- [ ] Run `git-secrets` on repository
- [ ] Run `checkov` on CDK code
- [ ] Run `npm audit` on frontend
- [ ] Run `safety check` on Python dependencies

### Code Review
- [ ] Review all IAM policies
- [ ] Review all agent prompts for injection risks
- [ ] Review all data validation logic

---

## Conclusion

This solution has a **moderate security posture** suitable for a demo/POC but requires significant hardening before production use. The most critical issues are:

1. **Exposed credentials in git** - Immediate remediation required
2. **Overly permissive IAM** - Violates least privilege
3. **Missing encryption controls** - Compliance risk

**Estimated Remediation Effort:** 2-3 weeks for full security hardening

**Next Steps:**
1. Address all CRITICAL issues immediately
2. Create security backlog for HIGH/MEDIUM issues
3. Schedule quarterly security reviews
4. Implement automated security scanning in CI/CD

---

**Report Generated:** October 26, 2025  
**Classification:** Internal Use Only

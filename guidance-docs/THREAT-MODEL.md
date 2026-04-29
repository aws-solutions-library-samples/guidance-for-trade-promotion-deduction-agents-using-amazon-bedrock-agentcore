# Threat Model: Trade Promotion Deduction Agents

## 1. What are we building?

**Trade Promotion Deduction Agents** is a multi-agent system built on Amazon Bedrock AgentCore that automates the validation and categorization of trade promotion deductions for Consumer Packaged Goods (CPG) manufacturers.

### Technical Components

- **Orchestrator Agent**: Coordinates workflow between specialized agents. Deployed on Amazon Bedrock AgentCore, uses Strands SDK with Claude 3.5 Sonnet. Owned and managed by AWS.
- **Data Agent**: Extracts structured data from S3 document packages (deal sheets, invoices, scan-back reports). Deployed on AgentCore. Stores results in DynamoDB.
- **Matching Agent**: Performs three-way matching validation comparing deduction details against campaign agreements and sales data. Confidence scoring with configurable thresholds.
- **Categorization Agent**: Classifies matched deductions into accounting categories (GL codes) using ML-based classification.
- **Amazon S3**: Stores document packages for processing. Bucket named `trade-promotion-deductions-{ACCOUNT_ID}-{REGION}`.
- **Amazon DynamoDB**: Five tables storing deductions, campaigns, configuration, matching results, and categorization results. PAY_PER_REQUEST billing.
- **Amazon CloudFront + S3**: Hosts React frontend SPA. CloudFront enforces HTTPS, OAI restricts S3 access.
- **Amazon Cognito Identity Pool**: Provides temporary AWS credentials for frontend to invoke AgentCore. Unauthenticated access enabled for demo.
- **AWS CDK**: Infrastructure as Code for all resources. Two stacks: TradePromotionDeductionStack (backend) and FrontendStack.

### Architecture

The solution provides a reference architecture for multi-agent trade promotion processing:

- **AgentCore Deployment**: All four agents deployed as AgentCore runtimes with dedicated IAM roles and Docker containers managed by the service.
- **Frontend Deployment**: React SPA built and deployed to S3, served via CloudFront with OAI.
- **Data Flow**: User selects scenario → Frontend invokes Orchestrator via Cognito credentials → Orchestrator delegates to Data/Matching/Categorization agents → Results stored in DynamoDB → Frontend displays results.

---

## 2. What can go wrong?

### Unauthorized Access to Agent APIs
- **Risk**: Attackers could invoke AgentCore agents directly without authentication
- **Impact**: Unauthorized processing of documents, potential data exfiltration from DynamoDB
- **Likelihood**: Low (AgentCore requires IAM authentication; Cognito scopes access)
- **STRIDE**: Spoofing, Elevation of Privilege

### Prompt Injection via Document Content
- **Risk**: Malicious content embedded in uploaded documents (deal sheets, invoices) could manipulate agent behavior
- **Impact**: Agents could return incorrect matching results, approve fraudulent deductions, or disclose internal prompts
- **Likelihood**: Medium (documents are processed by LLM-powered agents that interpret content)
- **STRIDE**: Tampering, Information Disclosure

### Sensitive Financial Data Exposure
- **Risk**: Deduction amounts, retailer names, campaign details exposed through logs, error messages, or insecure storage
- **Impact**: Business confidentiality breach, competitive intelligence leakage
- **Likelihood**: Low (demo uses synthetic data; production would contain real financial data)
- **STRIDE**: Information Disclosure

### DynamoDB Data Tampering
- **Risk**: Unauthorized modification of campaign data or matching thresholds in DynamoDB
- **Impact**: Fraudulent deductions approved, incorrect categorization, financial losses
- **Likelihood**: Low (access restricted to agent IAM roles)
- **STRIDE**: Tampering

### Denial of Service via Large Document Packages
- **Risk**: Oversized or malformed document packages exhaust agent processing capacity
- **Impact**: Service unavailability, increased costs from prolonged model invocations
- **Likelihood**: Medium (no explicit document size validation before agent invocation)
- **STRIDE**: Denial of Service

### Agent Impersonation
- **Risk**: One agent could be spoofed to intercept or modify inter-agent communication
- **Impact**: Incorrect processing results, data corruption
- **Likelihood**: Very Low (AgentCore manages agent-to-agent communication within AWS infrastructure)
- **STRIDE**: Spoofing

### Credential Leakage in Frontend
- **Risk**: Cognito Identity Pool ID or configuration exposed in frontend JavaScript
- **Impact**: Unauthorized agent invocations from outside the application
- **Likelihood**: Medium (frontend configuration is inherently public in SPAs)
- **STRIDE**: Information Disclosure, Elevation of Privilege

### NPM Dependency Vulnerabilities
- **Risk**: Frontend uses packages with known CVEs (90 critical, 53 medium found by ASH npm-audit)
- **Impact**: XSS, prototype pollution, or other client-side attacks
- **Likelihood**: Medium (vulnerabilities exist in package-lock.json dependencies)
- **STRIDE**: Tampering, Elevation of Privilege

---

## 3. What can we do about it?

### Access Control

- AgentCore agents authenticate via IAM roles — no API keys or static credentials
- Cognito Identity Pool provides temporary, scoped AWS credentials to frontend
- Each agent has a unique IAM execution role with least-privilege permissions:
  - Data Agent: Read S3 bucket, Write to deductions DynamoDB table
  - Matching Agent: Read deductions + campaigns tables, Write matching-results table
  - Categorization Agent: Read matching-results table, Write categorization-results table
  - Orchestrator: Invoke other agents only
- IAM policies documented in `docs/IAM_POLICY_TEMPLATE.md` and `scripts/update_iam_policies.py`

### Data Protection

- **Encryption at rest**: S3 uses SSE-S3. DynamoDB uses AWS-owned keys. All data encrypted by default.
- **Encryption in transit**: CloudFront enforces HTTPS (ViewerProtocolPolicy.REDIRECT_TO_HTTPS). All AgentCore communication uses TLS.
- **No PII in logs**: Agent execution logs contain only deduction IDs and processing status, not financial amounts or party names.
- **S3 bucket isolation**: Frontend bucket uses BlockPublicAccess.BLOCK_ALL. Backend bucket access restricted to agent IAM roles.

### Authentication & Authorization

- Cognito Identity Pool provides federated access with scoped IAM role
- Frontend role limited to `bedrock-agentcore:InvokeAgentRuntime` on specific agent ARN
- No IAM users created — all access via roles and temporary credentials
- Unauthenticated access in demo is intentional for ease of demonstration; production requires Cognito User Pool with MFA

### Infrastructure Security

- All infrastructure deployed via AWS CDK (CloudFormation)
- ASH security scan completed: semgrep passed, bandit passed (1 low finding)
- IaC scanning via checkov: 1 critical finding (S3 bucket missing versioning — acceptable for demo with auto-delete)
- CloudWatch Logs enabled for all agent invocations
- DynamoDB tables store complete audit trail of all processing with timestamps

### Code Security

- Python code scanned by Bandit and Semgrep — no high/critical application vulnerabilities
- detect-secrets flagged 7 items — all are false positives (configuration values, not actual secrets)
- npm-audit: 90 critical dependency vulnerabilities in frontend/package-lock.json — these are transitive dependencies in React ecosystem; recommended to run `npm audit fix` for production
- No hardcoded secrets or credentials in codebase

### Prompt Security (Bedrock-specific)

- Agent system prompts stored in separate text files (`agents/*/prompt.txt`) — not in user-modifiable locations
- Orchestrator accepts only S3 URI as input — no free-form user prompting
- Agent tools have strict parameter validation in `tools/*.py`
- **Gap**: No Bedrock Guardrails configured — recommended for production to prevent prompt injection and enforce content safety

---

## 4. Did we do a good enough job?

### Review & Validation

- Complete ASH security scan performed (Bandit, Semgrep, Checkov, detect-secrets, npm-audit)
- DSR (Deliverable Security Review) completed with 93 questions answered across 8 service categories
- IAM policies reviewed for least-privilege adherence
- Architecture reviewed for STRIDE threats

### Known Limitations

1. **Bedrock Guardrails not configured**: Production deployments should add content filters, prompt attack detection, PII filters, and denied topics
2. **Cognito MFA not enabled**: Demo uses unauthenticated Cognito Identity Pool for simplicity. Production requires User Pool with MFA
3. **NPM dependency vulnerabilities**: 90 critical findings in transitive dependencies. Run `npm audit fix --force` and test before production
4. **No document size validation**: Add S3 event-based size checking before agent invocation
5. **No rate limiting**: AgentCore has built-in concurrency limits (10 per account default) but no application-level throttling
6. **S3 bucket versioning disabled**: Acceptable for demo with synthetic data; enable for production with real documents
7. **No WAF on CloudFront**: Add AWS WAF for production to protect against common web attacks

### Residual Risk

- Prompt injection via document content remains a theoretical risk until Bedrock Guardrails are configured
- NPM dependency vulnerabilities are in the frontend only — not server-side code — limiting blast radius to client-side attacks
- Unauthenticated Cognito access acceptable for demo scope; production must implement proper authentication

### Recommendations for Production

1. Enable Bedrock Guardrails on all agents (content filters, prompt attack detection, PII filters)
2. Replace Cognito Identity Pool with User Pool + MFA
3. Add AWS WAF to CloudFront distribution
4. Enable S3 versioning and access logging
5. Run `npm audit fix` and update frontend dependencies
6. Add input validation for document package size (reject > 10MB)
7. Implement application-level rate limiting
8. Enable DynamoDB Point-in-Time Recovery (PITR) for production data
9. Add customer-managed KMS keys if handling sensitive financial data

Given the demo/reference architecture scope of this Guidance, the current security posture is adequate. Customers implementing this for production use should address the recommendations above.

---

## Notes

- This threat model was generated on 2026-05-14 using ASH scan results and codebase analysis
- ASH scan results available in `guidance-docs/ash-results/`
- DSR (Deliverable Security Review) completed in `guidance-docs/DSR-Filled.xlsx`
- Architecture uses Amazon Bedrock AgentCore (preview service) — security model may evolve
- All sample data is synthetic — no real financial or customer data included

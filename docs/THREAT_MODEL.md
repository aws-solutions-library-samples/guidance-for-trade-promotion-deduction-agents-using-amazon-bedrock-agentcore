# Threat Model - Trade Promotion Deduction Agents

## System Threat Model Diagram

```mermaid
graph TB
    subgraph TrustBoundary["🔒 Trade Promotion Deduction System - Trust Boundary"]
        
        subgraph ClientLayer["Client & Orchestration Layer"]
            WebUI[Web UI<br/>React SPA<br/>CloudFront + S3]
            Cognito[Amazon Cognito<br/>User Authentication<br/>MFA Support]
            Orchestrator[Orchestrator Agent<br/>Workflow Coordination<br/>AgentCore Runtime]
        end
        
        subgraph ProcessingLayer["Core Processing Pipeline"]
            DataAgent[Data Agent<br/>Document Extraction<br/>Claude 3.5 Sonnet]
            MatchingAgent[Matching Agent<br/>Three-Way Matching<br/>Claude 3.5 Sonnet]
            CategorizationAgent[Categorization Agent<br/>GL Classification<br/>Claude 3.5 Haiku]
        end
        
        subgraph StorageLayer["Data Storage Layer"]
            S3Docs[S3 Bucket<br/>Document Packages<br/>Encrypted at Rest]
            DynamoDeductions[DynamoDB Table<br/>trade-promotion-deductions<br/>Pay-per-Request]
            DynamoCampaigns[DynamoDB Table<br/>trade-promotion-campaigns<br/>Reference Data]
            DynamoConfig[DynamoDB Table<br/>tpd-config<br/>System Configuration]
        end
        
        subgraph InfraLayer["Infrastructure & Security"]
            IAMRoles[IAM Roles<br/>Least Privilege Policies<br/>Per-Agent Scoped]
            CloudWatch[CloudWatch Logs<br/>Agent Activity Logs<br/>Audit Trail]
            BedrockModels[Bedrock Models<br/>Claude 3.5 Sonnet/Haiku<br/>Foundation Models]
        end
        
        subgraph ActiveThreats["⚠️ Active Security Threats"]
            T1[T1.2 🔴 HIGH<br/>S3 URI Path Traversal<br/>Input Validation Bypass]
            T2[T2.1 🔴 HIGH<br/>DynamoDB Injection<br/>Unvalidated Query Params]
            T3[T3.1 🟠 MEDIUM<br/>Prompt Injection<br/>Agent Manipulation]
        end
    end
    
    %% Data Flow
    WebUI -->|HTTPS| Cognito
    Cognito -->|JWT Token| WebUI
    WebUI -->|Invoke Workflow| Orchestrator
    Orchestrator -->|Delegate| DataAgent
    Orchestrator -->|Delegate| MatchingAgent
    Orchestrator -->|Delegate| CategorizationAgent
    
    DataAgent -->|Read Documents| S3Docs
    DataAgent -->|Write Results| DynamoDeductions
    DataAgent -->|Read Config| DynamoConfig
    
    MatchingAgent -->|Query Campaigns| DynamoCampaigns
    MatchingAgent -->|Read Config| DynamoConfig
    MatchingAgent -->|Update Status| DynamoDeductions
    
    CategorizationAgent -->|Read Config| DynamoConfig
    CategorizationAgent -->|Update Category| DynamoDeductions
    
    %% IAM Controls
    IAMRoles -.->|Authorize| DataAgent
    IAMRoles -.->|Authorize| MatchingAgent
    IAMRoles -.->|Authorize| CategorizationAgent
    IAMRoles -.->|Authorize| Orchestrator
    
    %% Model Access
    DataAgent -->|InvokeModel| BedrockModels
    MatchingAgent -->|InvokeModel| BedrockModels
    CategorizationAgent -->|InvokeModel| BedrockModels
    Orchestrator -->|InvokeModel| BedrockModels
    
    %% Logging
    DataAgent -->|Log Events| CloudWatch
    MatchingAgent -->|Log Events| CloudWatch
    CategorizationAgent -->|Log Events| CloudWatch
    Orchestrator -->|Log Events| CloudWatch
    
    %% Threat Connections
    T1 -.->|Exploits| DataAgent
    T1 -.->|Targets| S3Docs
    T2 -.->|Exploits| MatchingAgent
    T2 -.->|Targets| DynamoCampaigns
    T3 -.->|Exploits| DataAgent
    T3 -.->|Exploits| MatchingAgent
    
    %% Styling
    classDef wellControlled fill:#90EE90,stroke:#27ae60,stroke-width:3px
    classDef mediumPriority fill:#FFD700,stroke:#f39c12,stroke-width:2px
    classDef highPriority fill:#FFB6C1,stroke:#e74c3c,stroke-width:3px
    classDef external fill:#87CEEB,stroke:#3498db,stroke-width:2px
    classDef processing fill:#98FB98,stroke:#27ae60,stroke-width:2px
    classDef mlModel fill:#DDA0DD,stroke:#9b59b6,stroke-width:2px
    classDef infrastructure fill:#D3D3D3,stroke:#34495e,stroke-width:2px
    
    class S3Docs,DynamoDeductions,DynamoCampaigns,DynamoConfig,IAMRoles wellControlled
    class T2,T3 mediumPriority
    class T1 highPriority
    class WebUI,Cognito,Orchestrator external
    class DataAgent,MatchingAgent,CategorizationAgent processing
    class BedrockModels mlModel
    class CloudWatch infrastructure
```

## Pipeline Flow

**Stage 1: Authentication & Initiation**
- User authenticates via Cognito (MFA-enabled)
- Web UI receives JWT token for session
- User selects scenario and initiates workflow

**Stage 2: Orchestration**
- Orchestrator Agent receives S3 document package URI
- Validates session and delegates to Data Agent
- Manages workflow state and error handling

**Stage 3: Data Extraction**
- Data Agent reads documents from S3 bucket
- Extracts structured data using Claude 3.5 Sonnet
- Validates and stores in DynamoDB deductions table

**Stage 4: Three-Way Matching**
- Matching Agent queries campaign data from DynamoDB
- Performs three-way match validation
- Calculates confidence scores and updates status

**Stage 5: Categorization**
- Categorization Agent classifies deduction type
- Assigns GL account codes using Claude 3.5 Haiku
- Finalizes record in DynamoDB

**Stage 6: Results Display**
- Web UI polls DynamoDB for results
- Displays validation status and recommendations
- Provides audit trail for compliance

## Critical Threats

### T1.2 - S3 URI Path Traversal (HIGH)

**Risk Level:** 🔴 HIGH  
**CVSS Score:** 7.5

**Description:**
Attackers can manipulate S3 URIs passed to the Data Agent to access unauthorized buckets or perform path traversal attacks.

**Attack Vectors:**
- `s3://bucket/../../../etc/passwd` - Path traversal
- `s3://unauthorized-bucket/sensitive-data` - Cross-bucket access
- `s3://bucket//malicious/path` - Double-slash bypass

**Impact:**
- Unauthorized document access
- Data exfiltration from other S3 buckets
- Potential credential exposure

**Affected Components:**
- Data Agent (`source/tools/data_tools.py`)
- S3 Document Storage

**Mitigation Status:** ✅ FIXED
- Input validation with regex pattern matching
- Bucket ownership verification via HeadBucket
- Path traversal detection (blocks `..` and leading `/`)
- Proper error handling for 403/404 responses

**Code Reference:**
```python
def _validate_s3_uri(s3_uri: str) -> tuple:
    # Validates S3 URI format and prevents path traversal
    # See: source/tools/data_tools.py
```

---

### T2.1 - DynamoDB Injection (HIGH)

**Risk Level:** 🔴 HIGH  
**CVSS Score:** 8.0

**Description:**
Unvalidated query parameters in DynamoDB operations could allow attackers to manipulate queries and access unauthorized data.

**Attack Vectors:**
- Malicious campaign IDs in matching queries
- Unvalidated filter expressions
- Query parameter injection via agent prompts

**Impact:**
- Unauthorized access to campaign data
- Data tampering in deductions table
- Bypass of three-way matching logic

**Affected Components:**
- Matching Agent (`source/tools/matching_tools.py`)
- DynamoDB Campaign Table

**Mitigation Status:** ⚠️ REQUIRES ATTENTION

**Recommended Actions:**
1. Implement input validation for all DynamoDB query parameters
2. Use parameterized queries with boto3
3. Validate campaign IDs against expected format
4. Add query result size limits
5. Implement rate limiting on queries

**Code Changes Needed:**
```python
# Add to matching_tools.py
def validate_campaign_id(campaign_id: str) -> bool:
    pattern = r'^[A-Z]{3}-\d{4}-\d{3}$'
    return re.match(pattern, campaign_id) is not None
```

---

### T3.1 - Prompt Injection (MEDIUM)

**Risk Level:** 🟠 MEDIUM  
**CVSS Score:** 6.5

**Description:**
Malicious content in documents could manipulate agent behavior through prompt injection attacks.

**Attack Vectors:**
- Embedded instructions in document text
- Malicious metadata in PDFs
- Unicode/encoding tricks to bypass filters

**Impact:**
- Incorrect deduction classifications
- Workflow bypass
- Data corruption in DynamoDB
- False positive/negative matches

**Affected Components:**
- Data Agent (document extraction)
- Matching Agent (validation logic)
- Categorization Agent (classification)

**Mitigation Status:** ⚠️ REQUIRES ATTENTION

**Recommended Actions:**
1. Implement output validation for all agent responses
2. Add confidence threshold checks
3. Sanitize document content before processing
4. Use structured output formats (JSON schema validation)
5. Implement human-in-the-loop for low-confidence results

**Code Changes Needed:**
```python
# Add to all agent tools
def validate_agent_output(output: dict, schema: dict) -> bool:
    # Validate against expected JSON schema
    # Check confidence scores
    # Flag suspicious patterns
```

## Control Effectiveness

### Well-Controlled Components (🟢 Green)

**IAM Roles:**
- ✅ Least-privilege policies per agent
- ✅ No wildcard Resource permissions
- ✅ Scoped to specific DynamoDB tables
- ✅ Scoped to specific Bedrock models
- ✅ Region-scoped conditions on XRay

**DynamoDB Tables:**
- ✅ Encryption at rest (AWS-managed keys)
- ✅ Point-in-time recovery enabled
- ✅ Scoped IAM access per agent
- ✅ Audit logging via CloudWatch

**S3 Bucket:**
- ✅ Private access only (Block Public Access)
- ✅ Encryption at rest (SSE-S3)
- ✅ Prefix-based access control
- ✅ Versioning enabled
- ✅ CloudFront OAI for frontend

**CloudWatch Logs:**
- ✅ Complete audit trail
- ✅ Agent activity monitoring
- ✅ Retention policies configured
- ✅ Per-agent log groups

### Security Posture Summary

**Strengths:**
- Strong authentication (Cognito with MFA)
- Least-privilege IAM policies
- Encryption at rest for all data stores
- Complete audit trail
- Input validation on S3 URIs

**Weaknesses:**
- No DynamoDB query parameter validation
- No prompt injection defenses
- No WAF on CloudFront
- No customer-managed encryption keys
- No VPC endpoints (traffic over internet)

**Overall Risk:** MODERATE (improving to LOW with remaining fixes)

## Usage Instructions

### View Diagram

**Option 1: Mermaid Live Editor**
1. Copy mermaid code block
2. Navigate to https://mermaid.live
3. Paste code into editor
4. View rendered diagram

**Option 2: VS Code**
1. Install "Markdown Preview Mermaid Support" extension
2. Open this file in VS Code
3. Use Markdown preview (Cmd+Shift+V)

**Option 3: GitHub**
1. Push file to GitHub repository
2. View in GitHub web interface
3. Diagram renders automatically

### Interact with Diagram

**Data Flow (Solid Arrows):**
- Follow arrows to understand data processing pipeline
- HTTPS connections shown between client and services
- Agent delegation paths clearly marked

**Threat Connections (Dotted Arrows):**
- Show which threats target which components
- Indicate attack paths and vulnerable surfaces

**Color Coding:**
- 🟢 Green: Well-controlled, secure components
- 🔴 Pink/Red: High-priority threats
- 🟠 Yellow: Medium-priority threats
- 🔵 Blue: External/client-facing components
- 🟢 Light Green: Processing/agent components
- 🟣 Purple: ML model components
- ⚫ Gray: Infrastructure components

### Update Diagram

**When to Update:**
1. New components added to architecture
2. Security threats identified or mitigated
3. IAM policies changed
4. Data flow modified
5. New agents deployed

**How to Update:**
1. Modify component names to match actual deployment
2. Update IAM role names from `.bedrock_agentcore.yaml`
3. Add/remove threats based on security reviews
4. Adjust data flow arrows for architecture changes
5. Update threat status (⚠️ → ✅) when fixed

**Validation:**
1. Test mermaid syntax at https://mermaid.live
2. Verify all component names are accurate
3. Ensure threat IDs match security review
4. Confirm data flow matches actual implementation

## Related Documentation

- [SECURITY_REVIEW.md](SECURITY_REVIEW.md) - Complete security assessment
- [SECURITY_FIXES_APPLIED.md](SECURITY_FIXES_APPLIED.md) - Remediation status
- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture overview
- [docs/IAM_POLICY_TEMPLATE.md](docs/IAM_POLICY_TEMPLATE.md) - IAM policies

---

**Last Updated:** October 27, 2025  
**Threat Model Version:** 1.0  
**Classification:** Internal Use Only

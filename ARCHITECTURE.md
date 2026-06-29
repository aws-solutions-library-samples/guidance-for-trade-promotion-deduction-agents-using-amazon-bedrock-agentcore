# Architecture Overview

## System Architecture

This solution demonstrates a multi-agent system built on Amazon Bedrock AgentCore for processing trade promotion deductions.

### High-Level Architecture

```
┌─────────────────┐
│   Web UI        │
│  (React + S3)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Orchestrator   │◄──────┐
│     Agent       │       │
└────────┬────────┘       │
         │                │
    ┌────┴────┬──────────┬┘
    ▼         ▼          ▼
┌────────┐ ┌────────┐ ┌──────────────┐
│  Data  │ │Matching│ │Categorization│
│ Agent  │ │ Agent  │ │    Agent     │
└───┬────┘ └───┬────┘ └──────┬───────┘
    │          │              │
    └──────────┴──────────────┘
               ▼
         ┌──────────┐
         │ DynamoDB │
         └──────────┘
```

### Components

#### 1. Orchestrator Agent
- **Purpose**: Coordinates workflow between specialized agents
- **Technology**: Amazon Bedrock AgentCore
- **Responsibilities**:
  - Workflow orchestration
  - Agent delegation
  - Error handling
  - Session management

#### 2. Data Agent
- **Purpose**: Extract and process document data
- **Technology**: Amazon Bedrock AgentCore + Textract
- **Responsibilities**:
  - Document identification
  - Data extraction
  - Data cleaning and validation
  - DynamoDB storage

#### 3. Matching Agent
- **Purpose**: Perform three-way matching validation
- **Technology**: Amazon Bedrock AgentCore
- **Responsibilities**:
  - Agreement matching
  - Sales data matching
  - Deduction calculation validation
  - Confidence scoring

#### 4. Categorization Agent
- **Purpose**: Classify deductions into categories
- **Technology**: Amazon Bedrock AgentCore
- **Responsibilities**:
  - ML-based classification
  - Category mapping
  - GL account assignment
  - Confidence scoring

#### 5. Web UI
- **Purpose**: User interface for workflow execution
- **Technology**: React + CloudFront + S3
- **Features**:
  - Scenario selection
  - Real-time workflow visualization
  - Results display
  - Session tracking

### Data Flow

1. **Initiation**: User selects scenario in Web UI
2. **Orchestration**: Orchestrator receives S3 document package URI
3. **Data Extraction**: Data Agent processes documents and stores in DynamoDB
4. **Matching**: Matching Agent validates three-way match
5. **Categorization**: Categorization Agent classifies deduction
6. **Results**: Web UI displays final decision and details

### Key Technologies

- **Amazon Bedrock AgentCore**: Multi-agent runtime platform
- **Amazon Bedrock**: Foundation models (Claude 3.5 Sonnet)
- **Amazon DynamoDB**: NoSQL database for deduction storage
- **Amazon S3**: Document storage
- **Amazon CloudFront**: Content delivery
- **Amazon Cognito**: Authentication
- **AWS CDK**: Infrastructure as Code

### Security

- **Authentication**: Amazon Cognito with MFA support
- **Authorization**: IAM roles and policies
- **Data Protection**: Encryption at rest and in transit
- **Network Security**: VPC isolation (optional)
- **Audit**: CloudWatch Logs for all agent activities

### Scalability

- **Serverless**: Auto-scaling with AgentCore
- **Stateless**: No server management required
- **Concurrent**: Multiple workflows can run simultaneously
- **Cost-Effective**: Pay per use model

## Deployment Architecture

See [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for detailed deployment instructions.
